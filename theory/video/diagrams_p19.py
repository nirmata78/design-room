#!/usr/bin/env python3
"""Part 19 figures (feeds and fan-out). Run: python3 diagrams_p19.py → svg/p19-*.svg"""
from dg import *


def tiers():
    W, H = 1600, 660
    y, h = 220, 150
    b = [title(40, 60, "Followers of the author", 28),
         box(40, y, 480, h, ["Below 10 k: push", "followers active in 30 days"], BLUE, size=26),
         box(540, y, 480, h, ["10 k to 100 k: push", "followers active in 24 hours"], AMBER, size=26),
         box(1040, y, 520, h, ["Above 100 k: pull", "merged when the reader opens"], GREEN, size=26),
         line(40, 440, 1550, 440, INK, 2.5, arrow=True),
         text(530, 480, "10 k", 26, INK, "middle", 700), text(1030, 480, "100 k", 26, INK, "middle", 700),
         path("M780,215 C880,120 1120,120 1200,212", INK, 3, "", True),
         text(990, 115, "promote at 100 k", 25, INK, "middle", 700, True),
         path("M1200,375 C1060,590 760,590 700,520", RED, 3, "9 7", True),
         text(980, 600, "demote only below 50 k (hysteresis)", 25, RED, "middle", 700, True)]
    return svg(W, H, b)


def read():
    W, H = 1600, 560
    steps = [("1 · Merge", ["timeline +", "pulled authors"], BLUE), ("2 · Filter", ["blocks, deletes,", "audience"], BLUE),
             ("3 · Rank", ["hard deadline,", "local fallback"], AMBER), ("4 · Hydrate", ["about 50 bodies,", "one multi-get"], BLUE),
             ("5 · Page", ["cursor: score,", "post ID"], GREEN)]
    b = [title(40, 60, "One open of the feed", 28)]
    x = 30
    for i, (head, lines, col) in enumerate(steps):
        b.append(box(x, 190, 270, 170, [head] + lines, col, size=24))
        if i < 4:
            b.append(arrow(x + 270, 275, x + 316, 275))
        x += 320
    b.append(cyl(30, 420, 270, 110, "Timelines", GREY, 23))
    b.append(line(165, 420, 165, 364, GREY, 2.5, "9 7", True))
    b.append(cyl(990, 420, 270, 110, "Post cache", GREY, 23))
    b.append(line(1125, 420, 1125, 364, GREY, 2.5, "9 7", True))
    return svg(W, H, b)


def main():
    for name, f in (("p19-tiers", tiers), ("p19-read", read)):
        (OUT / f"{name}.svg").write_text(f()); print(name)


if __name__ == "__main__":
    main()
