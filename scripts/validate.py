#!/usr/bin/env python3
"""Read-only checks for the followthechain.net static site.

Nine Steps build, Dec 10 2026. The site carries Paul's step text and only that.
The source of truth is source/SPINE_AND_DEFINITIONS_FOR_APPROVAL.md. Every
visible or machine-facing string on the site must equal text taken from that
file, byte for byte, with the markdown markup removed.
"""

from __future__ import annotations

import json
import re
import sys
import hashlib
import urllib.parse
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "source" / "SPINE_AND_DEFINITIONS_FOR_APPROVAL.md"
BASE = "https://followthechain.net/"

REQUIRED_FILES = [
    "robots.txt",
    "sitemap.xml",
    "llms.txt",
    "schema.jsonld",
    "context.jsonld",
    "defects.json",
    "defects.schema.json",
    "index.html",
    "styles.css",
    "CNAME",
    ".nojekyll",
    "404.html",
    "README.md",
    "scripts/validate.py",
    "source/SPINE_AND_DEFINITIONS_FOR_APPROVAL.md",
    ".github/workflows/validate.yml",
    ".github/workflows/pages.yml",
]

failures: list[str] = []
passes: list[str] = []


def fail(message: str) -> None:
    failures.append(message)


def ok(message: str) -> None:
    passes.append(message)


def load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def parse_source(text: str) -> tuple[list[tuple[str, str]], str]:
    """Return ([(step name, definition), ...], closing paragraph).

    Normalization: drop the title line, the "Not published" note and the
    "Closing, as sent:" label. Remove the list number and the indent. Nothing
    else is changed.
    """
    lines = text.split("\n")
    steps: list[tuple[str, str]] = []
    closing = ""
    i = 0
    while i < len(lines):
        m = re.match(r"^(\d+)\. (\S.*)$", lines[i])
        if m:
            d = re.match(r"^   (\S.*)$", lines[i + 1]) if i + 1 < len(lines) else None
            if not d:
                raise ValueError(f"step {m.group(1)} has no indented definition line")
            steps.append((m.group(2), d.group(1)))
            i += 2
            continue
        if lines[i] == "Closing, as sent:":
            closing = lines[i + 1]
            i += 2
            continue
        i += 1
    return steps, closing


def canonical_text(steps: list[tuple[str, str]], closing: str) -> str:
    blocks = [f"{name}\n{definition}" for name, definition in steps]
    blocks.append(closing)
    return "\n\n".join(blocks) + "\n"


def local_path_from_url(url: str):
    value = url.strip()
    if value.startswith("#") or value.startswith("mailto:") or value.startswith("tel:"):
        return None
    parsed = urllib.parse.urlparse(value)
    if parsed.scheme in {"http", "https"}:
        if parsed.netloc not in {"followthechain.net", "www.followthechain.net"}:
            return False
        path = parsed.path
    elif parsed.scheme:
        return False
    else:
        path = parsed.path
    if not path or path == "/":
        return ROOT / "index.html"
    return ROOT / path.lstrip("/")


def relative_luminance(hex_color: str) -> float:
    raw = hex_color.lstrip("#")
    if len(raw) == 3:
        raw = "".join(ch * 2 for ch in raw)
    r, g, b = (int(raw[i : i + 2], 16) / 255.0 for i in (0, 2, 4))

    def channel(value: float) -> float:
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast_ratio(front: str, back: str) -> float:
    a, b = relative_luminance(front), relative_luminance(back)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


# Pinned sha256 of files that must stay byte-identical to main (84edd91).
# Paul, Dec 10 2026: llms.txt, schema.jsonld, context.jsonld, robots.txt and
# sitemap.xml are load-bearing. CNAME is checked separately and exactly.
PINNED_TO_MAIN = {
    "llms.txt": "f49d0a9f801b715dd8091bb4ba9124b62080462e5d8b400656a492e2a33e1b3c",
    "schema.jsonld": "a2e00880bee0cf7c2e7eeda9a02e83186ab223c01e012036530f835b554f2306",
    "context.jsonld": "b13059e73e5d3ec21e543b9ee772d5cbaef2906e69f4b822ec3d90ce5732b689",
    "robots.txt": "1e396d4b06fe9196260b6f5d0e1af03bc3c64b4792d1aa3bceae9ae0923918d4",
    "sitemap.xml": "7c21e97682eb4face1be73a3e792cb8437bd1838fe2a2600007967db29f95189",
}


def check_pinned_to_main() -> None:
    bad = []
    for name, expected in PINNED_TO_MAIN.items():
        path = ROOT / name
        actual = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "missing"
        if actual != expected:
            bad.append(f"{name} is {actual}, expected {expected}")
    if bad:
        fail("files changed from main: " + "; ".join(bad))
    else:
        ok(f"all {len(PINNED_TO_MAIN)} pinned files match main byte for byte (llms.txt, schema.jsonld, context.jsonld, robots.txt, sitemap.xml)")


