"""Fast repository checks. Run with Python 3.10+ without Houdini installed."""
import ast
from collections import Counter
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
CATALOG = DOCS / "CATALOG.md"


def check(condition, message):
    if not condition:
        raise ValueError(message)


class LocalLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ("href", "src") and value is not None:
                self.links.append(value)


def links(page):
    source = page.read_text(encoding="utf-8")
    if page.suffix == ".md":
        return re.findall(r"\]\(([^)\n]+)\)", source)
    parser = LocalLinks()
    parser.feed(source)
    return parser.links


def check_links(pages):
    checked = 0
    directories = {}
    catalog_ids = {s.lower() for s in re.findall(
        r"^## (\w+)$", CATALOG.read_text(encoding="utf-8"), re.M)}
    for page in pages:
        for link in links(page):
            ref = urlsplit(link)
            if ref.scheme in {"https", "http", "mailto", "data"} or link.startswith("#"):
                continue
            check(ref.path and not ref.scheme and not ref.netloc, f"{page.name} -> {link}")
            target = (page.parent / unquote(ref.path)).resolve()
            check(target.is_relative_to(ROOT) and target.exists(), f"{page.name} -> {link}")
            # Check spelling on Windows too. GitHub file URLs are case-sensitive.
            parent = ROOT
            for part in target.relative_to(ROOT).parts:
                if parent not in directories:
                    directories[parent] = {child.name for child in parent.iterdir()}
                check(part in directories[parent], f"Case mismatch in {page.name} -> {link}")
                parent = parent / part
            if target == CATALOG and ref.fragment:
                check(ref.fragment in catalog_ids, f"Unknown section in {page.name} -> {link}")
            checked += 1
    return checked


def main():
    scripts = [f for d in ("src", "tools") for f in (ROOT / d).rglob("*.py")]
    for file in scripts:
        ast.parse(file.read_text(encoding="utf-8-sig"), filename=str(file))

    pages = list(ROOT.glob("*.md")) + list((ROOT / "examples").rglob("*.md"))
    pages += list(DOCS.rglob("*.md")) + list(DOCS.rglob("*.html"))
    checked = check_links(pages)
    catalog = Counter(links(CATALOG))
    for folder, extension in (("examples", "hip"), ("assets/otls", "hda")):
        files = sorted((ROOT / folder).glob(f"*.{extension}"))
        actual = Counter("../" + f.relative_to(ROOT).as_posix() for f in files)
        expected = Counter({k: v for k, v in catalog.items() if k.endswith("." + extension)})
        check(actual and actual == expected, f"Catalog mismatch for {extension}")
        print(f"{len(files)} {extension.upper()} files")

    textures = list((ROOT / "examples" / "materials").rglob("*.jpg"))
    check(textures, "No material textures")
    for image in textures:
        record = (image.parent / "来源.md").read_text(encoding="utf-8")
        digest = sha256(image.read_bytes()).hexdigest().upper()
        check(any(image.name in row and digest in row for row in record.splitlines()),
              f"Missing checksum or modified texture: {image.name}")

    previews = list((DOCS / "images").rglob("*.webp"))
    check(previews, "No previews")
    for preview in previews:
        with preview.open("rb") as stream:
            header = stream.read(12)
        check(header[:4] == b"RIFF" and header[8:] == b"WEBP", preview)
    print(f"PASS {len(scripts)} scripts, {len(pages)} pages, {checked} local links, "
          f"{len(textures)} textures, {len(previews)} previews")


if __name__ == "__main__":
    main()
