# Font-subsetting workspace

One folder per font. The root package builds static-face subsets from a font's
`font.toml`; Besley keeps its original variable-font build script.

## Commands

- Environment: `uv sync` (Python 3.14, pinned in `.python-version`).
- Build and update one font: `uv run font-subset build <font-folder>`.
- Report a newer upstream commit only: add `--check`.
- Reproduce the recorded commit without an upstream check: add `--pinned`.
- Re-check `dist/` and `preview/` offline: `uv run font-subset verify <font-folder>`.
- Tests: `uv run pytest`.
- Besley: `uv run python besley/build.py`.
- Preview: `uv run python -m http.server 8000 --directory <font-folder>`,
  then open `/preview/specimen.html`.

Use the workspace `uv` environment for Python. Do not add a second package
manager.

## Layout

- `src/font_subset/`: config, manifest, subset, verify, web, CLI.
- `<font>/font.toml`: source, faces, core/margin ranges, features, samples,
  budget.
- `<font>/raw-fonts/SOURCE.json`: pinned commit and per-file SHA-256 hashes.
- `<font>/dist/`: the WOFF2 faces and `OFL.txt` only.
- `<font>/preview/`: generated CSS and specimen.
- `besley/build.py`: the variable-font exception, kept from the original build.

## Invariants

- `SOURCE.json` is the pin: repository, path, commit and per-file SHA-256
  hashes. A default build checks the newest commit touching `source.path`,
  downloads it, re-subsets and verifies. Record the new pin only after
  verification passes. `--pinned` stays on the recorded commit without an
  upstream check; if no pin exists, it fails and asks for a normal build first.
- Core codepoints fail the build when missing; margin codepoints are reported
  and do not fail. The CSS `unicode-range` is the union of both.
- Keep hinting (`cvt `, `fpgm`, `prep`, `gasp`, per-glyph instructions), name
  IDs and the licence. Retain only the configured OpenType features; leave
  absent features such as `tnum` out.
- `dist/` contains only the configured WOFF2 faces and `OFL.txt`. The CSS and
  specimen are build outputs in `preview/`. Change `font.toml`, the template or
  the tooling, then rebuild.
- Outputs stay self-hosted. New CSS families use a `Subset` suffix; Besley
  keeps its existing `Besley` family. Internal name IDs stay upstream.
- Raw TTFs are gitignored. `SOURCE.json`, `OFL.txt` and `dist/` are tracked.
  `verify` works without the raw TTFs and skips the hinting comparison.
- Stay under each face's `max_face_bytes` budget.

## Adding a font

Copy the `iosevka-charon-mono/` pattern: `font.toml`,
`specimen_template.html` and a thin `build.py` that calls
`font_subset.cli.main`. Use `iosevka-charon-mono/font.toml` as the config
reference.

The specimen template must contain these placeholders:

`$font_faces`, `$family`, `$upstream_family`, `$commit`, `$commit_date`,
`$generated_date`, `$total_glyphs`, `$core_count`, `$margin_count`,
`$face_cards`, `$digit_rows`, `$core_glyphs`, `$margin_glyphs`, `$face_sizes`,
`$size_note`. Place `$size_note` near the top of the page; it shows upstream
TTF size, subset WOFF2 size and percentage saved.

Then add the font to the root README table and write its README. Add its
preview link to `pages/index.html` and its folders to the Pages workflow.

Completion: `font-subset build <folder>`, `font-subset verify <folder>` and
`uv run pytest` all pass.

The generic pipeline handles static faces only. A variable font needs a custom
build script; follow `besley/build.py` rather than weakening the generic checks.

## Pointers

- `README.md`: human overview, commands and baseline notes.
- `GLOSSARY.md`: generic terms; per-font notes live in each font folder.
- `iosevka-charon-mono/`: reference static-font implementation.
- `src/font_subset/verify.py`: every enforced check.
- `besley/build.py`: variable-font pipeline and its extra audit output.
