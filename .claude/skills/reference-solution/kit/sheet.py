#!/usr/bin/env python3
"""sheet.py — the recap sheet of a reference solution: one landscape A4 sheet printed on both sides, read the evening before.

    sheet.py <solution dir>            → <solution>/SD-NN_<Title>_Recap_Sheet.pdf (two pages, gitignored) and
                                         video/publish/recap-sheet.png + recap-sheet-back.png (previews)
                                         prints one JSON object: {"status": "ok" | "sheet_failed", "errors": [...], ...}
    sheet.py <solution dir> --check    the gate only: data, fit and type size; writes nothing

Source: <solution>/sheet.json (tracked), written in the authoring phase next to stack.json. The picture is the final C4
container view from video/svg (the recap view, with its badges), so the sheet and the video never disagree on the design.
Eleven named sections, in reading order:

  front  1 Scale · 2 Functional requirements (+ out of scope) · 3 Non-functional requirements · 4 Estimates (number,
         arithmetic, what it forces) · 5 API · 6 Final design (C4 container view) · 7 How V1 became Vn (one line per challenge)
  back   8 Inside the most important container (its badged recap component view) · 9 Data model (the ERD) ·
         10 Key contracts (2–4 wire formats, events or scripts, verbatim) · 11 The stack and the rival each beat (stack.json)

Gate (exit 1, every problem listed): a missing or empty field, a section with too many rows, any section whose text does not
fit its box, a page running past its A4 side, body text under 6.5 pt or a diagram's labels under 5 pt as printed.
"""
import argparse, html, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paths  # noqa: E402

LIMITS = {"scale": (3, 6), "fr": (3, 6), "nfr": (3, 6), "estimates": (4, 8), "api": (2, 6), "challenges": (4, 7)}
FIELDS = {"scale": 2, "fr": 2, "nfr": 2, "estimates": 3, "api": 3, "challenges": 4}   # challenge: push, what breaks, fix, version
MIN_TEXT_PT, MIN_DIAGRAM_PT = 6.5, 5.0
CONTRACTS = (2, 4)
PX_PER_PT = 96 / 72


def e(s):
    """Escape, then allow <b>, <i>, <code> and <br> (the data's only markup)."""
    t = html.escape(str(s), quote=False)
    return re.sub(r"&lt;(/?)(b|i|code|br)&gt;", r"<\1\2>", t)


def rel(p: pathlib.Path) -> str:
    return str(p.relative_to(paths.REPO)) if p.is_relative_to(paths.REPO) else str(p)


def load(sol: pathlib.Path):
    f = sol / "sheet.json"
    if not f.exists():
        return None, [f"{rel(f)} is missing: write it in the authoring phase (SKILL.md step 6, the SD-25 example)"]
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError as ex:
        return None, [f"sheet.json is not valid JSON: {ex}"]
    errs = [f"sheet.json: '{k}' is missing or empty" for k in ("id", "title", "level", "thesis", "view", "v1", *LIMITS) if not d.get(k)]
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
    if not (sol / "stack.json").exists():
        errs.append("stack.json is missing: section 11 is its summary rows")
    return d, errs


def svg_of(sol, name):
    t = (sol / "video" / "svg" / f"{name}.svg").read_text(encoding="utf-8")
    return re.sub(r'\swidth="[\d.]+"\s+height="[\d.]+"', "", t, count=1).replace(' xmlns="http://www.w3.org/2000/svg"', "", 1)


