"""Checks for the static databeets site (index.html and primer/index.html).

Standard library only; the browser checks use Google Chrome.

Usage, from the repository root:
    python3 -I scripts/check.py            # every check
    python3 -I scripts/check.py --static   # skip the browser checks
    python3 -I scripts/check.py --live https://databeets.xyz/   # privacy and other-origin checks on the live site
    PARTS_ORIGINAL=<path to the owner's original .excalidraw> python3 -I scripts/check.py   # also compare parts diagram

Exits 0 when every check passes, 1 otherwise. Each failure names the check and what was found.
Never prints a denylist entry from the local list, only where it matched.
"""

from __future__ import annotations

import html as _html
import html.parser
import http.server
import json
import os
import re
import socketserver
import struct
import subprocess
import sys
import tempfile
import threading
import urllib.parse
import urllib.request
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
SKIP_DIRS = {".git", "reports"}
SKIP_FILES = {"privacy/denylist.txt", "privacy/denylist-private.txt", "privacy/allow.txt"}
RESOURCE_ATTRS = {"src", "href", "srcset", "poster", "data", "action", "formaction", "xlink:href", "background"}

REQUIRED_ASSETS = [
    "assets/site.css",
    "assets/parts.png",
    "assets/parts.excalidraw",
    "assets/primer-architecture.png",
    "assets/primer-architecture.excalidraw",
    "assets/primer-rhythm.png",
    "assets/primer-rhythm.excalidraw",
    "assets/mark.svg",
    "assets/favicon.svg",
    "assets/favicon-32.png",
    "assets/favicon-16.png",
    "assets/apple-touch-icon.png",
]
PAGE_PATHS = ["index.html", "primer/index.html"]

EXPECTED_STATUS = [
    ("Kaban (server, CLI, MCP, Web UI)", "built"),
    ("Kaban.app (macOS)", "built"),
    ("Dispatcher (kaban-dispatcher)", "built"),
    ("Amy & amy-inlets", "built"),
    ("Amy.app (macOS)", "built"),
    ("bouncer", "built"),
    ("Bouncer.app (macOS)", "built"),
    ("Issue tracker sync", "planned"),
]
STATUS_TEXT = {"built": "Built", "progress": "In progress", "design": "In design", "planned": "Planned"}
LANES = ["Backlog/Inbox", "Propose", "Approve", "Implement", "Verify", "Land", "Archive", "Needs input"]

failures: list[str] = []
passes: list[str] = []


def check(name: str, problems: list[str]) -> None:
    if problems:
        failures.extend(f"{name}: {p}" for p in problems)
        print(f"FAIL  {name}")
        for p in problems:
            print(f"      {p}")
    else:
        passes.append(name)
        print(f"pass  {name}")


# ---------------------------------------------------------------- parsing


class Page(html.parser.HTMLParser):
    def __init__(self, rel_path: str) -> None:
        super().__init__(convert_charrefs=True)
        self.rel_path = rel_path
        self.tags: list[tuple[str, dict[str, str]]] = []
        self.ids: set[str] = set()
        self.rows: list[dict[str, object]] = []
        self._row: dict[str, object] | None = None
        self._cell: str | None = None
        self._in_tbody = False
        self.h: list[tuple[str, str]] = []
        self._h: list[str] | None = None
        self.lanes: list[str] = []
        self._lane: list[str] | None = None
        self._in_lanes = False
        self._in_flow = False
        self.flow_text: list[str] = []
        self.title: str = ""
        self._in_title = False
        self.text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: (v or "") for k, v in attrs}
        self.tags.append((tag, a))
        if "id" in a:
            self.ids.add(a["id"])
        cls = a.get("class", "").split()
        if tag == "title":
            self._in_title = True
        if tag == "section" and a.get("aria-labelledby") == "flow":
            self._in_flow = True
        if tag == "tbody":
            self._in_tbody = True
        if self._in_tbody and tag == "tr":
            self._row = {"head": "", "status": [], "status_text": []}
        if self._row is not None and tag == "th":
            self._cell = "head"
        if self._row is not None and tag == "span" and "status" in cls:
            self._row["status"].append([c for c in cls if c != "status"])  # type: ignore[union-attr]
            self._cell = "status"
        if tag in ("h1", "h2", "h3"):
            self._h = [tag, ""]
        if tag == "ol" and "lanes" in cls:
            self._in_lanes = True
        if self._in_lanes and tag == "strong" and self._lane is None:
            self._lane = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        if tag == "section" and self._in_flow:
            self._in_flow = False
        if tag == "tbody":
            self._in_tbody = False
        if tag == "tr" and self._row is not None:
            self.rows.append(self._row)
            self._row = None
        if tag in ("th", "span") and self._cell:
            self._cell = None
        if tag in ("h1", "h2", "h3") and self._h:
            self.h.append((self._h[0], " ".join(self._h[1].split())))
            self._h = None
        if tag == "ol":
            self._in_lanes = False
        if tag == "strong" and self._lane is not None:
            self.lanes.append("".join(self._lane).strip().rstrip("."))
            self._lane = None

    def handle_data(self, data: str) -> None:
        self.text.append(data)
        if self._in_title:
            self.title += data
        if self._in_flow:
            self.flow_text.append(data)
        if self._row is not None and self._cell == "head":
            self._row["head"] = str(self._row["head"]) + data
        if self._row is not None and self._cell == "status":
            self._row["status_text"].append(data.strip())  # type: ignore[union-attr]
        if self._h is not None:
            self._h[1] += data
        if self._lane is not None:
            self._lane.append(data)


