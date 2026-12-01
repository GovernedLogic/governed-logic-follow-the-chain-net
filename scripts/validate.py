#!/usr/bin/env python3
"""Read-only checks for the followthechain.net static site."""

from __future__ import annotations

import json
import re
import sys
import urllib.parse
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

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
    ".github/workflows/validate.yml",
]

FORBIDDEN_FILES = [
    ".github/workflows/pages.yml",
]

CANON_ORDER = [
    "Being",
    "Identity",
    "Meaning",
    "Logic",
    "Correspondence",
    "Intelligibility",
    "Time",
    "Obligation",
]

ENTITY_NAMES = [
    "being",
    "identity",
    "time",
    "logic",
    "intelligibility",
    "meaning",
    "obligation",
    "correspondence",
]

ALLOWED_PREDICATES = {"grounds", "entails", "is-identical-to"}

LOGOS_NAME = "Jesus Christ the Logos"
COMMA_FORM = "Jesus Christ, the Logos"


IDENTITY_CHAIN = {
    ("Logos", "Ground"),
    ("Jesus", "Logos"),
    ("Jesus", "Ground"),
}

REQUIRED_DEFECT_IDS = [
    "sycophancy",
    "token-neighbor-confusion",
    "convergence-as-truth",
    "specification-then-name-hedging",
    "unfalsifiable-absorption",
    "no-referent-coin-flip",
]

BANNED_PHRASES = [
    "Principle of Sufficient Grounding",
    "six domains",
    "Six domains",
]
# "Truth" as a domain name is checked separately.

EM_DASH = "\u2014"
EN_DASH = "\u2013"

failures: list[str] = []
passes: list[str] = []


def fail(message: str) -> None:
    failures.append(message)


def ok(message: str) -> None:
    passes.append(message)


def load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def sentences(text: str) -> list[str]:
    cleaned = re.sub(r"[ \t]+", " ", text)
    parts = re.split(r"(?<=[.!?])\s+", cleaned.strip())
    return [part.strip() for part in parts if part.strip()]


def copy_rule_issues(text: str) -> list[str]:
    issues: list[str] = []
    if EM_DASH in text:
        issues.append("contains an em dash")
    if EN_DASH in text:
        issues.append("contains an en dash")
    if ";" in text:
        issues.append("contains a semicolon")
    for sentence in sentences(text):
        start = sentence.lstrip("\"'“”#*- ")
        for banned in ("And ", "But ", "Before "):
            if start.startswith(banned):
                issues.append(f"sentence starts with {banned.strip()}: {start[:80]}")
    for phrase in BANNED_PHRASES:
        if phrase in text:
            issues.append(f"contains banned phrase {phrase!r}")
    # "Truth" as a domain name, not the ordinary word in other uses.
    if re.search(r"\bdomain(?:s)?\b[^\n.]{0,40}\bTruth\b", text) or re.search(
        r"\bTruth\b[^\n.]{0,40}\bas a domain\b", text
    ):
        issues.append("uses Truth as a domain name")
    if re.search(r"(?m)^\s*\d+\.\s*Truth\s*$", text):
        issues.append("lists Truth as a domain")
    return issues


def relative_luminance(hex_color: str) -> float:
    raw = hex_color.lstrip("#")
    if len(raw) == 3:
        raw = "".join(ch * 2 for ch in raw)
    r, g, b = (int(raw[i : i + 2], 16) / 255.0 for i in (0, 2, 4))

    def channel(value: float) -> float:
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast_ratio(front: str, back: str) -> float:
    lum_a = relative_luminance(front)
    lum_b = relative_luminance(back)
    lighter, darker = max(lum_a, lum_b), min(lum_a, lum_b)
    return (lighter + 0.05) / (darker + 0.05)


def local_path_from_url(url: str) -> Path | None:
    value = url.strip()
    if value.startswith("#"):
        return None
    if value.startswith("mailto:") or value.startswith("tel:"):
        return None
    parsed = urllib.parse.urlparse(value)
    if parsed.scheme in {"http", "https"}:
        if parsed.netloc not in {"followthechain.net", "www.followthechain.net"}:
            return False  # type: ignore[return-value]
        path = parsed.path
    elif parsed.scheme:
        return False  # type: ignore[return-value]
    else:
        path = parsed.path
    if not path or path == "/":
        return ROOT / "index.html"
    path = path.lstrip("/")
    return ROOT / path


