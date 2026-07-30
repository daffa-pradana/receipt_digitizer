# Claude Design brief: Receipt Digitizer finance app UI

Copy the prompt below into Claude Design. It's written to be self-contained —
you don't need to attach the plan PDF, though attaching the "P0 dashboard views"
diagram alongside it helps.

Everything after the horizontal rule is the prompt.

---

## Design prompt for Claude Design

Design a responsive personal expense-tracker web app called **Buku Kas Digital**
(Receipt Digitizer). It works on both desktop and mobile. The user photographs
paper receipts; the app reads them and turns them into a categorised expense
record with charts. This is a personal-finance product for Indonesian users, so
amounts are in Indonesian Rupiah (e.g. `Rp 62.100`), and dates can use a
day-month-year format.

### Visual direction

Warm, friendly consumer-fintech feel — approachable, not corporate or
spreadsheet-like. Think soft, rounded cards, generous spacing, a warm accent
colour, clear typography, and calm data visualisations. It should feel like an
app a non-technical person enjoys opening, not an accounting tool. Money apps can
feel intimidating, so favour clarity and friendliness over density. Light mode
primary; a dark mode is a nice-to-have.

### Pages to design (6 total)

**1. Log in**
- Email + password fields, a "Log in" button, and a link to sign up.
- Keep it simple and welcoming. One clean centered card.

**2. Sign up**
- Name, email, password fields, a "Create account" button, and a link back to
  log in.
- Same visual language as log in.

**3. Dashboard** (the main screen — this is the most important page)
- A row of **KPI summary cards** at the top: Total spent, Number of
  transactions, Top category, Largest single expense, and Average per day (or
  per month). These are the "at a glance" numbers.
- A **spending-over-time chart** (bar or line) showing spending per day / week /
  month. This is the headline visual — it shows trend, which a pie chart can't.
- A **category breakdown chart** (pie or donut) showing spending split by
  category.
- A **time-period filter** (e.g. This month / Last month / Custom range) that
  controls what all the charts and cards show.
- Categories to show in examples: Groceries, F&B, Transport, Pharmacy &
  Personal Care, Entertainment, Tobacco, Pulsa & Communication, and
  Uncategorised. Use realistic Indonesian merchant names in sample data
  (Indomaret, Alfamart, Kopi Tuku, Circle K, Traveloka, Apotek, etc.).

**4. Transactions ledger**
- A sortable, filterable table/list of all saved expenses.
- Columns: date, merchant, category, amount. On mobile this should collapse
  gracefully into cards or a compact list rather than a wide table.
- Include a search box and a category filter.
- Each row can be tapped to see detail (including the option to view the
  original receipt image).

**5. Upload & review flow** (the core interaction)
- An upload area where the user can add up to 5 receipt photos at once (camera
  or file).
- After upload, show an **editable review table**: one row per receipt, with
  merchant, category (a dropdown limited to the categories above), amount, and a
  **date field the user can set/confirm**. Some rows may show a small warning
  flag (e.g. low OCR confidence or a missing amount) prompting the user to check
  them.
- The user edits any cell, then hits **Save** to commit the batch.
- Show the original uploaded photo next to or behind each row so the user can
  compare what the app read against the actual receipt.

**6. Profile / account**
- Basic account info (name, email, avatar/initials).
- A few simple settings placeholders (e.g. preferred currency shown as IDR).
- A clear **Log out** action.

### Navigation

- A persistent nav (sidebar on desktop, bottom tab bar or hamburger on mobile)
  linking Dashboard, Transactions, Upload, and Profile.
- Log in / Sign up are outside the nav (shown only when logged out).

### Important scoping notes (please respect — don't add features beyond these)

- **No budgets, no income tracking, no financial goals, no forecasting, no bank
  connection.** This app only tracks expenses from receipts. Keep the design
  focused on that; don't invent budget bars, income vs expense comparisons, or
  "money left this month" widgets.
- Each logged-in user sees only their own expenses — no user-switching UI needed
  beyond log out.
- Keep the total to these 6 pages. Don't add password reset, onboarding
  carousels, or notification centres.

### Sample data

Please populate everything with realistic sample data so the screens look alive:
Indonesian merchants, Rupiah amounts in the tens of thousands to low millions,
dates across a recent month or two so the trend chart has shape, and a spread
across the categories listed above (with one or two Uncategorised to show the
warning state).

---

## Notes for you (not part of the prompt above)

- **What you'll get back:** Claude Design produces the *visual design* and
  front-end (React/TypeScript components with the sample data baked in). It does
  NOT connect to your FastAPI backend or real database — that wiring is a
  separate coding step afterward (build order steps 2–3 in the dashboard plan).
  Set that expectation so nobody's surprised the first version shows mock data.

- **One security line to hold even in "simple" auth:** when the auth gets coded
  later, hash the password (one call to `bcrypt` or `werkzeug`) rather than
  storing it plaintext. Costs nothing, and means the password column isn't
  readable if the lecturer opens the database via pgAdmin during the demo.
  Everything else (sessions, tokens, reset, verification) stays out of scope and
  is legitimately "future work."

- **Data-model impact of accounts** (for whoever codes the backend): a `users`
  table, and a `user_id` column on `transactions` so each user's data is
  separated. The merchant knowledge base from the point-1 plan
  (`merchant_categories`) stays *shared* across all users — it's general
  knowledge ("Circle K is a convenience store"), not personal data. This is the
  sensible default; note it in the thesis so the choice is explicit.

- **This adds accounts to scope.** Your PRD currently lists "no user accounts /
  auth" as a non-goal. Whoever owns the paper should update that section so the
  document matches what you're building, and move full auth (real security,
  password reset, etc.) into the future-work list rather than leaving auth
  unmentioned.
