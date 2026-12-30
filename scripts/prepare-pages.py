"""Prepare only the assembled site, leaving the engine and source tree alone."""
import hashlib
import json
import re
import shutil
import struct
import sys
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from metadata import published, repository, validate

ASSETS = Path(__file__).resolve().parents[1] / "assets"
PREVIEW = Path("assets/social-preview.png")
CONFIG = Path("web/portarium.json")


class Page(HTMLParser):
    """Record exact spans so inline JS and minified Emscripten HTML survive."""
    def __init__(self, source):
        super().__init__()
        self.lines = [0] + [m.end() for m in re.finditer("\n", source)]
        self.tags = []
        self.meta = {}
        self.icon = False
        self.title = ""
        self.in_title = False
        self.insert = None
        self.feed(source)
        self.close()

    def source_offset(self):
        line, column = self.getpos()
        return self.lines[line - 1] + column

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title" and self.insert is None:
            self.in_title = True
        elif tag == "meta":
            key = (a.get("property") or a.get("name") or "").lower()
            self.meta[key] = a.get("content") or ""
            self.record(key)
        elif tag == "link":
            rel = (a.get("rel") or "").lower().split()
            self.icon |= "icon" in rel
            if "canonical" in rel:
                self.record("canonical")

    def record(self, key):
        start = self.source_offset()
        self.tags.append((key, start, start + len(self.get_starttag_text())))

    def handle_data(self, data):
        if self.in_title:
            self.title += data

    def handle_endtag(self, tag):
        if tag == "title" and self.in_title:
            self.in_title = False
            self.insert = self.source_offset()


def render(source, url, config, dimensions):
    page = Page(source)
    if page.insert is None or not page.title.strip():
        raise ValueError("index.html needs a non-empty title")
    title = config.get("social_title") or config.get("title") or page.meta.get("og:title") or page.title.strip()
    desc = (config.get("description") or page.meta.get("og:description")
            or page.meta.get("description") or f"Play {title} in your browser using your own game files.")
    meta = {
        "description": config.get("description") or page.meta.get("description") or desc,
        "og:type": "website", "og:title": title, "og:description": desc,
        "og:url": url, "og:image": url + PREVIEW.name,
        "og:image:width": str(dimensions[0]), "og:image:height": str(dimensions[1]),
        "og:image:alt": config.get("image_alt") or f"Portarium · {title} in a browser window",
        "twitter:image:alt": config.get("image_alt") or f"{title} in a browser window",
        "twitter:card": "summary_large_image", "twitter:image": url + PREVIEW.name,
    }
    tags = [f'<link rel="canonical" href="{escape(url)}">']
    for key, value in meta.items():
        attr = "property" if key.startswith("og:") else "name"
        tags.append(f'<meta {attr}="{key}" content="{escape(value)}">')
    if not page.icon:
        tags.append('<link rel="icon" href="./portarium.svg" type="image/svg+xml">')
    # Insert just after the original title, even on pages with an implicit head.
    pos = source.index(">", page.insert) + 1
    edits = [(pos, pos, "".join(tags))]
    edits.extend((a, b, "") for key, a, b in page.tags if key in meta or key == "canonical")
    for a, b, replacement in sorted(edits, reverse=True):
        source = source[:a] + replacement + source[b:]
    return source, not page.icon


def refresh_cache(site, html):
    # Preserve the engine's version and asset URLs. Only extend the cache key.
    suffix = hashlib.sha256(html.encode()).hexdigest()[:12]
    for filename, prefix in (("sw.js", "CACHE = PREFIX +"), ("isolation.js", "build =")):
        worker = site / filename
        if not worker.exists():
            continue
        js = worker.read_text()
        pattern = rf"(const {re.escape(prefix)} '[^']*?)(?:-page-[0-9a-f]{{12}})?(';)"
        updated, count = re.subn(pattern, rf"\1-page-{suffix}\2", js)
        if count != 1:
            raise ValueError(f"Unknown cache declaration in {worker}")
        worker.write_text(updated)


def prepare(path, base_url):
    site = Path(path).resolve()
    if not site.is_relative_to(Path.cwd()) or site == Path.cwd():
        raise ValueError("Use a dedicated output directory inside the checkout")
    if any(f.is_symlink() for f in site.rglob("*")):
        raise ValueError("Pages output must not contain symlinks")
    url = urlsplit(base_url)
    if url.scheme not in ("https", "http") or not url.hostname or url.query or url.fragment:
        raise ValueError("Expected an absolute Pages base URL")
    config = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
    with PREVIEW.open("rb") as image:
        header = image.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR" or len(header) != 24:
        raise ValueError(f"Expected PNG header in {PREVIEW}")
    dimensions = struct.unpack(">II", header[16:])
    index = site / "index.html"
    base = base_url.rstrip("/") + "/"
    source = index.read_text()
    if "launcher" in config or "year" in config:
        game = published(validate(config), repository(), base)
        if not (site / game["launcher"] / "index.html").is_file():
            raise ValueError("Launcher not found in the public site")
        (site / "portarium.json").write_text(json.dumps(game, ensure_ascii=False, indent=2) + "\n")
        # Update only links to this fork. Keep upstream and third-party links.
        repo = game["repository"]
        name = re.escape(repo.split("/")[1])
        source = re.sub(rf'(?<=href=")https://github.com/[\w-]+/{name}(?=/|")',
                        f"https://github.com/{repo}", source)
    html, needs_icon = render(source, base, config, dimensions)
    refresh_cache(site, html)
    if needs_icon:
        shutil.copyfile(ASSETS / "portarium.svg", site / "portarium.svg")
    shutil.copyfile(PREVIEW, site / PREVIEW.name)
    index.write_text(html)


if __name__ == "__main__":
    prepare(*sys.argv[1:])
