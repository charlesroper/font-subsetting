from pathlib import Path

from font_subset.config import load_config
from font_subset.verify import FaceReport
from font_subset.web import render_specimen, render_stylesheet

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = {
    "commit": "8064df88b17c53a56c84330e31566fbb972726cb",
    "commit_date": "2026-11-14T15:43:56Z",
}


def test_stylesheet_has_one_block_per_face() -> None:
    config = load_config(ROOT / "iosevka-charon-mono")
    css = render_stylesheet(config, MANIFEST)
    assert css.count("@font-face") == 4
    for face in config.faces:
        assert css.count(f'url("../dist/{face.output}")') == 1
        assert f"font-style: {face.style};" in css
        assert f"font-weight: {face.weight};" in css
    assert css.count(f"unicode-range: {config.unicode_range};") == 4


def test_specimen_shows_every_face_and_all_codepoints() -> None:
    config = load_config(ROOT / "iosevka-charon-mono")
    page = render_specimen(config, MANIFEST, {})
    assert page.count('<li class="glyph') == 203
    for face in config.faces:
        assert face.output in page
    for line in config.samples:
        assert line in page
    for marker in ("∞", "—", "▲", "▼", "tabular"):
        assert marker in page


def test_missing_margin_is_flagged() -> None:
    config = load_config(ROOT / "iosevka-charon-mono")
    report = FaceReport(
        role="Regular",
        weight=400,
        style="normal",
        codepoints=202,
        missing_margin=(0x2013,),
        ascii_advance=500,
        symbol_advances={},
        size=1,
        features=(),
        dropped_optional=(),
        source_checked=False,
    )
    page = render_specimen(config, MANIFEST, {"Regular": report})
    assert "is-missing" in page
    assert '<span class="glyph-flag">missing</span>' in page
