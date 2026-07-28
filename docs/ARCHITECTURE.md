# Solution Architecture: AI Receipt Digitizer

> **Update note:** this document reflects the architecture *after* two
> rounds of lecturer feedback (see `PLAN_ACCURACY_CATEGORIZATION.md` and
> `PLAN_DASHBOARD_UI.md`, both locked). Sections 1–3 and 6–10 describe the
> original pipeline, still accurate. Sections 6 (data model), 7 (Docker),
> and the new sections 11–12 reflect what Phases 7–8 in `ACTION_PLAN.md`
> are building toward. If you're implementing, check `ACTION_PLAN.md` for
> what's actually landed versus still planned.

## 1. Overview

A web app backed by a Python pipeline, a PostgreSQL database, and (as of
Phase 8) a TypeScript frontend behind a thin API layer — all orchestrated
with Docker Compose.

```
[ Browser ]
    |  upload up to 5 images  /  view dashboard
    v
+---------------------------------------------------+
|  UI layer                                          |
|  - app/main.py       Streamlit (current, being     |
|                       phased out per Phase 8)       |
|  - web/               TypeScript + React (new,      |
|                       see docs/design/)             |
+-------------------------+-------------------------+
                          |  web/ talks to the API below;
                          |  Streamlit still calls core/ directly
                          v
+---------------------------------------------------+
|  app/api.py  (new)  FastAPI JSON layer              |
|  - exposes core/ functions as endpoints             |
|  - handles auth (sign up / log in / log out)        |
+-------------------------+-------------------------+
                          |
                          v
+---------------------------------------------------+
|  core/  (UI-independent business logic)           |
|  preprocess.py  -> OpenCV clean up                |
|  ocr.py         -> EasyOCR (CRAFT + CRNN)         |
|  extract.py     -> categorization cascade         |
|                    (see PLAN_ACCURACY_CATEGORIZATION.md) |
|  db.py          -> PostgreSQL data access         |
+-------------------------+-------------------------+
                          |
                          v
+---------------------------------------------------+
|  PostgreSQL (docker service: db)                  |
|  transactions, merchant_categories, users         |
+---------------------------------------------------+
```

The key architectural rule, unchanged and now doubly validated: **`core/`
never imports Streamlit, FastAPI, or any other UI/web framework.** Both the
Streamlit UI and the new FastAPI layer call *into* `core/`; `core/` never
calls back out. This is exactly what made the Phase 8 frontend swap cheap
instead of a rewrite.

## 2. The four core layers (unchanged)

**Layer 1: Data ingestion.** File uploader (Streamlit today, `web/` upload
page once Phase 8 lands) with a 5-file cap enforced in code. Files stay in
RAM as byte buffers.

**Layer 2: Image preprocessing (OpenCV).** For each image: decode to a
numpy array, resize to ~900 px width keeping aspect ratio, convert to
grayscale, apply adaptive threshold (`cv2.adaptiveThreshold`, Gaussian) to
handle uneven receipt lighting better than a global threshold. `ocr.read_best()`
tries both a grayscale-only and a thresholded variant, keeping whichever
gives higher OCR confidence.

**Layer 3: Extraction and classification.** EasyOCR reads the cleaned
image and returns text lines with confidence. `extract.py` then runs the
categorization cascade described in `PLAN_ACCURACY_CATEGORIZATION.md`
(merchant knowledge base → fuzzy match → seed keywords → receipt-body
fallback → Uncategorised) plus keyword-anchored regex for the amount.
Locale-aware for Indonesian receipts (dot as thousands separator).

**Layer 4: Persistence and visualization.** Confirmed rows are inserted
into PostgreSQL. Aggregate queries (`spending_by_category()` and, as of
Phase 8, time-bucketed and KPI queries) feed the dashboard.

## 3. Tech stack and rationale

