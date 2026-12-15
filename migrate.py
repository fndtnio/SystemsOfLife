#!/usr/bin/env python3
"""One-time: rewrite hand-written <iframe> blocks as `:::` directives.

    ./migrate.py --dry-run          show what would change
    ./migrate.py                    rewrite src/*.md in place

The old book embedded every diagram as six lines of raw HTML whose `src` was
relative to a flat `chapter.html`. Under directory-style URLs those paths are
one level short, so they have to change anyway — this turns them into
directives at the same time, which is both shorter and checkable.

    <iframe src="diagrams/schauplatz/index.html?scene=cell.scene&editor=0"
      width="100%" height="600px" frameborder="0" scrolling="no"></iframe>

becomes

    :::scene cell.scene
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlparse

from sol.directives import LANGUAGES

IFRAME = re.compile(r"<iframe\b[^>]*?>\s*</iframe>|<iframe\b[^>]*?/>", re.IGNORECASE | re.DOTALL)
ATTR = re.compile(r'(\w[\w-]*)\s*=\s*"([^"]*)"')

# page path -> (directive name, extra opts needed to reproduce it)
PAGES = {
    "schauplatz/index.html": ("scene", {}),
    "strangschrift/player.html": ("strang", {}),
    "strangschrift/player-fold.html": ("strang", {"player": "fold"}),
    "strangschrift/player-chain.html": ("strang", {"player": "chain"}),
    "strangschrift/player3d.html": ("strang", {"player": "3d"}),
    "strombild/player.html": ("strombild", {}),
    "werdenfaltung/player.html": ("werden", {}),
}


def convert(tag: str) -> str | None:
    attrs = dict(ATTR.findall(tag))
    src = attrs.get("src", "")
    if not src.startswith("diagrams/"):
        return None

    parsed = urlparse(src)
    rel = parsed.path.removeprefix("diagrams/")
    # bare flags (?play) survive parse_qsl only with keep_blank_values
    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    flags = {k for k in re.findall(r"(?:^|&)([a-z_]+)(?=&|$)", parsed.query)}

    name, opts = PAGES.get(rel, ("figure", {}))
    opts = dict(opts)

    if name == "figure":
        arg = rel
    else:
        lang = LANGUAGES[name]
        arg = query.pop(lang.param, "")
        if not arg:
            return None  # a player with no model: leave it alone for a human
        # keep only what differs from the directive's own defaults
        for key, value in query.items():
            if key in flags and value == "":
                if lang.query.get(key, "MISSING") is None:
                    continue  # already a default flag
                opts[key] = ""
            elif str(lang.query.get(key, "MISSING")) != value:
                opts[key] = value

    height = attrs.get("height", "").rstrip("px")
    default = str(LANGUAGES[name].height)
    if height and height.isdigit() and height != default:
        opts["height"] = height

    parts = [f":::{name}", arg] + [f"{k}={v}" if v != "" else k for k, v in opts.items()]
    return " ".join(p for p in parts if p)


def process(text: str) -> tuple[str, int, list[str]]:
    skipped: list[str] = []
    count = 0

    def sub(m: re.Match[str]) -> str:
        nonlocal count
        out = convert(m.group(0))
        if out is None:
            skipped.append(" ".join(m.group(0).split())[:90])
            return m.group(0)
        count += 1
        return out

    return IFRAME.sub(sub, text), count, skipped


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--src", default="src")
    args = ap.parse_args()

    root = Path(__file__).resolve().parent / args.src
    total = 0
    all_skipped: list[tuple[str, str]] = []

    for path in sorted(root.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        new, n, skipped = process(text)
        all_skipped += [(path.name, s) for s in skipped]
        if n:
            total += n
            print(f"{path.name}: {n} iframe{'s' if n != 1 else ''} -> directives")
            if args.dry_run:
                for line in new.splitlines():
                    if line.startswith(":::"):
                        print(f"    {line}")
            else:
                path.write_text(new, encoding="utf-8")

    print(f"\n{total} converted{' (dry run, nothing written)' if args.dry_run else ''}")
    if all_skipped:
        print(f"{len(all_skipped)} left for a human:")
        for name, s in all_skipped:
            print(f"  {name}: {s}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
