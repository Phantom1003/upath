from __future__ import annotations

import argparse
from pathlib import Path

from .report import process_path
from .logger import logger


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Translate Yosys RTLIL register cones into readable next-state rules."
    )
    parser.add_argument("input", type=Path, help="RTLIL file or directory of per-register RTLIL dumps")
    parser.add_argument("-o", "--output", type=Path, help="Output file or directory")
    parser.add_argument("--manifest", type=Path, help="Optional manifest.tsv used to select the target register")
    parser.add_argument("--quiet", action="store_true", help="Disable progress messages on stderr")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    logger.configure(debug=not args.quiet)
    process_path(args.input, args.output, args.manifest)
    return 0
