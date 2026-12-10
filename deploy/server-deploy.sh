#!/usr/bin/env bash
# 生产机一键部署（默认仓库目录 /opt/RAG）
# 用法:
#   bash deploy/server-deploy.sh                    # 拉代码 + 重建 api + web
#   bash deploy/server-deploy.sh --no-pull           # 不 git pull
#   bash deploy/server-deploy.sh web --no-pull       # 仅前端
#   bash deploy/server-deploy.sh api                 # 仅后端
#   bash deploy/server-deploy.sh all                 # 全栈
#   sudo bash deploy/server-deploy.sh nginx          # 同步 Nginx（需证书已存在）
#   bash deploy/server-deploy.sh reindex --no-pull
#   bash deploy/server-deploy.sh status
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RAG_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$RAG_ROOT"

ENV_FILE="${ENV_FILE:-$RAG_ROOT/.env.production}"
DEPLOY="$SCRIPT_DIR/deploy.sh"
NGINX_CONF_SRC="$SCRIPT_DIR/nginx/conf.d/rag.conf"
NGINX_ALLOW_SRC="$SCRIPT_DIR/nginx/snippets/rag-allowlist.conf.example"
NGINX_CONF_DST="/etc/nginx/conf.d/rag.conf"
NGINX_ALLOW_DST="/etc/nginx/snippets/rag-allowlist.conf"
# 旧路径在 conf.d 下会被 http { include conf.d/*.conf } 加载，deny all 会作用到其他站点
NGINX_ALLOW_OLD="/etc/nginx/conf.d/rag-allowlist.conf"
SSL_CERT="/etc/letsencrypt/live/rag.globalyou.tech/fullchain.pem"

RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'

log() { echo -e "${GREEN}[deploy]${NC} $*"; }
warn() { echo -e "${RED}[warn]${NC} $*"; }

die() {
  warn "$*"
  exit 1
}

usage() { sed -n '2,12p' "$0"; }

[ -f "$ENV_FILE" ] || die "缺少 $ENV_FILE，请先 cp .env.production.example .env.production 并编辑"
[ -f "$DEPLOY" ] || die "未找到 $DEPLOY"
chmod +x "$DEPLOY" 2>/dev/null || true

RAG_HTTP_PORT="$(grep -E '^RAG_HTTP_PORT=' "$ENV_FILE" 2>/dev/null | tail -1 | cut -d= -f2- | tr -d '\r' || true)"
RAG_HTTP_PORT="${RAG_HTTP_PORT:-18080}"

NO_PULL=false
EXTRA_ARGS=()
CMD="release"

while [ $# -gt 0 ]; do
  case "$1" in
    --no-pull) NO_PULL=true ;;
    --no-cache) EXTRA_ARGS+=(--no-cache) ;;
    release|web|api|all|reindex|nginx|status) CMD="$1" ;;
    -h|--help) usage; exit 0 ;;
    *) die "未知参数: $1 （示例: bash deploy/server-deploy.sh --no-pull）" ;;
  esac
  shift
done

deploy_services() {
  local -a args=()
  if $NO_PULL; then
    args+=(--no-pull)
  fi
  if [ "${#EXTRA_ARGS[@]}" -gt 0 ]; then
    args+=("${EXTRA_ARGS[@]}")
  fi
  if [ "$#" -gt 0 ]; then
    args+=("$@")
  fi
  bash "$DEPLOY" "${args[@]}"
}

cmd_nginx() {
  [ "$(id -u)" -eq 0 ] || die "nginx 子命令请用 root: sudo bash deploy/server-deploy.sh nginx"
  [ -f "$NGINX_CONF_SRC" ] || die "缺少 $NGINX_CONF_SRC"
  mkdir -p /etc/nginx/snippets
  if [ ! -f "$NGINX_ALLOW_DST" ]; then
    if [ -f "$NGINX_ALLOW_OLD" ]; then
      mv "$NGINX_ALLOW_OLD" "$NGINX_ALLOW_DST"
      log "白名单已移出 conf.d: $NGINX_ALLOW_DST"
    else
      warn "未找到 $NGINX_ALLOW_DST，从示例复制（请编辑填入 allow IP）"
      cp "$NGINX_ALLOW_SRC" "$NGINX_ALLOW_DST"
    fi
  elif [ -f "$NGINX_ALLOW_OLD" ]; then
    rm -f "$NGINX_ALLOW_OLD"
    log "已删除 $NGINX_ALLOW_OLD（避免 deny all 作用到其他站点）"
  fi
  if [ ! -f "$SSL_CERT" ]; then
    die "证书不存在: $SSL_CERT\n请先: export SSL_EMAIL=你的邮箱 && sudo bash deploy/issue-ssl-certbot.sh\n或临时 HTTP: cp $SCRIPT_DIR/nginx/conf.d/rag-bootstrap-http.conf $NGINX_CONF_DST"
  fi
  cp -f "$NGINX_CONF_SRC" "$NGINX_CONF_DST"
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
  "${DC[@]}" --env-file "$ENV_FILE" ps || true
  echo "---"
  curl -sf "http://127.0.0.1:${RAG_HTTP_PORT}/health" && echo || warn "health 失败 (127.0.0.1:${RAG_HTTP_PORT})"
  echo "---"
  log "应用日志: tail -f $RAG_ROOT/data/logs/app.log"
  log "路由日志: tail -f $RAG_ROOT/data/logs/route.log"
}

case "$CMD" in
  release)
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
    die "未知命令: $CMD"
    ;;
esac

log "完成。站点: https://rag.globalyou.tech/"