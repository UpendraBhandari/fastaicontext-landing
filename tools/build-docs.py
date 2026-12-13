#!/usr/bin/env python3
"""Publish the docs at fastaicontext.com/docs/.

The docs are written in the private code repository (its docs/ folder and mkdocs.yml)
and built there with MkDocs Material. This script builds them again in the site's look,
into this repository's docs/ folder, which GitHub Pages serves as /docs/.

    python3 tools/build-docs.py --docs-repo PATH     # or set FASTAICONTEXT_DOCS_REPO=PATH

Needs MkDocs Material (taken from the docs repository's .venv, else from PATH) and
Pillow for the images (pip install pillow).

This repository is public, so nothing from the code repository may reach it except the
docs text written for readers. On the way, the build:
  - turns every link to the code repository into plain text;
  - replaces the code repository's name with "fastaicontext";
  - applies the website markers written in the docs:
        <!-- site:hide --> ... <!-- /site:hide -->   left out of the website
        <!-- site:only ... -->                       shown on the website only
  - refuses pages that pull in a file from the code repository (snippet lines "--8<--"), or
    that name one of its source files (a file outside READER_FOLDERS and the top folder);
  - leaves out the pages that stay private (PRIVATE_PAGES: the changelog) with their
    place in the page list, and refuses pages that still link to them;
  - converts screenshots to WebP, at most 1600px wide, with their size on the page;
  - stops, leaving docs/ untouched, if the repository's address or name, or a private
    page, is still anywhere in the output.
The repository's address and name are read from the docs repository's git remote, so
they are not written in this public repository.

How it fits together:
  - tools/docs/mkdocs.site.yml holds the few settings that differ for the site
    (address, name, theme folder, colours). Everything else is inherited from the docs
    repository's mkdocs.yml, including the page list, less the private pages.
  - tools/docs/overrides/ is a Material theme folder that puts the site's head tags,
    header and footer (from partials/) around the docs. Their placeholders
    [[head]], [[header]], [[footer]] are filled in here.
  - assets/css/docs.css gives the docs the site's fonts and colours.

docs/ is generated: never edit it by hand. Rebuild after the docs or partials change.
"""
import argparse
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools" / "docs"
OUT = ROOT / "docs"
# The docs sit at /docs/, so paths in the partials are root-absolute.
VALUES = {"root": "/", "home": "/"}
MAX_IMAGE_WIDTH = 1600   # twice the docs' text column, sharp on high-density screens
WEBP_QUALITY = 86
TEXT_SUFFIXES = {".html", ".json", ".xml", ".js", ".css", ".txt", ".yaml", ".yml", ".svg", ".map"}
# Docs pages that are never published on the website. The changelog stays private.
PRIVATE_PAGES = ("changelog.md",)
PRIVATE_STEMS = {page.removesuffix(".md") for page in PRIVATE_PAGES}
# Folders of the docs repository whose files the website may name: the docs themselves, and the
# examples and scripts the docs tell the reader to run. Files at the repository's top may be named too.
# Any other file there is source, and the website never names it.
READER_FOLDERS = ("docs", "examples", "scripts")
CODE_SUFFIXES = {".py", ".pyi", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".sql", ".sh"}
SOURCE_SUFFIXES = CODE_SUFFIXES | {".yaml", ".yml", ".toml", ".json", ".cfg", ".ini"}


def fail(message):
    sys.exit("build-docs: " + message)


# ---------- the docs repository ----------

def repo_identity(repo):
    """The code repository's web address (host/owner/name) and names, from its git remote."""
    url = subprocess.run(["git", "-C", str(repo), "remote", "get-url", "origin"],
                         capture_output=True, text=True).stdout.strip()
    address = None
    match = re.match(r"^(?:https?://|ssh://)?(?:[^@/]+@)?([^/:]+)[/:](.+?)(?:\.git)?/?$", url)
    if match:
        address = f"{match.group(1)}/{match.group(2)}"
    names = {repo.name}
    if address:
        names.add(address.rsplit("/", 1)[-1])
    names.discard("fastaicontext")
    return address, names