def check_required_files() -> None:
    missing = [n for n in REQUIRED_FILES if not (ROOT / n).is_file()]
    if missing:
        fail("missing required files: " + ", ".join(missing))
    else:
        ok(f"all {len(REQUIRED_FILES)} required files are present")


def check_cname() -> None:
    raw = (ROOT / "CNAME").read_bytes()
    if raw != b"followthechain.net\n":
        fail(f"CNAME must be exactly 'followthechain.net' plus a newline, got {raw!r}")
    else:
        ok("CNAME equals followthechain.net exactly")


def check_robots() -> None:
    lines = load_text(ROOT / "robots.txt").splitlines()
    problems = []
    if any(l.lower().startswith("disallow") for l in lines):
        problems.append("must not contain Disallow lines")
    if not any(l.lower().startswith("user-agent:") and l.split(":", 1)[1].strip() == "*" for l in lines):
        problems.append("must allow all user agents")
    if not any(l.lower().startswith("allow:") and l.split(":", 1)[1].strip() == "/" for l in lines):
        problems.append("must contain Allow: /")
    if BASE + "sitemap.xml" not in [l.split(":", 1)[1].strip() for l in lines if l.lower().startswith("sitemap:")]:
        problems.append("must declare the absolute sitemap URL")
    if problems:
        fail("robots.txt " + "; ".join(problems))
    else:
        ok("robots.txt allows all crawlers and declares the absolute sitemap URL")


def pages_allowlist() -> list[str]:
    text = load_text(ROOT / ".github/workflows/pages.yml")
    m = re.search(r"for f in \\\n(.*?)\n\s*do\n", text, flags=re.S)
    if not m:
        return []
    return [part.strip(" \\") for part in m.group(1).splitlines() if part.strip(" \\")]


def check_sitemap() -> None:
    import xml.etree.ElementTree as ET

    try:
        root = ET.parse(ROOT / "sitemap.xml").getroot()
    except ET.ParseError as exc:
        fail(f"sitemap.xml is not well-formed XML: {exc}")
        return
    locs = [el.text or "" for el in root.iter() if el.tag.endswith("loc")]
    if not locs:
        fail("sitemap.xml contains no loc entries")
        return
    bad = [l for l in locs if not l.startswith(BASE)]
    if bad:
        fail("sitemap.xml has URLs outside " + BASE + ": " + ", ".join(bad))
    else:
        ok(f"sitemap.xml is valid and all {len(locs)} URLs are under {BASE}")
    allow = pages_allowlist()
    for loc in locs:
        local = local_path_from_url(loc)
        if local is False or (local is not None and not local.is_file()):
            fail(f"sitemap URL does not resolve in the repo: {loc}")
        elif local is not None and local.name not in allow:
            fail(f"sitemap URL is not in the Pages allowlist: {loc}")


class PageParser(HTMLParser):
    """Collect every text node with its enclosing element path."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.stack: list[str] = []
        self.texts: list[tuple[tuple[str, ...], str]] = []
        self.entities: list[str] = []
        self.tags: list[tuple[str, dict]] = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        if tag not in {"meta", "link", "br", "hr", "img", "input"}:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in self.stack:
            while self.stack and self.stack.pop() != tag:
                pass

    def handle_data(self, data):
        if data.strip():
            self.texts.append((tuple(self.stack), data))

    def handle_entityref(self, name):
        self.entities.append("&" + name + ";")

    def handle_charref(self, name):
        self.entities.append("&#" + name + ";")


def parse_page() -> PageParser:
    p = PageParser()
    p.feed(load_text(ROOT / "index.html"))
    return p


def page_text_blocks(p: PageParser) -> dict:
    """Return the page's step names, definitions and closing, by structure."""
    names, defs, others = [], [], []
    closing = []
    for path, data in p.texts:
        if "script" in path or "style" in path:
            continue
        if path[-1:] == ("title",):
            continue
        if path[-2:] == ("li", "h2"):
            names.append(data)
        elif path[-2:] == ("li", "p"):
            defs.append(data)
        elif path[-2:] == ("main", "p"):
            closing.append(data)
        else:
            others.append((path, data))
    return {"names": names, "defs": defs, "closing": closing, "others": others}