def load_pages() -> dict[str, Page]:
    pages: dict[str, Page] = {}
    for rel in PAGE_PATHS:
        p = Page(rel)
        p.feed((ROOT / rel).read_text(encoding="utf-8"))
        pages[rel] = p
    return pages


def css_text() -> str:
    return (ROOT / "assets/site.css").read_text(encoding="utf-8")


def page_urls(p: Page) -> list[tuple[str, str, str]]:
    """(tag, attribute, url) for every URL-bearing attribute in the page."""
    out = []
    for tag, a in p.tags:
        for k, v in a.items():
            if k in RESOURCE_ATTRS and v:
                if k == "srcset":
                    out += [(tag, k, part.strip().split()[0]) for part in v.split(",") if part.strip()]
                else:
                    out.append((tag, k, v))
    return out


def css_urls() -> list[tuple[str, str, str]]:
    out = []
    css = css_text()
    for m in re.finditer(r"url\(\s*['\"]?([^'\")]+)", css):
        out.append(("css", "url", m.group(1)))
    for m in re.finditer(r"@import\s+(?:url\()?['\"]?([^'\")\s;]+)", css):
        out.append(("css", "@import", m.group(1)))
    return out


def is_other_origin(url: str) -> bool:
    u = url.strip().lower()
    return u.startswith("//") or bool(re.match(r"^[a-z][a-z0-9+.-]*:", u)) and not u.startswith(("data:", "mailto:"))


# ---------------------------------------------------------------- checks


def check_files() -> None:
    problems = []
    for f in PAGE_PATHS + REQUIRED_ASSETS:
        if not (ROOT / f).is_file():
            problems.append(f"missing {f}")
    cname = ROOT / "CNAME"
    if not cname.is_file() or cname.read_bytes() not in (b"databeets.xyz", b"databeets.xyz\n"):
        problems.append("CNAME must contain exactly databeets.xyz")
    nj = ROOT / ".nojekyll"
    if not nj.is_file() or nj.stat().st_size != 0:
        problems.append(".nojekyll must exist and be empty")
    for f in ["package.json", "_config.yml", "Gemfile", "astro.config.mjs", "mkdocs.yml"]:
        if (ROOT / f).exists():
            problems.append(f"{f} present: the site has no build step")
    check("Static files served as they are, CNAME and .nojekyll", problems)


def denylist(path: Path) -> list[tuple[str, re.Pattern[str]]]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            out.append((line, re.compile(line, re.IGNORECASE)))
    return out


def png_text(data: bytes) -> str:
    """Text held in a PNG's tEXt, iTXt and zTXt chunks."""
    out, i = [], 8
    while i + 8 <= len(data):
        n = struct.unpack(">I", data[i:i + 4])[0]
        kind, body = data[i + 4:i + 8], data[i + 8:i + 8 + n]
        if kind == b"tEXt":
            out.append(body.decode("latin-1"))
        elif kind == b"zTXt":
            k, _, rest = body.partition(b"\0")
            out.append(k.decode("latin-1") + " " + zlib.decompress(rest[1:]).decode("latin-1", "replace"))
        elif kind == b"iTXt":
            out.append(body.decode("utf-8", "replace"))
        i += 12 + n
    return "\n".join(out)


