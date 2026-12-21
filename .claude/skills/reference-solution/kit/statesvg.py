#!/usr/bin/env python3
"""State machines (lifecycles) as SVG in the Google theme, with a build-up reveal plan — the PlantUML-free replacement
for `pumlsvg kind="state"` (issue #5).

    from statesvg import States
    m = States(1600, 520)
    m.state("open", 60, 200, "Open", "accepting late events")
    m.state("closed", 620, 200, "Closed v1", "invoiced", kind="final")
    m.state("dirty", 1180, 200, "Dirty", "re-run pending", kind="warn")
    m.start("open")
    m.go("open", "closed", "H + 48 h: snapshot pinned")
    m.go("closed", "dirty", "invalidation for hour H")
    m.go("dirty", "closed", "re-run as v + 1", bend=-160)
    m.save("svg/state-hour.svg")         # + state-hour.steps.json (one state or transition per step) + .meta.json

Kinds: "state" (blue), "final" (green), "warn" (amber), "bad" (red). Transitions are straight or bent (bend = the
control point's offset from the midpoint, in px, perpendicular to the line); go(a, a, …) draws a self-loop above the state
(loop="below" puts it under). Labels sit on a white plate.

A lifecycle that grows (2026-12-21, GUIDELINES §3.5): declare the stages once, like a staged ERD, and give every later state
or transition its stage. Chapter 3 draws the first stage; each challenge that adds to it shows a delta (old parts drawn at
once, the new ones marked NEW and revealed one by one); the recap shows the whole machine once.

    m = States(1640, 640, stages=("3", "V1", "C1", "C2"))
    m.state("abs", …); m.state("evi", …, kind="bad", since="C1")
    m.go("syn", "evi", "evict(scope)", since="C1")
    m.save("svg/state-copy-3.svg", upto="3")                  # chapter 3: built step by step
    m.save("svg/state-copy-c1.svg", upto="C1", reveal="new")  # challenge 1: the delta
    m.save("svg/state-copy.svg", reveal="none")               # the recap: the final lifecycle, whole

The sidecar meta carries {"canon": "state:<name>", "full", "stage", "stages"}: the deck refuses a lifecycle whose last stage
never reaches the recap (dsl.lint_lifecycles).
"""
import html, json, math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from gtheme import FONT, INK, MUTED  # noqa: E402

KIND = {  # fill, stroke, text
    "state": ("#e8f0fe", "#1967d2", "#202124"),
    "final": ("#e6f4ea", "#188038", "#202124"),
    "warn": ("#fef7e0", "#b06000", "#202124"),
    "bad": ("#fce8e6", "#c5221f", "#202124"),
}


def esc(s): return html.escape(str(s))


NEW_STROKE, NEW_FILL, NEW_INK = "#f9ab00", "#fef7e0", "#b06000"


