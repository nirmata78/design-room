"""SD-39: the pictures that are not C4 views -> ./svg/ (sequences, the physical data model, the trip lifecycle, figures).
Every C4 view (context, containers, V1 -> V4, flows, challenge zooms, recap, alternate) comes from ../workspace.dsl +
../views.json through c4-diagrams; this file never draws a box of the architecture.
Run by ref_solution.py diagrams (which renders the C4 views first, into the same folder); never clears svg/."""
import math, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]                     # the repo
sys.path.insert(0, str(ROOT / ".claude/skills/reference-solution/kit"))
import seqsvg as sq                                                     # noqa: E402
import erdsvg as er                                                     # noqa: E402
from statesvg import States                                             # noqa: E402
from figsvg import budget_bar, svgdoc, T, R                             # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent / "svg"; OUT.mkdir(exist_ok=True)
INK, RED, GREEN, BLUE, GREY, AMBER = "#202124", "#ea4335", "#34a853", "#4285f4", "#5f6368", "#fbbc05"


# ── sequences ──
def seq(name, parts, steps, size=24, row=52, width=1680):
    q = sq.Seq(width, size=size, row=row)
    for p in parts: q.part(*p)
    for st in steps:
        k = st[0]
        if k == "m": q.msg(st[1], st[2], st[3], **(st[4] if len(st) > 4 else {}))
        elif k == "r": q.ret(st[1], st[2], st[3], **(st[4] if len(st) > 4 else {}))
        elif k == "n": q.note(st[1], st[2], st[3], *(st[4:5]))
    q.save(OUT / f"{name}.svg")


# challenge 1 mechanism: fenced conditional claim in PostgreSQL defeats a deposed matcher leader
seq("seq-claim",
    [("ldr", "Matcher (epoch 7)", "container"), ("db", "Trip store (PostgreSQL)", "db"),
     ("old", "Old leader (epoch 6)", "container"), ("gw", "Driver gateway", "container")],
    [("m", "ldr", "db", "UPDATE driver_state d42 WHERE available AND v=18 AND 7 >= city_lease.epoch"),
     ("m", "old", "db", "UPDATE driver_state d42 WHERE available AND v=18 AND 6 >= city_lease.epoch"),
     ("r", "db", "ldr", "1 row: d42 -> offered, version 19, trip r77", dict(hl=True)),
     ("r", "db", "old", "0 rows: version is 19 and city epoch is 7"),
     ("n", "old", "old", "deposed leader drops its tick", "amber"),
     ("m", "ldr", "gw", "push offer o-901 (v19, expires 15 s) to d42")])

# challenge 2 mechanism: offer expiry and 30 s heartbeat lease release a vanished driver
seq("seq-vanish",
    [("om", "Offer manager", "container"), ("dr", "Driver d42", "person"),
     ("db", "Trip store", "db"), ("rd", "Rider app", "person")],
    [("m", "dr", "db", "Accept(offer o-901, version 19) -> idempotent on offer_id"),
     ("r", "db", "rd", "matched: driver d42, ETA 4 min"),
     ("n", "dr", "dr", "phone enters tunnel and crashes: heartbeats stop", "amber"),
     ("n", "om", "om", "30 s driver lease lapses without a stream heartbeat", "blue"),
     ("m", "om", "db", "expire lease: d42 -> unavailable (v20), trip t-5512 -> matching"),
     ("m", "om", "rd", "re-matched at front of next 2 s batch (no rider action)", dict(hl=True))])


# ── chapter 3.1: one journey per core FR (what is known at each step decides the contract) ──
seq("j-report",
    [("drv", "Driver app", "person"), ("gw", "Driver gateway", "container"), ("idx", "Location index", "db")],
    [("n", "drv", "drv", "every 4 s: a GPS fix (lat, lng, time)", "blue"),
     ("m", "drv", "gw", "report on an open stream (identity known from its auth)"),
     ("m", "gw", "idx", "overwrite this driver's position and cell"),
     ("n", "gw", "idx", "no reply: the next report replaces this one", "amber")])

