"""Checks for the one-page site. Standard library only; the browser checks use Google Chrome.

Usage, from the repository root:
    python3 -I scripts/check.py            # every check
    python3 -I scripts/check.py --static   # skip the browser checks
    python3 -I scripts/check.py --live https://databeets.xyz/   # privacy and other-origin checks on the live page
    PARTS_ORIGINAL=<path to the owner's original .excalidraw> python3 -I scripts/check.py   # also compare the diagram

Exits 0 when every check passes, 1 otherwise. Each failure names the check and what was found.
Never prints a denylist entry from the local list, only where it matched.
"""

from __future__ import annotations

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
SITE_FILES = ["index.html", "CNAME", ".nojekyll", "assets"]
SKIP_DIRS = {".git", "reports"}
SKIP_FILES = {"privacy/denylist.txt", "privacy/denylist-private.txt", "privacy/allow.txt"}
RESOURCE_ATTRS = {"src", "href", "srcset", "poster", "data", "action", "formaction", "xlink:href", "background"}
EXPECTED_STATUS = [
    ("Kaban server", "built"),
    ("Kaban web board", "built"),
    ("Kaban app for macOS", "built"),
    ("Dispatcher (kaban-dispatcher)", "built"),
    ("Chief of staff (Amy)", "design"),
    ("Inlets", "planned"),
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
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[tuple[str, dict[str, str]]] = []
        self.ids: set[str] = set()
        self.text_by_id: dict[str, str] = {}
        self._stack: list[tuple[str, str | None]] = []
        self.rows: list[dict[str, object]] = []
        self._row: dict[str, object] | None = None
        self._cell: str | None = None
        self._in_tbody = False
        self.h: list[tuple[str, str]] = []
        self._h: list[str] | None = None
        self.lanes: list[str] = []
        self._lane: list[str] | None = None
        self._in_lanes = False
        self.text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: (v or "") for k, v in attrs}
        self.tags.append((tag, a))
        if "id" in a:
            self.ids.add(a["id"])
        cls = a.get("class", "").split()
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
        if tag == "tbody":
            self._in_tbody = False
        if tag == "tr" and self._row is not None:
            self.rows.append(self._row)
            self._row = None
        if tag in ("th", "span") and self._cell:
            self._cell = None
        if tag in ("h1", "h2", "h3") and self._h:
            self.h.append((self._h[0], self._h[1].strip()))
            self._h = None
        if tag == "ol":
            self._in_lanes = False
        if tag == "strong" and self._lane is not None:
            self.lanes.append("".join(self._lane).strip().rstrip("."))
            self._lane = None

    def handle_data(self, data: str) -> None:
        self.text.append(data)
        if self._row is not None and self._cell == "head":
            self._row["head"] = str(self._row["head"]) + data
        if self._row is not None and self._cell == "status":
            self._row["status_text"].append(data.strip())  # type: ignore[union-attr]
        if self._h is not None:
            self._h[1] += data
        if self._lane is not None:
            self._lane.append(data)


def load_page() -> Page:
    p = Page()
    p.feed((ROOT / "index.html").read_text(encoding="utf-8"))
    return p


def css_text() -> str:
    return (ROOT / "assets/site.css").read_text(encoding="utf-8")


def page_urls(p: Page) -> list[tuple[str, str, str]]:
    """(tag, attribute, url) for every URL-bearing attribute in the page, plus CSS url() and @import."""
    out = []
    for tag, a in p.tags:
        for k, v in a.items():
            if k in RESOURCE_ATTRS and v:
                if k == "srcset":
                    out += [(tag, k, part.strip().split()[0]) for part in v.split(",") if part.strip()]
                else:
                    out.append((tag, k, v))
    for m in re.finditer(r"url\(\s*['\"]?([^'\")]+)", css_text()):
        out.append(("css", "url", m.group(1)))
    for m in re.finditer(r"@import\s+(?:url\()?['\"]?([^'\")\s;]+)", css_text()):
        out.append(("css", "@import", m.group(1)))
    return out


