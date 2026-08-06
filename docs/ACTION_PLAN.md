# Action Plan & Progress Tracker

This is the shared source of truth for what's done and what's left. Check items off as they land on `main` (i.e. once their PR is merged), so both of you stay in sync without needing a separate status meeting. Update the **Current status** table whenever a phase's state changes.

Status legend: `[x]` done · `(in progress)` next to a phase title means actively being worked · unmarked phases haven't started.

> **Phases 7 and 8 are new**, added in response to two rounds of lecturer
> feedback after the original demo. Full rationale and design for each
> lives in its own locked plan doc — `PLAN_ACCURACY_CATEGORIZATION.md`
> (Phase 7) and `PLAN_DASHBOARD_UI.md` (Phase 8) — so this tracker stays
> checkbox-and-status only. Don't relitigate those plans here; if a real
> blocker forces a change, update the relevant plan doc in the same PR.

## Current status

Split rationale: Daffa owns everything that needs Docker/WSL/Python fluency to build or debug. siapahayooo1709 owns demo-day legwork, PR review, and small self-contained content contributions (e.g. the category dictionary) that don't need git/terminal at all — see his phases for how.

| Phase | Owner | Status |
|---|---|---|
| 0: Scaffold, git identity, PR workflow | Daffa | ✅ Done |
| 1: Core pipeline (preprocess/OCR/extract) | Daffa | ✅ Done |
| 2: Database layer | Daffa | ✅ Done |
| 3: Streamlit UI | Daffa | ✅ Done |
| Pre-demo accuracy hardening | Daffa | ✅ Done |
| 4: Dockerize and full run | Daffa | ✅ Done |
| 5: Demo prep | siapahayooo1709 | 🔄 In progress |
| 6: Deployment (post-demo) | Daffa | ⬜ Not started — do after 7 and 8 |
| 7: Accuracy & categorization upgrade (feedback #1) | Daffa | ✅ Done (pending live DB verification) |
| 8: Dashboard, API & accounts (feedback #2) | Daffa | 🔄 In progress |

**Ongoing (not phase-bound):** siapahayooo1709 reviews/approves every PR; he can also update the merchant keyword dictionary directly via GitHub's web "Edit this file" button (opens a PR for him automatically, no git/terminal needed) whenever he thinks of an Indonesian merchant keyword that's missing. **Note:** once Phase 7.2 lands, this moves from `app/core/extract.py`'s `CATEGORIES` dict to `data/categories.json` — same no-terminal editing experience, different file path.

---

## Phase 0: Scaffold, git identity, PR workflow — ✅ Done

- [x] Repo scaffolded: `app/`, `app/core/`, `tests/`, `docs/`, `requirements.txt`, `.env.example`, `.gitignore`, `Dockerfile`, `docker-compose.yml` (content lives in those files now, not duplicated here)
- [x] Personal git identity set per-repo (`daffaarravi@gmail.com`), not the work identity
- [x] GitHub repo created (`daffa-pradana/receipt_digitizer`), scaffold pushed to `main`
- [x] Branch protection on `main`: PR + 1 approval required, enforced for admins too, conversations must resolve, no force-push/delete
- [x] siapahayooo1709 added as collaborator (write access) and accepted the invite
- [x] First PR (#1, `docs: add contributing section`) opened, approved, merged
- [x] `README.md` documents the branch/PR/approve/merge workflow for contributors

## Phase 1: Core pipeline, testable offline (2 to 3 hours) — ✅ Done

Build `core/` so it runs on a sample image with no UI and no database.

- [x] `preprocess.py`: `clean(image_bytes) -> numpy array` — decode, resize, grayscale, adaptive threshold
- [x] `ocr.py`: `read(image) -> (full_text, lines_with_conf)` wrapping EasyOCR. Load the `Reader` once at module level via a getter, not per call
- [x] `extract.py`: `extract(full_text) -> {merchant, category, amount, confidence}` using keyword-priority regex + category dictionary from `ARCHITECTURE.md`
- [x] `tests/test_extract.py` with fixed OCR-text strings (no image needed): verifies `Rp 25.000`, `Total Belanja 150.000`, that `Kembali` / change is never picked up as the total, category matching, and the largest-amount fallback when no keyword line is found

**Acceptance:**
- [x] `python -m pytest` passes on the extraction tests (verified locally, no OCR/Docker needed for this part)
- [x] A quick script prints a sensible amount and category for one real receipt photo — validated via `docker compose` against two real photos: an Indomaret receipt (merchant, category, and amount all extracted correctly after two bug fixes: keyword+amount split across separate OCR lines, and comma as a thousands separator) and a Cinere-Jagorawi toll receipt (category/merchant correct via the `toll`/`e-toll` keywords, but amount stayed unrecoverable — OCR quality on that one was too poor, an expected case for the human review table to catch, consistent with the PRD's 4-of-5 bar)

## Phase 2: Database layer (1 hour) — ✅ Done

- [x] `db.py`: `init_schema()`, `insert_transactions(rows)`, `spending_by_category() -> list of (category, total)`
- [x] `transactions` table created from `ARCHITECTURE.md`'s schema on startup
- [x] Connection settings read from `config.py`

**Acceptance:** running against the Dockerised Postgres, an insert then a `spending_by_category()` call returns the expected totals — [x] verified: ran `docker compose up -d db`, inserted two rows across different categories twice, and `spending_by_category()` correctly returned accumulated per-category totals both times (confirming `init_schema()` is idempotent). Test rows truncated afterward.

## Phase 3: Streamlit UI (2 to 3 hours) — ✅ Done

`app/main.py` wires it together:

- [x] Title and a short intro (with the honest AI framing: OCR is ML, extraction is rule-based)
- [x] `st.file_uploader(accept_multiple_files=True)`; blocks more than 5 files with an error message
- [x] On upload, run each file through preprocess → ocr → extract, collect rows into a DataFrame (cached in `st.session_state` so re-running the OCR pipeline isn't triggered on every widget interaction, only on a new set of uploaded files)
- [x] `st.data_editor(df)` so the user can correct merchant, category (as a dropdown constrained to the known categories), amount (blocks Save if any row's amount is blank); `raw_text` stays in the underlying data for the DB insert but is hidden from the visible columns
- [x] Save button calling `db.insert_transactions(...)`, then resets the uploader for the next batch
- [x] Query `spending_by_category()` and draw a Plotly pie chart below it
- [x] Cache the EasyOCR Reader with `@st.cache_resource` (wraps `ocr.get_reader()`'s own module-level singleton); schema init is also wrapped in `@st.cache_resource` so it only runs once per process, not on every rerun

**Acceptance:** upload → edit → save → chart works entirely in the browser.
- [x] Verified via `docker compose up`: server starts cleanly with no tracebacks in `docker compose logs app`, and `curl http://localhost:8501/` returns HTTP 200
- [x] Full interactive click-through confirmed manually: uploaded 5 receipts, reviewed/edited the table, saved (data persisted across reloads, confirming it hit Postgres), pie chart updated

**Two real bugs found and fixed during that manual click-through** (not caught by the automated checks above, since those only prove the server *starts*, not that a live browser session can *run the script*):
- `ModuleNotFoundError: No module named 'app'` in production — the running container was serving a **stale image** built before Phase 2/3 existed (we'd only ever tested new code via one-off bind-mounted `docker compose run` commands, never rebuilt the actual image `docker compose up` uses). Once rebuilt, the same root cause as the Phase 1 `check_pipeline.py` bug showed up for real: `streamlit run app/main.py` puts the script's own directory on `sys.path`, not `/app`, so the top-level `app` package was unreachable. Fixed with `ENV PYTHONPATH=/app` in the `Dockerfile`, placed right before the final `COPY` (not right after `WORKDIR`, which was tried first and invalidated the cache for every layer after it, forcing a full torch/EasyOCR re-download).
- A stale healthcheck (`pg_isready -U $POSTGRES_USER` with no `-d` flag, from Phase 0) spams `FATAL: database "receipt" does not exist` in the `db` logs every 5 seconds — harmless (Postgres still reports healthy), but worth knowing it's noise, not a real error, if it comes up again.

## Pre-demo accuracy hardening — ✅ Done

Testing all 5 receipts in `tests/sample_receipts/` against `tests/supposed_result.json` (ground truth) surfaced real gaps — some genuine OCR limitations, some just missing keyword coverage. Fixed the fixable ones:

- [x] `CATEGORIES` expanded: new `Entertainment` category (`xxi`, `cgv`, `cinepolis`, `bioskop`, `m-tix`); `Transport` += `traveloka`, `tiket.com`, `kereta api`, `citilink`, `garuda`, `lion air`, `batik air`; plus more Indonesian F&B/Groceries/Pharmacy brands
- [x] `ocr.read_best()`: runs OCR on both a plain grayscale variant and the adaptive-threshold variant, keeps whichever gives higher mean confidence — binarization can help faded receipts but hurt clean ones, so trying both instead of committing to one beat guessing
- [x] Review-UX: uploaded photos viewable in an expander next to the table; rows with a missing amount or confidence below 0.4 get a `⚠️` flag column plus a summary warning banner

**Result, re-tested against all 5 real receipts after these fixes:**

| Receipt | Merchant | Category | Amount |
|---|---|---|---|
| Indomaret | ✅ exact | ✅ | ✅ exact (62.100) |
| Kopi Tuku | near-miss (OCR dropped one letter: "TUU" vs "TUKU") | ✅ | ✅ exact (113.000) |
| Flight/Traveloka | ✅ exact | ✅ | ✅ exact (1.760.788) — was completely wrong before the grayscale variant fixed it |
| Cinema (m-tix) | reasonable ("Xxi", the chain name) | ✅ | ✅ exact (236.000) |
| Toll road | generic ("Toll" vs "PT Translingkar") | ✅ | unrecoverable — OCR never captured the true digits anywhere in the text (`Rp. 141H11`), a genuine image-quality ceiling, not a regex bug |

4 of 5 fully correct or near-perfect; the one remaining gap is a documented, inherent OCR limitation the editable review table exists to catch — consistent with the PRD's 4-of-5 success bar.

## Phase 4: Dockerize and full run (1 hour) — ✅ Done

- [x] `docker compose up --build` succeeds (rebuilt several times tonight; cache preserved except for the layers that actually changed)
- [x] App reaches Postgres using host `db` (not `localhost`) — confirmed via real saves persisting across reloads
- [x] OCR models are baked in — confirmed with `docker run --network none` (stronger than a wifi-disconnect test, since it guarantees zero network access at the container level): OCR still ran and extracted the Indomaret receipt correctly with no internet

**Acceptance:** a fresh `docker compose up` on a clean checkout brings up a working app. ✅ verified above.

## Phase 5: Demo prep (30 min) — 🔄 In progress (siapahayooo1709)

- [x] 5 real, varied receipts placed in `tests/sample_receipts/` — but 2 of them (cinema, flight) are **app/PDF screenshots**, not physical printed receipts; recommend swapping in physical Indonesian receipts for the actual demo since that's the thesis' own declared scope (see `tests/supposed_result.json` for the current ground truth and `.tmp/enhancement_options.md` for the full reasoning) — **not yet done**
- [x] Full dry run done — see the Phase 3/hardening results table above; 4/5 correct or near-perfect
- [ ] One-line honest-AI-framing answer ready — material exists throughout this doc and the PRD's section 8, but siapahayooo1709 should prepare it in his own words since he's defending it
- [ ] Fallback plan ready: app already running in a terminal before presenting, plus a screen recording of a successful run as insurance — **not yet done**

**Acceptance:** the full flow runs start to finish in under two minutes.

## Phase 6: Deployment (after the demo)

> **Sequencing note:** do this *after* Phases 7 and 8, not before. The
> point of deploying is to show the lecturer the improved app (better
> categorization, real dashboard, accounts), not the pre-feedback version.

- [ ] Small VPS provisioned, Docker installed, repo cloned, `.env` copied, `docker compose up -d`
- [ ] Only the app/web port(s) published; Postgres stays on the internal Docker network
- [ ] Frontend (`web/`, once Phase 8 lands) built and served — exact mechanism decided during Phase 8.5

---

## Phase 7: Accuracy & categorization upgrade (lecturer feedback #1) — ✅ Done (pending live DB verification)

**Full plan and rationale:** `PLAN_ACCURACY_CATEGORIZATION.md` (locked —
implement against it, don't relitigate the decisions table mid-build).
**Taxonomy reference:** `TAXONOMY.md`.

- [x] 7.0 RapidFuzz keyword matching in `extract.py` — done, merged to `main`
- [x] 7.1 Write `docs/TAXONOMY.md` recording the COICOP decision — done (this handoff)
- [x] 7.2 Extract `CATEGORIES` dict → `data/categories.json` with COICOP metadata (pure refactor, no behaviour change; existing tests should pass unchanged) — done, merged to `main` (PR #10)
- [x] 7.3 `merchant_categories` table + `init_schema()` seeding from `categories.json` + write-back on Save + categorization cascade steps 1–3 — done, merged to `main` (PR #11). Not yet verified against a live Postgres/Docker run — do that before demo.
- [x] 7.4 NSI import script → `data/brands_id.json`, seeded as `source='nsi'` — done. `scripts/import_nsi.py` filters OSM's Name Suggestion Index to Indonesia (267 brands across groceries/transport/health/entertainment/food_beverage), committed as `data/brands_id.json`. Confirms the Circle K motivating example is in NSI's data. Not yet verified against a live Postgres/Docker run — do that before demo.
- [x] 7.5 Receipt-body keyword fallback (cascade step 4) — done, merged to `main` (PR #12). Added a `content_keywords` field to `data/categories.json` and a new Tobacco category (COICOP division 02, previously missing from the app).

**Acceptance:** a merchant outside the seed dictionary (the example that
triggered this — "Circle K"), once corrected once in the review table, is
categorised correctly on every subsequent receipt without a code change.

**Real bug found during the first live Docker verification since 7.2** (see
`fix/docker-missing-data-dir`): the `Dockerfile` only ever `COPY`'d `app/`
into the image, never `data/` — so `extract.py`'s
`data/categories.json` read raised `FileNotFoundError` at import time
inside the container. This broke the built image for **both** Streamlit and
the new FastAPI layer, silently, since 7.2 merged (nobody had rebuilt and
run the actual image since then). Fixed by adding `COPY data/ ./data/`
alongside the existing `COPY app/ ./app/`. This is the kind of gap the
"not yet verified against a live Docker run" notes above were flagging -
now confirmed and closed.

---

## Phase 8: Dashboard, API & accounts (lecturer feedback #2) — 🔄 In progress

**Full plan and rationale:** `PLAN_DASHBOARD_UI.md` (locked). **Visual
design:** `docs/design/` (Claude Design artifact + exported prototype,
already complete).

- [x] 8.0 Dashboard UI designed in Claude Design — done; see `docs/design/README.md` for the artifact link and exported prototype covering all 6 pages
- [x] 8.1 Add `transaction_date` as a manual field in the review table + schema (`transactions.transaction_date`) — done. `DATE` column (idempotent `ALTER TABLE ... ADD COLUMN IF NOT EXISTS`, matches `ARCHITECTURE.md`'s DDL), defaults to today in the review table, editable, capped at today (no future-dated receipts), required before Save. Not yet verified against a live Postgres/Docker run.
- [x] 8.2 `users` table + minimal auth (sign up, log in, log out; passwords hashed via bcrypt, nothing else) + `user_id` on `transactions` — done. `app/core/auth.py` (bcrypt hash/verify, unit tested) + `db.py`: `users` table, `user_id` FK on `transactions` (idempotent `ALTER TABLE`), `create_user`/`get_user_by_email`/`authenticate_user`. "Log in"/"log out" as UI flows aren't wired anywhere yet — Streamlit isn't getting an auth UI (out of scope per CLAUDE.md), that lands with the FastAPI endpoints (8.3) and `web/` pages (8.4). Not yet verified against a live Postgres/Docker run.
- [x] 8.3 FastAPI layer (`app/api.py`) exposing `core/` as JSON endpoints: KPIs, spending-by-category, spending-by-period, transaction list, auth — done. Auth is a stateless JWT bearer token issued on signup/login (`pyjwt`, new dependency, secret via `JWT_SECRET` env var); `/auth/logout` is a symbolic no-op (no server-side session to invalidate, deliberately minimal per `PLAN_DASHBOARD_UI.md` §4). Also added `db.get_kpis`/`db.spending_by_period`/`db.get_transactions`, and `/receipts/process` + `POST /transactions` mirroring `app/main.py`'s upload → review → save flow (shared write-back logic factored into `extract.merchant_category_entry`, used by both Streamlit and the API).

  **Verified against a live Postgres/Docker run** (`docker compose run --rm -p 8000:8000 app uvicorn app.api:app ...`, after the `fix/docker-missing-data-dir` hotfix): signup → login → upload a real receipt image to `/receipts/process` (OCR + extract ran correctly, e.g. "ALFAMART SUKAJADI" / Groceries / Rp 25.000) → `POST /transactions` → `/kpis`, `/transactions`, `/spending-by-category`, `/spending-by-period` all reflect the saved row correctly, scoped to the authenticated user. Edge cases also confirmed: missing/invalid token → 401/403, wrong password → 401, duplicate signup email → 409, invalid `spending-by-period` granularity → 400.
- [x] 8.4 Scaffold `web/` (TypeScript + React); implement the 6 pages from `docs/design/`, wired to real API data (not the exported prototype's mock data) — **first decide which color variant to build** (see `docs/design/README.md`) — done. Vite + React 18 + TypeScript + react-router-dom + recharts. All 6 pages built (Log in, Sign up, Dashboard, Transactions, Upload & review, Profile), wired to the real Phase 8.3 API (JWT stored in `localStorage`, auto-attached to every request). `npx tsc -b` and `npm run build` both pass clean.

  **Caveat: the visual design was NOT copied from the actual Claude Design artifact** — this session had no way to open the published `.dc.html` link (`docs/design/README.md`), only the text brief (`CLAUDE_DESIGN_BRIEF.md`). The warm terracotta/coral palette and rounded-card layout is an independent implementation of that brief's *description* (warm consumer-fintech, soft rounded cards, warm accent colour), not a pixel match to any of the artifact's three color variants. **Open the published link and compare before treating this as final** — expect to need a follow-up pass to actually match it, and to make the "which color variant" decision for real at that point.

  **Also not implemented** (documented cuts, not oversights): the P1 time-period filter on the dashboard (plan doc explicitly says "include if time allows" - it didn't, tonight); tapping a transaction row to view the original receipt image (nothing in the current data model stores uploaded images anywhere - Streamlit never persisted them either - so a review row's photo preview only exists client-side during that upload session via `URL.createObjectURL`, not retrievable afterward from the ledger).
- [x] 8.5 Add the new service(s) to `docker-compose.yml` so one command still brings up the whole stack — done. New `api` service (same image as `app`, command overridden to `uvicorn app.api:app`, port 8000) and `web` service (`web/Dockerfile`, multi-stage Node build → nginx, port 5173, SPA fallback via `web/nginx.conf`). `VITE_API_URL` is a Docker build arg (baked into the static bundle - Vite has no server process at runtime to read an env var from), defaulted to `http://localhost:8000` for local/demo use.
- [ ] 8.6 Retire Streamlit once `web/` is verified working end to end; keep both running in parallel until then so there's always a working demo — **intentionally not done**. Neither `web/` nor the new `docker-compose.yml` services have been run for real (no browser available in this session, and `docker` isn't available in this sandbox either - only `npm run build`/`vite dev` were verified standalone). Do a full `docker compose up --build` and click through all 6 pages against a real account before even considering this.

**Additional verification done without Docker** (this sandbox's `docker` binary crashes with SIGBUS - unusable here), using a real `apt`-installed Postgres 16 instead of a container, and `easyocr` stubbed at import time only (OCR itself was already verified for real earlier against the actual Docker image - this round was about everything *else*):
- `uvicorn app.api:app` against a real Postgres: `init_schema()` created all three tables correctly (`users`, `transactions`, `merchant_categories`).
- **CORS specifically**: an `OPTIONS` preflight from `Origin: http://localhost:5173` returned `access-control-allow-origin: http://localhost:5173` and `access-control-allow-credentials: true` - the fix works as intended.
- Full flow re-run against real Postgres (not `TestClient`): signup → login → save a transaction → `/kpis` and `/transactions` reflect it correctly.
- `VITE_API_URL` bake-in confirmed: building `web/` with `VITE_API_URL=http://localhost:8010` and grepping the output bundle shows `localhost:8010` present and the default `localhost:8000` absent - the Docker build-arg mechanism works as designed.
- Built `dist/` served over plain HTTP: `index.html`, the JS bundle, and the CSS bundle all return `200`.

**Still not verified, in order of risk:**
1. `docker compose up --build` actually brings up `app` + `api` + `web` + `db` together without port/network issues - this sandbox cannot run `docker` at all, so this has never been attempted, only reasoned about from the compose file.
2. nginx's SPA fallback (`try_files $uri /index.html` in `web/nginx.conf`) - reviewed, not exercised live (the plain-HTTP-server check above returned 404 on a client-side route, as expected without that rewrite rule; nginx itself was never actually run).
3. The actual login → dashboard → upload → save → ledger click-through, end to end, in a real browser - still nobody has looked at a rendered page. Everything above is protocol-level (HTTP requests/responses), not "does the UI look right and not crash."
4. Visual comparison against the actual Claude Design artifact (see caveat above).

**Acceptance:** a user can sign up, log in, upload/review/save receipts
(including confirming a transaction date), and see their own dashboard
(KPI cards, spending trend, category breakdown, transaction ledger) —
separate from any other account's data.

---

## Suggested commit rhythm

Small, phase-aligned commits via PR: `chore: scaffold + docker`, `feat: core preprocessing`, `feat: ocr wrapper`, `feat: rule-based extraction + tests`, `feat: postgres layer`, `feat: streamlit ui`, `docs: readme`. Pull after each merged PR so neither of you is ever reviewing a large diff.

For Phases 7–8, similarly: `docs: taxonomy`, `feat: categories.json refactor`, `feat: merchant categorization cascade`, `feat: nsi seed import`, `feat: transaction date field`, `feat: accounts + auth`, `feat: fastapi layer`, `feat: web dashboard scaffold`, `chore: retire streamlit`.