seq("j-request",
    [("app", "Rider app", "person"), ("api", "Ride API", "container"), ("db", "Trip store", "db"),
     ("gw", "Driver gateway", "container")],
    [("n", "app", "app", "knows: who (auth token), where (GPS pickup)", "blue"),
     ("m", "app", "api", "request a ride: pickup + a retry-safe key"),
     ("m", "api", "db", "persist the intent: trip r-77, matching"),
     ("r", "api", "app", "acknowledged at once: ride r-77, matching"),
     ("m", "api", "gw", "seconds later: an offer to the chosen driver"),
     ("r", "api", "app", "pushed: matched, driver and ETA", dict(hl=True))])

seq("j-accept",
    [("api", "Ride API", "container"), ("gw", "Driver gateway", "container"), ("drv", "Driver app", "person"),
     ("db", "Trip store", "db")],
    [("m", "api", "gw", "offer ride r-77 to driver d-42"),
     ("m", "gw", "drv", "Offer: ride, pickup, ETA"),
     ("n", "drv", "drv", "the driver decides: accept or decline", "blue"),
     ("m", "drv", "gw", "Accept(ride r-77)"),
     ("m", "gw", "api", "forward the accept"),
     ("m", "api", "db", "trip r-77: accepted by d-42", dict(hl=True))])

seq("j-track",
    [("app", "Rider app", "person"), ("api", "Ride API", "container"), ("gw", "Driver gateway", "container")],
    [("m", "app", "api", "open the ride's event stream"),
     ("r", "api", "app", "matched: driver d-42, ETA 4 min"),
     ("m", "gw", "api", "d-42's report, every 4 s"),
     ("r", "api", "app", "car position, forwarded", dict(hl=True)),
     ("n", "app", "app", "network drops: reconnect, resume after the last event", "amber")])


# ── chapter 3.2: the conceptual model (Chen) — entities from the journeys, identity only ──
c = er.Chen(1600, 640, size=24)
c.entity("r", 230, 330, "RIDER")
c.entity("t", 800, 330, "TRIP")
c.entity("d", 1370, 330, "DRIVER")
c.rel("rq", 515, 330, "REQUESTS")
c.rel("sb", 1085, 330, "SERVED BY")
c.attr("rid", 230, 160, "rider_id", of="r", key=True)
c.attr("tid", 690, 160, "trip_id", of="t", key=True)
c.attr("pk", 910, 160, "pickup", of="t")
c.attr("did", 1370, 160, "driver_id", of="d", key=True)
c.link("r", "rq", "1"); c.link("rq", "t", "N", total=True)
c.link("t", "sb", "N"); c.link("sb", "d", "1")
c.note(260, 500, 1080, "A driver serves many trips over time, but at most ONE active trip: that cardinality is the one-trip-per-driver property")
c.legend(1330, 470, size=18, rows=["rect", "dia", "key", "dbl"])
c.save(OUT / "erd-concept.svg", order=["r", "t", "rq", "d", "sb"])


# ── chapter 3.3 and the challenges: ONE physical model, built column group by column group; each challenge adds its delta ──
STAGES = ("3a", "3b", "C1", "C2", "C3", "C4")
e = er.ERD(1600, 760, size=22, stages=STAGES)
e.entity("trip", 30, 24, 470, "trip", [
    ("trip_id", "uuid", "PK"), ("rider_id", "uuid", "FK"), ("pickup", "point", ""),
    ("client_key", "uuid", "UK"), ("state", "enum", ""), ("driver_id", "uuid", "FK", "3b")])
e.entity("drv", 560, 24, 470, "driver_state", [
    ("driver_id", "uuid", "PK"), ("state", "enum", ""), ("trip_id", "uuid", ""), ("city_id", "int", "IX"),
    ("version", "bigint", "", "C1"), ("lease_until", "timestamp", "", "C2")], kind="focus", since="3b")
e.entity("off", 1090, 24, 480, "offer", [
    ("offer_id", "uuid", "PK"), ("trip_id", "uuid", "FK"), ("driver_id", "uuid", "FK"),
    ("expires_at", "timestamp", ""), ("outcome", "enum", "")], since="C2")
