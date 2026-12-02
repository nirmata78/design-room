#!/usr/bin/env python3
"""social_card.py — the animated architecture card of a reference solution, for LinkedIn, X and a GitHub README.

    social_card.py <solution dir>                 → <solution>/video/publish/social-card.gif (900×1125, 15 fps, two-pass
                                                    palette, seamless loop): the only file written; the page and the
                                                    video it is cut from live in a temporary folder
    social_card.py <solution dir> --check         the gate only (seconds): writes nothing
    --theme dark|light   (dark)    --aspect 4:5|16:9 (4:5 = 1080×1350)    --duration 11 (seconds, 10–12)

Source: <solution>/social.json (tracked; schema in the skill's schemas/social-card.schema.json) plus sheet.json (title, id)
and views.json/workspace.dsl. The hero is the final container view (sheet.json "view", normally "recap") drawn again by
c4-diagrams on a smaller canvas without descriptions or badges, so its labels stay ≥ 12 px on a phone; the video's SVGs
are untouched. Relationships are coloured as on the recap sheet (read, write, async; sheet.json "flows" overrides).

Animation: text and boxes never move. One loop = three phases: the write path (amber packets, 0–35 %), the read path
(cyan, 35–75 %) and the crux spotlight (coral glow on the crux containers, edges and the deciding-math row, 75–100 %),
easing back to the state at t = 0. window.__seek(p) (p in [0, 1]) sets every style from p alone, so frames are captured
deterministically, one by one, and the loop is seamless (the gate checks that p = 0 and p = 1 are the same picture).

Gate (exit 1, every problem listed): a missing field, a leg or crux key that is not in the view, any card whose text does
not fit, any text under 12 px, two edge labels overlapping, a loop whose last frame differs from its first, outputs over
their size targets (GIF < 8 MB).
"""
import argparse, html, json, pathlib, re, shutil, subprocess, sys, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paths  # noqa: E402
import sheet  # noqa: E402

SIZES = {"4:5": (1080, 1350), "16:9": (1920, 1080)}
GIF_SIZE = {"4:5": (900, 1125), "16:9": (960, 540)}
# the hero's layout canvases, tried in order: ~0.7× on the card, so c4's 18 px labels print at ≥ 12 px
CANVASES = ((1440.0, 740.0), (1400.0, 760.0), (1480.0, 760.0), (1380.0, 800.0), (1520.0, 780.0), (1560.0, 820.0))
BOX = (246.0, 132.0)
MIN_PX = 12.0
GIF_MAX = 8 * 1024 * 1024
REPO_URL = "github.com/nirmata78/design-room"
FONTS = paths.REPO / "pdf-kit" / "fonts" / "google"

THEMES = {
    "dark": {
        "css": {"canvas": "#0B1120", "card": "#131C31", "line": "#1E293B", "ink": "#F8FAFC", "muted": "#94A3B8",
                "soft": "#CBD5E1", "chip": "#1B2742", "read": "#38BDF8", "write": "#FB923C", "async": "#A78BFA",
                "crux": "#F87171", "del": "#F472B6", "foot": "linear-gradient(90deg, #0F1A31, #17264A)"},
        # c4-diagrams palette → dark: containers, people, external systems, the system boundary, labels
        "svg": {"#FFFFFF": "#16233D", "#1A73E8": "#60A5FA", "#174EA6": "#F8FAFC", "#1967D2": "#7DD3FC",
                "#3C4043": "#E2E8F0", "#5F6368": "#94A3B8", "#E8F0FE": "#1C2B4B", "#F1F3F4": "#1A2131",
                "#80868B": "#64748B", "#F8FAFF": "#0F182B"},
        "label_bg": "#0B1120",
    },
    "light": {
        "css": {"canvas": "#F8FAFC", "card": "#FFFFFF", "line": "#E2E8F0", "ink": "#0F172A", "muted": "#475569",
                "soft": "#334155", "chip": "#F1F5F9", "read": "#0284C7", "write": "#EA580C", "async": "#7C3AED",
                "crux": "#DC2626", "del": "#DB2777", "foot": "linear-gradient(90deg, #EFF6FF, #E0E7FF)"},
        "svg": {},
        "label_bg": "#FFFFFF",
    },
}
LIMITS = {"kpis": (4, 5), "api": (2, 3), "math": (3, 3), "data": (2, 3), "tradeoffs": (2, 2)}


def e(s):
    return html.escape(str(s), quote=False)


