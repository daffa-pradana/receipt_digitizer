# Plan: Extraction Accuracy & Categorization (Lecturer Feedback #1)

**Status:** Locked. This is the plan — implementation should follow this
document, not deviate from it. If a real blocker forces a change, update
this doc in the same PR that changes course, so there's always one current
source of truth. Live progress against this plan is tracked as **Phase 7**
in `ACTION_PLAN.md` — check there for current status, not here.

**Feedback being addressed:** OCR-based extraction accuracy is limited, and
categorization fails on merchants outside the current keyword list (example
raised: "Circle K" isn't recognized and falls to Uncategorised).

---

## 1. Decisions made (and why), for the thesis writeup

These are settled. Restating them here so the paper's methodology section
has a single citable source, and so we stop re-litigating them.

| Decision | Chosen | Rejected | Why |
|---|---|---|---|
| Fuzzy string matching | RapidFuzz (Python) | — | Free, MIT, fast, already merged to `main` |
| Category taxonomy | COICOP 2018 (UN Statistics Division) | Ad-hoc labels, MCC (ISO 18245) | International household-expenditure standard; BPS uses it for Susenas, giving an Indonesia-specific citation. MCC is payment-industry-centric and too granular (~1000 codes) for a personal pie chart. Full taxonomy: see `docs/TAXONOMY.md`. |
| Merchant knowledge storage | New table in existing PostgreSQL | MongoDB, Elasticsearch | Small dataset (hundreds to low thousands of rows), needs to join against `transactions`, no schema flexibility need. Elasticsearch's own minimum footprint (1-2GB JVM heap) risks the demo laptop; MongoDB adds a second database service for no benefit here. |
| Seed data for merchant knowledge | Existing `CATEGORIES` dict + OpenStreetMap Name Suggestion Index (NSI), filtered to Indonesia | Kaggle datasets, web scraping | NSI has clear BSD-3-Clause licensing and real Indonesian brand coverage; Kaggle merchant datasets are US-centric with inconsistent licensing; scraping is unnecessary when an open, licensed, bulk-downloadable dataset already exists. |
| Runtime network access | None. All lookups are against local Postgres / baked-in data. | Live API calls to Wikidata, cloud OCR, cloud LLMs | PRD requires the demo to run fully offline, no internet on demo day. Any enrichment from the internet happens at build/seed time, never during extraction. |
| "Learning" terminology | "Human-in-the-loop knowledge base with incremental acquisition" | "Machine learning", "continuous learning" | No model, no training, no loss function. Calling it ML invites a question the system can't answer. This framing is honest and still a legitimate contribution. |

---

## 2. The taxonomy

See **`docs/TAXONOMY.md`** for the full COICOP-derived category list,
what's explicitly out of scope, and the citable BPS/Susenas rationale. Not
repeated here to keep one canonical source.

---

## 3. Architecture

### 3.1 Data files and schema

**`data/categories.json`** (new file, replaces the in-code `CATEGORIES`
dict in `extract.py`):
```json
{
  "taxonomy": "COICOP 2018 (UN Statistics Division), divisions only",
  "categories": [
    {
      "id": "groceries",
      "label": "Groceries",
      "coicop_division": "01",
      "coicop_label": "Food and non-alcoholic beverages",
      "keywords": ["alfamart", "indomaret", "superindo", "hypermart", "giant"]
    }
  ]
}
```
Rationale: data belongs in a data file, not buried in Python. This is also
the file your brother edits via the GitHub web UI (his existing,
no-terminal contribution path from `ACTION_PLAN.md`) — JSON is safer for
him to hand-edit than a Python dict, and GitHub's web editor validates JSON
syntax.

**New Postgres table** `merchant_categories`:
```sql
CREATE TABLE IF NOT EXISTS merchant_categories (
    merchant_key    TEXT PRIMARY KEY,   -- normalised: lowercase, no punctuation/legal suffixes
    display_name    TEXT,
    category        TEXT NOT NULL,      -- one of the category IDs in data/categories.json
    source          TEXT NOT NULL,      -- 'user' | 'seed' | 'nsi'
    times_confirmed INT  NOT NULL DEFAULT 1,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
```
This is the "learning" layer. It is shared across all user accounts (see
`PLAN_DASHBOARD_UI.md` for the accounts feature) — merchant knowledge like
"Circle K is a convenience store" is general knowledge, not personal data,
so there is no `user_id` on this table.

### 3.2 Extraction cascade

`extract.py`'s category lookup becomes an ordered cascade, stopping at the
first confident hit:

1. Exact match on normalised `merchant_key` in `merchant_categories`
2. Fuzzy match (RapidFuzz) against keys in `merchant_categories`, threshold ~85
3. `data/categories.json` keywords + RapidFuzz — current merged behaviour
4. Receipt-body keyword fallback (full OCR text, not just the merchant
   line — catches signals like `ROKOK`, `PERTALITE`, `APOTEK`, `STUDIO`
   when the merchant name itself is OCR-mangled)
5. `uncategorised` + existing ⚠️ confidence flag in the review table

### 3.3 Write-back

On Save in the review table (Streamlit today, the new web UI once Phase 8
lands), for each confirmed row: upsert `merchant_key → category` into
`merchant_categories` with `source='user'`, `ON CONFLICT DO UPDATE SET
category = EXCLUDED.category, times_confirmed = merchant_categories.times_confirmed
+ 1`. A user correction always overwrites a seeded row. This is the
mechanism that makes "Circle K" get remembered after being fixed once.

### 3.4 Seeding

Two seed sources, both loaded into `merchant_categories` at
`init_schema()` time (idempotent — `ON CONFLICT DO NOTHING` so it never
clobbers user corrections):
- `source='seed'`: rows generated from `data/categories.json`
- `source='nsi'`: rows from a build-time script that downloads NSI,
  filters to `locationSet` including Indonesia, and maps OSM tags to the
  COICOP-derived category IDs in `docs/TAXONOMY.md` (e.g. `shop=convenience` →
  `groceries`, `amenity=fuel` → `transport`, `amenity=pharmacy` →
  `health`, `amenity=cinema` → `entertainment`). Output committed as
  `data/brands_id.json`, refreshed manually via an occasional PR — not a
  runtime dependency.

### 3.5 Explicitly deferred (not in this plan, don't relitigate mid-implementation)

- **`pg_trgm`** (Postgres-native fuzzy matching): noted as the scaling
  path if `merchant_categories` ever grows large enough that Python-side
  RapidFuzz scanning becomes slow. Not needed at this data size. Mention
  in the thesis as awareness of the ceiling, don't implement.
- **Live Wikidata lookups**: useful conceptually, violates the offline
  requirement if done at extraction time. Not implemented; NSI's
  build-time snapshot covers the same need without the runtime dependency.
- **Local LLM/VLM fallback**: technically free (Ollama, local), but
  CPU latency is unvalidated against the PRD's few-seconds-per-image bar.
  Future work only, not part of this plan.

---

## 4. Implementation phases

Tracked live as **Phase 7** in `ACTION_PLAN.md`. Summary:

| # | Scope | Depends on |
|---|---|---|
| 7.0 | RapidFuzz keyword matching in `extract.py` | — (✅ done, merged) |
| 7.1 | Write `docs/TAXONOMY.md` recording the COICOP decision | — (✅ done — this handoff) |
| 7.2 | Extract `CATEGORIES` dict → `data/categories.json` with COICOP metadata; pure refactor, no behaviour change | 7.1 |
| 7.3 | `merchant_categories` table + `init_schema()` seeding from `categories.json` + write-back on Save + cascade steps 1–3 | 7.2 |
| 7.4 | NSI import script → `data/brands_id.json`, seeded as `source='nsi'` | 7.3 |
| 7.5 | Receipt-body keyword fallback (cascade step 4) | 7.2, independent of 7.3/7.4 |

Phase 7.3 is the one that actually fixes the Circle K case end to end and
is the centerpiece of this feedback response. 7.4 and 7.5 are coverage
improvements on top of a working foundation.

---

## 5. What to say in the defense

- **On accuracy:** the OCR layer (EasyOCR, deep learning) is unchanged;
  what improved is the rule-based layer around it — fuzzy matching for
  OCR near-misses, and a knowledge base that starts from a curated seed
  and a public geographic dataset, then grows from confirmed human
  corrections.
- **On categorization design:** taxonomy follows COICOP 2018, the UN
  standard BPS itself uses for household consumption in Susenas — not an
  arbitrary label set.
- **On "is this AI":** no part of section 3 above is machine learning.
  It's classical string matching plus a persistence layer. Say this
  proactively rather than waiting to be asked.
