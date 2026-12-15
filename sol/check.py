"""Verify every local reference in the built site resolves, case-exactly.

macOS filesystems are case-insensitive; S3 is not. `diagrams/Schauplatz/...`
happily serves from a laptop and 404s in production, sometimes surfacing as a
cryptic COEP error rather than a missing file. So each path segment is checked
against the real directory listing rather than trusting `Path.exists()`.

Two subtleties worth knowing:

  * A file named in a query string (`index.html?scene=cell.scene`) is fetched
    by the *player*, so it resolves against the player's directory — not the
    chapter that embeds it.
  * Only pages this build generated are inspected. Vendored language players
    carry their own demo links, which are the language repo's business and
    would otherwise drown the real findings.
"""

from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import unquote, urlparse

from .directives import DIAGRAM_DIR, asset_dirs

_REF = re.compile(r'(?:href|src)="([^"]+)"')
_QUERY_FILE = re.compile(r"(?:scene|model|src)=([^&\s]+)")

SKIP_PREFIXES = ("http://", "https://", "//", "#", "mailto:", "data:", "javascript:", "blob:")


def _exists_exact(root: Path, rel: str) -> bool:
    """True only if every segment matches the on-disk name exactly."""
    here = root
    for part in rel.split("/"):
        if not part or part == ".":
            continue
        if part == "..":
            here = here.parent
            continue
        try:
            names = {p.name for p in here.iterdir()}
        except (NotADirectoryError, FileNotFoundError, PermissionError):
            return False
        if part not in names:
            return False
        here = here / part
    return here.exists()


def _resolve(base: Path, dist: Path, ref_path: str) -> tuple[Path, str]:
    """Pick the directory a reference is relative to, and the path to probe."""
    if ref_path.startswith("/"):
        return dist, ref_path.lstrip("/")
    return base, ref_path


def _assets_for(ref_path: str) -> str:
    """The assets subdirectory for whichever player this path names."""
    rel = ref_path.split(f"{DIAGRAM_DIR}/", 1)[-1].lstrip("./")
    return asset_dirs().get(rel, "")


def _check_one(page: Path, base: Path, dist: Path, html: str) -> list[str]:
    problems: list[str] = []
    where = page.relative_to(dist)

    for ref in sorted(set(_REF.findall(html))):
        if ref.startswith(SKIP_PREFIXES) or not ref.strip():
            continue
        parsed = urlparse(ref)
        path = unquote(parsed.path)

        if path:
            root, rel = _resolve(base, dist, path)
            probe = rel + "index.html" if rel.endswith("/") else rel
            if not _exists_exact(root, probe):
                problems.append(f"{where}: {ref}  ->  missing or wrong case")
                continue  # no point checking its query against a page that isn't there

        # Files named in the query belong to the referenced page, not this one.
        if parsed.query:
            player_root, player_rel = _resolve(base, dist, path) if path else (base, "")
            player_dir = (player_root / player_rel).parent if player_rel else base
            # A bare model name may resolve inside the player's assets dir
            # (examples/), while an explicit path passes straight through.
            sub = _assets_for(path)
            for name in _QUERY_FILE.findall(parsed.query):
                name = unquote(name)
                if name.startswith(SKIP_PREFIXES) or not name or "=" in name:
                    continue
                tries = [name] if "/" in name else [f"{sub}/{name}" if sub else name, name]
                if not any(_exists_exact(player_dir, t) for t in tries):
                    problems.append(f"{where}: {ref}  ->  '{name}' missing or wrong case")

    return problems


def check(dist: Path, pages: list[Path] | None = None) -> list[str]:
    """Return human-readable problems; empty means the site is sound.

    `pages` limits the inspection to files this build generated. Passing None
    checks every .html under dist, which is useful in tests but noisy against
    vendored players.
    """
    dist = dist.resolve()
    targets = sorted(pages) if pages is not None else sorted(dist.rglob("*.html"))

    problems: list[str] = []
    for page in targets:
        if not page.is_file():
            continue
        try:
            html = page.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        problems.extend(_check_one(page, page.parent, dist, html))

    return problems
