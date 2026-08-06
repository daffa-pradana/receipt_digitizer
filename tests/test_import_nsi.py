import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from import_nsi import applies_to_indonesia, extract_brands  # noqa: E402


def test_applies_to_indonesia_direct_country_code():
    assert applies_to_indonesia({"include": ["id"]}) is True


def test_applies_to_indonesia_worldwide_brand():
    # Brands like KFC/Shell use "001" (UN M49 World) with an exclude list of
    # countries that have a regional variant instead - Indonesia isn't one.
    assert applies_to_indonesia({"include": ["001"], "exclude": ["jp", "eg"]}) is True


def test_applies_to_indonesia_worldwide_brand_excluding_indonesia():
    assert applies_to_indonesia({"include": ["001"], "exclude": ["id"]}) is False


def test_applies_to_indonesia_unrelated_country():
    assert applies_to_indonesia({"include": ["us", "ca"]}) is False


def test_applies_to_indonesia_ignores_geojson_point_circles():
    # Some NSI entries scope by [lon, lat, radius_km] instead of a country
    # code (e.g. a single Spanish or Chinese chain) - not a string, and
    # never Indonesia, so it must not crash or false-positive.
    assert applies_to_indonesia({"include": [[-0.3, 38.6983, 60]]}) is False


def test_extract_brands_maps_group_to_category_and_dedupes():
    nsi_data = {
        "nsi": {
            "brands/shop/convenience": {
                "items": [
                    {
                        "displayName": "Circle K",
                        "locationSet": {"include": ["id"]},
                    },
                    {
                        "displayName": "Circle K",  # duplicate across items, e.g. multiple wikidata IDs
                        "locationSet": {"include": ["id"]},
                    },
                    {
                        "displayName": "Some US Chain",
                        "locationSet": {"include": ["us"]},
                    },
                ]
            },
        }
    }
    brands = extract_brands(nsi_data)
    assert brands == [{"name": "Circle K", "category": "groceries", "osm_tag": "shop/convenience"}]