def check_html() -> None:
    try:
        import html5lib
    except ImportError:
        fail("html5lib is not installed")
        return
    for name in ("index.html", "404.html"):
        raw = load_text(ROOT / name)
        parser = html5lib.HTMLParser(strict=False)
        parser.parse(raw)
        if parser.errors:
            fail(f"{name} is not well-formed: {parser.errors[0]}")
        else:
            ok(f"{name} is well-formed HTML")
        for attr in re.findall(r"""(?:href|src)\s*=\s*["']([^"']+)["']""", raw, flags=re.I):
            local = local_path_from_url(attr)
            if local is False:
                fail(f"{name} links outside the site: {attr}")
            elif local is not None and not local.is_file():
                fail(f"{name} has a broken internal link: {attr}")
    ok("internal links in HTML resolve in the repo")


def check_index(steps: list[tuple[str, str]], closing: str) -> None:
    raw = load_text(ROOT / "index.html")
    p = parse_page()
    if p.entities:
        fail("index.html uses character references: " + ", ".join(sorted(set(p.entities))))
    else:
        ok("index.html uses no character references, so every character is literal")
    blocks = page_text_blocks(p)
    if blocks["others"]:
        fail(f"index.html has text outside the step names, definitions and closing: {blocks['others'][:2]}")
    else:
        ok("index.html has no visible text outside the step names, definitions and closing")
    if blocks["names"] != [n for n, _ in steps]:
        fail("index.html step names (h2 in li) do not equal the source names in order")
    else:
        ok(f"index.html has {len(steps)} step names equal to the source, in order")
    if blocks["defs"] != [d for _, d in steps]:
        fail("index.html step definitions (p in li) do not equal the source definitions in order")
    else:
        ok("index.html step definitions equal the source definitions, byte for byte")
    if blocks["closing"] != [closing]:
        fail("index.html closing paragraph does not equal the source closing")
    else:
        ok("index.html closing paragraph equals the source closing, byte for byte")
    # Structure: ol of li with ids, and markup-only links between steps.
    lis = [attrs for tag, attrs in p.tags if tag == "li"]
    if len(lis) != len(steps) or sum(1 for t, _ in p.tags if t == "ol") != 1:
        fail("index.html must have exactly one ol with one li per step")
    else:
        bad = []
        n = len(lis)
        for i, attrs in enumerate(lis, start=1):
            want = {"id": f"step-{i}", "data-step": str(i)}
            if i > 1:
                want["data-previous"] = f"#step-{i - 1}"
            if i < n:
                want["data-next"] = f"#step-{i + 1}"
            if attrs != want:
                bad.append((i, attrs))
        if bad:
            fail(f"index.html li ids and data links are wrong: {bad[:2]}")
        else:
            ok("index.html li elements carry step ids and data-previous and data-next links")
    before = len(failures)
    for target in ("/llms.txt", "/schema.jsonld", "/sitemap.xml", "/robots.txt", "/styles.css"):
        if f'href="{target}"' not in raw:
            fail(f"index.html head must link to {target}")
    if len(failures) == before:
        ok("index.html head links to llms.txt, schema.jsonld, sitemap.xml, robots.txt and styles.css")
    if "<a " in raw.lower():
        fail("index.html must not contain anchors, because link labels would be prose")
    title = [d for path, d in p.texts if path[-1:] == ("title",)]
    allowed_titles = {n for n, _ in steps} | {closing.split(". ")[0] + "."}
    if len(title) != 1 or title[0] not in allowed_titles:
        fail(f"index.html title must be a string taken verbatim from the source: {title!r}")
    else:
        ok(f"index.html title is verbatim source text: {title[0]!r}")
    if any(t == "meta" and a.get("name") == "description" for t, a in p.tags):
        fail("index.html must not carry a meta description until Paul approves one")
    if not any(t == "link" and a.get("rel") == "canonical" and a.get("href") == BASE for t, a in p.tags):
        fail("index.html is missing the canonical link to " + BASE)
    else:
        ok("index.html has a canonical link to " + BASE)
    if any(t == "script" and a.get("type") != "application/ld+json" for t, a in p.tags):
        fail("index.html has a script that is not JSON-LD")


