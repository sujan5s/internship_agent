# InternAgent — Implementation Plan

Build order for the system defined in `ARCHITECTURE.md`. Read that file first; this file only
says **what to build in which order and how to know it's done**. Phases are strictly
sequential — each ends with acceptance criteria that must pass before the next begins.
Per the user's working preference: implement fast, verify at phase boundaries (the acceptance
checks below), don't add exhaustive per-step tests beyond what each phase lists.

**Golden rule for the whole build:** Internshala is the reference site. Everything
(orchestrator, LLM answering, screenshots, dashboard) reaches "working end-to-end" on
Internshala alone (Phases 0–6) before Naukri/Unstop adapters are written (Phase 7).

---

## Phase 0 — Scaffold & plumbing

- `backend/`: FastAPI app factory, `config.py` (pydantic-settings), async SQLite via
  SQLAlchemy 2.0, all models from ARCHITECTURE §4 created on startup, CORS for
  localhost:3000, `/api/health`.
- `scripts/gen_keys.py` → prints `JWT_SECRET` + Fernet `CRED_ENCRYPTION_KEY` for `.env`;
  write `.env.example` with every var: `JWT_SECRET, CRED_ENCRYPTION_KEY, GEMINI_API_KEY,
  LLM_MODEL=gemini-flash-latest, HEADLESS=false, DATABASE_URL`.
- `frontend/`: `create-next-app` (TS, Tailwind, App Router), `lib/api.ts` fetch wrapper,
  empty pages for all routes in ARCHITECTURE §2, sidebar layout.
- Root `.gitignore` (`backend/data/`, `.env`, `node_modules`, `.next`), `git init`, first commit.
- Playwright installed (`playwright install chromium`).

✅ **Done when:** `uvicorn app.main:app` serves `/api/health`; `npm run dev` renders the
sidebar shell; `app.db` is created with all tables.

## Phase 1 — Dashboard auth

- `security.py` (bcrypt + JWT), `deps.get_current_user`, auth router (register/login/me).
- Frontend login/register pages; JWT in localStorage; `(dashboard)` layout guard redirects
  to /login when unauthenticated; logout in sidebar.

✅ **Done when:** register → login → dashboard shell loads with user email shown; hitting a
protected API without token returns 401; refresh keeps you logged in.

## Phase 2 — Profile, resume, credentials (the seed data)

- Profile router + Profile page: all fields from ARCHITECTURE §4 incl. chips inputs for
  skills/domains and `extra_answers` (question→answer pairs UI).
- Resume upload: multipart endpoint → save file under `data/resumes/` → `resume_parser.py`
  (pypdf/python-docx) → store `parsed_text` → page shows extracted-text preview.
- Credentials router (Fernet encrypt on write, mask on read) + Credentials page with the three
  site cards. Skip "Test login" button until Phase 4 (needs adapter login) — render disabled.
- Settings model + router + page (apply cap, results cap, headless, dry_run).
- Tests: `security.py` round-trip (hash/verify, encrypt/decrypt), resume_parser on a fixture PDF.

✅ **Done when:** a real resume PDF uploads and its text preview is visibly correct; profile
saves and reloads; credentials save and GET returns masked password; pytest green.

## Phase 3 — Run skeleton: orchestrator, events, WebSocket (no real sites yet)

- `runs` + `run_events` models wired; runs router (start/status/cancel/resume) with the
  single-active-run 409 guard and the profile+resume+creds precondition check.
- `orchestrator.py` state machine + `events.py` EventBus (persist event → broadcast to WS).
- **MockSiteAdapter** implementing the Base ABC: fake login (2s sleep), fake search returning
  5 hardcoded listings, fake apply (sleep + generate a dummy screenshot PNG via Playwright on
  example.com). One mock site also emits an `action_required` once to exercise pause/resume.
- Frontend Home page: Start button, state stepper, live console via `lib/ws.ts`, counters,
  Resume banner, Stop button. Found Internships page reading `/api/internships`.

✅ **Done when:** clicking Start with mock adapter streams events live to the console,
pauses on action_required until Resume is clicked, finishes `completed`, Found page shows the
5 mock listings, a second Start during a run returns 409, Stop works.

## Phase 4 — Internshala adapter: login + search (first real site)

- `sites/internshala.py`: `SELECTORS`/`URLS` dicts up top; `login()` with storage_state reuse
  → credential login → CAPTCHA pause path; `search()` mapping `profile.preferred_domains` to
  Internshala category URLs, paginate to `max_results_per_site`, normalize listings.
