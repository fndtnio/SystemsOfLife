#!/usr/bin/env python3
"""Build the site.

    ./build.py              build once into dist/
    ./build.py --serve      build, then watch and serve with live reload
    ./build.py --strict     exit non-zero if any local reference is broken
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sol import serve as serve_mod
from sol.site import build

ROOT = Path(__file__).resolve().parent


def main() -> int:
    ap = argparse.ArgumentParser(description="Build the book.")
    ap.add_argument("--serve", action="store_true", help="watch and serve on localhost")
    ap.add_argument("--port", type=int, default=3000)
    ap.add_argument("--strict", action="store_true", help="fail the build on broken references")
    args = ap.parse_args()

    try:
        result = build(ROOT)
    except Exception as exc:
        print(f"build failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    if args.serve:
        serve_mod.serve(ROOT, build, port=args.port)
        return 0

    return 1 if (args.strict and not result.ok) else 0


if __name__ == "__main__":
    raise SystemExit(main())