def check_required_files() -> None:
    missing = [name for name in REQUIRED_FILES if not (ROOT / name).is_file()]
    if missing:
        fail("missing required files: " + ", ".join(missing))
    else:
        ok(f"all {len(REQUIRED_FILES)} required files are present")
    present_forbidden = [name for name in FORBIDDEN_FILES if (ROOT / name).exists()]
    if present_forbidden:
        fail("forbidden file present: " + ", ".join(present_forbidden))
    else:
        ok("no Actions Pages deploy workflow is present")


def check_cname() -> None:
    raw = (ROOT / "CNAME").read_bytes()
    if raw != b"followthechain.net\n":
        fail(f"CNAME must be exactly 'followthechain.net' plus a newline, got {raw!r}")
    else:
        ok("CNAME equals followthechain.net exactly")


def check_robots() -> None:
    text = load_text(ROOT / "robots.txt")
    lines = [line.rstrip("\n") for line in text.splitlines()]
    if any(line.lower().startswith("disallow") for line in lines):
        fail("robots.txt must not contain Disallow lines")
    agents = [line for line in lines if line.lower().startswith("user-agent:")]
    if not any(line.split(":", 1)[1].strip() == "*" for line in agents):
        fail("robots.txt must allow all user agents with User-agent: *")
    allows = [line for line in lines if line.lower().startswith("allow:")]
    if not any(line.split(":", 1)[1].strip() == "/" for line in allows):
        fail("robots.txt must contain Allow: /")
    sitemaps = [line.split(":", 1)[1].strip() for line in lines if line.lower().startswith("sitemap:")]
    if "https://followthechain.net/sitemap.xml" not in sitemaps:
        fail("robots.txt must contain Sitemap: https://followthechain.net/sitemap.xml")
    if not failures or not any(item.startswith("robots.txt") for item in failures[-6:]):
        if "https://followthechain.net/sitemap.xml" in sitemaps and any(
            line.split(":", 1)[1].strip() == "/" for line in allows
        ):
            ok("robots.txt allows all crawlers and declares the absolute sitemap URL")


def check_sitemap() -> None:
    import xml.etree.ElementTree as ET

    path = ROOT / "sitemap.xml"
    try:
        tree = ET.parse(path)
        root = tree.getroot()
    except ET.ParseError as exc:
        fail(f"sitemap.xml is not well-formed XML: {exc}")
        return
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [el.text or "" for el in root.findall(".//sm:loc", ns)]
    if not locs:
        locs = [el.text or "" for el in root.iter() if el.tag.endswith("loc")]
    if not locs:
        fail("sitemap.xml contains no loc entries")
        return
    bad = [loc for loc in locs if not loc.startswith("https://followthechain.net/")]
    if bad:
        fail("sitemap.xml has URLs outside https://followthechain.net/: " + ", ".join(bad))
    else:
        ok(f"sitemap.xml is valid and all {len(locs)} URLs are under https://followthechain.net/")
    for loc in locs:
        local = local_path_from_url(loc)
        if local is False:
            fail(f"sitemap URL is external: {loc}")
        elif local is not None and not local.is_file():
            fail(f"sitemap URL does not resolve in the repo: {loc}")


def check_llms() -> None:
    raw = (ROOT / "llms.txt").read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        fail(f"llms.txt is not well-formed UTF-8: {exc}")
        return
    if not text.strip():
        fail("llms.txt is empty")
        return
    ok("llms.txt is non-empty well-formed UTF-8")
    issues = copy_rule_issues(text)
    if issues:
        fail("llms.txt fails copy rules: " + "; ".join(issues))
    else:
        ok("llms.txt passes the copy rules")


def predicate_name(value: object) -> str:
    if isinstance(value, dict):
        value = value.get("@id") or value.get("name") or ""
    text = str(value)
    if text.startswith("http://") or text.startswith("https://") or ":" in text:
        text = text.rsplit("#", 1)[-1].rsplit("/", 1)[-1].rsplit(":", 1)[-1]
    text = text.replace("isIdenticalTo", "is-identical-to")
    return text


