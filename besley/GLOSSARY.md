# Besley font-code glossary

A reference for anyone reading or maintaining the Besley subset build and the
glyph-audit page. It covers the four-letter tags, Unicode codes and build terms
used by this repository; it is not a complete OpenType or Unicode specification.

**Two quick corrections first:** `fphm` is a typo for **`fpgm`** (Font
Program), and **`onum`** means Old-style Figures. Both are explained below.

## How to read the codes

- OpenType feature tags and table tags are four characters and are
  case-sensitive. Examples: `smcp`, `GSUB`, `cvt ` (the fourth character is a
  space).
- `U+XXXX` means one Unicode **codepoint**, written in hexadecimal. Example:
  `U+00E9` is é.
- A **font table** is a named block inside a TTF/OTF file. A **feature** is a
  set of substitutions or positioning rules inside `GSUB` or `GPOS`.
- "Besley status" below describes the upstream variable fonts at commit
  `99d5b97`; it is not a general OpenType statement.

## OpenType feature tags

| Tag | Full name | What it does | Besley status |
| --- | --- | --- | --- |
| `smcp` | Small Capitals | Replaces lowercase letters with small-capital forms. | Present in GSUB. |
| `c2sc` | Capitals to Small Capitals | Replaces uppercase letters with small-capital forms. | Present in GSUB. |
| `lnum` | Lining Figures | Makes digits sit on the baseline at cap height. | **Absent**; default figures are lining. |
| `tnum` | Tabular Figures | Gives every digit the same advance width. | Present; uses full-width tabular forms. |
| `pnum` | Proportional Figures | Lets digits have different advance widths. | **Absent**; default figures are proportional. |
| `onum` | Old-style Figures | Uses digits with varying heights and descenders. | Present; 6 and 8 have no old-style alternates upstream. |
| `ss01` | Stylistic Set 1 | Applies the first font-defined alternate set. | Present; changes R in Besley. |
| `liga` | Standard Ligatures | Joins common sequences such as fi, fl, ff, ffi and ffl. | Present in GSUB. |
| `kern` | Kerning | Adjusts space between particular glyph pairs. | Present in GPOS. |
| `calt` | Contextual Alternates | Substitutes glyphs according to their neighbours. | Present in GSUB. |
| `locl` | Localised Forms | Selects language-specific forms. | **Absent** in Besley. |
| `case` | Case-sensitive Forms | Adjusts punctuation and forms for all caps settings. | **Absent** in Besley. |
| `mark` | Mark Positioning | Attaches accents and other marks to base glyphs. | Present in GPOS. |
| `mkmk` | Mark-to-Mark Positioning | Stacks one mark on another. | **Absent** in Besley. |
| `rvrn` | Required Variation Alternates | Substitutions that must apply at particular variation positions. | Present upstream but has no lookups; not in the subset. |

Other common tags such as `dlig`, `frac`, `sups`, `zero` and `aalt` are not
used by this font or this project.

## Variation axes

| Tag | Full name | Range here | Notes |
| --- | --- | --- | --- |
| `wght` | Weight | 400–800 in the output | Upstream is 400–900. Named weights: 400 Regular, 500 Medium, 600 SemiBold, 700 Bold, 800 ExtraBold. The 900 Black end is clamped away. |
| `wdth` | Width | 75–100 in the output | 100 Normal, 87.5 Narrow, 75 Condensed. Kept variable. |
| `ital` | Italic | Not a variable axis here | The Roman and Italic designs are separate files. `ital` appears only as a style attribute in `STAT`. |

An **axis** is a continuous design dimension such as weight or width. A
**named instance** is a labelled point on those axes, such as Bold or
Condensed.

## Font table tags

