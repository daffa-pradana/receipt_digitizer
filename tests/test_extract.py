from app.core.extract import (
    extract,
    find_amount,
    find_category,
    find_merchant,
    merchant_category_entry,
    normalize_amount,
    normalize_merchant_key,
)


def test_normalize_amount_indonesian_thousands():
    assert normalize_amount("25.000") == 25000.0


def test_finds_amount_with_rp_prefix():
    text = "ALFAMART\nTotal: Rp 25.000\nTunai: Rp 30.000"
    assert find_amount(text) == 25000.0


def test_finds_amount_total_belanja_without_prefix():
    text = "WARUNG MAKAN\nTotal Belanja 150.000\nBayar 150.000"
    assert find_amount(text) == 150000.0


def test_does_not_pick_change_as_total():
    text = "TOKO\nTunai Rp 200.000\nKembali Rp 50.000\nTotal Rp 150.000"
    assert find_amount(text) == 150000.0


def test_falls_back_to_largest_amount_without_keyword():
    text = "RANDOM RECEIPT\n25.000\n10.000"
    assert find_amount(text) == 25000.0


def test_no_amount_found_returns_none():
    assert find_amount("NO NUMBERS HERE") is None


def test_finds_amount_with_comma_thousands_separator():
    # Not every receipt follows the dot-as-thousands convention in practice.
    text = "TOKO\nTotal: 62,100"
    assert find_amount(text) == 62100.0


def test_finds_amount_when_keyword_and_value_are_on_separate_ocr_lines():
    # Reproduces a real Indomaret receipt: EasyOCR frequently detects a
    # label and its amount as separate line boxes, and this one used a
    # comma thousands separator with no "Rp" prefix.
    text = "\n".join(
        [
            "BUKiT RIVARIA SEKTOR 2",
            "TOTAL BELANJH",  # OCR misread of "TOTAL BELANJA"
            "62,100",
            "NoN   TunAi",
            "62,100",
        ]
    )
    assert find_amount(text) == 62100.0


def test_category_matches_known_merchant():
    text = "ALFAMART SUKAJADI\nTotal Rp 25.000"
    assert find_category(text) == "Groceries"


def test_category_defaults_to_uncategorised():
    text = "SOME UNKNOWN SHOP\nTotal Rp 25.000"
    assert find_category(text) == "Uncategorised"


def test_merchant_uses_first_line_when_it_already_names_the_brand():
    text = "KOPI KENANGAN\nTotal Rp 25.000"
    assert find_merchant(text) == "KOPI KENANGAN"


def test_merchant_falls_back_to_known_keyword_when_header_is_garbled():
    # Reproduces the real Indomaret receipt: the store name/logo OCR'd as
    # garbage, but "indomaret" is still readable from a footer contact line.
    text = "\n".join(
        [
            "JL",
            "E_WITRI",
            "SEkTCR2 BlOK",
            "KONTAK@INDOMARET.CO.ID",
        ]
    )
    assert find_merchant(text) == "Indomaret"


def test_category_and_merchant_for_toll_receipt():
    # Reproduces a real, heavily-garbled Cinere-Jagorawi toll receipt: almost
    # nothing OCR'd cleanly, but "TOLL" and "e-Toll" survived intact.
    text = "\n".join(
        [
            "WT: 1 {ANSLINCKAR Kita",
            "JAGOQAMI TOLL",
            "GUL-| e-Toll Handiri",
        ]
    )
    assert find_category(text) == "Transport"
    assert find_merchant(text) == "Toll"


def test_category_and_merchant_for_cinema_receipt():
    # Reproduces a real m-tix (cinema) e-ticket receipt: the app's own name
    # OCR'd as garbage ("Bix"), but "Cinema XXI" survived as "GoncmaXXI".
    text = "\n".join(
        [
            "Bix",
            "Detail pesenanmudimtix)",
            "GoncmaXXI",
            "Total payment)",
            "Rp236.000,00",
        ]
    )
    assert find_category(text) == "Entertainment"
    assert find_merchant(text) == "Xxi"


def test_category_and_merchant_for_traveloka_receipt():
    # Reproduces a real Traveloka flight e-receipt: badly garbled overall,
    # but "traveloka" survived clean enough to substring-match.
    text = "\n".join(
        [
            "6.25 @@ #",
            "(traveloka",
            "TOTAL",
            "1.n30",
        ]
    )
    assert find_category(text) == "Transport"
    assert find_merchant(text) == "Traveloka"


def test_category_matches_fuzzy_ocr_typo():
    # Reproduces a real "Kopi Tuku" receipt where the merchant name OCR'd as
    # "TUU" (dropped the "k"), losing the exact substring match against the
    # "tuku" keyword. Fuzzy matching should still catch the near-miss.
    text = "\n".join(["TUU", "Jl Kemang Raya", "Total Rp 25.000"])
    assert find_category(text) == "F&B"


