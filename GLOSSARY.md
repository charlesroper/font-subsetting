# Font-code glossary

A reference for reading the subset builds and specimen pages in this workspace.
It covers the four-letter tags, Unicode terms and build vocabulary that are easy
to confuse. It is not a complete OpenType or Unicode specification.

Two tags are easy to mistype: `fphm` is a typo for **`fpgm`** (Font Program),
and **`onum`** means Old-style Figures.

Per-font counts, axes and feature gaps live in each font's own glossary, for
example [Besley notes](besley/GLOSSARY.md).

## How to read the codes

- OpenType feature tags and table tags are four characters.
- Tags in the font's tables are written in a monospace face: `liga`, `cmap`.
- A **codepoint** is a number such as `U+221E`; a **glyph** is the outline the
  font draws for it. One glyph can serve several codepoints, and one codepoint
  can have several glyphs through features.
- A **subset** keeps only the glyphs needed for the requested codepoints and
  features.

## OpenType feature tags

| Tag | Full name | What it does |
| --- | --- | --- |
| `ccmp` | Glyph Composition/Decomposition | Composes or decomposes marks before other substitutions. |
| `locl` | Localised Forms | Selects language-specific forms. |
| `zero` | Slashed Zero | Replaces the default zero with a slashed or dotted form. |
| `lnum` | Lining Figures | Figures sit on the baseline and match cap height. |
| `onum` | Old-style Figures | Figures use ascending and descending forms. |
| `frac` | Fractions | Builds diagonal fractions from figures and the fraction slash. |
| `numr` | Numerators | Raises figures for fraction numerators. |
| `dnom` | Denominators | Lowers figures for fraction denominators. |
| `tnum` | Tabular Figures | Forces every figure onto one advance width. |
| `pnum` | Proportional Figures | Gives figures widths suited to their shape. |
| `smcp` | Small Capitals | Replaces lower-case letters with small capitals. |
| `c2sc` | Capitals to Small Capitals | Replaces capitals with small capitals. |
| `liga` | Standard Ligatures | Substitutes common letter pairs such as `fi`. |
| `calt` | Contextual Alternates | Applies alternates based on neighbouring glyphs. |
| `kern` | Kerning | Adjusts spacing between pairs; lives in GPOS. |
| `mark` | Mark Positioning | Attaches combining marks to base glyphs; lives in GPOS. |
| `mkmk` | Mark-to-Mark Positioning | Stacks one mark on another; lives in GPOS. |
| `ss01`–`ss20` | Stylistic Sets | Font-defined alternate sets. |
| `cv01`–`cv99` | Character Variants | Font-defined alternates for individual characters. |

A feature can exist in the font but be absent from a subset: the subsetter drops
rules that reference removed glyphs. A feature with no lookups is not useful and
is normally removed.

## Variation axes

| Axis | Meaning | Typical range |
| --- | --- | --- |
| `wght` | Weight | 100–900 |
| `wdth` | Width | 75–125 |
| `opsz` | Optical size | Font-defined |
| `slnt` | Slant | Negative angles |
| `ital` | Italic | 0 or 1 |

A **variable font** stores deltas for these axes; a **static face** fixes them.
Clamping an axis before subsetting keeps a smaller range of deltas and can
shrink the output.

## Font table tags

| Tag | Meaning |
| --- | --- |
| `cmap` | Maps Unicode codepoints to glyph names. |
| `glyf` / `loca` | TrueType outlines and their location index. |
| `CFF ` / `CFF2` | PostScript outlines and variable PostScript outlines. |
| `hmtx` / `hhea` | Horizontal metrics: advance widths and side bearings. |
| `head` | Font-wide header, including units per em and timestamps. |
| `OS/2` | Weight class, selection flags and Windows metrics. |
| `post` | PostScript names, italic angle and fixed-pitch flag. |
| `name` | Copyright, family, style and licence strings. |
| `GSUB` | Glyph substitution: ligatures, alternates, small caps. |
| `GPOS` | Glyph positioning: kerning and mark attachment. |
| `GDEF` | Glyph classes and attachment points shared by GSUB/GPOS. |
| `cvt ` | Control values used by TrueType instructions. |
| `fpgm` | Font program: instructions that run once. |
| `prep` | Pre-program: instructions that run before each glyph. |
| `gasp` | Grid-fitting and anti-aliasing preferences. |
| `fvar` / `gvar` | Variation axes and TrueType variation deltas. |

