"""One source of truth for slides and script. Each S() call = one logical slide + its narration.

Progressive disclosure (2026-11-21): a logical slide is shown as several frames, one per reveal step, so the viewer sees a
table filled row by row and a diagram drawn box by box in request-flow order, as a candidate would at a whiteboard.

Reveal units, in document order, are found automatically at write time:
  - every body row of a table (the header stays), every row of a trace timeline;
  - every card, tile, property block, case / fix / why / hedge strip, takeaway line, grading note and interviewer answer;
  - every unit of an inlined figure: <!--SVG:name--> reads svg/name.steps.json, written by the kit's generators
    (boxes and arrows in request-flow order, one message per unit for a sequence).
The narration places them: "[+]" reveals the next unit, "[+N]" the next N, "[+*]" all that remain. Lines before the first
marker are spoken over the slide with nothing revealed. A slide that has units must reveal all of them (checked), unless it is
made with steps=False (then it is shown whole: thesis cards, "if asked" slides).

REVEAL_REPORT=1 python3 gen.py  does not stop at the first slide whose markers do not match its units: it lists every one, with
the source file and line, the unit count and the reveal count, and writes nothing.

One source, three outputs (2026-11-28, issue #5): write() emits the deck (video-slides.html) and the narration script
(<stem>.script.md) — both build intermediates — and write_reference_markdown() emits SD-NN_<Title>_Reference_Design.md, the
tracked GitHub-Pages document, from the same slides and lines. Nothing in the Markdown is written by hand.

This module lives in the kit (.claude/skills/reference-solution/kit/dsl.py); a solution's video/src/gen.py imports it from
there and never keeps a copy. The six-chapter structure (GUIDELINES §3): 1 prompt + context · 2 estimates · 3 API + data ·
4 C4 evolution through interviewer challenges · 5 the alternate path · 6 recap.
"""
import html as _h, json, os, pathlib, re, sys

SL = []          # list of dict(kind, html, say, name, chapter, steps)
STAGES = ["Prompt + context", "Estimates", "API + data", "Design + challenges", "Alternate", "Recap"]
META = dict(title="SD-NN: slides", heading="# SD-NN: reference solution", stem="reference", svg=None,
            voices="N=af_heart@0.92 I=bf_emma@0.95 C=am_michael@0.9 V=am_michael@0.84", names="C=Candidate V=Candidate N=Coach I=Interviewer",
            say="", automark=False, chapters=6,   # chapters: the last chapter number ("Chapter n of N")
            md=None)                     # write_reference_markdown() settings: dict(path, title, description, question_id, level, tags)
_cur = {"n": None}

def e(s): return _h.escape(s, quote=False)

def _where():
    f = sys._getframe(1)
    while f and f.f_code.co_filename == __file__: f = f.f_back
    return f"{pathlib.Path(f.f_code.co_filename).name}:{f.f_lineno}" if f else "?"

def S(body, say, cls="", name="", steps=True):
    """body: inner html of the slide; say: list of script lines ('C: ...', '[pause: 1.0]', '[+]')."""
    SL.append(dict(html=body, cls=cls, say=say if isinstance(say, list) else [say], name=name, chapter=_cur["n"], steps=steps,
                   src=_where()))

def chapter(n, title, stage, sub, say, aux=False):
    """A chapter card: a ribbon slide that also opens the script chapter."""
    _cur["n"] = (n, title)
    anchor(f"ch{n}")
    ribbon = "".join(f'<span class="{"done" if i < stage else ("on" if i == stage else "")}">{s}</span>' for i, s in enumerate(STAGES))
    body = (f'<div class="lbl">Chapter {n} of {META.get("chapters", 9)}</div><div class="s">{title}</div><div class="sub">{sub}</div>'
            f'<div class="ribbon">{ribbon}</div>')
    S(body, say if isinstance(say, list) else [say], cls="th chap" + (" aux" if aux else ""), name="card " + title, steps=False)

def subchapter(label, title, intro=None, sub=""):
    """A sub-section (5.1, 7.1 ...) with its own title card and a spoken one-sentence introduction."""
    _cur['n'] = (label, title)
    if intro:
        n, _, t = title.partition(": ")
        body = f'<div class="lbl">{label} · {e(n)}</div><div class="s">{e(t or title)}</div>' + (f'<div class="sub">{sub}</div>' if sub else "")
        S(body, intro if isinstance(intro, list) else [intro], cls="th card", name="card " + title, steps=False)

def title_slide(badge, title, scale, sub, say):
    """The opening title screen at 0:00 (slide 0, no corner number): the problem badge, the title, the scale chips and one
    line of subtitle, on the four-colour frame of DESIGN-TOKENS §1. Call it before chapter(1, ...); it is spoken inside
    chapter 1, so the video's first chapter still starts at 0:00. It is not part of the written design."""
    if SL: raise SystemExit("title_slide() must be the first slide")
    S(_title_body(badge, title, scale, sub), say, cls="th chap title", name="title", steps=False)

def _title_body(badge, title, scale, sub):
    body = (f'<div class="badge">{badge}</div><div class="s">{title}</div><div class="scale">' +
            "".join(f"<span>{x}</span>" for x in scale) + f'</div><div class="sub">{sub}</div>')
    return body

def auto_title_slide(outdir):
    """Slide 0 for a deck that did not call title_slide(), built from META: the problem ID from META["md"] (else the folder
    name), the topic from its title, the level, and the optional META["scale"] chips. Every video opens on a title screen."""
    if SL and "title" in SL[0]["cls"].split(): return
    md = META.get("md") or {}
    found = re.search(r"SD-\d+", f'{md.get("question_id", "")} {pathlib.Path(outdir).resolve()}')
    qid = found.group(0) if found else ""
    topic = re.sub(r"^SD-\d+\s*[·:]\s*|\s*(?:[—–:]\s*(?:reference design|reference solution)|:\s*slides)\s*$", "",
                   md.get("title") or META["title"])
    level = md.get("level", "Staff L6/L7")
    rank = level.split()[0]
    badge = " · ".join(x for x in (qid, f"{rank} reference solution") if x)
    S(_title_body(badge, e(topic), [e(x) for x in META.get("scale", [])], e(f"A system design round, worked end to end · {level}")),
      [f"N: {topic}. A reference solution at {rank} level.", "[pause: 1.2]"], cls="th chap title", name="title", steps=False)
    SL.insert(0, SL.pop())
    SL[0]["chapter"] = None

def takeaways(heading, bullets):
    """Statement-slide body: a short heading and an unnumbered list of takeaways, each one reveal unit. The narrator says the
    full sentence; the screen shows only what a viewer should remember (2026-11-29: never a transcript of the speech)."""
    return f'<div class="h">{heading}</div>' + "".join(f'<div class="tk">{b}</div>' for b in bullets)

def fig(name, cap=None):
    c = f'<figcaption>{cap}</figcaption>' if cap else ""
    return f'<figure class="grow" data-f="{name}"><!--SVG:{name}-->{c}</figure>'
def chips(*xs): return '<p class="chips">' + "<i>·</i>".join(xs) + "</p>"
def tr(*pairs): return '<div class="tr">' + "".join(f'<span class="{c}">{e(t)}</span>' for c, t in pairs) + "</div>"
# Strip kinds (2026-12-21): a strip card is styled only by one of these classes. The cards() colour names are accepted as
# aliases, because authors reach for them ("amb" for an honest limit); an unknown kind used to render as bare run-on text
# ("The honest limitFully offline…", SD-102 slide 83), so it now fails the build instead.
STRIP_KINDS = {"case": "case", "red": "case", "fixb": "fixb", "grn": "fixb", "whyb": "whyb", "blu": "whyb", "": "whyb",
               "amb": "hedge", "hedge": "hedge"}
def strip(*cards, cols=""):
    bad = [c for c, _, _ in cards if c not in STRIP_KINDS]
    if bad:
        raise SystemExit(f"{_where()}: strip kind(s) {bad} are not styled; use one of case (red: the naive answer, the break), "
                         "fixb (green: the mechanism), whyb (blue: covers / does not), hedge (amber: an honest limit, a "
                         "shed order) — or the cards() aliases red, grn, blu, amb")
    return f'<div class="strip {cols}">' + "".join(f'<div class="{STRIP_KINDS[c]}"><b class="t">{t}</b>{x}</div>'
                                                   for c, t, x in cards) + "</div>"
def line(t, cls=""): return f'<div class="line {cls}">{t}</div>'
def rejl(tool, why):
    """One line under a fix: the tool an interviewer will name, and the property that rules it out (one reveal unit)."""
    return f'<div class="rejb"><b class="t">Rejected</b><b>{tool}</b>: {why}</div>'
def grade(t): return f'<div class="grade"><b class="t">Coach · what is graded here</b>{t}</div>'
def cards(*cs, cols=2):
    """cards(("grn", "Title", "text"), ...): a grid of cards, each one reveal unit."""
    return f'<div class="cards c{cols}">' + "".join(f'<div class="cd {c}"><h3>{t}</h3><p>{x}</p></div>' for c, t, x in cs) + "</div>"

def dia(kicker, title, svg, extra="", chip=None, trs=None, q=False, red=False, vtag=None, cap=None):
    h1 = f'<h1 class="q">{title}</h1>' if q else f'<h1>{"<span class=vtag>"+vtag+"</span>" if vtag else ""}{title}</h1>'
    return (f'<div class="k{" r" if red else ""}">{kicker}</div>{h1}' + (chip or "") + (trs or "") + fig(svg, cap) + extra)

def plain(kicker, title, inner, q=False, red=False):
    h1 = f'<h1 class="q">{title}</h1>' if q else f'<h1>{title}</h1>'
    return f'<div class="k{" r" if red else ""}">{kicker}</div>{h1}{inner}'

def table(head, rows, cls="bt sm"):
    t = f'<table class="{cls}"><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr>"
    for r in rows:
        rc = ""
        if isinstance(r, tuple) and len(r) == 2 and isinstance(r[1], list): rc, r = r
        t += f'<tr class="{rc}">' + "".join(f"<td>{c}</td>" for c in r) + "</tr>"
    return t + "</table>"

def qs(who, q, say):
    S(f'<div class="who">{who}</div><div class="qq">{q}</div><div class="pz">Pause and answer before you continue</div>', say, cls="qs", steps=False)

def say_slide(text, say, heading="Three things to say"):
    """text: a list of short takeaways (preferred; one [+] each in the narration) or one quoted paragraph (older decks)."""
    many = isinstance(text, list)
    body = takeaways(heading, text) if many else f'<div class="s">{text}</div>'
    S(f'<div class="lbl">If asked, I\'d say</div>' + body, say, cls="th say", steps=many)

def key(lbl, text, say, cls="", heading=""):
    """text: a statement (shown whole) or a list of takeaways under heading (one [+] each in the narration)."""
    many = isinstance(text, list)
    body = takeaways(heading, text) if many else f'<div class="s">{text}</div>'
    S(f'<div class="lbl">{lbl}</div>' + body, say, cls="th " + cls, steps=many)


def mech_mark():
    """Record that the mechanism of the current challenge is now on screen (mech_slide calls it)."""
    MECH.append(dict(chapter=_cur["n"], at=len(SL) - 1))

