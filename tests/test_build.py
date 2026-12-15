"""End-to-end: a small book is built in a temp dir and inspected.

The cases that matter are the ones mdBook got wrong for us — clean URLs and
case-exact asset references — plus the ones where a regression would be
invisible until deploy.
"""

import json
import shutil
from pathlib import Path

import pytest

from sol import check, render
from sol.site import build

PROJECT = Path(__file__).resolve().parent.parent


@pytest.fixture
def book(tmp_path, monkeypatch):
    """A miniature project: real templates and CSS, toy content."""
    monkeypatch.delenv("SOL_ANALYTICS_ID", raising=False)
    for name in ("templates", "static"):
        shutil.copytree(PROJECT / name, tmp_path / name)

    src = tmp_path / "src"
    (src / "diagrams").mkdir(parents=True)
    (src / "images").mkdir()

    (tmp_path / "site.toml").write_text(
        '[site]\ntitle = "Test Book"\nauthor = "A N Author"\nanalytics_id = "G-TESTID"\n'
    )
    (src / "SUMMARY.md").write_text(
        "# Summary\n\n"
        "[About](./about.md)\n\n"
        "- [Intro](./intro.md)\n"
        "  - [Deeper](./deeper.md)\n"
        "- [Unwritten]()\n"
        "# Reference\n"
        "- [Spec](./spec.md)\n"
    )
    (src / "about.md").write_text("# About\n\nAbout this book.\n")
    (src / "intro.md").write_text(
        "# Intro\n\nSee [Deeper](./deeper.md) and [the spec](./spec.md).\n\n"
        ":::figure demo.html\nA caption with *emphasis*.\n:::\n\n"
        "## A heading\n\nSome text.\n"
    )
    (src / "deeper.md").write_text("# Deeper\n\nLink back to [Intro](./intro.md).\n")
    (src / "spec.md").write_text("---\ntitle: The Real Title\nlayout: wide\n---\n\n# Spec\n\nBody.\n")
    (src / "diagrams" / "demo.html").write_text("<!DOCTYPE html><title>demo</title>")
    return tmp_path


def test_builds_clean_urls_not_html_files(book):
    build(book, verbose=False)
    dist = book / "dist"
    assert (dist / "intro" / "index.html").exists()
    assert not (dist / "intro.html").exists()


def test_front_page_is_the_first_chapter(book):
    build(book, verbose=False)
    assert "About this book." in (book / "dist" / "index.html").read_text()


def test_internal_md_links_become_directory_urls(book):
    build(book, verbose=False)
    html = (book / "dist" / "intro" / "index.html").read_text()
    assert 'href="../deeper/"' in html
    assert ".md" not in html.split("<article")[1].split("</article>")[0]


def test_front_matter_overrides_title_and_layout(book):
    build(book, verbose=False)
    html = (book / "dist" / "spec" / "index.html").read_text()
    assert "<title>The Real Title" in html
    assert "page--wide" in html


def test_analytics_tag_on_every_page(book):
    build(book, verbose=False)
    for slug in ("about", "intro", "deeper", "spec"):
        html = (book / "dist" / slug / "index.html").read_text()
        assert "G-TESTID" in html, f"{slug} is missing the analytics tag"
    assert "G-TESTID" in (book / "dist" / "index.html").read_text()


def test_analytics_omitted_when_unset(book):
    (book / "site.toml").write_text('[site]\ntitle = "No Tag"\n')
    build(book, verbose=False)
    assert "googletagmanager" not in (book / "dist" / "intro" / "index.html").read_text()


def test_analytics_enabled_from_environment(book, monkeypatch):
    (book / "site.toml").write_text('[site]\ntitle = "No Tag"\n')
    monkeypatch.setenv("SOL_ANALYTICS_ID", "G-FROMENV")
    build(book, verbose=False)
    assert "G-FROMENV" in (book / "dist" / "intro" / "index.html").read_text()


def test_draft_entry_is_listed_but_not_built(book):
    result = build(book, verbose=False)
    assert result.drafts == ["Unwritten"]
    assert not (book / "dist" / "unwritten").exists()
    assert "Unwritten" in (book / "dist" / "intro" / "index.html").read_text()


def test_directive_becomes_a_figure(book):
    build(book, verbose=False)
    html = (book / "dist" / "intro" / "index.html").read_text()
    assert 'class="diagram diagram--figure"' in html
    assert 'src="../diagrams/demo.html"' in html
    assert "<em>emphasis</em>" in html  # caption markdown was rendered


