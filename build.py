#!/usr/bin/env python3
"""Build the website: content/*.md + template.html + assets/ -> site/

    python3 build.py            # fetch publications from OpenAlex
    python3 build.py --offline  # use the last fetched publications

Needs the "markdown" package once: python3 -m pip install markdown
"""

import datetime
import hashlib
import html
import json
import os
import re
import shutil
import sys
import time
import tomllib
import urllib.parse
import urllib.request
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent
CONTENT, ASSETS, OUT = ROOT / "content", ROOT / "assets", ROOT / "site"
CACHE = ROOT / "publications_cache.json"
CONFIG = tomllib.loads((ROOT / "config.toml").read_text(encoding="utf-8"))
TEMPLATE = (ROOT / "template.html").read_text(encoding="utf-8")
# changes with every edit of style.css, so browsers never combine new pages with an old stylesheet
CSS_VERSION = hashlib.sha256((ASSETS / "style.css").read_bytes()).hexdigest()[:8]


# --- Pages -------------------------------------------------------------------

def read_page(path):
    """Split '---' front matter (key: value lines) from the Markdown body."""
    text = path.read_text(encoding="utf-8")
    meta = {}
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
        text = text[m.end():]
    return meta, text


def to_html(md):
    out = markdown.markdown(md, extensions=["tables", "attr_list", "smarty"])  # smarty: curly quotes
    return re.sub(r"(\d{4})–(\d{2,4})\b", "\\1\u2060–\u2060\\2", out)  # keep year ranges on one line


def render(meta, content, current, root="", has_blog=False):
    menu = []
    for label, page in CONFIG["menu"].items():
        if page == "blog" and not has_blog:
            continue
        aria = ' aria-current="page"' if page == current else ""
        menu.append(f'    <a href="{root}{page}.html"{aria}>{label}</a>')
    name = CONFIG["name"]
    title = name if current == "index" else f"{meta.get('title', '')} – {name}"
    values = {
        "lang": meta.get("lang", "en"), "title": html.escape(title),
        "description": html.escape(meta.get("description", "")), "root": root, "css_version": CSS_VERSION,
        # the home page shows the name as its heading, so the header leaves it out
        "brand": "" if current == "index" else f'<a class="brand" href="{root}index.html">{name}</a>',
        "page": current or "post", "menu": "\n".join(menu), "content": content,
    }
    page = TEMPLATE
    for key, value in values.items():
        page = page.replace("{" + key + "}", value)
    return page


ICONS = {
    "orcid": ("ORCID", "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zM8.1 17.2H6.6V8.3h1.5zm-.75-10.1a.95.95 0 1 1 0-1.9.95.95 0 0 1 0 1.9zm3.2 1.2h3.6c3.4 0 4.9 2.4 4.9 4.45 0 2.22-1.75 4.45-4.9 4.45h-3.6zm1.5 1.36v6.18h2c2.9 0 3.5-2.17 3.5-3.09 0-1.5-.95-3.09-3.55-3.09z"),
    "linkedin": ("LinkedIn", "M4.98 3.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5zM3 9.75h4V21H3zm6.5 0h3.8v1.6h.06c.53-1 1.83-2.05 3.77-2.05 4.03 0 4.77 2.65 4.77 6.1V21h-4v-4.9c0-1.17-.02-2.68-1.63-2.68-1.64 0-1.89 1.28-1.89 2.6V21h-4z"),
    "scholar": ("Google Scholar", "M12 3 1 10.2l4 2.6V18h2v-3.9l5 3.3 11-7.2zm0 9.6-3.3-2.2a4 4 0 0 1 6.6 0z"),
    "github": ("GitHub", "M12 2a10 10 0 0 0-3.16 19.49c.5.09.68-.22.68-.48v-1.7c-2.78.6-3.37-1.34-3.37-1.34-.45-1.16-1.11-1.47-1.11-1.47-.91-.62.07-.6.07-.6 1 .07 1.53 1.03 1.53 1.03.9 1.52 2.34 1.08 2.91.83.09-.65.35-1.09.63-1.34-2.22-.25-4.55-1.11-4.55-4.94 0-1.09.39-1.98 1.03-2.68-.1-.25-.45-1.27.1-2.64 0 0 .84-.27 2.75 1.02a9.6 9.6 0 0 1 5 0c1.91-1.3 2.75-1.02 2.75-1.02.55 1.37.2 2.39.1 2.64.64.7 1.03 1.59 1.03 2.68 0 3.84-2.34 4.68-4.57 4.93.36.31.68.92.68 1.85v2.74c0 .27.18.58.69.48A10 10 0 0 0 12 2z"),
}


