# PROJECT RULES

- **Scope:** Indian intraday options-buying bot using Angel One SmartAPI.
- **Stack:** FastAPI, PostgreSQL, React + TypeScript, `localhost` only.
- **Modes:** `analysis` and `paper` modes only. **Never** write code that places, modifies, or cancels real orders.
- **Timezone:** All times in `Asia/Kolkata`.
- **Security:** Secrets only in `backend/.env`; never log or commit them.
- **Accuracy:** Check official docs; don't guess APIs or invent data.
