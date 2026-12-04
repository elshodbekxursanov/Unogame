# Karta Jangi: Telegram Mini App

Python (FastAPI + aiogram) + React. Kartalar SVG bilan chizilgan. 2–8 o'yinchi, xonalar kod orqali, real vaqtda (WebSocket).

## Ishga tushirish
1. @BotFather da bot yarating, tokenni oling.
2. `cp backend/.env.example backend/.env` va to'ldiring (`BOT_TOKEN`, `WEBAPP_URL` — HTTPS, masalan `cloudflared tunnel --url http://localhost:8000`).
3. Frontend:
   ```
   cd frontend && npm install && VITE_BOT_USERNAME=your_bot npm run build
   ```
4. Backend:
   ```
   cd backend && pip install -r requirements.txt && uvicorn app:app --port 8000
   ```
   Bot ham shu jarayonda ishga tushadi. Telegramda botga `/start` yuboring.

## O'yin
Ekranlar: yuklanish, bosh sahifa (daraja va tangalar), ochiq xonalar ro'yxati, xona yaratish (nom, 2–8 o'yinchi, ochiq/yopiq), o'yin stoli, g'alaba oynasi, profil, reyting, sozlamalar (tovush, vibratsiya).
Statistika (g'alaba, o'yin, seriya, tanga, XP) SQLite'da saqlanadi (`DB_PATH`, standart `backend/data/uno.db`; Docker'da `uno-data` hajmida).
Mukofot: g'alaba +100 tanga / +120 XP, qatnashgan +20 / +40; o'yindan chiqib ketgan mukofot olmaydi. Do'konsiz: tangalar hozircha faqat yig'iladi. 2v2 rejimi hali yo'q.
- **⚡ Tez o'yin** — tasodifiy o'yinchilar bilan: 5 kishi yig'ilishi bilan xona o'zi boshlanadi. 30 kishi bir vaqtda kirsa, 6 ta alohida xona hosil bo'ladi.
- **👥 Do'stlar bilan** — xona kodi yoki Telegram taklif havolasi orqali (8 kishigacha).
- Qoidalar (klassik karta o'yini): +4 faqat qo'lda hozirgi rangdagi karta bo'lmaganda tashlanadi; bitta karta qolganda «OXIRGI!» demagan o'yinchini boshqalar "✋ ushlash" tugmasi bilan ushlaydi (+2 karta jarima).
- Har yurishga 40 soniya. Vaqtida yurmagan yoki uzilib qolgan o'yinchi o'rniga server avtomatik yuradi, qaytib kirsa o'yin davom etadi.
- Sozlamalar (ixtiyoriy, `.env`): `TURN_SECONDS` (40), `AWAY_SECONDS` (2), `GRACE_SECONDS` (120).

## 💪 Push-up dueli (push-up)
Bosh sahifadagi «Push-up dueli» tugmasi yoki botda `/pushup`. Telefon kamerasi (MediaPipe Pose, brauzerda ishlaydi, video serverga yuborilmaydi) tirsak burchagidan takrorlarni sanaydi; 30 soniyada serverdagi «Boss»dan ko'proq qilgan yutadi. ELO va liga (Rookie → Vanguard → Elite → Master → Legend), g'alaba +40 tanga/+60 XP, yutqazish +10/+20; kuniga 10 ta duel mukofot beradi. Server natijani faqat 30 soniya o'tgach qabul qiladi, takrorlar soni 70 bilan cheklangan.
**1vs1 (odam bilan):** lobbida «Raqib qidirish» (tez, bir xil tikishdagi raqib bilan), «Xona yaratish» (5 harfli kod yoki Telegram taklif havolasi) va kod bilan kirish. Tikish Uno bilan bir xil (0/100/400/800/2000): ikkalasi «Tayyorman» bosganda tanga yechiladi, g'olib ikkalasini oladi (yutuq pulga yechilmaydi), durangda qaytariladi. Takrorlar raqibga jonli ko'rinadi; server vaqtni nazorat qiladi (`backend/uno/duel.py`). Uzilib qolgan o'yinchi hisobi o'sha paytdagicha qoladi.
**FIT DUEL (pro):** qora dizayn, 3 ta mashq (otjimaniya, o'tirib-turish, sakrash; har birining rekordi alohida, ELO va liga umumiy), 1vs1 uchun ochiq xonalar ro'yxati, kunlik topshiriqlar (`fit3`, `fitwin`; Mukofotlar ekranida ham ko'rinadi) va haftalik reyting (jami takrorlar). O'tirib-turish va sakrash uchun telefonni 2 metr narida qo'ying.
Model `frontend/public/models/`, wasm esa `npm run build` paytida `node_modules`dan nusxalanadi (CDN kerak emas). Mantiq: `backend/uno/pushup.py`, `frontend/src/Pushup.jsx`, `frontend/src/repCounter.js`.

## Sinash
- Testlar: `cd backend && pytest` (jumladan 30 ta o'yinchi bir vaqtda kirib, 6 ta xonada o'ynashi)
- Telegramsiz: `DEV=1 uvicorn app:app` va `http://localhost:8000/?dev=1&id=1&name=Ali`, boshqa oynada `id=2&name=Vali`.
  (`DEV=1` ni productionda ishlatmang.)

## Tuzilma
- `backend/uno/engine.py` — o'yin qoidalari (Skip, Reverse, +2, Wild, +4, oxirgi-karta jarimasi)
- `backend/uno/rooms.py`, `app.py` — xonalar va WebSocket; `uno/auth.py` — Telegram initData tekshiruvi
- `backend/bot.py` — `/start [KOD]` → "O'ynash" tugmasi
- `frontend/` — React UI

## Docker
```
cp .env.example .env     # BOT_TOKEN, BOT_USERNAME, WEBAPP_URL ni to'ldiring
docker compose up -d --build
```
Server `8000` portda ishlaydi. Telegram uchun uni HTTPS orqasiga qo'ying (Caddy, nginx yoki `cloudflared tunnel --url http://localhost:8000`).
`BOT_USERNAME` o'zgarsa, qayta `--build` qiling.

## Serverga o'rnatish (Ubuntu 24.04, AWS EC2 va boshqalar)
Xavfsizlik guruhida 22, 80 va 443 portlarni oching. Serverga SSH bilan kirib:
```
git clone -b ccr-864d12b2-3e42hm https://github.com/elshodbekxursanov/Unogame.git
cd Unogame && bash deploy/setup.sh
```
Skript Docker va Caddy'ni o'rnatadi, `.env` yaratadi va HTTPS'ni sozlaydi. Domen bo'lmasa, `IP.sslip.io` ishlatiladi (masalan `13-50-111-177.sslip.io`). IP o'zgarmasligi uchun Elastic IP ulang.

## Botlar, onlayn va ishonchlilik
- **Botlar:** «🤖 Botlar bilan o'ynash» (1–5 bot) yoki xona egasidagi «Bot qo'shish». Botlar o'z navbatida o'ynaydi, ba'zan «OXIRGI!» deyishni unutadi, odam demasa ushlab oladi. Botlarga qarshi o'yin reytingga ta'sir qilmaydi, mukofoti kam (g'alaba +40 tanga/+60 XP, qatnashish +10/+20) va profilda alohida («Botlarga qarshi») hisoblanadi.
- **Onlayn ko'rsatkichlar** (bosh sahifa va ochiq xonalar): nechta o'yinchi onlayn, nechtasi o'yinda, nechta ochiq xona bor.
- **Aloqa uzilsa** ilova o'zi qayta ulanadi (1, 2, 4, 8 soniya oralig'ida), o'yinchi o'z xonasiga qaytadi. Uzilgan o'yinchiga 15 soniya muhlat beriladi, undan keyin uning o'rniga avtomatik yuriladi.
- **Zaxira nusxa:** har 6 soatda baza `backups/` papkasiga (`uno-YYYYMMDD-HHMMSS.db`) nusxalanadi, oxirgi 20 tasi saqlanadi. Bu bir xil diskda, shuning uchun muhim nusxani serverdan tashqariga ham oling:
  `sudo docker compose cp uno:/app/backend/data/backups ./backups && scp -r ./backups kompyuteringiz:`
- **Cheklovlar:** bitta ulanishdan sekundiga ~20 xabar, xabar hajmi 4 KB, serverda ko'pi bilan 300 xona.
- **Bot buyruqlari:** `/start`, `/play`, `/bots`, `/rules`, `/help` va chat menyusidagi «O'ynash» tugmasi.
- **Sozlamalar (`.env`, ixtiyoriy):** `TURN_SECONDS` (40), `DISCONNECT_SECONDS` (15), `AWAY_SECONDS` (2), `BOT_DELAY` (1.8,2.8), `BACKUP_HOURS` (6, 0 = o'chirish), `BACKUP_KEEP` (20).
- **Yangilash (server):** `bash deploy/update.sh`

## Avtomatik yangilash (git push → server)
Serverda bir marta: `cd ~/Unogame && git pull && bash deploy/install-autoupdate.sh`
Shundan keyin GitHub'dagi branchga yuklangan yangi kod ~2 daqiqada o'zi o'rnatiladi (cron har 2 daqiqada tekshiradi). Jurnal: `tail -f ~/uno-autoupdate.log`.
Yig'ish xato bersa, eski versiya ishlashda qoladi va o'sha commit uchun qayta urinilmaydi. Server qaysi branchda bo'lsa, o'shani kuzatadi.

## Majburiy kanal obunasi (botdan boshqariladi)
**Eng qulay yo'l: botning o'zida.** Bir marta admin ID'ni o'rnating: botga `/id` yozing, ID'ingizni oling, serverda `bash deploy/set-admin.sh ID` ni bajaring. Keyin botda:
- `/kanal_qosh @kanal` (yoki `/kanal_qosh https://t.me/kanal`): kanalni qo'shadi (yopiq kanal: `/kanal_qosh -100123… https://t.me/+havola`; havola bermasangiz, bot o'zi yaratadi). Bot kanalni **tekshiradi** (topiladimi, bot unda adminmi).
- `/kanal_ochir @kanal` yoki `/kanal_ochir 2`: olib tashlaydi. `/kanallar`: ro'yxat. `/admin`: panel (foydalanuvchilar soni, onlayn, kanallar).
- Kanaldan biror postni botga yo'llasangiz (forward) yoki ochiq kanal havolasini oddiy xabar qilib yuborsangiz, bot tayyor qo'shish buyrug'ini ko'rsatadi.
- O'zgarish **darhol** kuchga kiradi (qayta ishga tushirish shart emas), ro'yxat bazada saqlanadi.
Kanalni server terminalidan boshqarish (`deploy/set-channel.sh`) ham mumkin, lekin bot orqali saqlangan ro'yxat undan ustun turadi.

Quyida umumiy ma'lumot:
O'ynashdan oldin foydalanuvchi sizning kanal(lar)ingizga obuna bo'lishi shart bo'ladi: botda ham (`/start`, `/play`, `/bots`), ilovada ham (server tekshiradi, havolani to'g'ridan-to'g'ri ochib o'tib bo'lmaydi).
1. **Botni kanalga ADMIN qiling** (kanal → Administratorlar → botni qo'shing; boshqa huquq shart emas). Bo'lmasa, bot a'zolikni tekshira olmaydi.
2. Serverda: `bash deploy/set-channel.sh @kanalim` (bir nechta: `@k1,@k2`; yopiq kanal: `-1001234567890|https://t.me/+havola`; o'chirish: `bash deploy/set-channel.sh ""`).
3. Boshqa akkauntdan tekshiring: kanalga obuna bo'lmagan odamga «Kanalga obuna bo'ling» chiqishi kerak.

Qoidalari: obuna bo'lganlar natijasi 5 daqiqa eslab qolinadi, kanalni tark etgan odam keyingi kirishda yana to'siladi. Agar bot kanalda admin emas bo'lsa yoki kanal topilmasa, foydalanuvchilar to'silmaydi (xato jurnalga yoziladi: `sudo docker compose logs | grep kanal`), shunda noto'g'ri sozlash botni butunlay to'xtatib qo'ymaydi.

## Reklama paketi
`marketing/` papkasida Instagram, TikTok va YouTube reklamasi uchun hamma narsa: 30 kunlik reja, 12 ta reel stsenariysi, tayyor matnlar, kuzatuv havolalari, ishga tushirish ro'yxati, tayyor rasm va video (`marketing/README.md`).
- **Manbani hisoblash:** `https://t.me/BOT?start=src_NOM` havolasi bilan kirganlar botda `/admin` → "Manbalar" da ko'rinadi.
- **Do'st taklifi:** profildagi "Do'stni taklif qil" havolasi (`?start=ref_ID`). Taklif qilingan odam birinchi o'yinini tugatsa, taklif qiluvchi +200 🪙, yangi o'yinchi +100 🪙 oladi (bir kishi 50 tagacha taklif uchun mukofot oladi).
- **Brend:** nom, logotip yozuvi va «oxirgi karta» chaqirig'i `frontend/src/brand.js` da; bot matnlari `BRAND_NAME`, `BRAND_CALL` (`.env`).
- **Maxfiylik:** `/maxfiylik`; admin: `/ochir_foydalanuvchi ID`.

**Fit do'kon va turnir:** lobbidagi 🛍 tugmasi — skelet rangi va liga qalqoni (faqat tashqi ko'rinish, o'yin natijasiga ta'sir qilmaydi). «Haftalik turnir»: hafta davomida jami takrorlar bo'yicha TOP-3 hafta tugagach avtomatik sovrin oladi (`FIT_PRIZES`, standart 1500/1000/500 tanga, pulga yechilmaydi; kamida 3 duel, kuniga 20 duel hisoblanadi). Mashqlar: Otjimaniya / O'tirib-turish / Sakrash — uz, ru, en tillarida.
