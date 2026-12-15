"""Markdown to HTML, plus the rewriting that gives us clean URLs.

Two things happen here that mdBook made us undo afterwards:

  * `[RNA](./rna.md)` becomes `../rna/`, not `rna.html`. No post-processing
    step, no CloudFront rewrite to keep in sync — the links are just right.
  * `:::` directives become diagram markup before Markdown ever sees them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from markdown_it import MarkdownIt
from mdit_py_plugins.anchors import anchors_plugin
from mdit_py_plugins.deflist import deflist_plugin
from mdit_py_plugins.footnote import footnote_plugin

from . import directives

_FRONT = re.compile(r"\A---\s*\n(?P<body>.*?)\n---\s*\n", re.DOTALL)
_MD_LINK = re.compile(r'(?P<attr>href=")(?P<href>[^"]+)(?P<tail>")')
_TAG = re.compile(r"<[^>]+>")


@dataclass
class Page:
    slug: str
    title: str
    html: str
    meta: dict[str, str] = field(default_factory=dict)
    headings: list[tuple[int, str, str]] = field(default_factory=list)  # (level, id, text)

    @property
    def text(self) -> str:
        """Rendered HTML with tags removed — for the search index."""
        return " ".join(_TAG.sub(" ", self.html).split())


def make_parser() -> MarkdownIt:
    md = (
        MarkdownIt("commonmark", {"typographer": True, "html": True})
        .enable(["table", "strikethrough", "replacements", "smartquotes"])
        .use(footnote_plugin)
        .use(deflist_plugin)
        .use(anchors_plugin, min_level=2, max_level=4, permalink=True, permalinkSymbol="#")
    )
    return md


def split_front_matter(text: str) -> tuple[dict[str, str], str]:
    """Pull an optional `--- key: value ---` header off the top of a file."""
    m = _FRONT.match(text)
    if not m:
        return {}, text
    meta: dict[str, str] = {}
    for line in m.group("body").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip()] = value.strip().strip("\"'")
    return meta, text[m.end():]


def rewrite_links(html: str, root: str, known: set[str]) -> str:
    """`./rna.md#x` -> `../rna/#x`. Leaves external and in-page links alone."""

    def fix(m: re.Match[str]) -> str:
        href = m.group("href")
        if "://" in href or href.startswith(("#", "mailto:", "/")):
            return m.group(0)
        path, sep, frag = href.partition("#")
        if not path.endswith(".md"):
            return m.group(0)
        slug = slug_for(path)
        # An unknown target is left visible rather than silently linked into
        # nowhere; the build's link check reports it.
        target = f"{root}{slug}/" if slug in known else href
        return f"{m.group('attr')}{target}{sep}{frag}{m.group('tail')}"

    return _MD_LINK.sub(fix, html)


def slug_for(src: str) -> str:
    """'RNA.md' -> 'rna'. Flat, lowercase, so every page sits one level deep."""
    name = src.rsplit("/", 1)[-1].removesuffix(".md")
    return re.sub(r"[^a-z0-9._-]+", "-", name.lower()).strip("-")


def collect_headings(md: MarkdownIt, tokens) -> list[tuple[int, str, str]]:
    out: list[tuple[int, str, str]] = []
    for i, tok in enumerate(tokens):
        if tok.type != "heading_open":
            continue
        level = int(tok.tag[1])
        anchor = tok.attrGet("id") or ""
        text = tokens[i + 1].content if i + 1 < len(tokens) else ""
        if anchor:
            out.append((level, anchor, text))
    return out


def render_page(
    md: MarkdownIt,
    source: str,
    slug: str,
    fallback_title: str,
    known_slugs: set[str],
    root: str = "../",
) -> Page:
    meta, body = split_front_matter(source)
    body = directives.expand(body, root=root, inline_md=lambda s: md.renderInline(s))

    tokens = md.parse(body)
    html = md.renderer.render(tokens, md.options, {})
    html = rewrite_links(html, root, known_slugs)

    title = meta.get("title") or _first_h1(tokens) or fallback_title
    return Page(slug=slug, title=title, html=html, meta=meta, headings=collect_headings(md, tokens))


def _first_h1(tokens) -> str | None:
    for i, tok in enumerate(tokens):
        if tok.type == "heading_open" and tok.tag == "h1":
            return tokens[i + 1].content if i + 1 < len(tokens) else None
    return None
