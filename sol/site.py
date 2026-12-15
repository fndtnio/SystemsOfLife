"""Build the whole site: SUMMARY.md + Markdown + assets -> dist/.

Output shape (clean URLs, no server rewrite rules needed beyond serving a
directory's index.html):

    dist/
      index.html            the first chapter, doubling as the front page
      intro/index.html      -> /intro/
      rna/index.html        -> /rna/
      diagrams/...          vendored players and hand-written pages
      images/...
      assets/style.css
      search-index.json
"""

from __future__ import annotations

import json
import os
import shutil
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from . import check, render, summary

ASSET_DIRS = ("diagrams", "images")


@dataclass
class Config:
    title: str = "Untitled"
    author: str = ""
    description: str = ""
    analytics_id: str = ""  # Google Analytics measurement id, e.g. G-XXXXXXX
    src: str = "src"
    dist: str = "dist"
    static: str = "static"
    templates: str = "templates"
    extra: dict = field(default_factory=dict)

    @classmethod
    def load(cls, path: Path) -> "Config":
        raw = tomllib.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        site = dict(raw.get("site", {}))
        # release builds supply the id from outside, so it never lives in the repo
        if env_id := os.environ.get("SOL_ANALYTICS_ID"):
            site["analytics_id"] = env_id
        known = {f for f in cls.__dataclass_fields__ if f != "extra"}
        return cls(**{k: v for k, v in site.items() if k in known},
                   extra={k: v for k, v in site.items() if k not in known})


@dataclass
class BuildResult:
    pages: list[render.Page]
    problems: list[str]
    drafts: list[str]

    @property
    def ok(self) -> bool:
        return not self.problems


def build(root: Path, *, verbose: bool = True) -> BuildResult:
    cfg = Config.load(root / "site.toml")
    src = root / cfg.src
    dist = root / cfg.dist

    summary_path = src / "SUMMARY.md"
    if not summary_path.exists():
        raise FileNotFoundError(f"no {summary_path} — the table of contents is the build's input")

    roots = summary.parse(summary_path.read_text(encoding="utf-8"))
    summary.number_entries(roots)
    entries = summary.flatten(roots)

    # slugs first: pages link to each other, so every target must be known
    # before any page is rendered
    for e in entries:
        if e.src:
            e.slug = render.slug_for(e.src)
    known = {e.slug for e in entries if e.src}

    missing = [e.src for e in entries if e.src and not (src / e.src).exists()]
    if missing:
        raise FileNotFoundError("listed in SUMMARY.md but not on disk: " + ", ".join(missing))

    if dist.exists():
        shutil.rmtree(dist)
    dist.mkdir(parents=True)

    md = render.make_parser()
    env = Environment(
        loader=FileSystemLoader(root / cfg.templates),
        autoescape=False,  # page HTML is already rendered and trusted
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    template = env.get_template("page.html")

    # Group the nav by section here rather than with Jinja's `groupby`, which
    # sorts — and sorting raises as soon as two entries share a `None` section.
    nav_groups: list[tuple[str | None, list[summary.Entry]]] = []
    for e in roots:
        if nav_groups and nav_groups[-1][0] == e.section:
            nav_groups[-1][1].append(e)
        else:
            nav_groups.append((e.section, [e]))

    built: list[render.Page] = []
    generated: list[Path] = []
    live = [e for e in entries if e.src]

    for i, entry in enumerate(live):
        text = (src / entry.src).read_text(encoding="utf-8")
        page = render.render_page(md, text, entry.slug, entry.title, known, root="../")
        built.append(page)

        html = template.render(
            site=cfg,
            page=page,
            entry=entry,
            nav=nav_groups,
            prev=live[i - 1] if i else None,
            next=live[i + 1] if i + 1 < len(live) else None,
            root="../",
        )
        out = dist / entry.slug / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8")
        generated.append(out)

    # the front page is the first chapter, rendered again at depth 0
    if live:
        first, page = live[0], built[0]
        home = render.render_page(
            md, (src / first.src).read_text(encoding="utf-8"),
            first.slug, first.title, known, root="",
        )
        generated.append(dist / "index.html")
        (dist / "index.html").write_text(
            template.render(site=cfg, page=home, entry=first, nav=nav_groups,
                            prev=None, next=live[1] if len(live) > 1 else None, root=""),
            encoding="utf-8",
        )

    _copy_assets(root, src, dist, cfg)
    _write_search_index(dist, live, built)

    problems = check.check(dist, generated)
    drafts = [e.title for e in entries if e.is_draft]

    if verbose:
        print(f"built {len(built)} pages -> {dist.relative_to(root) if dist.is_relative_to(root) else dist}")
        if drafts:
            print(f"  {len(drafts)} draft entr{'y' if len(drafts) == 1 else 'ies'} listed but not built: "
                  + ", ".join(drafts))
        if problems:
            print(f"  {len(problems)} broken reference(s):")
            for p in problems:
                print(f"    {p}")
        else:
            print("  all local references resolve (case-exact)")

    return BuildResult(pages=built, problems=problems, drafts=drafts)


def _copy_assets(root: Path, src: Path, dist: Path, cfg: Config) -> None:
    for name in ASSET_DIRS:
        d = src / name
        if d.is_dir():
            shutil.copytree(d, dist / name, dirs_exist_ok=True)

    static = root / cfg.static
    if static.is_dir():
        for item in static.iterdir():
            # files at the top of static/ land at the site root (favicon,
            # mini-coi.js, robots.txt); directories keep their name
            target = dist / item.name
            if item.is_dir():
                shutil.copytree(item, target, dirs_exist_ok=True)
            else:
                shutil.copy2(item, target)


def _write_search_index(dist: Path, entries, pages) -> None:
    """A flat JSON blob: enough for a client-side index, cheap to regenerate."""
    docs = [
        {
            "slug": e.slug,
            "url": f"/{e.slug}/",
            "title": p.title,
            "section": e.section or "",
            "text": p.text,
        }
        for e, p in zip(entries, pages)
    ]
    (dist / "search-index.json").write_text(
        json.dumps({"docs": docs}, ensure_ascii=False), encoding="utf-8"
    )
