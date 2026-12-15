# System of Life

The book, and the small static site generator that builds it.

Markdown in `src/`, a table of contents in `src/SUMMARY.md`, interactive
diagrams written in the project's own languages. `./build.py` turns that into
a static `dist/` ready to sync to S3.

---

## Quick start

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./sync-languages.sh          # vendor the diagram languages from GitHub
.venv/bin/python build.py --serve
```

Then open <http://127.0.0.1:3000>. Saving any file under `src/`, `templates/`
or `static/` rebuilds and reloads the browser.

---

## Why a bespoke generator

The book outgrew mdBook in three specific ways, and each is a few lines here:

| Problem | How it is handled |
|---|---|
| Links came out as `chapter.html`; clean URLs needed a post-processing pass and a CloudFront rewrite | Pages are written as `chapter/index.html`, so `/chapter/` is the real path. No fixups. |
| Forty diagrams embedded as six lines of hand-written `<iframe>` | One-line `:::` directives — see below |
| A fixed-width theme fighting wide, dark diagrams | A breakout grid: prose at a readable measure, figures step out wider |

## Writing

Ordinary Markdown, plus two things.

**Diagram directives.** Instead of an `<iframe>`:

```
:::scene cell.scene                       Schauplatz
:::strang kinesin.strang player=chain     Strangschrift (fold / chain / 3d)
:::strombild golgi.strombild              Strombild
:::werden feast.werden                    Werdenfaltung
:::figure descent.html height=640         a stand-alone diagram page
```

Each knows its own player, default height and default flags. Any other
`key=value` is passed through as a query parameter, so a player gaining a flag
needs no change here. A caption is optional:

```
:::scene cell.scene
The same cell, with the membrane *hidden*.
:::
```

> ### ⚠️ Adding a language or player? Two files.
> A new language is one entry in `LANGUAGES` in `sol/directives.py`. A new
> player file, runtime `.js`, or example model must **also** be added to that
> language's `*_FILES` array in `sync-languages.sh`, or it will not be
> vendored and the embed will 404. The build's link check catches this before
> you can deploy.

**Front matter**, optional, at the top of a file:

```markdown
---
title: A title that differs from the H1
layout: wide
---
```

## Table of contents

`src/SUMMARY.md` drives everything — order, nesting, numbering, and which
files get built at all.

```markdown
# Summary

[About](./about.md)          <- prefix chapter: built, not numbered

- [Proteins](./protein.md)   <- 1
  - [RNA](./rna.md)          <- 1.1
- [The Cell](./cell.md)      <- 2

# Reference                  <- a section; numbering restarts

- [Strangschrift](./diagrams/strangschrift/strangschrift.md)
- [Someday]()                <- no link: listed as a draft, not built
```

A file not listed here is not built, but anything committed under `src/` is
still readable in this public repo. Private drafts go in `src/staging/`, which
is git-ignored.

`src/diagrams/` is git-ignored too. Each diagram is published once it has been
checked and a chapter uses it: `git add -f src/diagrams/<file>`.

## Scripts

| Script | What it does |
|---|---|
| `build.py` | Build to `dist/`. `--serve` watches and live-reloads, `--strict` exits non-zero on a broken reference. |
| `sync-languages.sh` | Vendor the diagram languages from `github.com/fndtnio` into `src/diagrams/`. Run on first checkout and whenever a language repo changes. |
| `package.sh` | Sync, build strictly, and summarise the artifact. Refuses to produce a broken site. |
| `migrate.py` | One-time: rewrite legacy `<iframe>` blocks as directives. `--dry-run` first. |

Deployment (`upload-site.sh`, `clear-cache.sh`) is maintainer-local and
git-ignored, because those carry the bucket name and distribution id.

## Analytics

Off by default. To build with Google Analytics on every page, set the
measurement id in the environment:

```bash
SOL_ANALYTICS_ID=G-XXXXXXX ./package.sh
```

## How it is put together

```
build.py              entry point
sol/
  summary.py          SUMMARY.md -> nav tree
  directives.py       ::: blocks -> diagram markup   (add languages here)
  render.py           Markdown -> HTML, link rewriting, front matter
  site.py             orchestration: pages, assets, search index
  check.py            case-exact reference check
  serve.py            dev server with live reload
templates/page.html   the one template
static/               copied to the site root; assets/style.css lives here
src/                  the book
dist/                 build output — git-ignored, never edited by hand
```

### The case-sensitivity trap

macOS is case-insensitive, S3 is not. `diagrams/Schauplatz/…` works on a
laptop and 404s in production — sometimes as a confusing COEP error rather
than a missing file. Every build checks each path segment against the real
directory listing. `package.sh` builds with `--strict` so that this fails the
build rather than shipping a broken page.

### Search

Every build writes `dist/search-index.json` — one entry per page with its
title, section and text. Nothing consumes it yet; it is there so a client-side
index can be added without touching the build.

## Tests

```bash
.venv/bin/python -m pytest
```

They cover the parts where a bug is silent rather than loud: the `SUMMARY.md`
parser (a misparse drops a chapter), the directive URLs (pinned against the
real URLs the old book used, so a wrong one cannot ship), and the link checker
(including a wrong-case asset, which is the failure that only appears in
production).

## Hosting

`dist/` is a plain static site with one requirement: URLs are directory-style,
so the origin must serve `index.html` for a request ending in `/`.
`search-index.json` is rewritten every build, so do not cache it hard.

## License

Copyright (c) 2026 Jeremy Schwartz.

- **The book** (the text and diagrams in `src/`) is licensed under
  [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/); see
  [LICENSE](LICENSE). You may quote, share and adapt it with attribution, under
  the same license, but not for commercial purposes. That includes selling it.
- **The site generator** (everything else) is MIT licensed; see
  [LICENSE-CODE](LICENSE-CODE). `static/mini-coi.js` is third-party MIT code and
  carries its own notice.