| Tag | Full name | Purpose | In this project |
| --- | --- | --- | --- |
| `fvar` | Font Variations | Lists axes and named instances. | Present. |
| `gvar` | Glyph Variations | Stores per-glyph shape changes across axes. | Present. |
| `avar` | Axis Variations | Remaps user axis positions to design positions. | Present. |
| `HVAR` | Horizontal Metrics Variations | Varies advance widths and side bearings. | Present. |
| `STAT` | Style Attributes | Records style names and axis values for menus. | Present. |
| `GSUB` | Glyph Substitution | Replaces glyphs, for example to make ligatures or small caps. | Present. |
| `GPOS` | Glyph Positioning | Moves glyphs, for example to kern or place accents. | Present. |
| `GDEF` | Glyph Definition | Classifies glyphs and stores mark and ligature data. | Present. |
| `cmap` | Character to Glyph Mapping | Maps Unicode codepoints to glyphs. | Present; 270 codepoints. |
| `glyf` | Glyph Outlines | Stores TrueType outlines and hinting instructions. | Present. |
| `loca` | Glyph Location Index | Points into `glyf` for each glyph. | Present. |
| `head` | Font Header | Units per em, bounding box, flags and timestamps. | Present. |
| `hhea` | Horizontal Header | Ascender, descender and horizontal metric count. | Present. |
| `hmtx` | Horizontal Metrics | Advance widths and left side bearings. | Present. |
| `maxp` | Maximum Profile | Glyph count and maximum outline complexity. | Present. |
| `name` | Naming Table | Family, style, copyright, licence and version names. | Present. |
| `OS/2` | OS/2 and Windows Metrics | Weight and width classes, Unicode ranges, x-height and style flags. | Present; not the operating system. |
| `post` | PostScript Table | PostScript-related values; some formats also hold glyph names. | Present; the subset has no per-glyph names. |
| `prep` | Control Value Program | Hinting code run before glyphs when size or transform changes. | Present; 7 bytes, identical to upstream. |
| `fpgm` | Font Program | Shared TrueType hinting functions run once when the font is used. | **Absent** upstream. |
| `cvt ` | Control Value Table | Values used by TrueType hinting instructions. The tag ends with a space. | **Absent** upstream. |
| `gasp` | Grid-fitting and Scan-conversion Procedure | Tells the rasteriser how to hint and smooth at each size. | Present; `{65535: 15}`. |
| `hdmx` | Horizontal Device Metrics | Optional precomputed widths for particular pixel sizes. | **Absent**. |
| `VDMX` | Vertical Device Metrics | Optional precomputed vertical metrics. | **Absent**. |

These fonts use TrueType outlines in `glyf`, not CFF outlines. Optional
tables such as `LTSH`, `DSIG`, `MVAR` and `COLR` are not part of this build.

## Font formats and build terms

**TTF (TrueType Font):** an OpenType font with TrueType outlines and possibly
TrueType hinting. The upstream variable files are TTF.

**OTF (OpenType Font):** the OpenType container; it can hold TrueType or CFF
outlines. The repository also contains static OTF files, but this build uses
the TTF variable files.

**WOFF2 (Web Open Font Format 2):** a compressed wrapper around an OpenType
font for the web. The two `dist` files are WOFF2.

**SFNT:** the table-based binary container used inside TTF and OTF files.
WOFF2 wraps an SFNT.

**Variable font:** one font file with continuous axes such as `wght` and
`wdth`. The source files are variable fonts.

**Static font:** a font fixed at one point in the design space. The output is
still variable; only the range is clamped.

**Instance:** a fixed point such as weight 700, width 100. A variable font can
contain named instances.

**Roman (upright):** the normal, non-italic style. **Italic:** the slanted,
cursive companion; Besley ships it as a separate font file.

**Clamp:** restrict an axis to a smaller range. Here `wght` is clamped from
400–900 to 400–800 before subsetting; `wdth` is left alone.

**Subset:** a font containing only selected glyphs or codepoints. The subset
still includes extra glyphs needed by features such as small caps.

**Hinting:** small programs that tell a rasteriser how to fit outlines to
pixels at low sizes. "Do not strip hints" means keep those programs and
tables.

**Grid-fitting:** moving outline points onto the pixel grid; a form of
hinting.

**ppem:** pixels per em, the size unit used by `gasp` ranges and device
metrics.

**Brotli:** the compression algorithm used inside WOFF2.

