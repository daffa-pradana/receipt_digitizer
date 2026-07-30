# Visual design reference

The dashboard UI (Lecturer Feedback #2 — see `../PLAN_DASHBOARD_UI.md`) has
been designed in Claude Design. This folder is the reference for whoever
builds `web/`.

## Source

- **Claude Design artifact:** https://claude.ai/code/artifact/dad6e8fb-1447-420f-82ce-a382b1823f81
  — published, so it's viewable by anyone with the link, no Claude account
  needed. This is the primary way to view and click through the design.
- **Design brief:** `Claude-Design-brief.md` (also in this folder) — the
  original prompt this was generated from, kept for reference on intent
  versus what was actually produced.

## Why the raw export isn't committed here

Claude Design's exported prototype includes three interactive `.dc.html`
files (one per color variant), a `support.js` runtime file, an internal
UI thumbnail, and — in this case — a stray reference image that isn't
part of the actual design output. None of these are committed to this
repo:

- The three `.dc.html` files and `support.js` are static export blobs,
  redundant with the always-available published link above, and
  committing them would go against this repo's existing convention of
  keeping binary/export assets out of git (see `.gitignore`, which
  already excludes the sample receipt photos for the same reason).
- The thumbnail is an internal artifact of Claude Design's own UI, not
  meaningful outside it.

If a frozen local snapshot is ever wanted (e.g. in case the published
link changes or breaks), attach the export to a PR comment on GitHub
rather than committing it — that hosts it permanently on GitHub's own
asset storage without adding binary history to the repository itself.

## What's in the design

Covers all 6 pages from `Claude-Design-brief.md`:

1. Log in
2. Sign up
3. Dashboard
4. Transactions ledger
5. Upload & review flow
6. Profile (including log out)

**Open decision:** the export has three color variants (default, indigo,
terracotta). Which one to actually build is not decided yet — whoever
picks this up should choose (or ask) before or during Phase 8.4 rather
than defaulting silently. Open the published link to compare them.

## How to use this

**This is a visual and interaction reference, not literal source code.**
The published artifact is a static exported prototype — open it to click
through the design — not a React/TypeScript component tree. `web/` should
be built as real React/TypeScript matching this reference (layout,
spacing, color, component behaviour), consuming live data from the
FastAPI layer (`PLAN_DASHBOARD_UI.md` section 6), not by embedding the
export directly.

If a screen's exact behaviour is ambiguous from the static prototype
(e.g. what happens on a validation error), use judgement consistent with
the rest of the app's existing patterns (e.g. the current Streamlit
review table's confidence-flag warnings) rather than inventing new UX
patterns.
