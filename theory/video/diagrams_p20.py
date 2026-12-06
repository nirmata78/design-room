#!/usr/bin/env python3
"""Part 20 figures (feature flags). Run: python3 diagrams_p20.py → svg/p20-*.svg"""
from dg import *


def flow():
    W, H = 1600, 560
    b = [box(30, 200, 260, 130, ["Control service", "people change flags"], BLUE, size=25),
         cyl(60, 400, 200, 120, ["Store", "+ version"], GREY, 23),
         arrow(160, 330, 160, 396, "write", size=22),
         box(450, 200, 230, 130, ["Relays", "tail the log"], BLUE, size=25),
         arrow(290, 265, 446, 265, "changes", size=22),
         panel(860, 70, 710, 430, "blue", "One service instance", 24),
         box(900, 200, 270, 130, ["Library (SDK)", "applies in order"], BLUE, "#fff", 24),
         box(1290, 140, 240, 100, ["Ruleset", "immutable"], GREEN, size=24),
         box(1290, 330, 240, 100, ["Your code", "if flag: …"], GREY, size=24),
         arrow(680, 265, 896, 265, "stream of deltas", size=22),
         arrow(1170, 235, 1286, 195, "swap", size=21),
         line(1410, 330, 1410, 244, GREEN, 3, arrow=True),
         text(1410, 465, "checked in memory", 23, GREEN, "middle", 700)]
    return svg(W, H, b)


def versions():
    s = Seq(1500, size=23, row=70)
    s.part("c", "Control store", GREY); s.part("r", "Relay"); s.part("l", "Library")
    s.msg("c", "r", "change, version 813")
    s.msg("r", "l", "event 813: applied, now at 813")
    s.msg("c", "r", "version 814, then 815")
    s.lost("r", "l", "event 814", "dropped")
    s.msg("r", "l", "event 815: gap, apply nothing", hl=True)
    s.msg("l", "r", "reconnect: last version 813", dash=True)
    s.msg("r", "l", "814 and 815, in order", colour=GREEN)
    body = s.body()
    return svg(1500, int(s.y) + 20, [body])


def start():
    W, H = 1600, 520
    steps = [("1 · Stream", ["wait about", "200 ms"], BLUE), ("2 · Snapshot", ["signed, in a", "blob store"], BLUE),
             ("3 · Disk", ["last known", "good copy"], AMBER), ("4 · Defaults", ["compiled in:", "old behaviour"], GREY)]
    b = [title(40, 60, "A service starting up", 28)]
    x = 40
    for i, (head, lines, col) in enumerate(steps):
        b.append(box(x, 160, 300, 160, [head] + lines, col, size=26))
        if i < 3:
            b.append(arrow(x + 300, 240, x + 406, 240, "else", size=22))
        x += 410
    b.append(bracket(40, 1570, 380, "", GREEN, up=False))
    b.append(text(800, 440, "serve at once from whichever answered, and export the ruleset's age", 27, GREEN, "middle", 700))
    return svg(W, H, b)


def main():
    for name, f in (("p20-flow", flow), ("p20-versions", versions), ("p20-start", start)):
        (OUT / f"{name}.svg").write_text(f()); print(name)


if __name__ == "__main__":
    main()