def test_fuzzy_matching_does_not_over_match_unrelated_text():
    # "giant" (Groceries) is a partial, coincidental fuzzy match against this
    # unrelated car workshop receipt, but it shouldn't clear the threshold.
    text = "\n".join(["BENGKEL MOTOR JAYA", "Ganti Oli", "Total Rp 85.000"])
    assert find_category(text) == "Uncategorised"


def test_extract_returns_full_result():
    text = "KOPI KENANGAN\nTotal Rp 25.000"
    result = extract(text, confidence=0.87)
    assert result == {
        "merchant": "KOPI KENANGAN",
        "category": "F&B",
        "amount": 25000.0,
        "confidence": 0.87,
    }


def test_normalize_merchant_key_strips_legal_suffix_and_punctuation():
    assert normalize_merchant_key("PT. Circle K Indonesia, Tbk") == "circle k indonesia"


def test_normalize_merchant_key_collapses_whitespace():
    assert normalize_merchant_key("  Circle   K  ") == "circle k"


def test_category_cascade_exact_merchant_match_beats_default():
    # The "Circle K" case from PLAN_ACCURACY_CATEGORIZATION.md: a merchant
    # outside data/categories.json's keywords falls to Uncategorised on its
    # own, but is recognised once a prior user correction exists in
    # merchant_categories (simulated here via merchant_lookup).
    text = "CIRCLE K SUDIRMAN\nTotal Rp 25.000"
    assert find_category(text) == "Uncategorised"

    merchant_lookup = {"circle k sudirman": "groceries"}
    assert find_category(text, merchant_lookup=merchant_lookup) == "Groceries"


def test_category_cascade_fuzzy_merchant_match():
    # A different branch's receipt has a one-letter OCR typo against the
    # exact key stored from a prior correction - step 2 (fuzzy match on
    # merchant_lookup keys) should still catch it.
    text = "SATE KHAS SENAYN\nTotal Rp 45.000"
    merchant_lookup = {"sate khas senayan": "food_beverage"}
    assert find_category(text, merchant_lookup=merchant_lookup) == "F&B"


def test_category_cascade_falls_back_to_categories_json_when_lookup_misses():
    # merchant_lookup is present but has nothing relevant - cascade should
    # still fall through to the data/categories.json keyword match (step 3)
    # instead of defaulting straight to Uncategorised.
    text = "ALFAMART SUKAJADI\nTotal Rp 25.000"
    merchant_lookup = {"random unrelated merchant": "transport"}
    assert find_category(text, merchant_lookup=merchant_lookup) == "Groceries"


def test_category_content_keyword_fallback_for_unrecognised_merchant():
    # No merchant/brand keyword anywhere (an unbranded neighbourhood
    # warung), but "ROKOK" as a line item is still enough to signal
    # Tobacco - cascade step 4.
    text = "\n".join(["TOKO KELONTONG BU SITI", "ROKOK GUDANG GARAM", "Total Rp 24.000"])
    assert find_category(text) == "Tobacco"


def test_content_keyword_fallback_does_not_override_known_merchant_match():
    # A known merchant keyword ("alfamart") should win over a content
    # keyword found elsewhere on the same receipt (step 3 before step 4).
    text = "\n".join(["ALFAMART SUKAJADI", "ROKOK GUDANG GARAM", "Total Rp 24.000"])
    assert find_category(text) == "Groceries"


def test_merchant_category_entry_builds_write_back_row():
    assert merchant_category_entry("Circle K Sudirman", "Groceries") == (
        "circle k sudirman",
        "Circle K Sudirman",
        "groceries",
    )


def test_merchant_category_entry_skips_uncategorised():
    assert merchant_category_entry("Some Unknown Shop", "Uncategorised") is None


def test_merchant_category_entry_skips_empty_merchant():
    assert merchant_category_entry("", "Groceries") is None


def test_merchant_not_overridden_by_a_keyword_matching_a_line_item():
    # Real receipt from Roti'O: the store name is perfectly readable in the
    # header, but "KOPI'O ..." is a *product* line in the body that happens
    # to fuzzy-match the "kopi" brand keyword. The header must win - the
    # keyword fallback only applies near the top/bottom of the receipt.
    text = "\n".join(
        [
            "ROTI'O STASIUN PONDOK CINA (NEW)",
            "www.rotio.id",
            "Cashier : Wiwin Febrianti",
            "ROTI'O",
            "1 x 15,000 =",
            "15,000",
            "KOPI'O BROWN SUGAR 16 OZ (CB)",
            "1 x 25,000 =",
            "25,000",
            "SUBTOTAL",
            "2 PCS",
            "TOTAL : RP",
            "30,000",
            "Terima Kasih",
        ]
    )
    assert find_merchant(text) == "ROTI'O STASIUN PONDOK CINA (NEW)"
    assert find_category(text) == "F&B"
