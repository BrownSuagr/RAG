#!/usr/bin/env bash
# RAG stack deploy — selective services, model pull, reindex
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_ROOT"

COMPOSE_FILE="$SCRIPT_DIR/docker-compose.yml"
ENV_BASENAME="${ENV_FILE:-.env.production}"
if [[ "$ENV_BASENAME" = /* ]]; then
  ENV_FILE_PATH="$ENV_BASENAME"
else
  ENV_FILE_PATH="$PROJECT_ROOT/$ENV_BASENAME"
fi
if [ ! -f "$ENV_FILE_PATH" ]; then
  ENV_FILE_PATH="$PROJECT_ROOT/.env"
fi
if [ ! -f "$ENV_FILE_PATH" ]; then
  echo "未找到环境文件，请配置 .env 或 .env.production"
  exit 1
fi
# Compose project-directory is PROJECT_ROOT; use absolute path so env_file/volumes
# do not resolve ../.env.production to a parent dir (e.g. /opt/.env.production).
export ENV_FILE="$ENV_FILE_PATH"

if docker compose version >/dev/null 2>&1; then
  DC=(docker compose -f "$COMPOSE_FILE" --project-directory "$PROJECT_ROOT")
elif command -v docker-compose >/dev/null 2>&1; then
  DC=(docker-compose -f "$COMPOSE_FILE" --project-directory "$PROJECT_ROOT")
else
  echo "未找到 docker compose"; exit 1
fi

host_python_ok() {
  command -v python3 >/dev/null 2>&1 || return 1
  python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' 2>/dev/null
}

run_in_rag_api() {
  local network_mode=()
  local no_deps=()
  local use_host_net=false
  local run_cmd=()
  if [ "${1:-}" = "--no-deps" ]; then
    no_deps=(--no-deps)
    shift
  fi
  if [ "${1:-}" = "--network-host" ]; then
    shift
    use_host_net=true
    if docker compose version >/dev/null 2>&1; then
      network_mode=(--network host)
    else
      network_mode=(--net host)
    fi
  fi
  local hf_ep="${HF_ENDPOINT:-https://hf-mirror.com}"
  local extra_env=(
    -e "HF_ENDPOINT=${hf_ep}"
    -e "HUGGINGFACE_HUB_ENDPOINT=${hf_ep}"
  )
  _dl_rev="$(cd "$PROJECT_ROOT" && git hash-object scripts/download_models.py 2>/dev/null || echo "0")"
  MODEL_DOWNLOADER_REV="$_dl_rev" "${DC[@]}" --env-file "$ENV_FILE_PATH" build rag-api >/dev/null
  run_cmd=(run --rm)
  if [ ${#no_deps[@]} -gt 0 ]; then
    run_cmd+=("${no_deps[@]}")
  fi
  if $use_host_net && [ ${#network_mode[@]} -gt 0 ]; then
    run_cmd+=("${network_mode[@]}")
  fi
  run_cmd+=("${extra_env[@]}" rag-api "$@")
  "${DC[@]}" --env-file "$ENV_FILE_PATH" "${run_cmd[@]}"
}

ALL_SERVICES=(rag-mysql rag-redis rag-milvus rag-api rag-web)
INFRA_SERVICES=(rag-mysql rag-redis rag-milvus)
SERVICES=()
NO_CACHE=false
DO_PULL=true
DO_SEED=false
DO_REINDEX=false
DO_PULL_MODELS=false
DO_INIT_DIRS=false
MODEL_PROFILE="${MODEL_PROFILE:-default}"
DEPLOY_GIT_BRANCH="${DEPLOY_GIT_BRANCH:-main}"

usage() {
  cat <<'EOF'
用法: ./deploy/deploy.sh [服务...] [选项]

服务:
  rag-api          后端 API
  rag-web          前端 Nginx + static
  rag-infra        mysql + redis + milvus
  rag-mysql rag-redis rag-milvus
  all              infra + api + web

选项:
  --no-cache           无缓存构建
  --no-pull            跳过 git pull
  --seed               提示导入 FAQ（见 data/faq）
  --reindex            Milvus 全量索引（compose profile index）
  --pull-models        本机下载模型到 data/models
  --init-data-dirs     创建 data/knowledge/<sources> 等目录
  --model-profile P    default | full-retrieval（或环境变量 MODEL_PROFILE）
  -h, --help
EOF
}

args=("$@")
i=0
while [ $i -lt ${#args[@]} ]; do
  arg="${args[$i]}"
  case "$arg" in
    rag-api|rag-web|rag-mysql|rag-redis|rag-milvus) SERVICES+=("$arg") ;;
    rag-infra) SERVICES+=("${INFRA_SERVICES[@]}") ;;
    all) SERVICES=("${ALL_SERVICES[@]}") ;;
    --no-cache) NO_CACHE=true ;;
    --no-pull) DO_PULL=false ;;
    --seed) DO_SEED=true ;;
    --reindex) DO_REINDEX=true ;;
    --pull-models) DO_PULL_MODELS=true ;;
    --init-data-dirs) DO_INIT_DIRS=true ;;
    --model-profile)
      i=$((i + 1))
      MODEL_PROFILE="${args[$i]:-default}"
      ;;
    -h|--help) usage; exit 0 ;;
    *) echo "未知参数: $arg"; usage; exit 1 ;;
  esac
  i=$((i + 1))
done

MAINTENANCE_ONLY=false
if $DO_INIT_DIRS || $DO_PULL_MODELS || $DO_REINDEX || $DO_SEED; then
  if [ ${#SERVICES[@]} -eq 0 ]; then
    MAINTENANCE_ONLY=true
  fi
fi

if [ ${#SERVICES[@]} -eq 0 ]; then
  if $MAINTENANCE_ONLY; then
    :
  else
    echo "未指定服务，默认 all"
    SERVICES=("${ALL_SERVICES[@]}")
  fi
fi

init_data_dirs() {
  export PROJECT_ROOT
  if command -v python3 >/dev/null 2>&1; then PY=python3; else PY=python; fi
  "$PY" - <<'PY'
import json, os
from pathlib import Path
root = Path(os.environ["PROJECT_ROOT"])
sources = ["biology", "finance", "law", "general"]
cfg = root / "config" / "data-sources.example.json"
if cfg.is_file():
    sources = json.loads(cfg.read_text(encoding="utf-8")).get("sources", sources)
for base, subs in [
    (root / "data" / "knowledge", sources),
    (root / "data" / "faq", []),
    (root / "data" / "models", []),
    (root / "data" / "logs", []),
    (root / "domain" / "knowledge" / "data", sources),
]:
    base.mkdir(parents=True, exist_ok=True)
    for s in subs:
        (base / s).mkdir(parents=True, exist_ok=True)
print("Data directories ready under data/ and domain/knowledge/data/")
PY
}

export PROJECT_ROOT
if $DO_INIT_DIRS; then
  init_data_dirs
fi

if $DO_PULL; then
  ENV_BAK=""
  if [ -f "$ENV_FILE_PATH" ]; then
    ENV_BAK="${ENV_FILE_PATH}.deploybak"
    cp "$ENV_FILE_PATH" "$ENV_BAK"
  fi
  git reset --hard HEAD
  if ! git pull origin "$DEPLOY_GIT_BRANCH"; then
    [ -n "$ENV_BAK" ] && [ -f "$ENV_BAK" ] && mv "$ENV_BAK" "$ENV_FILE_PATH"
    exit 1
  fi
  [ -n "$ENV_BAK" ] && [ -f "$ENV_BAK" ] && mv "$ENV_BAK" "$ENV_FILE_PATH"
  git log -1 --oneline
  chmod +x "$SCRIPT_DIR/deploy.sh" 2>/dev/null || true
fi

if $DO_PULL_MODELS; then
  init_data_dirs
  MODELS_CACHE_DIR="${RAG_MODELS_HOST:-./data/models}"
  if [[ "$MODELS_CACHE_DIR" = /* ]]; then
    MODELS_ABS="$MODELS_CACHE_DIR"
  else
    MODELS_ABS="$PROJECT_ROOT/${MODELS_CACHE_DIR#./}"
  fi
  export MODELS_CACHE_DIR="$MODELS_ABS"
  HF_ENDPOINT="$(grep -E '^HF_ENDPOINT=' "$ENV_FILE_PATH" 2>/dev/null | tail -1 | cut -d= -f2- | tr -d '\r' || true)"
  HF_ENDPOINT="${HF_ENDPOINT:-https://hf-mirror.com}"
  export HF_ENDPOINT
  echo "模型下载使用 HF_ENDPOINT=${HF_ENDPOINT}"
  if host_python_ok; then
    python3 "$PROJECT_ROOT/scripts/download_models.py" \
      --cache "$MODELS_ABS" --profile "$MODEL_PROFILE"
  else
    echo "宿主机无 Python 3.8+，在 rag-api 容器内下载（--network host + HF 镜像）..."
    run_in_rag_api --no-deps --network-host python scripts/download_models.py \
      --cache /data/models --profile "$MODEL_PROFILE" --hf-endpoint "$HF_ENDPOINT"
  fi
fi

if [ ${#SERVICES[@]} -gt 0 ]; then
  echo "构建镜像: ${SERVICES[*]}"
  if $NO_CACHE; then
    "${DC[@]}" --env-file "$ENV_FILE_PATH" build --no-cache "${SERVICES[@]}"
  else
    "${DC[@]}" --env-file "$ENV_FILE_PATH" build "${SERVICES[@]}"
  fi

  "${DC[@]}" --env-file "$ENV_FILE_PATH" up -d "${SERVICES[@]}"
fi

if $DO_SEED; then
  if host_python_ok; then
    python3 "$PROJECT_ROOT/scripts/seed_faq.py" || echo "FAQ seed skipped (see data/faq/faq.csv)"
  else
    run_in_rag_api python scripts/seed_faq.py || echo "FAQ seed skipped (see data/faq/faq.csv)"
  fi
fi

if $DO_REINDEX; then
  "${DC[@]}" --env-file "$ENV_FILE_PATH" --profile index run --rm rag-indexer
fi

if [ ${#SERVICES[@]} -gt 0 ]; then
  PORT="$(grep -E '^RAG_HTTP_PORT=' "$ENV_FILE_PATH" 2>/dev/null | tail -1 | cut -d= -f2- | tr -d '\r' || true)"
  PORT="${PORT:-18080}"
  curl -sf "http://localhost:${PORT}/health" && echo || true

  "${DC[@]}" --env-file "$ENV_FILE_PATH" ps
fi
echo "部署完成"