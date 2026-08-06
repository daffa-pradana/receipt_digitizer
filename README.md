# Receipt Digitizer (Buku Kas Digital)

Turn up to 5 receipt photos into a categorised expense record with a live
spending dashboard. Runs fully local via Docker. OCR is done on-device with
EasyOCR, so no cloud API and no API keys.

## Project status

The app below (Streamlit UI) is the working demoed version. It's currently
being revised in response to lecturer feedback — see
**[`docs/ACTION_PLAN.md`](docs/ACTION_PLAN.md)** for live progress, and
`docs/PLAN_ACCURACY_CATEGORIZATION.md` / `docs/PLAN_DASHBOARD_UI.md` for the
locked plans behind that work. In short: categorization is getting smarter
(a growing merchant knowledge base instead of a fixed keyword list), and
the single pie chart is becoming a full dashboard with accounts, built as a
separate TypeScript frontend. Neither of those is finished yet — what's
below describes what runs today.

## What it does

1. Upload up to 5 receipt images (camera or file).
2. OCR reads each receipt (EasyOCR deep learning models).
3. Rules extract the total amount and a spending category.
4. You review and correct the results in an editable table.
5. Save to PostgreSQL and see the pie chart update.

## Requirements

- Docker and Docker Compose.
- The first build is large (it installs PyTorch and bakes the OCR models in). Run it once ahead of time.

## Quickstart

```bash
git clone git@github.com:daffa-pradana/receipt_digitizer.git
cd receipt_digitizer
cp .env.example .env      # adjust the password if you like
make up
```

Open http://localhost:8501 (Streamlit, current UI) or http://localhost:5173
(the new React dashboard, Phase 8 — talks to the FastAPI layer at
http://localhost:8000). Both run side by side against the same database
until the React UI is confirmed working end to end (see `docs/ACTION_PLAN.md`
Phase 8.6).

`make` wraps the common Docker commands so you don't need to remember the raw `docker compose` invocations:

```bash
make help       # list all commands
make up         # build (if needed) and start the app + database
make down       # stop everything (keeps saved data)
make logs       # follow the app's logs
make reset-db   # wipe saved transactions, keep the schema
make nuke       # stop everything and delete the database volume (fresh start)
make shell      # open a shell inside the running app container
make psql       # open a psql prompt against the database
make test       # run the extraction unit tests (no Docker needed)
```

No `make`? The plain command is `docker compose up --build`.

To also run pgAdmin for inspecting the database:

```bash
docker compose --profile admin up
# pgAdmin at http://localhost:5050
```

## Contributing

This is a personal project. Set your identity per repo so commits use your personal address, not a work one:

```bash
git config user.name "Your Name"
git config user.email "your-personal@email.com"
```

`main` is protected: no direct pushes, including from admins. To make a change:

```bash
git checkout -b your-feature-name main
# make your changes, commit
git push -u origin your-feature-name
gh pr create --base main   # or open the PR from the GitHub UI
```

- At least one approval (from either reviewer) is required before a PR can merge.
- Any open review conversations must be resolved before merging.
- Force-pushes and deletion of `main` are blocked.

## Project structure

```
app/main.py          Streamlit UI (current)
app/api.py            FastAPI JSON layer (in progress, see docs/ACTION_PLAN.md Phase 8)
app/core/            preprocessing, OCR, extraction, database (UI-independent)
web/                  TypeScript + React frontend (in progress, Phase 8)
data/                 category taxonomy + merchant seed data (in progress, Phase 7)
tests/                extraction unit tests + sample receipts
docs/                 PRD, architecture, action plan, locked feedback-response plans, design reference
Dockerfile, docker-compose.yml, requirements.txt
```

## Notes

- OCR is the machine learning part. Amount and category extraction are
  rule based / knowledge based (see `docs/PRD.md` section 8 and
  `docs/PLAN_ACCURACY_CATEGORIZATION.md`).
- Categories follow the COICOP 2018 household-expenditure classification —
  see `docs/TAXONOMY.md`.
- Amounts assume Indonesian formatting (`Rp 25.000` = 25,000).
- Do not expose PostgreSQL publicly when deploying; keep it on the internal Docker network.

## License

MIT, personal project.