def is_other_origin(url: str) -> bool:
    u = url.strip().lower()
    return u.startswith("//") or bool(re.match(r"^[a-z][a-z0-9+.-]*:", u)) and not u.startswith(("data:", "mailto:"))


# ---------------------------------------------------------------- checks


def check_files() -> None:
    problems = []
    for f in ["index.html", "assets/site.css", "assets/parts.png", "assets/parts.excalidraw", "assets/mark.svg",
              "assets/favicon.svg", "assets/favicon-32.png", "assets/favicon-16.png", "assets/apple-touch-icon.png"]:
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
    # The diagram's labels, as plain text, so a phrase split across JSON is still found.
    scene = json.loads((ROOT / "assets/parts.excalidraw").read_text(encoding="utf-8"))
    texts["assets/parts.excalidraw (labels)"] = "\n".join(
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


def check_no_other_origin(p: Page) -> None:
    problems = [f"<{t} {a}={u!r}>" for t, a, u in page_urls(p) if is_other_origin(u)]
    for svg in sorted((ROOT / "assets").glob("*.svg")):
        body = re.sub(r'xmlns(:\w+)?="[^"]*"', "", svg.read_text(encoding="utf-8"))
        for m in re.finditer(r'(?:href|src)\s*=\s*"([^"]+)"|url\(\s*[\'"]?([^\'")]+)', body):
            u = m.group(1) or m.group(2)
            if is_other_origin(u):
                problems.append(f"{svg.name}: {u!r}")
    csp = [a.get("content", "") for t, a in p.tags
           if t == "meta" and a.get("http-equiv", "").lower() == "content-security-policy"]
    if not csp or "default-src 'none'" not in csp[0] or re.search(r"https?:|\*", csp[0]):
        problems.append("missing or loose Content-Security-Policy meta (needs default-src 'none' and no other origins)")
    check("No other origin in the page, its stylesheet or its images (static)", problems)


def check_no_javascript(p: Page) -> None:
    problems = []
    for t, a in p.tags:
        if t == "script":
            problems.append("<script> element")
        for k, v in a.items():
            if k.startswith("on"):
                problems.append(f"<{t} {k}=...> event handler")
            if v.strip().lower().startswith("javascript:"):
                problems.append(f"<{t} {k}={v!r}>")
    check("No JavaScript in the page", problems)


def check_links(p: Page) -> None:
    problems = []
    for t, a, u in page_urls(p):
        if is_other_origin(u) or u.startswith(("data:", "mailto:")):
            continue
        path, _, frag = u.partition("#")
        if path:
            base = ROOT / "assets" if t == "css" else ROOT
            target = (base / urllib.parse.unquote(path)).resolve()
            if not target.is_file() or ROOT not in target.parents:
                problems.append(f"<{t} {a}={u!r}> does not resolve to a file in the site")
        elif frag and frag not in p.ids:
            problems.append(f"<{t} {a}={u!r}>: no element with that id")
    for t, a in p.tags:
        for k in ("aria-describedby", "aria-labelledby"):
            for ref in a.get(k, "").split():
                if ref not in p.ids:
                    problems.append(f"<{t} {k}={ref!r}>: no element with that id")
    check("Links, assets and references resolve", problems)


def check_content(p: Page) -> None:
    problems = []
    text = " ".join(" ".join(p.text).split())
    h1 = [h for h in p.h if h[0] == "h1"]
    if [h[1] for h in h1] != ["AI factory"]:
        problems.append(f"expected one h1 'AI factory', found {h1}")
    for need in ["The parts", "How work flows", "What exists today"]:
        if ("h2", need) not in p.h:
            problems.append(f"missing section heading {need!r}")
    for phrase in ["become cards on a kanban board", "plan, build and verify", "explicit gates"]:
        if phrase not in text:
            problems.append(f"the introduction does not say {phrase!r}")
    if p.lanes != LANES:
        problems.append(f"lanes in order expected {LANES}, found {p.lanes}")
    if text.count("your gate") != 2:
        problems.append("Approve and Verify must each be marked 'your gate'")
    if not re.search(r"Status, \d{1,2} \w+ \d{4}", text) or not re.search(r"As of \d{1,2} \w+ \d{4}", text):
        problems.append("the status note and the table must each carry an as-of date")
    words = len(text.split())
    if words > 1100:
        problems.append(f"the page has {words} words; keep it under 1100")
    check("Content: what it is, the parts, the flow and the gates", problems)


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


def check_diagram(p: Page) -> None:
    problems = []
    imgs = [a for t, a in p.tags if t == "img"]
    for a in imgs:
        if "alt" not in a:
            problems.append(f"<img src={a.get('src')!r}> has no alt attribute")
    diagram = [a for a in imgs if a.get("src") == "assets/parts.png"]
    if len(diagram) != 1:
        problems.append("the diagram image assets/parts.png must appear once")
    else:
        d = diagram[0]
        if len(d.get("alt", "").strip()) < 20:
            problems.append("the diagram needs a descriptive alt text")
        if d.get("aria-describedby") != "parts-list":
            problems.append("the diagram must be described by the parts list (aria-describedby=parts-list)")
    if not any(t == "a" and a.get("href") == "assets/parts.png" for t, a in p.tags):
        problems.append("no link opening the diagram full size")
    if not any(t == "a" and a.get("href") == "assets/parts.excalidraw" for t, a in p.tags):
        problems.append("no link to the diagram's Excalidraw source")
    items = re.search(r'<ul class="parts" id="parts-list">(.*?)</ul>', (ROOT / "index.html").read_text(), re.S)
    n = len(re.findall(r"<li>", items.group(1))) if items else 0
    if n < 10:
        problems.append(f"the parts list has {n} items; it must name every part in the diagram")
    check("Diagram: text alternative, full size and source", problems)


REWORDED = {"MR04P4Jg90wJbYyyfwIFm", "1CqOxzSIgpq9SxDTaRju6", "wzJz2lxTqjnqjtmQ6jfRE", "DxacsmxQIzZFyIfgdmMyJ"}


def check_diagram_original(original: Path) -> None:
    """Compares the public diagram with the owner's original (a local file outside this repository).
    Prints element ids and key names only, never the original's text."""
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
        check("Light and dark themes with readable contrast", problems)
        return
    dark = {**light, **dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})", dm.group(1)))}
    if "color-scheme: light dark" not in css:
        problems.append("color-scheme: light dark is not declared")
    pairs = [("text", "bg"), ("muted", "bg"), ("link", "bg"), ("text", "panel"), ("built-text", "built-bg"),
             ("progress-text", "progress-bg"), ("design-text", "design-bg"), ("planned-text", "planned-bg"),
             ("gate-text", "gate-bg")]
    for name, theme in (("light", light), ("dark", dark)):
        for fg, bg in pairs:
            r = contrast(theme[fg], theme[bg])
            if r < 4.5:
                problems.append(f"{name}: --{fg} on --{bg} is {r:.2f}:1, below 4.5:1")
    check("Light and dark themes with readable contrast (WCAG AA)", problems)


