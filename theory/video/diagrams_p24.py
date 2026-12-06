#!/usr/bin/env python3
"""Part 24 figures (columnar storage and table formats). Run: python3 diagrams_p24.py → svg/p24-*.svg"""
from dg import *


def file():
    W, H = 1600, 580
    b = [title(40, 50, "One file", 28)]
    for g, (x, rng, col) in enumerate(((40, "country: AT … CH", GREY), (440, "country: DE … DK", GREEN), (840, "country: ES … FR", GREY))):
        b.append(panel(x, 90, 370, 400, "green" if col == GREEN else "grey", f"Row group {g + 1}", 24))
        for i, c in enumerate(("country", "revenue", "user_id", "… 197 more")):
            hl = col == GREEN and c in ("country", "revenue")
            b.append(box(x + 30, 150 + i * 80, 310, 62, [c], GREEN if hl else GREY, size=23))
        b.append(text(x + 185, 530, rng, 24, GREEN if col == GREEN else MUTED, "middle", 700))
    b.append(box(1260, 90, 310, 400, ["Footer", "", "min, max and", "null count for", "every group", "and column"], BLUE, size=25))
    b.append(text(40, 572, "a query for country = DE reads two chunks of one group", 25, INK, "start", 700))
    return svg(W, H + 10, b)


def commit():
    W, H = 1600, 560
    b = [box(40, 80, 280, 110, ["Catalog", "one pointer"], BLUE, size=26),
         box(470, 80, 280, 110, ["Metadata 41", "manifests"], GREY, size=25),
         box(470, 360, 280, 110, ["Metadata 42", "manifests"], GREEN, size=25),
         box(960, 80, 270, 110, ["data files", "a, b, c"], GREY, size=25),
         box(960, 360, 270, 110, ["new data file", "d"], GREEN, size=25),
         line(320, 135, 466, 135, GREY, 3, "9 7", True),
         path("M180,190 C180,360 300,415 466,415", GREEN, 4, "", True),
         text(200, 330, "compare-and-swap", 25, GREEN, "start", 800, True),
         arrow(750, 135, 956, 135), arrow(750, 415, 956, 415),
         line(750, 390, 956, 170, GREY, 2.5, "9 7", True),
         text(1270, 135, "a reader on 41", 24, MUTED, "start", 700), text(1270, 170, "still sees only these", 24, MUTED, "start", 600),
         text(1270, 420, "42 adds d", 24, GREEN, "start", 700), text(1270, 455, "and reuses a, b, c", 24, GREEN, "start", 600)]
    return svg(W, H, b)


def wap():
    W, H = 1600, 520
    b = [box(40, 170, 300, 140, ["1 · Write", "to a branch"], BLUE, size=28),
         box(500, 170, 340, 140, ["2 · Audit", "volume, nulls, unique,", "reconciliation"], AMBER, size=25),
         box(1060, 80, 430, 130, ["3 · Publish", "move main: one swap"], GREEN, size=27),
         box(1060, 300, 430, 130, ["Hold", "main keeps yesterday, late"], RED, size=26),
         arrow(340, 240, 496, 240),
         arrow(840, 215, 1056, 145, "pass", GREEN, size=24), arrow(840, 265, 1056, 365, "fail", RED, size=24),
         text(40, 490, "readers of main never see an unaudited snapshot", 27, GREEN, "start", 800)]
    return svg(W, H, b)


def main():
    for name, f in (("p24-file", file), ("p24-commit", commit), ("p24-wap", wap)):
        (OUT / f"{name}.svg").write_text(f()); print(name)


if __name__ == "__main__":
    main()
