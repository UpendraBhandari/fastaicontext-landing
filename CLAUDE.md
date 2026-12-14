# fastaicontext.com: working notes

README.md describes the file layout and how to add a page. This file records what is not obvious from the code.

## The look is fixed

The site's look (layout, fonts, colours, both themes, every animation) is decided. Restructuring code must not
change any of it. The move from a single `index.html` to this layout was checked against the old page in
headless Chrome: 15 screen widths from 340 to 1440px, dark and light, plus reduced motion. In every case,
with all animations paused at the same moment, each element's computed style and position matched, and the
full-page screenshots were identical pixel for pixel. Run the same kind of check after any change that is
meant to leave the page looking the same. Reading the HTML is not enough.

## CSS

- `base.css` loads first, then the page's own files. The home page's section files do not depend on each
  other's order because each uses its own class prefix: `ly-` hero, `fx-mq` connectors strip, `pm-` problem,
  `gd-` graph, `ab`/`bf-`/`fx-app` app, `lj-`/`fx-bento` record, `wo-` who, `ag-` agents, `nt-` not,
  `ov-`/`hs-` demo. A new section gets a new prefix and its own file.
- Most markup is styled inline (the drawings were built that way), and some rules in `base.css` use
  `!important` to override inline styles at narrow widths. Moving an inline style into a class can change
  which rule wins. For example, the theme button's inline `background: none` currently beats `.tt:hover`, so the
  button has no hover fill. Check the rendering after any such move.
- In `base.css` the reduced-motion rule sits above `html{}` on purpose: in that order smooth scrolling
  stays on, as it was before the move. Changing the order changes behaviour.
- Drawings share one frame: 960px wide from 1024px up (`--fig`). The hero, graph and app stages are built in
  pixels and scaled with CSS `zoom` (`--figz`). Build any new drawing to that frame.
- The header has room for one button at every width. "Try the demo" (`.site-cta`, the hosted demo at
  demo.fastaicontext.com/try) shows everywhere. "Book a demo" (`.site-book`) shows only where both fit on
  one row with the nav centred: 621-860px and from 1200px (rule in `base.css`). Those limits were measured;
  measure again if a header label, link or gap changes. At 861-890px the button label wraps and the nav sits
  off centre; it did so before the demo button was added.

## JavaScript and theme

- The theme of the first paint is set by the inline script in `partials/head.html`. It cannot be moved into
  a file, or a light-theme visitor sees a dark flash. `assets/js/site.js` runs the switch. Both read
  localStorage key `fac-theme`, then `data-default-theme` on `<html>` (dark). Change them together.
- `site.js` pauses animations in any `main > section` that is off screen (adds `.off`). An animated section
  must be a direct child of `<main>` to be paused.
- The header partial uses the ids `fg-1` (logo gradient) and `theme-toggle`. Do not reuse them in a page.
- `assets/js/analytics.js` (Google Analytics 4) is loaded by the head partial, so every page and the docs have it.
  It does nothing unless the page is served from fastaicontext.com, so local previews and the pixel checks send
  nothing. The measurement ID in it is public by design; never put a secret there. Mailto clicks (Book a demo,
  the contact address) are sent as events `book_demo_click` and `contact_click`, and clicks to the hosted demo
  (demo.fastaicontext.com, the "Try the demo" buttons) as `try_demo_click`. Changing the head or header partial
  means rebuilding the docs too. The home page's "No calls home ... no analytics" card is about the self-hosted product,
  not this website.

## Pages and paths

- `tools/build.mjs` fills `{{root}}` and `{{home}}` per page. Pages use relative paths so the home page
  also works when opened from disk. `404.html` uses root-absolute paths (`/assets/...`), because GitHub
  Pages serves it at whatever address was missing.
- Do not add `<base href>` to fix paths. The inline SVGs reference gradients as `url(#id)`, and under a
  base href those references can break in some browsers.
- The share image is `assets/img/og.png`. `og:image` must be an absolute URL.

## Docs (/docs/)

- **This repository is public; the code repository is private and must stay protected.** Never write its
  name, address or code into this repository. `tools/build-docs.py` reads the address and name from the
  code repository's git remote at build time, so they are not in any file here; keep it that way (no
  default path, no hard-coded patterns). The local path is passed with `--docs-repo` or
  `FASTAICONTEXT_DOCS_REPO`.
- `docs/` is generated from the Markdown in the code repository; edit the Markdown there, never the HTML here.
  The build copies the docs to a temporary folder and rewrites the copy for the website: links to the code
  repository become plain text, its name becomes "fastaicontext", `site:hide` passages are dropped and
  `site:only` comments are revealed. It refuses `--8<--` snippet lines (they embed repository files),
  scans the whole output for the repository's address and name, and only then replaces `docs/`.