def load(sol: pathlib.Path):
    """(social.json, sheet.json, errors)."""
    errs = []
    f = sol / "social.json"
    if not f.exists():
        return None, None, [f"{f.relative_to(paths.REPO)} is missing: write it from the template in GUIDELINES §11.2"]
    d = json.loads(f.read_text(encoding="utf-8"))
    sh = json.loads((sol / "sheet.json").read_text(encoding="utf-8")) if (sol / "sheet.json").exists() else {}
    for k, (lo, hi) in LIMITS.items():
        n = len(d.get(k) or [])
        if not lo <= n <= hi:
            errs.append(f"social.json: '{k}' has {n} rows (want {lo}–{hi})")
    for k in ("thesis", "guardrail", "paths", "crux"):
        if not d.get(k):
            errs.append(f"social.json: '{k}' is missing")
    if len(str(d.get("thesis", ""))) > 120:
        errs.append("social.json: 'thesis' is over 120 characters (one line on the card)")
    for p in ("write", "read"):
        if not (d.get("paths") or {}).get(p, {}).get("legs"):
            errs.append(f"social.json: paths.{p}.legs is missing")
    if not sh:
        errs.append("sheet.json is missing: the card takes its id, title and view from it")
    return d, sh, errs


def hero_svg(sol: pathlib.Path, view: str, grid: list | None = None):
    """The final container view, drawn by c4-diagrams on the card's canvas: no descriptions, no badges, '[tech]' lines."""
    sys.path.insert(0, str(paths.c4_skill_dir() / "scripts"))
    import c4draw, render_c4  # noqa: E401
    model = c4draw.Model(c4draw.parse_dsl((sol / "workspace.dsl").read_text(encoding="utf-8")))
    for el in model.els.values():
        el.desc = ""
    c4draw.El.type_line = lambda self: (f"[{self.tech}]" if self.tech else
                                        "[Person]" if self.kind == "person" else "[External]" if self.external else "")
    ws = render_c4.WorkspaceSpec.from_json((sol / "views.json").read_text(encoding="utf-8"))
    rv = ws.views[view]
    source = rv.from_ or view
    src = ws.views.get(source, rv)
    ov = rv.overlay()
    ov.badges = {}
    best = None
    for W, H in CANVASES:                    # the first canvas with no overflow and no colliding labels, else the least bad
        c4draw.SLOTS["social"] = (W, H)
        with tempfile.TemporaryDirectory() as td:
            sp = c4draw.Spec(key="hero", source=source, slot="social", grid=grid or rv.grid or src.grid, box=BOX, overlay=ov,
                             min_px=0, canvas="social", full=True)
            _, overflow = c4draw.render_view(model, sp, pathlib.Path(td))
            cand = (pathlib.Path(td) / "hero.svg").read_text(encoding="utf-8")
        score = (len(overflow), label_overlaps(cand), drawn_width(cand))
        if best is None or score < best[0]:
            best = (score, cand, overflow)
        if not overflow and not score[1]:
            break
    _, svg, overflow = best
    ids = set(re.findall(r'data-k="e:([^"]+)"', svg))
    return svg, overflow, ids


def _label_rects(svg: str):
    return [tuple(map(float, m)) for m in re.findall(
        r'<g class="c4-rel"[^>]*>.*?<rect x="([-\d.]+)" y="([-\d.]+)" width="([\d.]+)" height="([\d.]+)"', svg, flags=re.S)]


def label_overlaps(svg: str) -> int:
    r = _label_rects(svg)
    ov = lambda a, b: (max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])) *
                       max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])))
    return sum(1 for i in range(len(r)) for j in range(i + 1, len(r)) if ov(r[i], r[j]) > 4)


def drawn_width(svg: str) -> float:
    xs = [(float(x), float(x) + float(w)) for x, w in re.findall(r'<rect x="([-\d.]+)" y="[-\d.]+" width="([\d.]+)"', svg)[1:]]
    return max(b for _, b in xs) - min(a for a, _ in xs) if xs else 0.0


def theme_svg(svg: str, th: dict, flows: dict, seen: dict) -> str:
    svg = re.sub(r'\swidth="[\d.]+"\s+height="[\d.]+"', "", svg, count=1)
    svg = re.sub(r'(<rect x="0\.0" y="0\.0" width="[\d.]+" height="[\d.]+") fill="#FFFFFF"', r'\1 fill="none" class="bg"', svg, count=1)
    css = th["css"]
    svg = sheet.color_c4(svg, flows, seen, pal={k: css[k] for k in ("read", "write", "async")})
    # edge labels: a dark (or white) plate, then the halo comes from CSS
    svg = re.sub(r'(<g class="c4-rel[^"]*"[^>]*>.*?<rect [^>]*?)fill="#FFFFFF" fill-opacity="[\d.]+"',
                 rf'\1fill="{th["label_bg"]}" fill-opacity="0.88"', svg, flags=re.S)
    for a, z in th["svg"].items():
        svg = re.sub(rf'"{a}"', f'"{z}"', svg, flags=re.I)
    return svg


def legs_of(spec: dict, rels: set, ids: set, where: str, errs: list):
    out = []
    for leg in spec.get("legs") or []:
        a, _, b = str(leg).partition("->")
        a, b = a.strip(), b.strip()
        if f"{a}-{b}" in rels:
            out.append({"edge": f"{a}-{b}", "rev": False, "from": a, "to": b})
        elif f"{b}-{a}" in rels:
            out.append({"edge": f"{b}-{a}", "rev": True, "from": a, "to": b})
        else:
            errs.append(f"social.json: {where} leg '{leg}' is not a relationship of the view (have: {', '.join(sorted(rels))})")
    return out


