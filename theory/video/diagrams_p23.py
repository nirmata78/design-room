#!/usr/bin/env python3
"""Part 23 figures (stream processing and time). Run: python3 diagrams_p23.py → svg/p23-*.svg"""
from dg import *


def clamp():
    W, H = 1600, 480
    y = 250
    b = [title(40, 60, "The device's timestamp, judged against the server's receive time", 28),
         line(40, y, 1560, y, INK, 2.5, arrow=True),
         rect(420, y - 55, 760, 110, FILL[GREEN], GREEN, 3, 8),
         text(800, y + 10, "accept client time", 30, GREEN, "middle", 800),
         text(220, y - 65, "too old", 27, AMBER, "middle", 800), text(220, y - 28, "use server time, flag it", 23, MUTED, "middle", 600),
         text(1385, y - 65, "in the future", 27, RED, "middle", 800), text(1385, y - 28, "use server time, flag it", 23, RED, "middle", 700),
         text(420, y + 100, "server − 72 h", 25, INK, "middle", 700), text(1180, y + 100, "server + 5 min", 25, INK, "middle", 700),
         line(1090, y - 110, 1090, y - 58, INK, 3, arrow=True), text(1090, y - 125, "server receive time", 25, INK, "middle", 700),
         text(800, 440, "one future timestamp would drag the watermark forward and make every real event late", 25, RED, "middle", 700)]
    return svg(W, H, b)


def firings():
    W, H = 1600, 520
    y = 330
    b = [title(40, 60, "One window, several results", 28),
         line(40, y, 1560, y, INK, 2.5, arrow=True), text(1560, y + 40, "time", 23, MUTED, "end", 600),
         panel(80, 130, 640, 150, "blue", "events of the 12:00 window arrive", 23),
         line(840, 110, 840, y + 20, INK, 3, "10 7"), text(840, y + 60, "watermark passes the end", 24, INK, "middle", 700),
         line(1320, 110, 1320, y + 20, RED, 3, "10 7"), text(1320, y + 60, "allowed lateness ends", 24, RED, "middle", 700),
         box(250, 180, 180, 70, ["early: 410"], AMBER, size=25), box(480, 180, 180, 70, ["early: 760"], AMBER, size=25),
         box(870, 180, 200, 70, ["on time: 980"], GREEN, size=25), box(1100, 180, 190, 70, ["late: 991"], BLUE, size=25),
         box(1350, 180, 200, 70, ["dropped here"], RED, size=24),
         text(800, 470, "each result replaces the previous one: write by key and version, never add", 27, GREEN, "middle", 800)]
    return svg(W, H, b)


def main():
    for name, f in (("p23-clamp", clamp), ("p23-firings", firings)):
        (OUT / f"{name}.svg").write_text(f()); print(name)


if __name__ == "__main__":
    main()
