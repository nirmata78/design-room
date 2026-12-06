#!/usr/bin/env python3
"""Part 18 figures (geospatial indexing). Run: python3 diagrams_p18.py → svg/p18-*.svg"""
import math
from dg import *


def hexagon(cx, cy, r, colour, fill):
    pts = [(cx + r * math.cos(math.radians(60 * i - 30)), cy + r * math.sin(math.radians(60 * i - 30))) for i in range(6)]
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z"
    return path(d, colour, 3, fill=fill)


def neighbours():
    W, H = 1600, 700
    b = [title(400, 50, "Squares: two distances", 28, INK, "middle"), title(1200, 50, "Hexagons: one distance", 28, INK, "middle")]
    s, cx, cy = 160, 400, 370
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            col = BLUE if (i, j) == (0, 0) else GREY
            b.append(rect(cx + i * s - s / 2, cy + j * s - s / 2, s, s, FILL[BLUE] if col == BLUE else "#fff", col, 3, 4))
    b.append(line(cx, cy, cx + s, cy, GREEN, 5, arrow=True))
    b.append(line(cx, cy, cx + s, cy - s, RED, 5, arrow=True))
    b.append(text(cx + s, cy + 40, "1.0", 28, GREEN, "middle", 800, True))
    b.append(text(cx + s, cy - s - 20, "1.41", 28, RED, "middle", 800, True))
    cx, r = 1200, 96
    w = r * math.sqrt(3)
    b.append(hexagon(cx, cy, r, BLUE, FILL[BLUE]))
    for k in range(6):
        a = math.radians(60 * k)
        nx, ny = cx + w * math.cos(a), cy + w * math.sin(a)
        b.append(hexagon(nx, ny, r, GREY, "#fff"))
    for k in range(6):
        a = math.radians(60 * k)
        b.append(line(cx, cy, cx + w * math.cos(a), cy + w * math.sin(a), GREEN, 5, arrow=True))
    b.append(text(cx, H - 24, "six neighbours, all at 1.0", 28, GREEN, "middle", 800))
    b.append(text(400, H - 24, "edges 1.0, corners 1.41", 28, RED, "middle", 800))
    return svg(W, H, b)


def index():
    W, H = 1600, 700
    b = [box(40, 130, 250, 110, ["Driver app"], GREY, size=28),
         box(470, 130, 260, 110, ["Gateway", "point → cell"], BLUE, size=26),
         arrow(290, 185, 466, 185, "every 4 s", size=22),
         panel(900, 40, 660, 480, "blue", "In memory · one shard per city", 24),
         box(940, 110, 580, 150, ["driver → cell, position,", "sequence number, last seen"], BLUE, "#fff", 26),
         box(940, 320, 580, 150, ["cell → set of drivers", "(overwrite only, expiry)"], BLUE, "#fff", 26),
         arrow(730, 185, 896, 185, "write", size=22),
         box(470, 380, 260, 110, ["Matcher"], BLUE, size=28),
         arrow(730, 435, 936, 400, "cells in ring k", size=22),
         cyl(470, 560, 260, 120, ["Position log", "history"], GREY, 24),
         line(600, 240, 600, 372, GREY, 2.5, "9 7"),
         path("M470,230 C380,330 380,620 466,620", GREY, 2.5, "9 7", True),
         text(380, 540, "off the hot path", 22, MUTED, "end", 600)]
    return svg(W, H, b)


def main():
    for name, f in (("p18-neighbours", neighbours), ("p18-index", index)):
        (OUT / f"{name}.svg").write_text(f()); print(name)


if __name__ == "__main__":
    main()
