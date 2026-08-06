"""Build-time import: OpenStreetMap Name Suggestion Index (NSI) -> data/brands_id.json.

Not part of the running app - core/ never calls this script or reaches the
network at request time (CLAUDE.md golden rule 5). Run manually and commit
the regenerated data/brands_id.json whenever the seed data needs refreshing:

    python3 scripts/import_nsi.py

docs/PLAN_ACCURACY_CATEGORIZATION.md section 3.4 (Phase 7.4). The output is
loaded by app/core/db.py's init_schema() at seed time, source='nsi'.
"""

import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

NSI_URL = "https://unpkg.com/name-suggestion-index/dist/json/nsi.min.json"
OUTPUT_PATH = Path(__file__).resolve().parents[1] / "data" / "brands_id.json"

# NSI locationSet.include codes that cover Indonesia, beyond the direct ISO
# 3166-1 alpha-2 "id". "001" is UN M49 for World and "142" for Asia - NSI
# uses these macro-codes for globally/regionally scoped brands (e.g. KFC,
# Shell) instead of listing every country individually. This is a
# deliberate simplification: it does not resolve the full UN M49 region
# hierarchy (e.g. "035" South-Eastern Asia), just the two macro-codes that
# actually appear on Indonesia-applicable brands in this dataset as of the
# version pinned below.
INDONESIA_REGION_CODES = {"id", "001", "142"}

# OSM group path -> this app's COICOP-derived category ID (data/categories.json).
# Only groups a photographed retail receipt can plausibly come from (see
# docs/TAXONOMY.md's scope note) are mapped; everything else in NSI is skipped.
GROUP_TO_CATEGORY = {
    "brands/shop/convenience": "groceries",
    "brands/shop/supermarket": "groceries",
    "brands/amenity/fuel": "transport",
    "brands/amenity/pharmacy": "health",
    "brands/amenity/cinema": "entertainment",
    "brands/amenity/cafe": "food_beverage",
    "brands/amenity/fast_food": "food_beverage",
    "brands/amenity/restaurant": "food_beverage",
    "brands/shop/coffee": "food_beverage",
    "brands/shop/tobacco": "tobacco",
}


def fetch_nsi() -> dict:
    print(f"Downloading {NSI_URL} ...", file=sys.stderr)
    with urllib.request.urlopen(NSI_URL, timeout=60) as response:
        return json.load(response)


def applies_to_indonesia(location_set: dict) -> bool:
    """True if an NSI locationSet covers Indonesia.

    Some entries use GeoJSON point+radius circles instead of country codes
    (e.g. a single Spanish or Chinese chain's include list) - those aren't
    strings and are simply not Indonesia, so they're skipped rather than
    resolved geometrically.
    """
    include = location_set.get("include", [])
    exclude = {code for code in location_set.get("exclude", []) if isinstance(code, str)}
    if "id" in exclude:
        return False
    return any(isinstance(code, str) and code in INDONESIA_REGION_CODES for code in include)


def extract_brands(nsi_data: dict) -> list[dict]:
    brands: dict[str, dict] = {}  # lowercased name -> entry, de-dupes across groups
    for group_path, category_id in GROUP_TO_CATEGORY.items():
        group = nsi_data["nsi"].get(group_path)
        if not group:
            continue
        osm_tag = group_path.split("/", 1)[1]  # e.g. "shop/convenience"
        for item in group.get("items", []):
            if not applies_to_indonesia(item.get("locationSet", {})):
                continue
            name = item.get("displayName")
            if not name:
                continue
            brands[name.lower()] = {"name": name, "category": category_id, "osm_tag": osm_tag}
    return sorted(brands.values(), key=lambda brand: brand["name"].lower())


def main() -> None:
    nsi_data = fetch_nsi()
    brands = extract_brands(nsi_data)
    output = {
        "source": "OpenStreetMap Name Suggestion Index (NSI), filtered to Indonesia",
        "source_url": "https://github.com/osmlab/name-suggestion-index",
        "license": "BSD-3-Clause",
        "nsi_version": nsi_data.get("_meta", {}).get("version", "unknown"),
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "brands": brands,
    }
    OUTPUT_PATH.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(brands)} Indonesia-relevant brands to {OUTPUT_PATH}", file=sys.stderr)


if __name__ == "__main__":
    main()
