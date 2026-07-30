# PRD: AI Receipt Digitizer (Buku Kas Digital)

**Status:** Updated after two rounds of lecturer feedback. See
`PLAN_ACCURACY_CATEGORIZATION.md` and `PLAN_DASHBOARD_UI.md` (both locked)
for the full rationale behind the changes in this revision. Live build
progress is tracked in `ACTION_PLAN.md`.
**Author:** (siapahayooo1709, thesis owner)
**Reviewer / co-dev:** Daffa
**Repo owner identity:** daffaarravi@gmail.com

---

## 1. Problem

Manual bookkeeping from paper receipts is slow and error prone. People take
photos of receipts and never transcribe them, so they lose track of where
money goes. We want a tool that turns a stack of receipt photos into a
structured, categorised expense record with almost no typing, and presents
it as more than a single chart.

## 2. Goals

- Let a user upload up to 5 receipt photos in one session (camera or file).
- Automatically read each receipt and extract two things: the total amount
  and a spending category.
- Categorize against a principled taxonomy (COICOP 2018 — see
  `TAXONOMY.md`), with a categorization knowledge base that improves as
  users correct mistakes (see `PLAN_ACCURACY_CATEGORIZATION.md`).
- Show the extracted data in an editable table so the user can fix OCR
  mistakes — including confirming a transaction date — before saving.
- Persist confirmed records to a database.
- Present saved expenses as an interactive dashboard: KPI summary cards, a
  transaction ledger, a spending-over-time trend, and a filterable category
  breakdown (see `PLAN_DASHBOARD_UI.md`) — not just a single pie chart.
- Support simple multi-user accounts (sign up, log in, log out) so more
  than one person's expenses can be tracked separately.
- Run fully local for the demo, with zero paid services, and be
  reproducible on any machine via Docker.

## 3. Non-goals (MVP)

- **Accounts are intentionally minimal.** Sign up, log in, log out only —
  no password reset, email verification, OAuth, or production-grade
  security hardening. (Revised from the original "no user accounts" scope
  — see `PLAN_DASHBOARD_UI.md` §4 for why this changed and what "minimal"
  means concretely.)
- No line-item level parsing (we capture the total per receipt, not every
  product line).
- No trained ML classifier. Category assignment is rule-based / knowledge-based
  for the MVP (see honest AI framing, section 8).
- No mobile native app. Responsive web is enough.
- No multi-currency. Indonesian Rupiah only.
- **No budgets, income tracking, financial goals, or forecasting.** This
  remains an expense *logger*, not a bank-connected finance platform — a
  deliberate scope boundary, not an oversight. See `PLAN_DASHBOARD_UI.md`
  §1.
- No bank account sync.

## 4. Target user

siapahayooo1709 and Daffa — students who want a quick personal expense
tracker, now each under their own account. Non-technical end use. Uses a
phone camera and a laptop/desktop browser.

## 5. Functional requirements

### FR1: Batch upload
- Accept 1 to 5 image files (jpg, jpeg, png) per session.
- Reject more than 5 with a clear message.
- Files held in memory only; nothing written to disk before the user saves.

### FR2: Preprocessing
- Resize large phone photos to a working width (target ~800 to 1000 px).
- Convert to grayscale.
- Apply adaptive thresholding to raise text contrast on uneven lighting.

### FR3: OCR extraction
- Run OCR on each preprocessed image and return recognised text with confidence.
- This is the AI / deep learning component (see section 8).

### FR4: Amount + category extraction
- From the OCR text, find the total spend using keyword-anchored regex and
  Indonesian number format (dot as thousands separator, e.g. `Rp 25.000`).
- Assign a category via the categorization cascade in
  `PLAN_ACCURACY_CATEGORIZATION.md`: a learned merchant knowledge base
  first, then fuzzy-matched seed keywords (COICOP-tagged, `TAXONOMY.md`),
  then receipt-body keywords, defaulting to Uncategorised.

### FR5: Interactive validation
- Show all extracted rows (filename, merchant guess, category, amount,
  transaction date, OCR confidence) in an editable table.
- The user can correct any cell, including confirming the transaction date
  (manually set, not OCR-extracted — see `PLAN_DASHBOARD_UI.md` §3).
- Nothing is saved until the user clicks Save.
- On Save, any category correction also updates the shared merchant
  knowledge base (see FR8), so the same merchant is recognised correctly
  next time.

### FR6: Persistence
- On Save, insert the confirmed rows into PostgreSQL, scoped to the logged-in
  user.
- Store: id, source filename, merchant, category, amount, transaction date,
  raw OCR text (for audit), user id, created_at.

### FR7: Dashboard
- KPI summary cards: total spent, transaction count, top category, largest
  expense, average spend.
