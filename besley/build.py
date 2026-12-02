#!/usr/bin/env python3
"""Build the Besley web-font subset and its interactive glyph audit.

The script fetches the newest upstream variable fonts, clamps the weight axis
to 400--800, subsets to Western European/Welsh plus every punctuation and
symbol codepoint, verifies the result, and writes the stylesheet and specimen.
"""

from __future__ import annotations

import html
import json
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path
from string import Template
from urllib.parse import quote

import httpx
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "raw-fonts"
DIST_DIR = ROOT / "dist"
PREVIEW_DIR = ROOT / "preview"
SOURCE_FILE = RAW_DIR / "SOURCE.json"
TEMPLATE_FILE = ROOT / "specimen_template.html"

UPSTREAM_REPO = "indestructible-type/Besley"
UPSTREAM_FONTS = {
    "Roman": "Besley[wdth,wght].ttf",
    "Italic": "Besley-Italic[wdth,wght].ttf",
}
LICENCE_FILE = "OFL.txt"

# Western European and Welsh coverage. Punctuation and symbols are added from
# the cmap below, so these ranges only need to cover letters and diacritics.
LANGUAGE_RANGES = (
    (0x0020, 0x007E),  # Basic Latin
    (0x00A0, 0x00FF),  # Latin-1 Supplement
    (0x0152, 0x0153),  # OE, oe
    (0x0174, 0x0178),  # W-circumflex through Y-diaeresis
    (0x1E80, 0x1E85),  # W-grave through w-diaeresis
    (0x1EF2, 0x1EF3),  # Y-grave, y-grave
)

# Keep every requested OpenType feature that exists upstream. `lnum`, `pnum`,
# `locl`, `case` and `mkmk` are not present in Besley. `kern` and `mark` live
# in GPOS; the rest live in GSUB.
LAYOUT_FEATURES = [
    "smcp",
    "c2sc",
    "lnum",
    "tnum",
    "pnum",
    "onum",
    "ss01",
    "liga",
    "kern",
    "calt",
    "locl",
    "case",
    "mark",
    "mkmk",
]

REQUESTED_FEATURES = tuple(LAYOUT_FEATURES)
REQUIRED_GSUB_FEATURES = ("smcp", "c2sc", "tnum", "onum", "ss01")
WEIGHT_RANGE = (400.0, 800.0)

CATEGORIES = (
    ("basic-latin", "Basic Latin", "ASCII letters, digits and punctuation."),
    (
        "western-european-welsh",
        "Western European & Welsh Diacritics",
        "Latin-1 letters, the French and Dutch ligatures, Welsh circumflex, "
        "grave, acute and diaeresis forms, and spacing accents.",
    ),
    (
        "punctuation",
        "Punctuation",
        "General punctuation, quotation marks, dashes, primes and the "
        "non-ASCII Latin-1 marks.",
    ),
    (
        "currency",
        "Currency",
        "Currency symbols beyond the ASCII dollar sign.",
    ),
    (
        "maths-technical",
        "Maths & Technical",
        "Mathematical operators, superscripts and fractions.",
    ),
    ("arrows", "Arrows", "Arrow forms from the Unicode arrows block."),
    (
        "geometric-shapes",
        "Geometric Shapes",
        "Geometric shapes present in the font.",
    ),
    (
        "miscellaneous-symbols",
        "Miscellaneous Symbols",
        "Stars, telephones, pointing hands and related signs.",
    ),
    ("dingbats", "Dingbats", "Ornamental dingbats."),
    (
        "other-symbols",
        "Other Symbols",
        "Broken bar, copyright, registered, degree, numero and Greek signs "
        "that fall outside the blocks above.",
    ),
)

# Spacing accents are symbols in Unicode but belong with the Latin diacritics
# in this audit.
SPACING_ACCENTS = frozenset(
    {0x00A8, 0x00AF, 0x00B4, 0x00B8, *range(0x02D8, 0x02DE)}
)