def site_markdown(text, address, names):
    """The website's version of one docs page."""
    text = re.sub(r"<!--\s*site:hide\s*-->.*?<!--\s*/site:hide\s*-->", "", text, flags=re.S)
    text = re.sub(r"<!--\s*site:only\s*(.*?)\s*-->", r"\1", text, flags=re.S)
    if address:
        where = r"https?://(?:www\.)?" + re.escape(address) + r"(?:[/#?][^)\s>]*)?"
        text = re.sub(r"\[([^\]]*)\]\(\s*<?" + where + r">?(?:\s+\"[^\"]*\")?\s*\)", r"\1", text)
        text = re.sub(r"<" + where + r">", "", text)
    for name in names:
        text = re.sub(r"(?<![\w-])" + re.escape(name) + r"(?![\w-])", "fastaicontext", text)
    return text


# ---------- source files ----------

def source_names(repo):
    """What would name a source file of the docs repository, read from git: its path from the second
    folder up (resolution/engine.py), the file name of a code file (engine.py), and a Python module
    three levels deep or more (fastaicontext.resolution.engine)."""
    tracked = subprocess.run(["git", "-C", str(repo), "ls-files"], capture_output=True, text=True).stdout.split("\n")
    paths, files, modules, allowed = set(), set(), set(), set()
    for path in filter(None, tracked):
        parts = path.split("/")
        if len(parts) == 1 or parts[0] in READER_FOLDERS:
            allowed.add(parts[-1])
            continue
        suffix = posixpath.splitext(parts[-1])[1]
        if suffix in SOURCE_SUFFIXES:
            paths.update("/".join(parts[i:]) for i in range(len(parts) - 1))
        if suffix in CODE_SUFFIXES:
            files.add(parts[-1])
        if suffix == ".py":
            module = parts[:-1] + ([] if parts[-1] == "__init__.py" else [parts[-1][:-3]])
            modules.update(".".join(module[i:]) for i in range(len(module) - 2))
    return paths, files - allowed, modules


PATH_TOKEN = re.compile(r"[\w.@~-]+(?:/[\w.@~-]+)*")
MODULE_TOKEN = re.compile(r"(?<![\w.])[A-Za-z_]\w*(?:\.[A-Za-z_]\w*){2,}")


def named_sources(text, names):
    """The source files of the docs repository that a website page names."""
    paths, files, modules = names
    for token in PATH_TOKEN.findall(text):
        token = token.rstrip(".")
        parts = token.split("/")
        if parts[-1] in files or any("/".join(parts[i:]) in paths for i in range(len(parts) - 1)):
            yield token
    for token in MODULE_TOKEN.findall(text):
        parts = token.split(".")
        if any(".".join(parts[:i]) in modules for i in range(3, len(parts) + 1)):
            yield token


# ---------- private pages ----------

def is_private(target):
    """Whether a docs path (changelog.md, changelog/, changelog/index.html) is a private page."""
    stem = target.strip("/").removesuffix("/index.html").removesuffix(".md").removesuffix(".html")
    return stem in PRIVATE_STEMS


LINK = re.compile(r"\]\(\s*<?([^)\s>]+)|^\s*\[[^\]]+\]:\s*<?([^\s>]+)|\bhref=\"([^\"]+)\"", re.M)


def private_links(page, text):
    """The private pages one website page links to."""
    base = posixpath.dirname(page)
    for match in LINK.finditer(text):
        url = next(group for group in match.groups() if group)
        if re.match(r"^[a-z][a-z0-9+.-]*:|^#", url, re.I):
            continue
        url = url.split("#", 1)[0].split("?", 1)[0]
        if url and is_private(posixpath.normpath(posixpath.join(base, url)) if not url.startswith("/") else url):
            yield url