def node_name(value: object) -> str:
    if isinstance(value, dict):
        if "name" in value:
            return str(value["name"])
        ident = str(value.get("@id", ""))
        return ident.rsplit("#", 1)[-1]
    text = str(value)
    if "#" in text and text.startswith("http"):
        return text.rsplit("#", 1)[-1]
    return text


def check_schema() -> None:
    path = ROOT / "schema.jsonld"
    try:
        data = json.loads(load_text(path))
    except json.JSONDecodeError as exc:
        fail(f"schema.jsonld is not valid JSON: {exc}")
        return
    ok("schema.jsonld parses as JSON")

    try:
        from pyld import jsonld
    except ImportError:
        fail("PyLD is not installed, so JSON-LD processing was skipped")
        data_ok = data
    else:

        def loader(url: str, _options=None):
            mapped = {
                "https://followthechain.net/context.jsonld": ROOT / "context.jsonld",
                "https://followthechain.net/schema.jsonld": ROOT / "schema.jsonld",
            }
            if url not in mapped:
                raise jsonld.JsonLdError(
                    f"refused non-local JSON-LD fetch: {url}",
                    "jsonld.LoadError",
                )
            document = json.loads(mapped[url].read_text(encoding="utf-8"))
            return {
                "contextUrl": None,
                "documentUrl": url,
                "document": document,
            }

        try:
            expanded = jsonld.expand(
                data,
                {"documentLoader": loader, "base": "https://followthechain.net/schema.jsonld"},
            )
            if not isinstance(expanded, list):
                fail("JSON-LD expansion did not return a list")
            else:
                ok("schema.jsonld expands as JSON-LD with a local processor")
        except Exception as exc:  # noqa: BLE001
            fail(f"schema.jsonld failed JSON-LD processing: {exc}")

    if not isinstance(data, list):
        fail("schema.jsonld must be a JSON array of node objects")
        return
    if not data or any(not isinstance(item, dict) for item in data):
        fail("schema.jsonld must be a non-empty array of objects")
        return
    ok(f"schema.jsonld is a JSON array of {len(data)} node objects")
    missing_context = [
        index for index, item in enumerate(data)
        if "@context" not in item
    ]
    if missing_context:
        fail(
            "schema.jsonld array elements missing @context at indexes: "
            + ", ".join(str(i) for i in missing_context)
        )
    else:
        ok("each schema.jsonld array element carries an @context reference")


    descriptors = [item for item in data if "chain_order" in item]
    if len(descriptors) != 1:
        fail("schema.jsonld must contain exactly one chain_order descriptor node")
        return
    descriptor = descriptors[0]
    order = descriptor.get("chain_order")
    if order != CANON_ORDER:
        fail(f"chain_order must be the canon order {CANON_ORDER}, got {order}")
    else:
        ok("chain_order is the canon order")

    entities = [
        item for item in data
        if item.get("name") in ENTITY_NAMES and "predicate" not in item
    ]
    names = {node_name(item) for item in entities}
    missing = [name for name in ENTITY_NAMES if name not in names]
    if missing:
        fail("schema.jsonld is missing domain entities: " + ", ".join(missing))
    else:
        ok("schema.jsonld has the eight domain entities as array elements")

    triples = [item for item in data if "predicate" in item]
    if not triples:
        fail("schema.jsonld must contain triple nodes as array elements")
        return
    ok(f"schema.jsonld contains {len(triples)} triple nodes as array elements")

    identity_pairs = []
    for index, triple in enumerate(triples):
        pred = predicate_name(triple.get("predicate"))
        if pred not in ALLOWED_PREDICATES:
            fail(f"triple {index} uses a predicate outside the allowed set: {pred!r}")
        if "subject" not in triple or "object" not in triple or "grounding_link" not in triple:
            fail(f"triple {index} is missing subject, object, or grounding_link")
        if pred == "is-identical-to":
            identity_pairs.append(
                (
                    node_name(triple.get("subject")),
                    node_name(triple.get("object")),
                    triple.get("adjudication_status"),
                )
            )
    found = {(subj, obj) for subj, obj, _status in identity_pairs}
    if found != IDENTITY_CHAIN:
        fail(
            "identity chain must be exactly Logos=Ground, Jesus=Logos, Jesus=Ground, "
            f"got {sorted(found)}"
        )
    else:
        ok("identity chain is exactly Logos=Ground, Jesus=Logos, Jesus=Ground")
    if identity_pairs and any(status != "closed" for _s, _o, status in identity_pairs):
        fail("every identity-chain triple must have adjudication_status closed")
    elif identity_pairs:
        ok("identity chain adjudication_status is closed")


