# Expense Tracker — Frontend

React (Vite) SPA that talks to the Django backend from Weeks 1–2.

## Setup

```bash
cd frontend
npm install
npm run dev
```

Runs at `http://localhost:3000`. Make sure the Django backend is running
at `http://127.0.0.1:8000` (default `manage.py runserver` address) — the
API base URL is hardcoded in `src/api/client.js` for now.

## What's included

- `src/api/client.js` — Axios instance that attaches the JWT access token
  to every request and auto-refreshes it on a 401, so you don't get logged
  out just because an hour passed
- `src/context/AuthContext.jsx` — login/register/logout state, shared app-wide
- `src/components/PrivateRoute.jsx` — redirects to `/login` if not authenticated
- `src/pages/Login.jsx`, `Register.jsx` — auth screens
- `src/pages/Dashboard.jsx` — main screen: add expense, list expenses,
  trigger AI categorization per row

## Known limitations (intentional, for now)

- API base URL is hardcoded — move to an env var (`VITE_API_URL`) before deploying
- No pagination handling on the expense list yet (DRF's paginated response
  is read via `data.results`, but there's no "load more" UI)
- No edit-expense flow yet, only create/delete
- Styling is intentionally minimal — polish later once the core flow works end to end
