#!/usr/bin/env python3
"""Part 22 figures (local-first sync). Run: python3 diagrams_p22.py → svg/p22-*.svg"""
from dg import *


def overlay():
    W, H = 1600, 580
    b = [panel(30, 40, 760, 510, "blue", "On the device", 24),
         box(70, 120, 320, 120, ["Server rows", "each with a version"], BLUE, "#fff", 25),
         box(430, 120, 320, 120, ["Pending changes", "numbered queue"], AMBER, size=25),
         box(200, 360, 420, 130, ["The screen", "rows + queue on top"], GREEN, size=28),
         line(230, 240, 350, 356, BLUE, 3, arrow=True), line(590, 240, 470, 356, AMBER, 3, arrow=True),
         box(1120, 200, 420, 160, ["Server", "runs each change once", "against current rows"], BLUE, size=26),
         arrow(750, 150, 1116, 230, "push changes", size=23),
         path("M1120,340 C900,520 700,320 390,245", BLUE, 3, "", True),
         text(900, 470, "newer rows: rebase the queue onto them", 25, BLUE, "middle", 700, True)]
    return svg(W, H, b)


def feed():
    s = Seq(1500, size=23, row=70)
    s.part("d", "Database log", GREY); s.part("f", "Feed per workspace"); s.part("c", "Client, cursor 120")
    s.msg("d", "f", "commit 121, 122, 123")
    s.msg("f", "c", "121")
    s.note("c", "c", "offline", "amber")
    s.msg("c", "f", "hello, cursor 121", hl=True)
    s.msg("f", "c", "everything after 121, in order", colour=GREEN)
    s.note("f", "c", "cursor older than retention: reset this view, keep the pending queue", "grey")
    body = s.body()
    return svg(1500, int(s.y) + 40, [body])


def revoke():
    W, H = 1600, 540
    b = [box(30, 200, 270, 130, ["Member removed", "a row changes"], RED, size=25),
         box(430, 200, 270, 130, ["Ordered feed", "same as data"], BLUE, size=25),
         box(830, 200, 290, 130, ["Reach check", "any other path?"], AMBER, size=25),
         box(1280, 200, 290, 130, ["Device", "purge, then render"], GREEN, size=25),
         arrow(300, 265, 426, 265), arrow(700, 265, 826, 265),
         path("M975,200 C1060,90 1330,90 1425,196", RED, 4, "", True),
         text(1200, 85, "eviction lane overtakes data", 26, RED, "middle", 700, True),
         line(1120, 300, 1276, 300, GREY, 2.5, "9 7", True),
         text(1198, 345, "data", 23, MUTED, "middle", 600),
         text(30, 480, "keep list: a task that is also in another project survives", 26, INK, "start", 700)]
    return svg(W, H, b)


def main():
    for name, f in (("p22-overlay", overlay), ("p22-feed", feed), ("p22-revoke", revoke)):
        (OUT / f"{name}.svg").write_text(f()); print(name)


if __name__ == "__main__":
    main()