The trailing space in `cvt ` and `CFF ` is part of the four-byte tag.

## Build terms

**Manifest / pin:** `raw-fonts/SOURCE.json` records the upstream repository,
path, commit, download date and a SHA-256 hash for every source file. A build
uses that pin when asked to stay put, and rewrites it only after a successful
download at a newer commit.

**Latest commit:** the newest commit that touched the font's directory, not the
newest commit in the whole repository. Large shared repositories such as
`google/fonts` change constantly for unrelated reasons.

**Subset:** the subsetter keeps the requested codepoints, the glyphs their
features need, and the tables required to render them. Keeping hinting means
`cvt `, `fpgm`, `prep`, `gasp` and per-glyph instructions survive.

**Atomic write:** write a `.part` file, then rename it over the destination, so a
failed download or build never leaves a half-written font.

**Deterministic build:** fixed inputs, versions and `head.modified` timestamps
produce identical bytes. Changing Python or fontTools can change WOFF2
compression bytes even when the font renders the same.

**Budget:** a stated maximum file size per face. The build fails when an output
exceeds it, so accidental glyph or table growth is visible.

## Unicode terms

**Codepoint:** a number from `U+0000` to `U+10FFFF`. Written with at least four
uppercase hex digits; `U+221E` is infinity.

**Unicode block:** a named contiguous range, such as Basic Latin
(`U+0020`–`U+007E`) or Latin-1 Supplement (`U+00A0`–`U+00FF`).

**General category:** Unicode's classification, such as `Lu` (uppercase letter),
`Ll` (lowercase letter), `Nd` (decimal digit), `P*` (punctuation) or `S*`
(symbol). An audit page can use these categories to group glyphs.

**ASCII:** `U+0000`–`U+007F`; printable ASCII is `U+0020`–`U+007E`.

**NBSP:** non-breaking space, `U+00A0`. It has a glyph and an advance width but
looks blank.

**Combining mark:** a mark with its own codepoint that attaches to a preceding
base character, for example `U+0301` combining acute. Precomposed characters
such as `é` (`U+00E9`) do not need mark positioning.

**Surrogate:** `U+D800`–`U+DFFF`; reserved for UTF-16 and never valid in a font
`cmap`.

## CSS and page terms

**`@font-face`:** declares a downloadable face with a family name, weight,
style, source URL and optional `unicode-range`.

**`unicode-range`:** restricts a face to listed codepoints. Browsers fall back
to another face for anything outside it.

**`font-display: swap`:** shows fallback text immediately and swaps in the web
font when it loads.

**`font-variant-numeric`:** requests numeric styles such as `tabular-nums`
(equal-width figures) or `oldstyle-nums` (ascending/descending figures).

**`font-feature-settings`:** low-level feature toggles such as `"smcp" 1`.
Prefer the higher-level `font-variant-*` properties where they exist.

**Specimen:** the generated HTML page that shows every face, sample strings,
tabular figures and the exact codepoint checklist.

## Tools and files

**`fontTools`:** the Python library used to read, instance and subset fonts.

**`Subsetter` / `Options`:** the fontTools subsetting entry point and its policy
object. `Options.hinting` and `Options.layout_features` decide what survives.

**`brotli`:** the compression library behind WOFF2.

**`uv`:** the Python project and environment manager. `uv sync` installs the
locked environment; `uv run` executes inside it.

**`pytest`:** the test runner used for the workspace checks.

**`SOURCE.json`:** the provenance pin described under build terms.

**`dist/`:** the generated WOFF2 files and the upstream licence.

**`preview/`:** the generated CSS and specimen page.
