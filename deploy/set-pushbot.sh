#!/usr/bin/env bash
# Surilish dueli botini ulash (serverda): bash deploy/set-pushbot.sh 123456:AAAA...
# Avval @BotFather da yangi bot yarating (/newbot), tokenni shu yerga bering.
# Keyin yangi botga kirib /start bosing. O'chirish: bash deploy/set-pushbot.sh off
set -euo pipefail
cd "$(dirname "$0")/.."
TOKEN="${1:-}"
umask 077
if [ "$TOKEN" = "off" ]; then
  { grep -v '^PUSH_BOT_TOKEN=' .env 2>/dev/null || true; } > .env.new
elif [[ "$TOKEN" =~ ^[0-9]+:[A-Za-z0-9_-]{30,}$ ]]; then
  { grep -v '^PUSH_BOT_TOKEN=' .env 2>/dev/null || true; echo "PUSH_BOT_TOKEN=$TOKEN"; } > .env.new
else
  echo "Foydalanish: bash deploy/set-pushbot.sh <bot-token>   (yoki: off)"
  exit 1
fi
mv .env.new .env
sudo docker compose up -d --force-recreate
sleep 4
sudo docker compose logs --tail 6
echo "Tayyor. Yangi surilish botiga kirib /start bosing."
