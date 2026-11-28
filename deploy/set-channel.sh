#!/usr/bin/env bash
# Majburiy obuna kanallarini o'rnatish yoki o'chirish (serverda):
#   bash deploy/set-channel.sh @kanalim
#   bash deploy/set-channel.sh @kanal1,@kanal2
#   bash deploy/set-channel.sh -1001234567890|https://t.me/+havola     (yopiq kanal)
#   bash deploy/set-channel.sh ""                                       (o'chirish)
# Bot shu kanal(lar)da ADMIN bo'lishi shart, aks holda a'zolikni tekshira olmaydi.
# ESLATMA: admin botda /kanal_qosh yoki /kanal_ochir ishlatgan bo'lsa, bazadagi ro'yxat .env dagidan ustun turadi.
# Bunda kanallarni botning o'zida boshqaring (qulayroq).
set -euo pipefail
cd "$(dirname "$0")/.."
VAL="${1-}"
umask 077
{ grep -v '^REQUIRED_CHANNELS=' .env 2>/dev/null || true; echo "REQUIRED_CHANNELS=$VAL"; } > .env.new
mv .env.new .env
sudo docker compose up -d --force-recreate
sleep 4
sudo docker compose logs --tail 6
if [ -n "$VAL" ]; then echo "Majburiy obuna yoqildi: $VAL"; else echo "Majburiy obuna o'chirildi"; fi
