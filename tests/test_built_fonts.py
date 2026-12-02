from pathlib import Path

import pytest
from fontTools.ttLib import TTFont

from font_subset.config import load_config
from font_subset.verify import verify_deliverables, verify_face

ROOT = Path(__file__).resolve().parents[1]
CONFIG = load_config(ROOT / "iosevka-charon-mono")
EXPECTED_FEATURES = {"dnom", "frac", "lnum", "locl", "numr", "onum", "zero"}


@pytest.mark.parametrize("face", CONFIG.faces, ids=lambda face: face.role)
def test_face_output(face) -> None:
    output = CONFIG.dist_dir / face.output
    if not output.is_file():
        pytest.skip("run `uv run font-subset build iosevka-charon-mono` first")

    source = CONFIG.raw_dir / face.source
    report = verify_face(
        CONFIG, face, source if source.is_file() else None, output
    )
    assert report.codepoints == 203
    assert report.missing_margin == ()
    assert report.ascii_advance == 500
    assert set(report.features) == EXPECTED_FEATURES
    assert report.dropped_optional == ("ccmp",)
    assert report.size <= CONFIG.max_face_bytes
    assert report.source_checked == source.is_file()

    if source.is_file():
        with TTFont(source) as font:
            assert "ccmp" in _feature_tags(font)

    with TTFont(output) as font:
        assert font.flavor == "woff2"
        assert font["OS/2"].usWeightClass == face.weight
        assert "tnum" not in _feature_tags(font)


def test_outputs_verify_without_source_fonts() -> None:
    face = CONFIG.faces[0]
    output = CONFIG.dist_dir / face.output
    if not output.is_file():
        pytest.skip("run `uv run font-subset build iosevka-charon-mono` first")
    report = verify_face(CONFIG, face, None, output)
    assert report.source_checked is False
    assert report.codepoints == 203


def test_dist_contains_only_fonts_and_licence() -> None:
    if not CONFIG.dist_dir.is_dir():
        pytest.skip("run `uv run font-subset build iosevka-charon-mono` first")
    actual = {path.name for path in CONFIG.dist_dir.iterdir() if path.is_file()}
    expected = {face.output for face in CONFIG.faces} | {CONFIG.licence}
    assert actual == expected


def test_deliverables() -> None:
    if not (CONFIG.preview_dir / CONFIG.stylesheet).is_file():
        pytest.skip("run `uv run font-subset build iosevka-charon-mono` first")
    verify_deliverables(CONFIG)


def _feature_tags(font: TTFont) -> set[str]:
    tags = set()
    for table in ("GSUB", "GPOS"):
        if table in font:
            tags.update(
                record.FeatureTag
                for record in font[table].table.FeatureList.FeatureRecord
            )
    return tags
