# Plan: Expense Dashboard, API & Accounts (Lecturer Feedback #2)

**Status:** Locked. This is the plan — implementation should follow this
document, not deviate from it. If a real blocker forces a change, update
this doc in the same PR that changes course, so there's always one current
source of truth. Live progress against this plan is tracked as **Phase 8**
in `ACTION_PLAN.md` — check there for current status, not here.

**Feedback being addressed:** the saved-expense result is currently just a
single Streamlit pie chart (percentage by category). The goal is a small,
well-chosen set of views that make the app read as a real personal-finance
tracker — without bloating scope beyond what the thesis needs.

---

## 1. Scope framing (why this stays small)

This app is an **expense logger**, not a full finance platform. Most of
what the industry calls a "finance app MVP" — bank account sync, budgeting
engines, goal planning — assumes a connection to the user's bank. This app
reads receipts instead. For the expense-logger category specifically, bank
sync is optional, and the defining features are a small, stable set: KPI
cards, a transaction list, a spending-over-time view, and a category
breakdown.

This is what keeps scope contained: **every dashboard feature below is a
different query over the existing `transactions` table.** No new pipeline,
no bank integration. Features are new *views*, not new *systems*. The one
genuine new system in this plan is accounts (section 4) — kept
deliberately minimal for the same reason.

## 2. Dashboard features, prioritized

| Tier | Feature | What it is / why |
|---|---|---|
| P0 | KPI summary cards | Total spent, transaction count, top category, largest expense, average. Biggest "looks like a product" jump for the least work. Plain SQL aggregates. |
| P0 | Transaction ledger | The actual saved expenses as a sortable, filterable table. Already stored, just not shown. |
| P0 | Spending over time | Bar or line chart of spending per day / week / month. The one thing a pie chart can't show (trend). |
| P0 | Category breakdown | Pie/donut, filterable by time period. Expected, but not sufficient alone. |
| P1 | Time-period filter | This month / last month / custom range, wiring the whole dashboard. Include if time allows. |
| P1 | Top-N merchants | "Where specifically did the money go." Complements the category view. |
| P2 (not built) | Budgets, income, forecasting, recurring detection, export | Deliberately out of scope. This app's niche is the "no budget targets" tracker (section 1). Document as future work in the paper. |

**Decision: build all of P0.** P1 items included if time allows. P2 stays
future work only.

## 3. The one data-model change: transaction date

The trend chart and the "average" KPIs need a real transaction date.
`created_at` (the *save* date) is not the same thing — uploading five
receipts today would cluster them all on today, making the trend chart flat
and misleading.

**Decision: add `transaction_date` as a manual field in the review table**,
confirmed by the user on save (not OCR-extracted). Cheapest, most reliable
for a demo, consistent with the existing human-in-the-loop design, and it
keeps date-handling out of the OCR pipeline (Phase 7's territory).

## 4. Accounts (sign up / log in / log out)

**Decision: simple accounts, explicitly not hardened.** Scope is exactly
three actions — sign up, log in, log out. No password reset, no email
verification, no OAuth, no session-management sophistication. This is a
scope addition relative to the original PRD (which listed "no user
accounts" as a non-goal) — `PRD.md` has been updated to reflect this.

**One line that is not optional even in a "simple" auth system:
passwords must be hashed** (e.g. `bcrypt`), never stored in plaintext. This
costs one function call and means the password column isn't readable if
the lecturer opens the database via pgAdmin during the defense. Everything
else about auth can legitimately be called "future work" if asked — this
one thing cannot, because it's not extra work, it's the difference between
"simple" and "embarrassing."

**Data-model impact:**
- New `users` table: id, email, password_hash, name, created_at.
- `transactions` gets a `user_id` foreign key — each user sees only their
  own expenses.
- `merchant_categories` (Phase 7) stays **shared across all users** — it's
  general knowledge ("Circle K is a convenience store"), not personal data.
  This is a deliberate default, noted explicitly so it's a stated design
  choice rather than an accidental one.

## 5. Visual design — already done

Design work for this plan is **complete**, produced in Claude Design. See
**`docs/design/README.md`** for the artifact link and the exported
prototype. It covers all 6 pages below in a warm, consumer-fintech visual
style, responsive for desktop and mobile.

**Important:** the exported prototype is a visual/interaction reference,
not literal source code — it's a static interactive HTML export (Claude
Design's `.dc.html` canvas format), not a React/TypeScript component tree.
The `web/` frontend (section 6) should be built as real React/TypeScript
matching this reference, not by embedding the export directly.

**The 6 pages:**
1. Log in
2. Sign up
3. Dashboard (KPI cards, spending-over-time chart, category breakdown, time-period filter)
4. Transactions ledger
5. Upload & review flow (upload → editable review table, including the new `transaction_date` field → Save)
6. Profile / account (basic info + Log out)

## 6. Architecture: Option B (TypeScript frontend)

Chosen over enriching Streamlit in place, because full design control is
the point of taking the UI to Claude Design. This is not a pivot away from
the original architecture — `core/` was always kept free of Streamlit
imports specifically so the UI layer could be swapped later.

```
web/            TypeScript + React frontend (NEW)
                dashboard UI, matches docs/design/
     |  JSON over HTTP
     v
app/api.py (or app/api/)   FastAPI JSON layer (NEW, thin)
                exposes app/core/ functions as endpoints,
                handles auth (sign up / log in / log out)
     |  plain function calls
     v
app/core/       existing logic (UNCHANGED)
                ocr, extract, db — never imports UI or web code
     |
     v
PostgreSQL      transactions, merchant_categories, users
```

**Same repo, not two.** `ARCHITECTURE.md` already argued this for this
exact situation: a `web/` folder alongside `app/`, one `docker-compose.yml`
orchestrating frontend + backend + db. Only split into a second repo if the
frontend ever grows its own deploy cadence — it won't, for a thesis.

**Streamlit stays running during the transition** and is retired once
`web/` is verified working end to end — so there is always a working demo,
never a half-migrated state.

## 7. Suggested build order

1. Add the manual `transaction_date` field to the review table + schema.
2. Add the `users` table + minimal auth (hash passwords) + `user_id` on `transactions`.
3. Build the FastAPI layer exposing `core/` as JSON endpoints (KPIs,
   by-category, by-period, transaction list, auth endpoints). No new
   business logic — just wrapping `core/`.
4. Scaffold `web/` (TypeScript + React), implement the 6 pages from
   `docs/design/`, wire it to the API.
5. Add the new service(s) to `docker-compose.yml` so one command still
   brings up the whole stack.
6. Retire Streamlit once `web/` is confirmed working.

## 8. What to say in the defense

- **On the UI upgrade:** the result view moved from a single chart to an
  interactive dashboard — summary KPIs, a transaction ledger, spending
  trends over time, and a filterable category breakdown.
- **On architecture:** the swap from Streamlit to a custom TypeScript
  frontend was cheap because business logic in `core/` was decoupled from
  the UI from the start — the API layer just exposes it as JSON.
- **On accounts:** kept intentionally minimal (sign up, log in, log out,
  hashed passwords) so effort stayed on the thesis's actual research
  contribution — extraction accuracy and categorization — rather than
  building a production auth system.
- **On scope discipline:** budgets, income, and forecasting were
  deliberately scoped out as future work, because this app is an expense
  logger, not a bank-connected finance platform. Knowing what not to build
  is a design decision, not an omission.
