"""Command-line interface."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import (
    DEFAULT_CHARSET,
    DEFAULT_BACKGROUND,
    image_to_ansi,
    image_to_html,
    image_to_text,
    video_to_html,
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ascii-image",
        description="Convert images and videos into colored ASCII art.",
    )
    parser.add_argument("input", type=Path, help="Image or video file to convert")
    parser.add_argument("-o", "--output", type=Path, help="Output file (stdout if omitted)")
    parser.add_argument(
        "--format",
        choices=("auto", "html", "ansi", "txt"),
        default="auto",
        help="Output format (default: inferred from output path, otherwise html)",
    )
    parser.add_argument("--width", type=int, default=100, help="Output width in characters")
    parser.add_argument(
        "--charset",
        default=DEFAULT_CHARSET,
        help="Character ramp ordered from dark to light",
    )
    parser.add_argument("--background", default=DEFAULT_BACKGROUND, help="Background color")
    parser.add_argument("--fps", type=float, default=12, help="Video sampling FPS")
    parser.add_argument("--max-frames", type=int, help="Maximum video frames to sample")
    return parser


def main() -> int:
    parser = _parser()
    args = parser.parse_args()

    if not args.input.is_file():
        parser.error(f"input file does not exist: {args.input}")
    if args.width < 1:
        parser.error("--width must be at least 1")

    suffix = args.input.suffix.lower()
    video_suffixes = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v", ".mpeg", ".mpg"}
    is_video = suffix in video_suffixes

    output_format = args.format
    if output_format == "auto":
        if args.output:
            output_format = args.output.suffix.lower().lstrip(".")
            output_format = {"text": "txt", "htm": "html"}.get(output_format, output_format)
            if output_format not in {"html", "ansi", "txt"}:
                parser.error("Could not infer output format; use --format html, ansi, or txt")
        else:
            output_format = "html" if is_video else "ansi"

    if is_video and output_format != "html":
        parser.error("Video export currently supports HTML output only.")

    try:
        if is_video:
            result = video_to_html(
                args.input,
                width=args.width,
                charset=args.charset,
                background=args.background,
                fps=args.fps,
                max_frames=args.max_frames,
            )
        elif output_format == "html":
            result = image_to_html(
                args.input, args.width, args.charset, args.background
            )
        elif output_format == "ansi":
            result = image_to_ansi(
                args.input, args.width, args.charset, args.background
            )
        else:
            result = image_to_text(
                args.input, args.width, args.charset, args.background
            )
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"ascii-image: error: {exc}", file=sys.stderr)
        return 1

    if args.output:
        args.output.write_text(result, encoding="utf-8")
    else:
        print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