def icon_links():
    out = []
    for key, value in CONFIG.get("links", {}).items():
        if not value or key not in ICONS:
            continue
        label, path = ICONS[key]
        out.append(f'<a href="{html.escape(value)}" title="{label}" aria-label="{label}">'
                   f'<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="{path}"/></svg></a>')
    return f'<div class="icons">{"".join(out)}</div>' if out else ""


def heading(meta):
    """Plain <h1>, or the intro (round photo left, name right) if the page has a photo."""
    e = html.escape
    title = e(meta.get("title", ""))
    if "photo" not in meta:
        return f"<h1>{title}</h1>"
    subtitle = f'\n    <p class="subtitle">{e(meta["subtitle"])}</p>' if meta.get("subtitle") else ""
    tagline = f'\n    <p class="tagline">{e(meta["tagline"])}</p>' if meta.get("tagline") else ""
    return (f'<section class="intro">\n  <img src="{meta["photo"]}" alt="{e(CONFIG["name"])}">\n'
            f'  <div>\n    <h1>{title}</h1>{subtitle}{tagline}\n    {icon_links()}\n  </div>\n</section>')


# --- Publications (OpenAlex) ---------------------------------------------------

def api(path, **params):
    for key, env in (("api_key", "OPENALEX_API_KEY"), ("mailto", "OPENALEX_MAILTO")):
        if os.environ.get(env):
            params[key] = os.environ[env]
    url = f"https://api.openalex.org/{path}?{urllib.parse.urlencode(params)}"
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.load(r)
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt * 2)


def fetch_publications():
    author = api(f"authors/orcid:{CONFIG['publications']['orcid']}")
    author_id = author["id"].rsplit("/", 1)[-1]
    works, cursor = [], "*"
    while cursor:
        page = api("works", per_page=200, cursor=cursor,
                   filter=f"authorships.author.id:{author_id},is_paratext:false,is_retracted:false")
        works += page["results"]
        cursor = page["meta"].get("next_cursor") if page["results"] else None
    data = {"updated": datetime.date.today().isoformat(), "author_id": author_id, "works": works}
    CACHE.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def abstract(inv):
    if not inv:
        return ""
    return " ".join(w for _, w in sorted((p, w) for w, ps in inv.items() for p in ps))


def doi_key(work):
    return (work.get("doi") or "").replace("https://doi.org/", "").lower()


def is_journal_article(work):
    source = (work.get("primary_location") or {}).get("source") or {}
    return source.get("type") == "journal" and work.get("type") in {"article", "review", "letter"}


def tags_of(work):
    cfg = CONFIG["publications"]
    if doi_key(work) in cfg.get("tagged", {}):
        return cfg["tagged"][doi_key(work)]
    text = f"{work.get('title') or ''} {abstract(work.get('abstract_inverted_index'))}".lower()
    return [t for t, rx in cfg.get("rules", {}).items() if re.search(rx, text)]


def curly(text):
    return re.sub(r"(?<=\w)'", "’", text)