- Wire real adapter into orchestrator behind a registry `{site: adapter_cls}`; enable the
  Credentials "Test login" button (spawns login-only Playwright job).
- Selector-discovery note for the implementer: selectors in this repo are best-effort until
  verified against the live site — verify each with a headful manual run, fix in the
  `SELECTORS` dict only.

✅ **Done when:** with real Internshala credentials, a run logs in (reusing session on the
second run without re-login), searches the user's domains, and the Found page fills with real
listings — statuses `found`; apply phase still skipped/no-op.

## Phase 5 — LLM client

- `llm.py` per ARCHITECTURE §7: Gemini `gemini-flash-latest`, JSON mode, backoff on 429,
  resolution order (seeded → structural → LLM), prompt contract verbatim, Groq fallback env.
- Test: mocked-transport unit tests for resolution order; one optional live smoke script
  `scripts/llm_smoke.py` that answers "Why should we hire you?" against the stored resume.

✅ **Done when:** smoke script returns a first-person, resume-grounded answer under the char
limit; structural questions (stipend/availability) answered with zero LLM calls; 429 path retries.

## Phase 6 — Internshala apply → the full one-click loop 🎯 (core milestone)

- `internshala.apply()`: open listing → Apply Now → fill cover letter (LLM, seeded base if
  present) → assessment questions loop (LLM per question, radio/checkbox via options mode) →
  availability radios from profile → resume attach if asked → **dry_run gate before final
  submit** → verify success marker → full-page screenshot → qa_log.
- Orchestrator apply phase: per-run cap, 20–45s randomized delays, per-listing error isolation,
  `applications` + `notifications` writes.
- Frontend: Successfully Applied page (screenshot grid + modal + qa_log expander),
  notification bell, first-run consent notice (ToS/account-risk acknowledgement).

✅ **Done when (THE demo):** one click on Start → real Internshala login → search → applies to
N listings (or dry-run fills them) → Applied page shows real screenshots + the answers given →
bell shows notifications → run row `completed` with correct stats.

## Phase 7 — Naukri & Unstop adapters

- Same pattern as Phase 4+6 per site, honoring ARCHITECTURE §5 per-site notes:
  - **Naukri:** storage_state-first login (OTP pause path), internship-filtered search,
    Easy-Apply chatbot Q&A loop via LLM; external-ATS redirects → `skipped_external` with
    the link recorded (never chase them).
  - **Unstop:** OTP pause path, internships listing + domain filters, multi-step apply wizard.
- Each adapter lands separately with its own headful verification run before the next starts.

✅ **Done when:** a single run with all three credential sets processes all three sites
sequentially, sites that fail login are skipped with a warning (run still completes), and the
Found/Applied pages mix all three sites' results with correct site badges.

## Phase 8 — Hardening & polish

- Failure screenshots to `data/screenshots/errors/` on any Playwright step failure.
- Run history page section (past runs + stats), `skipped_external` listings surfaced on Found
  page with "Apply manually" link-out.
- Empty/edge states: no credentials, resume parse produced <200 chars (warn: scanned PDF),
  Gemini key invalid (surface actionable error before run starts — preflight check).
- README.md: setup (keys, `playwright install`, both dev servers), the one-click walkthrough,
  and the ToS-risk disclaimer.

✅ **Done when:** killing the backend mid-run → restart marks the orphaned run `failed`
(startup sweep); all preflight errors are readable in the dashboard, not stack traces; README
setup works from a clean clone.

---

## Sanity notes for the implementing model

1. **Never parallelize site logins or applications** — the human can only solve one CAPTCHA at
   a time and parallel hammering risks account flags. Sequential everywhere.
2. **Selectors WILL be wrong on first write.** Phases 4/6/7 require live headful verification
   runs; treat selector fixes as expected work, contained to the `SELECTORS` dicts.
3. **Model name discipline:** `gemini-flash-latest`, never `gemini-2.5-flash` (404s for new
   keys); Gemini keys may start with `AQ.` — don't validate against `AIza`.
4. **Dry-run is the default for development.** Only flip `dry_run=false` deliberately.
5. Windows dev machine: PowerShell commands in README, `asyncio.WindowsProactorEventLoopPolicy`
   is required for Playwright subprocesses on Windows — set it in `main.py` at import time.
