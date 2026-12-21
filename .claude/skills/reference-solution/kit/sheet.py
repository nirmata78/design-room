#!/usr/bin/env python3
"""sheet.py — the recap sheet of a reference solution: one landscape A4 sheet printed on both sides, read the evening before.

    sheet.py <solution dir>            → <solution>/SD-NN_<Title>_Recap_Sheet.pdf (two pages, gitignored) and
                                         video/publish/recap-sheet.png + recap-sheet-back.png (previews)
                                         prints one JSON object: {"status": "ok" | "sheet_failed", "errors": [...], ...}
    sheet.py <solution dir> --check    the gate only: data, fit and type size; writes nothing
    --level "EM · Staff L6/L7"         the track and level in the header (the default; or $REF_SHEET_LEVEL)

Source: <solution>/sheet.json (tracked), written in the authoring phase next to stack.json. The picture is the final C4
container view from video/svg (the recap view, with its badges), so the sheet and the video never disagree on the design.
Numbered in reading order, row by row; the hero picture carries no number:

  front  Final design (C4 container view, flows coloured) · 1 Scale · 2 Functional requirements (+ out of scope) ·
         3 Non-functional requirements · 4 Estimates (number, arithmetic, what it forces) · 5 API · 6 How V1 became Vn
         (one line per challenge) · 7 Ask first & traps (3 questions, 2 traps)
  back   8 Inside the most important container (its badged recap component view) · 9 Key contracts (verbatim; # comments
         muted, **invariants** bold) · 10 Data model (the ERD) · 11 The stack and the rival each beat (stack.json) ·
         12 Ops, SLIs, cost & org (back.ops: sli · cost · rollout · org)

Colour, for a colour duplex printer: light tints with one crisp accent and dark ink, never solid blocks (they show through).
Red means the crux everywhere: the crux estimate and challenge rows (sheet.json "crux"), the hinge table of the ERD, the traps.
C4 relationships are coloured by what they do: read blue, write amber, async or control dashed purple (a heuristic on the
label; sheet.json "flows" {"<from>-<to>": "read" | "write" | "async"} overrides one; the JSON output lists the result).
The final container view wears its versions (views.json v1 … vn): V1, the minimum that works, white with a dark grey frame;
every later container ocean blue, deeper per version, with a V-chip; the challenge table's version cells match.
The video's SVGs are untouched: the sheet recolours its own inline copies.

Gate (exit 1, every problem listed): a missing or empty field, a section with too many rows, any section whose text does not
fit its box, a page running past its A4 side, body text under 6.5 pt or a diagram's labels under 5 pt as printed.
Warnings (exit 0): a sheet without ask, traps, crux or back.ops (older sheets render without those parts).
"""
import argparse, html, json, os, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paths  # noqa: E402

LIMITS = {"scale": (3, 6), "fr": (3, 6), "nfr": (3, 6), "estimates": (4, 8), "api": (2, 6), "challenges": (3, 7)}   # 3 since spec 3.1: a mature V1 and three challenges
FIELDS = {"scale": 2, "fr": 2, "nfr": 2, "estimates": 3, "api": 3, "challenges": 4}   # challenge: push, what breaks, fix, version
MIN_TEXT_PT, MIN_DIAGRAM_PT = 6.5, 5.0
CONTRACTS = (2, 4)
PX_PER_PT = 96 / 72
LEVEL = "EM · Staff L6/L7"                      # the header's track and level: --level or REF_SHEET_LEVEL overrides it
OPS = (("sli", "Silent-failure SLIs"), ("cost", "Cost drivers & levers"), ("rollout", "Rollout & blast radius"),
       ("org", "Org / team seam"))
ASK, TRAPS = 3, 2

# Print palette: light tints, one crisp accent, dark ink (duplex-friendly: no solid blocks to show through the page).
CRUX = ("#FEF2F2", "#DC2626", "#991B1B")
FLOW = {"read": "#1D4ED8", "write": "#C2410C", "async": "#6D28D9"}
FLOW_LABEL = {"read": "read", "write": "write", "async": "async · control"}
ERD_KIND = {"#4285f4": ("#EFF6FF", "#2563EB", "#1E3A8A"), "#ea4335": CRUX,
            "#202124": ("#F1F5F9", "#334155", "#0F172A"), "#5f6368": ("#F8FAFC", "#64748B", "#334155")}
ARCH = {"A": "#0E7490", "B": "#BE185D", "C": "#1D4ED8", "D": "#4D7C0F", "E": "#7C3AED", "F": "#B45309", "G": "#C2410C",
        "H": "#0F766E", "I": "#6D28D9", "J": "#A16207", "K": "#334155"}
ASYNC_RE = re.compile(r"kafka|\bevents?\b|queue|\bsse\b|pub.?sub|relay|replicat|stream|async|consum|invalidat|prometheus|"
                      r"deltas|lanes|webhook|synthetic|tails|push|apns|fcm|wakes", re.I)
WRITE_RE = re.compile(r"^\s*(post|put|patch|delete|counts)\b|\b(writes?|deletes|drops|inserts?|upserts?|zadd|backfills?|creates?|appends?|leases?|"
                      r"purges?|swaps?|withdraws?|emits?|records?|updates?|outbox|edits?|kills?|publishe?s?|versions)\b", re.I)


def e(s):
    """Escape, then allow <b>, <i>, <code> and <br> (the data's only markup)."""
    t = html.escape(str(s), quote=False)
    return re.sub(r"&lt;(/?)(b|i|code|br)&gt;", r"<\1\2>", t)


def rel(p: pathlib.Path) -> str:
    return str(p.relative_to(paths.REPO)) if p.is_relative_to(paths.REPO) else str(p)


def _idx(v):
    return [v] if isinstance(v, int) else list(v or [])