def check_defects() -> None:
    schema_path = ROOT / "defects.schema.json"
    data_path = ROOT / "defects.json"
    try:
        schema = json.loads(load_text(schema_path))
        data = json.loads(load_text(data_path))
    except json.JSONDecodeError as exc:
        fail(f"defects JSON is invalid: {exc}")
        return
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        fail("jsonschema is not installed")
        return
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(data), key=lambda item: list(item.path))
    if errors:
        fail("defects.json does not match defects.schema.json: " + errors[0].message)
    else:
        ok("defects.json validates against defects.schema.json")
    ids = [item.get("id") for item in data.get("defects", [])]
    missing = [item for item in REQUIRED_DEFECT_IDS if item not in ids]
    if missing:
        fail("defects.json is missing required ids: " + ", ".join(missing))
    else:
        ok(f"defects.json has the six required ids, {len(ids)} entries in all")
    if data.get("status") != "DRAFT_PENDING_PAUL":
        fail("defects.json status must be DRAFT_PENDING_PAUL")
    for item in data.get("defects", []):
        if item.get("status") != "DRAFT_PENDING_PAUL":
            fail(f"defect {item.get('id')} is not marked DRAFT_PENDING_PAUL")


def iter_html_links(html: str) -> list[str]:
    return re.findall(r"""(?:href|src)\s*=\s*["']([^"']+)["']""", html, flags=re.I)