TRACES = []      # (where, why_table): every trace() table; derivation-first requires a sequence diagram instead (lint)
def trace(kicker, title, events, hedge=None, red=True, why_table=None):
    """events: [(time, html)]; one timeline row per event, revealed one at a time.
    A step-by-step exchange between participants (pods, stores, phones) is a SEQUENCE DIAGRAM, not this table (GUIDELINES
    §7.2): draw it with seqsvg in diagrams.py and show it with stage(). Under META["format"] = "derivation-first" a trace
    table fails the build unless why_table says why no sequence fits (e.g. "pure geometry: no messages are exchanged")."""
    TRACES.append((_where(), why_table))
    rows = "".join(f'<tr><th>{t}</th><td>{x}</td></tr>' for t, x in events)
    return plain(kicker, title, f'<table class="tl">{rows}</table>' +
                 (f'<div class="hedge"><b class="t">{hedge[0]}</b>{hedge[1]}</div>' if hedge else ""), q=True, red=red)

def tech(kicker, title, pick, how, rejected, cite=None, cls=""):
    """A technology slide: the pick and how it is built one level deep, then each rejected alternative and why."""
    rows = [("pick", [f"<b>{pick[0]}</b>", pick[1]])] + [("rej", [f"{n}", w]) for n, w in rejected]
    inner = (f'<div class="techhow"><b class="t">How it is built</b>{how}</div>' +
             table(["Option", "Why it is chosen, or why not"], rows, "bt xs mx tech") +
             (f'<div class="cite">Background: {cite}</div>' if cite else ""))
    return plain(kicker, title, inner)


# ══ 2026-11-25 additions: descriptive property ids, mechanism and option infographics, objections, follow-ups ══
# Properties carry a slug, never a bare code: [S1-no-twice-coll], not S1. Declare them once; use pid() on slides and ps() in speech.
PROPS = {}      # "S1" -> "no-twice-coll"
def props(**kw):
    """props(S1="no-twice-coll", S2="no-late-recall", L1="create-never-waits"): the one declaration; slugs are lower-case words with hyphens."""
    for k, v in kw.items():
        if not re.fullmatch(r"[SL]\d", k) or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", v): raise SystemExit(f"props: bad id/slug {k}={v!r}")
        PROPS[k] = v
def pid(k):
    """On-screen tag: [S1-no-twice-coll], coloured by kind (red safety, green liveness)."""
    return f'<b class="pid {"safe" if k[0] == "S" else "live"}">[{k}-{PROPS[k]}]</b>'
_N = {"1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six"}
def ps(k):
    """Spoken tag: 'S-one, no twice coll' — the speech engine reads the slug as words, so the listener hears the meaning."""
    return f"{k[0]}-{_N[k[1]]}, {PROPS[k].replace('-', ' ')}"
_BARE_H = re.compile(r"(?<![\w-])(?:S[1-9]|L[1-4])(?![\w-])")
def lint_props():
    """Fail the build on a bare S1 / L2 on a slide or a bare 'S-one' in narration: every property is named by its slug (pid / ps)."""
    bad = []
    for s in SL:
        txt = re.sub(r"<[^>]+>", " ", re.sub(r'<b class="pid[^>]*>.*?</b>', "", s["html"]))
        if _BARE_H.search(txt): bad.append((s["src"], "slide", _BARE_H.search(txt).group(0)))
        for ln in s["say"]:
            m = re.match(r"^[A-Z]: (.*)$", ln)
            if m and re.search(r"(?<![\w-])[SL]-(?:one|two|three|four|five|six)(?![\w-])(?!,)", m.group(1)):
                bad.append((s["src"], "speech", ln[:60]))
    if bad: raise SystemExit("bare property codes (use pid('S1') on slides and ps('S1') in speech):\n" + "\n".join(map(str, bad[:12])))

_KIND = {"c4": "C4", "seq": "SEQUENCE", "erd": "ERD", "state": "STATE MACHINE", "fig": "FIGURE", "none": ""}
def dtag(kind):
    """The diagram-type pill: which picture type fits this mechanism or option (C4 · SEQUENCE · ERD · STATE MACHINE)."""
    return f'<span class="dtag {kind}">{_KIND[kind]}</span>' if kind != "none" else ""

def mech_slide(n, total, name, protects, how, rules, costs, say, diagram=None, live=True, short=None, part=None):
    """A theory mechanism as a composite infographic: the shorthand name with its diagram type, the four fixed blocks on the left
    (property protected · how it works · failure ruled out · cost) and the picture on the right.
    diagram = ("c4"|"seq"|"erd"|"state", svg_name, "Figure caption") or None (text-only, then the four blocks span the slide).
    protects: pass pid("S1") etc. so the property carries its slug. Units: four blocks, then the figure's own steps."""
    kind, svg, cap = diagram if diagram else ("none", None, None)
    blocks = (f'<div class="prop {"live" if live else "safe"}"><div class="lbl">Protects</div><p>{protects}</p></div>'
              f'<div class="prop"><div class="lbl">How it works</div><p>{how}</p></div>'
              f'<div class="prop safe"><div class="lbl">Rules out</div><p>{rules}</p></div>'
              f'<div class="prop cost"><div class="lbl">Costs</div><p>{costs}</p></div>')
    head = f'<div class="k">{part or "Mechanism"} · {n} of {total}</div><h1>{short or name} {dtag(kind)}</h1>'
    inner = f'<div class="info"><div class="infol">{blocks}</div><div class="infor">{fig(svg, cap)}</div></div>' if svg else blocks
    S(head + inner, say, cls="theory" + (" infocomp" if svg else ""), name=f"mech {n} {name}")
    mech_mark()

def option_slide(letter, name, verdict, pros, cons, pits, svg, say, pick=False, kind="c4", cap=None, part="Options"):
    """One option of the options matrix as its own infographic: pros, cons, the architecture drawn (C4 by default) and red pitfall boxes.
    pros, cons: lists of short strings (one reveal unit each). pits: pitfalls and edge cases, each a red box.
    The compact matrix table still follows these slides as the summary; it is not the place to explain an option."""
    li = lambda cls, xs: "".join(f'<div class="{cls}">{x}</div>' for x in xs)
    inner = (f'<div class="opt"><div class="optl"><div class="verdict {"pick" if pick else "rej"}">{verdict}</div>'
             f'<div class="pc"><div class="col"><b class="t">Pros</b>{li("pro", pros)}</div><div class="col"><b class="t">Cons</b>{li("con", cons)}</div></div>'
             f'<div class="pits"><b class="t">Pitfalls and edge cases</b>{li("pit", pits)}</div></div>'
             f'<div class="optr">{fig(svg, cap)}</div></div>')
    S(f'<div class="k">{part} · option {letter}</div><h1>{letter} · {name} {dtag(kind)}</h1>' + inner, say,
      cls="theory infocomp" + (" pickopt" if pick else ""), name=f"option {letter} {name}")

def objection(v, objection_text, svg, say, kind="seq", cap=None, extra=""):
    """The objection that forces the next version, shown as a diagram (a sequence of the failing case), never a timetable:
    the viewer watches the sequence break, then the next version's C4 delta answers it."""
    S(dia(f"Objection to V{v}", objection_text, svg, extra=extra, q=True, red=True, cap=cap), say, cls="dia objection")

def followups(items, say):
    """Recap chapter: the follow-up questions an interviewer asks next, each a reveal unit. items: [(question, where_to_look)]."""
    S(plain("Recap · follow-ups", "Questions you should be ready for next", table(["Follow-up question", "Where this video answers it"],
      [[q, w] for q, w in items], "bt sm")), say, cls="theory")

def wire(req, resp, kicker, title, say, lang="http", cap=None):
    """A concrete external API shape (a card network, a bank rail): request over response, as on the wire; each is one reveal unit."""
    S(plain(kicker, title, f'<div class="wirepair"><div class="line">{code(req, lang)}</div><div class="line">{code(resp, lang)}</div></div>'), say, cls="wirepair")

# ── older-format traces: <pre class="trace"> → a timeline table (kept for retrofitted solutions; new slides use trace()) ──
_TR = re.compile(r'<pre class="trace">(.*?)</pre>', re.S)
def timeline(m):
    """A monospace trace becomes a two-column timeline table in the body font: no monospace arithmetic or prose."""
    rows = []
    for ln in m.group(1).strip("\n").split("\n"):
        t = re.match(r'\s*<span class="t">(.*?)</span>(.*)$', ln)
        when, what = (t.group(1).strip(), t.group(2).strip()) if t else ("", ln.strip())
        what = what.replace(" × ", " &times; ").replace(" = ", " &#8202;=&#8202; ")
        rows.append(f'<tr><th>{when}</th><td>{what}</td></tr>')
    return '<table class="tl">' + "".join(rows) + "</table>"

# ── pacing (ported from theory/video/course.py, 2026-11-17 rework) ──
PACE = dict(section_out=1.4, card_in=1.2, card_out=1.8)
PAUSE_AFTER = {"sm": 0.5, "card": 0.0, "th": 1.6, "dia": 1.1, "table": 1.0, "code": 1.0, "tl": 1.0, "qs": 0.6}
PAUSE_BEFORE = {"sm": 0.4, "dia": 1.3, "table": 1.0, "code": 1.0, "tl": 1.0, "th": 0.7}
DEFAULT_AFTER, DEFAULT_BEFORE = 0.8, 0.6
MAX_STEPS = 12            # a slide with more reveal steps is two slides (GUIDELINES §7.2)
REVEAL_BEAT = 0.45        # after a reveal, a beat so the eye lands on the new element before the voice explains it

def kind(s):
    c, h = s["cls"].split(), s["html"]
    if s["name"].startswith("card "): return "card"
    if "qs" in c: return "qs"
    if "th" in c: return "th"
    if "sm" in c: return "sm"
    if "<figure" in h: return "dia"
    if "<table" in h and 'class="tl' not in h: return "table"
    if 'class="tl' in h: return "tl"
    if "<pre" in h: return "code"
    return "plain"

# ── reveal units ──
UNIT_DIV = re.compile(r'<div class="(?:tk|cd|tile|prop|case|fixb|whyb|rejb|hedge|line|grade|ans|techhow|pro|con|pit|mchip|eb|usedin|apil|fx)\b')
TOKENS = re.compile(r'<table[^>]*>|</table>|<tr\b|' + UNIT_DIV.pattern + r'|<span class="rv\b|<!--SVG:([\w.-]+)-->')

def tag_units(h, svgdir):
    """Insert data-u="k" on every html unit; return (html, units). A unit is ("u", k) or ("svg", figure, [keys])."""
    out, units, pos, tables = [], [], 0, []
    for m in TOKENS.finditer(h):
        out.append(h[pos:m.start()]); tok = m.group(0); pos = m.end()
        if tok.startswith("<table"):
            tid = sum(1 for x in out if x.startswith("<table"))
            tables.append(dict(tl='class="tl' in tok, row=0, id=tid)); out.append("<table data-t=\"%d\"" % tid + tok[6:])
        elif tok == "</table>":
            tables and tables.pop(); out.append(tok)
        elif tok == "<tr":
            t = tables[-1] if tables else dict(tl=True, row=1, id=None)
            t["row"] += 1
            if t["tl"] or t["row"] > 1:
                units.append(("u", len(units), t["id"])); out.append(f'<tr data-u="{len(units)-1}"')
            else:
                out.append(tok)
        elif tok.startswith("<!--SVG:"):
            name = m.group(1); out.append(tok)
            p = svgdir / f"{name}.steps.json"
            if p.exists():
                for keys in json.loads(p.read_text()):
                    units.append(("svg", name, keys))
        else:
            units.append(("u", len(units)))
            tag = "<span " if tok.startswith("<span") else "<div "
            out.append(tok.replace(tag, f'{tag}data-u="{len(units)-1}" ', 1))
    out.append(h[pos:])
    return "".join(out), units