def load(sol: pathlib.Path):
    f = sol / "sheet.json"
    if not f.exists():
        return None, [f"{rel(f)} is missing: write it in the authoring phase (SKILL.md step 6, the SD-25 example)"], []
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError as ex:
        return None, [f"sheet.json is not valid JSON: {ex}"], []
    errs = [f"sheet.json: '{k}' is missing or empty" for k in ("id", "title", "thesis", "view", "v1", *LIMITS) if not d.get(k)]
    warn = []
    for k, (lo, hi) in LIMITS.items():
        rows = d.get(k) or []
        if rows and not lo <= len(rows) <= hi:
            errs.append(f"sheet.json: '{k}' has {len(rows)} rows; the sheet holds {lo}–{hi} (keep the ones you would say first)")
        for i, r in enumerate(rows):
            if not isinstance(r, list) or len(r) != FIELDS[k] or not all(str(x).strip() for x in r):
                errs.append(f"sheet.json: {k}[{i}] must be {FIELDS[k]} non-empty strings, got {r!r}")
    svg = sol / "video" / "svg" / f"{d.get('view', '')}.svg"
    if d.get("view") and not svg.exists():
        errs.append(f"sheet.json: view {d['view']!r} has no {rel(svg)}: run the diagrams stage (use the recap view)")
    back = d.get("back") or {}
    for k in ("component", "component_title", "erd", "contracts"):
        if not back.get(k):
            errs.append(f"sheet.json: 'back.{k}' is missing (the back page: the badged component view of the most important "
                        "container, the ERD, 2–4 key contracts)")
    for k in ("component", "erd"):
        f2 = sol / "video" / "svg" / f"{back.get(k, '')}.svg"
        if back.get(k) and not f2.exists():
            errs.append(f"sheet.json: back.{k} {back[k]!r} has no {rel(f2)}")
    cs = back.get("contracts") or []
    if cs and not CONTRACTS[0] <= len(cs) <= CONTRACTS[1]:
        errs.append(f"sheet.json: 'back.contracts' has {len(cs)}; the back page holds {CONTRACTS[0]}–{CONTRACTS[1]}")
    for i, c in enumerate(cs):
        if not isinstance(c, list) or len(c) != 2 or not all(str(x).strip() for x in c):
            errs.append(f"sheet.json: back.contracts[{i}] must be [title, verbatim text], got {c!r}")
        elif str(c[1]).count("**") % 2:
            errs.append(f"sheet.json: back.contracts[{i}] has an unpaired ** (bold marks an invariant: **like this**)")
    # The recall aids: optional for older sheets, so a missing one is a warning, a malformed one an error.
    for k, n in (("ask", ASK), ("traps", TRAPS)):
        v = d.get(k)
        if v is None:
            warn.append(f"sheet.json: '{k}' is missing ({n} short lines for the ASK FIRST & TRAPS bar on the front)")
        elif not isinstance(v, list) or len(v) != n or not all(str(x).strip() for x in v):
            errs.append(f"sheet.json: '{k}' must be {n} non-empty strings")
    ops = back.get("ops")
    if ops is None:
        warn.append("sheet.json: 'back.ops' is missing (sli · cost · rollout · org: the OPS, SLIs, COST & ORG strip on the back)")
    elif not isinstance(ops, dict) or any(not str(ops.get(k, "")).strip() for k, _ in OPS):
        errs.append(f"sheet.json: 'back.ops' needs the four keys {[k for k, _ in OPS]}, each one non-empty string")
    crux = d.get("crux")
    if crux is None:
        warn.append("sheet.json: 'crux' is missing ({\"estimates\": [n], \"challenges\": [n]}, 1-based: the rows the sheet marks in red)")
    else:
        for k in ("estimates", "challenges"):
            for i in _idx(crux.get(k)):
                if not isinstance(i, int) or not 1 <= i <= len(d.get(k) or []):
                    errs.append(f"sheet.json: crux.{k} {i!r} is not a row number of '{k}'")
    for k, v in (d.get("flows") or {}).items():
        if v not in FLOW:
            errs.append(f"sheet.json: flows[{k!r}] = {v!r}; use one of {list(FLOW)}")
    if not (sol / "stack.json").exists():
        errs.append("stack.json is missing: section 11 is its summary rows")
    return d, errs, warn


def archetype(sid: str):
    """'B · Social' from questions/<letter>-*.md (the archetype) and the bank row's Domain column."""
    letter = next((f.name[0] for f in sorted((paths.REPO / "questions").glob("[A-K]-*.md"))
                   if re.search(rf"^### {re.escape(sid)} ", f.read_text(encoding="utf-8"), flags=re.M)), None)
    bank = paths.REPO / "Question-Bank.md"
    row = re.search(rf"^\| {re.escape(sid)} \|(.*)$", bank.read_text(encoding="utf-8"), flags=re.M) if bank.exists() else None
    dom = row.group(1).split("|")[3].strip() if row else ""
    return (letter, f"{letter} · {dom or 'archetype'}") if letter else (None, None)


def svg_of(sol, name):
    t = (sol / "video" / "svg" / f"{name}.svg").read_text(encoding="utf-8")
    return re.sub(r'\swidth="[\d.]+"\s+height="[\d.]+"', "", t, count=1).replace(' xmlns="http://www.w3.org/2000/svg"', "", 1)


def flow_of(texts: str) -> str:
    return "async" if ASYNC_RE.search(texts) else "write" if WRITE_RE.search(texts) else "read"


def color_c4(svg: str, overrides: dict, seen: dict, pal: dict | None = None) -> str:
    """Colour each relationship by what it does (read, write, async/control); the video keeps the locked grey look.
    pal: {"read", "write", "async"} colours (the sheet's print colours by default; the social card passes its own)."""
    pal = pal or FLOW
    mk = re.search(r'<marker id="([^"]+)"(.*?)</marker>', svg, flags=re.S)
    if mk:
        extra = "".join(f'<marker id="{mk.group(1)}-{k}"' + re.sub(r'fill="#[0-9A-Fa-f]+"', f'fill="{c}"', mk.group(2)) + "</marker>"
                        for k, c in pal.items())
        svg = svg.replace(mk.group(0), mk.group(0) + extra, 1)

    def one(m):
        key, body = m.group(1), m.group(2)
        texts = html.unescape(" ".join(re.findall(r">([^<]+)</text>", body)))
        f = overrides.get(key) or flow_of(texts)
        seen[key] = f
        col = pal[f]
        body = re.sub(r'(<path [^>]*?)stroke="#[0-9A-Fa-f]+"', rf'\1stroke="{col}"', body, count=1)
        if f != "async":
            body = re.sub(r'(<path [^>]*?) stroke-dasharray="[^"]*"', r"\1", body, count=1)
        if mk:
            body = body.replace(f'url(#{mk.group(1)})', f'url(#{mk.group(1)}-{f})')
        body = re.sub(r'(<text [^>]*font-style="italic"[^>]*?)fill="#[0-9A-Fa-f]+"|(<text [^>]*?)fill="#[0-9A-Fa-f]+"([^>]*font-style="italic")',
                      lambda q: (q.group(1) + f'fill="{col}"') if q.group(1) else (q.group(2) + f'fill="{col}"' + q.group(3)), body)
        return f'<g class="c4-rel f-{f}" data-k="l:{key}">{body}</g>'
    return re.sub(r'<g class="c4-rel" data-k="l:([^"]+)">(.*?)</g>', one, svg, flags=re.S)


