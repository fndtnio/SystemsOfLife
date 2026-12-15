"""SUMMARY.md is the build's only input for structure — a parsing bug silently
drops or misplaces a chapter, so it gets the most tests."""

from sol import summary


def parse(text):
    roots = summary.parse(text)
    summary.number_entries(roots)
    return roots


def test_prefix_chapter_is_not_numbered():
    roots = parse("# Summary\n\n[About](./about.md)\n\n- [Intro](./intro.md)\n")
    assert [e.title for e in roots] == ["About", "Intro"]
    assert roots[0].number == ""      # prefix chapters carry no number
    assert roots[1].number == "1"


def test_nesting_and_numbering():
    roots = parse(
        "# Summary\n"
        "- [Proteins](./protein.md)\n"
        "  - [RNA](./rna.md)\n"
        "  - [DNA](./dna.md)\n"
        "- [The Cell](./cell.md)\n"
        "  - [Nucleus](./nucleus.md)\n"
    )
    assert [e.title for e in roots] == ["Proteins", "The Cell"]
    assert [c.title for c in roots[0].children] == ["RNA", "DNA"]
    flat = summary.flatten(roots)
    assert [e.number for e in flat] == ["1", "1.1", "1.2", "2", "2.1"]


def test_sections_restart_numbering():
    roots = parse(
        "# Summary\n"
        "- [Intro](./intro.md)\n"
        "- [Cells](./cells.md)\n"
        "# Reference\n"
        "- [Strangschrift](./strang.md)\n"
    )
    assert [e.section for e in roots] == [None, None, "Reference"]
    assert [e.number for e in roots] == ["1", "2", "1"]


def test_first_heading_is_a_title_not_a_section():
    roots = parse("# Summary\n- [Intro](./intro.md)\n")
    assert roots[0].section is None


def test_draft_entry_has_no_source():
    roots = parse("# Summary\n- [Intro](./intro.md)\n- [Someday]()\n")
    assert roots[1].is_draft
    assert roots[1].src is None
    assert not roots[0].is_draft


def test_external_and_anchor_links_are_drafts_not_pages():
    roots = parse("# Summary\n- [Site](https://example.com)\n- [Anchor](#x)\n")
    assert all(e.is_draft for e in roots)


def test_paths_are_normalised():
    roots = parse("# Summary\n- [A](./a.md)\n- [B](b.md)\n- [C](/c.md)\n")
    assert [e.src for e in roots] == ["a.md", "b.md", "c.md"]


def test_deep_nesting_survives_a_skipped_level():
    # A typo that over-indents must not lose the chapter.
    roots = parse("# Summary\n- [A](./a.md)\n      - [B](./b.md)\n")
    assert summary.flatten(roots)[1].title == "B"


def test_tabs_indent_like_spaces():
    roots = parse("# Summary\n- [A](./a.md)\n\t- [B](./b.md)\n")
    assert [c.title for c in roots[0].children] == ["B"]


def test_prose_between_entries_is_ignored():
    roots = parse("# Summary\n\nSome note to self.\n\n- [A](./a.md)\n")
    assert [e.title for e in roots] == ["A"]
