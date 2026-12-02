# Iosevka Charon Mono web subset

A self-hosted WOFF2 subset of **Iosevka Charon Mono** in four static faces:
Regular 400, Bold 700, Italic 400 and Bold Italic 700. The subset covers 203
codepoints: printable ASCII, the status-page symbols, and an approved Latin-1
and typographic margin.

Upstream: <https://github.com/google/fonts/tree/main/ofl/iosevkacharonmono>.
Source commit and file hashes are in
[`raw-fonts/SOURCE.json`](raw-fonts/SOURCE.json).

## Build

From the workspace root:

```sh
uv sync
uv run font-subset build iosevka-charon-mono
```

The build checks the newest `google/fonts` commit that touched
`ofl/iosevkacharonmono`. If the commit changed, the build downloads the four
TTFs and `OFL.txt`, re-subsets, verifies and rewrites `dist/` and `preview/`.
It records the commit and per-file SHA-256 hashes in `raw-fonts/SOURCE.json`.

Useful variants:

```sh
uv run font-subset build iosevka-charon-mono --check   # report only
uv run font-subset build iosevka-charon-mono --pinned  # no upstream check
uv run font-subset verify iosevka-charon-mono          # re-check outputs
```

## Subset

The core set has 100 codepoints. The build fails if any is missing:

```text
U+0020-007E   printable ASCII
U+00B7        middle dot
U+2014        em dash
U+221E        infinity
U+25B2        black up-pointing triangle
U+25BC        black down-pointing triangle
```

The approved margin adds 103 codepoints. Missing ones are reported without
failing:

```text
U+00A0-00FF   Latin-1 Supplement (U+00B7 overlaps the core)
U+2013        en dash
U+2018-201D   curly quotes
U+2026        ellipsis
```

The CSS and the subset use one `unicode-range` value:

```text
U+0020-007E,U+00A0-00FF,U+2013-2014,U+2018-201D,U+2026,U+221E,U+25B2,U+25BC
```

## Output

`dist/` contains only the fonts and the licence:

- `dist/IosevkaCharonMono-Regular-subset.woff2`
- `dist/IosevkaCharonMono-Bold-subset.woff2`
- `dist/IosevkaCharonMono-Italic-subset.woff2`
- `dist/IosevkaCharonMono-BoldItalic-subset.woff2`
- `dist/OFL.txt`

`preview/` contains the generated CSS and specimen:

- `preview/iosevka-charon-mono.css`
- `preview/specimen.html`

Preview:
<https://charlesroper.github.io/font-subsetting/iosevka-charon-mono/preview/specimen.html>

The CSS family is **Iosevka Charon Mono Subset**, so it avoids a collision with
a locally installed copy of the upstream family. Internal name IDs stay upstream.

## Feature and metric notes

- Retained GSUB features: `locl`, `lnum`, `onum`, `zero`, `frac`, `numr`,
  `dnom`.
- `ccmp` exists upstream but has no lookups that apply to the retained
  codepoints, so the subsetter drops it. The build reports this as an optional
  drop.
- There is no `tnum` feature. Default digits are already fixed-width, so
  `font-variant-numeric: tabular-nums` uses the tabular default. Leave `tnum`
  out.
- ASCII advances are 500 units. `∞`, `—`, `▲` and `▼` advance 1,000 units, twice
  the ASCII width; check column widths before using them inline.
- Hinting (`cvt `, `fpgm`, `prep`, `gasp`) and name/licence metadata are kept.
- The face budget is 32 KiB each; current outputs are about 14–16 KiB.

## Licence

Copyright 2015–2025 The Iosevka Project Authors. Licensed under the SIL Open
Font License, Version 1.1; see `raw-fonts/OFL.txt` and `dist/OFL.txt`.

See the workspace [README](../README.md) and [glossary](../GLOSSARY.md).