def scanned_files() -> list[Path]:
    out = []
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT).as_posix()
        if p.is_dir() or set(p.relative_to(ROOT).parts) & SKIP_DIRS or rel in SKIP_FILES:
            continue
        out.append(p)
    return out


def file_text(p: Path) -> str | None:
    data = p.read_bytes()
    if data.startswith(b"\x89PNG"):
        return png_text(data)
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def scan(texts: dict[str, str], entries: list[tuple[str, re.Pattern[str]]], private: bool) -> list[str]:
    allow = set()
    for line in (ROOT / "privacy/allow.txt").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            path, entry, *_ = line.split("\t")
            allow.add((path, entry))
    problems = []
    for rel, text in texts.items():
        for n, (raw, rx) in enumerate(entries, 1):
            if (rel, raw) in allow:
                continue
            for m in rx.finditer(text):
                line = text.count("\n", 0, m.start()) + 1
                what = f"local entry {n}" if private else f"{raw!r} matched {m.group(0)!r}"
                problems.append(f"{rel}:{line}: {what}")
    return problems


def check_privacy() -> None:
    texts, unreadable = {}, []
    for p in scanned_files():
        t = file_text(p)
        rel = p.relative_to(ROOT).as_posix()
        if t is None:
            unreadable.append(f"{rel}: binary file the scan cannot read")
        else:
            texts[rel] = t
    # Extract every Excalidraw scene's labels as plain text so JSON splitting cannot hide a phrase.
    for ex_path in sorted((ROOT / "assets").glob("*.excalidraw")):
        rel = ex_path.relative_to(ROOT).as_posix()
        scene = json.loads(ex_path.read_text(encoding="utf-8"))
        texts[f"{rel} (labels)"] = "\n".join(
            e.get("text", "") for e in scene["elements"] if e.get("type") == "text" and not e.get("isDeleted"))
    check("Privacy: committed denylist over every file in the repository", unreadable + scan(
        texts, denylist(ROOT / "privacy/denylist.txt"), private=False))
    local = ROOT / "privacy/denylist-private.txt"
    problems = []
    if not local.is_file():
        problems.append("privacy/denylist-private.txt is missing; the scan cannot run without it")
    else:
        ignored = subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q", "privacy/denylist-private.txt"])
        tracked = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--error-unmatch", "privacy/denylist-private.txt"],
                                 capture_output=True)
        if ignored.returncode != 0 or tracked.returncode == 0:
            problems.append("privacy/denylist-private.txt must be ignored by git and never tracked")
        # LICENSE carries the public MIT copyright holder line; keep scanning every other line and file.
        private_texts = dict(texts)
        if "LICENSE" in private_texts:
            private_texts["LICENSE"] = re.sub(r"(?m)^Copyright \(c\) \d{4} [^\n]+$", "", private_texts["LICENSE"])
        problems += scan(private_texts, denylist(local), private=True)
    check("Privacy: local private denylist over every file in the repository", problems)


def check_no_other_origin(pages: dict[str, Page]) -> None:
    problems = []
    for rel, p in pages.items():
        problems += [f"{rel}: <{t} {a}={u!r}>" for t, a, u in page_urls(p) if is_other_origin(u)]
        csp = [a.get("content", "") for t, a in p.tags
               if t == "meta" and a.get("http-equiv", "").lower() == "content-security-policy"]
        if not csp or "default-src 'none'" not in csp[0] or re.search(r"https?:|\*", csp[0]):
            problems.append(f"{rel}: missing or loose Content-Security-Policy meta")
    problems += [f"assets/site.css: <{t} {a}={u!r}>" for t, a, u in css_urls() if is_other_origin(u)]
    for svg in sorted((ROOT / "assets").glob("*.svg")):
        body = re.sub(r'xmlns(:\w+)?="[^"]*"', "", svg.read_text(encoding="utf-8"))
        for m in re.finditer(r'(?:href|src)\s*=\s*"([^"]+)"|url\(\s*[\'"]?([^\'")]+)', body):
            u = m.group(1) or m.group(2)
            if is_other_origin(u):
                problems.append(f"{svg.name}: {u!r}")
    check("No other origin in any page, stylesheet or image (static)", problems)


