# Font-subsetting workspace

One folder per font. The root package builds static-face subsets from a font's
`font.toml`; Besley keeps its original variable-font build script.

## Commands

- Environment: `uv sync` (Python 3.14, pinned in `.python-version`).
- Build and update one font: `uv run font-subset build <font-folder>`.
- Report a newer upstream commit only: add `--check`.
- Reproduce the recorded commit without network lookup: add `--pinned`.
- Re-check `dist/` offline: `uv run font-subset verify <font-folder>`.
- Tests: `uv run pytest`.
- Besley: `uv run python besley/build.py`.
- Preview: `uv run python -m http.server 8000 --directory <font-folder>/dist`.

Use the workspace `uv` environment only: no Termux `pkg`, Android Python or
Android `uv`.

## Layout

- `src/font_subset/` — config, manifest, subset, verify, web, CLI.
- `<font>/font.toml` — source, faces, core/margin ranges, features, budget.
- `<font>/raw-fonts/SOURCE.json` — pinned commit and per-file SHA-256 hashes.
- `<font>/dist/` — generated WOFF2, CSS, specimen and `OFL.txt`.
- `besley/build.py` — the variable-font exception, kept from the original build.

## Invariants

- `SOURCE.json` is the pin. A default build checks the newest commit touching
  `source.path`, downloads it, verifies, then rewrites the pin and hashes.
  `--pinned` never checks upstream. A newer commit must never be recorded before
  its files download successfully.
- Core codepoints fail the build when missing; margin codepoints are reported
  but do not fail. The CSS `unicode-range` is the union of both.
- Keep hinting (`cvt `, `fpgm`, `prep`, `gasp`, per-glyph instructions), name
  IDs and the licence. Retain only the configured OpenType features; do not
  invent `tnum` or other absent features.
- `dist/*.css` and `dist/specimen.html` are generated. Change `font.toml`, the
  template or the tooling, then rebuild; never hand-edit `dist/`.
- Outputs stay self-hosted. The CSS family is scoped with a `Subset` suffix;
  internal name IDs stay upstream.
- Raw TTFs are gitignored. `SOURCE.json`, `OFL.txt` and `dist/` are tracked.
- Stay under each face's `max_face_bytes` budget.

## Adding a font

Copy the `iosevka-charon-mono/` pattern: `font.toml`, `specimen_template.html`
and a thin `build.py` that calls `font_subset.cli.main`. Use
`iosevka-charon-mono/font.toml` as the config reference; match the placeholders
read by `src/font_subset/web.py`. Then add the font to the root README table and
write its README.

Completion: `font-subset build <folder>`, `font-subset verify <folder>` and
`uv run pytest` all pass.

The generic pipeline handles static faces only. A variable font needs a custom
build script; follow `besley/build.py` rather than weakening the generic checks.

## Pointers

- `README.md` — human overview, commands and baseline notes.
- `GLOSSARY.md` — generic terms; per-font notes live in each font folder.
- `iosevka-charon-mono/` — reference static-font implementation.
- `src/font_subset/verify.py` — every enforced check.
- `besley/build.py` — variable-font pipeline and its extra audit output.