class States:
    def __init__(self, w=1600, h=520, box=(380, 140), size=30, stages=None, name=None):
        self.w, self.h, (self.bw, self.bh), self.size = w, h, box, size
        self.states, self.edges, self.order, self.initial = {}, [], [], None
        self.stages, self.since, self.name = list(stages or ("base",)), {}, name

    def _stage(self, since):
        st = since or self.stages[0]
        if st not in self.stages:
            raise SystemExit(f"statesvg: stage {st!r} is not one of {self.stages}")
        return st

    def state(self, sid, x, y, title, sub="", kind="state", since=None):
        self.states[sid] = (x, y, title, sub, kind)
        self.since[("s", sid)] = self._stage(since)
        self.order.append(("s", sid))

    def start(self, sid):
        self.initial = sid

    def go(self, a, b, label="", bend=0, since=None, loop="above"):
        st = self._stage(since)
        for x in (a, b):
            if self.stages.index(self.since[("s", x)]) > self.stages.index(st):
                raise SystemExit(f"statesvg: transition {a}->{b} ({st}) uses state {x!r}, which arrives later")
        self.edges.append((a, b, label, bend, loop))
        self.since[("t", len(self.edges) - 1)] = st
        self.order.append(("t", len(self.edges) - 1))

    def _anchor(self, sid, toward):
        x, y, *_ = self.states[sid]
        cx, cy = x + self.bw / 2, y + self.bh / 2
        dx, dy = toward[0] - cx, toward[1] - cy
        if dx == 0 and dy == 0:
            return cx, cy
        sx = (self.bw / 2) / abs(dx) if dx else 1e9
        sy = (self.bh / 2) / abs(dy) if dy else 1e9
        s = min(sx, sy)
        return cx + dx * s, cy + dy * s

    def _centre(self, sid):
        x, y, *_ = self.states[sid]
        return x + self.bw / 2, y + self.bh / 2

    def _label(self, lx, ly, label, new):
        lw = len(label) * self.size * 0.5 + 24
        fill, ink = (NEW_FILL, NEW_INK) if new else ("#ffffff", INK)
        return (f'<rect x="{lx - lw / 2:.1f}" y="{ly - 40:.1f}" width="{lw:.1f}" height="38" rx="6" fill="{fill}"/>'
                f'<text x="{lx:.1f}" y="{ly - 12:.1f}" text-anchor="middle" font-family="{FONT}" font-size="{self.size * 0.8:.0f}" '
                f'font-weight="600" fill="{ink}">{esc(label)}</text>')

    def save(self, path, upto=None, reveal="all"):
        """upto: the last stage drawn (default: the last). reveal: "all" (one state or transition per step), "new" (a delta:
        this stage's states and transitions marked NEW and revealed, the rest drawn at once), "none" (shown whole)."""
        p = pathlib.Path(path)
        if upto is not None and upto not in self.stages:
            raise SystemExit(f"statesvg {p.name}: unknown stage {upto!r} (stages {self.stages})")
        ui = len(self.stages) - 1 if upto is None else self.stages.index(upto)
        vis = lambda k: self.stages.index(self.since[k]) <= ui
        isnew = lambda k: reveal == "new" and self.stages.index(self.since[k]) == ui
        if reveal == "new" and not any(isnew(k) for k in self.since):
            raise SystemExit(f"statesvg delta {p.name}: stage {self.stages[ui]!r} adds no state or transition")
        out = [f'<defs><marker id="st-ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto">'
               f'<path d="M0,1 L10,5 L0,9 z" fill="{INK}"/></marker>'
               f'<marker id="st-arn" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto">'
               f'<path d="M0,1 L10,5 L0,9 z" fill="{NEW_INK}"/></marker></defs>']
        if self.initial:
            x, y, *_ = self.states[self.initial]
            out.append(f'<g data-k="init"><circle cx="{x - 50}" cy="{y + self.bh / 2}" r="14" fill="{INK}"/>'
                       f'<line x1="{x - 36}" y1="{y + self.bh / 2}" x2="{x - 4}" y2="{y + self.bh / 2}" stroke="{INK}" '
                       f'stroke-width="3" marker-end="url(#st-ar)"/></g>')
        for sid, (x, y, title, sub, kind) in self.states.items():
            if not vis(("s", sid)): continue
            fill, stroke, fg = KIND[kind]
            new = isnew(("s", sid))
            g = [f'<rect x="{x}" y="{y}" width="{self.bw}" height="{self.bh}" rx="{self.bh / 2.6:.0f}" fill="{fill}" '
                 f'stroke="{NEW_STROKE if new else stroke}" stroke-width="{5 if new else 3}"/>',
                 f'<text x="{x + self.bw / 2}" y="{y + self.bh / 2 - (6 if sub else -10)}" text-anchor="middle" font-family="{FONT}" '
                 f'font-size="{self.size}" font-weight="800" fill="{fg}">{esc(title)}</text>']
            if sub:
                g.append(f'<text x="{x + self.bw / 2}" y="{y + self.bh / 2 + 34}" text-anchor="middle" font-family="{FONT}" '
                         f'font-size="{self.size * 0.8:.0f}" fill="{MUTED}">{esc(sub)}</text>')
            if new:
                g.append(f'<rect x="{x + self.bw - 74}" y="{y - 16}" width="70" height="30" rx="15" fill="{NEW_STROKE}"/>'
                         f'<text x="{x + self.bw - 39}" y="{y + 6}" text-anchor="middle" font-family="{FONT}" font-size="19" '
                         f'font-weight="800" fill="#202124">NEW</text>')
            out.append(f'<g data-k="s:{sid}">' + "".join(g) + "</g>")
        for i, (a, b, label, bend, loop) in enumerate(self.edges):
            if not vis(("t", i)): continue
            new = isnew(("t", i))
            col, mk, wd = (NEW_INK, "st-arn", 4) if new else (INK, "st-ar", 3)
            if a == b:                                   # a self-loop: an arc above (or below) the state
                x, y, *_ = self.states[a]
                cx = x + self.bw / 2
                if loop == "below":
                    y0, y1 = y + self.bh, y + self.bh + 90
                else:
                    y0, y1 = y, y - 90
                d = f"M{cx - 60:.1f},{y0:.1f} C{cx - 90:.1f},{y1:.1f} {cx + 90:.1f},{y1:.1f} {cx + 60:.1f},{y0:.1f}"
                g = f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{wd}" marker-end="url(#{mk})"/>'
                ly = y1 + (30 if loop == "below" else 18)
                if label: g += self._label(cx, ly + (40 if loop == "below" else 0), label, new)
                out.append(f'<g data-k="t:{i}">{g}</g>')
                continue
            ca, cb = self._centre(a), self._centre(b)
            mx, my = (ca[0] + cb[0]) / 2, (ca[1] + cb[1]) / 2
            nx, ny = -(cb[1] - ca[1]), cb[0] - ca[0]
            n = math.hypot(nx, ny) or 1
            ctrl = (mx + nx / n * bend, my + ny / n * bend)
            pa, pb = self._anchor(a, ctrl if bend else cb), self._anchor(b, ctrl if bend else ca)
            d = f"M{pa[0]:.1f},{pa[1]:.1f} Q{ctrl[0]:.1f},{ctrl[1]:.1f} {pb[0]:.1f},{pb[1]:.1f}" if bend else \
                f"M{pa[0]:.1f},{pa[1]:.1f} L{pb[0]:.1f},{pb[1]:.1f}"
            lx, ly = ((pa[0] + 2 * ctrl[0] + pb[0]) / 4, (pa[1] + 2 * ctrl[1] + pb[1]) / 4) if bend else (mx, my)
            g = f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{wd}" marker-end="url(#{mk})"/>'
            if label: g += self._label(lx, ly, label, new)
            out.append(f'<g data-k="t:{i}">{g}</g>')
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}">'
               f'<rect width="{self.w}" height="{self.h}" fill="#ffffff"/>{"".join(out)}</svg>')
        p.write_text(svg, encoding="utf-8")
        steps = []
        if reveal != "none":
            for k, ref in self.order:
                if not vis((k, ref)) or (reveal == "new" and not isnew((k, ref))): continue
                if k == "s":
                    steps.append([f"s:{ref}"] + (["init"] if ref == self.initial and reveal == "all" else []))
                else:
                    steps.append([f"t:{ref}"])
        staged = len(self.stages) > 1
        meta = {"canon": f"state:{self.name or p.stem}", "full": ui == len(self.stages) - 1 and reveal != "new"}
        if staged:
            meta.update(stage=self.stages[ui], stages=self.stages, reveal=reveal)
        p.with_suffix(".steps.json").write_text(json.dumps(steps), encoding="utf-8")
        p.with_suffix(".meta.json").write_text(json.dumps(meta), encoding="utf-8")
        return p