| Concern | Choice | Why | Cost |
|---|---|---|---|
| Language (backend) | Python 3.11 | Matches the AI ecosystem, one language end to end | Free |
| OCR / AI | EasyOCR (PyTorch CPU) | Deep learning OCR, runs local, no API key, defensible as "AI" | Free |
| Image CV | OpenCV (opencv-python-headless) | Standard preprocessing, headless build fits Docker | Free |
| Extraction | Python `re` + categorization cascade | Transparent, rule-based, easy to defend and demo — see `PLAN_ACCURACY_CATEGORIZATION.md` | Free |
| Fuzzy matching | RapidFuzz | MIT licensed, fast (C++ backed), handles OCR near-misses | Free |
| Category taxonomy | COICOP 2018 | UN household-expenditure standard; BPS uses it for Susenas — see `TAXONOMY.md` | Free |
| Merchant seed data | OpenStreetMap Name Suggestion Index (Indonesia filtered) | BSD-3-Clause, real Indonesian brand coverage, offline-bakeable | Free |
| UI (original MVP) | Streamlit | Fastest path to a working demo; being phased out per Phase 8 | Free |
| UI (current target) | TypeScript + React (`web/`) | Full design control; designed in Claude Design, see `docs/design/` | Free |
| API layer | FastAPI (`app/api.py`) | Python, stays in-stack, thin JSON wrapper over `core/` | Free |
| Auth | Minimal (sign up / log in / log out), passwords hashed via bcrypt | Scope kept intentionally small — see `PLAN_DASHBOARD_UI.md` §4 | Free |
| Charts | Plotly (Streamlit) / chart library TBD in `web/` | Interactive charts | Free |
| Database | PostgreSQL 16 | Industrial grade, clean in Docker, good thesis story | Free |
| DB driver | psycopg2-binary | Thin, reliable, no ORM overhead for this scope | Free |
| DB admin (optional) | pgAdmin | Only if the lecturer wants to inspect tables live | Free |
| Config | python-dotenv + `.env` | Keep credentials out of code and git | Free |
| Packaging | Docker + Docker Compose | One command to run, identical on both machines | Free |

Why not Tesseract: less accurate on photographed receipts and reads less
like an "AI" contribution. Why not a cloud OCR API or cloud LLM: violates
the free, local, and offline-on-demo-day requirements.

## 4. Why one repository (not two, not three)

Still a **single monorepo**, now explicitly including `web/`:

- Small scope, deliverable stays one thesis project. Docker Compose wants
  one root.
- Folder separation (`app/core/` vs `app/main.py` vs `app/api.py` vs
  `web/`) gives clean boundaries without repo overhead.
- Only split into a second repo if the frontend ever grows its own build
  pipeline and deploy cadence *independent of this project's needs* —
  unlikely for a thesis, and explicitly decided against in
  `PLAN_DASHBOARD_UI.md` §6.

## 5. Repository structure

```
receipt-digitizer/
├── CLAUDE.md               # context for claude-cli
├── README.md               # setup + run instructions
├── docs/
│   ├── PRD.md
│   ├── ARCHITECTURE.md               # this file
│   ├── ACTION_PLAN.md                # live progress tracker — check this first
│   ├── TAXONOMY.md                   # COICOP category definitions
│   ├── PLAN_ACCURACY_CATEGORIZATION.md   # locked plan, feedback #1
│   ├── PLAN_DASHBOARD_UI.md              # locked plan, feedback #2
│   └── design/
│       ├── README.md                 # design artifact link + usage notes
│       └── Buku_Kas_Digital_Desktop_Prototype.zip
├── data/
│   ├── categories.json     # COICOP-tagged keyword dictionary (Phase 7.2)
│   └── brands_id.json      # NSI import, Indonesia only (Phase 7.4)
├── app/
│   ├── main.py             # Streamlit UI (current; retired after Phase 8)
│   ├── api.py               # FastAPI JSON layer (new, Phase 8)
│   ├── config.py           # loads .env
│   └── core/
│       ├── __init__.py
│       ├── preprocess.py   # OpenCV
│       ├── ocr.py          # EasyOCR wrapper
│       ├── extract.py      # categorization cascade + amount regex
│       └── db.py           # PostgreSQL access
├── web/                     # TypeScript + React frontend (new, Phase 8)
│   └── ...                  # scaffolded per PLAN_DASHBOARD_UI.md
├── tests/
│   ├── sample_receipts/    # real photos for the demo
│   └── test_extract.py     # unit tests for regex + categorization, no OCR needed
├── .env.example
├── .gitignore
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```

## 6. Data model

