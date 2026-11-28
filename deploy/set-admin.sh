#!/usr/bin/env bash
# Bot adminlarini o'rnatish (serverda): bash deploy/set-admin.sh 123456789
# Bir nechta admin: bash deploy/set-admin.sh 123456789,987654321
# Telegram ID'ingizni bilish uchun botga /id deb yozing.
set -euo pipefail
cd "$(dirname "$0")/.."
IDS="${1:-}"
if ! [[ "$IDS" =~ ^[0-9]+(,[0-9]+)*$ ]]; then
  echo "Foydalanish: bash deploy/set-admin.sh 123456789[,987654321]   (faqat raqamlar; ID'ni botdagi /id buyrug'i beradi)"
  exit 1
fi
umask 077
{ grep -v '^ADMIN_IDS=' .env 2>/dev/null || true; echo "ADMIN_IDS=$IDS"; } > .env.new
mv .env.new .env
sudo docker compose up -d --force-recreate
sleep 4
sudo docker compose logs --tail 6
echo "Admin o'rnatildi: $IDS. Botga /admin deb yozing."