def build_html(sol: pathlib.Path, d: dict) -> str:
    svg = svg_of(sol, d["view"])
    last = d["challenges"][-1][3] if d.get("challenges") else "Vn"
    sec = lambda n, cls, title, body: f'<section class="{cls}"><h2><span>{n}</span>{title}</h2>{body}</section>'
    rows = lambda items, f: "".join(f(*r) for r in items)
    scale = '<div class="tiles">' + rows(d["scale"], lambda v, l: f'<div><b>{e(v)}</b><span>{e(l)}</span></div>') + "</div>"
    fr = ('<dl>' + rows(d["fr"], lambda n, t: f"<dt>{e(n)}</dt><dd>{e(t)}</dd>") + "</dl>" +
          (f'<p class="out"><b>Out, on purpose:</b> {e(d["out"])}</p>' if d.get("out") else ""))
    nfr = '<dl class="num">' + rows(d["nfr"], lambda v, t: f"<dt>{e(v)}</dt><dd>{e(t)}</dd>") + "</dl>"
    est = ('<table><tr><th>Number</th><th>Arithmetic</th><th>Forces</th></tr>' +
           rows(d["estimates"], lambda n, a, f: f"<tr><td><b>{e(n)}</b></td><td>{e(a)}</td><td>{e(f)}</td></tr>") + "</table>")
    api = ('<table class="api">' +
           rows(d["api"], lambda c, r, s: f"<tr><td><code>{e(c)}</code><br><span class='ret'>→ {e(r)}</span></td><td class='tag'>{e(s)}</td></tr>") + "</table>")
    ch = (f'<p class="v1"><b>V1</b> {e(d["v1"])}</p><table class="ch"><tr><th>#</th><th>The push, and what breaks</th><th>The fix</th><th></th></tr>' +
          rows(enumerate(d["challenges"], 1), lambda i, r: f"<tr><td>{i}</td><td><b>{e(r[0])}</b> <span class='br'>— {e(r[1])}</span></td><td>{e(r[2])}</td>"
                                                           f"<td class='tag'>{e(r[3])}</td></tr>") + "</table>")
    view = f'<figure>{svg}</figure>'
    body = (f'<header><div class="ttl"><div class="id">{e(d["id"])} · {e(d["level"])} · recap sheet</div><h1>{e(d["title"])}</h1>'
            f'<p class="thesis">{e(d["thesis"])}</p></div>' + sec(1, "s-scale", "Scale", scale) + '</header>'
            '<main>' +
            sec(2, "s-fr", "Functional requirements", fr) +
            sec(3, "s-nfr", "Non-functional requirements", nfr) +
            sec(6, "s-view", f"Final design · C4 container view ({e(last)})", view) +
            sec(4, "s-est", "Estimates", est) +
            sec(5, "s-api", "API", api) +
            sec(7, "s-ch", f"How V1 became {e(last)}", ch) +
            "</main>")
    import stack
    bk = d["back"]
    wire = "".join(f'<div class="wire"><b>{e(t)}</b><pre>{html.escape(c, quote=False)}</pre></div>' for t, c in bk["contracts"])
    st = ('<table class="stk"><tr><th>Container</th><th>Choice</th><th>Rejected</th><th>The deciding reason</th></tr>' +
          "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in stack.load(sol).summary()) + "</table>")
    back = (f'<header class="slim"><div class="ttl"><div class="id">{e(d["id"])} · {e(d["level"])} · recap sheet, back</div>'
            f'<h1>{e(d["title"])}: inside, data and contracts</h1></div></header>'
            '<main class="b">' +
            sec(8, "s-comp", f"Inside the {e(bk['component_title'])} · C4 component view", f'<figure>{svg_of(sol, bk["component"])}</figure>') +
            sec(9, "s-erd", "Data model · where each piece of state lives", f'<figure>{svg_of(sol, bk["erd"])}</figure>') +
            sec(10, "s-wire", "Key contracts", wire) +
            sec(11, "s-stack", "The stack, and the rival each beat", st) +
            "</main>")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{e(d['id'])} recap sheet</title>
<link rel="stylesheet" href="google-theme.css"><style>{CSS}</style></head><body><div class="sheet">{body}</div><div class="sheet">{back}</div></body></html>"""


CSS = """
@page { size: A4 landscape; margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { background: #fff; }
body { font-family: var(--body); color: var(--g-ink); font-size: 7.4pt; line-height: 1.28; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.sheet { width: 297mm; height: 210mm; padding: 6.5mm 7mm 6mm; display: flex; flex-direction: column; gap: 2.2mm; overflow: hidden; }
header { display: grid; grid-template-columns: 38% 1fr; column-gap: 5mm; align-items: end; border-bottom: 0.6mm solid var(--g-blue); padding-bottom: 1.8mm; }
header .id { font: 700 6.8pt var(--body); letter-spacing: .12em; text-transform: uppercase; color: var(--g-blue-ink); }
header h1 { font: 700 15pt/1.1 var(--display); letter-spacing: -.01em; }
header .thesis { margin-top: 0.8mm; font-size: 7.4pt; color: var(--g-muted); font-style: italic; }
main { flex: 1; min-height: 0; display: grid; gap: 2.4mm 3mm;
       grid-template-columns: repeat(12, 1fr);
       grid-template-rows: minmax(0, 1.32fr) minmax(0, 1fr);
       grid-template-areas: "vw vw vw vw vw vw vw vw fr fr fr fr"
                            "es es es es ap ap ap ch ch ch ch ch"; }
main > section { min-height: 0; overflow: hidden; border-top: 0.35mm solid var(--g-rule); padding-top: 1.1mm; }
.s-scale h2 { margin-bottom: 0.6mm; }
.s-view { grid-area: vw; display: flex; flex-direction: column; }
.s-fr { grid-area: fr; }
.s-nfr { grid-area: fr; }
.s-est { grid-area: es; } .s-api { grid-area: ap; } .s-ch { grid-area: ch; }
h2 { font: 700 7pt var(--body); letter-spacing: .1em; text-transform: uppercase; color: var(--g-blue-ink); margin-bottom: 1mm; display: flex; gap: 1.6mm; align-items: center; }
h2 span { display: inline-grid; place-items: center; width: 3.6mm; height: 3.6mm; border-radius: 50%; background: var(--g-blue); color: #fff; font-size: 6.6pt; letter-spacing: 0; }
.s-fr h2 span, .s-nfr h2 span { background: var(--g-green); } .s-fr h2, .s-nfr h2 { color: var(--g-green-ink); }
.s-est h2 span { background: var(--g-yellow); } .s-est h2 { color: var(--g-yellow-ink); }
.s-ch h2 span { background: var(--g-red); } .s-ch h2 { color: var(--g-red-ink); }
.tiles { display: flex; gap: 2.5mm; }
.tiles > div { flex: 1; border-left: 0.8mm solid var(--g-blue); padding: 0.4mm 0 0.4mm 1.8mm; }
.tiles > div:last-child { border-color: var(--g-red); }
.tiles b { display: block; font: 700 10.5pt/1.1 var(--display); white-space: nowrap; }
.tiles span { color: var(--g-muted); font-size: 6.8pt; }
figure { flex: 1; min-height: 0; display: flex; align-items: center; justify-content: center; }
figure svg { width: 100%; height: 100%; }
dl { display: grid; grid-template-columns: auto 1fr; gap: 0.7mm 2mm; }
dt { font-weight: 700; white-space: nowrap; } dl.num dt { font: 700 8pt var(--display); color: var(--g-ink); }
.out { margin-top: 1.2mm; color: var(--g-muted); }
.fr-nfr { display: flex; flex-direction: column; gap: 2mm; }
table { width: 100%; border-collapse: collapse; }
th { text-align: left; font-size: 6.6pt; font-weight: 600; color: var(--g-muted); border-bottom: 0.3mm solid var(--g-rule); padding: 0 1.2mm 0.5mm 0; }
td { vertical-align: top; padding: 0.55mm 1.2mm 0.55mm 0; border-bottom: 0.2mm solid var(--g-hair); }
td b { font-weight: 700; }
code { font-family: var(--mono); font-size: 6.6pt; word-break: break-word; }
td.tag { color: var(--g-blue-ink); font-weight: 600; white-space: nowrap; text-align: right; padding-right: 0; }
.ch td:first-child { color: var(--g-red-ink); font-weight: 700; width: 3mm; }
.br, .ret { color: var(--g-muted); }
.api code { font-weight: 600; color: var(--g-ink); }
.v1 { margin-bottom: 0.8mm; } .v1 b { color: var(--g-red-ink); margin-right: 1mm; }
.sheet { break-after: page; }
header.slim { grid-template-columns: 1fr; } header.slim h1 { font-size: 12pt; }
main.b { grid-template-rows: minmax(0, 1.12fr) minmax(0, 0.88fr);
         grid-template-areas: "cp cp cp cp cp cp cp cp wr wr wr wr"
                              "er er er er er er er er st st st st"; }
.s-comp { grid-area: cp; display: flex; flex-direction: column; } .s-erd { grid-area: er; display: flex; flex-direction: column; }
.s-wire { grid-area: wr; } .s-stack { grid-area: st; }
.s-erd h2 span { background: var(--g-yellow); } .s-erd h2 { color: var(--g-yellow-ink); }
.s-stack h2 span { background: var(--g-green); } .s-stack h2 { color: var(--g-green-ink); }
.wire { margin-bottom: 1.4mm; } .wire b { display: block; margin-bottom: 0.4mm; }
.wire pre { font: 6.6pt/1.3 var(--mono); background: var(--g-soft); border-left: 0.6mm solid var(--g-blue); padding: 0.9mm 1.4mm; white-space: pre-wrap; word-break: break-word; }
.stk td:first-child, .stk td:nth-child(2) { font-weight: 600; }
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


MEASURE = """() => {
  const out = {overflow: [], small: [], diagrams: {}, page_ok: true};
  const px2pt = v => v * 72 / 96;
  for (const sheet of document.querySelectorAll('.sheet'))
    if (sheet.scrollHeight > sheet.clientHeight + 1) out.page_ok = false;
  for (const s of document.querySelectorAll('main > section, .fr-part, .nfr-part, .s-scale')) {
    if (s.scrollHeight > s.clientHeight + 1 || s.scrollWidth > s.clientWidth + 1)
      out.overflow.push((s.querySelector('h2') || s).textContent.trim().slice(0, 60) + ` (${s.scrollHeight}px of ${s.clientHeight}px)`);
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
    out.diagrams[sec.querySelector('h2').textContent.trim().slice(1, 50)] = +(px2pt(min * k)).toFixed(2);
  }
  return out;
}""".replace("%(MIN_TEXT)s", str(MIN_TEXT_PT))


def render(sol: pathlib.Path, d: dict, check_only: bool):
    sys.path.insert(0, str(paths.PDFKIT))
    from build import inline_css
    from playwright.sync_api import sync_playwright
    page_html = inline_css(merge_fr(build_html(sol, d)), paths.PDFKIT)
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
    info = {"diagram_min_pt": min(m["diagrams"].values(), default=None), "diagrams_pt": m["diagrams"]}
    if not check_only:
        info.update(pdf=rel(pdf), png=[rel(png), rel(png_back)])
    return errs, info


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("solution"); ap.add_argument("--check", action="store_true", help="the gate only; write nothing")
    a = ap.parse_args()
    sol = pathlib.Path(a.solution).resolve()
    d, errs = load(sol)
    info = {}
    if not errs:
        errs, info = render(sol, d, a.check)
    print(json.dumps({"status": "sheet_failed" if errs else "ok", "errors": errs, **info}, indent=2, ensure_ascii=False))
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
