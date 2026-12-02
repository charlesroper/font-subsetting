"""Stylesheet and specimen generation."""

from __future__ import annotations

import html
import unicodedata
from datetime import date
from string import Template

from .config import FontConfig
from .subset import atomic_write_text
from .verify import FaceReport

DIGIT_COLUMNS = (
    "0123456789",
    "0000000000",
    "1111111111",
    "8888888888",
    "1,234.56",
    "99.99%",
)


def render_stylesheet(config: FontConfig, manifest: dict) -> str:
    """Write one @font-face block per configured face."""
    commit = str(manifest.get("commit", "unknown"))
    header = (
        "/*\n"
        f" * {config.family}, a web subset of {config.upstream_family}.\n"
        f" * Upstream: https://github.com/{config.repository}/tree/"
        f"{commit}/{config.source_path}\n"
        f" * {config.copyright}\n"
        " * Licensed under the SIL Open Font License, Version 1.1; see OFL.txt in dist/.\n"
        " */\n"
    )
    blocks = []
    for face in config.faces:
        blocks.append(
            "@font-face {\n"
            f'  font-family: "{config.family}";\n'
            f"  font-style: {face.style};\n"
            f"  font-weight: {face.weight};\n"
            "  font-display: swap;\n"
            f'  src: url("../dist/{face.output}") format("woff2");\n'
            f"  unicode-range: {config.unicode_range};\n"
            "}\n"
        )
    return header + "\n".join(blocks)


def render_specimen(
    config: FontConfig, manifest: dict, reports: dict[str, FaceReport]
) -> str:
    """Fill the per-font template with faces, samples and the codepoint checklist."""
    commit = str(manifest.get("commit", "unknown"))
    commit_short = commit[:7] if commit != "unknown" else commit
    commit_date = str(manifest.get("commit_date") or "date unknown")
    today = date.today()

    core = sorted(config.core)
    margin = sorted(config.margin - config.core)
    missing_margin = {
        codepoint for report in reports.values() for codepoint in report.missing_margin
    }
    template = Template((config.directory / config.template).read_text(encoding="utf-8"))
    return template.substitute(
        font_faces=render_stylesheet(config, manifest),
        family=html.escape(config.family),
        upstream_family=html.escape(config.upstream_family),
        commit=commit_short,
        commit_date=html.escape(commit_date),
        generated_date=f"{today.day} {today:%B %Y}",
        total_glyphs=len(config.codepoints),
        core_count=len(core),
        margin_count=len(margin),
        face_cards=_face_cards(config),
        digit_rows=_digit_rows(config),
        core_glyphs=_glyph_cards(core, missing_margin),
        margin_glyphs=_glyph_cards(margin, missing_margin),
        face_sizes=_face_sizes(config, reports),
        size_note=_size_note(config, manifest, reports),
    )


def write_web_outputs(
    config: FontConfig, manifest: dict, reports: dict[str, FaceReport]
) -> tuple[str, str]:
    """Write the stylesheet and specimen atomically; return their filenames."""
    config.preview_dir.mkdir(parents=True, exist_ok=True)
    atomic_write_text(
        config.preview_dir / config.stylesheet, render_stylesheet(config, manifest)
    )
    atomic_write_text(
        config.preview_dir / config.specimen, render_specimen(config, manifest, reports)
    )
    return config.stylesheet, config.specimen


def _face_cards(config: FontConfig) -> str:
    cards = []
    for face in config.faces:
        style = (
            f'font-family: "{config.family}"; '
            f"font-weight: {face.weight}; font-style: {face.style};"
        )
        lines = "\n".join(
            f'<p class="sample specimen-text" style=\'{style}\'>{html.escape(line)}</p>'
            for line in config.samples
        )
        cards.append(
            '<article class="specimen-card">'
            f"<h3>{html.escape(face.role)} · {face.weight} · {face.style}</h3>"
            f"{lines}"
            f'<p class="caption">{face.style} · {face.weight}</p>'
            "</article>"
        )
    return "\n".join(cards)


def _digit_rows(config: FontConfig) -> str:
    rows = []
    for face in config.faces:
        style = (
            f'font-family: "{config.family}"; '
            f"font-weight: {face.weight}; font-style: {face.style};"
        )
        cells = "".join(f'<td style=\'{style}\'>{html.escape(value)}</td>' for value in DIGIT_COLUMNS)
        rows.append(
            "<tr>"
            f"<th scope=\"row\">{html.escape(face.role)}<span>{face.weight} · {face.style}</span></th>"
            f"{cells}"
            "</tr>"
        )
    return "\n".join(rows)


def _glyph_cards(
    codepoints: list[int], missing: set[int] | frozenset[int] = frozenset()
) -> str:
    cards = []
    for codepoint in codepoints:
        character = chr(codepoint)
        name = unicodedata.name(character, "UNNAMED CHARACTER")
        blank = unicodedata.category(character)[0] in {"Z", "C"}
        classes = ["glyph"]
        if blank:
            classes.append("is-blank")
        if codepoint in missing:
            classes.append("is-missing")
        display = "" if blank else html.escape(character)
        flag = '<span class="glyph-flag">missing</span>' if codepoint in missing else ""
        cards.append(
            f'<li class="{" ".join(classes)}" title="U+{codepoint:04X} {html.escape(name)}">'
            f'<span class="glyph-char" aria-hidden="true">{display}</span>'
            f'<span class="glyph-cp">U+{codepoint:04X}</span>'
            f'<span class="glyph-name">{html.escape(name)}</span>'
            f"{flag}"
            "</li>"
        )
    return "\n".join(cards)


def _size_note(
    config: FontConfig, manifest: dict, reports: dict[str, FaceReport]
) -> str:
    files = manifest.get("files") or {}
    original = sum(
        int(files.get(face.source, {}).get("bytes", 0)) for face in config.faces
    )
    subset = sum(
        report.size for face in config.faces if (report := reports.get(face.role))
    )
    if not original or not subset:
        return ""
    saved = 100 * (1 - subset / original)
    return (
        '<p class="size-note">'
        f"Upstream TTF <strong>{_human_size(original)}</strong> → "
        f"subset WOFF2 <strong>{_human_size(subset)}</strong> · "
        f"<strong>{saved:.1f}% saved</strong>"
        "</p>"
    )


def _human_size(size: int) -> str:
    if size >= 1_048_576:
        return f"{size / 1_048_576:.2f} MiB"
    if size >= 1024:
        return f"{size / 1024:.1f} KiB"
    return f"{size} B"


def _face_sizes(config: FontConfig, reports: dict[str, FaceReport]) -> str:
    rows = []
    for face in config.faces:
        report = reports.get(face.role)
        size = report.size if report else 0
        rows.append(
            "<tr>"
            f"<th scope=\"row\">{html.escape(face.role)}</th>"
            f"<td><code>{html.escape(face.output)}</code></td>"
            f"<td>{size:,} B</td>"
            "</tr>"
        )
    return "\n".join(rows)