# ---------------------------------------------------------------- browser checks


MEASURE = """<!doctype html><meta charset="utf-8">
<iframe id="f" src="/index.html" style="border:0;width:%dpx;height:900px"></iframe><pre id="o"></pre>
<script>document.getElementById('f').addEventListener('load',()=>{const d=document.getElementById('f').contentDocument;
const h1=d.querySelector('h1');const img=d.querySelector('img[src="assets/parts.png"]');
document.getElementById('o').textContent=JSON.stringify({sw:d.documentElement.scrollWidth,
 h1:h1&&h1.textContent, imgw:img&&img.getBoundingClientRect().width, imgdone:!!(img&&img.complete&&img.naturalWidth>0),
 rows:d.querySelectorAll('tbody tr').length, scripts:d.scripts.length})});</script>"""


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    """Serves the repository, plus /__measure/<width> (a wrapper page that is not part of the site)."""

    def do_GET(self) -> None:
        m = re.fullmatch(r"/__measure/(\d+)", self.path)
        if m:
            body = (MEASURE % int(m.group(1))).encode()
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


def check_browser_requests(url: str) -> None:
    """Loads the page (light and dark) and records every request the page itself starts."""
    problems = []
    origin = urllib.parse.urlsplit(url)
    origin = f"{origin.scheme}://{origin.netloc}"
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
            if not any(u.endswith("assets/parts.png") for u in requested):
                problems.append("the recording saw no request for the diagram; the check did not observe the page")
    check(f"No request to another origin when the page loads (browser, {url})", problems)