def method_class(m: str) -> str:
    m = m.upper()
    return "get" if m in ("GET", "HEAD") else "del" if m == "DELETE" else "post"


def build_html(sol: pathlib.Path, d: dict, sh: dict, theme: str, aspect: str, duration: float, errs: list):
    th = THEMES[theme]
    W, H = SIZES[aspect]
    svg, overflow, ids = hero_svg(sol, sh.get("view", "recap"), d.get("grid"))
    for k in overflow:
        errs.append(f"hero: '{k}' does not fit its box on the card canvas: shorten its name or technology in workspace.dsl")
    seen = {}
    svg = theme_svg(svg, th, sh.get("flows") or {}, seen)
    rels = set(seen)
    cfg = {"write": {"label": d["paths"]["write"].get("label", "Write path"),
                     "legs": legs_of(d["paths"]["write"], rels, ids, "paths.write", errs)},
           "read": {"label": d["paths"]["read"].get("label", "Read path"),
                    "legs": legs_of(d["paths"]["read"], rels, ids, "paths.read", errs)},
           "crux": {"label": d["crux"].get("label", "The crux"), "elements": d["crux"].get("elements") or [],
                    "edges": d["crux"].get("edges") or [], "math": int(d["crux"].get("math") or 0)},
           "colors": {k: th["css"][k] for k in ("read", "write", "async", "crux")}, "duration": duration}
    for x in cfg["crux"]["elements"]:
        if x not in ids:
            errs.append(f"social.json: crux element '{x}' is not in the view")
    for x in cfg["crux"]["edges"]:
        if x not in rels:
            errs.append(f"social.json: crux edge '{x}' is not in the view")
    if not 1 <= cfg["crux"]["math"] <= len(d.get("math") or []):
        errs.append("social.json: crux.math must name a row of 'math' (1-based)")

    letter, arch = sheet.archetype(sh.get("id", ""))
    dom = (arch.split("·", 1)[1].strip() if arch else "").upper()
    ac = sheet.ARCH.get(letter, "#334155")
    last = next((r[3] for r in reversed(sh.get("challenges") or []) if re.fullmatch(r"V\d+", str(r[3]).strip())), "")
    kpis = "".join(f'<div class="kpi"><b>{e(v)}</b><span>{e(l)}</span></div>' for v, l in d["kpis"])
    api = "".join(f'<div class="row api"><span class="m {method_class(m)}">{e(m)}</span><div><code>{e(p)}</code>'
                  f'<small>{e(n)}</small></div></div>' for m, p, n in d["api"])
    math = "".join(f'<div class="row math{" crux" if i == cfg["crux"]["math"] else ""}" data-math="{i}"><div class="num"><b>{e(v)}</b>'
                   f'<small>{e(a)}</small></div><span class="arr">→</span><p>{e(t)}</p></div>'
                   for i, (v, a, t) in enumerate(d["math"], 1))
    data = "".join(f'<div class="row data{" hinge" if h else ""}"><code>{e(k)}</code><span class="st">{e(s)}</span>'
                   f'<small>{e(n)}</small></div>' for k, s, n, h in d["data"])
    trade = "".join(f'<div class="row trade"><p><span class="ok">✓</span>{e(c)}</p><p class="no"><span>✗</span>{e(r)}'
                    f'<i>{e(w)}</i></p></div>' for c, r, w in d["tradeoffs"])
    g = d["guardrail"]
    trade += f'<div class="row guard"><span class="t">{e(g[0])}</span><p>{e(g[1])}</p></div>'
    legend = "".join(f'<i class="k-{k}">{lab}</i>' for k, lab in
                     (("read", "read"), ("write", "write"), ("async", "async / control"), ("crux", "the crux")))
    css_vars = "".join(f"--{k}: {v}; " for k, v in th["css"].items())
    font = lambda fam, f: (f"@font-face {{ font-family: '{fam}'; src: url('{rel_font(sol, f)}') format('truetype'); "
                           f"font-weight: 100 900; font-display: block; }}")
    body = f"""
<div class="page a{aspect.replace(':', '')}">
<header>
  <div class="top"><span class="pill" style="--ac:{ac}">{e(sh.get('id', ''))} · {e(dom or 'SYSTEM DESIGN')}</span>
  <span class="lvl">Staff / EM reference solution</span><span class="brand"><b>design</b>-room</span></div>
  <h1>{e(d.get('title') or sh.get('title', ''))}</h1>
  <p class="thesis">{e(d['thesis'])}</p>
</header>
<section class="kpis">{kpis}</section>
<section class="hero">
  <div class="bar"><span class="h">Final design · C4 container view{(' · ' + e(last)) if last else ''}</span>
  <span class="slot"><span class="phase" id="phase">&nbsp;</span></span></div>
  <figure id="fig">{svg}</figure>
  <div class="legend">{legend}</div>
</section>
<section class="grid">
  <div class="card c-api"><h3>Core APIs</h3>{api}</div>
  <div class="card c-math"><h3>Deciding math</h3>{math}</div>
  <div class="card c-data"><h3>Core data model</h3>{data}</div>
  <div class="card c-trade"><h3>Trade-offs &amp; ops guardrail</h3>{trade}</div>
</section>
<footer><span>Full C4 deep dive, PDF booklet &amp; mock loop</span><span class="url">→ {REPO_URL}</span></footer>
</div>"""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width={W}">
<title>{e(sh.get('id', ''))} · {e(sh.get('title', ''))} · social card</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@600;700;800&family=JetBrains+Mono:wght@500;700&display=block" rel="stylesheet">
<style>
{font('Inter Local', 'Inter-Variable.ttf')}
{font('Jakarta Local', 'PlusJakartaSans-Variable.ttf')}
{font('Mono Local', 'RobotoMono-Variable.ttf')}
:root {{ {css_vars} --ac: {ac}; --W: {W}px; --H: {H}px; }}
{CSS}
</style></head>
<body>{body}
<script>const CFG = {json.dumps(cfg)};
{JS}</script></body></html>"""


def rel_font(sol: pathlib.Path, f: str) -> str:
    """The bundled font as a file URI: the page is rendered from a temporary folder, offline."""
    return (FONTS / f).resolve().as_uri()


CSS = r"""
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: var(--W); height: var(--H); background: var(--canvas); overflow: hidden; }
body { color: var(--ink); font-family: 'Inter Local', 'Inter', system-ui, sans-serif; -webkit-font-smoothing: antialiased; }
code, .num b { font-family: 'Mono Local', 'JetBrains Mono', ui-monospace, monospace; }
h1, h3, .kpi b, .brand, .pill { font-family: 'Jakarta Local', 'Plus Jakarta Sans', 'Inter Local', sans-serif; }
.page { width: var(--W); height: var(--H); padding: 24px 16px 0; display: flex; flex-direction: column; gap: 12px; }
header .top { display: flex; align-items: center; gap: 12px; }
.pill { font-size: 14px; font-weight: 800; letter-spacing: .08em; padding: 5px 12px; border-radius: 999px;
        color: #fff; background: var(--ac); }
.lvl { font-size: 14px; font-weight: 600; color: var(--muted); letter-spacing: .02em; }
.brand { margin-left: auto; font-size: 20px; font-weight: 700; color: var(--muted); letter-spacing: -.01em; }
.brand b { color: var(--ink); font-weight: 800; }
h1 { font-size: 40px; line-height: 1.12; font-weight: 800; letter-spacing: -.02em; margin-top: 8px; }
.thesis { font-size: 18px; line-height: 1.35; color: var(--soft); margin-top: 4px; }
.kpis { display: grid; grid-template-columns: repeat(var(--nk, 5), 1fr); gap: 10px; }
.kpi { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 9px 12px 10px;
       border-top: 3px solid var(--read); display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.kpi:nth-child(2) { border-top-color: var(--write); } .kpi:nth-child(3) { border-top-color: var(--async); }
.kpi:nth-child(4) { border-top-color: #34D399; } .kpi:nth-child(5) { border-top-color: var(--crux); }
.kpi b { font-size: 25px; font-weight: 800; letter-spacing: -.01em; white-space: nowrap; }
.kpi span { font-size: 13px; color: var(--muted); line-height: 1.25; }
.hero { flex: 1 1 auto; min-height: 0; background: var(--card); border: 1px solid var(--line); border-radius: 16px;
        padding: 10px 1px 4px; display: flex; flex-direction: column; }
.bar { display: flex; align-items: center; gap: 14px; padding: 0 12px; min-height: 30px; }
.bar .h { font-size: 13px; font-weight: 800; letter-spacing: .08em; text-transform: uppercase; color: var(--soft); }
.slot { margin-left: auto; flex: none; width: 560px; display: flex; justify-content: flex-end; overflow: hidden; }
.legend { display: flex; justify-content: center; gap: 22px; font-size: 13px; color: var(--muted); padding: 2px 0 4px; flex: none; }
.legend i { font-style: normal; display: inline-flex; align-items: center; gap: 6px; }
.legend i::before { content: ""; width: 20px; border-top: 3px solid var(--read); }
.legend .k-write::before { border-top-color: var(--write); } .legend .k-async::before { border-top: 3px dashed var(--async); }
.legend .k-crux::before { border-top-color: var(--crux); width: 10px; height: 10px; border-radius: 50%; border: 0;
                          background: var(--crux); box-shadow: 0 0 8px var(--crux); }
.phase { font-size: 13px; font-weight: 800; letter-spacing: .06em; text-transform: uppercase;
         padding: 5px 11px; border-radius: 999px; border: 1.5px solid var(--pc, var(--line)); color: var(--pc, var(--muted));
         background: color-mix(in srgb, var(--pc, transparent) 14%, transparent); white-space: nowrap; }
figure { flex: 1 1 auto; min-height: 0; display: flex; align-items: center; justify-content: center; }
figure svg { width: 100%; height: 100%; display: block; overflow: visible; }
.labels text { paint-order: stroke; stroke: var(--canvas); stroke-width: 5px; stroke-linejoin: round; }
.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.card { background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 12px 14px 12px;
        display: flex; flex-direction: column; gap: 8px; min-width: 0; overflow: hidden; }
.card h3 { font-size: 13px; font-weight: 800; letter-spacing: .1em; text-transform: uppercase; color: var(--read); }
.c-math h3 { color: var(--crux); } .c-data h3 { color: var(--write); } .c-trade h3 { color: #34D399; }
.row { font-size: 14px; line-height: 1.3; }
.row small { display: block; font-size: 13px; color: var(--muted); line-height: 1.3; }
.api { display: flex; gap: 10px; align-items: flex-start; }
.api code { font-size: 15px; font-weight: 600; color: var(--ink); }
.m { flex: none; width: 64px; text-align: center; font: 800 13px 'Mono Local', monospace; padding: 3px 0; border-radius: 6px;
     color: var(--canvas); background: var(--read); margin-top: 1px; }
.m.post { background: var(--write); } .m.del { background: var(--del); }
.math { display: grid; grid-template-columns: 172px 18px 1fr; align-items: center; gap: 4px; padding: 5px 8px;
        margin: 0 -8px; border-radius: 9px; border-left: 3px solid transparent; }
.math .num b { font-size: 16px; color: var(--ink); white-space: nowrap; }
.math .arr { color: var(--muted); font-weight: 700; }
.math p { font-size: 14px; color: var(--soft); }
.data { display: grid; grid-template-columns: auto 1fr; gap: 2px 10px; padding: 5px 8px; margin: 0 -8px; border-radius: 9px;
        border-left: 3px solid transparent; }
.data code { font-size: 15px; font-weight: 700; color: var(--ink); }
.data .st { font-size: 13px; color: var(--write); font-weight: 600; justify-self: end; }
.data small { grid-column: 1 / -1; }
.data.hinge { border-left-color: var(--crux); background: color-mix(in srgb, var(--crux) 10%, transparent); }
.data.hinge code { color: var(--crux); }
.trade p { font-size: 14px; color: var(--ink); } .trade p.no { color: var(--muted); font-size: 13px; }
.trade span { display: inline-block; width: 18px; font-weight: 800; } .trade .ok { color: #34D399; } .trade .no span { color: var(--crux); }
.trade i { font-style: normal; color: var(--soft); } .trade i::before { content: " · "; }
.guard { border-top: 1px solid var(--line); padding-top: 7px; margin-top: auto; }
.guard .t { font-size: 13px; font-weight: 800; letter-spacing: .06em; text-transform: uppercase; color: var(--async); }
.guard p { font-size: 13px; color: var(--soft); }
footer { height: 64px; margin: 0 -16px; padding: 0 22px; display: flex; align-items: center; gap: 14px;
         background: var(--foot); border-top: 1px solid var(--line); font-size: 17px; font-weight: 600; color: var(--soft); flex: none; }
footer .url { margin-left: auto; color: var(--ink); font-weight: 800; font-family: 'Jakarta Local', sans-serif; }
/* 16:9 — the hero on the left, the four cards stacked on the right */
.a169 { display: grid; grid-template-columns: 1fr 640px; grid-template-rows: auto auto 1fr auto; column-gap: 16px; }
.a169 header, .a169 .kpis, .a169 footer { grid-column: 1 / -1; }
.a169 .hero { grid-column: 1; grid-row: 3; }
.a169 .grid { grid-column: 2; grid-row: 3; grid-template-columns: 1fr; gap: 8px; }
.a169 .card { padding: 8px 12px; gap: 4px; }
"""

JS = r"""
const SVGNS = 'http://www.w3.org/2000/svg';
const svg = document.querySelector('#fig svg');
const fx = document.createElementNS(SVGNS, 'g'); fx.setAttribute('id', 'fx'); svg.appendChild(fx);
// every edge label (plate + text) on a layer above the packets and glows: nothing ever moves across text
const lbl = document.createElementNS(SVGNS, 'g'); lbl.setAttribute('class', 'labels'); svg.appendChild(lbl);
for (const g of svg.querySelectorAll('.c4-rel')) {
  const sub = document.createElementNS(SVGNS, 'g'); sub.setAttribute('data-for', g.getAttribute('data-k'));
  for (const n of [...g.children]) if (n.tagName === 'rect' || n.tagName === 'text') sub.appendChild(n);
  lbl.appendChild(sub);
}
const defs = svg.querySelector('defs') || svg.insertBefore(document.createElementNS(SVGNS, 'defs'), svg.firstChild);
defs.insertAdjacentHTML('beforeend', '<filter id="glow" x="-50%" y="-50%" width="200%" height="200%">' +
  '<feGaussianBlur stdDeviation="5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>');
// print only what is drawn: the card's viewBox is the drawing's own bounding box (measured once the fonts are in)
function crop() {
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (const g of svg.querySelectorAll(':scope > g:not(#fx):not(.labels), .labels > g')) {
    const b = g.getBBox(); if (!b.width) continue;
    x0 = Math.min(x0, b.x); y0 = Math.min(y0, b.y); x1 = Math.max(x1, b.x + b.width); y1 = Math.max(y1, b.y + b.height);
  }
  const p = 8; svg.setAttribute('viewBox', `${x0 - p} ${y0 - p} ${x1 - x0 + 2 * p} ${y1 - y0 + 2 * p}`);
  svg.setAttribute('preserveAspectRatio', 'xMidYMid meet');
}
const el = k => svg.querySelector(`[data-k="e:${k}"]`);
const relPath = k => svg.querySelector(`[data-k="l:${k}"] path`);
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const ease = t => 0.5 - 0.5 * Math.cos(Math.PI * clamp(t));
const bump = (x, c, w) => Math.exp(-(((x - c) / w) ** 2));
function hexA(hex, a) { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a.toFixed(3)})`; }

const PH = [{ key: 'write', a: 0.0, b: 0.35, col: CFG.colors.write }, { key: 'read', a: 0.35, b: 0.75, col: CFG.colors.read }];
for (const ph of PH) {
  ph.legs = CFG[ph.key].legs.map(l => { const p = relPath(l.edge); return { ...l, path: p, len: p.getTotalLength() }; });
  ph.packets = [0, 1, 2, 3, 4].map(i => {
    const c = document.createElementNS(SVGNS, 'circle');
    c.setAttribute('r', i ? 7 - i : 9); c.setAttribute('fill', i ? ph.col : '#FFFFFF');
    c.setAttribute('stroke', ph.col); c.setAttribute('stroke-width', i ? 0 : 4); c.setAttribute('filter', 'url(#glow)');
    c.style.opacity = 0; fx.appendChild(c); return c;
  });
}
const cruxEdges = CFG.crux.edges.map(k => { const p = relPath(k).cloneNode(); p.removeAttribute('marker-end');
  p.setAttribute('stroke', CFG.colors.crux); p.setAttribute('stroke-width', 7); p.removeAttribute('stroke-dasharray');
  p.setAttribute('fill', 'none'); p.setAttribute('filter', 'url(#glow)'); p.style.opacity = 0;
  relPath(k).after(p); return p; });            // inside the edge's group, under its label plate: the glow never crosses text
const cruxDots = CFG.crux.edges.map(k => { const c = document.createElementNS(SVGNS, 'circle'); c.setAttribute('r', 8);
  c.setAttribute('fill', '#FFFFFF'); c.setAttribute('stroke', CFG.colors.crux); c.setAttribute('stroke-width', 4);
  c.setAttribute('filter', 'url(#glow)'); c.style.opacity = 0; fx.appendChild(c); return { c, p: relPath(k), len: relPath(k).getTotalLength() }; });
const mathRow = document.querySelector(`[data-math="${CFG.crux.math}"]`);
const pill = document.getElementById('phase');
const allEls = [...svg.querySelectorAll('[data-k^="e:"]')];
const baseW = new Map([...svg.querySelectorAll('.c4-rel path')].map(p => [p, p.getAttribute('stroke-width')]));

// where the packet of a phase is at local time u (0..1): leg i runs over [w0 + i·s, w0 + (i+1)·s]
const W0 = 0.07, W1 = 0.93;
function packetAt(ph, u) {
  const n = ph.legs.length, s = (W1 - W0) / n, x = clamp((u - W0) / s, 0, n - 1e-6), i = Math.floor(x);
  const leg = ph.legs[i], f = ease(x - i), L = leg.len, d = leg.rev ? (1 - f) * L : f * L;
  return { i, f, pt: leg.path.getPointAtLength(d) };
}
window.__seek = function (p) {
  p = clamp(p);
  const glow = new Map();
  const addGlow = (k, a, col) => { if (!k) return; const g = glow.get(k); if (!g || g.a < a) glow.set(k, { a, col }); };
  for (const [p0, w] of baseW) p0.setAttribute('stroke-width', w);
  let label = '', pc = '';
  for (const ph of PH) {
    const on = p >= ph.a && p < ph.b, u = on ? (p - ph.a) / (ph.b - ph.a) : 0;
    const env = on ? smooth(0, W0, u) * (1 - smooth(W1, 1, u)) : 0;
    if (on) { label = (ph.key === 'write' ? '① ' : '② ') + CFG[ph.key].label; pc = ph.col; }
    ph.packets.forEach((c, j) => {
      if (!on) { c.style.opacity = 0; return; }
      const q = packetAt(ph, u - j * 0.012);
      c.setAttribute('cx', q.pt.x.toFixed(2)); c.setAttribute('cy', q.pt.y.toFixed(2));
      c.style.opacity = (env * (j ? 0.55 - j * 0.1 : 1)).toFixed(3);
    });
    if (!on) continue;
    const n = ph.legs.length, s = (W1 - W0) / n;
    ph.legs.forEach((leg, i) => {
      const t0 = W0 + i * s, t1 = t0 + s;
      if (u >= t0 && u < t1) leg.path.setAttribute('stroke-width', 5.5);
      addGlow(leg.from, env * bump(u, t0, 0.05), ph.col);
      addGlow(leg.to, env * bump(u, t1, 0.06), ph.col);
    });
  }
  // the crux: a coral glow rises at 75 %, holds, and eases back to nothing by 100 % (= the frame at 0)
  const c = smooth(0.75, 0.81, p) * (1 - smooth(0.93, 1.0, p));
  if (p >= 0.75) { label = '③ ' + CFG.crux.label; pc = CFG.colors.crux; }
  cruxEdges.forEach(e2 => e2.style.opacity = (0.85 * c).toFixed(3));
  cruxDots.forEach((d, i) => { const f = ((p - 0.75) / 0.25 * 2 + i * 0.5) % 1; const pt = d.p.getPointAtLength(ease(f) * d.len);
    d.c.setAttribute('cx', pt.x.toFixed(2)); d.c.setAttribute('cy', pt.y.toFixed(2)); d.c.style.opacity = (c * smooth(0, 0.08, f) * (1 - smooth(0.92, 1, f))).toFixed(3); });
  CFG.crux.elements.forEach(k => addGlow(k, c, CFG.colors.crux));
  for (const g of allEls) {
    const k = g.getAttribute('data-k').slice(2), v = glow.get(k);
    if (v && v.a > 0.01) g.style.filter = `drop-shadow(0 0 ${(4 + 14 * v.a).toFixed(1)}px ${hexA(v.col, 0.95 * v.a)})`;
    else g.style.removeProperty('filter');
  }
  if (mathRow) { mathRow.style.background = hexA(CFG.colors.crux, 0.16 * c); mathRow.style.borderLeftColor = hexA(CFG.colors.crux, c);
                 mathRow.style.boxShadow = `0 0 ${(18 * c).toFixed(1)}px ${hexA(CFG.colors.crux, 0.35 * c)}`; }
  pill.textContent = label || ' '; pill.style.setProperty('--pc', pc || 'transparent');
  pill.style.opacity = (smooth(0, 0.025, p) * (1 - smooth(0.975, 1, p))).toFixed(3);   // the frame at 1 is the frame at 0
  return p;
};
// the gate: overflow, text size, edge-label collisions
window.__gate = function () {
  const errs = [], warn = [];
  for (const c of document.querySelectorAll('.card, .kpi, header, .hero, footer, .bar'))
    if (c.scrollHeight > c.clientHeight + 1 || c.scrollWidth > c.clientWidth + 1)
      errs.push(`'${(c.querySelector('h3') || c).textContent.trim().slice(0, 40)}' does not fit (${c.scrollWidth}×${c.scrollHeight} in ${c.clientWidth}×${c.clientHeight})`);
  const slot = document.querySelector('.slot');
  for (const q of [0.2, 0.55, 0.86]) { __seek(q);
    if (slot.scrollWidth > slot.clientWidth + 1) errs.push(`the phase pill '${pill.textContent}' is too long: shorten its label`); }
  __seek(0);
  const page = document.querySelector('.page');
  if (page.scrollHeight > innerHeight + 1) errs.push(`the card runs ${page.scrollHeight - innerHeight}px past the bottom`);
  let minPx = 99, minAt = '';
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    const t = walk.currentNode; if (!t.textContent.trim()) continue;
    const host = t.parentElement; if (host.closest('script, style, #phase')) continue;
    let px;
    if (host instanceof SVGElement) { const r = host.getBoundingClientRect(), bb = host.getBBox();
      px = parseFloat(host.getAttribute('font-size') || 16) * (bb.height ? r.height / bb.height : 1); }
    else px = parseFloat(getComputedStyle(host).fontSize);
    if (px < minPx) { minPx = px; minAt = t.textContent.trim().slice(0, 30); }
  }
  const labels = [...svg.querySelectorAll('.labels rect')].map(r => r.getBBox());
  const boxes = [...svg.querySelectorAll('[data-k^="e:"]')].map(g => [g.getAttribute('data-k'), g.getBBox()]);
  const ov = (a, b) => Math.max(0, Math.min(a.x + a.width, b.x + b.width) - Math.max(a.x, b.x)) *
                       Math.max(0, Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y));
  for (let i = 0; i < labels.length; i++) for (let j = i + 1; j < labels.length; j++)
    if (ov(labels[i], labels[j]) > 4) errs.push(`two edge labels overlap (${i}, ${j})`);
  for (const l of labels) for (const [k, b] of boxes) if (ov(l, b) > 40) warn.push(`an edge label grazes ${k}`);
  return { errs, warn, min_px: Math.round(minPx * 100) / 100, min_at: minAt };
};
window.__ready = document.fonts.ready.then(() => { crop(); __seek(0); return 1; });
"""


def seam_px(a: bytes, b: bytes) -> int:
    """Pixels that differ visibly (> 24 of 255 on any channel) between two screenshots."""
    import io
    from PIL import Image, ImageChops
    d = ImageChops.difference(Image.open(io.BytesIO(a)).convert("RGB"), Image.open(io.BytesIO(b)).convert("RGB")).convert("L")
    return sum(d.point(lambda v: 1 if v > 24 else 0).histogram()[1:])


def ffmpeg(*args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-800:])


def render(sol: pathlib.Path, theme="dark", aspect="4:5", duration=11.0, fps=30, check_only=False):
    """Only the GIF is kept: <solution>/video/publish/social-card.gif. The page, the frames and the MP4 it is cut from live in
    a temporary folder and are deleted."""
    t0 = time.time()
    d, sh, errs = load(sol)
    if errs:
        return {"status": "social_failed", "errors": errs}
    if not 10 <= duration <= 12:
        errs.append(f"--duration {duration}: the loop is 10–12 s")
    html_text = build_html(sol, d, sh, theme, aspect, duration, errs)
    gif = sol / "video" / "publish" / "social-card.gif"
    W, H = SIZES[aspect]
    from playwright.sync_api import sync_playwright
    info = {}
    with tempfile.TemporaryDirectory() as td, sync_playwright() as pw:
        td = pathlib.Path(td)
        page = td / "social-card.html"
        page.write_text(html_text, encoding="utf-8")
        b = pw.chromium.launch()
        ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)
        ctx.route(re.compile(r"https://fonts\.(googleapis|gstatic)\.com/.*"), lambda r: r.abort())   # bundled fonts: offline, repeatable
        pg = ctx.new_page()
        pg.goto(page.as_uri())
        pg.evaluate("__ready")
        g = pg.evaluate("__gate()")
        errs += g["errs"]
        info.update(min_px=g["min_px"], min_at=g["min_at"], warnings=g["warn"])
        if g["min_px"] < MIN_PX:
            errs.append(f"text renders at {g['min_px']} px ('{g['min_at']}'), under {MIN_PX:g} px")
        pg.evaluate("__seek(0.5)"); pg.evaluate("__seek(0)"); f0 = pg.screenshot()
        pg.evaluate("__seek(0.9)"); pg.evaluate("__seek(1)"); f1 = pg.screenshot()
        seam = seam_px(f0, f1)
        info["seam_px"] = seam
        if seam > 150:                           # glow residue on box edges is tens of pixels; a moved label is thousands
            errs.append(f"the loop is not seamless: {seam} pixels differ between p = 1 and p = 0")
        if errs or check_only:
            b.close()
            return {"status": "social_failed" if errs else "ok", "errors": errs, **info, "seconds": round(time.time() - t0, 1)}
        n = round(duration * fps)
        mp4 = td / "social-card.mp4"
        enc = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "image2pipe", "-framerate", str(fps),
                                "-c:v", "png", "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv444p",
                                "-r", str(fps), str(mp4)], stdin=subprocess.PIPE)
        for i in range(n):                       # frame i shows p = i / n; frame n would equal frame 0, so the loop is seamless
            pg.evaluate(f"__seek({i / n})")
            enc.stdin.write(pg.screenshot(type="png"))
        enc.stdin.close()
        b.close()
        if enc.wait():
            return {"status": "social_failed", "errors": ["ffmpeg failed to encode the intermediate video"]}
        gw, gh = GIF_SIZE[aspect]
        pal = td / "palette.png"
        flt = f"fps=15,scale={gw}:{gh}:flags=lanczos"
        gif.parent.mkdir(parents=True, exist_ok=True)
        ffmpeg("-i", mp4, "-vf", f"{flt},palettegen=max_colors=256:stats_mode=diff", pal)
        ffmpeg("-i", mp4, "-i", pal, "-lavfi", f"{flt}[x];[x][1:v]paletteuse=dither=sierra2_4a:diff_mode=rectangle", "-loop", "0", gif)
    size = gif.stat().st_size
    if size > GIF_MAX:
        errs.append(f"social-card.gif is {size / 1e6:.1f} MB (> 8 MB): shorten --duration")
    return {"status": "social_failed" if errs else "ok", "errors": errs, **info, "frames": n, "gif_fps": 15,
            "size": f"{GIF_SIZE[aspect][0]}x{GIF_SIZE[aspect][1]}", "theme": theme, "gif": str(gif.relative_to(paths.REPO)),
            "mb": round(size / 1e6, 2), "seconds": round(time.time() - t0, 1)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("solution", type=pathlib.Path)
    ap.add_argument("--check", action="store_true", help="write the HTML and run the gate; no media")
    ap.add_argument("--theme", choices=list(THEMES), default="dark")
    ap.add_argument("--aspect", choices=list(SIZES), default="4:5")
    ap.add_argument("--duration", type=float, default=11.0)
    a = ap.parse_args()
    if shutil.which("ffmpeg") is None and not a.check:
        print(json.dumps({"status": "social_failed", "errors": ["ffmpeg is not on PATH"]}))
        return 1
    r = render(a.solution.resolve(), a.theme, a.aspect, a.duration, check_only=a.check)
    print(json.dumps(r, indent=2, ensure_ascii=False))
    return 0 if r["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