def check_no_javascript(pages: dict[str, Page]) -> None:
    problems = []
    for rel, p in pages.items():
        for t, a in p.tags:
            if t == "script":
                problems.append(f"{rel}: <script> element")
            for k, v in a.items():
                if k.startswith("on"):
                    problems.append(f"{rel}: <{t} {k}=...> event handler")
                if v.strip().lower().startswith("javascript:"):
                    problems.append(f"{rel}: <{t} {k}={v!r}>")
    check("No JavaScript in any page", problems)


def resolve_page_target(base_dir: Path, raw_path: str) -> Path:
    decoded = urllib.parse.unquote(raw_path)
    if decoded in ("", ".", "./"):
        return (base_dir / "index.html").resolve()
    target = (base_dir / decoded).resolve()
    if decoded.endswith("/") or target.is_dir():
        return (target / "index.html").resolve()
    return target


def check_links(pages: dict[str, Page]) -> None:
    problems = []
    for rel, p in pages.items():
        base_dir = (ROOT / rel).parent
        for t, a, u in page_urls(p):
            if is_other_origin(u) or u.startswith(("data:", "mailto:")):
                continue
            path, has_hash, frag = u.partition("#")
            if path:
                target = resolve_page_target(base_dir, path)
                if not target.is_file() or ROOT not in target.parents:
                    problems.append(f"{rel}: <{t} {a}={u!r}> does not resolve to a file in the site")
                    continue
                if has_hash and frag:
                    target_rel = target.relative_to(ROOT).as_posix()
                    target_page = pages.get(target_rel)
                    if target_page and frag not in target_page.ids:
                        problems.append(f"{rel}: <{t} {a}={u!r}>: no element with id {frag!r} on {target_rel}")
            elif frag and frag not in p.ids:
                problems.append(f"{rel}: <{t} {a}={u!r}>: no element with that id")
        for t, a in p.tags:
            for k in ("aria-describedby", "aria-labelledby"):
                for ref in a.get(k, "").split():
                    if ref not in p.ids:
                        problems.append(f"{rel}: <{t} {k}={ref!r}>: no element with that id")
    for t, a, u in css_urls():
        if is_other_origin(u) or u.startswith(("data:", "mailto:")):
            continue
        path, _, _ = u.partition("#")
        if path:
            target = (ROOT / "assets" / urllib.parse.unquote(path)).resolve()
            if not target.is_file() or ROOT not in target.parents:
                problems.append(f"assets/site.css: <{t} {a}={u!r}> does not resolve to a file in the site")
    check("Links, assets and references resolve across both pages", problems)


def check_content(p: Page) -> None:
    problems = []
    text = " ".join(" ".join(p.text).split())
    h1 = [h for h in p.h if h[0] == "h1"]
    if [h[1] for h in h1] != ["AI factory"]:
        problems.append(f"expected one h1 'AI factory', found {h1}")
    for need in ["The parts & ecosystem", "How work flows", "What exists today", "Install & quick start"]:
        if ("h2", need) not in p.h:
            problems.append(f"missing section heading {need!r}")
    for phrase in ["become cards on a kanban board", "plan, build and verify", "explicit gates"]:
        if phrase not in text:
            problems.append(f"the introduction does not say {phrase!r}")
    if p.lanes != LANES:
        problems.append(f"lanes in order expected {LANES}, found {p.lanes}")
    flow_text = " ".join(" ".join(p.flow_text).split())
    if flow_text.count("your gate") != 2:
        problems.append("Approve and Verify in How work flows must each be marked 'your gate'")
    if not re.search(r"Status, \d{1,2} \w+ \d{4}", text) or not re.search(r"As of \d{1,2} \w+ \d{4}", text):
        problems.append("the status note and the table must each carry an as-of date")
    if not any(t == "a" and a.get("href") == "primer/" for t, a in p.tags):
        problems.append("missing link to Primer (primer/)")
    words = len(text.split())
    if words > 1600:
        problems.append(f"the page has {words} words; keep it under 1600")
    check("Main page content: what it is, parts, flow, gates, install and Primer link", problems)


