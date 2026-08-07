import json
import re
from pathlib import Path

from rapidfuzz import fuzz

# Priority order matters: more specific/reliable keywords are checked first,
# so "Total" wins over "Tunai" (cash given) when both appear on a receipt.
TOTAL_KEYWORDS = (
    r"grand\s*total",
    r"total\s*belanja",
    r"total",
    r"tunai",
    r"bayar",
    r"netto",
)

EXCLUDE_PATTERN = re.compile(r"kembali|change", re.IGNORECASE)

AMOUNT_PATTERN = re.compile(
    r"rp\.?\s*(\d{1,3}(?:[.,]\d{3})+)|(\d{1,3}(?:[.,]\d{3})+)",
    re.IGNORECASE,
)

CATEGORIES_FILE = Path(__file__).resolve().parents[2] / "data" / "categories.json"


def _load_category_records() -> list[dict]:
    data = json.loads(CATEGORIES_FILE.read_text(encoding="utf-8"))
    return data["categories"]


# Order matters: _match_known_merchant breaks ties by first match found, so
# iteration order must match the file's category order (preserved by dict
# insertion order in Python 3.7+).
CATEGORY_RECORDS = _load_category_records()

# {label: keywords}, e.g. "Groceries" -> ("alfamart", "indomaret", ...)
CATEGORIES = {record["label"]: tuple(record["keywords"]) for record in CATEGORY_RECORDS}

# {label: content_keywords}, e.g. "Tobacco" -> ("rokok", "gudang garam", ...).
# Unlike CATEGORIES (merchant/brand names), these are product or receipt-body
# words - a last-resort signal for when the merchant itself can't be
# identified at all (cascade step 4, docs/PLAN_ACCURACY_CATEGORIZATION.md
# section 3.2).
CONTENT_KEYWORDS = {
    record["label"]: tuple(record.get("content_keywords", ())) for record in CATEGORY_RECORDS
}

# merchant_categories.category stores COICOP-derived category IDs (e.g.
# "groceries"), while transactions.category and the UI use display labels
# (e.g. "Groceries") - these two maps convert between them.
ID_TO_LABEL = {record["id"]: record["label"] for record in CATEGORY_RECORDS}
LABEL_TO_ID = {record["label"]: record["id"] for record in CATEGORY_RECORDS}

DEFAULT_CATEGORY = "Uncategorised"

_LEGAL_SUFFIX_PATTERN = re.compile(r"\b(pt|cv|tbk)\b\.?", re.IGNORECASE)
_NON_ALNUM_PATTERN = re.compile(r"[^a-z0-9\s]")


def normalize_merchant_key(name: str) -> str:
    """Normalise a merchant name into merchant_categories' lookup key.

    Lowercase, legal suffixes (PT/CV/Tbk) and punctuation stripped, so
    "PT. Circle K Indonesia, Tbk" and "Circle K" converge on the same key.
    """
    lowered = _LEGAL_SUFFIX_PATTERN.sub(" ", name.lower())
    lowered = _NON_ALNUM_PATTERN.sub(" ", lowered)
    return re.sub(r"\s+", " ", lowered).strip()

# Rule-based, not ML: rapidfuzz scores classic edit-distance similarity between
# two strings, the same bucket as the regex/dictionary matching above. OCR
# regularly drops or swaps a character in a keyword (e.g. "TUKU" -> "TUU"),
# which breaks an exact substring check, so keywords are matched fuzzily
# against a similarity threshold instead. 85 was picked empirically: high
# enough that unrelated receipt text (e.g. "BENGKEL MOTOR JAYA") doesn't
# cross it by chance, low enough to still catch one-character OCR typos.
FUZZY_MATCH_THRESHOLD = 85


def normalize_amount(raw: str) -> float:
    """Indonesian formatting: dot/comma are thousands separators, e.g. '25.000' -> 25000."""
    return float(raw.replace(".", "").replace(",", ""))


def find_amount(text: str) -> float | None:
    lines = [line for line in text.splitlines() if not EXCLUDE_PATTERN.search(line)]

    for keyword in TOTAL_KEYWORDS:
        for index, line in enumerate(lines):
            if not re.search(keyword, line, re.IGNORECASE):
                continue
            match = AMOUNT_PATTERN.search(line)
            if match:
                return normalize_amount(match.group(1) or match.group(2))
            # OCR frequently detects a label and its amount as separate line
            # boxes (e.g. "TOTAL BELANJA" / "62,100" on their own lines), so
            # fall back to the very next line when the keyword line itself
            # has no digits.
            if index + 1 < len(lines):
                next_match = AMOUNT_PATTERN.search(lines[index + 1])
                if next_match:
                    return normalize_amount(next_match.group(1) or next_match.group(2))

    return _largest_amount(lines)


def _largest_amount(lines: list[str]) -> float | None:
    amounts = [
        normalize_amount(match.group(1) or match.group(2))
        for line in lines
        for match in AMOUNT_PATTERN.finditer(line)
    ]
    return max(amounts) if amounts else None


