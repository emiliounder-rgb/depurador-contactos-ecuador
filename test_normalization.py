from src.contact_cleaner.normalization import clean_name, normalize_ecuador_mobile


def test_normalizes_required_examples():
    assert normalize_ecuador_mobile("0983582677")[0] == "+593983582677"
    assert normalize_ecuador_mobile("983582677")[0] == "+593983582677"
    assert normalize_ecuador_mobile("+593983582677")[0] == "+593983582677"


def test_rejects_invalid_numbers():
    invalid_values = [
        "023582677",
        "98358267",
        "098358267700",
        "hola",
        "persona@example.com",
        "+573001112233",
        "+59322345678",
    ]
    for value in invalid_values:
        normalized, reason = normalize_ecuador_mobile(value)
        assert normalized is None
        assert reason


def test_cleans_name():
    assert clean_name("  Ana   Perez  ") == "ANA PEREZ"
