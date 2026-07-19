# InternAgent — one-click internship application agent

Automates applying to internships on Internshala, Naukri, and Unstop from a local dashboard:
upload resume + profile once, store site credentials, press Start → the agent logs in,
searches, applies (LLM-answered forms), screenshots each success, and notifies the user.

## Read these before writing any code
1. `docs/ARCHITECTURE.md` — locked stack, repo layout, data model, adapter contract,
   orchestrator state machine, LLM prompt contract, API surface, guardrails.
2. `docs/IMPLEMENTATION_PLAN.md` — strict phase order with acceptance criteria.
   Follow phases sequentially; do not skip acceptance checks.

## Hard rules (from the architecture — do not re-decide)
- Stack: Next.js 14 + Tailwind (frontend :3000) / FastAPI + SQLAlchemy async + SQLite
  (backend :8000) / Playwright Python (Chromium) / Gemini via `google-genai`.
- LLM model: **`gemini-flash-latest`** — never hardcode `gemini-2.5-flash` (404 for new keys).
  Gemini keys may be prefixed `AQ.` — that's valid.
- Site passwords: Fernet-encrypted at rest, never returned by the API.
- Site actions are sequential, never parallel; human-solves-CAPTCHA pause/resume, no bypassing.
- Dry-run mode defaults ON during development.
- Windows host: set `asyncio.WindowsProactorEventLoopPolicy` in `backend/app/main.py`
  (Playwright subprocess requirement); README commands in PowerShell syntax.

## Run
- Backend: `cd backend; uvicorn app.main:app --reload` (needs `.env` from `.env.example`,
  keys via `python scripts/gen_keys.py`, and `playwright install chromium`)
- Frontend: `cd frontend; npm run dev`