y2 = e.below("trip", "drv", "off", gap=44)
e.entity("pos", 30, y2, 470, "driver_pos (in memory)", [
    ("driver_id", "uuid", "PK"), ("cell8", "h3 res 8", "IX"), ("lat", "float", ""), ("lng", "float", ""),
    ("seen_at", "ms", ""), ("cell9", "h3 res 9", "IX", "C3"), ("seq", "int64", "", "C4")], kind="redis", since="3b")
e.entity("lease", 560, y2, 470, "city_lease", [
    ("city_id", "int", "PK"), ("epoch", "bigint", ""), ("leader_id", "text", "")], since="C1")
e.rel("trip", "drv", "N", "1", src="r:@driver_id", dst="l:@driver_id", via="elbow")
e.rel("off", "drv", "N", "1", src="l:@driver_id", dst="r:@driver_id", via="elbow")
e.legend()
e.save(OUT / "erd-3a.svg", upto="3a",
       order=["trip", ("trip.rider_id", "trip.pickup"), "trip.client_key", "trip.state"])
e.save(OUT / "erd-3b.svg", upto="3b", reveal="new",
       order=["drv", ("trip.driver_id", "drv.trip_id"), "drv.city_id", "pos"])
e.save(OUT / "erd-c1.svg", upto="C1", reveal="new", order=["drv.version", "lease"])
e.save(OUT / "erd-c2.svg", upto="C2", reveal="new", order=["off", "drv.lease_until"])
e.save(OUT / "erd-c3.svg", upto="C3", reveal="new")
e.save(OUT / "erd-c4.svg", upto="C4", reveal="new")
e.save(OUT / "erd-physical.svg", reveal="none")                 # the recap: the whole model, once


# ── the lifecycle: chapter 3 has only what the FRs need; challenge 2 adds the timers that exit every state ──
m = States(1640, 330, box=(330, 140), size=30)
m.state("mt", 40, 60, "Matching", "request committed")
m.start("mt")
m.state("of", 450, 60, "Offered", "one driver asked")
m.go("mt", "of", "driver chosen")
m.state("ac", 860, 60, "Accepted", "driver on the way")
m.go("of", "ac", "Accept")
m.state("ot", 1270, 60, "On trip", "pickup -> lifecycle", kind="final")
m.go("ac", "ot", "driver arrives")
m.go("of", "mt", "Decline", bend=-150)
m.save(OUT / "state-trip-v1.svg")

m = States(1640, 600, box=(330, 140), size=30)
m.state("mt", 40, 60, "Matching", "in city 2 s batch")
m.start("mt")
m.state("of", 450, 60, "Offered", "driver claimed, 15 s")
m.go("mt", "of", "fenced CAS claim")
m.state("ac", 860, 60, "Accepted", "30 s heartbeat lease")
m.go("of", "ac", "Accept(offer_id)")
m.state("ot", 1270, 60, "On trip", "pickup -> lifecycle", kind="final")
m.go("ac", "ot", "driver arrives")
m.state("ex", 450, 400, "Offer expired", "driver freed", kind="warn")
m.go("of", "ex", "15 s or decline")
m.go("ex", "mt", "next tick", bend=-90)
m.state("lp", 860, 400, "Lease lapsed", "ghost freed", kind="warn")
m.go("ac", "lp", "30 s silent")
m.go("lp", "mt", "front of batch", bend=130)
m.save(OUT / "state-trip.svg")