def test_assets_are_copied(book):
    build(book, verbose=False)
    assert (book / "dist" / "diagrams" / "demo.html").exists()
    assert (book / "dist" / "assets" / "style.css").exists()


def test_search_index_covers_every_page(book):
    build(book, verbose=False)
    docs = json.loads((book / "dist" / "search-index.json").read_text())["docs"]
    assert {d["slug"] for d in docs} == {"about", "intro", "deeper", "spec"}
    intro = next(d for d in docs if d["slug"] == "intro")
    assert "Some text." in intro["text"]
    assert "<" not in intro["text"]  # tags stripped
    assert next(d for d in docs if d["slug"] == "spec")["section"] == "Reference"


def test_clean_build_has_no_broken_references(book):
    result = build(book, verbose=False)
    assert result.problems == [], result.problems
    assert result.ok


def test_prev_next_chain(book):
    build(book, verbose=False)
    intro = (book / "dist" / "intro" / "index.html").read_text()
    assert 'rel="prev"' in intro and 'rel="next"' in intro
    about = (book / "dist" / "about" / "index.html").read_text()
    assert 'rel="prev"' not in about  # first chapter


def test_missing_chapter_file_fails_loudly(book):
    (book / "src" / "deeper.md").unlink()
    with pytest.raises(FileNotFoundError, match="deeper.md"):
        build(book, verbose=False)


def test_missing_summary_fails_loudly(book):
    (book / "src" / "SUMMARY.md").unlink()
    with pytest.raises(FileNotFoundError, match="SUMMARY"):
        build(book, verbose=False)


def test_rebuild_removes_deleted_pages(book):
    build(book, verbose=False)
    assert (book / "dist" / "spec").exists()
    (book / "src" / "SUMMARY.md").write_text("# Summary\n\n- [Intro](./intro.md)\n")
    (book / "src" / "intro.md").write_text("# Intro\n\nNo links now.\n")
    build(book, verbose=False)
    assert not (book / "dist" / "spec").exists(), "stale page survived a rebuild"


# --- the case-sensitivity trap --------------------------------------------

def test_wrong_case_asset_is_reported(book):
    """Passes on a case-insensitive laptop, 404s on S3. Must be caught here."""
    (book / "src" / "intro.md").write_text("# Intro\n\n:::figure Demo.html\n")
    result = build(book, verbose=False)
    assert any("Demo.html" in p for p in result.problems), result.problems
    assert not result.ok


def test_missing_asset_is_reported(book):
    (book / "src" / "intro.md").write_text("# Intro\n\n:::figure nope.html\n")
    result = build(book, verbose=False)
    assert any("nope.html" in p for p in result.problems)


def test_player_query_file_is_checked(book):
    """A scene referenced only in a query string still has to exist."""
    (book / "src" / "diagrams" / "schauplatz").mkdir()
    (book / "src" / "diagrams" / "schauplatz" / "index.html").write_text("<title>s</title>")
    (book / "src" / "intro.md").write_text("# Intro\n\n:::scene ghost.scene\n")
    result = build(book, verbose=False)
    assert any("ghost.scene" in p for p in result.problems), result.problems


def test_check_accepts_exact_case(tmp_path):
    (tmp_path / "Dir").mkdir()
    (tmp_path / "Dir" / "File.html").write_text("x")
    (tmp_path / "page.html").write_text('<a href="Dir/File.html">ok</a>')
    assert check.check(tmp_path) == []


def test_check_rejects_wrong_case(tmp_path):
    (tmp_path / "Dir").mkdir()
    (tmp_path / "Dir" / "File.html").write_text("x")
    (tmp_path / "page.html").write_text('<a href="dir/file.html">bad</a>')
    assert len(check.check(tmp_path)) == 1


def test_check_ignores_external_links(tmp_path):
    (tmp_path / "page.html").write_text(
        '<a href="https://example.com/x">a</a><a href="#top">b</a><a href="mailto:a@b.c">c</a>'
    )
    assert check.check(tmp_path) == []


# --- slugs -----------------------------------------------------------------

@pytest.mark.parametrize(
    "src_name,expected",
    [("RNA.md", "rna"), ("cell_lifecycle.md", "cell_lifecycle"),
     ("A Long Name.md", "a-long-name"), ("nested/deep.md", "deep")],
)
def test_slugs(src_name, expected):
    assert render.slug_for(src_name) == expected
