#!/usr/bin/env python3
"""Read-only checks for the followthechain.net static site.

Ten Steps build, Dec 10 2026. The source of truth for the step text is
source/SPINE_AND_DEFINITIONS_FOR_APPROVAL.md. index.html carries only that
text. llms.txt and schema.jsonld carry only that text plus passages taken
verbatim from the main-branch files. Files Paul called load-bearing are pinned
to main by hash.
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
    "index.html",
    "styles.css",
    "CNAME",
    ".nojekyll",
    "404.html",
    "README.md",
    "scripts/validate.py",
    "source/SPINE_AND_DEFINITIONS_FOR_APPROVAL.md",
    "source/main-llms.txt",
    "source/main-schema.jsonld",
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
# Paul, Dec 10 2026: context.jsonld and robots.txt are load-bearing.
# CNAME is checked separately and exactly.
PINNED_TO_MAIN = {
    "context.jsonld": "b13059e73e5d3ec21e543b9ee772d5cbaef2906e69f4b822ec3d90ce5732b689",
    "robots.txt": "1e396d4b06fe9196260b6f5d0e1af03bc3c64b4792d1aa3bceae9ae0923918d4",
    "source/main-llms.txt": "f49d0a9f801b715dd8091bb4ba9124b62080462e5d8b400656a492e2a33e1b3c",
    "source/main-schema.jsonld": "a2e00880bee0cf7c2e7eeda9a02e83186ab223c01e012036530f835b554f2306",
}

# Pinned to the reviewed ten-step rewrite. Change these only with Paul's approval.
PINNED_NEW = {
    "llms.txt": "18ec44dd240f3d1ae4a9d1003c3eb2fc53b34a833f6ad5cfe8587ec6cdc0585e",
    "schema.jsonld": "4bdb191ce65b516f5537465a28df6c669f179fae5bd7e7ea8d3e9bef700ef6fe",
    # sitemap.xml is main's file minus the two defects <url> entries (Paul, Dec 10 2:48 PM ET).
    "sitemap.xml": "f59aff48edb9c97a31e3170143b080a732c0892270ad1fef51372d733ca5ab6d",
    "source/SPINE_AND_DEFINITIONS_FOR_APPROVAL.md": "5b69765a1336fbb4f252608f3e9b0e360ca473ab2cd5b6ff575bc058b5ee0111",
}

# The three closed identity triples, exactly as on main. sha256 of the block
# text as it sits in schema.jsonld (2-space indent, nested one level).
PINNED_TRIPLES = {
    "https://followthechain.net/schema.jsonld#triple-identity-logos-ground": "92add3544b4bae664d1dd08e162044d8ab015befd97018797f06a2e45c1de2df",
    "https://followthechain.net/schema.jsonld#triple-identity-jesus-logos": "3c65588f6a6a2f18bead2d3a7515690aecd441ce769547b6d9a73a9987c793de",
    "https://followthechain.net/schema.jsonld#triple-identity-jesus-ground": "c3b76eba7153b8b027644a97cc1ab0e6b1c4c7b05b42b1f5ddd669415a7acd94",
}


def check_pinned() -> None:
    bad = []
    for table in (PINNED_TO_MAIN, PINNED_NEW):
        for name, expected in table.items():
            path = ROOT / name
            actual = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "missing"
            if actual != expected:
                bad.append(f"{name} is {actual}, expected {expected}")
    if bad:
        fail("pinned files differ: " + "; ".join(bad))
    else:
        ok(
            "pinned files match: context.jsonld, robots.txt, the source spine is the reviewed file, the main reference copies equal main, "
            "llms.txt, schema.jsonld and sitemap.xml equal the reviewed ten-step build"
        )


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
    # Paul, Dec 10 2:48 PM ET: the two defects <url> entries were removed from
    # sitemap.xml. Fail if either defects URL is listed again.
    listed_defects = [l for l in locs if l.rsplit("/", 1)[-1] in {"defects.json", "defects.schema.json"}]
    if listed_defects or "defects" in load_text(ROOT / "sitemap.xml"):
        fail("sitemap.xml lists a defects URL: " + ", ".join(listed_defects or ["defects"]))
    else:
        ok("sitemap.xml lists no defects URL")
    before = len(failures)
    for loc in locs:
        local = local_path_from_url(loc)
        if local is False or (local is not None and not local.is_file()):
            fail(f"sitemap URL does not resolve in the repo: {loc}")
    if len(failures) == before:
        ok("every sitemap URL resolves in the repo")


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



def check_defects_not_published() -> None:
    allow = pages_allowlist()
    if not allow:
        fail("could not read the Pages allowlist from pages.yml")
    elif {"defects.json", "defects.schema.json"} & set(allow):
        fail("pages.yml still publishes defects.json or defects.schema.json")
    else:
        ok("pages.yml does not publish defects.json or defects.schema.json")



def check_context_published() -> None:
    # Paul, Dec 10 2026: context.jsonld is load-bearing and stays published.
    allow = pages_allowlist()
    if not allow:
        fail("could not read the Pages allowlist from pages.yml")
    elif "context.jsonld" not in allow:
        fail("pages.yml does not publish context.jsonld")
    elif not (ROOT / "context.jsonld").is_file():
        fail("context.jsonld is missing from the repository")
    else:
        ok("pages.yml publishes context.jsonld")


def check_llms_text(steps: list[tuple[str, str]], closing: str) -> None:
    """llms.txt opens with and is built around the ten steps. Every non-blank
    line is a source line or a verbatim line from main's llms.txt."""
    text = load_text(ROOT / "llms.txt")
    lines = text.split("\n")
    main_lines = set(load_text(ROOT / "source" / "main-llms.txt").split("\n"))
    names = [f"{i}. {n}" for i, (n, _) in enumerate(steps, start=1)]
    src_lines = set(names) | {d for _, d in steps} | {closing}
    problems = []
    first = next((l for l in lines if l.strip()), "")
    if first != names[0]:
        problems.append(f"first line is {first!r}, expected {names[0]!r}")
    pos = []
    for n in names:
        if lines.count(n) != 1:
            problems.append(f"step heading {n!r} appears {lines.count(n)} times")
        else:
            pos.append(lines.index(n))
    if pos != sorted(pos):
        problems.append("step headings are not in the locked order")
    for i, (n, d) in enumerate(zip(names, [d for _, d in steps])):
        at = lines.index(n) if n in lines else -1
        if at < 0 or lines[at + 1] != d:
            problems.append(f"definition does not follow heading {n!r}")
    if lines.count(closing) != 1:
        problems.append("closing paragraph must appear exactly once")
    elif pos and lines.index(closing) < pos[-1]:
        problems.append("closing must come after step 10")
    foreign = [l for l in lines if l.strip() and l not in src_lines and l not in main_lines]
    if foreign:
        problems.append(f"{len(foreign)} line(s) are neither source text nor main llms.txt text, first: {foreign[0][:80]!r}")
    if re.search(r"(?i)being,\s*identity,\s*meaning", text) or "eight domains" in text or "no levels" in text:
        problems.append("contains the old eight-domain order or levels wording")
    if "Principle of Sufficient Grounding" in text:
        problems.append("contains a banned phrase")
    if problems:
        fail("llms.txt: " + "; ".join(problems))
    else:
        ok("llms.txt opens with the ten steps in order, with verbatim source and main text only")


