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

## JavaScript and theme

- The theme of the first paint is set by the inline script in `partials/head.html`. It cannot be moved into
  a file, or a light-theme visitor sees a dark flash. `assets/js/site.js` runs the switch. Both read
  localStorage key `fac-theme`, then `data-default-theme` on `<html>` (dark). Change them together.
- `site.js` pauses animations in any `main > section` that is off screen (adds `.off`). An animated section
  must be a direct child of `<main>` to be paused.
- The header partial uses the ids `fg-1` (logo gradient) and `theme-toggle`. Do not reuse them in a page.

## Pages and paths

- `tools/build.mjs` fills `{{root}}` and `{{home}}` per page. Pages use relative paths so the home page
  also works when opened from disk. `404.html` uses root-absolute paths (`/assets/...`), because GitHub
  Pages serves it at whatever address was missing.
- Do not add `<base href>` to fix paths. The inline SVGs reference gradients as `url(#id)`, and under a
  base href those references can break in some browsers.
- The share image is `assets/img/og.png`. `og:image` must be an absolute URL.

## Publishing

GitHub Pages serves `main` (repository root) at fastaicontext.com, with no build step on GitHub's side.
Commit with every page already built (`node tools/build.mjs --check` passes).

Two GitHub accounts are signed in with `gh`. A plain `git push` goes out as `fastaifoundry` and is refused,
so push with the owner account:

```bash
git -c credential.https://github.com.helper= -c 'credential.https://github.com.helper=!f() { test "$1" = get || exit 0; echo username=UpendraBhandari; echo "password=$(gh auth token --user UpendraBhandari)"; }; f' push origin <branch>
```
