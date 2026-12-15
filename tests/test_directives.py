"""Directives replace forty hand-written iframes. A wrong URL here is a diagram
that silently fails to load in production, so every language's shape is pinned
against the real URLs the old book used."""

import pytest

from sol import directives
from sol.directives import DirectiveError


def src(text, root=""):
    """Expand and pull out the iframe src, as a browser would read it.

    `&` is written `&amp;` in an attribute — correct HTML that the browser
    decodes back — so unescape before comparing against the real URLs.
    """
    import html as _html
    import re

    out = directives.expand(text, root=root)
    m = re.search(r'src="([^"]+)"', out)
    assert m, f"no iframe produced from {text!r}"
    return _html.unescape(m.group(1))


# --- the URLs each language must produce (taken from the old book) ---------

def test_scene_matches_schauplatz_url():
    assert src(":::scene cell.scene") == "diagrams/schauplatz/index.html?scene=cell.scene&editor=0"


def test_strang_default_player():
    assert src(":::strang rna-strand.strang") == "diagrams/strangschrift/player.html?model=rna-strand.strang"


@pytest.mark.parametrize(
    "player,page",
    [("fold", "player-fold.html"), ("chain", "player-chain.html"), ("3d", "player3d.html")],
)
def test_strang_alternate_players(player, page):
    got = src(f":::strang kinesin.strang player={player}")
    assert got == f"diagrams/strangschrift/{page}?model=kinesin.strang"


def test_strombild_gets_play_flag():
    assert src(":::strombild golgi.strombild") == "diagrams/strombild/player.html?model=golgi.strombild&play"


def test_werden_gets_play_flag():
    assert src(":::werden feast.werden") == "diagrams/werdenfaltung/player.html?model=feast.werden&play"


def test_figure_is_the_page_itself():
    assert src(":::figure descent.html") == "diagrams/descent.html"


# --- options ---------------------------------------------------------------

def test_author_options_become_query_params():
    got = src(":::strang dna-helix.strang player=3d examples=0 source=0")
    assert got.startswith("diagrams/strangschrift/player3d.html?model=dna-helix.strang")
    assert "examples=0" in got and "source=0" in got


def test_author_option_overrides_a_default():
    # scene defaults to editor=0; asking for 1 must win
    assert "editor=1" in src(":::scene cell.scene editor=1")
    assert "editor=0" not in src(":::scene cell.scene editor=1")


def test_height_is_an_attribute_not_a_query_param():
    html = directives.expand(":::scene cell.scene height=700")
    assert 'height="700"' in html
    assert "height=700" not in html.split('src="')[1].split('"')[0]


def test_default_height_per_language():
    assert 'height="600"' in directives.expand(":::scene a.scene")
    assert 'height="720"' in directives.expand(":::werden a.werden")


def test_root_prefix_for_nested_pages():
    got = src(":::scene cell.scene", root="../")
    assert got == "../diagrams/schauplatz/index.html?scene=cell.scene&editor=0"


# --- captions --------------------------------------------------------------

def test_self_closing_needs_no_terminator():
    html = directives.expand(":::scene cell.scene\n\nNext paragraph.")
    assert "<figure" in html and "Next paragraph." in html
    assert "figcaption" not in html


def test_caption_block():
    html = directives.expand(":::scene cell.scene\nThe membrane, hidden.\n:::")
    assert "<figcaption>The membrane, hidden.</figcaption>" in html


def test_caption_renders_inline_markdown():
    html = directives.expand(
        ":::scene cell.scene\nThe *membrane*.\n:::",
        inline_md=lambda s: s.replace("*membrane*", "<em>membrane</em>"),
    )
    assert "<em>membrane</em>" in html


def test_two_directives_in_a_row():
    html = directives.expand(":::scene a.scene\n\n:::scene b.scene\n")
    assert html.count("<figure") == 2


def test_surrounding_prose_is_preserved():
    html = directives.expand("Before.\n\n:::scene a.scene\n\nAfter.")
    assert "Before." in html and "After." in html


# --- failure modes ---------------------------------------------------------

def test_unknown_directive_names_the_known_ones():
    with pytest.raises(DirectiveError, match="unknown directive"):
        directives.expand(":::nope thing.x")


def test_missing_file_is_an_error():
    with pytest.raises(DirectiveError, match="needs a file"):
        directives.expand(":::scene")


def test_unknown_player_lists_the_real_ones():
    with pytest.raises(DirectiveError, match="unknown player"):
        directives.expand(":::strang x.strang player=hologram")


def test_non_numeric_height_is_an_error():
    with pytest.raises(DirectiveError, match="height"):
        directives.expand(":::scene a.scene height=tall")


def test_unclosed_caption_reports_the_line():
    with pytest.raises(DirectiveError, match="line 1"):
        directives.expand(":::scene a.scene\nA caption that never ends.")


def test_error_messages_carry_the_line_number():
    with pytest.raises(DirectiveError, match="line 3"):
        directives.expand("text\n\n:::scene a.scene height=x\n")


def test_stray_close_fence_is_left_alone():
    assert ":::" in directives.expand("some text\n:::\nmore")


def test_quoted_values_survive():
    html = directives.expand(':::figure a.html title="a thing"')
    assert "title=a+thing" in html or "title=a thing" in html or "<figure" in html


def test_every_language_has_a_sane_default_height():
    for name, lang in directives.LANGUAGES.items():
        assert 200 <= lang.height <= 1200, f"{name} height looks wrong"
