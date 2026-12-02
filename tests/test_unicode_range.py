import pytest

from font_subset.subset import compact_unicode_range, parse_unicode_range


def test_parses_ranges_and_single_codepoints() -> None:
    codepoints = parse_unicode_range("U+0020-0022,U+00B7, U+2014")
    assert codepoints == frozenset({0x20, 0x21, 0x22, 0xB7, 0x2014})


def test_compacts_the_iosevka_subset_to_one_value() -> None:
    codepoints = set(range(0x20, 0x7F)) | set(range(0xA0, 0x100))
    codepoints |= {0x2013, 0x2014, *range(0x2018, 0x201E), 0x2026, 0x221E, 0x25B2, 0x25BC}
    assert compact_unicode_range(codepoints) == (
        "U+0020-007E,U+00A0-00FF,U+2013-2014,U+2018-201D,U+2026,U+221E,U+25B2,U+25BC"
    )


def test_round_trips() -> None:
    value = "U+0020-007E,U+2013-2014,U+25B2"
    assert compact_unicode_range(parse_unicode_range(value)) == value


@pytest.mark.parametrize("value", ["", "0020", "U+ZZZZ", "U+0041-0030", "U+110000"])
def test_rejects_invalid_ranges(value: str) -> None:
    with pytest.raises(ValueError):
        parse_unicode_range(value)
