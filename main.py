"""
main.py — CLI entry point for qrcode-learning-lab
==================================================

Purpose:
    Provides a command-line interface so users can generate QR codes without
    writing any Python code. Accepts the data payload and all style options
    as flags.

System Role:
    This module is intentionally thin — it only parses arguments and delegates
    all logic to src/generator.py. Keeping the boundary between I/O (argument
    parsing, printing) and logic (generation) explicit is a core software
    engineering principle: it makes the logic independently testable and
    reusable across different interfaces (CLI today, REST API tomorrow).

Design Notes:
    - argparse is used over third-party alternatives (click, typer) to keep
      the dependency footprint minimal and make the code readable without
      framework knowledge.
    - sys.exit(1) on ValueError signals failure to the shell — important if
      this tool is used inside scripts or CI pipelines.

Usage:
    python main.py --data "https://github.com"
    python main.py --data "Hello, World!" --output hello.png
    python main.py --data "https://example.com" --error-correction H --box-size 15
"""

import argparse
import sys

from src.generator import ErrorCorrection, generate_qr_code


def parse_args(argv=None) -> argparse.Namespace:
    """
    Build and return the argument parser namespace.

    Accepting an optional ``argv`` list (instead of always reading sys.argv)
    makes this function fully testable without subprocess overhead.
    """
    parser = argparse.ArgumentParser(
        prog="qrcode-learning-lab",
        description="Generate a QR code PNG from any text or URL.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
examples:
  python main.py --data "https://github.com"
  python main.py --data "Hello, World!" --output hello.png
  python main.py --data "WIFI:S:MyNetwork;T:WPA;P:secret;;" --output wifi_qr.png
  python main.py --data "https://example.com" --error-correction H --box-size 15
        """,
    )

    parser.add_argument(
        "--data",
        required=True,
        metavar="TEXT",
        help="Text or URL to encode in the QR code.",
    )
    parser.add_argument(
        "--output",
        default="qr_code.png",
        metavar="FILE",
        help="Output PNG file path. Default: qr_code.png",
    )
    parser.add_argument(
        "--error-correction",
        choices=["L", "M", "Q", "H"],
        default="M",
        dest="error_correction",
        help=(
            "Error correction level: "
            "L (~7%%), M (~15%%), Q (~25%%), H (~30%%). "
            "Higher levels tolerate more physical damage. Default: M"
        ),
    )
    parser.add_argument(
        "--box-size",
        type=int,
        default=10,
        dest="box_size",
        metavar="PIXELS",
        help="Pixel width/height of each QR module. Default: 10",
    )
    parser.add_argument(
        "--border",
        type=int,
        default=4,
        metavar="MODULES",
        help="Quiet-zone width in modules (minimum 4 per spec). Default: 4",
    )
    parser.add_argument(
        "--fill-color",
        default="black",
        dest="fill_color",
        metavar="COLOUR",
        help="Foreground colour — any name or hex string Pillow accepts. Default: black",
    )
    parser.add_argument(
        "--back-color",
        default="white",
        dest="back_color",
        metavar="COLOUR",
        help="Background colour. Default: white",
    )

    return parser.parse_args(argv)


def main(argv=None) -> None:
    """
    Main entry point: parse arguments, generate, and save the QR code.

    Args:
        argv: Argument list. Defaults to sys.argv[1:] when None; pass an
              explicit list in tests to avoid touching the real sys.argv.
    """
    args = parse_args(argv)

    try:
        generate_qr_code(
            data=args.data,
            output_path=args.output,
            error_correction=ErrorCorrection[args.error_correction],
            box_size=args.box_size,
            border=args.border,
            fill_color=args.fill_color,
            back_color=args.back_color,
        )
        print(f"QR code saved to '{args.output}'")
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