```sql
-- unchanged from the original MVP, plus one new column (Phase 8.1)
CREATE TABLE IF NOT EXISTS transactions (
    id               SERIAL PRIMARY KEY,
    source_file      TEXT,
    merchant         TEXT,
    category         TEXT NOT NULL DEFAULT 'uncategorised',
    amount           NUMERIC(14,2) NOT NULL,
    transaction_date DATE,              -- NEW (Phase 8.1): manually confirmed in the review table,
                                         -- not OCR-extracted. Powers the trend chart and averages.
    raw_text         TEXT,
    user_id          INTEGER REFERENCES users(id),  -- NEW (Phase 8.2)
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- NEW (Phase 7.3): the categorization knowledge base. Shared across all
-- users — see PLAN_ACCURACY_CATEGORIZATION.md §3.1 and
-- PLAN_DASHBOARD_UI.md §4 for why this table has no user_id.
CREATE TABLE IF NOT EXISTS merchant_categories (
    merchant_key    TEXT PRIMARY KEY,
    display_name    TEXT,
    category        TEXT NOT NULL,
    source          TEXT NOT NULL,      -- 'user' | 'seed' | 'nsi'
    times_confirmed INT  NOT NULL DEFAULT 1,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- NEW (Phase 8.2): minimal accounts. Sign up / log in / log out only.
-- Passwords MUST be hashed (e.g. bcrypt) — see PLAN_DASHBOARD_UI.md §4.
CREATE TABLE IF NOT EXISTS users (
    id            SERIAL PRIMARY KEY,
    email         TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    name          TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

`raw_text` is kept for auditability and makes a good talking point in the
defense (you can show what the OCR saw versus what was saved).

## 7. Docker architecture

Existing services, plus what Phase 8 adds:

- `app`: builds from the Dockerfile, currently runs Streamlit on 8501.
  Will also run (or be split to also run) the FastAPI layer on its own
  port once Phase 8 lands — exact split (one container, two processes vs.
  two containers) is an implementation decision for Phase 8.3/8.5, not
  fixed here.
- `web` (new, Phase 8.5): serves the built TypeScript/React frontend.
  Whether this is its own container (e.g. a small Nginx serving a static
  build) or served by the API layer is also an open implementation
  decision — deliberately not over-specified in this doc.
- `db`: official `postgres:16` image, unchanged.
- `pgadmin` (optional): behind a Compose profile, unchanged.

OCR models are still downloaded at **image build time** and baked in, so
the demo runs with no internet — this requirement is unaffected by the
frontend/API changes.

## 8. Key implementation notes (unchanged)

**EasyOCR init:** create the `Reader` once at app startup, not per image.
Cache it (`@st.cache_resource` in Streamlit; an equivalent singleton
pattern in the FastAPI layer). Use `Reader(['en'], gpu=False)`.

**Adaptive threshold beats global** on receipts with shadows or creases —
see `preprocess.py`.

**Indonesian amount regex** — anchor on keywords, take the largest matched
value as fallback, guard against reading `Kembali` (change) as the total.
Unchanged; see `extract.py`.

**Categorization** — no longer a simple keyword dict. See
`PLAN_ACCURACY_CATEGORIZATION.md` for the full cascade.

## 9. Configuration and secrets

Unchanged: all credentials come from `.env` (git ignored). Inside Docker,
the DB host is the service name `db`, not `localhost`. Password hashing
(Phase 8.2) adds no new secret-management surface — the hash is stored,
never the plaintext password, and no new secret needs to live in `.env` for
this minimal auth scope.

## 10. Deployment plan (post-demo)

Unchanged recommendation: a small VPS (Hetzner, DigitalOcean, Contabo),
Docker installed, `docker compose up -d`. **Do this after Phases 7 and 8
land**, not before — the point of deploying is to show the lecturer the
improved app, not the pre-feedback version. Once `web/` exists, the
deployment also needs to publish whatever port serves it (in addition to
or instead of 8501), decided alongside Phase 8.5. Do not expose PostgreSQL
to the public internet; keep it on the Docker network.

## 11. Categorization knowledge base (Phase 7)

Full detail: `PLAN_ACCURACY_CATEGORIZATION.md`. Summary: a `merchant_categories`
table seeded from `data/categories.json` (COICOP-tagged keywords) and
`data/brands_id.json` (NSI, Indonesia only), refined by user corrections on
Save. Extraction runs an ordered cascade rather than a single dictionary
lookup. All offline; no runtime network calls.

## 12. Dashboard, API & accounts (Phase 8)

Full detail: `PLAN_DASHBOARD_UI.md`. Summary: `core/` stays untouched; a
new thin FastAPI layer (`app/api.py`) exposes it as JSON; a new TypeScript
frontend (`web/`, designed in Claude Design — see `docs/design/`) replaces
Streamlit's single pie chart with KPI cards, a transaction ledger, a
spending-over-time chart, and a filterable category breakdown. Minimal
accounts (sign up / log in / log out, hashed passwords) are layered on top.

## 13. Future work (thesis "future work" section)

- Trained category classifier, once enough human-corrected labels exist in
  `merchant_categories` (a natural extension of Phase 7).
- `pg_trgm` if the merchant knowledge base ever outgrows Python-side
  RapidFuzz scanning (noted, not needed yet).
- Perspective correction / deskew for angled photos.
- Line-item level extraction, not just totals.
- Hardened auth (password reset, email verification, sessions/tokens) if
  the accounts feature is ever taken beyond a thesis demo.
- Local LLM/VLM fallback for low-confidence extractions, if CPU latency is
  validated against the app's few-seconds-per-image bar.
- Swap EasyOCR for PaddleOCR and benchmark accuracy/latency on Indonesian
  receipts (considered during the accuracy brainstorm, not adopted — see
  `PLAN_ACCURACY_CATEGORIZATION.md` decisions table for why not yet).
