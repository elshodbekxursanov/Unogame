#!/usr/bin/env bash
# Ubuntu 24.04 serverga o'rnatish (Docker + Caddy HTTPS). Serverda ishga tushiring:
#   git clone -b ccr-864d12b2-3e42hm https://github.com/elshodbekxursanov/Unogame.git
#   cd Unogame && bash deploy/setup.sh
set -euo pipefail
cd "$(dirname "$0")/.."

read -rsp "BotFather tokeni (yozganingiz ko'rinmaydi): " BOT_TOKEN; echo
read -rp "Bot username (@ belgisisiz): " BOT_USERNAME
BOT_USERNAME=${BOT_USERNAME#@}   # @ yozilgan bo'lsa, olib tashlaymiz

IP=$(curl -fsS https://checkip.amazonaws.com | tr -d '\n')
DEFAULT_DOMAIN="${IP//./-}.sslip.io"   # domen bo'lmasa: IP'ga yo'naltirilgan bepul nom
read -rp "Domen [$DEFAULT_DOMAIN]: " DOMAIN
DOMAIN=${DOMAIN:-$DEFAULT_DOMAIN}

if ! command -v docker >/dev/null; then
  curl -fsSL https://get.docker.com | sudo sh
  sudo usermod -aG docker "$USER"
fi
if ! command -v caddy >/dev/null; then
  sudo apt-get update -y
  sudo apt-get install -y caddy
fi

umask 077
cat > .env <<ENV
BOT_TOKEN=$BOT_TOKEN
BOT_USERNAME=$BOT_USERNAME
WEBAPP_URL=https://$DOMAIN
ENV

sudo docker compose up -d --build

printf '%s {\n    reverse_proxy localhost:8000\n}\n' "$DOMAIN" | sudo tee /etc/caddy/Caddyfile >/dev/null
sudo systemctl restart caddy

echo
echo "Tayyor. Brauzerda oching: https://$DOMAIN"
echo "Loglar: sudo docker compose logs -f"
echo "Telegram'da botingizga /start yuboring."
