#!/usr/bin/env bash
# Serverda bir marta ishga tushiring: bash deploy/install-autoupdate.sh
# Shundan keyin GitHub'ga push qilingan yangi kod ~2 daqiqada o'zi o'rnatiladi.
set -euo pipefail
cd "$(dirname "$0")/.."
chmod +x deploy/autoupdate.sh
LINE="*/2 * * * * $PWD/deploy/autoupdate.sh >> $HOME/uno-autoupdate.log 2>&1"
( crontab -l 2>/dev/null | grep -vF "deploy/autoupdate.sh" || true; echo "$LINE" ) | crontab -
echo "O'rnatildi. Tekshirish: crontab -l"
echo "Jurnal: tail -f ~/uno-autoupdate.log"
