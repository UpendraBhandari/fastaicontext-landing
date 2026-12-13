#!/usr/bin/env node
// Copies the shared pieces in partials/ into every page of the site.
//
// A page marks where each piece goes with a pair of comments:
//   <!-- partial:header --><!-- /partial:header -->
// and this script fills the space between them with partials/header.html.
// The pages are committed with the pieces already in them, so GitHub Pages
// serves plain HTML: no runtime, nothing to load, crawlers see everything.
//
//   node tools/build.mjs           update every page
//   node tools/build.mjs --check   change nothing; exit 1 if a page is out of date
//
// Two placeholders can be used inside a partial:
//   {{root}}  path from the page to the site root, for assets
//             ("" for a page at the root, "../" one folder down, "/" for 404.html)
//   {{home}}  link prefix for the home page's sections ("#how" stays "#how" on the
//             home page itself, becomes "./#how" or "../#how" elsewhere, "/#how" on 404.html)
// 404.html is served by GitHub Pages at whatever address was missing, so it uses
// root-absolute paths ("/") instead of relative ones.
//
// No dependencies. Needs Node 18 or later.

import { readFileSync, writeFileSync, readdirSync, existsSync } from 'node:fs';
import { join, relative, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = fileURLToPath(new URL('..', import.meta.url));
const PARTIALS = join(ROOT, 'partials');
// Folders that never hold pages. docs/ is written by tools/build-docs.py.
const SKIP = new Set(['.git', '.github', '.claude', 'node_modules', 'assets', 'partials', 'tools', 'docs']);
const MARKER = /<!-- partial:([a-z0-9-]+) -->[\s\S]*?<!-- \/partial:\1 -->/g;
// Sections whose header link is marked as the current page on every page in that folder.
const SECTIONS = new Set(['blog']);

const check = process.argv.includes('--check');

function findPages(dir) {
  const out = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (entry.isDirectory()) {
      if (!SKIP.has(entry.name)) out.push(...findPages(join(dir, entry.name)));
    } else if (entry.name.endsWith('.html')) {
      out.push(join(dir, entry.name));
    }
  }
  return out;
}

function placeholdersFor(rel) {
  if (rel === '404.html') return { root: '/', home: '/' };
  const depth = rel.split('/').length - 1;
  const root = '../'.repeat(depth);
  return { root, home: rel === 'index.html' ? '' : root || './' };
}

const cache = new Map();
function partial(name) {
  if (!cache.has(name)) {
    const file = join(PARTIALS, `${name}.html`);
    if (!existsSync(file)) throw new Error(`no such partial: partials/${name}.html`);
    cache.set(name, readFileSync(file, 'utf8').replace(/\s+$/, ''));
  }
  return cache.get(name);
}

// On a page inside a section's folder, mark the header's link to that section (aria-current).
function markCurrent(text, rel, root) {
  const section = rel.split('/')[0];
  if (!rel.includes('/') || !SECTIONS.has(section)) return text;
  return text.replace(`href="${root}${section}/"`, `href="${root}${section}/" aria-current="page"`);
}

function fill(text, values, rel, name) {
  return text.replace(/\{\{\s*([a-z]+)\s*\}\}/g, (match, key) => {
    if (!(key in values)) throw new Error(`${rel}: unknown placeholder ${match} in partials/${name}.html`);
    return values[key];
  });
}

let stale = 0;
let pages = 0;
for (const file of findPages(ROOT)) {
  const rel = relative(ROOT, file).split(sep).join('/');
  const before = readFileSync(file, 'utf8');
  if (!before.includes('<!-- partial:')) continue; // not a site page (a backup, say)
  pages++;
  const values = placeholdersFor(rel);
  const after = before.replace(MARKER, (whole, name) =>
    `<!-- partial:${name} -->\n${name === 'header' ? markCurrent(fill(partial(name), values, rel, name), rel, values.root) : fill(partial(name), values, rel, name)}\n<!-- /partial:${name} -->`);
  if (after === before) continue;
  stale++;
  if (check) console.log(`out of date: ${rel}`);
  else {
    writeFileSync(file, after);
    console.log(`updated: ${rel}`);
  }
}

if (check && stale) {
  console.error(`${stale} page(s) out of date. Run: node tools/build.mjs`);
  process.exit(1);
}
console.log(`${pages} page(s) checked, ${stale} ${check ? 'out of date' : 'updated'}.`);