**Glyph:** a drawable shape inside a font. One glyph can be used by several
characters, and one character can have several glyphs.

**Glyph ID (GID):** the internal number of a glyph in the font's glyph order.
It is not a Unicode codepoint.

**Codepoint:** a number in the Unicode standard, written `U+XXXX`. A
**character** is the abstract letter or symbol; a **glyph** is the shape.

**cmap:** the table that maps codepoints to glyphs. The audit page shows the
270 codepoints in `cmap`; the WOFF2 files contain 372 Roman and 373 Italic
glyphs in total, including small caps and feature alternates.

## Unicode terms

**Unicode:** the standard that assigns a number to every character. A
**block** is a named range of codepoints; a **general category** is a
two-letter classification such as `Lu` or `Po`.

**Basic Latin (as used here):** U+0020–U+007E, the printable ASCII range.

**Latin-1 Supplement:** U+0080–U+00FF. This project uses the printable part,
U+00A0–U+00FF, containing é, ñ, £, © and similar.

**Latin Extended-A and Latin Extended Additional:** the ranges containing
Œ/œ, Ŵ/ŵ, Ẁ/ẁ and Ỳ/ỳ.

**P/S coverage:** every codepoint in the font's `cmap` whose Unicode general
category begins with `P` (punctuation) or `S` (symbol). This is the rule that
gives the subset its full punctuation and symbol coverage.

**NBSP:** no-break space, U+00A0. **SHY:** soft hyphen, U+00AD. Both are kept
because they fall inside the Latin-1 range; both appear as blank cards in the
audit.

**PUA:** Private Use Area (`Co` codepoints). These are excluded from the
subset.

### Unicode general categories in the subset

