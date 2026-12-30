#!/usr/bin/env python3
"""Check that the internal references in web/ resolve. External links are ignored."""

import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

WEB = Path(__file__).resolve().parent.parent / "web"
SITE = "https://crimpdeq.com/"
URL_ATTRS = {"href", "src", "poster", "data", "action"}
CSS_URL = re.compile(r"""url\(\s*(?:"([^"]*)"|'([^']*)'|([^"')\s]*))\s*\)""")


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = set()
        self.refs = []  # (line, URL)
        self.in_style = False
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def add(self, *urls):
        self.refs += [(self.getpos()[0], url.strip()) for url in urls]

    def add_css(self, css):
        self.add(*("".join(groups) for groups in CSS_URL.findall(css)))

    def handle_starttag(self, tag, attrs):
        self.in_style = tag == "style"
        for name, value in attrs:
            if not value:
                continue
            if name == "id":
                self.ids.add(value)
            elif name in URL_ATTRS:
                self.add(value)
            elif name == "srcset":
                self.add(*(item.split()[0] for item in value.split(",") if item.strip()))
            elif name == "style":
                self.add_css(value)
            elif tag == "meta" and name == "content" and re.match(r"https?://", value):
                self.add(value)

    def handle_endtag(self, tag):
        self.in_style = False

    def handle_data(self, data):
        if self.in_style:
            self.add_css(data)


def resolve(url_path):
    """Return the file Cloudflare Pages serves for a URL path, or None."""
    path = unquote(url_path).strip("/")
    for name in (path, f"{path}.html", f"{path}/index.html"):
        file = WEB / name.lstrip("/")
        if file.is_file():
            return file
    return None


def check(path, pages):
    page = pages[path]
    # Pages serves 404.html at whatever URL was requested, so relative paths break there.
    base = "missing/page/" if path.name == "404.html" else path.relative_to(WEB).as_posix()
    for line, ref in page.refs:
        url = urlsplit(urljoin(SITE + base, ref))
        if url.netloc != urlsplit(SITE).netloc:
            continue
        target = path if ref.startswith("#") else resolve(url.path)
        if target is None:
            yield line, f"{ref}: no such file in web/"
        elif target in pages and url.fragment not in ("", "top"):
            if unquote(url.fragment) not in pages[target].ids:
                yield line, f"{ref}: no such id in {target.relative_to(WEB)}"


def main():
    pages = {path: Page(path) for path in sorted(WEB.rglob("*.html"))}
    if not pages:
        sys.exit(f"No HTML pages found in {WEB}")
    errors = [
        f"web/{path.relative_to(WEB)}:{line}: {message}"
        for path in pages
        for line, message in check(path, pages)
    ]
    print(*errors, sep="\n", end="\n" if errors else "")
    print(f"Checked {len(pages)} pages: {len(errors)} broken internal references")
    sys.exit(bool(errors))


if __name__ == "__main__":
    main()