def visible_text(html: str) -> str:
    stripped = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", html)
    stripped = re.sub(r"(?s)<!--.*?-->", " ", stripped)
    stripped = re.sub(r"<[^>]+>", " ", stripped)
    return unescape(re.sub(r"\s+", " ", stripped)).strip()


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
        if re.search(r"""https?://(?!followthechain\.net(?:/|"|'|$))""", raw):
            # Permit the site's own absolute URLs, including in JSON-LD context.
            # Flag other hosts.
            hosts = re.findall(r"https?://([^/\"'\s]+)", raw)
            external = [
                host
                for host in hosts
                if host
                not in {
                    "followthechain.net",
                    "www.followthechain.net",
                    "schema.org",
                    "www.w3.org",
                    "json-schema.org",
                }
            ]
            # schema.org and w3.org may appear as vocabulary prefixes in embedded JSON-LD,
            # not as page requests. They must not appear in href or src.
            href_hosts = []
            for attr in iter_html_links(raw):
                parsed = urllib.parse.urlparse(attr)
                if parsed.scheme in {"http", "https"} and parsed.netloc not in {
                    "followthechain.net",
                    "www.followthechain.net",
                }:
                    href_hosts.append(attr)
            if href_hosts:
                fail(f"{name} has external requests: " + ", ".join(href_hosts))
            elif name == "index.html":
                ok("index.html has no external href or src requests")
        for attr in iter_html_links(raw):
            local = local_path_from_url(attr)
            if local is False:
                fail(f"{name} links outside the site: {attr}")
            elif local is not None and not local.is_file():
                fail(f"{name} has a broken internal link: {attr}")
    ok("internal links in HTML resolve in the repo")

    index = load_text(ROOT / "index.html")
    if 'rel="alternate"' not in index or 'href="/llms.txt"' not in index:
        fail("index.html head must link to llms.txt")
    if 'href="/schema.jsonld"' not in index or 'href="/defects.json"' not in index:
        fail("index.html must link to schema.jsonld and defects.json")
    if 'href="/sitemap.xml"' not in index or 'href="/robots.txt"' not in index:
        fail("index.html head must link to sitemap.xml and robots.txt")
    if 'href="/styles.css"' not in index:
        fail("index.html must use the local stylesheet")
    if "cdn" in index.lower() and "cdn" in " ".join(iter_html_links(index)).lower():
        fail("index.html appears to use a CDN")
    if "<script" in index.lower() and 'type="application/ld+json"' not in index:
        fail("index.html has a script that is not JSON-LD")
    # Inline JSON-LD must match schema.jsonld.
    match = re.search(
        r'<script type="application/ld\+json">\s*(.*?)\s*</script>',
        index,
        flags=re.S,
    )
    if not match:
        fail("index.html must embed schema.jsonld inline in the head")
    else:
        try:
            inline = json.loads(match.group(1))
            on_disk = json.loads(load_text(ROOT / "schema.jsonld"))
        except json.JSONDecodeError as exc:
            fail(f"inline JSON-LD is invalid: {exc}")
        else:
            if inline != on_disk:
                fail("inline JSON-LD does not match schema.jsonld")
            else:
                ok("inline JSON-LD matches schema.jsonld")

    llms = load_text(ROOT / "llms.txt")
    visible = visible_text(index)
    # Every visible word sequence from the page should appear in llms.txt.
    missing_visible = []
    for chunk in [
        "Follow the Chain",
        "Paul André Couchoud",
        "Jesus Christ the Logos is the referent of the chain.",
        "The domains, in order, one chain with no levels:",
        "Being",
        "Identity",
        "Meaning",
        "Logic",
        "Correspondence",
        "Intelligibility",
        "Time",
        "Obligation",
        "The identity chain is closed.",
        "Logos = Ground",
        "Jesus = Logos",
        "Jesus = Ground",
        "The ultimate ground is Jesus Christ the Logos.",
        "Identity and time are first principles already invoked by the starting proposition and its utterance.",
        "Axiom one: all things hold together in him (Jesus Christ the Logos).",
        "Axiom two: he is the truth.",
        "Definition: a domain is real only if it is entailed by those two.",
        "whatever holds together is.",
        "what holds together is not what it is not.",
        "holding together is not instantaneous.",
        "held together things are sayable.",
        "the Logos is the law of non-contradiction with a name.",
        "what is said by him signifies.",
        "what he says matches what is.",
        "the one who holds can be owed.",
        "Eight derived, zero added.",
        "Theorem: no domain can be denied without employing the domain denied, each denial re-derives all eight, so the axioms are presuppositionally necessary, and the system is either Christ or it is Glorp, and Glorp entails nothing.",
    ]:
        if chunk not in llms or chunk not in visible:
            missing_visible.append(chunk)
    if missing_visible:
        fail("index.html visible text does not match llms.txt for: " + ", ".join(missing_visible))
    else:
        ok("index.html visible thesis, domains, and identity chain match llms.txt")

    issues = copy_rule_issues(visible)
    if issues:
        fail("index.html visible text fails copy rules: " + ", ".join(issues))
    else:
        ok("index.html visible text passes the copy rules")


def check_accessibility() -> None:
    html = load_text(ROOT / "index.html")
    css = load_text(ROOT / "styles.css")
    if 'lang="en"' not in html:
        fail("index.html must set lang")
    if re.search(r"<title>\s*Jesus Christ the Logos\s*</title>", html) is None:
        fail("index.html must have a title")
    if html.count("<h1>") != 1:
        fail("index.html must have exactly one h1")
    if "<main" not in html:
        fail("index.html must have a main landmark")
    if 'name="viewport"' not in html:
        fail("index.html must have a viewport meta")
    headings = [int(level) for level in re.findall(r"<h([1-6])\b", html)]
    for previous, current in zip(headings, headings[1:]):
        if current > previous + 1:
            fail(f"heading levels skip from h{previous} to h{current}")
    if re.search(r"<img\b", html, flags=re.I) and not re.search(r"<img[^>]*\balt=", html, flags=re.I):
        fail("index.html has an image without alt text")
    link_labels = re.findall(r"<a\b[^>]*>(.*?)</a>", html, flags=re.S)
    if any(not unescape(re.sub(r"<[^>]+>", "", label)).strip() for label in link_labels):
        fail("index.html has a link with no text")
    colors = dict(re.findall(r"--(bg|fg|muted|link):\s*(#[0-9a-fA-F]{3,8})", css))
    required = {"bg", "fg", "muted", "link"}
    if required <= colors.keys():
        contrasts = {
            "text": contrast_ratio(colors["fg"], colors["bg"]),
            "muted": contrast_ratio(colors["muted"], colors["bg"]),
            "link": contrast_ratio(colors["link"], colors["bg"]),
        }
        low = {name: f"{value:.2f}" for name, value in contrasts.items() if value < 4.5}
        if low:
            fail(f"color contrast below 4.5:1: {low}")
        else:
            ok(
                "accessibility sanity: lang, title, h1, main, headings, link text, "
                f"and contrast pass (text {contrasts['text']:.1f}:1)"
            )
    else:
        fail("styles.css is missing expected color variables for a contrast check")
    if "outline:" not in css:
        fail("styles.css should provide a visible focus style")