def check_layout(url: str) -> None:
    """Measures the page at several widths. The page sits in an iframe of the given width inside a
    wrapper page served from the same local origin; only the wrapper runs a script, the page has none."""
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        for width in (320, 390, 768, 1440, 2560):
            out = chrome(["--window-size=2600,1000", "--dump-dom", f"{url}__measure/{width}"], os.path.join(tmp, f"p{width}"))
            m = re.search(r'<pre id="o">(.*?)</pre>', out, re.S)
            if not m or not m.group(1):
                problems.append(f"{width}px: could not measure the page")
                continue
            r = json.loads(html_unescape(m.group(1)))
            if r["sw"] > width:
                problems.append(f"{width}px: page is {r['sw']}px wide, so it scrolls sideways")
            if r["h1"] != "AI factory" or r["rows"] != len(EXPECTED_STATUS) or not r["imgdone"] or r["scripts"]:
                problems.append(f"{width}px: page did not render as expected: {r}")
            if r["imgw"] and r["imgw"] < min(width - 60, 280):
                problems.append(f"{width}px: diagram only {r['imgw']:.0f}px wide")
            if width >= 1440 and r["imgw"] and r["imgw"] <= 46 * 16:
                problems.append(f"{width}px: diagram ({r['imgw']:.0f}px) is not wider than the text column")
    check("Readable at 320 to 2560 px without sideways scrolling", problems)


def check_no_js_render(url: str) -> None:
    """Loads the page with JavaScript turned off and checks that its stylesheet and diagram load
    and that the screenshot is not blank. (Chrome cannot dump the DOM with scripts off.)"""
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        log, shot = os.path.join(tmp, "net.json"), os.path.join(tmp, "s.png")
        chrome(["--disable-javascript", f"--log-net-log={log}", "--window-size=1440,2000",
                f"--screenshot={shot}", url], os.path.join(tmp, "p"))
        urls = {(e.get("params") or {}).get("url", "") for e in json.load(open(log)).get("events", [])}
        for need in ("assets/site.css", "assets/parts.png", "assets/mark.svg"):
            if not any(u.endswith(need) and u.startswith(url) for u in urls):
                problems.append(f"with JavaScript off, {need} was not loaded")
        data = Path(shot).read_bytes() if os.path.exists(shot) else b""
        if len(data) < 20000:
            problems.append("with JavaScript off, the screenshot is missing or blank")
    check("Works with JavaScript turned off (browser)", problems)


def html_unescape(s: str) -> str:
    import html as _h
    return _h.unescape(s)


def check_live(url: str) -> None:
    body = urllib.request.urlopen(url, timeout=30).read().decode("utf-8")
    texts = {"live index.html": body}
    check("Live page: committed denylist", scan(texts, denylist(ROOT / "privacy/denylist.txt"), private=False))
    local = ROOT / "privacy/denylist-private.txt"
    if local.is_file():
        check("Live page: local denylist", scan(texts, denylist(local), private=True))
    check_browser_requests(url)


def main() -> int:
    args = sys.argv[1:]
    if args[:1] == ["--live"]:
        check_live(args[1] if len(args) > 1 else "https://databeets.xyz/")
    else:
        page = load_page()
        check_files()
        check_privacy()
        check_no_other_origin(page)
        check_no_javascript(page)
        check_links(page)
        check_content(page)
        check_status(page)
        check_diagram(page)
        check_themes()
        if os.environ.get("PARTS_ORIGINAL"):
            check_diagram_original(Path(os.environ["PARTS_ORIGINAL"]))
        if "--static" not in args:
            srv, url = serve()
            try:
                check_browser_requests(url)
                check_no_js_render(url)
                check_layout(url)
            finally:
                srv.shutdown()
    print(f"\n{len(passes)} passed, {len(failures)} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