def check_primer_content(p: Page) -> None:
    problems = []
    text = " ".join(" ".join(p.text).split())
    if p.title.strip() != "Principal Engineer Primer — Databeets":
        problems.append(f"expected title 'Principal Engineer Primer — Databeets', found {p.title!r}")
    h1 = [h for h in p.h if h[0] == "h1"]
    if [h[1] for h in h1] != ["Principal Engineer Primer"]:
        problems.append(f"expected one h1 'Principal Engineer Primer', found {h1}")
    for need in [
        "1. Why a Work / Context Factory?",
        "2. System architecture & multimodal surfaces",
        "3. A day in the life (multimodal rhythm)",
        "4. Six concrete Principal work scenarios end-to-end",
        "5. How every tool fits together",
        "6. Full setup guide: boards, Org Brain, skills, dispatcher & inlets",
    ]:
        if ("h2", need) not in p.h:
            problems.append(f"missing section heading {need!r}")
    for n in range(1, 7):
        if not any(tag == "h3" and f"Scenario {n}:" in title for tag, title in p.h):
            problems.append(f"missing Scenario {n} heading")
    if not any(t == "a" and a.get("href") == "../" for t, a in p.tags):
        problems.append("missing link back to home (../)")
    if not any(t == "a" and a.get("href") == "../#install" for t, a in p.tags):
        problems.append("missing CTA link back to install section (../#install)")
    for marker in [
        "always-on host",
        "kaban-dispatcher",
        "amy-inlets",
        "Org Brain",
        "kaban-hitl",
        "org-brain-template",
        "install-skills.sh",
        "kaban-dispatcher.toml",
        "Amy.app",
    ]:
        if marker.lower() not in text.lower():
            problems.append(f"primer text missing expected term {marker!r}")
    words = len(text.split())
    if words < 1200 or words > 5500:
        problems.append(f"primer word count {words} outside expected 1200..5500 range")
    check("Primer page content: all 6 sections, 6 scenarios, full setup, nav and CTA", problems)


def check_status(p: Page) -> None:
    problems = []
    found = []
    for r in p.rows:
        st = r["status"]
        if len(st) != 1 or len(st[0]) != 1 or st[0][0] not in STATUS_TEXT:  # type: ignore[arg-type,index]
            problems.append(f"row {r['head']!r}: needs exactly one status label")
            continue
        kind = st[0][0]  # type: ignore[index]
        label = " ".join(x for x in r["status_text"] if x)  # type: ignore[union-attr]
        if label != STATUS_TEXT[kind]:
            problems.append(f"row {r['head']!r}: label text {label!r} does not match its kind {kind!r}")
        found.append((str(r["head"]).strip(), kind))
    if found != EXPECTED_STATUS:
        problems.append(f"status table expected {EXPECTED_STATUS}, found {found}")
    check("Honest status: every part labelled built, in progress, in design or planned", problems)


