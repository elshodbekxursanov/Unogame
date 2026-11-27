# UNO — Telegram Mini App

Python (FastAPI + aiogram) + React. Kartalar haqiqiy UNO kartalariga o'xshash (SVG). 2–6 o'yinchi, xonalar kod orqali, real vaqtda (WebSocket).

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

## Sinash
- Testlar: `cd backend && pytest`
- Telegramsiz: `DEV=1 uvicorn app:app` va `http://localhost:8000/?dev=1&id=1&name=Ali`, boshqa oynada `id=2&name=Vali`.
  (`DEV=1` ni productionda ishlatmang.)

## Tuzilma
- `backend/uno/engine.py` — o'yin qoidalari (Skip, Reverse, +2, Wild, +4, UNO jarimasi)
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
