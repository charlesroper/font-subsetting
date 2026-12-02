# Font subsetting workspace

Small, self-hosted WOFF2 subsets with generated CSS and specimen pages. One
folder per font, shared Python tooling at the root, Python 3.14 via `uv`, and no
font fetched from a third-party CDN at runtime.

## Quick start

```sh
uv sync
uv run font-subset build iosevka-charon-mono
uv run pytest
```

## Requirements

- `uv`.
- Python 3.14, installed by `uv` from `.python-version`.

## Previews

- [Preview index](https://charlesroper.github.io/font-subsetting/)
- [Iosevka Charon Mono specimen](https://charlesroper.github.io/font-subsetting/iosevka-charon-mono/preview/specimen.html)
- [Besley specimen](https://charlesroper.github.io/font-subsetting/besley/preview/specimen.html)

The Pages workflow publishes only `preview/` and `dist/` for each font.

## Fonts

| Font | Faces | Build | Notes |
| --- | --- | --- | --- |
| [Iosevka Charon Mono Subset](iosevka-charon-mono/README.md) | Four static faces: 400/700 roman and italic | `uv run font-subset build iosevka-charon-mono` | 203 codepoints, generic pipeline |
| [Besley](besley/README.md) | Variable Roman and Italic, `wght` 400–800 | `uv run python besley/build.py` | original build script, kept intact |

Each font's `dist/` contains only its WOFF2 faces and `OFL.txt`. The generated
CSS and specimen live in `preview/`; edit `font.toml`, the template or the
tooling, then rebuild.

## Layout

```text
AGENTS.md                  agent commands and invariants
GLOSSARY.md                generic font, OpenType and Unicode terms
pyproject.toml             shared Python 3.14 environment
src/font_subset/           config, manifest, subset, verify, web, CLI
tests/                     unit tests and built-output checks
besley/                    build.py, template, raw-fonts/, dist/, preview/
iosevka-charon-mono/       font.toml, build.py, template, raw-fonts/, dist/, preview/
pages/                     GitHub Pages landing page
```

## Updating and reproducibility

`font-subset build <dir>` checks the newest upstream commit that touched the
font's source path. If it changed, the build downloads the new files, re-subsets
and verifies the faces, then records the commit and SHA-256 hashes in
`raw-fonts/SOURCE.json`. If the commit is unchanged, cached files are reused.
A failed verification stops before the pin is updated. Font files and the
licence go to `dist/`; the CSS and specimen go to `preview/`.

```sh
uv run font-subset build iosevka-charon-mono --check   # report newer commit only
uv run font-subset build iosevka-charon-mono --pinned  # stay on the recorded pin
uv run font-subset verify iosevka-charon-mono          # re-check outputs
```

Same source, toolchain and configuration produce identical WOFF2 bytes;
`head.modified` is not stamped at build time. The specimen embeds its generation
date. Upgrading Python or `fontTools` can still change WOFF2 compression bytes;
compare the decompressed tables or visual output rather than treating a hash
change as a rendering change.

The Besley script keeps its original behaviour: it checks the repository's
newest commit on every build and falls back to the local cache when GitHub is
unreachable. Its `SOURCE.json` pin is still recorded.

### Baseline note

The Besley files were rebuilt after the move with Python 3.14.10 and fontTools
4.69.1. The WOFF2 bytes differ from the pre-move handoff hashes because of the
toolchain and, before the timestamp fix, the build clock. `OFL.txt` is
byte-identical. The CSS moved to `preview/` and now uses `../dist/` URLs, so its
bytes changed. The specimen differs by generation date, title punctuation,
licence link and the new URLs. The build still reports 270 codepoints, 119
punctuation/symbols, and the same feature set. The full before/after record is
in [besley/BASELINE.md](besley/BASELINE.md).

## Checks

```sh
uv run pytest
uv run font-subset verify iosevka-charon-mono
uv run python besley/build.py   # includes its own post-build verification
```

`verify` reads `dist/` and `preview/`. When the gitignored source TTFs are
absent, it skips the hinting comparison and still checks coverage, metadata,
features, CSS, specimen and the licence.

The shared checks cover:

- WOFF2 opens and covers every core codepoint.
- Missing margin codepoints are listed and flagged in the specimen.
- Every ASCII glyph shares one advance width.
- Weight and style metadata match the configuration.
- Required features and lookups survive, and no absent feature is invented.
- Hinting tables and per-glyph instructions match the upstream font.
- Name and licence metadata survive.
- CSS blocks and `unicode-range` match the generated faces.
- The specimen references every face, the licence is copied, and each face is
  within its size budget.

## Adding a font

1. Create `<family>/font.toml` for the source, faces, ranges, features, samples,
   budget and outputs.
2. Copy the face and subset blocks from
   [`iosevka-charon-mono/font.toml`](iosevka-charon-mono/font.toml).
3. Add `specimen_template.html` with the placeholders listed in
   [AGENTS.md](AGENTS.md).
4. Add a thin `build.py` that calls `font_subset.cli.main`.
5. Run `uv run font-subset build <family>`.
6. Run `uv run font-subset verify <family>`.
7. Add the font to the table above.
8. Write the font README.

Variable-font clamping and Besley-style audit categorisation are deliberately
not in the generic pipeline; a variable font needs its own build script for now.

## Preview

```sh
uv run python -m http.server 8000 --directory iosevka-charon-mono
# then open http://127.0.0.1:8000/preview/specimen.html
```

Use the HTTP server rather than `file://`, because browsers may block local font
requests.

## Glossary

See [GLOSSARY.md](GLOSSARY.md) for feature tags, font tables, Unicode terms and
build vocabulary. Per-font notes live in each font folder.

## Licences

The Python tooling and documentation are licensed under the MIT licence; see
[LICENSE](LICENSE). The font files are not covered by the MIT licence. Each font
keeps its upstream licence in `raw-fonts/OFL.txt` and copies it to
`dist/OFL.txt` beside the generated WOFF2 files.