def check_diagrams(pages: dict[str, Page]) -> None:
    problems = []
    for rel, p in pages.items():
        imgs = [a for t, a in p.tags if t == "img"]
        for a in imgs:
            if "alt" not in a:
                problems.append(f"{rel}: <img src={a.get('src')!r}> has no alt attribute")
            elif not a["alt"].strip() and not a.get("src", "").endswith("mark.svg"):
                problems.append(f"{rel}: <img src={a.get('src')!r}> has empty alt attribute")

    idx = pages["index.html"]
    idx_imgs = [a for t, a in idx.tags if t == "img"]
    diagram = [a for a in idx_imgs if a.get("src") == "assets/parts.png"]
    if len(diagram) != 1:
        problems.append("index.html: assets/parts.png must appear once")
    else:
        d = diagram[0]
        if len(d.get("alt", "").strip()) < 20:
            problems.append("index.html: parts.png needs descriptive alt text")
        if d.get("aria-describedby") != "parts-list":
            problems.append("index.html: parts.png must reference aria-describedby='parts-list'")
    if not any(t == "a" and a.get("href") == "assets/parts.png" for t, a in idx.tags):
        problems.append("index.html: missing full-size link for parts.png")
    if not any(t == "a" and a.get("href") == "assets/parts.excalidraw" for t, a in idx.tags):
        problems.append("index.html: missing Excalidraw source link for parts.excalidraw")
    items = re.search(r'<ul class="parts" id="parts-list">(.*?)</ul>', (ROOT / "index.html").read_text(), re.S)
    n = len(re.findall(r"<li>", items.group(1))) if items else 0
    if n < 10:
        problems.append(f"index.html: parts list has {n} items; expected at least 10")

    pri = pages["primer/index.html"]
    pri_imgs = [a for t, a in pri.tags if t == "img"]
    for png, ex, desc in [
        ("../assets/primer-architecture.png", "../assets/primer-architecture.excalidraw", "arch-zones"),
        ("../assets/primer-rhythm.png", "../assets/primer-rhythm.excalidraw", "rhythm-table"),
    ]:
        matches = [a for a in pri_imgs if a.get("src") == png]
        if len(matches) != 1:
            problems.append(f"primer/index.html: {png} must appear once")
        else:
            d = matches[0]
            if len(d.get("alt", "").strip()) < 20:
                problems.append(f"primer/index.html: {png} needs descriptive alt text")
            if d.get("aria-describedby") != desc:
                problems.append(f"primer/index.html: {png} must reference aria-describedby={desc!r}")
        if not any(t == "a" and a.get("href") == png for t, a in pri.tags):
            problems.append(f"primer/index.html: missing full-size link for {png}")
        if not any(t == "a" and a.get("href") == ex for t, a in pri.tags):
            problems.append(f"primer/index.html: missing Excalidraw source link for {ex}")

    check("Diagrams: text alternatives, full-size links and Excalidraw sources", problems)


REWORDED = {"MR04P4Jg90wJbYyyfwIFm", "1CqOxzSIgpq9SxDTaRju6", "wzJz2lxTqjnqjtmQ6jfRE", "DxacsmxQIzZFyIfgdmMyJ"}


def check_diagram_original(original: Path) -> None:
    """Compares the public parts diagram with the owner's original (a local file outside this repository)."""
    a = json.loads(original.read_text(encoding="utf-8"))
    b = json.loads((ROOT / "assets/parts.excalidraw").read_text(encoding="utf-8"))
    problems = []
    if a.get("files") != b.get("files"):
        problems.append("embedded images differ")
    if a.get("appState") != b.get("appState"):
        problems.append("scene settings differ")
    if [e["id"] for e in a["elements"]] != [e["id"] for e in b["elements"]]:
        problems.append("the elements differ in number or order")
    else:
        for x, y in zip(a["elements"], b["elements"]):
            diff = sorted(k for k in set(x) | set(y) if x.get(k) != y.get(k))
            allowed = {"text", "originalText", "version", "x", "width", "height"} if x["id"] in REWORDED else set()
            if set(diff) - allowed:
                problems.append(f"element {x['id']}: unexpected change in {sorted(set(diff) - allowed)}")
            if x["id"] in REWORDED and "text" not in diff:
                problems.append(f"element {x['id']}: expected a reworded label")
    check("Diagram: only the four listed labels differ from the original", problems)


def rgb(h: str) -> tuple[float, float, float]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]


def lum(h: str) -> float:
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in rgb(h)]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a: str, b: str) -> float:
    la, lb = sorted([lum(a), lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def check_themes() -> None:
    css = css_text()
    light = dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})", css.split("@media (prefers-color-scheme: dark)")[0]))
    dm = re.search(r"@media \(prefers-color-scheme: dark\)\s*\{\s*:root\s*\{(.*?)\}", css, re.S)
    problems = []
    if not dm:
        problems.append("no dark colour set under prefers-color-scheme: dark")
        check("Light and dark themes with readable contrast (WCAG AA)", problems)
        return
    dark = {**light, **dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})", dm.group(1)))}
    if "color-scheme: light dark" not in css:
        problems.append("color-scheme: light dark is not declared")
    pairs = [
        ("text", "bg"), ("muted", "bg"), ("link", "bg"),
        ("text", "panel"), ("muted", "panel"), ("link", "panel"),
        ("built-text", "built-bg"), ("progress-text", "progress-bg"),
        ("design-text", "design-bg"), ("planned-text", "planned-bg"),
        ("gate-text", "gate-bg"),
    ]
    for name, theme in (("light", light), ("dark", dark)):
        for fg, bg in pairs:
            r = contrast(theme[fg], theme[bg])
            if r < 4.5:
                problems.append(f"{name}: --{fg} on --{bg} is {r:.2f}:1, below 4.5:1")
    check("Light and dark themes with readable contrast (WCAG AA)", problems)


