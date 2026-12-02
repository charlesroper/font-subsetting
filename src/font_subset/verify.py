"""Post-build checks for generated faces, CSS and specimen."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from fontTools.ttLib import TTFont

from .config import Face, FontConfig

_FONT_FACE = re.compile(r"@font-face\s*\{(.*?)\}", re.DOTALL)
_SYMBOLS = (0x221E, 0x2014, 0x25B2, 0x25BC)


class VerificationError(RuntimeError):
    """Raised when a generated font fails its post-build checks."""


@dataclass(frozen=True)
class FaceReport:
    role: str
    weight: int
    style: str
    codepoints: int
    missing_margin: tuple[int, ...]
    ascii_advance: int
    symbol_advances: dict[int, int]
    size: int
    features: tuple[str, ...]
    dropped_optional: tuple[str, ...]
    source_checked: bool


def require(condition: bool, message: str) -> None:
    """Fail the build with a readable message when an invariant is broken."""
    if not condition:
        raise VerificationError(message)


def verify_face(
    config: FontConfig, face: Face, source_path: Path | None, subset_path: Path
) -> FaceReport:
    """Check one generated WOFF2 against its source, if present, and its config."""
    source = TTFont(source_path) if source_path and source_path.is_file() else None
    subset = TTFont(subset_path)
    try:
        source_cmap = source.getBestCmap() if source is not None else None
        subset_cmap = subset.getBestCmap()

        missing_core = sorted(set(config.core) - set(subset_cmap))
        require(
            not missing_core,
            f"{face.role}: missing core codepoints: {_codepoints(missing_core)}",
        )
        missing_margin = tuple(sorted(set(config.margin) - set(subset_cmap)))
        unexpected = sorted(set(subset_cmap) - set(config.codepoints))
        require(
            not unexpected,
            f"{face.role}: unrequested codepoints: {_codepoints(unexpected)}",
        )

        ascii_points = range(0x20, 0x7F)
        require(
            all(codepoint in subset_cmap for codepoint in ascii_points),
            f"{face.role}: printable ASCII coverage is incomplete",
        )
        widths = {
            subset["hmtx"][subset_cmap[codepoint]][0] for codepoint in ascii_points
        }
        require(
            len(widths) == 1,
            f"{face.role}: ASCII advances are not uniform: {sorted(widths)}",
        )
        ascii_advance = widths.pop()

        if config.fixed_pitch:
            if source is not None:
                require(
                    source["post"].isFixedPitch == 1,
                    f"{face.role}: upstream font is not marked fixed-pitch",
                )
            require(
                subset["post"].isFixedPitch == 1,
                f"{face.role}: subset lost post.isFixedPitch",
            )

        _verify_metadata(face, subset)
        features, dropped_optional = _verify_features(
            face, source, subset, config.features, config.required_features
        )
        if source is not None:
            _verify_hinting(face, source, subset, source_cmap, subset_cmap)
        _verify_names(face, subset)

        size = subset_path.stat().st_size
        require(
            size <= config.max_face_bytes,
            f"{face.role}: {size:,} B exceeds the {config.max_face_bytes:,} B budget",
        )

        symbol_advances = {
            codepoint: subset["hmtx"][subset_cmap[codepoint]][0]
            for codepoint in _SYMBOLS
            if codepoint in subset_cmap
        }
        return FaceReport(
            role=face.role,
            weight=face.weight,
            style=face.style,
            codepoints=len(subset_cmap),
            missing_margin=missing_margin,
            ascii_advance=ascii_advance,
            symbol_advances=symbol_advances,
            size=size,
            features=features,
            dropped_optional=dropped_optional,
            source_checked=source is not None,
        )
    finally:
        if source is not None:
            source.close()
        subset.close()


def verify_stylesheet(config: FontConfig) -> None:
    """Require one matching @font-face block per configured face."""
    path = config.preview_dir / config.stylesheet
    require(path.is_file(), f"stylesheet not found: {path}")
    blocks = _FONT_FACE.findall(path.read_text(encoding="utf-8"))
    require(
        len(blocks) == len(config.faces),
        f"stylesheet has {len(blocks)} @font-face blocks, expected {len(config.faces)}",
    )
    for face in config.faces:
        matching = [block for block in blocks if f'url("../dist/{face.output}")' in block]
        require(
            len(matching) == 1,
            f"stylesheet must reference ../dist/{face.output} exactly once",
        )
        block = matching[0]
        for expected in (
            f'font-family: "{config.family}";',
            f"font-style: {face.style};",
            f"font-weight: {face.weight};",
            "font-display: swap;",
            f"unicode-range: {config.unicode_range};",
        ):
            require(
                expected in block,
                f"stylesheet block for {face.output} is missing {expected!r}",
            )


def verify_specimen(config: FontConfig) -> None:
    """Require the generated page to reference every face."""
    path = config.preview_dir / config.specimen
    require(path.is_file(), f"specimen not found: {path}")
    text = path.read_text(encoding="utf-8")
    require(path.stat().st_size > 2000, f"specimen looks empty: {path}")
    for face in config.faces:
        require(face.output in text, f"specimen does not reference {face.output}")
    require("../dist/OFL.txt" in text, "specimen does not link the licence")


def verify_licence(config: FontConfig) -> None:
    """Require the upstream licence beside the fonts, byte for byte."""
    source = config.raw_dir / config.licence
    destination = config.dist_dir / config.licence
    require(destination.is_file(), f"licence not found in dist: {destination}")
    require(
        destination.read_bytes() == source.read_bytes(),
        "dist licence differs from the upstream licence",
    )


def verify_deliverables(config: FontConfig) -> None:
    verify_stylesheet(config)
    verify_specimen(config)
    verify_licence(config)


def _verify_metadata(face: Face, subset: TTFont) -> None:
    os2 = subset["OS/2"]
    head = subset["head"]
    post = subset["post"]
    italic = face.style == "italic"
    bold = face.weight >= 700

    require(
        os2.usWeightClass == face.weight,
        f"{face.role}: usWeightClass is {os2.usWeightClass}, expected {face.weight}",
    )
    require(
        bool(head.macStyle & 1) == bold,
        f"{face.role}: head.macStyle bold bit does not match weight",
    )
    require(
        bool(head.macStyle & 2) == italic,
        f"{face.role}: head.macStyle italic bit does not match style",
    )
    require(
        bool(os2.fsSelection & 1) == italic,
        f"{face.role}: fsSelection italic bit does not match style",
    )
    require(
        bool(os2.fsSelection & 32) == bold,
        f"{face.role}: fsSelection bold bit does not match weight",
    )
    require(
        (post.italicAngle < 0) == italic,
        f"{face.role}: italicAngle does not match style",
    )


def _verify_features(
    face: Face,
    source: TTFont | None,
    subset: TTFont,
    requested: tuple[str, ...],
    required: tuple[str, ...],
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    source_tags = _feature_tags(source) if source is not None else None
    subset_tags = _feature_tags(subset)
    for tag in required:
        require(tag in subset_tags, f"{face.role}: required feature {tag} is missing")
        require(
            _feature_has_lookups(subset, tag),
            f"{face.role}: required feature {tag} has no lookups",
        )
    unexpected = sorted(subset_tags - set(requested))
    require(
        not unexpected,
        f"{face.role}: features outside the configured allow-list: "
        f"{', '.join(unexpected)}",
    )
    if source_tags is not None:
        invented = sorted(subset_tags - source_tags)
        require(
            not invented,
            f"{face.role}: features not present upstream: {', '.join(invented)}",
        )
    dropped = tuple(tag for tag in requested if tag not in subset_tags)
    return tuple(sorted(subset_tags)), dropped


def _verify_hinting(
    face: Face, source: TTFont, subset: TTFont, source_cmap: dict, subset_cmap: dict
) -> None:
    require(
        hinting_snapshot(source) == hinting_snapshot(subset),
        f"{face.role}: hinting tables changed after subsetting",
    )
    if "glyf" not in source or "glyf" not in subset:
        return
    for codepoint, subset_glyph in subset_cmap.items():
        source_glyph = source_cmap.get(codepoint)
        require(
            source_glyph is not None,
            f"{face.role}: U+{codepoint:04X} is missing from the source cmap",
        )
        require(
            glyph_program_bytes(source, source_glyph)
            == glyph_program_bytes(subset, subset_glyph),
            f"{face.role}: hinting changed for U+{codepoint:04X}",
        )


def _verify_names(face: Face, subset: TTFont) -> None:
    name = subset["name"]
    for name_id, label in ((0, "copyright"), (13, "licence description"), (14, "licence URL")):
        require(
            bool(name.getDebugName(name_id)),
            f"{face.role}: name ID {name_id} ({label}) is missing",
        )


def _feature_tags(font: TTFont) -> set[str]:
    tags: set[str] = set()
    for table_tag in ("GSUB", "GPOS"):
        if table_tag not in font:
            continue
        feature_list = getattr(font[table_tag].table, "FeatureList", None)
        if feature_list is not None:
            tags.update(record.FeatureTag for record in feature_list.FeatureRecord)
    return tags


def _feature_has_lookups(font: TTFont, tag: str) -> bool:
    for table_tag in ("GSUB", "GPOS"):
        if table_tag not in font:
            continue
        feature_list = getattr(font[table_tag].table, "FeatureList", None)
        if feature_list is None:
            continue
        for record in feature_list.FeatureRecord:
            if record.FeatureTag == tag and record.Feature.LookupListIndex:
                return True
    return False


def hinting_snapshot(font: TTFont) -> dict:
    """Copy every hinting table that can be compared byte for byte."""
    snapshot: dict = {}
    for tag in ("prep", "fpgm"):
        if tag in font:
            snapshot[tag] = bytes(font[tag].program.getBytecode())
    if "cvt " in font:
        snapshot["cvt "] = list(font["cvt "].values)
    if "gasp" in font:
        snapshot["gasp"] = dict(font["gasp"].gaspRange)
    return snapshot


def glyph_program_bytes(font: TTFont, glyph_name: str) -> bytes:
    """Return one glyph's TrueType instructions, or empty bytes."""
    if "glyf" not in font:
        return b""
    program = getattr(font["glyf"][glyph_name], "program", None)
    return bytes(program.getBytecode()) if program is not None else b""


def _codepoints(values: list[int]) -> str:
    return ", ".join(f"U+{codepoint:04X}" for codepoint in values)
