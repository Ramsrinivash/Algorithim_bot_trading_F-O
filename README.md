# Intraday Options-Buying Bot (PAPER Mode)

Indian intraday options-buying bot using Angel One SmartAPI, FastAPI, PostgreSQL, and React + TypeScript.
Runs in **Analysis** and **PAPER** modes only (`localhost` only).

---

## 1. Setup (First Time)
1. **Backend:**
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   copy .env.example .env
   ```
   Edit `backend\.env` and add your `SMARTAPI_API_KEY`, `SMARTAPI_CLIENT_ID`, `SMARTAPI_PIN`, `SMARTAPI_TOTP_SECRET`, `DATABASE_URL`, and optional `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` / `DASHBOARD_PASSWORD`.
2. **Frontend:**
   ```powershell
   cd frontend
   npm install
   ```

---

## 2. Start the App
1. **Start Backend** (in terminal 1):
   ```powershell
   cd backend
   .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
   ```
2. **Start Frontend** (in terminal 2):
   ```powershell
   cd frontend
   npm run dev
   ```
3. Open `http://localhost:5173` in your browser.

---

## 3. Stop the App
- Press `Ctrl + C` in both the backend and frontend terminals.
- To immediately flatten all paper positions and block new entries, click **KILL SWITCH** in the dashboard.

---

## 4. Backup PostgreSQL Database
```powershell
pg_dump -U postgres -d trading_bot -F c -f trading_bot_backup.dump
```

---

## 5. Run Tests
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