STYLESHEET = """/*
 * Besley web subset, clamped to the 400--800 weight axis.
 * Upstream: https://github.com/indestructible-type/Besley
 * Copyright 2022 The Besley Project Authors.
 * Licensed under the SIL Open Font License, Version 1.1; see OFL.txt.
 */

@font-face {
  font-family: "Besley";
  font-style: normal;
  font-weight: 400 800;
  font-display: swap;
  src: url("../dist/Besley-Roman-subset.woff2") format("woff2");
}

@font-face {
  font-family: "Besley";
  font-style: italic;
  font-weight: 400 800;
  font-display: swap;
  src: url("../dist/Besley-Italic-subset.woff2") format("woff2");
}

/* Lower-case letters become small capitals (smcp); capitals become small
   capitals too (c2sc). The longhand maps to both features and composes with
   the figure utilities below. */
.small-caps {
  font-variant-caps: all-small-caps;
}

/* Tabular lining figures: tnum keeps every digit on the same advance width;
   lining figures are the default, but the longhand states the intent. */
.tabular-figures {
  font-variant-numeric: tabular-nums lining-nums;
}

/* Old-style figures: onum moves digits off the baseline. */
.old-style-figures {
  font-variant-numeric: oldstyle-nums;
}

/* Tabular and old-style are separate choices and can be combined. */
.tabular-figures.old-style-figures {
  font-variant-numeric: tabular-nums oldstyle-nums;
}
"""


class VerificationError(RuntimeError):
    """Raised when a generated font fails its post-build checks."""


def require(condition: bool, message: str) -> None:
    """Fail the build with a readable message when an invariant is broken."""
    if not condition:
        raise VerificationError(message)


def write_atomically(path: Path, data: bytes) -> None:
    """Replace a file only after its complete contents are on disk."""
    temporary = path.with_name(path.name + ".part")
    try:
        temporary.write_bytes(data)
        temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink()


