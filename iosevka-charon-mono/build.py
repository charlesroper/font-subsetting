#!/usr/bin/env python3
"""Build the Iosevka Charon Mono web subset from this folder's font.toml."""

from __future__ import annotations

import sys
from pathlib import Path

from font_subset.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["build", str(Path(__file__).resolve().parent), *sys.argv[1:]]))