MARK = re.compile(r"^\[\+(\d+|\*)?\]$")

def pages(s, units):
    """Split a slide's narration at the reveal markers: [(visible_unit_count, lines)]."""
    out, vis, cur = [], 0, []
    for ln in s["say"]:
        m = MARK.match(ln)
        if not m:
            cur.append(ln); continue
        if not s["steps"]:
            raise SystemExit(f"slide {s['name'] or s['html'][:50]!r}: reveal marker on a steps=False slide")
        if cur or out:
            out.append((vis, cur)); cur = []
        n = m.group(1)
        vis = len(units) if n == "*" else vis + int(n or 1)
        if vis > len(units):
            raise SystemExit(f"slide {s['name'] or s['html'][:60]!r}: {vis} reveals but only {len(units)} units")
    out.append((vis, cur))
    if s["steps"] and units and vis < len(units):
        raise SystemExit(f"slide {s['name'] or re.sub('<[^>]+>', ' ', s['html'])[:70]!r}: only {vis} of {len(units)} units revealed "
                         f"(figure plans: {sorted({u[1] for u in units if u[0] == 'svg'})}); add [+] markers or steps=False")
    if not s["steps"]:
        out = [(len(units), out[0][1])]
    return out

def hide_css(pid, units, vis, fresh):
    sel, now = [], []
    for i, u in enumerate(units):
        if u[0] == "u":
            k = f'#{pid} [data-u="{u[1]}"]'
            (sel if i >= vis else now if i >= fresh else []).append(k)
        else:
            for key in u[2]:
                k = f'#{pid} figure[data-f="{u[1]}"] [data-k="{key}"]'
                if i >= vis: sel.append(k)
    css = (",".join(sel) + "{visibility:hidden}") if sel else ""
    # A row not yet revealed keeps its space (visibility only), so column widths and row heights are those of the full table on
    # every step and nothing moves (2026-11-29, PR #10 review). So that there are no empty ruled rows, its rules and tint are
    # made transparent, and the table's bottom rule is drawn as an inset shadow (no geometry) under the last revealed row, or
    # under the header row while no body row is on screen.
    rows = [k.replace(' [', ' tr[') for k in sel if ' [data-u=' in k]
    if rows:
        css += ",".join(f"{k}>*" for k in rows) + "{border-color:transparent!important;background:transparent!important;box-shadow:none!important}"
    tabs = {}
    for i, u in enumerate(units):
        if u[0] == "u" and len(u) > 2 and u[2] is not None: tabs.setdefault(u[2], []).append(i)
    for tid, idx in tabs.items():
        if idx[-1] < vis: continue                                # the whole table is on screen: its own bottom rule
        css += f'#{pid} table[data-t="{tid}"]{{border-bottom-color:transparent}}'
        shown = [i for i in idx if i < vis]
        if shown:
            last = f'#{pid} tr[data-u="{units[shown[-1]][1]}"]>*'
            css += f"{last}{{box-shadow:inset 0 -1.6pt 0 var(--ink)}}"
            css += f'#{pid} table.mx tr.pick[data-u="{units[shown[-1]][1]}"]>td:first-child{{box-shadow:inset 5pt 0 0 var(--green),inset 0 -1.6pt 0 var(--ink)}}'
        else:                                                     # a trace has no header row, so only a booktabs table matches
            css += f'#{pid} table.bt[data-t="{tid}"] tr:first-child>th{{box-shadow:inset 0 -1.6pt 0 var(--ink)}}'
    css += "".join(f"{k.replace(' [', ' tr[')} > td{{background:var(--now)}}" for k in now)   # only rows match: a soft tint on the row just added
    return f"<style>{css}</style>" if css else ""

def pace(k, prev, say_first, say_last):
    """Lead and tail pauses of one logical slide (the course builder's beats)."""
    lead = [x for x in say_first[:1] if x.startswith("[pause")]
    tail = [x for x in say_last[::-1] if x.startswith("[pause")][:1]
    tailv = float(re.findall(r"[\d.]+", tail[0])[0]) if tail else 0
    if k == "card":
        return ([f"[pause: {PACE['section_out']}]"] if prev is not None else []), [f"[pause: {PACE['card_in']}]"], [f"[pause: {max(PACE['card_out'], tailv)}]"]
    leadv = float(re.findall(r"[\d.]+", lead[0])[0]) if lead else 0
    return [], [f"[pause: {max(PAUSE_BEFORE.get(k, DEFAULT_BEFORE), leadv)}]"], [f"[pause: {round(max(PAUSE_AFTER.get(k, DEFAULT_AFTER), tailv), 2)}]"]

def strip_edge_pauses(lines, first, last):
    if first:
        while lines and lines[0].startswith("[pause"): lines = lines[1:]
    if last:
        while lines and lines[-1].startswith("[pause"): lines = lines[:-1]
    return lines


# ── legacy narration: place reveal markers automatically (retrofit aid, 2026-11-22) ──
# A slide whose narration has no (or too few) markers is not an error when META["automark"] is on: its spoken lines are split into
# sentences (then clauses, when sentences are fewer than units) and dealt out to the reveal units in order, using word overlap between
# each unit's text and each sentence to choose the cut points. Slides written for the current standard carry hand-placed markers and
# are never touched. Hand-place markers wherever the result reads badly; the report names what was automarked.
AUTOMARKED = []
_SENT = re.compile(r'(?<=[.?!])\s+(?=[A-Z“"\'(0-9])')
_CLAUSE = re.compile(r'(?<=[,;:])\s+(?=\w)|\s+(?:—|and then|but|so|while)\s+')
_W = lambda t: {w for w in re.findall(r"[a-z0-9]{4,}", t.lower())}

def _unit_texts(h, units):
    ks = [(m.start(), int(m.group(1))) for m in re.finditer(r'data-u="(\d+)"', h)]
    txt = {}
    for i, (pos, k) in enumerate(ks):
        end = ks[i + 1][0] if i + 1 < len(ks) else len(h)
        txt[k] = re.sub(r"<[^>]+>", " ", h[pos:end])
    return [txt.get(i, "") for i in range(len(units))]

