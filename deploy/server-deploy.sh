#!/usr/bin/env bash
# 生产机一键部署（默认仓库目录 /opt/RAG）
# 用法:
#   bash deploy/server-deploy.sh              # 拉代码 + 重建 api + web
#   bash deploy/server-deploy.sh --no-pull     # 不 git pull，只重建 api + web
#   bash deploy/server-deploy.sh web           # 仅前端
#   bash deploy/server-deploy.sh api           # 仅后端
#   bash deploy/server-deploy.sh all           # 全栈 infra + api + web
#   bash deploy/server-deploy.sh nginx         # 同步 Nginx 配置并重载（需 root）
#   bash deploy/server-deploy.sh reindex       # Milvus 全量重建索引
#   bash deploy/server-deploy.sh status        # 容器与健康检查
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RAG_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$RAG_ROOT"

ENV_FILE="${ENV_FILE:-$RAG_ROOT/.env.production}"
DEPLOY="$SCRIPT_DIR/deploy.sh"
NGINX_CONF_SRC="$SCRIPT_DIR/nginx/conf.d/rag.conf"
NGINX_ALLOW_SRC="$SCRIPT_DIR/nginx/conf.d/rag-allowlist.conf.example"
NGINX_CONF_DST="/etc/nginx/conf.d/rag.conf"
NGINX_ALLOW_DST="/etc/nginx/conf.d/rag-allowlist.conf"

RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'

log() { echo -e "${GREEN}[deploy]${NC} $*"; }
warn() { echo -e "${RED}[warn]${NC} $*"; }

die() {
  warn "$*"
  exit 1
}

[ -f "$ENV_FILE" ] || die "缺少 $ENV_FILE，请先 cp .env.production.example .env.production 并编辑"
[ -x "$DEPLOY" ] || chmod +x "$DEPLOY" 2>/dev/null || true
[ -f "$DEPLOY" ] || die "未找到 $DEPLOY"

RAG_HTTP_PORT="$(grep -E '^RAG_HTTP_PORT=' "$ENV_FILE" 2>/dev/null | tail -1 | cut -d= -f2- | tr -d '\r' || true)"
RAG_HTTP_PORT="${RAG_HTTP_PORT:-18080}"

NO_PULL=false
EXTRA_ARGS=()
CMD="${1:-release}"

shift || true
while [ $# -gt 0 ]; do
  case "$1" in
    --no-pull) NO_PULL=true ;;
    --no-cache) EXTRA_ARGS+=(--no-cache) ;;
    -h|--help)
      sed -n '2,12p' "$0"
      exit 0
      ;;
    *)
      warn "未知参数: $1"
      exit 1
      ;;
  esac
  shift
done

pull_flag=()
$NO_PULL && pull_flag=(--no-pull)

deploy_services() {
  # shellcheck disable=SC2086
  bash "$DEPLOY" "${pull_flag[@]}" "${EXTRA_ARGS[@]}" "$@"
}

cmd_nginx() {
  [ "$(id -u)" -eq 0 ] || die "nginx 子命令请用 root: sudo bash deploy/server-deploy.sh nginx"
  [ -f "$NGINX_CONF_SRC" ] || die "缺少 $NGINX_CONF_SRC"
  if [ ! -f "$NGINX_ALLOW_DST" ]; then
    warn "未找到 $NGINX_ALLOW_DST，从示例复制（请编辑填入 allow IP 后再 reload）"
    cp "$NGINX_ALLOW_SRC" "$NGINX_ALLOW_DST"
  fi
  cp "$NGINX_CONF_SRC" "$NGINX_CONF_DST"
  log "已写入 $NGINX_CONF_DST"
  nginx -t
  systemctl reload nginx
  log "Nginx 已重载"
}

cmd_status() {
  if docker compose version >/dev/null 2>&1; then
    DC=(docker compose -f "$SCRIPT_DIR/docker-compose.yml" --project-directory "$RAG_ROOT")
  else
    DC=(docker-compose -f "$SCRIPT_DIR/docker-compose.yml" --project-directory "$RAG_ROOT")
  fi
  "${DC[@]}" --env-file "$ENV_FILE" ps
  echo "---"
  curl -sf "http://127.0.0.1:${RAG_HTTP_PORT}/health" && echo || warn "health 检查失败 (127.0.0.1:${RAG_HTTP_PORT})"
  echo "---"
  log "应用日志: tail -f $RAG_ROOT/data/logs/app.log"
  log "路由日志: tail -f $RAG_ROOT/data/logs/route.log"
}

case "$CMD" in
  release|"")
    log "目录: $RAG_ROOT"
    deploy_services rag-api rag-web
    cmd_status
    ;;
  web)
    deploy_services rag-web
    cmd_status
    ;;
  api)
    deploy_services rag-api
    cmd_status
    ;;
  all)
    deploy_services all
    cmd_status
    ;;
  reindex)
    deploy_services --reindex
    ;;
  nginx)
    cmd_nginx
    ;;
  status)
    cmd_status
    ;;
  *)
    die "未知命令: $CMD （可用: release | web | api | all | reindex | nginx | status）"
    ;;
esac

log "完成。访问: https://rag.globalyou.tech/ （需 Nginx + 白名单已配置）"