def color_erd(svg: str) -> str:
    """Table headers as a light tint with a crisp accent band and dark text, instead of solid blocks of ink."""
    def head(m):
        x, y8, hw, v, w, col, tattrs = m.groups()
        fill, acc, ink = ERD_KIND.get(col.lower(), ERD_KIND["#4285f4"])
        band = f'<path d="M{x},{y8} a8,8 0 0 1 8,-8 h{hw} a8,8 0 0 1 8,8 v-1 h-{w} z" fill="{acc}"/>'
        return (f'<path d="M{x},{y8} a8,8 0 0 1 8,-8 h{hw} a8,8 0 0 1 8,8 v{v} h-{w} z" fill="{fill}"/>{band}'
                f'<text {tattrs}fill="{ink}">')
    svg = re.sub(r'<path d="M([\d.]+),([\d.]+) a8,8 0 0 1 8,-8 h([\d.]+) a8,8 0 0 1 8,8 v([\d.]+) h-([\d.]+) z" fill="(#\w+)"/>\s*'
                 r'<text ([^>]*?)fill="#fff">', head, svg)
    # the hinge table's frame in the crux colour
    svg = re.sub(r'(<rect [^>]*?)stroke="#5f6368" stroke-width="1.4"(/>\s*<path d="[^"]*" fill="' + CRUX[0] + '")',
                 rf'\1stroke="{CRUX[1]}" stroke-width="2.4"\2', svg)

    def legend(m):
        return re.sub(r'rx="3" fill="(#\w+)"', lambda q: 'rx="3" fill="{0}" stroke="{1}" stroke-width="2"'.format(
            *ERD_KIND.get(q.group(1).lower(), ERD_KIND["#4285f4"])[:2]), m.group(0))
    return re.sub(r'<g data-k="legend">.*?</g>', legend, svg, flags=re.S)


# The final container view says which version built each container: V1 (the minimum that works) stays white with a dark
# grey frame; everything the challenges added is ocean blue, deeper for each later version, with a V-chip on its corner.
# Sky/ocean blues, not the royal blue of the read arrows; amber and purple are the other flows, red is the crux.
V1_STYLE = ("#FFFFFF", "#1F2937", "#111827", "#374151")          # fill, frame, ink, chip
ENH_RAMP = (("#F0F9FF", "#7DD3FC", "#0C4A6E", "#0EA5E9"), ("#E0F2FE", "#38BDF8", "#0C4A6E", "#0284C7"),
            ("#BAE6FD", "#0284C7", "#082F49", "#0369A1"), ("#7DD3FC", "#0369A1", "#082F49", "#075985"))

def versions(sol: pathlib.Path, view: str) -> dict:
    """{element id: 'V1' | 'V2' …} from views.json: v1 … vn derived from the same master view; 'new' or first shown."""
    f = sol / "views.json"
    if not f.exists():
        return {}
    vs = json.loads(f.read_text(encoding="utf-8")).get("views", {})
    master = (vs.get(view) or {}).get("from")
    seq = sorted(((int(m.group(1)), v) for k, v in vs.items() if (m := re.fullmatch(r"v(\d+)", k)) and v.get("from") == master),
                 key=lambda x: x[0])
    if not seq or not master or master not in vs:
        return {}
    ids = {c for row in vs[master].get("grid", []) for c in row.split() if c != "."}
    out = {}
    for n, v in seq:                      # a container belongs to the first version that shows it
        for i in sorted(ids - set(v.get("hide") or [])):
            out.setdefault(i, f"V{n}")
    return out


def ver_style(v: str, top: int):
    """(fill, accent, ink) for version v when the final version is Vtop."""
    n = int(str(v)[1:]) if re.fullmatch(r"V\d+", str(v)) else top
    if n <= 1:
        return V1_STYLE
    k = len(ENH_RAMP) - 1 if top <= 2 else round((n - 2) * (len(ENH_RAMP) - 1) / max(1, top - 2))
    return ENH_RAMP[max(0, min(k, len(ENH_RAMP) - 1))]


