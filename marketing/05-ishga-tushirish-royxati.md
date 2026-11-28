# Reklamadan OLDIN qilinadigan ishlar

Tartib muhim: 1-bo'lim (nom va username) reklamadan oldin bo'lishi shart, chunki username o'zgarsa, eski havolalar ishlamay qoladi.

## 1. Botni qayta nomlash (BotFather)
**Nima uchun:** "UNO" nomi Mattel savdo belgisi. Reklamada ishlatilsa, shikoyat bilan bot/akkaunt bloklanishi mumkin.

@BotFather'da (har bir buyruqdan keyin botni tanlang):
| Buyruq | Nima yozasiz |
|---|---|
| `/setname` | `Karta Jangi` |
| `/setusername` | yangi username, `bot` bilan tugashi shart, masalan `karta_jangi_bot` (band bo'lsa boshqasini tanlang) |
| `/setuserpic` | `marketing/assets/avatar-640.png` rasmini yuboring |
| `/setabouttext` (≤120 belgi) | `Telegram'da bepul karta o'yini 🎴 Do'stlar bilan yoki botlarga qarshi o'yna!` |
| `/setdescription` (≤512 belgi) | pastdagi matn |

**Tavsiya etilgan tavsif (`/setdescription`):**
> Karta Jangi: Telegram ichida bepul karta o'yini 🎴
> • Do'stlar bilan xona yarating (6 kishigacha)
> • Botlarga qarshi mashq qiling
> • Daraja, tanga va reyting
> Boshlash uchun «Start» ni bosing. Maxfiylik: /maxfiylik

Buyruqlar ro'yxati va chat menyusidagi «O'ynash» tugmasini bot o'zi ishga tushganda o'rnatadi.

**Serverda yangi username'ni yozish** (taklif tugmasi uchun kerak). AWS terminalida:
```bash
cd ~/Unogame && nano .env     # BOT_USERNAME=yangi_username qatorini o'zgartiring (@ siz), Ctrl+O, Enter, Ctrl+X
bash deploy/update.sh         # qayta yig'adi
```
Brend nomi/chaqirig'i kodda `frontend/src/brand.js` (ilova ichida) va `.env` dagi `BRAND_NAME`, `BRAND_CALL` (bot matnlarida; standart: Karta Jangi / OXIRGI!). O'zgartirsangiz, ikkalasini bir xil qiling.

## 2. Havola (domen) va HTTPS
Hozir `13-50-111-177.sslip.io` ishlatilyapti. Bu vaqtincha manzil, ammo tomoshabin Telegram ichida manzilni ko'rmaydi, shuning uchun reklama boshlash mumkin. Lekin ishonchli ko'rinish va IP o'zgarishidan himoya uchun:
- **Elastic IP** ulang: AWS EC2 → Elastic IPs → Allocate → instansiyaga Associate. (Bo'lmasa, server to'xtatib yoqilsa IP o'zgaradi va ilova ochilmay qoladi.)
- Imkon bo'lsa **o'z domeningiz** (A yozuvi IP'ga). Keyin serverda `/etc/caddy/Caddyfile` dagi manzilni va `.env` dagi `WEBAPP_URL` ni yangilang, `sudo systemctl restart caddy` va `sudo docker compose up -d --force-recreate`.

## 3. Server tayyorligi
- **Zaxira nusxa (serverdan tashqariga):** baza har 6 soatda serverning o'zida nusxalanadi. Haftada bir marta o'z kompyuteringizga oling:
  `sudo docker compose cp uno:/app/backend/data/backups ./backups` va keyin `scp`/yuklab olish.
- **Monitoring:** UptimeRobot (bepul) ga `https://sizning-manzil/` ni qo'shing, o'chib qolsa telefonga xabar keladi.
- **Quvvat:** hozirgi server (t3.small) 30 kishilik sinovdan o'tgan. 100+ bir vaqtdagi o'yinchi bo'lsa, kuchliroq instansiyaga o'ting. Reklama kuni yangilamang: yangilash paytida 1–3 daqiqa "502" chiqadi.
- **Avtomatik yangilash:** reklama davrida uni vaqtincha o'chirish ham mumkin: `crontab -e` va autoupdate qatorini izohga oling, yangilashni jim vaqtda qo'lda (`bash deploy/update.sh`) qiling.

## 4. Huquqiy va maxfiylik
- `/maxfiylik` buyrug'i botda tayyor. To'liq matn: `maxfiylik-siyosati.md` (kanalingizga ham joylang).
- O'yinchi ma'lumotini o'chirishni so'rasa: admin botda `/ochir_foydalanuvchi ID` (uning ID'sini u `/id` bilan aytadi).
- Bu hujjat va shablonlar huquqiy maslahat emas. Jiddiy reklama oldidan mahalliy qonunlar (shaxsiy ma'lumotlar) va savdo belgisi bo'yicha mutaxassisga ko'rsating.
- Reklamada: pul yutuq va'da qilmang, "UNO" so'zini ishlatmang, o'yinchilar rasmini ruxsatsiz joylamang.

## 5. Sinov (3 ta akkauntdan)
- [ ] Yangi akkaunt `/start` bosadi → tugmalar chiqadi → "O'ynash" ochiladi.
- [ ] Majburiy obuna: kanalga a'zo emas akkauntga to'siq chiqadi, a'zo bo'lgach o'tadi.
- [ ] Botlar bilan o'yin boshdan oxirigacha o'ynaladi.
- [ ] Xona yaratish → do'st kod bilan kiradi → o'yin.
- [ ] Do'st taklifi: profildagi "Do'stni taklif qil" havolasi → yangi akkaunt kiradi, birinchi o'yinni tugatadi → ikkalasiga tanga tushadi, taklif qilganga botdan xabar keladi.
- [ ] Manba havolasi: `t.me/BOT_NOMI?start=src_test1` → botda `/admin` da "test1" ko'rinadi.
- [ ] Telefonda (iPhone va Android) ochilishi va tezligi.

## 6. Instagram profilini tayyorlash
- Akkauntni **Professional (Creator/Business)** qiling: Insights ko'rinadi.
- Profil rasmi: `assets/avatar-640.png`. Ism: `Karta Jangi | Telegram o'yin`.
- Bio va havola: `03-matnlar.md`, `04-start-havolalari.md`.
- 6–9 ta tayyor post/reel bilan boshlang (bo'sh profilga odam obuna bo'lmaydi): `assets/` dagi rasmlar + 2–3 reel.
- Highlights: "O'ynash", "Qoidalar", "Natijalar".

## 7. Ishga tushirish haftasi
**Dushanba:** profil tayyor, 3 ta post, 1-reel. **Seshanba–Juma:** har kuni 1 ta reel + 2–3 story, izohlarga javob. **Shanba:** do'stlar bilan "o'yin kechasi" (6 kishilik xona, videoga oling). **Yakshanba:** natijani tahlil qiling (`01-reja-30-kun.md`, 7-bo'lim) va keyingi haftani tanlang.
