#!/usr/bin/env python3
"""Part 21 figures (short codes). Run: python3 diagrams_p21.py → svg/p21-*.svg"""
from dg import *


def ranges():
    W, H = 1600, 560
    b = [box(30, 200, 260, 140, ["Range allocator", "compare-and-set", "on a consensus store"], BLUE, size=23),
         box(470, 80, 300, 110, ["Server A", "leases 40,000 to 40,999"], BLUE, size=24),
         box(470, 360, 300, 110, ["Server B", "leases 41,000 to 41,999"], BLUE, size=24),
         arrow(290, 235, 466, 150, "", size=21), arrow(290, 305, 466, 405, "", size=21),
         box(920, 80, 270, 110, ["keyed", "permutation"], AMBER, size=25),
         arrow(770, 135, 916, 135, "40,017", size=23),
         box(1340, 80, 230, 110, ["base 62", "q7Rf2Lw"], GREEN, size=25),
         arrow(1190, 135, 1336, 135, "scrambled", size=22),
         text(920, 300, "40,017 and 40,018 become unrelated codes", 26, INK, "start", 700),
         text(920, 350, "one-to-one, so still unique", 26, GREEN, "start", 700),
         text(470, 520, "a server that dies leaves a gap, never a collision", 25, MUTED, "start", 600)]
    return svg(W, H, b)


def takedown():
    W, H = 1600, 540
    b = [box(30, 190, 250, 120, ["Takedown", "set status"], RED, size=26),
         cyl(380, 180, 220, 140, ["Links store", "status row"], GREY, 24),
         arrow(280, 250, 376, 250, "", size=21),
         box(760, 60, 320, 120, ["Server memory", "lifetime 60 s"], BLUE, size=25),
         box(760, 330, 320, 120, ["Edge (CDN)", "lifetime 60 s"], BLUE, size=25),
         arrow(600, 215, 756, 130, "", size=22),
         text(610, 105, "replayable event", 23, INK, "middle", 700),
         arrow(600, 285, 756, 385, "purge", size=22),
         box(1260, 190, 310, 130, ["Browser after 301", "cannot be recalled"], RED, size=24),
         line(1080, 390, 1256, 290, GREY, 2.5, "9 7", True),
         text(30, 500, "worst case if the event is lost: 60 s + 60 s + retries, about 2 minutes against a 5-minute promise", 26, GREEN, "start", 700)]
    return svg(W, H, b)


def main():
    for name, f in (("p21-ranges", ranges), ("p21-takedown", takedown)):
        (OUT / f"{name}.svg").write_text(f()); print(name)


if __name__ == "__main__":
    main()
