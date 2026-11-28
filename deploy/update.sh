#!/usr/bin/env bash
# Serverda yangi versiyani o'rnatish: bash deploy/update.sh
# Statistika bazasi (uno-data hajmi) saqlanadi; davom etayotgan o'yinlar uziladi.
set -euo pipefail
cd "$(dirname "$0")/.."
git pull --ff-only
sudo docker compose up -d --build
sleep 4
sudo docker compose logs --tail 10
echo
echo "Yangilandi. Telegram'da botga /start yuborib tekshiring."