# ── figures ──
def tension():
    """Hook figure: two problems that look like one — fast lossy geo writes vs exact contended claims."""
    p = [T(40, 50, "Two problems that look like one: where are the drivers, and who gets which one", 28, INK, 800)]
    cards = [
        ("1 · A geo write problem", "1.25 M location writes/s; 19-cell area lookup in milliseconds",
         "fast, overwrite-only, lossy is fine", BLUE, "#e8f0fe"),
        ("2 · A contention problem", "two riders, one nearby driver, the same second",
         "exact: one fenced claim wins", RED, "#fce8e6"),
        ("3 · Kept in separate stores", "the index may be 4 s stale; the claim may never double-assign",
         "RAM for where · SQL CAS for who", GREEN, "#e6f4ea"),
    ]
    for i, (t, s, n, col, fill) in enumerate(cards):
        x = 60 + i * 510
        p += [R(x, 105, 470, 255, fill, col, rx=14), T(x + 24, 158, t, 27, col, 800)]
        line, yy = "", 206
        for w_ in s.split():
            if len(line) + len(w_) > 34:
                p.append(T(x + 24, yy, line, 22, INK, 500)); line, yy = w_, yy + 30
            else:
                line = (line + " " + w_).strip()
        p += [T(x + 24, yy, line, 22, INK, 500), T(x + 24, 330, n, 22, col, 800)]
    (OUT / "tension.svg").write_text(svgdoc(1600, 400, "".join(p)))


def hexagon(cx, cy, r, fill, stroke, sw=2):
    pts = " ".join(
        f"{cx + r * math.cos(math.radians(60 * i + 30)):.1f},{cy + r * math.sin(math.radians(60 * i + 30)):.1f}"
        for i in range(6)
    )
    return f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def kring():
    """Mechanism 3 figure: H3 k-ring (Ring 0 + Ring 1 + Ring 2 = 19 cells) turning a 2-D radius into 19 map lookups."""
    p = [T(40, 48, "A 2-D radius as 1-D keys: the pickup's H3 cell and two rings of neighbours (19 lookups)", 28, INK, 800)]
    r = 52; dx = r * math.sqrt(3); cx0, cy0 = 480, 295
    axial = [(q, s) for q in range(-2, 3) for s in range(-2, 3) if abs(q + s) <= 2]
    for q, s in axial:
        x = cx0 + dx * (q + s / 2); y = cy0 + 1.5 * r * s
        ring = max(abs(q), abs(s), abs(q + s))
        fill = ["#fef7e0", "#e8f0fe", "#f8f9fa"][ring]; stroke = [AMBER, BLUE, GREY][ring]
        p.append(hexagon(x, y, r - 2, fill, stroke))
    p += [f'<circle cx="{cx0}" cy="{cy0}" r="9" fill="{RED}"/>', T(cx0 + 14, cy0 - 12, "pickup", 20, "#c5221f", 700)]
    for (fx, fy) in [(cx0 + 60, cy0 + 40), (cx0 - 120, cy0 - 70), (cx0 + 170, cy0 - 120), (cx0 - 40, cy0 + 150), (cx0 + 220, cy0 + 90)]:
        p.append(f'<circle cx="{fx}" cy="{fy}" r="7" fill="{BLUE}"/>')
    p += [f'<circle cx="{cx0 - dx * 0.5 - 38}" cy="{cy0 + 1.5 * r - 4}" r="8" fill="{GREEN}"/>',
          T(cx0 - dx * 0.5 - 30, cy0 + 1.5 * r + 48, "50 m away, next cell", 20, "#188038", 700)]
    p += [
        T(920, 150, "Ring 0: the pickup's cell (0.74 km²)", 24, "#b06000", 800),
        T(920, 200, "Ring 1: 6 equidistant neighbours", 24, "#1967d2", 800),
        T(920, 250, "Ring 2: 12 more -> 19 cells ≈ 14 km²", 24, GREY, 800),
        T(920, 325, "Every H3 cell ID is a 64-bit integer:", 22, INK, 600),
        T(920, 360, "• a 2 km search is 19 hash-map lookups", 22, INK, 600),
        T(920, 395, "• cells > 300 drivers split to H3 res 9 (0.1 km²)", 22, INK, 600),
    ]
    (OUT / "kring.svg").write_text(svgdoc(1600, 520, "".join(p)))


tension()
kring()
budget_bar(
    OUT / "budget.svg",
    [("push to driver", 0.5, "edge"),
     ("lookup, ETA, claim", 0.7, "data"),
     ("batch window", 2.0, "service")],
    total=5, unit="s", spare="spare: retry",
    title="5 s p95 minus what is fixed = 3.8 s; a 2 s window leaves 1.8 s for one retry"
)
print(sorted(p.name for p in OUT.glob("*.svg")))