def check_schema(steps: list[tuple[str, str]], closing: str) -> None:
    raw = load_text(ROOT / "schema.jsonld")
    try:
        data = json.loads(raw)
        main_data = json.loads(load_text(ROOT / "source" / "main-schema.jsonld"))
    except json.JSONDecodeError as exc:
        fail(f"schema JSON is invalid: {exc}")
        return
    problems = []
    nodes = {n.get("@id"): n for n in data}
    for i, (name, definition) in enumerate(steps, start=1):
        node = nodes.get(f"{BASE}schema.jsonld#step-{i}")
        if not node:
            problems.append(f"step-{i} missing")
            continue
        want = {
            "@context": BASE + "context.jsonld",
            "@id": f"{BASE}schema.jsonld#step-{i}",
            "name": name,
            "statement": definition,
            "schema:position": i,
        }
        if i > 1:
            want["schema:previousItem"] = {"@id": f"{BASE}schema.jsonld#step-{i - 1}"}
        if i < len(steps):
            want["schema:nextItem"] = {"@id": f"{BASE}schema.jsonld#step-{i + 1}"}
        if node != want:
            problems.append(f"step-{i} differs from the source")
    chain = nodes.get(BASE + "schema.jsonld#chain", {})
    if chain.get("chain_order") != [{"@id": f"{BASE}schema.jsonld#step-{i}"} for i in range(1, len(steps) + 1)]:
        problems.append("chain_order is not the ten steps in order")
    main_chain = next((n for n in main_data if n.get("@id") == BASE + "schema.jsonld#chain"), {})
    if chain.get("statements") != main_chain.get("statements", []) + [closing]:
        problems.append("chain statements must be main's two statements plus the closing")
    if chain.get("author") != main_chain.get("author"):
        problems.append("chain author differs from main")
    allowed_ids = {f"{BASE}schema.jsonld#step-{i}" for i in range(1, len(steps) + 1)} | {
        BASE + "schema.jsonld#chain",
        BASE + "schema.jsonld#identity",
    } | set(PINNED_TRIPLES)
    extra = [n.get("@id") for n in data if n.get("@id") not in allowed_ids]
    if extra:
        problems.append(f"unexpected nodes: {extra}")
    main_by_id = {n.get("@id"): n for n in main_data}
    if nodes.get(BASE + "schema.jsonld#identity") != main_by_id.get(BASE + "schema.jsonld#identity"):
        problems.append("identity node differs from main")
    # The three closed triples, exactly as on main: object equality and block text hash.
    import textwrap

    for tid, digest in PINNED_TRIPLES.items():
        node = nodes.get(tid)
        if node is None or node != main_by_id.get(tid):
            problems.append(f"triple {tid} differs from main")
            continue
        block = textwrap.indent(json.dumps(node, indent=2, ensure_ascii=False), "  ")
        if block not in raw or hashlib.sha256(block.encode("utf-8")).hexdigest() != digest:
            problems.append(f"triple {tid} block text differs from main")
    pairs = {(n.get("subject"), n.get("object")) for n in data if n.get("predicate") == "is-identical-to"}
    if pairs != {("Logos", "Ground"), ("Jesus", "Logos"), ("Jesus", "Ground")}:
        problems.append("identity chain must be exactly Logos=Ground, Jesus=Logos, Jesus=Ground")
    if any(n.get("adjudication_status") != "closed" for n in data if n.get("predicate") == "is-identical-to"):
        problems.append("every identity triple must be closed")
    try:
        from pyld import jsonld

        def loader(url, _options=None):
            if url != BASE + "context.jsonld":
                raise jsonld.JsonLdError(f"refused non-local fetch: {url}", "jsonld.LoadError")
            return {"contextUrl": None, "documentUrl": url, "document": json.loads(load_text(ROOT / "context.jsonld"))}

        expanded = jsonld.expand(data, {"documentLoader": loader, "base": BASE + "schema.jsonld"})
        if not expanded:
            problems.append("JSON-LD expansion returned nothing")
    except Exception as exc:  # noqa: BLE001
        problems.append(f"JSON-LD processing failed: {exc}")
    if problems:
        fail("schema.jsonld: " + "; ".join(problems))
    else:
        ok("schema.jsonld encodes the ten ordered steps with positions and links, and the three closed triples equal main")



