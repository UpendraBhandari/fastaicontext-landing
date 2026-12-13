# fastaicontext.com

The website for FastAIContext. It is plain HTML, CSS and JavaScript, with no framework and no dependencies.
GitHub Pages serves the repository as it is. One small script, `tools/build.mjs` (Node 18 or later),
copies the shared header, footer and head tags into every page.

## Layout

```
index.html                home page
404.html                  shown by GitHub Pages for any missing address
partials/
  head.html               shared <head> tags: theme colour, favicon, font preloads, theme script, base.css, site.js
  header.html             site header: logo, links, theme switch, Book a demo
  footer.html             site footer
assets/
  css/base.css            styles every page uses: fonts, colour variables (dark and light), header, buttons
  css/home/               home page styles, one file per section (hero.css, problem.css, graph.css, ...)
  js/site.js              theme switch; pauses the animations of sections that are off screen
  fonts/                  self-hosted fonts (licences in fonts/README.md)
  img/                    favicon.svg, og.png (the 1200x630 image shown when a link is shared)
tools/build.mjs           copies partials/ into the pages
robots.txt, sitemap.xml   for search engines; list every new page in sitemap.xml
CNAME                     fastaicontext.com
.nojekyll                 tells GitHub Pages to serve the files as they are
```

## Editing

- **Header, footer, shared head tags:** edit the file in `partials/`, then run `node tools/build.mjs`.
  Pages hold a copy of each partial between `<!-- partial:name -->` and `<!-- /partial:name -->`;
  anything typed there directly is overwritten by the next build.
- **A home page section:** the markup is in `index.html`; every section starts with a
  `<!-- ===== ... ===== -->` comment naming its stylesheet in `assets/css/home/`.
  Each section's classes share a prefix (`pm-` for the problem section, `gd-` for the graph, and so on),
  so a section's styles are all in its own file.
- **Colours:** every colour is a variable in `assets/css/base.css`, once for the dark theme (`:root`)
  and once for the light theme (`:root[data-theme="light"]`). Change both.

## Adding a page

1. Copy `404.html` to the new address: `about.html` is served at `/about.html`;
   `blog/index.html` is served at `/blog/`.
2. Change the `<title>`, delete the `noindex` line, add a description, canonical link and share tags
   (copy them from the head of `index.html`), and replace what is inside `<main>`.
3. Styles used only on that page go in their own file under `assets/css/` (for example `assets/css/about.css`),
   linked after `<!-- /partial:head -->`. Paths are relative to the page: `assets/...` from the root,
   `../assets/...` from one folder down.
4. Run `node tools/build.mjs`. It fills in the header, footer and head with paths that work from that folder.
5. Add the address to `sitemap.xml`. To link it from the header, add it to `partials/header.html` as
   `href="{{root}}about.html"` and run the build again.

In a partial, `{{root}}` is the path from the page to the site root, and `{{home}}` goes in front of a home page
anchor (`{{home}}#how` stays `#how` on the home page and points back to the home page from anywhere else).

## Preview

```bash
python3 -m http.server 8000      # from the repository root
```

Then open http://127.0.0.1:8000/. Opening `index.html` straight from disk also works for the home page.

## Publishing

GitHub Pages publishes the `main` branch to fastaicontext.com, so a push to `main` goes live within a
minute or two. Before pushing, run `node tools/build.mjs --check`: it fails if any page holds an old copy of a partial.