# ---------------------------------------------------------------- browser checks


MEASURE = """<!doctype html><meta charset="utf-8">
<iframe id="f" src="%s" style="border:0;width:%dpx;height:900px"></iframe><pre id="o"></pre>
<script>document.getElementById('f').addEventListener('load',()=>{const d=document.getElementById('f').contentDocument;
const h1=d.querySelector('h1');const imgs=[...d.querySelectorAll('.diagram img')];
document.getElementById('o').textContent=JSON.stringify({sw:d.documentElement.scrollWidth,
 h1:h1&&h1.textContent,
 imgs:imgs.map(i=>({src:i.getAttribute('src'),w:i.getBoundingClientRect().width,done:!!(i.complete&&i.naturalWidth>0)})),
 rows:d.querySelectorAll('tbody tr').length, scripts:d.scripts.length})});</script>"""


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    """Serves the repository, plus /__measure/<width>?path=... (a wrapper page that is not part of the site)."""

    def do_GET(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        m = re.fullmatch(r"/__measure/(\d+)", parsed.path)
        if m:
            qs = urllib.parse.parse_qs(parsed.query)
            target_path = qs.get("path", ["/index.html"])[0]
            body = (MEASURE % (_html.escape(target_path, quote=True), int(m.group(1)))).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def log_message(self, *args: object) -> None:
        pass


def serve() -> tuple[socketserver.TCPServer, str]:
    handler = lambda *a, **k: QuietHandler(*a, directory=str(ROOT), **k)  # noqa: E731
    srv = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/"


def chrome(args: list[str], profile: str) -> str:
    base = [CHROME, "--headless=new", "--disable-gpu", "--no-first-run", "--disable-background-networking",
            "--disable-component-update", "--disable-sync", "--no-pings", "--disable-domain-reliability",
            "--metrics-recording-only", f"--user-data-dir={profile}", "--virtual-time-budget=5000"]
    return subprocess.run(base + args, capture_output=True, text=True, timeout=120).stdout


def check_browser_requests(url: str, expected_assets: tuple[str, ...]) -> None:
    """Loads the page (light and dark) and records every request the page itself starts."""
    problems = []
    parsed = urllib.parse.urlsplit(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    with tempfile.TemporaryDirectory() as tmp:
        for scheme in ("1", "0"):
            log = os.path.join(tmp, f"net-{scheme}.json")
            chrome([f"--log-net-log={log}", "--net-log-capture-mode=Default", f"--blink-settings=preferredColorScheme={scheme}",
                    "--window-size=1440,3000", "--screenshot=" + os.path.join(tmp, "s.png"), url], os.path.join(tmp, "p" + scheme))
            data = json.load(open(log))
            urls = set()
            for e in data.get("events", []):
                params = e.get("params") or {}
                u = params.get("url")
                if u and params.get("initiator", "").startswith(origin):
                    urls.add(u)
                if u and u.startswith(origin):
                    urls.add(u)
            requested = sorted(urls)
            others = [u for u in requested if not u.startswith(origin)]
            problems += [f"{'light' if scheme == '1' else 'dark'}: request to another origin: {u}" for u in others]
            for asset in expected_assets:
                if not any(u.endswith(asset) for u in requested):
                    problems.append(f"{'light' if scheme == '1' else 'dark'}: recording saw no request for {asset}")
    check(f"No request to another origin when the page loads (browser, {url})", problems)


def check_layout(base_url: str, target_path: str, expected_h1: str, min_rows: int, expected_imgs: int) -> None:
    """Measures the page at widths 320 to 2560 px."""
    problems = []
    q = urllib.parse.urlencode({"path": target_path})
    with tempfile.TemporaryDirectory() as tmp:
        for width in (320, 390, 768, 1440, 2560):
            out = chrome(["--window-size=2600,1000", "--dump-dom", f"{base_url}__measure/{width}?{q}"],
                         os.path.join(tmp, f"p{width}"))
            m = re.search(r'<pre id="o">(.*?)</pre>', out, re.S)
            if not m or not m.group(1):
                problems.append(f"{width}px: could not measure {target_path}")
                continue
            r = json.loads(_html.unescape(m.group(1)))
            if r["sw"] > width:
                problems.append(f"{width}px: {target_path} is {r['sw']}px wide, so it scrolls sideways")
            if r["h1"] != expected_h1 or r["rows"] < min_rows or r["scripts"]:
                problems.append(f"{width}px: {target_path} unexpected render: {r}")
            imgs = r["imgs"]
            if len(imgs) != expected_imgs or not all(i["done"] for i in imgs):
                problems.append(f"{width}px: {target_path} diagrams did not load: {imgs}")
            for i in imgs:
                if i["w"] and i["w"] < min(width - 60, 280):
                    problems.append(f"{width}px: {i['src']} only {i['w']:.0f}px wide")
                if width >= 1440 and i["w"] and i["w"] <= 46 * 16:
                    problems.append(f"{width}px: {i['src']} ({i['w']:.0f}px) is not wider than the text column")
    check(f"Readable at 320 to 2560 px without sideways scrolling ({target_path})", problems)


def check_no_js_render(base_url: str, target_path: str, needed_suffixes: tuple[str, ...]) -> None:
    """Loads the page with JavaScript turned off and checks stylesheet, images, and non-blank screenshot."""
    problems = []
    parsed = urllib.parse.urlsplit(base_url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    url = base_url.rstrip("/") + target_path
    with tempfile.TemporaryDirectory() as tmp:
        log, shot = os.path.join(tmp, "net.json"), os.path.join(tmp, "s.png")
        chrome(["--disable-javascript", f"--log-net-log={log}", "--window-size=1440,2000",
                f"--screenshot={shot}", url], os.path.join(tmp, "p"))
        urls = {(e.get("params") or {}).get("url", "") for e in json.load(open(log)).get("events", [])}
        for need in needed_suffixes:
            if not any(u.endswith(need) and u.startswith(origin) for u in urls):
                problems.append(f"with JavaScript off, {need} was not loaded")
        data = Path(shot).read_bytes() if os.path.exists(shot) else b""
        if len(data) < 20000:
            problems.append("with JavaScript off, the screenshot is missing or blank")
    check(f"Works with JavaScript turned off (browser, {target_path})", problems)


def check_live(url: str) -> None:
    body = urllib.request.urlopen(url, timeout=30).read().decode("utf-8")
    texts = {"live index.html": body}
    check("Live page: committed denylist", scan(texts, denylist(ROOT / "privacy/denylist.txt"), private=False))
    local = ROOT / "privacy/denylist-private.txt"
    if local.is_file():
        check("Live page: local denylist", scan(texts, denylist(local), private=True))
    check_browser_requests(url, ("assets/parts.png",))


def main() -> int:
    args = sys.argv[1:]
    if args[:1] == ["--live"]:
        check_live(args[1] if len(args) > 1 else "https://databeets.xyz/")
    else:
        pages = load_pages()
        check_files()
        check_privacy()
        check_no_other_origin(pages)
        check_no_javascript(pages)
        check_links(pages)
        check_content(pages["index.html"])
        check_primer_content(pages["primer/index.html"])
        check_status(pages["index.html"])
        check_diagrams(pages)
        check_themes()
        if os.environ.get("PARTS_ORIGINAL"):
            check_diagram_original(Path(os.environ["PARTS_ORIGINAL"]))
        if "--static" not in args:
            srv, url = serve()
            try:
                check_browser_requests(url, ("assets/parts.png",))
                check_browser_requests(url + "primer/", ("assets/primer-architecture.png", "assets/primer-rhythm.png"))
                check_no_js_render(url, "/", ("assets/site.css", "assets/parts.png", "assets/mark.svg"))
                check_no_js_render(url, "/primer/", (
                    "assets/site.css", "assets/primer-architecture.png", "assets/primer-rhythm.png", "assets/mark.svg"
                ))
                check_layout(url, "/index.html", "AI factory", len(EXPECTED_STATUS), 1)
                check_layout(url, "/primer/index.html", "Principal Engineer Primer", 10, 2)
            finally:
                srv.shutdown()
    print(f"\n{len(passes)} passed, {len(failures)} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