def automark(s, h, units):
    U = len(units)
    items = []                                   # (is_sentence, text)
    for ln in s["say"]:
        m = re.match(r"^([A-Z]): (.*)$", ln, re.S)
        if not m or MARK.match(ln): items.append((False, ln)); continue
        for sen in _SENT.split(m.group(2).strip()): items.append((True, f"{m.group(1)}: {sen}"))
    def count(): return sum(1 for a, _ in items if a)
    if count() < U:                               # not enough sentences: cut at clauses, longest first
        while count() < U:
            cand = [(i, len(t.split())) for i, (a, t) in enumerate(items) if a and len(_CLAUSE.split(t[3:])) > 1]
            if not cand: break
            i = max(cand, key=lambda c: c[1])[0]; v = items[i][1][:3]; parts = _CLAUSE.split(items[i][1][3:], maxsplit=1)
            items[i:i+1] = [(True, v + parts[0].strip()), (True, v + parts[1].strip())]
    sidx = [i for i, (a, _) in enumerate(items) if a]; M = len(sidx)
    if M == 0: return False
    G = min(U, M)                                 # groups of consecutive sentences, one per marker
    ut = _unit_texts(h, units); uw = [_W(t) for t in ut]
    # unit counts per group (when sentences < units, some groups reveal several units)
    per = [U // G + (1 if g < U % G else 0) for g in range(G)]
    first = [sum(per[:g]) for g in range(G)]      # first unit of each group
    sw = [_W(items[i][1]) for i in sidx]
    # dynamic programme: cut[g] = first sentence of group g; maximise overlap of the group's first unit with its sentences, even-ish sizes
    import functools
    ideal = M / G
    @functools.lru_cache(None)
    def best(g, start):
        if g == G: return (0.0, ()) if start == M else (-1e9, ())
        out = (-1e9, ())
        for end in range(start + 1, M - (G - g - 1) + 1):
            words = set().union(*sw[start:end]); ref = uw[first[g]] if uw[first[g]] else set()
            sc = len(ref & words) / (len(ref) + 2) - 0.12 * abs((end - start) - ideal)
            rest = best(g + 1, end)
            if rest[0] + sc > out[0]: out = (rest[0] + sc, (start,) + rest[1])
        return out
    cuts = best(0, 0)[1]
    if not cuts: cuts = tuple(round(g * ideal) for g in range(G))
    mark_at = {sidx[c]: per[g] for g, c in enumerate(cuts)}
    new = []
    for i, (a, t) in enumerate(items):
        if i in mark_at: new.append("[+]" if mark_at[i] == 1 else f"[+{mark_at[i]}]")
        new.append(t)
    s["say"] = new
    return True

def report(svgdir):
    """REVEAL_REPORT mode: every slide whose markers do not cover its units, with where to edit it."""
    bad = []
    for s in SL:
        h, units = tag_units(s["html"], svgdir)
        if not s["steps"] or not units and not any(MARK.match(x) for x in s["say"]): continue
        try: pages(s, units)
        except SystemExit:
            marks = [MARK.match(x).group(1) for x in s["say"] if MARK.match(x)]
            n = sum(len(units) if m == "*" else int(m or 1) for m in marks)
            spoken = sum(1 for x in s["say"] if re.match(r"^[A-Z]: ", x))
            figs = sorted({u[1] for u in units if u[0] == "svg"})
            bad.append(f"{s['src']:<16} units {len(units):>3}  reveals {n:>3}  spoken lines {spoken:>3}  "
                       f"{(s['name'] or re.sub('<[^>]+>', ' ', s['html']))[:60].strip()!r}" + (f"  figures {figs}" if figs else ""))
    print("\n".join(bad) or "all slides reveal all their units")
    print(f"{len(bad)} of {len(SL)} slides need markers (or steps=False)")
    raise SystemExit(0)

_FIG = re.compile(r"<!--SVG:([\w.-]+)-->")
def lint_recap(svgdir):
    """GUIDELINES §3, chapter 6 (2026-11-29): every component view the design opened (a figure drawn from it in chapter 4)
    comes back in the recap as a badged view of it ("from": "comp-x" + "badges"), so the recap shows the whole design —
    the final container view and the inside of every container a challenge entered — not the container view alone."""
    dsl_file = svgdir.parents[1] / "workspace.dsl"
    if not dsl_file.exists(): return
    comps = set(re.findall(r'^\s*component\s+\S+\s+"([\w-]+)"', dsl_file.read_text(encoding="utf-8"), flags=re.M))
    def src(name):
        m = svgdir / f"{name}.meta.json"
        return json.loads(m.read_text()).get("source") if m.exists() else None
    def badged(name):
        st = svgdir / f"{name}.steps.json"
        return st.exists() and "p:badge:" in st.read_text()
    chap = lambda s: str(s["chapter"][0]).split(".")[0] if s["chapter"] else ""
    used = {src(f) for s in SL if chap(s) == "4" for f in _FIG.findall(s["html"])} & comps
    recap = {src(f) for s in SL if chap(s) == "6" for f in _FIG.findall(s["html"]) if badged(f)}
    missing = sorted(used - recap)
    if missing:
        raise SystemExit("recap: the design opened the component view(s) " + ", ".join(missing) + " but the recap does not show "
                         "them. Add to views.json a view per component view, e.g. \"recap-" + missing[0].removeprefix("comp-") +
                         "\": {\"from\": \"" + missing[0] + "\", \"slot\": \"stage\", \"badges\": {component: mechanism, …}} "
                         "(badge the components the fixes touched), and in chapter 6, after the final container view, a "
                         "stage(\"Recap · inside the <container>\", …) with one [+] line per badge.")

def lint_lifecycles(svgdir):
    """GUIDELINES §3.5 (2026-12-21): a lifecycle drawn in chapter 3 that grows later is one staged statesvg machine; every
    stage it declares is shown (as a delta in the challenge that adds it), and the recap shows the final machine whole. A
    chapter-3 lifecycle that promises "the rest arrives later" and never shows it was SD-102's slide 52."""
    chap = lambda s: str(s["chapter"][0]).split(".")[0] if s["chapter"] else ""
    seen, bad = {}, []
    for s_ in SL:
        for f in _FIG.findall(s_["html"]):
            m = svgdir / f"{f}.meta.json"
            if not m.exists(): continue
            meta = json.loads(m.read_text())
            if not str(meta.get("canon", "")).startswith("state:"): continue
            seen.setdefault(meta["canon"], []).append((chap(s_), meta))
    for canon, shows in seen.items():
        stages = next((mt["stages"] for _, mt in shows if mt.get("stages")), None)
        if not stages: continue
        shown = {mt.get("stage") for _, mt in shows}
        missing = [st for st in stages if st not in shown]
        if missing:
            bad.append(f"lifecycle {canon!r}: stage(s) {missing} are declared but no slide shows them (save a delta with "
                       "upto=…, reveal=\"new\" in the challenge that adds them)")
        if not any(c == "6" and mt.get("stage") == stages[-1] and mt.get("reveal") == "none" for c, mt in shows):
            bad.append(f"lifecycle {canon!r}: the recap (chapter 6) must show the final machine whole "
                       f"(save(..., reveal=\"none\") and a stage(\"Recap · …\") slide)")
    if spec_at_least(3, 1):
        # an unstaged lifecycle shown in chapter 3 and again later has grown without saying so: stage it
        for canon, shows in seen.items():
            if any(mt.get("stages") for _, mt in shows): continue
            chs = {c for c, _ in shows}
            if "3" in chs and chs & {"4", "5"}:
                bad.append(f"lifecycle {canon!r}: shown in chapter 3 and again in a challenge without stages; declare "
                           "States(..., stages=(…)) so each addition is marked and the recap shows it final (spec 3.1)")
    if bad:
        raise SystemExit("lifecycle gates failed:\n  " + "\n  ".join(bad))


def write(outdir):
    out = pathlib.Path(outdir); svgdir = pathlib.Path(META["svg"] or out / "svg")
    for s in SL: s["html"] = _TR.sub(timeline, s["html"])
    if os.environ.get("REVEAL_REPORT"):
        report(svgdir)
    auto_title_slide(out)
    lint_props()
    lint_recap(svgdir)
    lint_derivation(svgdir)
    lint_lifecycles(svgdir)
    sl = list(SL)                                    # sl[0] is the title screen, slide 0
    sl[0]["chapter"] = next((s["chapter"] for s in sl[1:] if s["chapter"]), None)  # spoken inside chapter 1: it starts at 0:00
    plan = []
    for s in sl:
        h, units = tag_units(s["html"], svgdir)
        if not s["steps"]:
            units = []          # shown whole; any data-u stays inert
        elif units and META.get("automark"):
            try: pages(s, units)
            except SystemExit:
                s["say"] = [x for x in s["say"] if not MARK.match(x)]
                if automark(s, h, units): AUTOMARKED.append(s["src"])
        plan.append((s, h, units, pages(s, units)))
    total = sum(len(pg) for _, _, _, pg in plan)
    big = [(s["src"], len(pg)) for s, _, _, pg in plan if len(pg) > MAX_STEPS]
    if big:
        print(f"warning: {len(big)} slides have more than {MAX_STEPS} reveal steps (split them): {big[:6]}")
    w = max(2, len(str(total)))
    nm = lambda i: f"v-{i:0{w}d}"
    head = (f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8">\n<title>{e(META["title"])}</title>\n'
            '<link rel="stylesheet" href="style.css">\n<link rel="stylesheet" href="deck.css">\n<link rel="stylesheet" href="video.css">\n<link rel="stylesheet" href="google-theme.css">\n'
            '<style>:root{--qid:"' + (re.search(r"SD-\d+", str(out.resolve())) or re.search(r"(.*)", "SD")).group(0) + '"}</style>\n</head><body>\n')
    parts, script = [head], [META["heading"] + "\n"]
    script.append("<!-- Video script for the reference-solution kit's build_video.py. [slide: v-NNN] = frames/v-NNN.png; [reveal: v-NNN] = the next\n"
                  "     reveal step of the same slide. Generated from src/*.py: edit the sources, not this file. -->")
    script.append(f"<!-- voices: {META['voices']} -->")
    script.append(f"<!-- names: {META['names']} -->")
    if META["say"]:
        script.append(f"<!-- say: {META['say']} -->")
    script.append("")
    last, prev, page = None, None, 0
    for n, (s, h, units, pg) in enumerate(plan):
        k = kind(s)
        before, lead, tail = pace(k, prev, s["say"], s["say"])
        script += before
        if s["chapter"] != last and s["chapter"]:
            c, t = s["chapter"]
            script.append(f"\n## {c} {t}\n"); last = s["chapter"]
        fresh = 0
        for j, (vis, lines) in enumerate(pg):
            page += 1; pid = f"p{page}"
            cls = ("slide " + s["cls"]).strip()
            parts.append(f"<!-- {nm(page)} · slide {n}{f' step {j+1}/{len(pg)}' if len(pg) > 1 else ''} · {e(s['name'] or re.sub('<[^>]+>', ' ', s['html'])[:40])} -->\n"
                         f'<div class="{cls}" id="{pid}" data-n="{n}" data-frame="{nm(page)}">{hide_css(pid, units, vis, fresh if j else vis)}\n{h}\n</div>\n')
            fresh = vis
            body = strip_edge_pauses(list(lines), j == 0, j == len(pg) - 1)
            if j == 0:
                script.append(f"[slide: {nm(page)}]"); script += lead
            else:
                script.append(f"[reveal: {nm(page)}]"); script.append(f"[pause: {REVEAL_BEAT}]")
            script += body
        script += tail; script.append("")
        prev = k
    parts.append("</body></html>\n")
    (out / "video-slides.html").write_text("".join(parts), encoding="utf-8")
    (out / f"{META['stem']}.script.md").write_text("\n".join(script), encoding="utf-8")
    # the publish kit runs after `clean` has removed the deck and the frames, so the counts it quotes are kept here
    (out / "publish").mkdir(exist_ok=True)
    (out / "publish" / "deck.json").write_text(json.dumps({"slides": len(SL) - 1, "frames": total}) + "\n", encoding="utf-8")
    if AUTOMARKED: print(f"automarked {len(AUTOMARKED)} legacy slides (hand-place markers to refine): {AUTOMARKED[:6]} …")
    return len(SL) - 1, total

def words(prefix):
    n = 0
    for s in SL:
        for ln in s["say"]:
            if re.match(rf"^{prefix}: ", ln): n += len(ln.split()) - 1
    return n

def words_by_chapter():
    out = {}
    for s in SL:
        c = s["chapter"][0] if s["chapter"] else "-"
        c = str(c).split(".")[0]
        out[c] = out.get(c, 0) + sum(len(ln.split()) - 1 for ln in s["say"] if re.match(r"^[A-Z]: ", ln))
    return out

# ── LaTeX and highlighted code (the course builder's KaTeX and highlight.js helpers, cached on disk) ──
import json as _json, pathlib as _pl, subprocess as _sp
_TV = _pl.Path(__file__).resolve().parents[4] / "theory" / "video"
_CACHE = _pl.Path.home() / ".cache/sd-course"
def _node(script, cachefile, key, payload):
    f = _CACHE / cachefile
    d = _json.loads(f.read_text()) if f.exists() else {}
    if key not in d:                    # parallel gen.py runs (batch) share these files: written atomically below
        r = _sp.run(["node", str(_TV / script)], input=_json.dumps([payload]), capture_output=True, text=True)
        if r.returncode: raise SystemExit(f"{script} failed: {r.stderr[-300:]}")
        d[key] = _json.loads(r.stdout)[0]; f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_name(f".{f.name}.{os.getpid()}"); tmp.write_text(_json.dumps(d)); tmp.replace(f)
    return d[key]

def tex(src):
    """A display formula as MathML."""
    m = _node("tex.js", "tex.json", f"1|{src}", [src, True]).replace(' display="block"', "")
    return f'<div class="fxone" data-tex="{_h.escape(src)}">{m}</div>'

# Code on a 1080p slide (2026-11-22): pseudocode by default; a real language only when its idiom is the lesson (the exact
# client call, the conditional write). Short lines, few of them, and the lines the narration is about marked as key lines.
CODE_COLS, CODE_LINES = 56, 12
_LANGS = {"python": "python", "sql": "sql", "http": "http", "json": "json", "go": "go", "java": "java", "rust": "rust",
          "ts": "typescript", "typescript": "typescript", "bash": "bash", "yaml": "yaml"}
_PSEUDO_KW = re.compile(r"\b(if|then|else|elif|for|each|in|while|until|repeat|return|function|def|try|catch|retry|and|or|not|"
                        r"do|end|on|wait|emit|with|loop|break|continue|let|var)\b")

def _pseudo_hl(src):
    """A tiny highlighter for pseudocode: keywords, strings, numbers and comments (# or //)."""
    out = []
    for ln in src.split("\n"):
        body, _, cm = ln.partition("#") if "#" in ln else ln.partition("//")
        mark = "#" if "#" in ln else "//"
        b = e(body)
        b = re.sub(r"(&quot;[^&]*&quot;|\"[^\"]*\"|'[^']*')", r'<span class="hljs-string">\1</span>', b)
        b = re.sub(r"(?<![\w.])(\d[\d_,.]*)(?![\w])", r'<span class="hljs-number">\1</span>', b)
        b = _PSEUDO_KW.sub(r'<span class="hljs-keyword">\1</span>', b)
        out.append(b + (f'<span class="hljs-comment">{mark}{e(cm)}</span>' if cm or ln.rstrip().endswith(mark) else ""))
    return "\n".join(out)

def _split_lines(h):
    """Split highlighted HTML into lines, closing and reopening spans that cross a line break."""
    lines, stack, cur = [], [], ""
    for tok in re.split(r"(<span[^>]*>|</span>|\n)", h):
        if tok == "\n":
            lines.append(cur + "</span>" * len(stack)); cur = "".join(stack)
        elif tok.startswith("<span"):
            stack.append(tok); cur += tok
        elif tok == "</span>":
            stack and stack.pop(); cur += tok
        else:
            cur += tok
    return lines + [cur + "</span>" * len(stack)]

def code(src, lang="pseudo", hl=(), cols=None, reveal=False):
    """Code on a slide, highlighted with the Google-theme token colours (video.css), its language shown as the flag.
    lang: "pseudo" (default; the rule is pseudocode unless the idiom is the point) or go, python, sql, http, json, java …
    hl:   1-based line numbers of the key lines (tinted and barred): the lines the narration is about.
    reveal: True makes every line its own reveal unit (one [+] per line), so a wire format can be built up line by line.
    Refuses a line longer than CODE_COLS (56) characters or more than CODE_LINES (12) lines: shorten it or split the slide."""
    src = src.strip("\n"); lines = src.split("\n"); cols = cols or CODE_COLS
    long = [l for l in lines if len(l) > cols]
    if long or len(lines) > CODE_LINES:
        raise SystemExit(f"{_where()}: code block too wide or too long for 1080p ({len(lines)} lines, max {CODE_LINES}; "
                         f"longest {max(map(len, lines))} characters, max {cols}): {(long or lines)[0].strip()[:50]!r}")
    if lang == "pseudo":
        h = _pseudo_hl(src)
    else:
        h = _node("hl.js", "hl.json", f"{_LANGS[lang]}|{src}", [src, _LANGS[lang]])
    keys = set(hl)
    rv = "rv " if reveal else ""
    body = "".join(f'<span class="{rv}ln{" key" if i in keys else ""}">{l or " "}</span>' for i, l in enumerate(_split_lines(h), 1))
    flag = "pseudocode" if lang == "pseudo" else lang
    return f'<pre class="code hl{" keys" if keys else ""}" data-lang="{flag}">{body}</pre>'

def pseudo(src, hl=()):
    """Pseudocode (the default for code on a slide)."""
    return code(src, "pseudo", hl)



# ══ 2026-11-28 (issue #5): C4-first, challenge-driven helpers ══════════════════════════════════════════════════════════════
HEADER_PT = 880      # usable width of a stage header, in points (13.333 in − padding)

def _header_pt(kicker, title):
    """Approximate width of the widest stage header line: kicker in 11 pt tracked caps, title in 22 pt Plus Jakarta Sans."""
    t = re.sub(r"<[^>]+>", "", title)
    return max(len(kicker) * 11 * 0.78, len(t) * 22 * 0.52)


def stage(kicker, title, svg, say, cap=None, vtag=None, extra="", name="", steps=True, q=False, red=False):
    """A diagram-only slide for a C4 view or a delta of it (c4-diagrams slot "stage"): the kicker-over-title header every
    slide has, in its compact size, and the figure fills the rest of the frame. The caption is not drawn on the frame; it becomes the figure's alt text in the Markdown.
    The header must fit on one line (a wrapped header pushes the figure down and reads as a mistake): shorten the title."""
    if _header_pt(kicker, title) > HEADER_PT:
        raise SystemExit(f"{_where()}: stage header too long for one line ({_header_pt(kicker, title):.0f} > {HEADER_PT} pt): "
                         f"{kicker!r} + {title!r}. Shorten the title (move detail into the narration).")
    v = f'<span class="vtag">{vtag}</span>' if vtag else ""
    if vtag: anchor(vtag)
    h1 = f'<h1 class="q">' if q else "<h1>"
    k = f'<div class="k{" r" if red else ""}">{kicker}</div>'
    S(f'{k}{h1}{v}{title}</h1>' + fig(svg, cap) + extra, say, cls="dia stage", name=name or title, steps=steps)


def zoom(kicker, title, svg, cards, say, cap=None, q=False, red=False, title2=None):
    """A C4 zoom in two slides (2026-11-28): the full component (or container) view with the boxes in play marked and the rest
    dimmed, full frame — then the explanation as cards at full size. Replaces a small diagram over a strip of cards, which put
    1080p labels under 14 px. The narration is split where the figure's reveal steps run out: the lines up to the last figure
    step stay with the picture, the rest (one [+] per card) go with the cards. Same title on both, so it reads as one beat."""
    n_fig = len(json.loads((pathlib.Path(META["svg"]) / f"{svg}.steps.json").read_text()))
    fig_say, card_say, cnt = [], [], 0
    for ln in say:
        m = MARK.match(ln)
        if m and not card_say and cnt >= n_fig:
            card_say.append(ln)
            continue
        if m and not card_say:
            cnt += n_fig if m.group(1) == "*" else int(m.group(1) or 1)
        (card_say if card_say else fig_say).append(ln)
    if not card_say:
        raise SystemExit(f"{_where()}: zoom {svg!r}: the narration reveals only the figure's {n_fig} steps; add one [+] per card after them")
    stage(kicker, title, svg, fig_say, cap=cap, q=q, red=red, name=f"zoom {svg}")
    S(plain(kicker, title2 or title, cards, q=q, red=red), card_say, cls="zoomcards", name=f"zoom cards {svg}")


def challenge(n, total, title, question, intro=None, crux=False, race=False):
    """Open challenge 4.n: a sub-chapter card (spoken by the coach) and the interviewer's question, verbatim.
    crux=True marks the challenge the question is about (derivation-first format: it needs a runner-up deep dive);
    race=True says its crux is a race, which needs a contention estimate in chapter 2 (GUIDELINES §3.3)."""
    subchapter(f"4.{n}", f"Challenge {n}: {title}", intro or [f"N: Challenge {n} of {total}."])
    anchor(f"C{n}")
    CHALLENGES.append(n)
    if crux: CRUX.append(dict(n=n, race=race, at=len(SL)))
    qs(f"Interviewer · challenge {n} of {total}", f"“{question}”", [f"I: {question}", "[pause: 2.0]"])


def push(question):
    """The interviewer goes one level deeper on the fix just given ("what if the fix fails?")."""
    qs("Interviewer · one level deeper", f"“{question}”", [f"I: {question}", "[pause: 1.5]"])


# ══ single-source Markdown (issue #5, Workstream 3) ═══════════════════════════════════════════════════════════════════════
# The reference design is the slides and the narration, rendered for reading: every slide becomes a section with its
# visual (tables, code, formulas, figures) and the spoken lines beneath it — the candidate's lines as prose, the interviewer
# as quotes, "If asked, I'd say" as a TIP and the coach as IMPORTANT. Edit video/src/*.py, never the .md.
from html.parser import HTMLParser as _HP

class _Node:
    __slots__ = ("tag", "attrs", "kids")
    def __init__(self, tag, attrs): self.tag, self.attrs, self.kids = tag, dict(attrs), []
    @property
    def cls(self): return set((self.attrs.get("class") or "").split())

class _Tree(_HP):
    VOID = {"br", "img", "hr", "meta", "link", "input"}
    def __init__(self):
        super().__init__(convert_charrefs=True); self.root = _Node("root", {}); self.stack = [self.root]
    def handle_starttag(self, tag, attrs):
        n = _Node(tag, attrs); self.stack[-1].kids.append(n)
        if tag not in self.VOID: self.stack.append(n)
    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag: del self.stack[i:]; return
    def handle_data(self, d): self.stack[-1].kids.append(d)
    def handle_comment(self, d):
        if d.startswith("SVG:"): self.stack[-1].kids.append(_Node("svgref", [("name", d[4:])]))

def _tree(h):
    t = _Tree(); t.feed(h); t.close(); return t.root

def _text(n):
    """Inline Markdown of a node: bold, italics, code, property tags; whitespace collapsed."""
    if isinstance(n, str): return n.replace("|", "\\|")
    if n.tag in ("style", "svg", "svgref", "math"): return ""
    if n.tag == "span" and n.attrs.get("data-tex"): return f"${_h.unescape(n.attrs['data-tex'])}$"
    if n.tag == "br": return " "
    inner = "".join(_text(k) for k in n.kids)
    if n.tag in ("b", "strong") and "pid" in n.cls: return f"`{inner.strip()}`"
    if n.tag in ("b", "strong") and "t" not in n.cls: return f"**{inner.strip()}**" if inner.strip() else ""
    if n.tag in ("em", "i") and inner.strip() and inner.strip() != "·": return f"*{inner.strip()}*"
    if n.tag == "code": return f"`{inner}`"
    if n.tag == "span" and "dtag" in n.cls: return f" · {inner}"
    return inner

def _clean(s): return re.sub(r"\s+", " ", s).strip()

def _find(n, pred):
    out = []
    def walk(x):
        if isinstance(x, str): return
        if pred(x): out.append(x); return
        for k in x.kids: walk(k)
    walk(n); return out

def _first(n, pred):
    r = _find(n, pred); return r[0] if r else None

def _plain(n):
    if isinstance(n, str): return n
    return "".join(_plain(k) for k in n.kids)

def _table_md(t):
    rows = []
    for tr in _find(t, lambda x: x.tag == "tr"):
        rows.append([_clean(_text(c)) for c in tr.kids if not isinstance(c, str) and c.tag in ("td", "th")])
    if not rows: return []
    if "tl" in t.cls:                                   # a trace: time | event
        return ["| When | What happens |", "|---|---|"] + [f"| {' | '.join(r)} |" for r in rows]
    w = max(len(r) for r in rows)
    rows = [r + [""] * (w - len(r)) for r in rows]
    return [f"| {' | '.join(rows[0])} |", "|" + "---|" * w] + [f"| {' | '.join(r)} |" for r in rows[1:]]

_LANG_MD = {"pseudocode": "text", "pseudo": "text"}
_BLOCK = {"fixb": "The fix", "case": "", "whyb": "", "hedge": "", "techhow": "How it is built", "grade": ""}

def _body_md(n, figdir):
    """Block-level Markdown for one slide's HTML (headings handled by the caller)."""
    out = []
    def walk(x):
        if isinstance(x, str):
            s = _clean(x)
            if s: out.append(s)
            return
        c = x.cls
        if x.tag in ("h1", "style") or c & {"k", "who", "pz", "lbl", "ribbon", "sub"}: return
        if x.tag == "table": out.extend([""] + _table_md(x) + [""]); return
        if x.tag == "pre":
            lang = _LANG_MD.get(x.attrs.get("data-lang", ""), x.attrs.get("data-lang", ""))
            lines = [_plain(k) for k in x.kids if not isinstance(k, str) and "ln" in k.cls] or _plain(x).split("\n")
            out.extend(["", f"```{lang}"] + [l.rstrip() for l in lines] + ["```", ""]); return
        if "fx" in c and x.tag == "div":
            n_ = _first(x, lambda y: "fxn" in y.cls); m_ = _first(x, lambda y: "fxm" in y.cls); w_ = _first(x, lambda y: "fxw" in y.cls)
            src = _h.unescape(m_.attrs.get("data-tex", "")) if m_ else ""
            out.extend(["", "$$", src + (r" \\quad " + _clean(_plain(n_)) if n_ else ""), "$$",
                        f"*{_clean(_text(w_))}*" if w_ else "", ""]); return
        if "fxone" in c:
            out.extend(["", "$$", _h.unescape(x.attrs.get("data-tex", "")), "$$", ""]); return
        if x.tag == "figure":
            ref = _first(x, lambda y: y.tag == "svgref"); cap = _first(x, lambda y: y.tag == "figcaption")
            name = ref.attrs["name"] if ref else x.attrs.get("data-f", "")
            alt = _clean(_text(cap)) if cap else name
            out.extend(["", f"![{alt}]({figdir}{name}.svg)", ""]); return
        if "cd" in c:
            h3 = _first(x, lambda y: y.tag == "h3"); p_ = _first(x, lambda y: y.tag == "p")
            out.append(f"- **{_clean(_text(h3)) if h3 else ''}.** {_clean(_text(p_)) if p_ else ''}"); return
        if "tile" in c:
            b = _first(x, lambda y: y.tag == "b"); sp = _first(x, lambda y: y.tag == "span")
            out.append(f"- **{_clean(_text(b)) if b else ''}** — {_clean(_text(sp)) if sp else ''}"); return
        if "prop" in c:
            l = _first(x, lambda y: "lbl" in y.cls); p_ = _first(x, lambda y: y.tag == "p")
            out.append(f"- **{_clean(_plain(l)) if l else ''}.** {_clean(_text(p_)) if p_ else ''}"); return
        if c & {"pro", "con", "pit"}:
            lab = {"pro": "Pro", "con": "Con", "pit": "Pitfall"}[next(iter(c & {"pro", "con", "pit"}))]
            out.append(f"- *{lab}:* {_clean(_text(x))}"); return
        if "rejb" in c:
            out.append(f"- **Rejected:** {_clean(_text(x)).replace('Rejected', '', 1).strip()}"); return
        if "eb" in c:
            l = _first(x, lambda y: "lbl" in y.cls); p_ = _first(x, lambda y: y.tag == "p")
            out.append(f"- **{_clean(_plain(l)) if l else ''}.** {_clean(_text(p_)) if p_ else ''}"); return
        if "usedin" in c:
            out.extend(["", f"*Used in:* {_clean(_text(x)).replace('Used in', '', 1).strip()}", ""]); return
        if "apib" in c:
            lang = _LANG_MD.get(x.attrs.get("data-lang", ""), x.attrs.get("data-lang", ""))
            code_lines, tagrows = [], []
            for row in _find(x, lambda y: y.cls & {"apil", "apio"}):
                lines = [_plain(k).rstrip() for k in _find(row, lambda y: "ln" in y.cls)]
                code_lines += lines
                tg = _first(row, lambda y: "apit" in y.cls)
                tags = _clean(" ".join(_clean(_text(k)) for k in (tg.kids if tg else []) if not isinstance(k, str)))
                if "apil" in row.cls:
                    tagrows.append(f"| `{lines[0].strip()}` | {tags} |")
            out.extend(["", f"```{lang}"] + code_lines + ["```", ""])
            if tagrows: out.extend(["| Field | Needed by |", "|---|---|"] + tagrows + [""])
            return
        if "grade" in c:
            t = _first(x, lambda y: "t" in y.cls); body = _clean("".join(_text(k) for k in x.kids if k is not t))
            out.extend(["", "> [!IMPORTANT]", f"> **{_clean(_plain(t)) if t else 'Graded here'}.** {body.strip()}", ""]); return
        if c & set(_BLOCK):
            t = _first(x, lambda y: y.tag == "b" and "t" in y.cls)
            title = _clean(_plain(t)) if t else _BLOCK[next(iter(c & set(_BLOCK)))]
            body = _clean("".join(_text(k) for k in x.kids if k is not t))
            out.append(f"- **{title}.** {body}" if title else f"- {body}"); return
        if "verdict" in c: out.append(f"**{_clean(_text(x))}**"); return
        if "chips" in c: out.append("*" + _clean(_plain(x)).replace("·", " · ") + "*"); return
        if "line" in c and not _find(x, lambda y: y.tag in ("pre", "table")): out.extend(["", _clean(_text(x)), ""]); return
        if "qq" in c: out.append(f"> {_clean(_text(x))}"); return
        if "ans" in c: out.append(f"> *{_clean(_text(x))}*"); return
        if "s" in c and x.tag == "div": out.append(f"> {_clean(_text(x))}"); return
        for k in x.kids: walk(k)
    walk(n)
    md, prev = [], None
    for ln in out:
        if ln == "" and prev == "": continue
        md.append(ln); prev = ln
    return "\n".join(md).strip()

# Spoken forms back to written ones: the inverse of META["say"] (and the course map), plus spelled-out abbreviations.
_SPOKEN_NUM = {"two-oh-two": "202", "four-oh-nine": "409", "four-twenty-nine": "429", "five-oh-three": "503", "four-oh-four": "404"}
def say_to_prose(s):
    """TTS respellings → the written form a reader expects: A-P-I → API, two-oh-two → 202, Kahf-kah → Kafka."""
    for k, slug in PROPS.items():                       # ps("S1") → `[S1-count-once]`
        s = s.replace(ps(k), f"`[{k}-{slug}]`")
    pairs = []
    for item in (META.get("say") or "").split():
        if "=" in item:
            w, sp = item.split("=", 1)
            if "-" in sp: pairs.append((sp, w))          # only TTS respellings (A-P-I, Kahf-kah); plain words stay words
    for sp, w in sorted(pairs, key=lambda p: -len(p[0])):
        s = re.sub(rf"(?<![\w-]){re.escape(sp)}(?![\w-])", w, s)
    for sp, w in _SPOKEN_NUM.items(): s = re.sub(rf"\b{sp}\b", w, s, flags=re.I)
    s = re.sub(r"\b((?:[A-Z]-){1,5}[A-Z])(s?)\b", lambda m: m.group(1).replace("-", "") + m.group(2), s)
    return s

_WHO = {"I": "Interviewer", "Q": "Interviewer", "C": None, "V": "If asked, I'd say", "N": "Coach", "E": "Aside"}
def _transcript_md(lines):
    """Spoken lines as reading text: consecutive lines of one speaker merge; the candidate is prose, the others callouts."""
    groups = []
    for ln in lines:
        m = re.match(r"^([A-Z]): (.*)$", ln, re.S)
        if not m: continue
        who, txt = m.group(1), say_to_prose(m.group(2).strip())
        if who == "V": txt = re.sub(r"^If asked, I'd say:\s*", "", txt)
        txt = txt[:1].upper() + txt[1:]
        if groups and groups[-1][0] == who: groups[-1][1].append(txt)
        else: groups.append((who, [txt]))
    out = []
    for who, txts in groups:
        body = " ".join(txts)
        if who == "C": out.extend(["", body, ""])
        elif who in ("I", "Q"): out.extend(["", f"> **Interviewer:** {body}", ""])
        elif who == "V": out.extend(["", "> [!TIP]", f"> **If asked, I'd say:** {body}", ""])
        elif who == "N": out.extend(["", "> [!IMPORTANT]", f"> **Coach:** {body}", ""])
        else: out.extend(["", f"*{body}*", ""])
    return "\n".join(out).strip()

def _slug(s):
    """GitHub's anchor rule: lower-case, drop punctuation except hyphens, spaces become hyphens."""
    s = re.sub(r"<[^>]+>", "", s).lower()
    return re.sub(r"[^\w\- ]", "", s).replace(" ", "-")

def write_reference_markdown(path, figdir="video/svg/", lab=None):
    """Write the whole reference design from SL. path: the .md file (beside stack.json). figdir: relative to it.
    META["md"] supplies the front matter: title, description, question_id, level, tags (list)."""
    m = META.get("md") or {}
    p = pathlib.Path(path)
    fm = ["---", "layout: reference-solution", f'title: "{m.get("title", META["title"])}"',
          f'description: "{m.get("description", "")}"', f'question_id: {m.get("question_id", "SD-NN")}',
          f'level: "{m.get("level", "Staff L6/L7")}"', "tags: [" + ", ".join(m.get("tags", [])) + "]", "---", ""]
    body = [f"# {m.get('title', META['title'])}", "",
            "<!-- Generated by video/src/gen.py (kit dsl.write_reference_markdown) from the same slides and narration as the "
            "video. Edit video/src/*.py, then re-run gen.py; never edit this file. -->", ""]
    if m.get("lede"): body += [f"> {m['lede']}", ""]
    chapters = [(s["chapter"], s) for s in SL if s["name"].startswith("card ") and s["chapter"]]
    toc = [f"- [{c[0]} · {c[1]}](#{_slug(f'{c[0]} · {c[1]}')})" for c, _ in chapters if "." not in str(c[0])]
    body += ["**Contents**", ""] + toc + ["- [Implementation Lab & Reproducible Workspace](#implementation-lab--reproducible-workspace)", ""]
    for s in SL:
        h = s["html"]
        if s["name"] == "title": continue
        if s["name"].startswith("card "):
            c, t = s["chapter"]
            body += ["", f"{'###' if '.' in str(c) else '##'} {c} · {t}", ""]
            sub = re.search(r'<div class="sub">(.*?)</div>', h, re.S)
            if sub and "." not in str(c): body += [f"*{_clean(_text(_tree(sub.group(1))))}*", ""]
            tr = _transcript_md(s["say"])
            if tr: body += [tr, ""]
            continue
        root = _tree(h)
        cls = set(s["cls"].split())
        h1 = _first(root, lambda x: x.tag == "h1")
        kick = _first(root, lambda x: "k" in x.cls)
        title = _clean(_text(h1).replace(_text(kick) if kick and h1 and kick in h1.kids else "", "", 1)) if h1 else ""
        vt = _first(h1, lambda x: "vtag" in x.cls) if h1 else None
        if vt and title.startswith(_text(vt)):                # the version tag is a separate chip on the slide: keep it readable
            tag, rest = _text(vt).strip(), _clean(title[len(_text(vt)):])
            title = rest if rest.startswith(tag) else f"{tag} · {rest}"
        if cls & {"qs", "say"} or ("th" in cls and not h1):
            body += [_transcript_md(s["say"]), ""]          # the question or the key line is the spoken line itself
            continue
        if title: body += [f"#### {title}", ""]
        if kick: body += [f"<sub>{_clean(_plain(kick))}</sub>", ""]
        md = _body_md(root, figdir)
        if md: body += [md, ""]
        tr = _transcript_md(s["say"])
        if tr: body += [tr, ""]
    lab = lab or {}
    body += ["", "## Implementation Lab & Reproducible Workspace", "",
             "Everything in this design is reproducible from files in this folder:", "",
             "| File | What it is |", "|---|---|",
             "| [`workspace.dsl`](workspace.dsl) | the one C4 workspace (`c4-diagrams`) behind every C4 picture (context, containers, components) |",
             "| [`views.json`](views.json) | every version (V1 … Vn), flow, challenge break/fix zoom and the recap, derived from that workspace |",
             "| [`stack.json`](stack.json) | each container's technology, how it is built, the rivals rejected and why |",
             "| [`video/src/`](video/src/) | the slides and narration this document and the video are both generated from |", ""]
    if lab.get("note"): body += [lab["note"], ""]
    body += ["Rebuild: `python3 .claude/skills/reference-solution/scripts/ref_solution.py all " + m.get("question_id", "SD-NN") + "` "
             "(stages: diagrams · deck · markdown · video · publish · clean).", ""]
    text = "\n".join(fm + body)
    text = re.sub(r"\n{3,}", "\n\n", text).rstrip() + "\n"
    p.write_text(text, encoding="utf-8")
    return p


# ══ 2026-12-01 (issue #18): derivation first — estimates as forcing functions, contracts derived field by field,
#    runner-ups deep-dived before the pick, and the gates that keep a derivation honest ═══════════════════════════════════
# A solution opts in with META["format"] = "derivation-first" (and "Format: derivation-first" in OUTLINE.md); older solutions
# keep rendering as they are. Registries below are filled while the chapter files run and checked by lint_derivation() in write().
ANCHORS = {}      # id -> index of the slide that defines it: "ch3", "C1" (challenge 1), "V2" (a version), "R1" (a runner-up)
ESTIMATES = {}    # ref -> dict(at=slide index, kind=…, title=…)
USED_IN = []      # (estimate ref, slide index, [anchor ids])
CRUX = []         # dict(n, race, at): challenges opened with crux=True
MECH = []         # dict(chapter, at): every mech_slide
RUNNERS = []      # dict(n, id, view, number_ref, at)
FRS, CONSUMERS = {}, {}
API_FIELDS = {}   # (endpoint, field) -> source line of the slide that introduced it
APIS = []         # slide index of every api_build
MAX_ESTIMATES, MAX_RUNNERS_PER_CHALLENGE, MAX_RUNNERS = 7, 2, 4
DERIVED = {}      # ref -> slide index of its derive() formula slide (spec 3.1: the 1–2 deciding numbers)
DECIDING = []     # refs of estimate(..., deciding=True)
BRIEF = []        # slide index of every brief() table (spec 3.1: the other numbers, one row each)
SPECS = []        # dict(at, chapter, notation): formal contract slides (spec 3.1, GUIDELINES §3.4)
CHALLENGES = []   # challenge numbers opened with challenge()
MAX_DECIDING, MIN_CHALLENGES, MAX_CHALLENGES, MAX_BRIEF_ROWS = 2, 3, 4, 6


def spec_at_least(major, minor=0):
    """True when the solution declares META["spec_version"] >= major.minor (the gates of a newer spec apply only to
    solutions authored or re-cut to it, so older solutions keep building until /reference-solution SD-NN upgrades them)."""
    v = [int(x) for x in re.findall(r"\d+", str(META.get("spec_version") or ""))[:2]]
    return bool(v) and (v + [0])[:2] >= [major, minor]


def derivation_first():
    """META["spec_version"] >= "3.0" implies META["format"] = "derivation-first" (issue #21), so a solution declares one
    of the two; the older key alone keeps working."""
    v = re.findall(r"\d+", str(META.get("spec_version") or ""))
    if v and (int(v[0]), int((v + ["0"])[1])) >= (3, 0):
        META.setdefault("format", "derivation-first")
    return META.get("format") == "derivation-first"


def anchor(id_):
    """Name the slide that comes next (or the one just made) so an estimate's used_in can point at it."""
    ANCHORS.setdefault(id_, len(SL))


def frs(**kw):
    """frs(FR1="Report", FR2="Match", …): the functional requirements an API field may be tagged with."""
    FRS.update(kw)


def consumers(**kw):
    """consumers(analytics="trip lifecycle and analytics", …): downstream consumers an API field may be tagged with."""
    CONSUMERS.update(kw)


def _anchor_label(a):
    m = re.fullmatch(r"C(\d+)", a)
    if m: return f"Challenge {m.group(1)}"
    m = re.fullmatch(r"ch(\d+)", a)
    if m: return f"Chapter {m.group(1)}"
    return a


def estimate(kicker, title, calc, threshold, naive, forces, used_in, say, ref=None, kind=None, chip=None, deciding=False):
    """One major number told as a causal chain (GUIDELINES §3.3), four blocks revealed one per [+], then the line that says
    where the number is used later: 1 calculation from the scale line · 2 the threshold it is compared with (named and
    labelled) · 3 the naive design and exactly how it breaks at this number · 4 the constraint it forces.
    A number that does not cross its threshold says so in block 3 and gives the consequence (that is a decision too).
    used_in: anchor ids defined LATER in the deck ("V1", "C4", "ch5", "R2"); ref: the id a runner-up's number_ref cites;
    kind: "contention" or "budget" for the two estimates the derivation-first format requires.
    deciding=True (spec 3.1): one of the 1–2 numbers that decide the design; derive(ref=…) must have shown its arithmetic
    as formulas on the slide just before, so calc here is the boxed result in one line."""
    if deciding:
        if not ref or ref not in DERIVED:
            raise SystemExit(f"{_where()}: deciding estimate {title!r}: call derive(..., ref={ref!r}) first, so the arithmetic "
                             "is shown as formulas before the causal chain (GUIDELINES §3.3)")
        DECIDING.append(ref)
    beats = dict(calculation=calc, threshold=threshold, naive=naive, forces=forces)
    empty = [k for k, v in beats.items() if not re.sub(r"<[^>]+>", "", v or "").strip()]
    if empty or not used_in:
        raise SystemExit(f"{_where()}: estimate {title!r}: empty beat(s) {empty + ([] if used_in else ['used_in'])}; "
                         "every major number needs its calculation, threshold, naive break, what it forces and where it is used")
    lab = [("calc", "1 · Calculation", calc), ("thr", "2 · Threshold", threshold), ("naive", "3 · The naive design", naive),
           ("forces", "4 · Forces", forces)]
    blocks = "".join(f'<div class="eb {c}"><div class="lbl">{t}</div><p>{x}</p></div>' for c, t, x in lab)
    used = " · ".join(_anchor_label(a) for a in used_in)
    S(plain(kicker, title, (chip or "") + f'<div class="est">{blocks}</div><div class="usedin"><b class="t">Used in</b>{used}</div>'),
      say, cls="estim", name=f"estimate {ref or title}")
    at = len(SL) - 1
    if ref:
        if ref in ESTIMATES: raise SystemExit(f"{_where()}: estimate ref {ref!r} declared twice")
        ESTIMATES[ref] = dict(at=at, kind=kind, title=title)
    elif kind:
        ESTIMATES[f"_{at}"] = dict(at=at, kind=kind, title=title)
    USED_IN.append((ref or title, at, list(used_in), SL[-1]["src"]))


_API_COLS = 44
def _tag_html(t):
    if t in PROPS: return pid(t)
    if t in FRS: return f'<b class="ftag">{t}</b>'
    if t in CONSUMERS: return f'<b class="ftag cons">{t}</b>'
    if t == "NEW": return '<b class="ftag new">NEW</b>'
    return None


def _field_names(text):
    names = re.findall(r'"([A-Za-z_][\w]*)"\s*:', text) + re.findall(r"^\s*([A-Z][\w-]+):", text, flags=re.M)
    names += re.findall(r"(?:^|\s)(\d{3}) [A-Z]", text) + re.findall(r"^\s*(?:GET|POST|PUT|PATCH|DELETE|rpc|message)\s+(\S+)", text, flags=re.M)
    names += re.findall(r"^\s*(?:repeated\s+)?\w+\s+(\w+)\s*=\s*\d+", text, flags=re.M)        # protobuf: type name = n;
    return names


def api_build(kicker, title, endpoint, lines, say, lang="http", delta=False, extra="", label=None):
    """A wire contract built up field by field (GUIDELINES §3.4). lines: [(text, tags)] — each a group of one or a few
    lines revealed together, tagged with what needs it: an FR (frs()), a property ("S1"), or a consumer (consumers()).
    (text, tags, "old") draws a line that is already known, shown at once (the base of a challenge's API delta).
    delta=True marks every revealed group NEW (a field that a challenge's mechanism introduced).
    An untagged revealed group, an unknown tag, and a field already introduced for this endpoint all fail gen.py:
    a field nothing needs is cut aloud instead of drawn."""
    rows, n_lines, here = [], 0, set()
    for item in lines:
        text, tags = item[0], tuple(item[1] or ())
        old = len(item) > 2 and item[2] == "old"
        src = text.strip("\n").split("\n"); n_lines += len(src)
        long = [l for l in src if len(l) > _API_COLS]
        if long:
            raise SystemExit(f"{_where()}: api_build {endpoint!r}: line longer than {_API_COLS} characters (the tag column "
                             f"needs the rest): {long[0]!r}")
        if not old and not tags:
            raise SystemExit(f"{_where()}: api_build {endpoint!r}: untagged field {src[0].strip()!r}. Tag it with the FR, "
                             "property or consumer that needs it, or cut it and say so aloud")
        bad = [t for t in tags if _tag_html(t) is None]
        if bad:
            raise SystemExit(f"{_where()}: api_build {endpoint!r}: unknown tag(s) {bad}: declare FRs with dsl.frs(), "
                             "consumers with dsl.consumers(), properties with dsl.props()")
        if not old:
            for f in _field_names(text):
                k = (endpoint, f)
                if k in API_FIELDS:
                    raise SystemExit(f"{_where()}: api_build {endpoint!r}: field {f!r} was already introduced at {API_FIELDS[k]}; "
                                     "show it as an old line (third element \"old\") instead of narrating it as new")
                here.add(k)
        h = _pseudo_hl(text.strip("\n")) if lang == "pseudo" else _node("hl.js", "hl.json", f"{_LANGS[lang]}|{text.strip(chr(10))}",
                                                                         [text.strip("\n"), _LANGS[lang]])
        code_html = "".join(f'<span class="ln">{l or " "}</span>' for l in _split_lines(h))
        chips_ = "".join(_tag_html(t) for t in (tags + (("NEW",) if delta and not old else ())))
        cls = "apio" if old else "apil" + (" new" if delta else "")
        rows.append(f'<div class="{cls}"><div class="apic">{code_html}</div><div class="apit">{chips_}</div></div>')
    API_FIELDS.update({k: _where() for k in here})
    if n_lines > CODE_LINES:
        raise SystemExit(f"{_where()}: api_build {endpoint!r}: {n_lines} lines (max {CODE_LINES}): split the contract over two slides")
    S(plain(kicker, title, f'<div class="apib" data-lang="{label or lang}" data-ep="{e(endpoint)}">' + "".join(rows) + "</div>" + extra),
      say, cls="apibuild", name=f"api {endpoint}")
    APIS.append(len(SL) - 1)


def derive(kicker, title, givens, steps, say, ref):
    """A deciding number worked out on screen (spec 3.1, GUIDELINES §3.3): the givens, each traced to the scale line, then a
    short chain of LaTeX equations, numbered, the last one boxed as the result. One reveal unit per given row and per
    equation. The causal chain follows on the next slide: estimate(..., ref=ref, deciding=True).
    givens: [(symbol_tex, value, from)] — e.g. (r"N_{obj}", "5 × 10⁶ objects", "scale line: the largest workspace")
    steps:  [(tex, note)] — note says what the line means in words ("a member's working set"); the last is the result."""
    if not 2 <= len(steps) <= 5:
        raise SystemExit(f"{_where()}: derive {ref!r}: {len(steps)} equations; show 2–5 (split a longer chain into two numbers)")
    if len(givens) > 4:
        raise SystemExit(f"{_where()}: derive {ref!r}: {len(givens)} givens; at most 4 fit above the equations")
    rows = [[f'<span class="fxg" data-tex="{_h.escape(s)}">{tex_inline(s)}</span>', v, f] for s, v, f in givens]
    eqs = "".join(f'<div class="fx{" res" if i == len(steps) else ""}"><span class="fxn">({i})</span>'
                  f'<span class="fxm" data-tex="{_h.escape(src)}">{_tex_ml(src)}</span><span class="fxw">{note}</span></div>'
                  for i, (src, note) in enumerate(steps, 1))
    S(plain(kicker, title, table(["Given", "Value", "From"], rows, "bt xs fxgiv") + f'<div class="deriv">{eqs}</div>'),
      say, cls="derive", name=f"derive {ref}")
    if ref in DERIVED: raise SystemExit(f"{_where()}: derive ref {ref!r} declared twice")
    DERIVED[ref] = len(SL) - 1


def _tex_ml(src, display=True):
    m = _node("tex.js", "tex.json", f"{1 if display else 0}|{src}", [src, display])
    return m.replace(' display="block"', "")


def tex_inline(src):
    """An inline formula (a symbol in a table cell) as MathML."""
    return _tex_ml(src, display=False)


def brief(kicker, title, rows, say):
    """The other numbers, one row each (spec 3.1, GUIDELINES §3.3): after the 1–2 deciding numbers, every other number a
    candidate would mention gets one line — the number, its arithmetic from the scale line, what it decides, and where.
    It is also the chapter's closing summary. rows: dict(number, calc, decides, used_in=[anchor ids], ref=None, kind=None);
    kind "budget" or "contention" satisfies the format's two mandatory estimates here; ref lets a runner-up cite the row."""
    if len(rows) > MAX_BRIEF_ROWS:
        raise SystemExit(f"{_where()}: brief: {len(rows)} rows; at most {MAX_BRIEF_ROWS} (a number nobody uses is cut)")
    trs = []
    for r in rows:
        if not r.get("used_in"):
            raise SystemExit(f"{_where()}: brief row {r.get('number')!r}: used_in names where the number decides something")
        trs.append([f"<b>{r['number']}</b>", r["calc"], r["decides"], " · ".join(_anchor_label(a) for a in r["used_in"])])
    S(plain(kicker, title, table(["Number", "Arithmetic", "What it decides", "Used in"], trs, "bt xs mx")), say,
      cls="brief", name="numbers brief")
    at = len(SL) - 1
    BRIEF.append(at)
    for r in rows:
        key = r.get("ref") or f"_{at}_{r['number']}"
        if r.get("ref") and r["ref"] in ESTIMATES: raise SystemExit(f"{_where()}: estimate ref {r['ref']!r} declared twice")
        ESTIMATES[key] = dict(at=at, kind=r.get("kind"), title=re.sub(r"<[^>]+>", "", r["number"]))
        USED_IN.append((r.get("ref") or r["number"], at, list(r["used_in"]), SL[-1]["src"]))


def spec(kicker, title, src, say, notation, lang="yaml", hl=(), reveal=True):
    """A contract in a standard notation (spec 3.1, GUIDELINES §3.4): after the field-by-field derivation, chapter 3.1 states
    the interface the way a team would write it down — OpenAPI 3.1 for HTTP, AsyncAPI 3.0 for a socket or event protocol,
    protobuf for gRPC — 12 lines × 56 characters per slide (split a spec over several), revealed line by line by default.
    Pair it with wire() slides: a request and its response, as they cross the wire."""
    S(plain(kicker, title, f'<p class="chips">{notation}</p>' + code(src, lang, hl=hl, reveal=reveal)), say, cls="spec",
      name=f"spec {title}")
    SPECS.append(dict(at=len(SL) - 1, chapter=SL[-1]["chapter"], notation=notation))


def runner_up(n, ru, say):
    """Deep-dive one of the 1–2 closest runner-ups of challenge n BEFORE the pick's mechanism (GUIDELINES §4.2), in four
    slides: its C4 view marked RUNNER-UP (views.json "runner_up"), how it works step by step, where and why it breaks
    (tied to a chapter-2 number, ru["number_ref"]), and what the winner keeps from it and adds.
    ru: stack.Stack.runner(n, id) — id, name, view, how [(step, text)], breaks [(when, text)], breaks_at, number_ref,
    winner_keeps, winner_adds. say: dict(view=[…], how=[…], breaks=[…], keeps=[…]), narration with reveal markers."""
    rid = ru["id"]
    if ru.get("number_ref") not in ESTIMATES:
        raise SystemExit(f"{_where()}: runner-up {rid} cites number_ref {ru.get('number_ref')!r}, which no chapter-2 estimate "
                         f"declares (estimate(..., ref=…)); known: {sorted(k for k in ESTIMATES if not k.startswith('_'))}")
    svg = pathlib.Path(META["svg"] or ".") / f"{ru['view']}.steps.json"
    if not svg.exists():
        raise SystemExit(f"{_where()}: runner-up {rid}: view {ru['view']!r} is not rendered (add it to views.json with "
                         "\"runner_up\": [...] and run the diagrams stage)")
    mine = [r for r in RUNNERS if r["n"] == n]
    if len(mine) >= MAX_RUNNERS_PER_CHALLENGE or len(RUNNERS) >= MAX_RUNNERS:
        raise SystemExit(f"{_where()}: runner-up {rid}: at most {MAX_RUNNERS_PER_CHALLENGE} per challenge and {MAX_RUNNERS} per "
                         "solution; a rival that fails on one obvious axis stays one row of the options matrix")
    if derivation_first() and not (ru.get("how_seq") and ru.get("breaks_seq")):
        raise SystemExit(f"{_where()}: runner-up {rid}: 'how it works' and 'where it breaks' are exchanges between participants, "
                         "so they are sequence diagrams: draw them with seqsvg in diagrams.py and name them in stack.json as "
                         "how_seq and breaks_seq (GUIDELINES §4.2, §7.2)")
    anchor(rid)
    head = f"Challenge {n} · runner-up {rid}"
    stage(head, f"{rid} · {ru['name']}", ru["view"], say["view"], name=f"runner-up {rid} view",
          cap=f"Runner-up {rid}: {ru['name']}")
    RUNNERS.append(dict(n=n, id=rid, view=ru["view"], number_ref=ru["number_ref"], at=len(SL) - 1))
    num = ESTIMATES[ru["number_ref"]]["title"]
    if ru.get("how_seq"):
        stage(f"{head} · how it works", ru.get("how_title", "How it works, step by step"), ru["how_seq"], say["how"],
              name=f"runner-up {rid} how", cap=f"Runner-up {rid}, how it works: {ru['name']}")
    else:
        S(trace(f"{head} · how it works", ru.get("how_title", "How it works, step by step"), ru["how"], red=False,
                why_table="older shape"), say["how"], name=f"runner-up {rid} how")
    if ru.get("breaks_seq"):
        stage(f"{head} · where it breaks", ru["breaks_at"], ru["breaks_seq"], say["breaks"], q=True, red=True,
              name=f"runner-up {rid} breaks", cap=f"Runner-up {rid} breaks: {ru.get('number_text') or num} (chapter 2)")
    else:
        S(trace(f"{head} · where it breaks", ru["breaks_at"], ru["breaks"], why_table="older shape",
                hedge=("The number", f"{ru.get('number_text') or num} (chapter 2)")), say["breaks"], name=f"runner-up {rid} breaks")
    S(plain(f"{head} · what the winner keeps", ru.get("keeps_title", "What the pick keeps from it, and what it adds"),
            cards(("grn", "Keeps", ru["winner_keeps"]), ("amb", "Adds", ru["winner_adds"]))), say["keeps"],
      name=f"runner-up {rid} keeps")


def _major(ch):
    if not ch: return None, None
    a, _, b = str(ch[0]).partition(".")
    return int(a), (int(b) if b else None)


def lint_derivation(svgdir):
    """The derivation-first gates (issue #18). Always: an estimate's used_in must name an anchor defined later; a staged
    ERD figure may not appear before its stage, and no column may be introduced twice. With META["format"] =
    "derivation-first": ≥ 5 major estimates (≤ 7), a latency-budget estimate, a contention estimate when the crux is a race,
    ≥ 1 api_build, a crux challenge with ≥ 1 runner-up shown before its mechanism."""
    bad = []
    for ref, at, ids, src in USED_IN:
        for a in ids:
            if a not in ANCHORS: bad.append(f"{src}: estimate {ref!r} is used in {a!r}, which no slide defines")
            elif ANCHORS[a] <= at: bad.append(f"{src}: estimate {ref!r} is used in {a!r}, which comes before it")
    intro = {}
    for i, s_ in enumerate(SL):
        for f in _FIG.findall(s_["html"]):
            m = svgdir / f"{f}.meta.json"
            if not m.exists(): continue
            meta = json.loads(m.read_text())
            st = meta.get("stage")
            if st:
                maj, mnr = _major(s_["chapter"])
                c = re.fullmatch(r"C(\d+)", st)
                d = re.match(r"(\d+)", st)
                early = (c and maj is not None and maj < 5 and not (maj == 4 and (mnr or 0) >= int(c.group(1)))) or \
                        (d and maj is not None and maj < int(d.group(1)))
                if early:
                    bad.append(f"{s_['src']}: figure {f!r} draws stage {st!r} in chapter {s_['chapter'][0]}: a column appears "
                               "before the problem that needs it (move the slide, or give the column a later since=)")
            for k in meta.get("introduces", []):
                if k in intro and intro[k] != f:
                    bad.append(f"{s_['src']}: figure {f!r} introduces {k} again (first in {intro[k]!r}): show it as already drawn")
                intro.setdefault(k, f)
    if derivation_first() and spec_at_least(3, 1):
        # spec 3.1 (2026-12-21): 1–2 deciding numbers derived as formulas, every other number one row of brief();
        # 3–4 challenges on a V1 that already carries what the deciding numbers force; a formal contract in chapter 3.
        if not 1 <= len(DECIDING) <= MAX_DECIDING:
            bad.append(f"spec 3.1: {len(DECIDING)} deciding numbers; chapter 2 derives 1–{MAX_DECIDING} with derive() + "
                       "estimate(..., deciding=True) and puts the rest in one brief() table (GUIDELINES §3.3)")
        full = [r for r, at, *_ in USED_IN if r not in DECIDING and not any(at == b for b in BRIEF)]
        if len(full) > 1:
            bad.append(f"spec 3.1: {len(full)} non-deciding estimate() slides ({full[:3]}); give them one brief() row each "
                       "(at most one extra full chain, for a contention number the crux needs)")
        if not BRIEF: bad.append("spec 3.1: no brief() table of the other numbers (it is also chapter 2's summary)")
        if not any(str((s["chapter"] or ["?"])[0]).startswith("3") for s in SPECS):
            bad.append("spec 3.1: chapter 3.1 has no contract in a standard notation (spec(): OpenAPI, AsyncAPI or protobuf)")
        if not MIN_CHALLENGES <= len(CHALLENGES) <= MAX_CHALLENGES:
            bad.append(f"spec 3.1: {len(CHALLENGES)} challenges; use {MIN_CHALLENGES}–{MAX_CHALLENGES} and move what the "
                       "deciding numbers already force into V1 (GUIDELINES §5)")
    elif derivation_first():
        n_est = len(USED_IN)
        if n_est < 5: bad.append(f"derivation-first: {n_est} major estimates; chapter 2 needs at least 5 (GUIDELINES §3.3)")
        if n_est > MAX_ESTIMATES: bad.append(f"derivation-first: {n_est} major estimates; at most {MAX_ESTIMATES}, the rest go in the summary table")
    if derivation_first():
        kinds = {v["kind"] for v in ESTIMATES.values()}
        if "budget" not in kinds: bad.append("derivation-first: no derived latency budget (estimate(..., kind=\"budget\"))")
        if any(c["race"] for c in CRUX) and "contention" not in kinds:
            bad.append("derivation-first: the crux is a race but no contention estimate (estimate(..., kind=\"contention\"))")
        if not APIS: bad.append("derivation-first: no contract is derived field by field (api_build)")
        for where, why in TRACES:
            if not why:
                bad.append(f"{where}: a trace table; a step-by-step exchange between participants is a sequence diagram "
                           "(seqsvg in diagrams.py, shown with stage()). Keep the table only with trace(..., why_table=\"…\") "
                           "when nothing is exchanged (pure geometry, a wall-clock of one actor) (GUIDELINES §7.2)")
        if not CRUX: bad.append("derivation-first: no challenge is marked crux=True")
        for c in CRUX:
            rs = [r for r in RUNNERS if r["n"] == c["n"]]
            if not rs:
                bad.append(f"derivation-first: crux challenge {c['n']} has no runner-up deep dive (runner_up())"); continue
            mech = [m["at"] for m in MECH if _major(m["chapter"]) == (4, c["n"])]
            if mech and min(r["at"] for r in rs) > min(mech):
                bad.append(f"derivation-first: in challenge {c['n']} the mechanism is shown before the runner-ups; the order is "
                           "options → runner-ups → the pick's mechanism, so the pick is earned")
    if bad:
        raise SystemExit("derivation gates failed:\n  " + "\n  ".join(bad[:20]))