- Transaction ledger: sortable, filterable list of saved expenses.
- Spending-over-time chart: bar or line, by day / week / month.
- Category breakdown chart: pie/donut, filterable by time period.
- All views scoped to the logged-in user's own data.

### FR8: Categorization knowledge base
- Maintain a merchant → category mapping, seeded from a COICOP-tagged
  keyword dictionary and the OpenStreetMap Name Suggestion Index
  (Indonesia only), and refined by confirmed user corrections.
- This mapping is shared across all user accounts (it's general knowledge,
  not personal data).
- Full design: `PLAN_ACCURACY_CATEGORIZATION.md`.

### FR9: Accounts
- Sign up with email + password; log in; log out.
- Each user sees only their own transactions.
- Passwords are hashed (never stored in plaintext) — the one non-negotiable
  security measure at this scope; everything else is out of scope (see
  Non-goals).

## 6. Non-functional requirements

- **Local first:** the whole app runs offline on a laptop for the demo.
  OCR models are baked into the Docker image so no internet is needed on
  demo day. This applies to categorization too — no runtime calls to
  Wikidata, cloud OCR, or cloud LLMs (see `PLAN_ACCURACY_CATEGORIZATION.md`
  §1, "Runtime network access").
- **Free:** every runtime dependency is open source and free. The only
  optional cost is a small VPS after the demo.
- **Reproducible:** `docker compose up` starts the app and database with no
  manual setup beyond copying `.env`.
- **Portable:** siapahayooo1709 can clone the repo and run the exact same stack.
- **Acceptable latency:** OCR on CPU may take a few seconds per image.
  Acceptable for 5 images in a demo.
- **Auth baseline:** passwords hashed at rest. No stronger guarantee is
  claimed or required at this scope.

## 7. Success metrics (demo)

- Upload 5 real receipts, get a total extracted for at least 4 of them
  without manual retype.
- A merchant not in the seed dictionary (e.g. "Circle K"), once corrected
  once, is categorised correctly on a subsequent receipt without a code
  change.
- Correct any misread cell in the table, confirm a transaction date, and
  save successfully.
- Dashboard (KPIs, trend, category breakdown, ledger) reflects saved data
  correctly and updates after each save.
- Two different accounts see only their own data.
- Fresh clone on siapahayooo1709's machine runs with one command.

## 8. Honest AI framing (important for the defense)

Be precise with the lecturer about what is and is not machine learning.
This protects the thesis under questioning.

- **Machine learning / deep learning:** the OCR stage. Text detection uses
  a CRAFT-style detector and recognition uses a CRNN (ResNet + LSTM) model,
  both via EasyOCR. This is the genuine AI contribution.
- **Classical computer vision:** the OpenCV preprocessing (resize,
  grayscale, adaptive threshold). Not learned, but standard and defensible.
- **Rule-based / knowledge-based, not ML:** amount extraction (regex) and
  category assignment. Category assignment is a cascade of classical string
  matching (exact, then fuzzy via RapidFuzz) against a knowledge base that
  starts from a curated seed (COICOP-tagged keywords, `TAXONOMY.md`) and a
  public geographic dataset (OSM Name Suggestion Index), then grows from
  confirmed human corrections. This is deliberately called a "human-in-the-loop
  knowledge base," not "learning" or "machine learning" — there is no model,
  no training, no loss function. A trained category classifier remains
  future work, not claimed as done.
- **Human in the loop:** the editable validation table is a deliberate
  design response to imperfect OCR, not a workaround to hide. Frame it as a
  strength — and note it now does double duty: it corrects errors *and*
  feeds the categorization knowledge base.

## 9. Risks and assumptions

- OCR accuracy on crumpled thermal receipts is imperfect. Mitigation:
  preprocessing plus the human validation step.
- EasyOCR pulls PyTorch, so the first Docker build is large and slow.
  Mitigation: build the image the night before, models baked in.
- Photos taken at an angle reduce accuracy. Out of scope for MVP; note
  deskew as future work.
- Adding accounts and a full frontend increases scope relative to the
  original MVP. Mitigation: auth is kept deliberately minimal (no security
  hardening beyond password hashing), and the dashboard's feature set was
  scoped down to a small, defensible list (`PLAN_DASHBOARD_UI.md` §2)
  rather than a full finance-app feature set.

## 10. Scope split

| Phase | Contents |
|---|---|
| Original MVP (demoed) | FR1–FR7 (batch upload through dashboard, pre-accounts) with Streamlit UI, PostgreSQL, Docker, rule-based extraction |
| Current revision (this PRD) | Adds FR8 (categorization knowledge base) and FR9 (accounts); replaces the single pie chart with the dashboard in FR7; replaces Streamlit with a TypeScript frontend behind a FastAPI layer |
| Post-demo | Deploy to a small VPS (after the current revision lands), deskew, trained classifier, line-item parsing, hardened auth if pursued further |