# Retired-term scan restored from main's scripts/validate.py (BANNED_PHRASES and
# the Truth-as-a-domain patterns). Main's general copy rules (em dash, en dash,
# semicolon, sentences starting with And, But or Before) are NOT restored here,
# because Paul's verbatim text contains em dashes and must stay byte-exact.
BANNED_PHRASES = [
    "Principle of Sufficient Grounding",
    "six domains",
    "Six domains",
]


def retired_term_issues(text: str) -> list[str]:
    issues: list[str] = []
    for phrase in BANNED_PHRASES:
        if phrase in text:
            issues.append(f"contains banned phrase {phrase!r}")
    if re.search(r"\bdomain(?:s)?\b[^\n.]{0,40}\bTruth\b", text) or re.search(
        r"\bTruth\b[^\n.]{0,40}\bas a domain\b", text
    ):
        issues.append("uses Truth as a domain name")
    if re.search(r"(?m)^\s*\d+\.\s*Truth\s*$", text):
        issues.append("lists Truth as a domain")
    return issues


def check_retired_terms() -> None:
    targets = {
        "index.html": visible_text_for_scan(load_text(ROOT / "index.html")),
        "llms.txt": load_text(ROOT / "llms.txt"),
        "schema.jsonld": load_text(ROOT / "schema.jsonld"),
    }
    problems = []
    for name, text in targets.items():
        for issue in retired_term_issues(text):
            problems.append(f"{name} {issue}")
    if problems:
        fail("retired-term scan: " + "; ".join(problems))
    else:
        ok("retired-term scan passes on index.html, llms.txt and schema.jsonld")


def visible_text_for_scan(html: str) -> str:
    from html import unescape

    stripped = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", html)
    stripped = re.sub(r"(?s)<!--.*?-->", " ", stripped)
    return unescape(re.sub(r"<[^>]+>", " ", stripped))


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
    check_pinned()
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
                check_llms_text(steps, closing)
                check_schema(steps, closing)
    check_defects_not_published()
    check_context_published()
    check_retired_terms()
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
