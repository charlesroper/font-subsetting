# Font subsetting workspace

Small, self-hosted WOFF2 subsets with generated CSS and specimen pages. One
folder per font, shared Python tooling at the root, Python 3.14 via `uv`, and no
runtime font fetched from a third-party CDN.

## Quick start

```sh
uv sync
uv run font-subset build iosevka-charon-mono
uv run pytest
```

## Fonts

| Font | Faces | Build | Notes |
| --- | --- | --- | --- |
| [Iosevka Charon Mono Subset](iosevka-charon-mono/README.md) | 4 static: 400/700 roman and italic | `uv run font-subset build iosevka-charon-mono` | 203 codepoints, generic pipeline |
| [Besley](besley/README.md) | variable Roman + Italic, `wght` 400–800 | `uv run python besley/build.py` | original build script, kept intact |

Each font's `dist/` contains the WOFF2 files, CSS, specimen and `OFL.txt`. All
three are generated; edit `font.toml`, the template or the tooling, then rebuild.

## Layout

```text
AGENTS.md                  agent commands and invariants
GLOSSARY.md                generic font, OpenType and Unicode terms
pyproject.toml             shared Python 3.14 environment
src/font_subset/           config, manifest, subset, verify, web, CLI
tests/                     unit tests and built-output checks
besley/                    build.py, template, raw-fonts/, dist/
iosevka-charon-mono/       font.toml, build.py, template, raw-fonts/, dist/
```

## Updating and reproducibility

`font-subset build <dir>` checks the newest upstream commit that touched the
font's source path. If it changed, the build downloads the new files, records
the commit and SHA-256 hashes in `raw-fonts/SOURCE.json`, re-subsets, verifies,
and only then replaces `dist/`. If the commit is unchanged, cached files are
reused.

```sh
uv run font-subset build iosevka-charon-mono --check   # report newer commit only
uv run font-subset build iosevka-charon-mono --pinned  # stay on the recorded pin
uv run font-subset verify iosevka-charon-mono          # re-check dist/ offline
```

Same source, toolchain and configuration produce identical bytes: `head.modified`
is not stamped at build time. Upgrading Python or `fontTools` can still change
WOFF2 compression bytes; compare the decompressed tables or visual output rather
than treating a hash change as a rendering change.

The Besley script keeps its original behaviour: it checks the repository's
newest commit on every build and falls back to the local cache when GitHub is
unreachable. Its `SOURCE.json` pin is still recorded.

### Baseline note

The Besley files were rebuilt after the move with Python 3.14.10 and fontTools
4.69.1. The WOFF2 bytes differ from the pre-move handoff hashes because of the
toolchain (and before the timestamp fix, the build clock); `besley.css` and
`OFL.txt` remain byte-identical, and the specimen differs only by generation
date. The build still reports 270 codepoints, 119 punctuation/symbols, and the
same feature set. The full before/after record is in
[besley/BASELINE.md](besley/BASELINE.md).

## Checks

```sh
uv run pytest
uv run font-subset verify iosevka-charon-mono
uv run python besley/build.py   # includes its own post-build verification
```

The shared checks cover: WOFF2 opens, core and margin coverage, one ASCII
advance width, weight/style metadata, required features and lookups, no invented
features, hinting tables and per-glyph instructions, name/licence metadata, CSS
blocks and `unicode-range`, specimen references, licence copy and the size
budget.

## Adding a font

1. Create `<family>/font.toml` with source repository/path, faces, core and
   margin ranges, features, budget and output names. Use
   [`iosevka-charon-mono/font.toml`](iosevka-charon-mono/font.toml) as the
   template.
2. Add a `specimen_template.html` with the placeholders used by
   [`web.py`](src/font_subset/web.py), and a thin `build.py` that calls
   `font_subset.cli.main`.
3. Run `uv run font-subset build <family>`, then `uv run font-subset verify
   <family>`.
4. Add the font to the table above and write its README.

Variable-font clamping and Besley-style audit categorisation are deliberately
not in the generic pipeline; a variable font needs its own build script for now.

## Preview

```sh
uv run python -m http.server 8000 --directory iosevka-charon-mono/dist
# then open http://127.0.0.1:8000/specimen.html
```

Use the HTTP server rather than `file://`, because browsers may block local font
requests.

## Glossary

See [GLOSSARY.md](GLOSSARY.md) for feature tags, font tables, Unicode terms and
build vocabulary. Per-font notes live in each font folder.

## Licences

The workspace tooling is unversioned local code. Each font keeps its upstream
licence in `raw-fonts/OFL.txt` and copies it to `dist/OFL.txt` beside the
generated WOFF2 files.