def check_naming_and_meta() -> None:
    llms = load_text(ROOT / "llms.txt")
    first = ""
    for line in llms.splitlines():
        if line.strip():
            first = line.strip()
            break
    if LOGOS_NAME not in first or COMMA_FORM in first or "," in first:
        fail(f"llms.txt first line must name {LOGOS_NAME} with no comma: {first!r}")
    else:
        ok("llms.txt first line names Jesus Christ the Logos")
    html = load_text(ROOT / "index.html")
    title_m = re.search(r"<title>(.*?)</title>", html, flags=re.S)
    title = re.sub(r"\s+", " ", title_m.group(1)).strip() if title_m else ""
    if LOGOS_NAME not in title or COMMA_FORM in title:
        fail(f"index.html title must name {LOGOS_NAME} with no comma: {title!r}")
    else:
        ok("index.html title names Jesus Christ the Logos")
    thesis_m = re.search(
        r'<p\b[^>]*class="[^"]*\bthesis\b[^"]*"[^>]*>(.*?)</p>',
        html,
        flags=re.S,
    )
    thesis = re.sub(r"<[^>]+>", " ", thesis_m.group(1) if thesis_m else "")
    thesis = re.sub(r"\s+", " ", thesis).strip()
    if LOGOS_NAME not in thesis or COMMA_FORM in thesis:
        fail(f"index thesis must name {LOGOS_NAME} with no comma: {thesis!r}")
    else:
        ok("index thesis names Jesus Christ the Logos")
    if not re.search(r'<link\b[^>]*rel=["\']canonical["\'][^>]*>', html, flags=re.I):
        fail("index.html is missing a canonical link")
    elif 'href="https://followthechain.net/"' not in html:
        fail("index.html canonical link must be https://followthechain.net/")
    else:
        ok("index.html has a canonical link to https://followthechain.net/")
    if not re.search(r'<meta\b[^>]*name=["\']description["\'][^>]*>', html, flags=re.I):
        fail("index.html is missing a meta description")
    else:
        ok("index.html has a meta description")


def check_claim_parity() -> None:
    html = load_text(ROOT / "index.html")
    visible = visible_text(html)
    match = re.search(
        r'<script type="application/ld\+json">\s*(.*?)\s*</script>',
        html,
        flags=re.S,
    )
    if not match:
        fail("index.html has no inline JSON-LD to compare with visible text")
        return
    data = json.loads(match.group(1))
    leftovers = []

    def walk(obj: object) -> None:
        if isinstance(obj, str):
            text = obj.strip()
            if len(text) < 8:
                return
            if text.startswith("http://") or text.startswith("https://"):
                return
            if text == "is-identical-to":
                return
            if text not in visible and text.lower() not in visible.lower():
                leftovers.append(text)
        elif isinstance(obj, list):
            for item in obj:
                walk(item)
        elif isinstance(obj, dict):
            for item in obj.values():
                walk(item)

    walk(data)
    if leftovers:
        fail("JSON-LD strings missing from visible text: " + ", ".join(leftovers))
    else:
        ok("JSON-LD claims of eight or more characters match visible text")


def main() -> int:
    check_required_files()
    check_cname()
    check_robots()
    check_sitemap()
    check_llms()
    check_schema()
    check_defects()
    check_html()
    check_naming_and_meta()
    check_claim_parity()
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
