# Besley web subset

A Western European and Welsh subset of the variable **Besley** typeface, with
every punctuation and symbol codepoint from the upstream font, clamped to a
400–800 weight axis. The build also produces an interactive glyph audit.

## Build

From the workspace root:

```sh
uv sync
uv run python besley/build.py
```

The script checks the newest commit on
[`indestructible-type/Besley`](https://github.com/indestructible-type/Besley),
downloads the variable fonts into `raw-fonts/` when it changed, records the
commit in `raw-fonts/SOURCE.json`, and writes:

- `dist/Besley-Roman-subset.woff2`
- `dist/Besley-Italic-subset.woff2`
- `dist/besley.css`
- `dist/specimen.html`
- `dist/OFL.txt`

If GitHub cannot be reached, a complete local cache is used. The script is the
original, proven Besley build; it intentionally stays separate from the generic
`font_subset` package used by newer fonts.

The two WOFF2 files keep the `wdth` axis, the `prep` and `gasp` hinting tables,
and every requested OpenType feature that exists upstream. The upstream weight
axis is clamped before subsetting. Output timestamps are fixed, so repeated
builds with the same toolchain are byte-identical. See
[BASELINE.md](BASELINE.md) for the pre-move and post-move hashes.

## Preview

Serve the directory rather than opening the page with `file://`, because
browsers may block local font requests:

```sh
uv run python -m http.server 8000 --directory besley/dist
```

Then open <http://127.0.0.1:8000/specimen.html>.

## Upstream feature note

Besley's variable fonts do not contain `lnum`, `pnum`, `locl`, `case` or `mkmk`,
so those features cannot be retained. `kern` and `mark` live in GPOS;
`smcp`, `c2sc`, `tnum`, `onum`, `ss01`, `liga` and `calt` live in GSUB. All of
those are preserved. Lining figures are the font's default, so `lnum` has no
substitution to carry over.

## Glossary

See the workspace [glossary](../GLOSSARY.md) for generic terms and
[Besley notes](GLOSSARY.md) for this font's counts, axes and feature gaps.

## Licence

Copyright 2022 The Besley Project Authors. The font software is licensed under
the SIL Open Font License, Version 1.1; see `dist/OFL.txt`.