def _best_category_match(lowered_text: str, keyword_map: dict[str, tuple[str, ...]]) -> tuple[str, str] | None:
    """Fuzzy keyword lookup against a {label: keywords} map, tolerant of OCR typos.

    Scores every keyword with rapidfuzz's partial_ratio (best-aligned
    substring similarity) and keeps the highest-scoring keyword that clears
    FUZZY_MATCH_THRESHOLD. Ties keep the first keyword found, so results are
    deterministic given the map's fixed iteration order.
    """
    best: tuple[float, str, str] | None = None
    for category, keywords in keyword_map.items():
        for keyword in keywords:
            score = fuzz.partial_ratio(keyword, lowered_text)
            if score >= FUZZY_MATCH_THRESHOLD and (best is None or score > best[0]):
                best = (score, category, keyword)
    return (best[1], best[2]) if best else None


def _match_known_merchant(lowered_text: str) -> tuple[str, str] | None:
    """Fuzzy match against CATEGORIES (merchant/brand keywords)."""
    return _best_category_match(lowered_text, CATEGORIES)


def _match_content_keyword(lowered_text: str) -> tuple[str, str] | None:
    """Fuzzy match against CONTENT_KEYWORDS (receipt-body product/context words)."""
    return _best_category_match(lowered_text, CONTENT_KEYWORDS)


def _best_fuzzy_key(key: str, candidates) -> str | None:
    """Highest-scoring candidate key that clears FUZZY_MATCH_THRESHOLD, or None."""
    best_score = 0.0
    best_candidate = None
    for candidate in candidates:
        score = fuzz.ratio(key, candidate)
        if score > best_score:
            best_score, best_candidate = score, candidate
    return best_candidate if best_score >= FUZZY_MATCH_THRESHOLD else None


def find_category(text: str, merchant_lookup: dict[str, str] | None = None) -> str:
    """Categorisation cascade (docs/PLAN_ACCURACY_CATEGORIZATION.md section 3.2).

    1. Exact match on the normalised merchant name in merchant_lookup
       (merchant_categories table: user corrections + seed + NSI data).
    2. Fuzzy match against merchant_lookup's keys.
    3. Fuzzy keyword match against data/categories.json's merchant/brand
       keywords (pre-7.3 behaviour), used whenever merchant_lookup is
       empty/unset or steps 1-2 miss.
    4. Fuzzy match against data/categories.json's content_keywords - product
       or receipt-body words (e.g. "rokok", "pertalite") that identify a
       category even when the merchant name itself is unrecognisable or too
       OCR-mangled to match at all.
    merchant_lookup is caller-supplied (not queried here) so this stays a
    pure function extract.py's tests can exercise without a database.
    """
    if merchant_lookup:
        merchant_key = normalize_merchant_key(find_merchant(text))
        if merchant_key in merchant_lookup:
            return ID_TO_LABEL.get(merchant_lookup[merchant_key], DEFAULT_CATEGORY)

        fuzzy_key = _best_fuzzy_key(merchant_key, merchant_lookup.keys())
        if fuzzy_key:
            return ID_TO_LABEL.get(merchant_lookup[fuzzy_key], DEFAULT_CATEGORY)

    lowered_text = text.lower()
    match = _match_known_merchant(lowered_text)
    if match:
        return match[0]

    content_match = _match_content_keyword(lowered_text)
    return content_match[0] if content_match else DEFAULT_CATEGORY


MERCHANT_ZONE_EDGE_LINES = 3


def _merchant_zone(text: str) -> str:
    """The first/last few non-empty lines - where a store name or contact
    footer actually lives, as opposed to the line-item body in between.

    Restricting the merchant-keyword fallback to this zone (rather than the
    whole receipt) matters because a coincidental keyword match against a
    *product* name in the body (e.g. "Kopi" as a menu item on a bakery's
    receipt, brand keyword "kopi") would otherwise wrongly override a
    perfectly readable header just because that keyword isn't repeated in
    the header itself.
    """
    lines = [line for line in text.splitlines() if line.strip()]
    zone_lines = lines[:MERCHANT_ZONE_EDGE_LINES] + lines[-MERCHANT_ZONE_EDGE_LINES:]
    return "\n".join(zone_lines)


def find_merchant(text: str) -> str:
    first_line = ""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            first_line = stripped
            break

    # Receipt headers (store name/logo) are often the worst-OCR'd part of the
    # image. If the first line doesn't already contain a known merchant
    # keyword, prefer that keyword - but only if it's found near the top or
    # bottom of the receipt (e.g. a garbled header, or a footer contact
    # line), not anywhere in the line-item body.
    match = _match_known_merchant(_merchant_zone(text).lower())
    if match and match[1] not in first_line.lower():
        return match[1].title()

    return first_line


def extract(
    full_text: str, confidence: float = 0.0, merchant_lookup: dict[str, str] | None = None
) -> dict:
    return {
        "merchant": find_merchant(full_text),
        "category": find_category(full_text, merchant_lookup=merchant_lookup),
        "amount": find_amount(full_text),
        "confidence": confidence,
    }


def merchant_category_entry(merchant: str, category_label: str) -> tuple[str, str, str] | None:
    """(merchant_key, display_name, category_id) for db.upsert_merchant_categories, or None to skip.

    Skips rows with no merchant name or a category with no COICOP ID (i.e.
    DEFAULT_CATEGORY - there's no confirmed knowledge to write back). Shared
    by both the Streamlit review table's Save button and the FastAPI
    /transactions endpoint, so the write-back rule only lives in one place.
    """
    category_id = LABEL_TO_ID.get(category_label)
    if not merchant or category_id is None:
        return None
    return (normalize_merchant_key(merchant), merchant, category_id)
