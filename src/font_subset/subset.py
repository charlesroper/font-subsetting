"""Unicode-range helpers and fontTools subsetting."""

from __future__ import annotations

import re
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

_RANGE = re.compile(r"^U\+([0-9A-Fa-f]{1,6})(?:-([0-9A-Fa-f]{1,6}))?$")
_MAX_CODEPOINT = 0x10FFFF


def parse_unicode_range(value: str) -> frozenset[int]:
    """Parse a compact CSS unicode-range value such as ``U+0020-007E,U+00B7``."""
    codepoints: set[int] = set()
    for token in re.split(r"[,\s]+", value.strip()):
        if not token:
            continue
        match = _RANGE.match(token)
        if match is None:
            raise ValueError(f"invalid unicode range: {token!r}")
        first = int(match.group(1), 16)
        last = int(match.group(2) or match.group(1), 16)
        if first > last:
            raise ValueError(f"reversed unicode range: {token!r}")
        if last > _MAX_CODEPOINT:
            raise ValueError(f"codepoint out of range: {token!r}")
        codepoints.update(range(first, last + 1))
    if not codepoints:
        raise ValueError("unicode range is empty")
    return frozenset(codepoints)


def compact_unicode_range(codepoints: set[int] | frozenset[int]) -> str:
    """Format sorted codepoints as one compact CSS unicode-range value."""
    ordered = sorted(codepoints)
    if not ordered:
        raise ValueError("cannot format an empty codepoint set")

    parts: list[str] = []
    start = previous = ordered[0]
    for codepoint in ordered[1:]:
        if codepoint == previous + 1:
            previous = codepoint
            continue
        parts.append(_format_range(start, previous))
        start = previous = codepoint
    parts.append(_format_range(start, previous))
    return ",".join(parts)


def _format_range(first: int, last: int) -> str:
    if first == last:
        return f"U+{first:04X}"
    return f"U+{first:04X}-{last:04X}"


def subset_font(
    font: TTFont,
    codepoints: set[int] | frozenset[int],
    features: tuple[str, ...] | list[str],
) -> TTFont:
    """Subset in place, keeping hinting, names and the requested features."""
    options = Options()
    options.flavor = "woff2"
    options.hinting = True  # Keep instructions, cvt/fpgm/prep and gasp.
    options.layout_features = list(features)
    options.name_IDs = ["*"]  # Keep copyright and licence metadata.
    options.name_languages = ["*"]
    options.name_legacy = True
    options.notdef_outline = True
    options.recalc_bounds = True
    options.recalc_timestamp = False
    options.drop_tables = []

    subsetter = Subsetter(options=options)
    subsetter.populate(unicodes=codepoints)
    subsetter.subset(font)
    font.flavor = "woff2"
    return font


def save_woff2(font: TTFont, path: Path) -> None:
    """Write a WOFF2 beside its destination, then replace atomically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".part")
    try:
        font.recalcTimestamp = False
        font.save(temporary)
        temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink()


def atomic_write_bytes(path: Path, data: bytes) -> None:
    """Replace a file only after its complete contents are on disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".part")
    try:
        temporary.write_bytes(data)
        temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink()


def atomic_write_text(path: Path, text: str) -> None:
    atomic_write_bytes(path, text.encode("utf-8"))