| Code | Meaning | Examples in Besley |
| --- | --- | --- |
| `Lu` | Uppercase letter | A, À, Œ |
| `Ll` | Lowercase letter | a, é, ŵ |
| `Lo` | Other letter | ª, º |
| `Nd` | Decimal digit | 0–9 |
| `No` | Other number | ², ¼, ½ |
| `Pc` | Connector punctuation | _ |
| `Pd` | Dash punctuation | -, –, — |
| `Pe` | Close punctuation | ), ], } |
| `Pf` | Final quotation mark | ’, ” |
| `Pi` | Initial quotation mark | ‘, “ |
| `Po` | Other punctuation | !, comma, full stop, ellipsis |
| `Ps` | Open punctuation | (, [, { |
| `Sc` | Currency symbol | $, £, € |
| `Sk` | Modifier symbol | ´, ¨, ¯, ˘ |
| `Sm` | Mathematical symbol | +, =, ≤, ∞ |
| `So` | Other symbol | ©, ®, °, ★ |
| `Zs` | Space separator | space, NBSP |
| `Cf` | Format character | soft hyphen |

The upstream font also contains `Lm` (modifier letter), `Mn` (non-spacing
mark), `Cc` (control) and `Co` (private use) codepoints, but they fall outside
the selected ranges and are not in the subset.

### Page sections and blocks

| Section | Meaning |
| --- | --- |
| Basic Latin | Printable ASCII, U+0020–U+007E. |
| Western European & Welsh Diacritics | Latin-1 letters, Œ/œ, the Welsh circumflex/grave/acute/diaeresis forms and spacing accents. |
| Punctuation | Non-ASCII `P` codepoints, including general punctuation and quotes. |
| Currency | `Sc` codepoints other than the ASCII dollar sign, which is in Basic Latin. |
| Maths & Technical | Most `Sm`, `Sk` and `No` codepoints; Greek modifier signs are grouped under Other Symbols. |
| Arrows | Arrow codepoints. Besley has none, so this section is empty. |
| Geometric Shapes | Shapes from U+25A0–U+25FF; Besley has the lozenge. |
| Miscellaneous Symbols | Stars, telephones, pointing hands and related signs. |
| Dingbats | Ornamental dingbats such as the floral hearts. |
| Other Symbols | Remaining symbols, including ©, ®, °, № and Greek signs. |

These sections are the page's grouping, not all official Unicode blocks.
"Western European & Welsh Diacritics" is a project label, not a Unicode block.

## CSS and page terms

**`@font-face`:** the CSS rule that defines a font family from a file.

**`font-family`:** the name used to select the font, here `"Besley"`.

**`font-style`:** selects normal (`Roman`) or `italic`.

**`font-weight: 400 800`:** a range for a variable font, from weight 400 to
800.

**`font-display: swap`:** show a fallback font immediately, then swap in
Besley when it loads.

**`font-feature-settings`:** the low-level CSS property that switches raw
OpenType tags on or off, for example `"smcp" 1, "tnum" 1`.

**`font-variant-caps`:** the higher-level CSS property for small caps.
`all-small-caps` maps to both `smcp` and `c2sc`.

**`font-variant-numeric`:** the higher-level CSS property for figure styles.
`lining-nums` maps to `lnum`, `oldstyle-nums` to `onum`, `tabular-nums` to
`tnum` and `proportional-nums` to `pnum`.

**`font-variation-settings`:** the low-level CSS property for axis positions,
for example `"wght" 800`.

**`font-synthesis: none`:** prevents the browser from faking bold or italic
when the real face is unavailable.

**CSS custom property:** a reusable value such as `--wght`, `--features` or
`--style`; the page's JavaScript updates these.

**`data-feature`:** an HTML attribute on each feature checkbox, holding `smcp`,
`c2sc`, `tnum`, `onum` or `ss01`.

**`aria-pressed`, `aria-hidden`, `aria-label`:** accessibility attributes that
describe button state or hide decorative preview text from screen readers.

**Sticky:** a positioned element that stays at the top while the page scrolls;
the toolbar uses this.

**`rem`:** a length relative to the root font size. `2rem` is 32 pixels at the
usual 16-pixel default.

## Tools, files and licence terms

**`uv`:** the Python project and package manager used here. `uv sync` installs
the locked dependencies.

**`fontTools`:** the Python font library. `TTFont` reads and writes fonts;
`Subsetter` removes glyphs; `instantiateVariableFont` clamps or pins axes.

**`httpx`:** the HTTP client that downloads the upstream files.

**GitHub API / SHA:** the API is used to find the latest upstream commit; the
SHA is its long identifier. The short SHA recorded here is `99d5b97`.

**`JSON`:** the text format used for `raw-fonts/SOURCE.json`, which records
the upstream commit.

**`UTF-8`:** the text encoding used for the source, HTML and CSS files.

**`OFL` / SIL:** the SIL Open Font License, Version 1.1, published by SIL
International. The subset keeps the licence file in `dist/OFL.txt`. Besley's
OFL has no Reserved Font Name, so the modified subset may keep the name.

**`raw-fonts/`:** the downloaded upstream fonts and their provenance file. The
TTFs are ignored by Git; `SOURCE.json` and `OFL.txt` are tracked.

**`dist/`:** the generated WOFF2 files and `OFL.txt`.

**`preview/`:** the generated `besley.css` and `specimen.html`.

**`build.py`:** the build, subset, verification and page-generation script.

**`specimen_template.html`:** the HTML template that becomes
`preview/specimen.html`.

## Besley-specific notes

- The output has 270 mapped codepoints per font and 119 punctuation/symbol
  codepoints.
- The output has 372 Roman glyphs and 373 Italic glyphs; the extra glyphs are
  mostly small-cap and feature alternates with no direct Unicode codepoint,
  plus `.notdef`.
- `wght` is 400–800; `wdth` is 75–100.
- `prep` and `gasp` are byte-identical to upstream; there are no per-glyph
  hinting instructions in either source.
- `lnum`, `pnum`, `locl`, `case` and `mkmk` are absent upstream. The build
  reports them as upstream feature gaps.
- `onum` has no alternates for 6 and 8, so those two digits stay lining.
- `tnum` uses full-width tabular forms.
- `rvrn` exists upstream but has no lookups.
- The Arrows section is empty because Besley has no arrow codepoints.