def _bbox(body: str):
    xs, ys = [], []
    for r in re.finditer(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"', body):
        x, y, w, h = map(float, r.groups()); xs += [x, x + w]; ys += [y, y + h]
    for r in re.finditer(r'<ellipse cx="([\d.]+)" cy="([\d.]+)" rx="([\d.]+)" ry="([\d.]+)"', body):
        cx, cy, rx, ry = map(float, r.groups()); xs += [cx - rx, cx + rx]; ys += [cy - ry, cy + ry]
    for pth in re.findall(r'<path d="([^"]+)"[^>]*stroke-width="3"', body)[:1]:
        for a in re.finditer(r"A([\d.]+),([\d.]+) [\d.]+ \d \d ([\d.]+),([\d.]+)", pth):
            rx, ry, x, y = map(float, a.groups()); xs.append(x); ys += [y + ry, y - ry]
        for m in re.finditer(r"[ML]([\d.]+),([\d.]+)", pth):
            xs.append(float(m.group(1))); ys.append(float(m.group(2)))
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def color_versions(svg: str, ver: dict) -> str:
    """Recolour the containers (blue-framed boxes) of the final view by the version that added them."""
    if not ver:
        return svg
    top = max(int(v[1:]) for v in ver.values())
    acc0 = "#1A73E8"

    def el(m):
        key, body = m.group(1), m.group(2)
        container = f'stroke="{acc0}"' in body
        if key not in ver or (not container and ver[key] == "V1"):     # people and systems there from the start keep their look
            return m.group(0)
        fill, acc, ink, chipc = ver_style(ver[key], top)
        b = _bbox(body)
        if container:
            body = body.replace('fill="#FFFFFF"', f'fill="{fill}"').replace(acc0, acc)
            body = body.replace('fill="#174EA6"', f'fill="{ink}"').replace('fill="#1967D2"', f'fill="{ink}"')
        else:                                    # an external system or person a challenge added: same blue, own shape
            for a, z in (("#F1F3F4", fill), ("#E8F0FE", fill), ("#80868B", acc)):
                body = body.replace(f'"{a}"', f'"{z}"')
            body = body.replace('stroke="#174EA6"', f'stroke="{acc}"')
            body = re.sub(r'(font-weight="700" )fill="#[0-9A-Fa-f]+"', rf'\1fill="{ink}"', body)
        chip = ""
        if b and ver[key] != "V1":
            x2, y2 = b[2], b[3]
            chip = (f'<g class="vchip"><rect x="{x2 - 70:.1f}" y="{y2 - 17:.1f}" width="56" height="32" rx="16" fill="{chipc}" '
                    f'stroke="#FFFFFF" stroke-width="2.5"/><text x="{x2 - 42:.1f}" y="{y2 + 5.5:.1f}" font-family="Inter, Roboto, sans-serif" '
                    f'font-size="19" font-weight="800" fill="#FFFFFF" text-anchor="middle">{ver[key]}</text></g>')
        return f'<g class="c4-el v-{ver[key].lower()}" data-k="e:{key}">{body}{chip}</g>'
    svg = re.sub(r'<g class="c4-el" data-k="e:([^"]+)">(.*?)</g>', el, svg, flags=re.S)

    def badge(m):
        key, body = m.group(1), m.group(2)
        if key not in ver:
            return m.group(0)
        _, acc, ink, _ = ver_style(ver[key], top)
        body = body.replace(f'stroke="{acc0}"', f'stroke="{acc}"').replace('fill="#1967D2"', f'fill="{ink}"')
        return f'<g class="c4-pill" data-k="p:badge:{key}">{body}</g>'
    return re.sub(r'<g class="c4-pill" data-k="p:badge:([^"]+)">(.*?)</g>', badge, svg, flags=re.S)


def ver_key(ver: dict) -> str:
    """The legend: V1 MVP, then one swatch per later version."""
    if not ver:
        return ""
    top = max(int(v[1:]) for v in ver.values())
    items = []
    for n in range(1, top + 1):
        if f"V{n}" not in ver.values():
            continue
        fill, acc, _, _ = ver_style(f"V{n}", top)
        items.append(f'<i style="--vf:{fill};--va:{acc}">{"V1 · MVP" if n == 1 else f"V{n}"}</i>')
    return '<small class="vers">' + "".join(items) + "</small>"


def contract(text: str) -> str:
    """Verbatim, with # / -- / // comments muted and **invariants** in bold."""
    out = []
    for ln in str(text).split("\n"):
        ln = html.escape(ln, quote=False)
        ln = re.sub(r"(^|\s)((?:#|--|//)(?:\s.*)?)$", r'\1<span class="cm">\2</span>', ln, count=1)
        out.append(ln)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", "\n".join(out))


def flow_key():
    return '<small class="flows">' + "".join(f'<i class="k-{k}">{FLOW_LABEL[k]}</i>' for k in FLOW) + "</small>"


def build_html(sol: pathlib.Path, d: dict, level: str, flows_seen: dict) -> str:
    over = d.get("flows") or {}
    ver = versions(sol, d["view"])
    svg = color_versions(color_c4(svg_of(sol, d["view"]), over, flows_seen), ver)
    last = next((r[3] for r in reversed(d.get("challenges") or []) if re.fullmatch(r"V\d+", str(r[3]).strip())), "Vn")
    crux = d.get("crux") or {}
    ce, cc = set(_idx(crux.get("estimates"))), set(_idx(crux.get("challenges")))
    letter, arch = archetype(d["id"])

    def sec(n, cls, title, body, extra=""):
        badge = f"<span>{n}</span>" if n else '<span class="hero">◆</span>'
        return f'<section class="{cls}"><h2>{badge}{title}{extra}</h2>{body}</section>'
    rows = lambda items, f: "".join(f(*r) for r in items)
    sep = lambda v: e(v).replace(" · ", '<i class="sep">·</i>')
    side = lambda s: ('<div class="side">' + (f'<span class="arch" style="--ac:{ARCH.get(letter, "#334155")}">{e(arch)}</span>' if arch else "")
                      + f'<span class="pg">{s}</span></div>')
    tag = '<em class="crux-tag">crux</em>'
    vtop = max([int(v[1:]) for v in ver.values()] or [0])

    def vtag(v):          # the version cell in the colour its containers wear on the container view
        m = re.match(r"(V\d+)(.*)$", str(v).strip())
        if not m or not vtop:
            return e(v)
        fill, acc, ink, _ = ver_style(m.group(1), vtop)
        return f'<span class="vt" style="--vf:{fill};--va:{acc};--vi:{ink}">{e(m.group(1))}</span>{e(m.group(2))}'
    scale = '<div class="tiles">' + rows(d["scale"], lambda v, l: f'<div><b>{sep(v)}</b><span>{e(l)}</span></div>') + "</div>"
    fr = ('<dl>' + rows(d["fr"], lambda n, t: f"<dt>{e(n)}</dt><dd>{e(t)}</dd>") + "</dl>" +
          (f'<p class="out"><b>Out, on purpose:</b> {e(d["out"])}</p>' if d.get("out") else ""))
    nfr = '<dl class="num">' + rows(d["nfr"], lambda v, t: f"<dt>{e(v)}</dt><dd>{e(t)}</dd>") + "</dl>"
    est = ('<table class="est"><tr><th>Number</th><th>Arithmetic</th><th>Forces</th></tr>' +
           rows(enumerate(d["estimates"], 1), lambda i, r: f'<tr{" class=crux" if i in ce else ""}><td><b>{e(r[0])}</b>'
                f'{tag if i in ce else ""}</td><td>{e(r[1])}</td><td>{e(r[2])}</td></tr>') + "</table>")
    api = ('<table class="api">' +
           rows(d["api"], lambda c, r, s: f"<tr><td><code>{e(c)}</code><br><span class='ret'>→ {e(r)}</span></td><td class='tag'>{e(s)}</td></tr>") + "</table>")
    ch = (f'<p class="v1"><b>V1</b> {e(d["v1"])}</p><table class="ch"><tr><th>#</th><th>The push, and what breaks</th><th>The fix</th><th></th></tr>' +
          rows(enumerate(d["challenges"], 1), lambda i, r: f'<tr{" class=crux" if i in cc else ""}><td>{i}</td><td><b>{e(r[0])}</b>'
               f'{tag if i in cc else ""} <span class="br">— {e(r[1])}</span></td><td>{e(r[2])}</td><td class="tag">{vtag(r[3])}</td></tr>') + "</table>")
    ask = ""
    if d.get("ask") or d.get("traps"):
        ask = sec(7, "s-ask", "Ask first &amp; traps",
                  '<div class="askrow">' + "".join(f'<p class="q"><b>{i}</b>{e(q)}</p>' for i, q in enumerate(d.get("ask") or [], 1)) +
                  "".join(f'<p class="trap"><b>✗</b>{e(t)}</p>' for t in d.get("traps") or []) + "</div>")
    body = (side("Front · 1/2") +
            f'<header><div class="ttl"><div class="id">{e(d["id"])} · {e(level)} · recap sheet</div><h1>{e(d["title"])}</h1>'
            f'<p class="thesis">{e(d["thesis"])}</p></div>' + sec(1, "s-scale", "Scale", scale) + '</header>'
            f'<main class="f{" has-ask" if ask else ""}">' +
            sec(None, "s-view", f"Final design · C4 container view ({e(last)})", f'<figure>{svg}</figure>', ver_key(ver) + flow_key()) +
            sec(2, "s-fr", "Functional requirements", fr) +
            sec(3, "s-nfr", "Non-functional requirements", nfr) +
            sec(4, "s-est", "Estimates", est) +
            sec(5, "s-api", "API", api) +
            sec(6, "s-ch", f"How V1 became {e(last)}", ch) + ask +
            "</main>")
    import stack
    bk = d["back"]
    wire = "".join(f'<div class="wire"><b>{e(t)}</b><pre>{contract(c)}</pre></div>' for t, c in bk["contracts"])
    st = ('<table class="stk"><tr><th>Container</th><th>Choice</th><th>Rejected</th><th>The deciding reason</th></tr>' +
          "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in stack.load(sol).summary()) + "</table>")
    ops = bk.get("ops")
    opsec = sec(12, "s-ops", "Ops, SLIs, cost &amp; org", '<div class="opsrow">' + "".join(
        f'<p><span class="t">{html.escape(t)}</span>{e(ops[k])}</p>' for k, t in OPS) + "</div>") if ops else ""
    comp = color_c4(svg_of(sol, bk["component"]), over, flows_seen)
    back = (side("Back · 2/2") +
            f'<header class="slim"><div class="ttl"><div class="id">{e(d["id"])} · {e(level)} · recap sheet, back</div>'
            f'<h1>{e(d["title"])}: inside, data and contracts</h1></div></header>'
            f'<main class="b{" has-ops" if ops else ""}"><div class="lc">' +
            sec(8, "s-comp", f"Inside the {e(bk['component_title'])} · C4 component view", f'<figure>{comp}</figure>', flow_key()) +
            sec(10, "s-erd", "Data model · where each piece of state lives", f'<figure>{color_erd(svg_of(sol, bk["erd"]))}</figure>') +
            '</div><div class="rc">' +
            sec(9, "s-wire", "Key contracts", wire) +
            sec(11, "s-stack", "The stack, and the rival each beat", st) + opsec +
            "</div></main>")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{e(d['id'])} recap sheet</title>
<link rel="stylesheet" href="google-theme.css"><style>{CSS}</style></head><body><div class="sheet">{body}</div><div class="sheet">{back}</div></body></html>"""


CSS = """
@page { size: A4 landscape; margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { background: #fff; }
:root { --blue: #1D4ED8; --blue-t: #EFF6FF; --blue-i: #1E3A8A;  --green: #15803D; --green-t: #F0FDF4; --green-i: #14532D;
        --amber: #B45309; --amber-t: #FFFBEB; --amber-i: #78350F;  --indigo: #4338CA; --indigo-t: #EEF2FF; --indigo-i: #312E81;
        --slate: #334155; --slate-t: #F1F5F9; --slate-i: #0F172A;  --teal: #0F766E; --teal-t: #F0FDFA; --teal-i: #134E4A;
        --crux: #DC2626; --crux-t: #FEF2F2; --crux-i: #991B1B;
        --read: #1D4ED8; --write: #C2410C; --async: #6D28D9; }
body { font-family: var(--body); color: var(--g-ink); font-size: 7.4pt; line-height: 1.28; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
/* 7 mm on every edge: clear of a duplex printer's ~4 mm unprintable band on both sides; 11 mm costs the diagrams ~15 % of their type size */
.sheet { position: relative; width: 297mm; height: 210mm; padding: 7mm; display: flex; flex-direction: column; gap: 2mm; overflow: hidden; break-after: page; }
.side { position: absolute; top: 7mm; right: 7mm; display: flex; gap: 1.4mm; align-items: center; z-index: 2; }
.side span { font: 700 6.6pt var(--body); letter-spacing: .1em; text-transform: uppercase; border-radius: 1.6mm; padding: 0.35mm 1.6mm; }
.side .arch { color: var(--ac); border: 0.3mm solid var(--ac); background: color-mix(in srgb, var(--ac) 9%, white); }
.side .pg { color: var(--slate); border: 0.3mm solid #CBD5E1; background: var(--slate-t); }
header { display: grid; grid-template-columns: 38% 1fr; column-gap: 5mm; align-items: end; border-bottom: 0.5mm solid var(--blue); padding-bottom: 1.6mm; }
header .id { font: 700 6.8pt var(--body); letter-spacing: .12em; text-transform: uppercase; color: var(--blue-i); }
header h1 { font: 700 15pt/1.1 var(--display); letter-spacing: -.01em; }
header .thesis { margin-top: 0.8mm; font-size: 7.2pt; color: var(--g-muted); font-style: italic; }
main { flex: 1; min-height: 0; display: grid; gap: 1.8mm 3mm; grid-template-columns: repeat(12, 1fr); }
main.f { grid-template-rows: minmax(0, var(--hero, 1.4fr)) minmax(0, 1fr);
         grid-template-areas: "vw vw vw vw vw vw vw vw fr fr fr fr" "es es es es ap ap ap ch ch ch ch ch"; }
main.f.has-ask { grid-template-rows: minmax(0, var(--hero, 1.4fr)) minmax(0, 1fr) auto;
         grid-template-areas: "vw vw vw vw vw vw vw vw fr fr fr fr" "es es es es ap ap ap ch ch ch ch ch" "ak ak ak ak ak ak ak ak ak ak ak ak"; }
main > section, main section, .s-scale { --ac: var(--blue); --tint: var(--blue-t); --ink: var(--blue-i); }
main > section { min-height: 0; overflow: hidden; border-top: 0.45mm solid var(--ac); padding-top: 1mm; }
.s-view { grid-area: vw; display: flex; flex-direction: column; }
.s-fr { grid-area: fr; --ac: var(--green); --tint: var(--green-t); --ink: var(--green-i); }
.s-est { grid-area: es; --ac: var(--amber); --tint: var(--amber-t); --ink: var(--amber-i); }
.s-api { grid-area: ap; } .s-ch { grid-area: ch; --ac: var(--indigo); --tint: var(--indigo-t); --ink: var(--indigo-i); }
.s-ask { grid-area: ak; --ac: var(--teal); --tint: var(--teal-t); --ink: var(--teal-i); display: flex; gap: 3mm; align-items: flex-start; }
.s-scale h2 { margin-bottom: 0.6mm; }
h2 { font: 700 7pt var(--body); letter-spacing: .1em; text-transform: uppercase; color: var(--ink); margin-bottom: 1mm; display: flex; gap: 1.6mm; align-items: center; }
h2 > span { display: inline-grid; place-items: center; width: 3.8mm; height: 3.8mm; border-radius: 50%; background: var(--tint);
            border: 0.35mm solid var(--ac); color: var(--ink); font-size: 6.6pt; letter-spacing: 0; flex: none; }
h2 > span.hero { border-radius: 0.8mm; font-size: 6.5pt; }
.flows { margin-left: auto; display: flex; gap: 2.4mm; font: 600 6.5pt var(--body); letter-spacing: .04em; text-transform: none; }
.flows i { font-style: normal; display: inline-flex; align-items: center; gap: 1mm; color: var(--g-muted); }
.flows i::before { content: ""; width: 5mm; height: 0; border-top: 0.6mm solid; }
.flows .k-read::before { color: var(--read); } .flows .k-write::before { color: var(--write); }
.vers { display: flex; gap: 1.4mm; margin-left: auto; font: 700 6.5pt var(--body); letter-spacing: .02em; text-transform: none; }
.vers + .flows { margin-left: 3mm; }
.vers i { font-style: normal; padding: 0.2mm 1.4mm; border-radius: 1.6mm; background: var(--vf); border: 0.35mm solid var(--va); color: #0F172A; }
.vt { border-radius: 0.6mm; background: var(--vf); box-shadow: inset 0 -0.5mm 0 var(--va); color: var(--vi); font-weight: 800; }
.flows .k-async::before { color: var(--async); border-top-style: dashed; }
.tiles { display: flex; gap: 1.8mm; }
.tiles > div { flex: 1; background: var(--blue-t); border-left: 0.8mm solid var(--blue); border-radius: 0 1.2mm 1.2mm 0; padding: 0.7mm 1.4mm 0.8mm 1.8mm; }
.tiles b { display: block; font: 700 10.5pt/1.1 var(--display); white-space: nowrap; color: var(--blue-i); }
.tiles .sep { font-style: normal; color: #94A3B8; margin: 0 1.2mm; font-weight: 400; }
.tiles span { color: var(--slate); font-size: 6.7pt; }
figure { flex: 1; min-height: 0; display: flex; align-items: center; justify-content: center; }
figure svg { width: 100%; height: 100%; max-width: 100%; }
.c4-rel path[marker-end] { stroke-width: 3.2; }
.c4-rel text { paint-order: stroke; stroke: #FFFFFF; stroke-width: 4px; stroke-linejoin: round; }
dl { display: grid; grid-template-columns: auto 1fr; gap: 0.7mm 2mm; }
dt { font-weight: 700; white-space: nowrap; color: var(--green-i); } dl.num dt { font: 700 8pt var(--display); }
.out { margin-top: 1.2mm; color: var(--g-muted); } .out b { color: var(--g-ink); }
.fr-nfr { display: flex; flex-direction: column; gap: 2mm; }
.fr-nfr .nfr-part { border-top: 0.3mm solid var(--g-hair); padding-top: 1mm; }
table { width: 100%; border-collapse: collapse; }
th { text-align: left; font-size: 6.6pt; font-weight: 600; color: var(--g-muted); border-bottom: 0.3mm solid var(--g-rule); padding: 0 1.2mm 0.5mm 0; }
td { vertical-align: top; padding: 0.5mm 1.2mm 0.5mm 0; border-bottom: 0.2mm solid var(--g-hair); }
td b { font-weight: 700; }
.est td:first-child b { color: var(--amber-i); }
code { font-family: var(--mono); font-size: 6.6pt; word-break: break-word; }
td.tag { color: var(--ink); font-weight: 600; white-space: nowrap; text-align: right; padding-right: 0; }
.ch td:first-child { color: var(--indigo); font-weight: 700; width: 3mm; padding-left: 0.6mm; }
tr.crux td { background: var(--crux-t); }
tr.crux td:first-child { box-shadow: inset 0.8mm 0 0 var(--crux); padding-left: 1.6mm; color: var(--crux-i); }
tr.crux td:first-child b, .ch tr.crux b { color: var(--crux-i); }
.crux-tag { font: 700 6.5pt var(--body); font-style: normal; letter-spacing: .06em; text-transform: uppercase; color: var(--crux);
            border: 0.25mm solid var(--crux); border-radius: 0.8mm; padding: 0 0.7mm; margin-left: 1mm; vertical-align: 0.2mm; white-space: nowrap; }
.br, .ret { color: var(--g-muted); }
.api code { font-weight: 600; color: var(--g-ink); }
.v1 { margin-bottom: 0.8mm; } .v1 b { color: var(--indigo); margin-right: 1mm; }
.askrow { flex: 1; display: grid; grid-template-columns: repeat(3, 1fr) repeat(2, 1.05fr); gap: 2.4mm; }
.askrow p { display: flex; gap: 1.2mm; line-height: 1.25; }
.askrow p b { flex: none; display: inline-grid; place-items: center; width: 3.2mm; height: 3.2mm; border-radius: 50%; font-size: 6.5pt; }
.askrow .q b { background: var(--teal-t); color: var(--teal-i); border: 0.3mm solid var(--teal); }
.askrow .trap { color: var(--crux-i); } .askrow .trap b { background: var(--crux-t); color: var(--crux); border: 0.3mm solid var(--crux); }
.s-ask h2 { margin: 0; white-space: nowrap; }
header.slim { grid-template-columns: 1fr; padding-bottom: 1.2mm; } header.slim .ttl { display: flex; align-items: baseline; gap: 3mm; }
header.slim h1 { font-size: 12pt; }
/* the back: two independent columns, so the right column's text never takes height from the diagrams on the left */
main.b { display: flex; gap: 3mm; }
main.b .lc { flex: 0 0 calc((100% - 3mm) * var(--lcw, 8) / 12); display: flex; flex-direction: column; gap: 1.8mm; min-height: 0; }
main.b .rc { flex: 1; display: flex; flex-direction: column; gap: 1.8mm; min-height: 0; min-width: 0; }
main.b .lc > .s-comp { flex: var(--cp, 1.08) 1 0; } main.b .lc > .s-erd { flex: calc(2 - var(--cp, 1.08)) 1 0; }
main.b .rc > section { flex: none; } main.b .rc > .s-stack { flex: 1 1 auto; }
main.b section { min-height: 0; overflow: hidden; border-top: 0.45mm solid var(--ac); padding-top: 1mm; }
.s-comp { display: flex; flex-direction: column; }
.s-erd { display: flex; flex-direction: column; --ac: var(--amber); --tint: var(--amber-t); --ink: var(--amber-i); }
.s-wire { --ac: var(--slate); --tint: var(--slate-t); --ink: var(--slate-i); }
.s-stack { --ac: var(--green); --tint: var(--green-t); --ink: var(--green-i); }
.s-ops { --ac: var(--teal); --tint: var(--teal-t); --ink: var(--teal-i); }
.opsrow { display: grid; grid-template-columns: repeat(2, 1fr); gap: 1.2mm 1.6mm; }
.opsrow p { background: var(--teal-t); border-left: 0.6mm solid var(--teal); border-radius: 0 1mm 1mm 0; padding: 0.5mm 1.3mm; line-height: 1.25; }
.opsrow .t { font-weight: 700; font-size: 6.6pt; letter-spacing: .05em; text-transform: uppercase; color: var(--teal-i); margin-right: 1.2mm; }
.opsrow b { color: var(--teal-i); }
.wire { margin-bottom: 1.3mm; } .wire > b { display: block; margin-bottom: 0.4mm; color: var(--slate-i); }
.wire pre { font: 6.6pt/1.3 var(--mono); background: var(--slate-t); border-left: 0.6mm solid var(--slate); padding: 0.8mm 1.4mm; white-space: pre-wrap; word-break: break-word; color: var(--slate-i); }
.wire pre b { color: var(--crux-i); font-weight: 700; }
.wire .cm { color: #0F766E; font-style: italic; }
.stk td:first-child { font-weight: 600; color: var(--green-i); } .stk td:nth-child(2) { font-weight: 600; }
.stk code { font-size: 6.6pt; }
"""


def merge_fr(page_html: str) -> str:
    """FR and NFR share one grid cell, stacked: wrap the two sections in one column."""
    m = re.search(r'(<section class="s-fr">.*?</section>)(<section class="s-nfr">.*?</section>)', page_html, flags=re.S)
    if not m:
        return page_html
    inner = m.group(1).replace('class="s-fr"', 'class="fr-part"') + m.group(2).replace('class="s-nfr"', 'class="nfr-part"')
    return page_html.replace(m.group(0), f'<section class="s-fr fr-nfr">{inner}</section>')


CROP = """() => {   // a canvas has the 1080p slot's margins: print only what is drawn, so the labels come out larger
  for (const svg of document.querySelectorAll('figure svg')) {
    const b = svg.getBBox(), pad = 8;
    svg.setAttribute('viewBox', `${b.x - pad} ${b.y - pad} ${b.width + 2 * pad} ${b.height + 2 * pad}`);
  }
}"""


FIT = """(args) => {   // one side: how many sections overflow, and the smallest diagram label as printed (pt)
  const [i, vars] = args, sheet = document.querySelectorAll('.sheet')[i], main = sheet.querySelector('main');
  for (const [k, v] of Object.entries(vars)) main.style.setProperty(k, v);
  let over = 0, min = 1e9;
  for (const s of sheet.querySelectorAll('main section, .fr-part, .nfr-part, .s-scale'))
    if (s.scrollHeight > s.clientHeight + 1 || s.scrollWidth > s.clientWidth + 1) over++;
  for (const svg of sheet.querySelectorAll('figure svg')) {
    const vb = svg.viewBox.baseVal, r = svg.getBoundingClientRect(), k = Math.min(r.width / vb.width, r.height / vb.height);
    for (const t of svg.querySelectorAll('text')) { const fs = parseFloat(t.getAttribute('font-size')); if (fs) min = Math.min(min, fs * k * 72 / 96); }
  }
  return [over, min];
}"""
# Per side, the split that fits this sheet's text and prints the diagrams largest: the front trades the hero row against the
# bottom row; the back trades the diagram column's width and the component view against the ERD.
FRONT = [{"--hero": f"{h}fr"} for h in (1.6, 1.5, 1.4, 1.3, 1.2, 1.1, 1.0)]
BACK = [{"--lcw": str(w), "--cp": str(c)} for w in (8, 7.8, 7.6, 7.4, 7.2) for c in (1.3, 1.24, 1.18, 1.12, 1.06, 1.0, 0.94)]


def fit(pg):
    """Pick each side's split: no overflow first, then the largest smallest diagram label."""
    chosen = []
    for i, cands in ((0, FRONT), (1, BACK)):
        best = max(((pg.evaluate(FIT, [i, v]), j) for j, v in enumerate(cands)), key=lambda r: (-r[0][0], r[0][1], -r[1]))
        chosen.append(cands[best[1]])
        pg.evaluate(FIT, [i, cands[best[1]]])
    return chosen


MEASURE = """() => {
  const out = {overflow: [], small: [], diagrams: {}, page_ok: true};
  const px2pt = v => v * 72 / 96;
  const name = h => h ? [...h.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim().slice(0, 60) : '';
  for (const sheet of document.querySelectorAll('.sheet'))
    if (sheet.scrollHeight > sheet.clientHeight + 1) out.page_ok = false;
  for (const s of document.querySelectorAll('main > section, main.b section, .fr-part, .nfr-part, .s-scale')) {
    if (s.scrollHeight > s.clientHeight + 1 || s.scrollWidth > s.clientWidth + 1)
      out.overflow.push((name(s.querySelector('h2')) || s.textContent.trim().slice(0, 60)) + ` (${s.scrollHeight}px of ${s.clientHeight}px)`);
  }
  for (const el of document.querySelectorAll('.sheet *:not(svg):not(svg *)')) {
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!own) continue;
    const pt = px2pt(parseFloat(getComputedStyle(el).fontSize));
    if (pt < %(MIN_TEXT)s - 0.01) out.small.push(`${el.textContent.trim().slice(0, 30)}: ${pt.toFixed(1)} pt`);
  }
  for (const sec of document.querySelectorAll('section')) {
    const svg = sec.querySelector('figure svg'); if (!svg) continue;
    const vb = svg.viewBox.baseVal, r = svg.getBoundingClientRect();
    const k = Math.min(r.width / vb.width, r.height / vb.height);
    let min = 1e9;
    for (const t of svg.querySelectorAll('text')) { const fs = parseFloat(t.getAttribute('font-size') || getComputedStyle(t).fontSize); if (fs) min = Math.min(min, fs); }
    out.diagrams[name(sec.querySelector('h2'))] = +(px2pt(min * k)).toFixed(2);
  }
  return out;
}""".replace("%(MIN_TEXT)s", str(MIN_TEXT_PT))


def render(sol: pathlib.Path, d: dict, check_only: bool, level: str):
    sys.path.insert(0, str(paths.PDFKIT))
    from build import inline_css
    from playwright.sync_api import sync_playwright
    flows = {}
    page_html = inline_css(merge_fr(build_html(sol, d, level, flows)), paths.PDFKIT)
    stem = f"{d['id']}_{re.sub(r'[^A-Za-z0-9]+', '_', d['title']).strip('_')}_Recap_Sheet"
    tmp = sol / f".{stem}.built.html"
    tmp.write_text(page_html, encoding="utf-8")
    pdf, png = sol / f"{stem}.pdf", sol / "video" / "publish" / "recap-sheet.png"
    png_back = png.with_name("recap-sheet-back.png")
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": round(297 / 25.4 * 96), "height": round(210 / 25.4 * 96)}, device_scale_factor=2)
            pg.emulate_media(media="print")
            pg.goto(tmp.as_uri(), wait_until="load")
            pg.evaluate("document.fonts.ready.then(() => true)")
            pg.evaluate(CROP)
            split = fit(pg)
            m = pg.evaluate(MEASURE)
            if not check_only:
                pg.pdf(path=str(pdf), width="297mm", height="210mm", print_background=True, prefer_css_page_size=True)
                png.parent.mkdir(parents=True, exist_ok=True)
                for el, out in zip(pg.query_selector_all(".sheet"), (png, png_back)):
                    el.screenshot(path=str(out))
            b.close()
    finally:
        tmp.unlink(missing_ok=True)
    errs = []
    if not m["page_ok"]:
        errs.append("a side runs past its A4 page: cut rows (each section keeps what you would say first)")
    errs += [f"section does not fit its box: {s} — shorten its rows or drop the least important one" for s in m["overflow"]]
    if m["small"]:
        errs.append(f"text under {MIN_TEXT_PT} pt: {m['small'][:4]}")
    for name, pt in m["diagrams"].items():
        if pt < MIN_DIAGRAM_PT:
            errs.append(f"'{name}' prints its smallest label at {pt} pt (< {MIN_DIAGRAM_PT}): the view needs fewer columns, "
                        "or its section more room")
    info = {"diagram_min_pt": min(m["diagrams"].values(), default=None), "diagrams_pt": m["diagrams"],
            "flows": {k: sorted(x for x, f in flows.items() if f == k) for k in FLOW}, "split": split}
    if not check_only:
        info.update(pdf=rel(pdf), png=[rel(png), rel(png_back)])
    return errs, info


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("solution"); ap.add_argument("--check", action="store_true", help="the gate only; write nothing")
    ap.add_argument("--level", default=os.environ.get("REF_SHEET_LEVEL", LEVEL),
                    help=f"the track and level in the header (default {LEVEL!r}, or $REF_SHEET_LEVEL)")
    a = ap.parse_args()
    sol = pathlib.Path(a.solution).resolve()
    d, errs, warn = load(sol)
    info = {}
    if not errs:
        errs, info = render(sol, d, a.check, a.level)
    print(json.dumps({"status": "sheet_failed" if errs else "ok", "errors": errs, "warnings": warn, **info}, indent=2, ensure_ascii=False))
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