def site_nav(repo):
    """The docs repository's page list without the private pages, or None if it lets MkDocs make one."""
    try:
        import yaml
    except ImportError:
        fail("PyYAML is needed to read the page list: pip install pyyaml")

    class Loader(yaml.SafeLoader):
        pass

    # Tags such as !ENV or !!python/name are only needed by MkDocs itself, not to read the page list.
    Loader.add_multi_constructor("", lambda loader, suffix, node: None)
    nav = (yaml.load((repo / "mkdocs.yml").read_text(encoding="utf-8"), Loader=Loader) or {}).get("nav")
    if nav is None:
        return None

    def prune(items):
        kept = []
        for item in items:
            if isinstance(item, str):
                item = None if is_private(item) else item
            elif isinstance(item, dict):
                item = {title: (prune(value) if isinstance(value, list) else value) for title, value in item.items()
                        if not (isinstance(value, str) and is_private(value))}
                item = {title: value for title, value in item.items() if value != []} or None
            if item is not None:
                kept.append(item)
        return kept

    return yaml.safe_dump({"nav": prune(nav)}, sort_keys=False, allow_unicode=True)


# ---------- partials and theme ----------

def render_partial(name):
    text = (ROOT / "partials" / f"{name}.html").read_text(encoding="utf-8").rstrip()

    def value(match):
        key = match.group(1)
        if key not in VALUES:
            fail(f"partials/{name}.html: unknown placeholder {match.group(0)}")
        return VALUES[key]

    text = re.sub(r"\{\{\s*([a-z]+)\s*\}\}", value, text)
    if name == "header":
        link = 'href="/docs/"'
        if text.count(link) != 1:
            fail("partials/header.html: expected exactly one link to {{root}}docs/")
        text = text.replace(link, link + ' aria-current="page"')
    return text


def find_mkdocs(repo):
    for candidate in (repo / ".venv" / "bin" / "mkdocs", shutil.which("mkdocs")):
        if candidate and Path(candidate).exists():
            return str(candidate)
    fail("MkDocs not found. Install it: pip install -r " + str(repo / "requirements-docs.txt"))


# ---------- images ----------

def resolve(page, url, site):
    """The file a relative link on a page points to, or None."""
    if re.match(r"^[a-z][a-z0-9+.-]*:|^/|^#", url, re.I):
        return None
    url = url.split("#", 1)[0].split("?", 1)[0]
    if not url:
        return None
    base = posixpath.dirname(page.relative_to(site).as_posix())
    return Path(site, posixpath.normpath(posixpath.join(base, url)))


