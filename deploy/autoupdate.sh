#!/usr/bin/env bash
# GitHub'da yangi commit bo'lsa, serverni o'zi yangilaydi. cron ishga tushiradi (deploy/install-autoupdate.sh).
# Xato bo'lsa, shu commit uchun qayta urinmaydi (yangi commit chiqquncha), eski versiya ishlashda qoladi.
set -euo pipefail
cd "$(dirname "$0")/.."
exec 9>/tmp/uno-autoupdate.lock
flock -n 9 || exit 0                      # oldingi yangilanish tugamagan bo'lsa, kutamiz

BRANCH=$(git rev-parse --abbrev-ref HEAD)
git fetch -q origin "$BRANCH"
NEW=$(git rev-parse "origin/$BRANCH")
[ "$(git rev-parse HEAD)" = "$NEW" ] && exit 0
FAILED=/tmp/uno-autoupdate.failed
[ -f "$FAILED" ] && [ "$(cat "$FAILED")" = "$NEW" ] && exit 0

echo "$(date '+%F %T') yangi versiya ${NEW:0:7}, yangilanmoqda"
if git merge --ff-only -q "origin/$BRANCH" && sudo docker compose up -d --build; then
  rm -f "$FAILED"
  echo "$(date '+%F %T') yangilandi: ${NEW:0:7}"
else
  echo "$NEW" > "$FAILED"
  echo "$(date '+%F %T') XATO: ${NEW:0:7} o'rnatilmadi, eski versiya ishlayapti. Yangi commit kutiladi"
  exit 1
fi