def jsonld_strings(obj, out: list[str], keys: list[str] | None = None) -> None:
    """Collect every string value that is prose-bearing (name, description)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in {"name", "description"} and isinstance(v, str):
                out.append(v)
            else:
                jsonld_strings(v, out)
    elif isinstance(obj, list):
        for v in obj:
            jsonld_strings(v, out)


def check_jsonld(steps: list[tuple[str, str]], closing: str) -> None:
    """Check the JSON-LD embedded in index.html. schema.jsonld on disk is a
    separate load-bearing file pinned to main and is not compared here."""
    raw = load_text(ROOT / "index.html")
    blocks = re.findall(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', raw, flags=re.S)
    if len(blocks) != 1:
        fail(f"index.html must embed exactly one JSON-LD script, found {len(blocks)}")
        return
    try:
        data = json.loads(blocks[0])
    except json.JSONDecodeError as exc:
        fail(f"inline JSON-LD is invalid: {exc}")
        return
    try:
        from pyld import jsonld

        expanded = jsonld.expand(data)
        if not isinstance(expanded, list) or not expanded:
            fail("inline JSON-LD expansion returned nothing")
        else:
            ok("inline JSON-LD in index.html expands as JSON-LD with a local processor")
    except Exception as exc:  # noqa: BLE001
        fail(f"inline JSON-LD failed JSON-LD processing: {exc}")
    # Exact text: names and descriptions must be the source text and nothing else.
    items = data.get("itemListElement", [])
    if (
        data.get("@type") != "ItemList"
        or data.get("numberOfItems") != len(steps)
        or len(items) != len(steps)
    ):
        fail("inline JSON-LD must be an ItemList with one ListItem per step")
        return
    problems = []
    for i, (item, (name, definition)) in enumerate(zip(items, steps), start=1):
        if item.get("@type") != "ListItem" or item.get("position") != i:
            problems.append(f"position {i}")
        if item.get("name") != name or item.get("description") != definition:
            problems.append(f"text {i}")
        if item.get("@id") != f"{BASE}#step-{i}" or item.get("url") != f"{BASE}#step-{i}":
            problems.append(f"id {i}")
        if i < len(steps) and item.get("nextItem") != {"@id": f"{BASE}#step-{i + 1}"}:
            problems.append(f"nextItem {i}")
        if i > 1 and item.get("previousItem") != {"@id": f"{BASE}#step-{i - 1}"}:
            problems.append(f"previousItem {i}")
    if data.get("description") != closing:
        problems.append("closing description")
    found: list[str] = []
    jsonld_strings(data, found)
    expected = [s for pair in steps for s in pair] + [closing]
    if sorted(found) != sorted(expected):
        problems.append("prose-bearing strings differ from the source")
    if problems:
        fail("inline JSON-LD does not match the source: " + ", ".join(problems))
    else:
        ok("inline JSON-LD names and descriptions equal the source text exactly, with no other prose")



def check_no_defects_reference() -> None:
    # Paul via Grace, Dec 10 2026: index.html must not link to or mention
    # defects.json or defects.schema.json anywhere, inline JSON-LD included.
    raw = (ROOT / "index.html").read_text(encoding="utf-8")
    if "defects" in raw.lower():
        fail("index.html references defects.json or defects.schema.json")
    else:
        ok("index.html has no reference to defects.json or defects.schema.json")


def check_accessibility() -> None:
    html = load_text(ROOT / "index.html")
    css = load_text(ROOT / "styles.css")
    if 'lang="en"' not in html:
        fail("index.html must set lang")
    if not re.search(r"<title>\S.*?</title>", html):
        fail("index.html must have a title")
    if "<main" not in html:
        fail("index.html must have a main landmark")
    if 'name="viewport"' not in html:
        fail("index.html must have a viewport meta")
    heads = [int(x) for x in re.findall(r"<h([1-6])\b", html)]
    if not heads:
        fail("index.html must have step headings")
    colors = dict(re.findall(r"--(bg|fg|muted|link):\s*(#[0-9a-fA-F]{3,8})", css))
    if {"bg", "fg", "muted", "link"} <= colors.keys():
        low = {
            n: f"{contrast_ratio(colors[n], colors['bg']):.2f}"
            for n in ("fg", "muted", "link")
            if contrast_ratio(colors[n], colors["bg"]) < 4.5
        }
        if low:
            fail(f"color contrast below 4.5:1: {low}")
        else:
            ok("accessibility sanity: lang, title, main, headings and contrast pass")
    else:
        fail("styles.css is missing expected color variables for a contrast check")
    if "outline:" not in css:
        fail("styles.css should provide a visible focus style")


def main() -> int:
    check_required_files()
    check_pinned_to_main()
    check_cname()
    check_robots()
    check_sitemap()
    check_html()
    if SOURCE.is_file():
        try:
            steps, closing = parse_source(load_text(SOURCE))
        except ValueError as exc:
            fail(f"source file could not be parsed: {exc}")
        else:
            if len(steps) != 10 or not closing:
                fail("source must hold ten numbered steps and a closing paragraph")
            else:
                ok("source holds ten numbered steps and a closing paragraph")
                check_index(steps, closing)
                check_jsonld(steps, closing)
    check_no_defects_reference()
    check_accessibility()

    print(f"Follow the Chain validation  root={ROOT}")
    for message in passes:
        print(f"PASS  {message}")
    for message in failures:
        print(f"FAIL  {message}")
    print(f"{len(passes)} passed, {len(failures)} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