def load_manifest() -> dict:
    """Read the cached upstream provenance, tolerating a missing or bad file."""
    if not SOURCE_FILE.exists():
        return {}
    try:
        return json.loads(SOURCE_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def latest_commit(client: httpx.Client) -> str:
    """Return the newest commit on the repository's default branch."""
    response = client.get(
        f"https://api.github.com/repos/{UPSTREAM_REPO}/commits",
        params={"per_page": 1},
        headers={"Accept": "application/vnd.github+json"},
    )
    response.raise_for_status()
    commits = response.json()
    if not commits:
        raise RuntimeError("GitHub returned no commits for the Besley repository.")
    return commits[0]["sha"]


def download_file(client: httpx.Client, url: str, destination: Path) -> None:
    """Download one file atomically, checking that a .ttf is really a font."""
    response = client.get(url)
    response.raise_for_status()
    data = response.content

    if destination.suffix == ".ttf":
        signature = data[:4]
        if len(data) < 1024 or signature not in {
            b"\x00\x01\x00\x00",
            b"OTTO",
            b"true",
            b"typ1",
        }:
            raise RuntimeError(f"Downloaded file is not a TrueType/OpenType font: {url}")

    write_atomically(destination, data)
    print(f"  fetched {destination.name} ({len(data):,} bytes)")


def fetch_upstream(client: httpx.Client) -> dict:
    """Fetch the latest fonts when the cached commit is absent or stale."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    cached = load_manifest()

    try:
        commit = latest_commit(client)
    except httpx.HTTPError as error:
        have_cache = all(
            (RAW_DIR / filename).exists() for filename in UPSTREAM_FONTS.values()
        ) and (RAW_DIR / LICENCE_FILE).exists()
        if not have_cache:
            raise RuntimeError(
                "Could not reach GitHub and no complete cached Besley fonts "
                "and licence are available."
            ) from error
        print(f"warning: could not check upstream ({error}); using cached fonts")
        return cached

    missing = any(
        not (RAW_DIR / filename).exists() for filename in UPSTREAM_FONTS.values()
    )
    if cached.get("commit") != commit or missing or not (RAW_DIR / LICENCE_FILE).exists():
        print(f"Downloading Besley @ {commit[:7]} from {UPSTREAM_REPO}")
        for filename in UPSTREAM_FONTS.values():
            url = (
                f"https://raw.githubusercontent.com/{UPSTREAM_REPO}/{commit}"
                f"/fonts/variable/{quote(filename)}"
            )
            download_file(client, url, RAW_DIR / filename)

        licence_url = (
            f"https://raw.githubusercontent.com/{UPSTREAM_REPO}/{commit}/"
            f"{LICENCE_FILE}"
        )
        download_file(client, licence_url, RAW_DIR / LICENCE_FILE)

        cached = {
            "repository": f"https://github.com/{UPSTREAM_REPO}",
            "commit": commit,
            "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        write_atomically(
            SOURCE_FILE,
            (json.dumps(cached, indent=2) + "\n").encode("utf-8"),
        )
    else:
        print(f"Using cached Besley @ {commit[:7]}")

    return {**cached, "commit": commit}


def collect_codepoints(font: TTFont) -> set[int]:
    """Language ranges plus every P* and S* codepoint in the font's cmap."""
    cmap = font.getBestCmap()
    codepoints: set[int] = set()

    for first, last in LANGUAGE_RANGES:
        codepoints.update(range(first, last + 1))

    codepoints.update(
        codepoint
        for codepoint in cmap
        if unicodedata.category(chr(codepoint))[0] in {"P", "S"}
    )
    return codepoints


def clamp_weight(font: TTFont) -> TTFont:
    """Limit the wght axis to 400--800 while leaving wdth variable."""
    axes = {axis.axisTag: axis for axis in font["fvar"].axes}
    if "wght" not in axes:
        raise RuntimeError("The upstream font has no wght axis.")

    old_range = (axes["wght"].minValue, axes["wght"].maxValue)
    clamped = instantiateVariableFont(
        font,
        {"wght": WEIGHT_RANGE},
        inplace=False,
        optimize=True,
        updateFontNames=False,
    )

    # instancer(optimize=True) drops gvar entries with no remaining deltas, but
    # the subsetter expects one key per glyph. An empty delta list is equivalent.
    if "gvar" in clamped:
        gvar = clamped["gvar"]
        variations = gvar.variations
        gvar.variations = {
            glyph: variations.get(glyph, []) for glyph in clamped.getGlyphOrder()
        }

    print(
        f"  wght axis {old_range[0]:g}–{old_range[1]:g} "
        f"clamped to {WEIGHT_RANGE[0]:g}–{WEIGHT_RANGE[1]:g}"
    )
    return clamped


def make_subset(font: TTFont, codepoints: set[int]) -> TTFont:
    """Subset the clamped font and retain the requested layout features."""
    options = Options()
    options.flavor = "woff2"
    options.hinting = True  # Never strip upstream instructions or tables.
    options.layout_features = list(LAYOUT_FEATURES)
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


def build_font(role: str, source_path: Path, output_path: Path) -> set[int]:
    """Clamp, subset and save one WOFF2; return the requested codepoints."""
    print(f"{role}:")
    source = TTFont(source_path)
    try:
        codepoints = collect_codepoints(source)
        print(f"  {len(codepoints)} codepoints requested")

        font = clamp_weight(source)
        font = make_subset(font, codepoints)

        try:
            verify_glyph_hints(source, font)

            output_path.parent.mkdir(parents=True, exist_ok=True)
            temporary = output_path.with_name(output_path.name + ".part")
            try:
                font.recalcTimestamp = False
                font.save(temporary)
                temporary.replace(output_path)
            finally:
                if temporary.exists():
                    temporary.unlink()
        finally:
            font.close()
    finally:
        source.close()

    print(
        f"  wrote dist/{output_path.name} "
        f"({output_path.stat().st_size:,} bytes)"
    )
    return codepoints


def feature_tags(font: TTFont, table_tag: str) -> set[str]:
    """Return the feature tags in GSUB or GPOS, if the table exists."""
    if table_tag not in font:
        return set()
    feature_list = getattr(font[table_tag].table, "FeatureList", None)
    if feature_list is None:
        return set()
    return {record.FeatureTag for record in feature_list.FeatureRecord}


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
    program = getattr(font["glyf"][glyph_name], "program", None)
    return bytes(program.getBytecode()) if program is not None else b""


def glyph_program_count(font: TTFont) -> tuple[int, int]:
    """Count retained glyphs with instructions and their total byte length."""
    glyphs = 0
    total = 0
    for name in font.getGlyphOrder():
        program = glyph_program_bytes(font, name)
        if program:
            glyphs += 1
            total += len(program)
    return glyphs, total


def verify_glyph_hints(source: TTFont, subset: TTFont) -> None:
    """Require every retained glyph to keep its upstream hinting instructions."""
    source_glyphs = set(source.getGlyphOrder())
    for name in subset.getGlyphOrder():
        require(name in source_glyphs, f"unexpected glyph after subsetting: {name}")
        require(
            glyph_program_bytes(source, name) == glyph_program_bytes(subset, name),
            f"hinting changed for glyph {name}",
        )


def verify_font(
    role: str,
    source_path: Path,
    subset_path: Path,
    requested: set[int],
) -> dict[int, str]:
    """Inspect the generated WOFF2 and return the subset cmap for the audit."""
    print(f"{role}:")
    source = TTFont(source_path)
    subset = TTFont(subset_path)

    try:
        source_axes = {axis.axisTag: axis for axis in source["fvar"].axes}
        subset_axes = {axis.axisTag: axis for axis in subset["fvar"].axes}

        require("wght" in subset_axes, "wght axis missing after subsetting")
        require("wdth" in subset_axes, "wdth axis missing after subsetting")
        wght = subset_axes["wght"]
        require(wght.minValue == 400.0, f"wght minimum is {wght.minValue}, not 400")
        require(wght.maxValue == 800.0, f"wght maximum is {wght.maxValue}, not 800")
        require(wght.defaultValue == 400.0, "wght default is not 400")

        wdth = subset_axes["wdth"]
        source_wdth = source_axes["wdth"]
        require(
            (wdth.minValue, wdth.defaultValue, wdth.maxValue)
            == (source_wdth.minValue, source_wdth.defaultValue, source_wdth.maxValue),
            "the wdth axis changed",
        )
        require(
            all(
                400.0 <= instance.coordinates["wght"] <= 800.0
                for instance in subset["fvar"].instances
            ),
            "an fvar instance lies outside the clamped weight range",
        )

        gsub = feature_tags(subset, "GSUB")
        gpos = feature_tags(subset, "GPOS")
        for tag in REQUIRED_GSUB_FEATURES:
            records = [
                record
                for record in subset["GSUB"].table.FeatureList.FeatureRecord
                if record.FeatureTag == tag
            ]
            require(bool(records), f"GSUB feature {tag} is missing")
            require(
                any(record.Feature.LookupListIndex for record in records),
                f"GSUB feature {tag} has no lookups",
            )

        source_cmap = source.getBestCmap()
        subset_cmap = subset.getBestCmap()
        require(requested <= set(subset_cmap), "a requested codepoint is missing")
        require(
            set(subset_cmap) <= requested,
            "the subset contains an unrequested codepoint",
        )

        symbol_codepoints = {
            codepoint
            for codepoint in source_cmap
            if unicodedata.category(chr(codepoint))[0] in {"P", "S"}
        }
        require(
            symbol_codepoints <= set(subset_cmap),
            "punctuation or symbol coverage is incomplete",
        )

        # Check the saved output by codepoint; build_font also checks every
        # retained glyph before the file is written.
        for codepoint, subset_glyph in subset_cmap.items():
            source_glyph = source_cmap[codepoint]
            require(
                glyph_program_bytes(source, source_glyph)
                == glyph_program_bytes(subset, subset_glyph),
                f"hinting changed for U+{codepoint:04X}",
            )

        source_hints = hinting_snapshot(source)
        subset_hints = hinting_snapshot(subset)
        require(source_hints == subset_hints, "hinting tables changed")
        source_programs = glyph_program_count(source)
        subset_programs = glyph_program_count(subset)

        source_size = source_path.stat().st_size
        subset_size = subset_path.stat().st_size
        change = (subset_size / source_size - 1) * 100

        print(
            f"  size: {source_size:,} B upstream TTF → "
            f"{subset_size:,} B subset WOFF2 ({change:+.1f}%)"
        )
        print(
            f"  wght: {wght.minValue:g}–{wght.maxValue:g} "
            f"(default {wght.defaultValue:g}) ✓"
        )
        print(
            f"  wdth: {wdth.minValue:g}–{wdth.maxValue:g} "
            f"(default {wdth.defaultValue:g}) ✓"
        )
        print(f"  GSUB: {' '.join(sorted(gsub))}")
        print(f"  GPOS: {' '.join(sorted(gpos))}")
        print(
            "  features: "
            + "  ".join(
                f"{tag} {'✓' if tag in gsub or tag in gpos else '—'}"
                for tag in REQUESTED_FEATURES
            )
        )
        absent = [
            tag for tag in REQUESTED_FEATURES if tag not in gsub and tag not in gpos
        ]
        print(
            f"  cmap: {len(subset_cmap)} codepoints, "
            f"{len(symbol_codepoints)} punctuation/symbols ✓"
        )
        hint_tables = ", ".join(source_hints) if source_hints else "none"
        print(
            f"  hinting: {hint_tables} identical; "
            f"glyph programs {source_programs[0]} ({source_programs[1]} B) → "
            f"{subset_programs[0]} ({subset_programs[1]} B); "
            "instructions match ✓"
        )
        status = "verification passed"
        if absent:
            status += f" with upstream feature gaps: {', '.join(absent)}"
        print(f"  {status}")
        return dict(subset_cmap)
    finally:
        source.close()
        subset.close()


def categorise(codepoint: int) -> str:
    """Place a codepoint in exactly one audit section."""
    character = chr(codepoint)
    category = unicodedata.category(character)

    if 0x0020 <= codepoint <= 0x007E:
        return "basic-latin"

    if (
        codepoint in {0x00A0, 0x00AD}
        or (0x00A0 <= codepoint <= 0x00FF and category[0] in "LM")
        or codepoint in {0x0152, 0x0153}
        or 0x0174 <= codepoint <= 0x0178
        or 0x1E80 <= codepoint <= 0x1E85
        or 0x1EF2 <= codepoint <= 0x1EF3
        or codepoint in SPACING_ACCENTS
    ):
        return "western-european-welsh"

    if category == "Sc":
        return "currency"
    if category[0] == "P":
        return "punctuation"
    if 0x2190 <= codepoint <= 0x21FF or 0x27F0 <= codepoint <= 0x27FF:
        return "arrows"
    if 0x2900 <= codepoint <= 0x297F:
        return "arrows"
    if 0x25A0 <= codepoint <= 0x25FF:
        return "geometric-shapes"
    if 0x2700 <= codepoint <= 0x27BF:
        return "dingbats"
    if 0x2600 <= codepoint <= 0x26FF:
        return "miscellaneous-symbols"
    if codepoint in {0x0375, 0x0384, 0x0385}:
        return "other-symbols"
    if category in {"Sm", "Sk", "No"}:
        return "maths-technical"
    if category[0] == "S":
        return "other-symbols"
    if category[0] in "LM":
        return "western-european-welsh"
    return "other-symbols"


def render_card(codepoint: int) -> str:
    """Render one glyph card with its character, codepoint and official name."""
    character = chr(codepoint)
    name = unicodedata.name(character, "UNNAMED CHARACTER")
    is_blank = unicodedata.category(character)[0] in {"Z", "C"}
    class_name = "glyph is-blank" if is_blank else "glyph"
    escaped_name = html.escape(name)

    return (
        f'<li class="{class_name}" title="U+{codepoint:04X} {escaped_name}">'
        f'<span class="glyph-char" aria-hidden="true">'
        f"{html.escape(character)}</span>"
        f'<span class="glyph-cp">U+{codepoint:04X}</span>'
        f'<span class="glyph-name">{escaped_name}</span>'
        "</li>"
    )


def build_specimen(
    cmaps: dict[str, dict[int, str]],
    upstream: dict,
) -> None:
    """Write the self-contained HTML audit for every codepoint in either font."""
    roman = cmaps["Roman"]
    italic = cmaps["Italic"]
    codepoints = sorted(set(roman) | set(italic))

    grouped: dict[str, list[int]] = {key: [] for key, _, _ in CATEGORIES}
    for codepoint in codepoints:
        grouped[categorise(codepoint)].append(codepoint)

    require(
        set(codepoints) == {cp for group in grouped.values() for cp in group},
        "the audit categories do not cover every codepoint exactly once",
    )

    sections = []
    for key, title, note in CATEGORIES:
        group = grouped[key]
        escaped_title = html.escape(title)
        if group:
            grid = (
                '<ul class="glyph-grid">\n'
                + "\n".join(render_card(codepoint) for codepoint in group)
                + "\n</ul>"
            )
        else:
            grid = (
                '<p class="empty">No glyphs in this category are present '
                "in the subset.</p>"
            )
        sections.append(
            f'<section class="category" id="{key}" '
            f'aria-labelledby="{key}-title">'
            f'<div class="section-head">'
            f'<h2 id="{key}-title">{escaped_title}</h2>'
            f'<span class="count">{len(group)}</span>'
            f"</div>"
            f'<p class="section-note">{html.escape(note)}</p>'
            f"{grid}"
            f"</section>"
        )

    commit = str(upstream.get("commit", "unknown"))
    short_commit = commit[:7] if commit != "unknown" else commit
    today = date.today()
    generated = f"{today.day} {today:%B %Y}"

    template = Template(TEMPLATE_FILE.read_text(encoding="utf-8"))
    document = template.substitute(
        total_glyphs=len(codepoints),
        category_count=len(CATEGORIES),
        upstream_sha=short_commit,
        generated_date=generated,
        sections="\n".join(sections),
    )

    output = PREVIEW_DIR / "specimen.html"
    output.write_text(document, encoding="utf-8")
    print(
        f"wrote preview/specimen.html "
        f"({output.stat().st_size:,} bytes, {len(codepoints)} glyphs)"
    )


def write_deliverables() -> None:
    """Write the preview stylesheet and copy the upstream licence beside the fonts."""
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    licence_source = RAW_DIR / LICENCE_FILE
    if not licence_source.exists():
        raise FileNotFoundError(
            f"{licence_source} is missing; refusing to build a distribution "
            "without the OFL licence."
        )

    stylesheet = PREVIEW_DIR / "besley.css"
    stylesheet.write_text(STYLESHEET, encoding="utf-8")
    print(f"wrote preview/besley.css ({stylesheet.stat().st_size:,} bytes)")
    (DIST_DIR / LICENCE_FILE).write_bytes(licence_source.read_bytes())


def main() -> None:
    """Run the complete download, build, verify and page-generation pipeline."""
    with httpx.Client(
        timeout=60,
        follow_redirects=True,
        headers={"User-Agent": "besley-subset/0.1"},
    ) as client:
        upstream = fetch_upstream(client)

    cmaps = {}
    for role, filename in UPSTREAM_FONTS.items():
        output_name = f"Besley-{role}-subset.woff2"
        requested = build_font(role, RAW_DIR / filename, DIST_DIR / output_name)
        cmaps[role] = verify_font(
            role,
            RAW_DIR / filename,
            DIST_DIR / output_name,
            requested,
        )

    write_deliverables()
    build_specimen(cmaps, upstream)


if __name__ == "__main__":
    main()