- The website never names a source file of the code repository. The build reads that repository's file list
  from git and stops on any page naming a file outside `READER_FOLDERS` (docs, examples, scripts) and the
  top folder: by path from the second folder up, by a code file's name, or as a Python module three levels
  deep. Folder names are not checked, so the quickstart's install command passes. Class
  and function names are not checked either; the response classes on the resolution engine page are the
  API's shape.
- It writes a temporary config next to the code repository's `mkdocs.yml` (`INHERIT`, plus `docs_dir` set to
  the temporary copy) so that file's relative paths (hooks, snippets) keep working, and deletes it afterwards.
- The changelog is private and stays off the website (founder's decision). `PRIVATE_PAGES` in
  `build-docs.py` lists it: the page is deleted from the copy and from the page list, a page that still links
  to it stops the build (hide the link with `site:hide`), and so does any trace of it in the output (page,
  search index, sitemap). If the page is renamed in the code repository, the build stops until
  `PRIVATE_PAGES` is updated. Its text is the repository's CHANGELOG.md, put in by that repository's build
  hook, so never publish it some other way.
- Images: PNG and JPEG become WebP (quality 86) at most 1600px wide, each `<img>` gets its width and height,
  and all but the first on a page load lazily. Pillow is needed. Unused images are left out.
- MkDocs Material is used from the code repository's .venv. Material warns that MkDocs 2.0 drops theme
  overrides, which this build depends on; that repository caps mkdocs below 2 in requirements-docs.txt.
- Theme files: `tools/docs/overrides/` (Material `custom_dir`). `[[head]]`, `[[header]]`, `[[footer]]`
  are filled from `partials/` with root-absolute paths, and the header's Docs link gets
  `aria-current="page"`. The site header scrolls away; Material's bar (search, section tabs) stays sticky.
- The build reads the code repository's working tree. To change only the site's frame (head, header, footer)
  without publishing newer docs, build from the commit the live docs came from (the build prints it):
  `git worktree add --detach` that commit in a temporary folder, link the repository's `.venv` into it, pass
  that folder as `--docs-repo`, then remove the worktree. A plain clone does not work: its git remote is the
  local path, so the build would not know the repository's real name and address to scan for.
- Until the software is released, every docs page carries a launch notice above the site header: "FastAIContext
  is launching soon. These docs describe it ahead of release." It is Material's `announce` block in
  `tools/docs/overrides/main.html`, styled in `docs.css` with site colours and the home page stamp's red
  (founder's decision). When the software ships, delete the block and its rules in `docs.css`, then rebuild.
- Material's scheme follows the site theme: an inline script at the top of `<body>` sets
  `data-md-color-scheme` from `html[data-theme]` and watches it, so the site's switch drives the docs.
  The palette in `tools/docs/mkdocs.site.yml` has no switch of its own on purpose.
- Material resets every `a` to `color:inherit; text-decoration:none`. `docs.css` restores the site's
  link look inside `.fac-site` (the wrapper around the site header and footer) with `:where()` so
  `.site-nav a` still wins.
- Still to decide before the docs go live: pages that mention Enterprise, pricing, "OSS" or the Apache 2.0
  licence (topics the site does not discuss yet), and how readers get FastAIContext: the quickstart says
  "In the FastAIContext folder: `pip install -e packages/core`", and 30 pages name scripts and examples
  from that folder (mostly the tutorial's `tutorial.py`).

## Blog (/blog/)

- `blog/`, `assets/img/blog/` and the `<!-- blog -->` block of `sitemap.xml` are written by a generator that is
  kept out of git with the drafts. Edit the drafts and generate again; a hand edit here is lost.
- A post dated after the day it is generated is left out: /blog/ shows it as "coming <date>", it stays out of the
  sitemap and the feed, and links to it are plain text until then. GitHub Pages has no scheduler, so each post
  goes live with a fresh generation, `node tools/build.mjs` and a push on its date.
- Posts are signed "The FastAIContext team", never a person's name (founder's decision).
- `SECTIONS` in `tools/build.mjs` marks the header link of the folder a page sits in (`blog/`) with
  `aria-current="page"`. The docs mark their own link in `build-docs.py`.

## Publishing

GitHub Pages serves `main` (repository root) at fastaicontext.com, with no build step on GitHub's side.
Commit with every page already built (`node tools/build.mjs --check` passes).

Two GitHub accounts are signed in with `gh`. A plain `git push` goes out as `fastaifoundry` and is refused,
so push with the owner account:

```bash
git -c credential.https://github.com.helper= -c 'credential.https://github.com.helper=!f() { test "$1" = get || exit 0; echo username=UpendraBhandari; echo "password=$(gh auth token --user UpendraBhandari)"; }; f' push origin <branch>
```
