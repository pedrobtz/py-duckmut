"""Check the website that great-docs built: the pages are there, and their links to each other work.

python3 tests/check_site.py docs/_site index.html user-guide/reference.html
"""

import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urldefrag

SITE = "https://pedrobtz.github.io/py-duckmut/"


class Page(HTMLParser):
    def __init__(self, path: Path) -> None:
        super().__init__()
        self.ids, self.links = set(), []
        self.feed(path.read_text("utf-8"))

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        self.ids.add(values.get("id"))
        # A <link> is for browsers and search engines.
        if tag == "a" and values.get("href"):
            self.links.append(values["href"])


def main() -> None:
    root = Path(sys.argv[1]).resolve()
    pages = {path: Page(path) for path in root.rglob("*.html")}
    wrong = [f"no page {name}" for name in sys.argv[2:] if root / name not in pages]
    checked = 0
    for path, page in pages.items():
        for link in page.links:
            url, anchor = urldefrag(link)
            if url.startswith(SITE):
                target = root / unquote(url.removeprefix(SITE))
            elif ":" in url or url.startswith("//"):
                continue  # another site
            else:
                target = path.parent / unquote(url) if url else path
            target = target.resolve()
            if target.is_dir():
                target /= "index.html"
            checked += 1
            if not target.is_file():
                wrong.append(f"{path.relative_to(root)}: no file for {link}")
            elif anchor and target in pages and unquote(anchor) not in pages[target].ids:
                wrong.append(f"{path.relative_to(root)}: no heading for {link}")
    print(f"{len(pages)} pages, {checked} links")
    sys.exit("\n".join(wrong) or None if checked else "no links found")


if __name__ == "__main__":
    main()
