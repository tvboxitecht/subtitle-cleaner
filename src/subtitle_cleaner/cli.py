"""Command-line interface: subtitle-cleaner INPUT [-o OUTPUT] [options]."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import clean_cues, parse, render


def _fmt_of(path: Path) -> str:
    fmt = path.suffix.lower().lstrip(".")
    if fmt not in ("srt", "vtt"):
        raise SystemExit(f"error: cannot infer format from {path.name!r}; use .srt or .vtt")
    return fmt


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="subtitle-cleaner",
        description="Clean, time-shift, and convert SRT / WebVTT subtitle files.",
    )
    parser.add_argument("input", type=Path, help="input .srt or .vtt file")
    parser.add_argument(
        "-o", "--output", type=Path,
        help="output file (.srt or .vtt); format conversion follows the extension. "
        "Default: <input>.clean.<ext> next to the input",
    )
    parser.add_argument(
        "--shift-ms", type=int, default=0,
        help="shift every cue by this many milliseconds (negative = earlier)",
    )
    parser.add_argument(
        "--min-duration-ms", type=int, default=400,
        help="minimum cue duration after repair (default: 400)",
    )
    parser.add_argument(
        "--no-dedupe", action="store_true",
        help="keep consecutive cues with identical text instead of merging them",
    )
    args = parser.parse_args(argv)

    if not args.input.is_file():
        parser.error(f"input file not found: {args.input}")
    output = args.output or args.input.with_suffix(f".clean.{_fmt_of(args.input)}")

    cues = parse(args.input.read_text(encoding="utf-8-sig"), _fmt_of(args.input))
    cleaned = clean_cues(
        cues,
        shift_ms=args.shift_ms,
        min_duration_ms=args.min_duration_ms,
        dedupe=not args.no_dedupe,
    )
    output.write_text(render(cleaned, _fmt_of(output)), encoding="utf-8")
    print(f"{args.input}: {len(cues)} cues -> {output}: {len(cleaned)} cues")
    return 0


if __name__ == "__main__":
    sys.exit(main())
