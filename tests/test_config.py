from pathlib import Path

from font_subset.config import load_config

ROOT = Path(__file__).resolve().parents[1]


def test_iosevka_counts_and_unicode_range() -> None:
    config = load_config(ROOT / "iosevka-charon-mono")
    assert len(config.core) == 100
    assert len(config.margin) == 104
    assert len(config.codepoints) == 203
    assert len(config.margin - config.core) == 103
    assert config.unicode_range == (
        "U+0020-007E,U+00A0-00FF,U+2013-2014,U+2018-201D,U+2026,U+221E,U+25B2,U+25BC"
    )


def test_iosevka_faces() -> None:
    config = load_config(ROOT / "iosevka-charon-mono")
    assert [(face.role, face.weight, face.style) for face in config.faces] == [
        ("Regular", 400, "normal"),
        ("Bold", 700, "normal"),
        ("Italic", 400, "italic"),
        ("Bold Italic", 700, "italic"),
    ]
    assert config.family == "Iosevka Charon Mono Subset"
    assert len(config.samples) == 3
