# Category Taxonomy: COICOP 2018

**Status:** Locked. This is the single canonical source for the app's expense
categories. `data/categories.json` (Action Plan Phase 7.2) implements this
table in code. Other docs (`PRD.md`, `ARCHITECTURE.md`, the accuracy plan)
reference this file rather than restate the table, to avoid two copies
drifting apart.

## Why COICOP

COICOP (Classification of Individual Consumption According to Purpose) is the
UN Statistics Division's international reference classification of household
expenditure, grouping consumption into categories by the purpose they fulfil.
COICOP 2018 was endorsed by the UN Statistical Commission in March 2018 as the
standard for countries to adopt.

This matters specifically for an Indonesian thesis: Indonesia's own
statistics agency, BPS, uses COICOP for the Susenas household consumption
survey. So the taxonomy answer to "why these categories" is not a design
opinion — it's "we follow the classification BPS itself uses for household
consumption expenditure," which is a real, checkable claim.

COICOP has four levels of granularity (divisions, groups, classes,
subclasses). This app uses **divisions only** (the coarsest, 2-digit level)
— enough for a personal expense pie chart, not so granular it becomes
unusable.

## Divisions used in this MVP

COICOP has 15 divisions total. Divisions 14–15 (non-profit institutions and
general government consumption) don't apply to a personal expense app and
are dropped entirely. Of the remaining 13, this MVP uses the 7 that a
**photographed retail receipt** can actually produce — as distinct from all
household spending in general. Rent, insurance, and tuition are real
household expenses, but they don't arrive as printed point-of-sale receipts,
so they're out of scope for what this app's input can capture.

| Category ID | Label (UI) | COICOP division | COICOP name |
|---|---|---|---|
| `groceries` | Groceries | 01 | Food and non-alcoholic beverages |
| `tobacco` | Tobacco | 02 | Alcoholic beverages, tobacco and narcotics |
| `health` | Pharmacy & Personal Care | 06 (+13.1) | Health |
| `transport` | Transport | 07 | Transport |
| `communication` | Pulsa & Communication | 08 | Information and communication |
| `entertainment` | Entertainment | 09 | Recreation, sport and culture |
| `food_beverage` | F&B | 11 | Restaurants and accommodation services |
| `uncategorised` | Uncategorised | — | Not a COICOP division. Operational fallback only: the pipeline found no confident match. |

## Explicitly out of scope for this MVP

Real household spending, but not something a retail receipt produces, so
deliberately not included:

- **03** Clothing and footwear
- **04** Housing, water, electricity, gas and other fuels
- **05** Furnishings, household equipment and routine household maintenance
- **10** Education services
- **12** Insurance and financial services

Documented here on purpose, so a "why not X category" question in the
defense has a prepared, principled answer instead of an improvised one.

## Simplification called out on purpose

COICOP treats Health (06, medicines) and Personal Care (13.1, e.g. toiletries)
as separate divisions. This MVP merges them into one `health` bucket for
pie-chart simplicity — a deliberate call, not an oversight. State this
explicitly if asked in the defense.

## Where keywords live

The keyword lists that map OCR'd merchant text to each category above live in
`data/categories.json`, not in this file and not hardcoded in `extract.py`.
This file defines *what the categories are and why*; `categories.json` is the
editable data implementing them (including the file your brother edits via
GitHub's web UI — see `ACTION_PLAN.md`'s "Ongoing" section).
