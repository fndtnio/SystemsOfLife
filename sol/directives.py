"""Turn `:::` directives into diagram markup.

The book is mostly embedded players for the project's own little languages, and
writing those by hand means six lines of raw `<iframe>` in the middle of the
prose, repeated forty-odd times, each with its own chance of a wrong path or a
forgotten flag. A directive puts that knowledge in one place:

    :::scene cell.scene                      <- Schauplatz
    :::strang kinesin.strang player=chain    <- Strangschrift, chain player
    :::strombild golgi.strombild             <- Strombild
    :::werden feast.werden                   <- Werdenfaltung
    :::figure descent.html height=640        <- a stand-alone page

Any `key=value` not understood here is passed through as a query parameter, so
a player gaining a new flag needs no change to this file. A caption is optional
and is written between the opener and a closing `:::`:

    :::scene cell.scene
    The same cell, with the membrane hidden.
    :::

Adding a language means adding one entry to LANGUAGES.
"""

from __future__ import annotations

import html
import re
import shlex
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Language:
    page: str | None  # player page, relative to the diagrams dir; None = the file IS the page
    param: str | None = None  # query parameter naming the model/scene file
    height: int = 600
    query: dict[str, str | None] = field(default_factory=dict)  # None value = bare flag
    players: dict[str, str] = field(default_factory=dict)  # player= alias -> page
    # Subdirectory a bare model name resolves inside, per the player's own
    # rule ("examples/ folder; explicit paths pass through"). Empty means the
    # file sits beside the player.
    assets: str = ""


LANGUAGES: dict[str, Language] = {
    "scene": Language(
        page="schauplatz/index.html",
        param="scene",
        height=600,
        query={"editor": "0"},
    ),
    "strang": Language(
        page="strangschrift/player.html",
        param="model",
        height=520,
        assets="examples",
        players={
            "fold": "strangschrift/player-fold.html",
            "chain": "strangschrift/player-chain.html",
            "3d": "strangschrift/player3d.html",
        },
    ),
    "strombild": Language(
        page="strombild/player.html",
        param="model",
        height=560,
        assets="examples",
        query={"play": None},
    ),
    "werden": Language(
        page="werdenfaltung/player.html",
        param="model",
        height=720,
        query={"play": None},
    ),
    # A stand-alone diagram page: the argument is the page itself.
    "figure": Language(page=None, height=620),
}

DIAGRAM_DIR = "diagrams"

_OPEN = re.compile(r"^:::(?P<name>[a-z][a-z0-9_-]*)\s*(?P<rest>.*?)\s*$")
_CLOSE = re.compile(r"^:::\s*$")


class DirectiveError(ValueError):
    """A directive that cannot be rendered — reported with its source line."""


def build_src(name: str, arg: str, opts: dict[str, str], root: str = "") -> str:
    """Compose the iframe URL for one directive."""
    lang = LANGUAGES[name]
    opts = dict(opts)
    opts.pop("height", None)

    player = opts.pop("player", None)
    if player is not None and player not in lang.players:
        known = ", ".join(sorted(lang.players)) or "none"
        raise DirectiveError(f"{name}: unknown player {player!r} (known: {known})")

    if lang.page is None:
        page = arg  # the argument is the page
        params: list[str] = []
    else:
        page = lang.players[player] if player else lang.page
        params = []
        if lang.param and arg:
            params.append(f"{lang.param}={arg}")

    # defaults first, then anything the author wrote (author wins)
    merged: dict[str, str | None] = dict(lang.query)
    merged.update(opts)
    for key, value in merged.items():
        params.append(key if value is None else f"{key}={value}")

    url = f"{root}{DIAGRAM_DIR}/{page}"
    return url + ("?" + "&".join(params) if params else "")


def render(name: str, arg: str, opts: dict[str, str], caption_html: str = "", root: str = "") -> str:
    """Render one directive to a <figure> block."""
    if name not in LANGUAGES:
        known = ", ".join(sorted(LANGUAGES))
        raise DirectiveError(f"unknown directive {name!r} (known: {known})")
    if not arg:
        raise DirectiveError(f"{name}: needs a file, e.g. ':::{name} example.html'")

    height = opts.get("height", str(LANGUAGES[name].height))
    if not str(height).isdigit():
        raise DirectiveError(f"{name}: height must be a whole number, got {height!r}")

    src = build_src(name, arg, opts, root)
    title = html.escape(f"{name}: {arg}", quote=True)
    caption = f"\n  <figcaption>{caption_html}</figcaption>" if caption_html else ""
    return (
        f'<figure class="diagram diagram--{name}">\n'
        f'  <iframe src="{html.escape(src, quote=True)}" height="{height}" '
        f'loading="lazy" title="{title}"></iframe>{caption}\n'
        f"</figure>"
    )


def _parse_opts(rest: str) -> tuple[str, dict[str, str]]:
    """'cell.scene height=700 editor=1' -> ('cell.scene', {...})"""
    try:
        words = shlex.split(rest)
    except ValueError as exc:  # unbalanced quotes
        raise DirectiveError(f"could not read options: {exc}") from None

    arg = ""
    opts: dict[str, str] = {}
    for word in words:
        if "=" in word:
            key, _, value = word.partition("=")
            opts[key.strip()] = value.strip()
        elif not arg:
            arg = word
        else:
            raise DirectiveError(f"unexpected extra value {word!r}")
    return arg, opts


def expand(text: str, root: str = "", inline_md=None) -> str:
    """Replace every directive in `text` with its HTML.

    Runs before Markdown rendering; the emitted HTML is surrounded by blank
    lines so the Markdown parser treats it as a block and passes it through.
    `inline_md`, if given, renders a caption's Markdown (for *emphasis* etc).
    """
    lines = text.splitlines()
    out: list[str] = []
    i = 0

    while i < len(lines):
        m = _OPEN.match(lines[i])
        # a lone "):::" close with no opener is left alone rather than eaten
        if not m or not m.group("name"):
            out.append(lines[i])
            i += 1
            continue

        name, rest = m.group("name"), m.group("rest")
        lineno = i + 1
        try:
            arg, opts = _parse_opts(rest)
        except DirectiveError as exc:
            raise DirectiveError(f"line {lineno}: {exc}") from None

        # A caption is the run of lines immediately after the opener, ending at
        # a lone ":::". A blank line (or another opener) means self-closing.
        caption_lines: list[str] = []
        j = i + 1
        if j < len(lines) and lines[j].strip() and not _OPEN.match(lines[j]):
            while j < len(lines) and not _CLOSE.match(lines[j]):
                caption_lines.append(lines[j])
                j += 1
            if j >= len(lines):
                raise DirectiveError(f"line {lineno}: ':::{name}' caption is never closed with ':::'")
            j += 1  # consume the closing :::
        elif j < len(lines) and _CLOSE.match(lines[j]):
            j += 1  # an empty block, written out in full

        caption = " ".join(l.strip() for l in caption_lines).strip()
        caption_html = inline_md(caption) if (caption and inline_md) else html.escape(caption)

        try:
            block = render(name, arg, opts, caption_html, root)
        except DirectiveError as exc:
            raise DirectiveError(f"line {lineno}: {exc}") from None

        out.extend(["", block, ""])
        i = j

    return "\n".join(out)


def asset_dirs() -> dict[str, str]:
    """Every player page -> the subdirectory its bare model names live in.

    The link checker uses this so it can tell a genuinely missing model from
    one that simply lives in examples/.
    """
    out: dict[str, str] = {}
    for lang in LANGUAGES.values():
        for page in filter(None, [lang.page, *lang.players.values()]):
            out[page] = lang.assets
    return out
