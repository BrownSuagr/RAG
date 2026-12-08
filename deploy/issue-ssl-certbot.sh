#!/usr/bin/env bash
# Let's Encrypt 证书（域名需已解析到本机，且 80 端口可从公网访问）
#
# 用法（在 /opt/RAG 下，root）:
#   export SSL_EMAIL=you@globalyou.tech
#   sudo bash deploy/issue-ssl-certbot.sh
#
# 可选环境变量:
#   SSL_DOMAIN=rag.globalyou.tech
#   SSL_EMAIL=  # 必填，续期通知
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RAG_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
DOMAIN="${SSL_DOMAIN:-rag.globalyou.tech}"
EMAIL="${SSL_EMAIL:-}"
CERT_DIR="/etc/letsencrypt/live/${DOMAIN}"
NGINX_RAG="/etc/nginx/conf.d/rag.conf"
BOOTSTRAP="$SCRIPT_DIR/nginx/conf.d/rag-bootstrap-http.conf"
FULL_SSL="$SCRIPT_DIR/nginx/conf.d/rag.conf"

log() { echo "[ssl] $*"; }
die() { echo "[ssl] ERROR: $*" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] || die "请使用 root: sudo bash deploy/issue-ssl-certbot.sh"

if [ -z "$EMAIL" ]; then
  read -rp "Certbot 通知邮箱 (SSL_EMAIL): " EMAIL
fi
[ -n "$EMAIL" ] || die "必须提供 SSL_EMAIL"

if ! command -v certbot >/dev/null 2>&1; then
  if command -v dnf >/dev/null 2>&1; then
    dnf install -y certbot
  elif command -v yum >/dev/null 2>&1; then
    yum install -y certbot || yum install -y epel-release && yum install -y certbot
  elif command -v apt-get >/dev/null 2>&1; then
    apt-get update && apt-get install -y certbot
  else
    die "请先安装 certbot: https://certbot.eff.org/"
  fi
fi

if [ -f "${CERT_DIR}/fullchain.pem" ]; then
  log "证书已存在: ${CERT_DIR}/fullchain.pem"
  certbot certificates
  exit 0
fi

log "将短暂停止 Nginx，用 standalone 模式申请证书: ${DOMAIN}"
log "请确认 DNS 已指向本机，且云安全组放行 TCP 80"

if ! nginx -t >/dev/null 2>&1; then
  log "当前 Nginx 配置无效（常见于尚未签发证书），切换为临时 HTTP 配置"
  [ -f "$BOOTSTRAP" ] || die "缺少 $BOOTSTRAP"
  cp -f "$BOOTSTRAP" "$NGINX_RAG"
  nginx -t
  systemctl restart nginx || systemctl start nginx
fi

systemctl stop nginx

certbot certonly --standalone \
  -d "$DOMAIN" \
  --non-interactive --agree-tos \
  -m "$EMAIL" \
  --preferred-challenges http

# certbot 推荐项（不存在则生成）
if [ ! -f /etc/letsencrypt/options-ssl-nginx.conf ]; then
  curl -fsSL https://raw.githubusercontent.com/certbot/certbot/master/certbot-nginx/certbot_nginx/_internal/tls_configs/options-ssl-nginx.conf \
    -o /etc/letsencrypt/options-ssl-nginx.conf || true
fi
if [ ! -f /etc/letsencrypt/ssl-dhparams.pem ]; then
  openssl dhparam -out /etc/letsencrypt/ssl-dhparams.pem 2048
fi

[ -f "${CERT_DIR}/fullchain.pem" ] || die "签发失败，请查看 /var/log/letsencrypt/letsencrypt.log"

if [ -f "$FULL_SSL" ]; then
  log "写入 HTTPS 配置: $FULL_SSL"
  cp -f "$FULL_SSL" "$NGINX_RAG"
else
  warn "未找到 $FULL_SSL，请手动复制 rag.conf"
fi

nginx -t
systemctl start nginx
systemctl reload nginx

log "证书就绪:"
log "  fullchain: ${CERT_DIR}/fullchain.pem"
log "  privkey:   ${CERT_DIR}/privkey.pem"
log "续期: certbot renew --dry-run  (可加入 cron / systemd timer)"