def optimise_images(site):
    try:
        from PIL import Image
    except ImportError:
        fail("Pillow is needed for the images: pip install pillow")
    pages = list(site.rglob("*.html"))
    ref = re.compile(r'\b(src|href)="([^"]+)"')
    used = set()
    for page in pages:
        for _, url in ref.findall(page.read_text(encoding="utf-8")):
            target = resolve(page, url, site)
            if target and target.suffix.lower() in (".png", ".jpg", ".jpeg") and target.is_file():
                used.add(target)

    sizes, before, after, dropped = {}, 0, 0, 0
    for path in [p for p in site.rglob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg")]:
        if path.relative_to(site).parts[:2] == ("assets", "images"):
            continue   # Material's own files
        before += path.stat().st_size
        if path not in used:
            path.unlink()
            dropped += 1
            continue
        with Image.open(path) as image:
            image = image.convert("RGBA" if image.mode in ("RGBA", "LA", "P") else "RGB")
            if image.width > MAX_IMAGE_WIDTH:
                image = image.resize((MAX_IMAGE_WIDTH, round(image.height * MAX_IMAGE_WIDTH / image.width)), Image.LANCZOS)
            webp = path.with_suffix(".webp")
            image.save(webp, "WEBP", quality=WEBP_QUALITY, method=6)
            sizes[path] = image.size
        after += webp.stat().st_size
        path.unlink()

    img = re.compile(r"<img\b[^>]*>")
    for page in pages:
        html = page.read_text(encoding="utf-8")
        first = [True]

        def swap_url(match, page=page):
            target = resolve(page, match.group(2), site)
            if target in sizes:
                return f'{match.group(1)}="{re.sub(r"\.(png|jpe?g)(?=$|[#?])", ".webp", match.group(2), flags=re.I)}"'
            return match.group(0)

        def fix_img(match, page=page):
            tag = match.group(0)
            src = re.search(r'\bsrc="([^"]+)"', tag)
            target = resolve(page, src.group(1), site) if src else None
            if target not in sizes:
                return tag
            width, height = sizes[target]
            extra = ""
            if " width=" not in tag:
                extra += f' width="{width}" height="{height}"'
            if " loading=" not in tag:
                # The first picture on a page may be on screen at once; the rest load as they come near.
                extra += ' decoding="async"' if first[0] else ' loading="lazy" decoding="async"'
            first[0] = False
            return re.sub(r"\s*/?>$", lambda end: extra + end.group(0), tag, count=1)

        new = img.sub(fix_img, html)
        new = ref.sub(swap_url, new)
        if new != html:
            page.write_text(new, encoding="utf-8")
    return len(sizes), dropped, before, after


# ---------- main ----------

def main():
    parser = argparse.ArgumentParser(description="Build the docs into docs/ in the site's look.")
    parser.add_argument("--docs-repo", default=os.environ.get("FASTAICONTEXT_DOCS_REPO"),
                        help="path to the repository the docs are written in (or set FASTAICONTEXT_DOCS_REPO)")
    args = parser.parse_args()
    if not args.docs_repo:
        fail("say where the docs are written: --docs-repo PATH, or set FASTAICONTEXT_DOCS_REPO.")
    repo = Path(args.docs_repo).expanduser().resolve()
    if not (repo / "mkdocs.yml").exists():
        fail(f"no mkdocs.yml in {repo}.")
    address, names = repo_identity(repo)
    if not address:
        print("WARNING: the docs repository has no git remote, so links to it cannot be recognised.")

    # Say which version of the docs is being published, and warn about unsaved edits.
    commit = subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%h %cd %s", "--date=short"],
                            capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(repo), "status", "--porcelain", "--", "docs", "mkdocs.yml"],
                           capture_output=True, text=True).stdout.strip()
    print(f"Docs commit: {commit or 'unknown'}")
    if dirty:
        print("WARNING: these docs changes are not committed in the docs repository; they are included:\n" + dirty)

    partials = {name: render_partial(name) for name in ("head", "header", "footer")}
    work = Path(tempfile.mkdtemp(prefix="fac-docs-"))
    config = repo / ".mkdocs.fastaicontext-site.yml"
    try:
        # 1. The website's copy of the docs.
        docs = work / "docs"
        shutil.copytree(repo / "docs", docs, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        for private in PRIVATE_PAGES:
            if not (docs / private).is_file():
                fail(f"the private page {private} is not in the docs any more. If it was renamed or moved, "
                     "update PRIVATE_PAGES in tools/build-docs.py so it stays off the website.")
            (docs / private).unlink()
        snippets, links, sources = [], [], []
        source = source_names(repo)
        for page in docs.rglob("*.md"):
            rel = page.relative_to(docs).as_posix()
            text = site_markdown(page.read_text(encoding="utf-8"), address, names)
            if re.search(r"^\s*-+8<-+", text, re.M):
                snippets.append(rel)
            links += [f"{rel} -> {url}" for url in private_links(rel, text)]
            sources += [f"{rel}: {name}" for name in dict.fromkeys(named_sources(text, source))]
            page.write_text(text, encoding="utf-8")
        if snippets:
            fail("these pages pull in a file from the code repository (a --8<-- line), which would publish it:\n  "
                 + "\n  ".join(sorted(snippets))
                 + "\nWrap each in <!-- site:hide --> ... <!-- /site:hide --> in the docs repository.")
        if links:
            fail("these pages link to a page that is not published on the website:\n  " + "\n  ".join(sorted(links))
                 + "\nWrap each link in <!-- site:hide --> ... <!-- /site:hide --> in the docs repository.")
        if sources:
            fail("these pages name a source file of the code repository:\n  " + "\n  ".join(sorted(sources))
                 + "\nWrap each in <!-- site:hide --> ... <!-- /site:hide --> in the docs repository, with a"
                 " <!-- site:only ... --> wording for the website where the sentence needs one.")

        # 2. The theme folder, with the site's head, header and footer.
        overrides = work / "overrides"
        shutil.copytree(TOOLS / "overrides", overrides)
        for file in overrides.rglob("*.html"):
            text = file.read_text(encoding="utf-8")
            for name, html in partials.items():
                text = text.replace(f"[[{name}]]", html)
            file.write_text(text, encoding="utf-8")

        # 3. Build. The config sits beside the docs repository's mkdocs.yml, because that
        #    file's relative paths (hooks, snippets) are resolved from there.
        site_settings = (TOOLS / "mkdocs.site.yml").read_text(encoding="utf-8").replace("[[overrides]]", str(overrides))
        config.write_text(f"INHERIT: mkdocs.yml\ndocs_dir: '{docs}'\n" + site_settings + "\n" + (site_nav(repo) or ""),
                          encoding="utf-8")
        site = work / "site"
        result = subprocess.run([find_mkdocs(repo), "build", "--clean", "-f", str(config), "-d", str(site)], cwd=repo)
        if result.returncode:
            fail("MkDocs build failed.")

        # 4. Pictures.
        converted, dropped, before, after = optimise_images(site)

        # 5. Nothing of the code repository may be left in what is published.
        patterns = [re.compile(re.escape(address), re.I)] if address else []
        patterns += [re.compile(r"(?<![\w-])" + re.escape(name) + r"(?![\w-])", re.I) for name in names]
        found = []
        for file in site.rglob("*"):
            if file.is_file() and file.suffix.lower() in TEXT_SUFFIXES:
                text = file.read_text(encoding="utf-8", errors="ignore")
                for pattern in patterns:
                    for match in pattern.finditer(text):
                        found.append(f"{file.relative_to(site)}: ...{text[max(0, match.start() - 60):match.end() + 20]}...")
        if found:
            fail("the code repository is still named or linked in the output (docs/ left unchanged):\n  "
                 + "\n  ".join(found[:20]) + ("\n  ..." if len(found) > 20 else ""))

        # 6. Nor may a private page: not as a page, nor in the search index, sitemap or links.
        address_of = re.compile(r'["/](?:' + "|".join(map(re.escape, sorted(PRIVATE_STEMS))) + r')/(?:index\.html)?(?=["#<])')
        leaks = [f"{stem}/ (a page)" for stem in sorted(PRIVATE_STEMS) if (site / stem).exists()]
        for file in site.rglob("*"):
            if file.is_file() and file.suffix.lower() in TEXT_SUFFIXES:
                if address_of.search(file.read_text(encoding="utf-8", errors="ignore")):
                    leaks.append(str(file.relative_to(site)))
        if leaks:
            fail("a private page is still in the output (docs/ left unchanged):\n  " + "\n  ".join(leaks))

        # 7. Replace docs/.
        if OUT.exists():
            shutil.rmtree(OUT)
        shutil.move(str(site), str(OUT))
    finally:
        config.unlink(missing_ok=True)
        shutil.rmtree(work, ignore_errors=True)

    pages = sum(1 for _ in OUT.rglob("index.html"))
    size = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print(f"Images: {converted} converted to WebP ({before / 1e6:.1f} MB -> {after / 1e6:.1f} MB), {dropped} unused left out.")
    print(f"Wrote {pages} pages to docs/ ({size / 1e6:.1f} MB) from docs commit {commit}.")


if __name__ == "__main__":
    main()
