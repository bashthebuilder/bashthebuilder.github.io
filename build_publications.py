#!/usr/bin/env python3
"""Write the publication list into all-publications.html as plain HTML.

The page draws its list from ALL_PUBS with JavaScript so that it can be searched
and filtered. This puts the same list in the HTML itself, so that it is there for
search engines, and for readers without JavaScript. Run it after editing ALL_PUBS:

    python3 build_publications.py
"""
import html
import json
import os
import re
import sys

PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "all-publications.html")


def read(src):
    """ALL_PUBS is a JavaScript literal: quote its keys and it is JSON."""
    block = re.search(r"const ALL_PUBS = \[\n(.*?)\n\s*\];", src, re.S)
    if not block:
        sys.exit("error: ALL_PUBS not found")
    text = re.sub(r"([{,]\s*)(title|venue|year|kind|url|tags):", r'\1"\2":', block.group(1))
    return json.loads("[" + text.rstrip().rstrip(",") + "]")


def entry(p, links):
    """Same markup as renderList() in the page."""
    esc = lambda s: html.escape(s or "", quote=False)
    title = esc(p["title"])
    if p["url"]:
        title = (f'<a href="{html.escape(p["url"])}" target="_blank" '
                 f'rel="noopener">{title}</a>')
    venue = esc(p["venue"])
    for name, url in links:
        venue = venue.replace(name, f'<a href="{url}" target="_blank" rel="noopener" '
                                    f'style="color:#a5b4fc;">{name}</a>')
    kind = esc(p["kind"]) + (" " + esc(p["year"]) if p["year"] else "")
    return (f'                <div class="pub-entry">\n'
            f'                    <div class="pub-entry-title">{title}</div>\n'
            f'                    <div class="pub-entry-venue"><span class="pub-entry-kind">'
            f'{kind}</span>{venue}</div>\n'
            f'                </div>')


def main():
    src = open(PAGE, encoding="utf-8", newline="").read()
    pubs = read(src)
    block = re.search(r"const ENTITY_LINKS = \[(.*?)\n\s*\];", src, re.S).group(1)
    links = re.findall(r'\["([^"]+)", "([^"]+)"\]', block)
    body = "\n".join(entry(p, links) for p in pubs)
    new, n = re.subn(r'(<div id="pub-list">).*?(</div><!-- /pub-list -->)',
                     lambda m: f"{m.group(1)}\n{body}\n                {m.group(2)}",
                     src, flags=re.S)
    if n != 1:
        sys.exit(f"error: expected 1 pub-list block, found {n}")
    open(PAGE, "w", encoding="utf-8", newline="").write(new)
    print(f"all-publications.html   {len(pubs)} publications")


if __name__ == "__main__":
    main()
