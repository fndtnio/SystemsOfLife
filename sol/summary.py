"""Parse SUMMARY.md into a navigation tree.

The format is mdBook's, deliberately: it is a plain nested Markdown list and it
is the one part of mdBook that was worth keeping. Supported shapes:

    # Summary                      <- ignored (document title)

    [About](./about.md)            <- prefix chapter: no bullet, no number

    - [Intro](./intro.md)          <- numbered chapter
      - [RNA](./rna.md)            <- nested, numbered 1.1

    # Reference                    <- a named section; chapters restart at 1

    - [Draft chapter]()            <- empty link: listed, not built, not linked

Anything else (blank lines, stray prose) is ignored, so the file stays
comfortable to edit by hand.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# "- [Title](./path.md)" with any indent, or a bare "[Title](./path.md)"
_LINK = re.compile(r"^(?P<indent>\s*)(?P<bullet>[-*]\s+)?\[(?P<title>[^\]]*)\]\((?P<href>[^)]*)\)\s*$")
_SECTION = re.compile(r"^#{1,6}\s+(?P<name>.+?)\s*$")

INDENT_WIDTH = 2


@dataclass
class Entry:
    """One line of SUMMARY.md that points at a chapter."""

    title: str
    src: str | None  # source path relative to src/, e.g. "intro.md"; None = draft
    level: int = 0  # 0 = top level
    section: str | None = None  # the "# Heading" this falls under
    numbered: bool = True  # prefix chapters are not numbered
    children: list["Entry"] = field(default_factory=list)
    number: str = ""  # "2.1", filled in by number_entries
    slug: str = ""  # "intro", filled in by build

    @property
    def is_draft(self) -> bool:
        return self.src is None


def _normalise(href: str) -> str | None:
    """'./intro.md' -> 'intro.md'. Empty or external links return None."""
    href = href.strip()
    if not href:
        return None
    if "://" in href or href.startswith("#") or href.startswith("mailto:"):
        return None
    return href.removeprefix("./").lstrip("/")


def parse(text: str) -> list[Entry]:
    """Return the top-level entries, each with children attached."""
    flat: list[Entry] = []
    section: str | None = None
    seen_bullet = False

    for raw in text.splitlines():
        if not raw.strip():
            continue

        if m := _SECTION.match(raw):
            # A heading before any bullet is the document title ("# Summary"),
            # not a section label. After that, headings group the chapters.
            if seen_bullet:
                section = m.group("name")
            continue

        if not (m := _LINK.match(raw)):
            continue

        bullet = m.group("bullet") is not None
        seen_bullet = seen_bullet or bullet
        level = len(m.group("indent").expandtabs(INDENT_WIDTH)) // INDENT_WIDTH if bullet else 0

        flat.append(
            Entry(
                title=m.group("title").strip(),
                src=_normalise(m.group("href")),
                level=level,
                section=section,
                numbered=bullet,
            )
        )

    return _nest(flat)


def _nest(flat: list[Entry]) -> list[Entry]:
    """Turn a flat list carrying `level` into a tree."""
    roots: list[Entry] = []
    stack: list[Entry] = []

    for e in flat:
        # A level deeper than the parent allows is clamped, so a typo in the
        # indentation degrades to a flat entry rather than vanishing.
        while stack and stack[-1].level >= e.level:
            stack.pop()
        if stack and e.numbered:
            stack[-1].children.append(e)
        else:
            e.level = 0
            roots.append(e)
        stack.append(e)

    return roots


def number_entries(roots: list[Entry]) -> None:
    """Assign '1', '1.1', '2' … in place. Numbering restarts per section."""

    def walk(entries: list[Entry], prefix: str) -> None:
        n = 0
        for e in entries:
            if e.numbered:
                n += 1
                e.number = f"{prefix}{n}"
            walk(e.children, f"{e.number}." if e.number else prefix)

    by_section: dict[str | None, list[Entry]] = {}
    for e in roots:
        by_section.setdefault(e.section, []).append(e)
    for entries in by_section.values():
        walk(entries, "")


def flatten(roots: list[Entry]) -> list[Entry]:
    """Depth-first list of every entry, in reading order."""
    out: list[Entry] = []

    def walk(entries: list[Entry]) -> None:
        for e in entries:
            out.append(e)
            walk(e.children)

    walk(roots)
    return out