def publication_item(work, author_id):
    e = html.escape
    authors = ", ".join(
        f"<strong>{e(a['author']['display_name'])}</strong>" if a["author"]["id"].endswith(author_id)
        else e(a["author"]["display_name"]) for a in work.get("authorships", []))
    venue = ((work.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
    m = re.match(r"^(.*?)\s*\((.*)\)$", venue)  # "OSF Preprints (OSF Preprints)"
    if m and m.group(1).lower() == m.group(2).lower():
        venue = m.group(1)
    b = work.get("biblio") or {}
    if b.get("volume"):
        venue += f" {b['volume']}" + (f"({b['issue']})" if b.get("issue") else "")
    meta = [e(venue)]
    if note := CONFIG["publications"].get("notes", {}).get(doi_key(work)):
        meta.append(e(note))
    if work.get("cited_by_count"):
        meta.append(f"{work['cited_by_count']} citations")
    if work.get("doi"):
        meta.append(f'<a href="{e(work["doi"])}">DOI</a>')
    text = curly(abstract(work.get("abstract_inverted_index")))
    details = f"\n    <details><summary>Abstract</summary>{e(text)}</details>" if text else ""
    classes = " ".join(f"t-{t}" for t in tags_of(work))
    return (f'  <li class="{classes}"><span class="year">{work.get("publication_year") or ""}</span><div>'
            f'<b>{e(curly(work.get("title") or "Untitled"))}</b>\n'
            f"    <small>{authors}</small>\n"
            f"    <small>{'&nbsp;· '.join(x for x in meta if x)}</small>{details}</div></li>")


def publications_html(offline):
    """Return the publication list and the "last updated" note."""
    data = None
    if not offline:
        try:
            data = fetch_publications()
        except Exception as exc:
            print(f"OpenAlex not reachable ({exc}); using cached publications.")
    if data is None:
        if not CACHE.exists():
            return '<p class="muted">Publication list not available.</p>', ""
        data = json.loads(CACHE.read_text(encoding="utf-8"))

    cfg, author_id = CONFIG["publications"], data["author_id"]
    seen, items = set(), []
    for w in data["works"]:  # peer-reviewed journal articles only, no preprints
        key = re.sub(r"[^a-z0-9]", "", (w.get("title") or "").lower())
        if w["id"].rsplit("/", 1)[-1] in cfg.get("exclude", []) or key in seen:
            continue
        if is_journal_article(w):
            seen.add(key)
            items.append(w)
    items.sort(key=lambda w: w.get("publication_date") or "", reverse=True)

    tags = {t: label for t, label in cfg.get("tags", {}).items() if any(t in tags_of(w) for w in items)}
    if not cfg.get("show_filters", True):
        tags = {}
    updated = datetime.date.fromisoformat(data["updated"]).strftime("%-d %B %Y")
    filters = ['<input type="radio" name="tag" id="tag-all" checked><label for="tag-all">All</label>']
    filters += [f'<input type="radio" name="tag" id="tag-{t}"><label for="tag-{t}">{html.escape(l)}</label>'
                for t, l in tags.items()]
    css = "\n".join(f"body:has(#tag-{t}:checked) .pubs li:not(.t-{t}) {{ display: none; }}" for t in tags)
    print(f"{len(items)} publications")
    note = (f'<p class="note">Publications last updated: {updated} · Source: '
            f'<a href="https://openalex.org/authors/{author_id}">OpenAlex</a></p>')
    return "\n".join([
        *([f"<style>\n{css}\n</style>", '<div class="filters">', *filters, "</div>"] if tags else []),
        '<ul class="entries pubs">', *(publication_item(w, author_id) for w in items), "</ul>",
    ]), note


# --- Build ---------------------------------------------------------------------

def main():
    offline = "--offline" in sys.argv
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(ASSETS, OUT)
    (OUT / "blog").mkdir()

    posts = []
    for path in sorted((CONTENT / "blog").glob("*.md")):
        if path.name.startswith("_"):
            continue
        meta, body = read_page(path)
        date = datetime.date.fromisoformat(meta["date"])
        article = (f"<article>\n<h1>{html.escape(meta.get('title', ''))}</h1>\n"
                   f"<time>{date:%-d %B %Y}</time>\n{to_html(body)}\n</article>")
        posts.append((date, meta, path.stem))
        (OUT / "blog" / f"{path.stem}.html").write_text(
            render(meta, article, "", root="../", has_blog=True), encoding="utf-8")
    posts.sort(key=lambda p: p[0], reverse=True)
    post_list = "\n".join(
        f'  <li><time>{d:%-d %b %Y}</time><a href="blog/{stem}.html">{html.escape(m.get("title", ""))}</a>'
        f'<p>{html.escape(m.get("description", ""))}</p></li>' for d, m, stem in posts)
    post_list = f'<ul class="posts">\n{post_list}\n</ul>' if posts else '<p class="muted">No posts yet.</p>'

    for path in sorted(CONTENT.glob("*.md")):
        meta, body = read_page(path)
        content = heading(meta) + "\n" + to_html(body)
        if "{{ publications }}" in content:
            pubs, note = publications_html(offline)
            content = content.replace("<p>{{ publications }}</p>", pubs).replace("<p>{{ last_updated }}</p>", note)
        content = content.replace("<p>{{ posts }}</p>", post_list)
        root = "/" if path.stem == "404" else ""
        (OUT / f"{path.stem}.html").write_text(
            render(meta, content, path.stem, root=root, has_blog=bool(posts)), encoding="utf-8")

    print(f"{len(posts)} blog posts · site built in {OUT.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
