from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .api import build_file, build_source
from .errors import NtgError


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ntg",
        description="Compile .ntg (Nexel Typography) files into nexelpy plugins.",
    )
    subparsers = parser.add_subparsers(dest="command")

    build = subparsers.add_parser("build", help="compile a .ntg file into .py")
    build.add_argument("source", help="path to the .ntg file")
    build.add_argument("-o", "--output", help="output .py path")
    build.add_argument(
        "--stdout", action="store_true", help="print generated code instead of writing"
    )
    return parser


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)

    if argv and not argv[0].startswith("-") and argv[0] not in {"build"}:
        if argv[0].endswith(".ntg"):
            argv.insert(0, "build")

    parser = _parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 2

    try:
        if args.stdout:
            source = Path(args.source)
            text = source.read_text(encoding="utf-8-sig")
            sys.stdout.write(build_source(text, path=source))
            return 0
        target = build_file(args.source, output=args.output)
    except NtgError as error:
        print(f"ntg: error: {error}", file=sys.stderr)
        return 1

    print(f"built {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
