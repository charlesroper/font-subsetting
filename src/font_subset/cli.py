"""Command-line entry points for building and checking a font directory."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import httpx
from fontTools.ttLib import TTFont

from .config import ConfigError, FontConfig, load_config
from .manifest import (
    SourceError,
    check_for_update,
    ensure_sources,
    write_manifest,
)
from .subset import atomic_write_bytes, save_woff2, subset_font
from .verify import (
    FaceReport,
    VerificationError,
    verify_deliverables,
    verify_face,
)
from .web import write_web_outputs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="font-subset",
        description="Build self-hosted WOFF2 subsets from a font.toml directory.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    build_parser = commands.add_parser("build", help="download, subset, verify and write")
    build_parser.add_argument("font_dir", type=Path)
    build_parser.add_argument(
        "--pinned",
        action="store_true",
        help="stay on the recorded commit instead of checking upstream",
    )
    build_parser.add_argument(
        "--check",
        action="store_true",
        help="report whether a newer upstream commit exists, then stop",
    )

    verify_parser = commands.add_parser(
        "verify", help="re-check the files in dist/ and preview/"
    )
    verify_parser.add_argument("font_dir", type=Path)

    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            return _build(args.font_dir, pinned=args.pinned, check=args.check)
        return _verify(args.font_dir)
    except (ConfigError, SourceError, VerificationError, httpx.HTTPError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


def _build(font_dir: Path, *, pinned: bool, check: bool) -> int:
    config = load_config(font_dir)
    with _client() as client:
        if check:
            cached, latest, latest_date = check_for_update(
                repository=config.repository,
                source_path=config.source_path,
                raw_dir=config.raw_dir,
                client=client,
            )
            recorded = str(cached.get("commit", ""))[:7] or "none"
            suffix = f" ({latest_date})" if latest_date else ""
            if recorded == latest[:7]:
                print(f"{config.family}: up to date at {latest[:7]}{suffix}")
            else:
                print(
                    f"{config.family}: pinned {recorded}, latest {latest[:7]}{suffix}; "
                    "run build to update"
                )
            return 0

        manifest = ensure_sources(
            repository=config.repository,
            source_path=config.source_path,
            filenames=config.source_files,
            raw_dir=config.raw_dir,
            update=not pinned,
            client=client,
        )

    config.dist_dir.mkdir(parents=True, exist_ok=True)
    atomic_write_bytes(
        config.dist_dir / config.licence,
        (config.raw_dir / config.licence).read_bytes(),
    )

    reports: dict[str, FaceReport] = {}
    for face in config.faces:
        print(f"{face.role}:")
        source_file = config.raw_dir / face.source
        output_path = config.dist_dir / face.output
        font = TTFont(source_file)
        try:
            subset_font(font, config.codepoints, config.features)
            save_woff2(font, output_path)
        finally:
            font.close()

        report = verify_face(config, face, source_file, output_path)
        reports[face.role] = report
        _print_report(report)

    css_name, specimen_name = write_web_outputs(config, manifest, reports)
    verify_deliverables(config)
    write_manifest(config.raw_dir, manifest)
    print(
        f"wrote preview/{css_name} and preview/{specimen_name} "
        f"for {len(config.codepoints)} codepoints"
    )
    print(f"recorded {str(manifest.get('commit', 'unknown'))[:7]} in raw-fonts/SOURCE.json")
    print("build and verification passed")
    return 0


def _verify(font_dir: Path) -> int:
    config = load_config(font_dir)
    reports = {}
    for face in config.faces:
        source_file = config.raw_dir / face.source
        report = verify_face(
            config,
            face,
            source_file if source_file.is_file() else None,
            config.dist_dir / face.output,
        )
        reports[face.role] = report
        print(f"{face.role}:")
        _print_report(report)
        if not report.source_checked:
            print("  source font missing; hinting comparison skipped")
    verify_deliverables(config)
    print("verification passed")
    return 0


def _print_report(report: FaceReport) -> None:
    margin = (
        f", margin {len(report.missing_margin)} missing"
        if report.missing_margin
        else ", margin complete"
    )
    print(
        f"  {report.size:,} B, {report.codepoints} codepoints{margin}, "
        f"ASCII advance {report.ascii_advance}"
    )
    symbols = ", ".join(
        f"U+{codepoint:04X}={advance}"
        for codepoint, advance in report.symbol_advances.items()
    )
    print(f"  features: {' '.join(report.features)}")
    if report.dropped_optional:
        print(f"  optional features dropped: {' '.join(report.dropped_optional)}")
    if report.missing_margin:
        print(
            "  missing margin: "
            + ", ".join(f"U+{codepoint:04X}" for codepoint in report.missing_margin)
        )
    if symbols:
        print(f"  symbol advances: {symbols}")


def _client() -> httpx.Client:
    return httpx.Client(
        timeout=60,
        follow_redirects=True,
        headers={"User-Agent": "font-subset/0.1"},
    )
