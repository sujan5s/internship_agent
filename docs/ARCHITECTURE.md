# InternAgent — Architecture & Working Document

One-click internship application agent. The user logs into a local dashboard, uploads their
resume and profile details once, stores their Internshala / Naukri / Unstop credentials, and
presses **Start**. The agent then logs into all three sites, searches internships matching the
user's domain, lists them in the dashboard, applies to each one automatically (filling forms
and answering free-text questions with an LLM grounded on the resume), captures a success
screenshot per application, and notifies the user.

> Companion doc: `IMPLEMENTATION_PLAN.md` (phased build order with acceptance criteria).

---

## 1. Tech stack (locked decisions)

| Layer | Choice | Why |
|---|---|---|
| Frontend | **Next.js 14 (App Router) + Tailwind CSS**, TypeScript | User's primary stack; static-export not needed, runs as dev/standalone server talking to FastAPI |
| Backend | **Python 3.11+ / FastAPI** | User's primary backend stack; async-native, pairs with Playwright |
| Browser automation | **Playwright (Python, Chromium)** | Robust selectors, `storage_state` session reuse, screenshots, headful mode for human-in-the-loop |
| Database | **SQLite** via SQLAlchemy 2.0 (async) | Single-user local app; zero setup. All FKs on. File: `backend/data/app.db` |
| LLM | **Google Gemini free tier — model alias `gemini-flash-latest`** via `google-genai` SDK | Best free option: generous free tier, good reasoning, JSON mode. **Do NOT hardcode `gemini-2.5-flash`** — it 404s for new keys. New keys may be prefixed `AQ.` (valid, don't reject). Optional fallback: Groq free tier (`llama-3.3-70b-versatile`) behind the same interface |
| Dashboard auth | JWT (HS256) access token, bcrypt password hash | Single-user, local — simple is correct |
| Site credential storage | **Fernet symmetric encryption** (`cryptography`), key in `.env` (`CRED_ENCRYPTION_KEY`) | Never store site passwords in plaintext |
| Job execution | **asyncio background task inside the FastAPI process** + run-state machine in DB | No Redis/Celery; one run at a time is enforced |
| Live updates | **WebSocket** `/ws/runs/{run_id}` (fallback: dashboard polls `GET /runs/{id}` every 2s) | Live log + state for the Run page |
| Resume parsing | `pypdf` (PDF) + `python-docx` (DOCX) → plain text stored in DB | LLM consumes text, not the file |
| Screenshots | PNG files in `backend/data/screenshots/`, served by FastAPI `StaticFiles` at `/screenshots/*` | DB stores relative path only |

**Ports:** frontend `http://localhost:3000`, backend `http://localhost:8000`. CORS allows 3000.

---

## 2. Repository layout

```
internship_agent/
├── CLAUDE.md                     # pointer to docs, run commands, conventions
├── docs/
│   ├── ARCHITECTURE.md           # this file
│   └── IMPLEMENTATION_PLAN.md
├── backend/
│   ├── .env.example              # JWT_SECRET, CRED_ENCRYPTION_KEY, GEMINI_API_KEY, HEADLESS
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py               # FastAPI app, CORS, routers, static /screenshots
│   │   ├── config.py             # pydantic-settings; reads .env
│   │   ├── db.py                 # async engine, session dependency, init
│   │   ├── models.py             # SQLAlchemy models (§4)
│   │   ├── schemas.py            # Pydantic request/response models
│   │   ├── security.py           # bcrypt, JWT create/verify, Fernet encrypt/decrypt
│   │   ├── deps.py               # get_current_user dependency
│   │   ├── routers/
│   │   │   ├── auth.py           # register, login, me
│   │   │   ├── profile.py        # profile CRUD + resume upload/parse
│   │   │   ├── credentials.py    # site credentials CRUD (write-only reads masked)
│   │   │   ├── runs.py           # start/stop/status/resume-after-captcha + WebSocket
│   │   │   ├── internships.py    # found listings
│   │   │   ├── applications.py   # applied list + screenshots
│   │   │   └── notifications.py
│   │   ├── agent/
│   │   │   ├── orchestrator.py   # run lifecycle state machine (§6)
│   │   │   ├── events.py         # RunEvent bus → DB log + WebSocket broadcast
│   │   │   ├── llm.py            # LLMClient: answer_question(), rank/filter (§7)
│   │   │   ├── resume_parser.py  # pdf/docx → text
│   │   │   └── sites/
│   │   │       ├── base.py       # BaseSiteAdapter ABC + shared dataclasses (§5)
│   │   │       ├── internshala.py
│   │   │       ├── naukri.py
│   │   │       └── unstop.py
│   │   └── data/                 # gitignored: app.db, screenshots/, storage_state/, resumes/
│   └── tests/                    # pytest: security, resume_parser, llm prompt-shaping (mocked)
└── frontend/
    ├── package.json
    └── src/
        ├── app/
        │   ├── login/page.tsx
        │   ├── register/page.tsx
        │   └── (dashboard)/          # authed layout: sidebar + guard
        │       ├── page.tsx          # Home: Start button, live run status, stats
        │       ├── profile/page.tsx  # seed data + resume upload
        │       ├── credentials/page.tsx
        │       ├── internships/page.tsx  # "Found Internships"
        │       ├── applied/page.tsx      # "Successfully Applied" + screenshots
        │       └── settings/page.tsx     # limits, headless toggle, dry-run
        ├── lib/api.ts            # typed fetch wrapper, attaches JWT from localStorage
        ├── lib/ws.ts             # run WebSocket hook
        └── components/           # RunConsole, InternshipCard, ScreenshotModal, NotificationBell…
```

---

## 3. System diagram

```mermaid
flowchart LR
    U[User browser] -->|JWT REST + WS| FE[Next.js dashboard :3000]
    FE --> BE[FastAPI :8000]
    BE --> DB[(SQLite)]
    BE --> ORC[Orchestrator asyncio task]
    ORC --> PW[Playwright Chromium]
    PW --> I[Internshala]
    PW --> N[Naukri]
    PW --> S[Unstop]
    ORC --> LLM[Gemini gemini-flash-latest]
    ORC -->|events| WS[WebSocket /ws/runs/id] --> FE
    PW -->|success PNG| SS[data/screenshots/]
```

---

## 4. Data model (SQLAlchemy)

All tables have `id` (int PK), `created_at`, `updated_at`. Single-user app but every row still
carries `user_id` so multi-user is a non-breaking extension.

- **users** — `email` (unique), `password_hash`
- **profiles** (1:1 user) — the "seed data" used to fill forms:
  `full_name, phone, city, current_education, college, degree, branch, graduation_year,
  skills (JSON list), preferred_domains (JSON list, e.g. ["Web Development","Data Science"]),
  internship_type ("remote"|"in-office"|"any"), preferred_locations (JSON),
  expected_stipend_min (int, ₹/month), availability ("full-time"|"part-time"),
  start_date, duration_months, portfolio_url, github_url, linkedin_url,
  cover_letter_base (TEXT, optional user-written base), extra_answers (JSON: question→answer
  overrides the user pre-seeds)`
- **resumes** — `file_path, original_filename, parsed_text (TEXT), parsed_at`. Latest row wins.
- **site_credentials** — `site ("internshala"|"naukri"|"unstop"), username,
  password_encrypted (Fernet), is_valid (bool, set false on login failure), last_login_at`.
  Unique on (`user_id`, `site`). API never returns the password, even encrypted.
- **runs** — `status` (state machine §6: `queued|logging_in|searching|reviewing|applying|
  waiting_user|completed|failed|cancelled`), `stats (JSON: found/applied/failed/skipped counts)`,
  `error (TEXT)`, `started_at, finished_at`. Only one non-terminal run allowed at a time.
- **run_events** — `run_id, ts, level (info|warn|error|action_required), site, message` —
  the live console log, also replayed on page reload.
- **internships** — found listings: `run_id, site, external_id, title, company, url,
  location, stipend, duration, apply_by, status ("found"|"applying"|"applied"|"failed"|
  "skipped_external"|"skipped_limit"), skip_reason`. Unique on (`site`, `external_id`) —
  dedupe across runs; a listing applied in a previous run is never re-applied.
- **applications** — `internship_id (FK), run_id, screenshot_path, submitted_at,
  qa_log (JSON list of {question, answer, source: "profile"|"llm"})` — the Applied page and
  the audit trail of what the LLM said on the user's behalf.
- **notifications** — `type ("applied"|"run_done"|"action_required"|"error"), title, body,
  internship_id (nullable), read (bool)`.

---

## 5. Site adapter contract

Each site is one module implementing this ABC. **All site-specific selectors/URLs live in a
`SELECTORS` dict and `URLS` dict at the top of the module** so breakage from DOM changes is a
one-place fix.

```python
class BaseSiteAdapter(ABC):
    site: str  # "internshala" | "naukri" | "unstop"

    def __init__(self, context: BrowserContext, profile: Profile,
                 resume: Resume, creds: DecryptedCreds, events: EventBus): ...

    @abstractmethod
    async def login(self) -> None:
        """Reuse data/storage_state/{site}.json if a saved session is still valid
        (open home page, check logged-in marker). Else perform credential login and
        save storage_state. On CAPTCHA/OTP: emit action_required and await
        events.wait_for_user_resume() (§6). On bad credentials: raise InvalidCredentials."""

    @abstractmethod
    async def search(self) -> list[FoundInternship]:
        """Search using profile.preferred_domains + internship_type + locations.
        Paginate up to settings.max_results_per_site (default 25). Return normalized
        FoundInternship dataclasses; orchestrator persists + dedupes."""

    @abstractmethod
    async def apply(self, internship: Internship) -> ApplyResult:
        """Open listing, start application, fill every form field:
        1. Direct fields (name/phone/availability/stipend…) → from profile.
        2. Resume upload field → attach the stored resume file.
        3. Free-text / radio / checkbox questions → llm.answer_question() (§7).
        4. Submit; verify site-specific success marker; full-page screenshot →
           ApplyResult(ok=True, screenshot_path=…, qa_log=[…]).
        External-redirect applications (common on Naukri) → return
        ApplyResult(ok=False, skip_reason="external_redirect") — do NOT chase
        arbitrary third-party ATS sites in v1."""
```

Per-site notes for implementers:

- **Internshala** — cleanest target; build it first, end-to-end. Email+password login
  (CAPTCHA appears occasionally). Search: `/internships/{domain}-internship` URL patterns +
  filters. Apply flow is native: cover-letter textarea + optional assessment questions +
  availability radio. Success marker: "Application submitted" toast / applications page entry.
- **Naukri** — login is email+password but frequently OTP/CAPTCHA-challenged → session reuse
  via storage_state matters most here. Search internships via keyword + "internship" job-type
  filter. Many listings redirect to company ATS → skip as `external_redirect`; native
  "Easy Apply" ones can include chatbot-style question flows (answer via LLM loop).
- **Unstop** — internships section with domain filters. Apply flows are multi-step wizards
  (profile confirm → questions → submit). OTP login possible → same pause/resume mechanism.

---

## 6. Orchestrator — the one-click workflow

Endpoint `POST /runs` → validates (profile + resume + ≥1 credential exist, no active run) →
creates `runs` row → `asyncio.create_task(orchestrator.execute(run_id))` → returns immediately.

State machine per run:

```
queued → logging_in → searching → applying → completed
              │            │          │
              └────────────┴──────────┴→ waiting_user (CAPTCHA/OTP) → resumes prior state
   any state → failed (unhandled error) / cancelled (user stop)
```

`execute(run_id)`:
1. **Setup** — load profile/resume/creds; launch one Chromium browser (`headless` from
   settings; default **headful** because CAPTCHAs are near-certain), one `BrowserContext`
   per site loaded from its `storage_state`.
2. **Login phase** — `login()` on every site concurrently is NOT allowed (user can only solve
   one CAPTCHA at a time) → sequential. A site failing login is marked skipped for the run
   (`is_valid=False` on creds, warn event) — the run continues with remaining sites.
3. **Search phase** — sequential per site; persist `FoundInternship` rows (status `found`),
   dedupe on (site, external_id) and drop anything already `applied`. Dashboard "Found
   Internships" page fills in live via events.
4. **Apply phase** — flat list ordered by site; per-run cap `settings.max_applications_per_run`
   (default 10) and per-site delay `random.uniform(20, 45)` seconds between applications
   (human-like pacing; do not hammer the sites). For each: status→`applying`,
   `adapter.apply()`, on ok → insert `applications` row + notification `applied` + event;
   on failure → status `failed` + skip_reason, continue. One listing failing never kills the run.
5. **Finish** — aggregate stats to `runs.stats`, notification `run_done`, close browser.

**Human-in-the-loop (CAPTCHA/OTP):** adapter emits `action_required` event ("Solve the CAPTCHA
in the browser window, then click Resume") and awaits an `asyncio.Event`. Dashboard shows a
Resume button → `POST /runs/{id}/resume` sets the event. Timeout 5 min → that site is skipped.

**Dry-run mode** (settings toggle): performs login + search + fills forms but does **not**
click final submit; screenshots the filled form instead. Use for testing and demos.

**Cancellation:** `POST /runs/{id}/cancel` sets a flag checked between every listing/site
boundary; orchestrator finishes current atomic step then exits as `cancelled`.

---

## 7. LLM module (`agent/llm.py`)

Single class `LLMClient` wrapping `google-genai`, model **`gemini-flash-latest`**
(fallback env `LLM_FALLBACK=groq` → `llama-3.3-70b-versatile`; same interface).
On 404 for the model, log the list-models endpoint hint; on 429, exponential backoff
(free-tier rate limits are real: keep ≤10 req/min).

`answer_question(question, options, field_type, max_chars) -> Answer` — the only entry point
adapters call. Resolution order:
1. **Seeded exact match** — `profile.extra_answers` dict (user pre-seeded Q→A) → source `profile`.
2. **Structural fields** — availability/stipend/start-date/duration questions matched by
   keyword → answered from profile columns directly, no LLM call.
3. **LLM** — everything else (cover letters, "why you", scenario/reasoning questions).

LLM system prompt contract (build exactly this, in `llm.py`):
- Context: full `resume.parsed_text` + serialized profile + internship title/company/skills.
- Rules: *answer in first person as the candidate; NEVER invent experience, employers,
  degrees, or skills absent from the resume/profile; if the question asks about something
  the candidate lacks, answer honestly with willingness to learn; respect `max_chars`;
  no markdown, no "As an AI"; for `options` (radio/checkbox) return ONLY the matching
  option string(s) verbatim.*
- Output: JSON `{"answer": str, "confidence": "high|medium|low"}` via Gemini JSON mode.
  `low` confidence on a free-text answer → still submit but tag it in `qa_log` so the user
  can review on the Applied page.

Every Q&A pair is appended to the application's `qa_log` with its `source` — full audit trail.

---

## 8. API surface (FastAPI, all under `/api` except WS and static)

| Method & path | Purpose |
|---|---|
| `POST /api/auth/register` / `POST /api/auth/login` | dashboard account; login returns JWT |
| `GET /api/auth/me` | current user |
| `GET/PUT /api/profile` | seed data |
| `POST /api/profile/resume` (multipart) | upload; parses to text; returns preview |
| `GET/PUT /api/credentials` | list (passwords masked) / upsert per site |
| `POST /api/credentials/{site}/test` | spawn a quick Playwright login check |
| `POST /api/runs` · `GET /api/runs` · `GET /api/runs/{id}` | start (409 if active) / history / status+events |
| `POST /api/runs/{id}/cancel` · `POST /api/runs/{id}/resume` | stop / continue after CAPTCHA |
| `WS /ws/runs/{id}` | live RunEvents (JWT via query param) |
| `GET /api/internships?status=&site=&run_id=` | Found page data |
| `GET /api/applications` | Applied page: joined internship + screenshot URL + qa_log |
| `GET/PUT /api/settings` | max_applications_per_run, max_results_per_site, headless, dry_run |
| `GET /api/notifications` · `POST /api/notifications/read` | bell menu |
| `GET /screenshots/{file}` | static PNGs (behind auth middleware) |

---

## 9. Dashboard UX (working description)

- **Login/Register** → JWT in localStorage; `(dashboard)` layout redirects to /login if absent.
- **Profile** — form for every profile field, chips input for skills/domains, resume dropzone
  showing parsed-text preview so the user can verify extraction. Completeness meter; the
  Start button stays disabled until profile + resume + ≥1 credential exist.
- **Credentials** — three cards (Internshala/Naukri/Unstop): username + password (write-only),
  "Test login" button, validity badge (goes red when a run hits InvalidCredentials).
- **Home (Run)** — the one-click page. Big **Start** button → live state stepper
  (Login → Search → Apply) + streaming console of run_events + counters (found/applied/failed).
  When `waiting_user`: alert banner + **Resume** button. **Stop** cancels.
- **Found Internships** — table of all discovered listings (site badge, title, company,
  stipend, status chip, link out). Fills live during a run.
- **Successfully Applied** — card grid: screenshot thumbnail (click → full-size modal),
  internship info, submitted time, and an expandable "Answers given" (qa_log) section.
- **Settings** — apply cap per run, results cap per site, headless toggle, dry-run toggle.
- **Notification bell** — unread count; items link to Applied page / Run page.

---

## 10. Risks & guardrails (build these in, don't bolt on)

1. **Site ToS / account risk** — automated applying can violate these sites' terms and can get
   the user's accounts restricted. Mitigations shipped by default: human-like random delays,
   per-run apply cap (10), sequential (never parallel) site actions, headful browser, dry-run
   mode. Surface a one-time consent notice in the dashboard on first run.
2. **Selector rot** — sites change DOM often. All selectors centralized per adapter (§5);
   every Playwright action wrapped with timeout + screenshot-on-failure to
   `data/screenshots/errors/` for debugging.
3. **CAPTCHA/OTP** — never attempt to bypass; always pause-and-ask-user (§6). Session reuse
   via storage_state minimizes how often logins happen at all.
4. **LLM hallucination** — prompt contract forbids invented facts (§7); qa_log audit trail;
   low-confidence tagging.
5. **Free-tier rate limits** — Gemini free tier throttles; backoff + ≤10 req/min; structural
   questions answered without LLM at all.
6. **Secrets** — site passwords Fernet-encrypted at rest; `.env` gitignored; JWT secret and
   Fernet key generated once by a `scripts/gen_keys.py` helper.

## 11. Explicit non-goals (v1)

- No multi-user SaaS, no cloud deployment (localhost only).
- No CAPTCHA solving services.
- No chasing external ATS redirects (recorded as skipped, shown to user with the link).
- No email sending — notifications are in-dashboard only (email is a v2 hook).
- No scheduling/cron (v2: auto-run daily).
