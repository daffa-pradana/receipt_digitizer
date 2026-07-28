# CLAUDE.md

Context for automated coding on this project. **Read these before making
changes, in this order:**

1. `docs/ACTION_PLAN.md` — live progress tracker. Check current phase/status here first.
2. `docs/PRD.md` and `docs/ARCHITECTURE.md` — what the app does and how it's built.
3. `docs/TAXONOMY.md` — category definitions, if touching anything category-related.
4. `docs/PLAN_ACCURACY_CATEGORIZATION.md` — locked plan for Phase 7 (categorization). Implement against this; don't relitigate its decisions table.
5. `docs/PLAN_DASHBOARD_UI.md` — locked plan for Phase 8 (dashboard/API/accounts). Same rule.
6. `docs/design/` — finished visual design reference for Phase 8's frontend (a static prototype export, not source code to copy in directly — see `docs/design/README.md`).

## What this is

A local-first web app that turns up to 5 receipt photos into a categorised
expense record with an interactive dashboard. It is a bachelor thesis demo,
currently mid-revision after two rounds of lecturer feedback (see
`docs/ACTION_PLAN.md` Phases 7–8). Deadline driven, so favour a working
end-to-end path over polish, but the two locked plan docs above take
precedence over improvising — they exist specifically so the approach
doesn't keep changing mid-implementation.

## Stack

- Python 3.11 (backend: pipeline + API)
- Streamlit for the UI — **current, being phased out per Phase 8**; don't
  invest further design effort here, only what's needed to keep it working
  until `web/` replaces it
- TypeScript + React for the new frontend (`web/`, Phase 8) — visual design
  already done, see `docs/design/`
- FastAPI (`app/api.py`, Phase 8) — thin JSON layer over `core/`, also
  handles auth
- EasyOCR (PyTorch CPU) for OCR — the deep learning component
- OpenCV (opencv-python-headless) for preprocessing
- RapidFuzz for fuzzy string matching (merged, Phase 7.0 done)
- Python `re` for amount extraction
- Categorization: a cascade over a `merchant_categories` knowledge base +
  `data/categories.json` (COICOP-tagged keyword dictionary) — see
  `docs/PLAN_ACCURACY_CATEGORIZATION.md`. **Not** a plain dict lookup
  anymore once Phase 7.2+ lands.
- PostgreSQL 16 via psycopg2-binary
- bcrypt (or equivalent) for password hashing — Phase 8.2, non-negotiable
  even though the rest of auth is intentionally minimal
- Plotly (Streamlit) / chart library TBD in `web/`
- Docker + Docker Compose for packaging

## Golden rules

1. **`core/` must never import Streamlit, FastAPI, or any other UI/web
   framework.** Both `app/main.py` (Streamlit) and `app/api.py` (FastAPI)
   depend on `core/`, never the reverse. This is what made the Phase 8
   frontend swap a planned migration instead of a rewrite — don't break it.
2. **Do not overclaim ML.** OCR is machine learning. Amount extraction and
   categorization (including the fuzzy-matched merchant knowledge base) are
   rule-based / knowledge-based, not ML. Comments and user-facing text must
   reflect that honestly — see `docs/PRD.md` section 8 and
   `docs/PLAN_ACCURACY_CATEGORIZATION.md` section 1 for the exact framing
   and terminology to use ("human-in-the-loop knowledge base", not
   "learning" or "continuous learning").
3. **Indonesian number format:** a dot is the thousands separator
   (`25.000` is twenty five thousand). Normalise before converting to a
   number. Do not treat change / `kembali` as the total.
4. **Category keywords live in `data/categories.json`, not in Python.**
   Once Phase 7.2 lands, don't add category keywords back into
   `extract.py` as a hardcoded dict — that regresses the whole point of
   the refactor (it's siapahayooo1709's no-terminal contribution path).
5. **No runtime network calls, anywhere in the pipeline.** All enrichment
   (NSI import, etc.) happens at build/seed time and is committed as data
   files. The demo must run with no internet on demo day.
6. **Secrets live in `.env`,** which is git ignored. Never hardcode
   credentials. Inside Docker the DB host is `db`, not `localhost`.
7. **Load the EasyOCR Reader once.** In Streamlit use `@st.cache_resource`;
   in the FastAPI layer use an equivalent singleton. Never construct a
   Reader per image or per request.
8. **Auth stays minimal, but passwords are always hashed.** Sign up / log
   in / log out only. No password reset, email verification, OAuth, or
   session hardening unless explicitly asked for later — but hashing
   passwords (bcrypt or equivalent) is not optional, even at this scope.
9. **No budgets, income tracking, or forecasting features.** This is an
   expense logger, not a finance platform — see `docs/PLAN_DASHBOARD_UI.md`
   section 1 if tempted to add any of this.
10. Keep it simple otherwise. No ORM, no extra services beyond what's in
    the stack list above.

## Project layout

```
app/main.py           Streamlit UI (current; retired after Phase 8)
app/api.py            FastAPI JSON layer (new, Phase 8)
app/config.py         loads .env
app/core/preprocess.py   OpenCV clean up
app/core/ocr.py          EasyOCR wrapper
app/core/extract.py      categorization cascade + amount regex
app/core/db.py           PostgreSQL access
data/categories.json     COICOP-tagged keyword dictionary (Phase 7.2)
data/brands_id.json      NSI import, Indonesia only (Phase 7.4)
web/                     TypeScript + React frontend (new, Phase 8)
tests/test_extract.py    unit tests for extraction + categorization, no OCR needed
```

## Commands

```bash
# unit tests (no OCR, no DB needed)
python -m pytest

# full app locally (current, Streamlit-based)
docker compose up --build

# with pgAdmin for DB inspection
docker compose --profile admin up

# once Phase 8 lands, web/ and the API will have their own dev commands —
# not yet fixed; check docs/ACTION_PLAN.md Phase 8 for current status
# before assuming these exist
```

## Data model

Three tables (see `docs/ARCHITECTURE.md` section 6 for full DDL):
- `transactions` — id, source_file, merchant, category, amount,
  `transaction_date` (Phase 8.1, manually confirmed by the user, not
  OCR-extracted), raw_text, `user_id` (Phase 8.2), created_at.
- `merchant_categories` (Phase 7.3) — the categorization knowledge base.
  Shared across all users (no `user_id`) — it's general knowledge, not
  personal data.
- `users` (Phase 8.2) — id, email, password_hash, name, created_at.

Schema is created on startup by `db.init_schema()`, idempotent.

## When writing code

- Small, focused, phase-aligned commits. See `docs/ACTION_PLAN.md`'s
  commit rhythm section.
- Add or update `tests/test_extract.py` whenever extraction or
  categorization logic changes.
- Prefer standard library and the listed dependencies. Do not add new
  dependencies without a clear reason — and if you do, note the reason
  somewhere reviewable (a PR description is fine), following the pattern
  already used to justify RapidFuzz and NSI in
  `docs/PLAN_ACCURACY_CATEGORIZATION.md`.
- Keep functions small and typed where practical.
- If a plan doc (`PLAN_ACCURACY_CATEGORIZATION.md` or
  `PLAN_DASHBOARD_UI.md`) seems to conflict with what's actually needed,
  update the plan doc in the same PR rather than silently diverging from
  it — these are meant to be the single source of truth for "what we
  decided and why."
