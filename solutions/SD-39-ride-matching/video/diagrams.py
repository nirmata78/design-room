"""SD-39: the pictures that are not C4 views -> ./svg/ (sequences, the physical data model, the trip lifecycle, figures).
Every C4 view (context, containers, V1 -> V4, flows, challenge zooms, recap, alternate) comes from ../workspace.dsl +
../views.json through c4-diagrams; this file never draws a box of the architecture.
Run by ref_solution.py diagrams (which renders the C4 views first, into the same folder); never clears svg/."""
import json, math, pathlib, sys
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



# ── step-by-step exchanges as sequences (GUIDELINES §7.2): the challenge traces and the runner-ups' how / breaks ──
seq("seq-c1-race",
    [("ra", "Rider r-77", "person"), ("pa", "API pod A", "container"), ("idx", "Location index", "db"),
     ("pb", "API pod B", "container"), ("rb", "Rider r-78", "person"), ("drv", "Driver d-42", "person")],
    [("m", "ra", "pa", "request a ride  (18:00:00.100)"),
     ("m", "pa", "idx", "nearest available?"), ("r", "idx", "pa", "d-42"),
     ("m", "rb", "pb", "request, 15 ms later"),
     ("m", "pb", "idx", "nearest available?"), ("r", "idx", "pb", "d-42, again: the index has no claims", dict(hl=True)),
     ("m", "pa", "drv", "offer r-77  (00.180)"), ("m", "pb", "drv", "offer r-78  (00.180)", dict(hl=True)),
     ("n", "ra", "drv", "d-42 accepts both: two riders at the kerb, one car", "red")], size=22, row=56)

seq("seq-ru1-how",
    [("pa", "API pod A", "container"), ("idx", "Location index", "db"), ("lk", "Lock store (Redis)", "db"),
     ("db", "Trip store (PostgreSQL)", "db"), ("pb", "API pod B", "container")],
    [("m", "pa", "idx", "nearest available?"), ("r", "idx", "pa", "d-42"),
     ("m", "pa", "lk", "SET lock:d-42 r-77 NX PX 15000"), ("r", "lk", "pa", "OK: pod A holds d-42"),
     ("m", "pa", "db", "INSERT trip r-77, driver_id = d-42"),
     ("m", "pb", "lk", "SET lock:d-42 r-78 NX"), ("r", "lk", "pb", "nil: take the next candidate"),
     ("n", "lk", "lk", "freed by accept, decline or the 15 s TTL", "blue")], size=22, row=56)

seq("seq-ru1-breaks",
    [("pa", "API pod A", "container"), ("lp", "Redis primary", "db"), ("lr", "Redis replica", "db"),
     ("pb", "API pod B", "container"), ("db", "Trip store", "db")],
    [("m", "pa", "lp", "SET lock:d-42 NX  (00.100)"), ("r", "lp", "pa", "OK, acknowledged before replicating"),
     ("n", "lp", "lr", "00.130 the primary dies; the replica is promoted without lock:d-42", "amber"),
     ("m", "pb", "lr", "SET lock:d-42 NX  (00.900)"), ("r", "lr", "pb", "OK: a second owner", dict(hl=True)),
     ("m", "pa", "db", "trip r-77 → d-42"), ("m", "pb", "db", "trip r-78 → d-42: two riders, one driver", dict(hl=True)),
     ("n", "pa", "pa", "crash between lock and trip: orphan lock, 15 s", "red"),
     ("n", "pa", "pa", "GC pause past the TTL, then writes: no fencing token", "red"),
     ("n", "pa", "db", "~15 colliding pairs per hot cell per tick: every failover window catches some", "blue")],
    size=22, row=52)

seq("seq-ru2-how",
    [("pa", "API pod A", "container"), ("idx", "Location index", "db"), ("db", "Trip store (PostgreSQL)", "db"),
     ("pb", "API pod B", "container")],
    [("m", "pa", "idx", "candidates?"), ("r", "idx", "pa", "d-42 at version 18"),
     ("m", "pa", "db", "UPDATE driver_state SET offered WHERE d-42 AND available AND version = 18"),
     ("r", "db", "pa", "1 row: pod A owns d-42, writes the offer, pushes it"),
     ("m", "pb", "db", "the same UPDATE, 15 ms later"),
     ("r", "db", "pb", "0 rows: re-read the index, try again")], size=22, row=60)

seq("seq-ru2-breaks",
    [("rd", "Riders in one hot cell", "person"), ("pods", "API pods", "container"), ("db", "Trip store", "db")],
    [("n", "pods", "db", "safety holds: exactly one UPDATE wins, on any pod, through any failover", "green"),
     ("m", "rd", "pods", "~74 requests per tick, for ~180 drivers"),
     ("m", "pods", "db", "~74 conditional UPDATEs, each on its nearest driver"),
     ("r", "db", "pods", "~15 get 0 rows: about 1 request in 5 loses", dict(hl=True)),
     ("m", "pods", "db", "retry on the next candidate: ~0.7 s each"),
     ("n", "pods", "db", "two retries ≈ 1.4 s of the 1.8 s spare in the budget", "red"),
     ("n", "rd", "db", "first come, first served: not the best match for the block (challenge 5)", "amber")],
    size=22, row=60)

seq("seq-c2-vanish",
    [("drv", "Driver d-42", "person"), ("gw", "Driver gateway", "container"), ("db", "Trip store", "db"),
     ("rd", "Rider", "person")],
    [("m", "drv", "gw", "Accept(offer o-901)  (18:02:00)"), ("m", "gw", "db", "trip t-5512 → accepted"),
     ("r", "db", "rd", "matched: d-42, 4 min away"),
     ("n", "drv", "gw", "18:02:05 phone crashes in a tunnel: the stream goes silent", "amber"),
     ("n", "rd", "rd", "18:02 → 18:09 a frozen car icon", "red"),
     ("m", "rd", "db", "cancel t-5512  (18:09:10)"),
     ("n", "db", "db", "d-42 still 'on_trip' when the phone reboots at 18:15", "red")], size=22, row=58)

seq("seq-c4-shard",
    [("drv", "Driver d-42 (and 50,000 more)", "person"), ("gw", "Driver gateway", "container"),
     ("old", "City-12 shard", "db"), ("new", "Fresh city-12 shard", "db")],
    [("n", "old", "old", "18:00:00.0 crashes: 50,000 positions gone from RAM", "red"),
     ("m", "gw", "new", "route city 12 here  (00.4): 0 drivers"),
     ("m", "drv", "gw", "the next 4 s report, from every driver"), ("m", "gw", "new", "refilled to 100 %  (04.0)"),
     ("m", "drv", "gw", "a buffered fix from 17:59:34, seq 4805  (04.3)"),
     ("m", "gw", "new", "overwrite d-42 with seq 4805, after seq 4812", dict(hl=True)),
     ("n", "new", "new", "the car jumps 30 s backwards", "red")], size=22, row=58)

seq("seq-c5-greedy",
    [("r77", "Rider r-77 (west bank)", "person"), ("m", "Ride API, greedy", "container"),
     ("r78", "Rider r-78 (east bank)", "person"), ("d42", "Driver d-42 (east)", "person"),
     ("d51", "Driver d-51 (west)", "person")],
    [("m", "r77", "m", "request  (00.1)"),
     ("n", "m", "m", "nearest by straight line: d-42 at 200 m, across the river", "amber"),
     ("m", "m", "d42", "offer r-77: 12 min by the bridge (d-51 was 4 min)", dict(hl=True)),
     ("m", "r78", "m", "request, 2 min from d-42  (00.8)"),
     ("m", "m", "d51", "d-42 is gone: offer r-78 → 11 min by the bridge", dict(hl=True)),
     ("n", "r77", "d51", "23 min of waiting in total; seen together, 6 min", "red")], size=22, row=58)

seq("seq-c6-silent",
    [("drv", "Drivers (15 % of city 3)", "person"), ("gw", "Gateway (canary)", "container"),
     ("idx", "Location index", "db"), ("api", "Ride API", "container"), ("rd", "Rider", "person")],
    [("n", "gw", "gw", "17:40 a canary drops city-ID routing for 15 % of streams", "amber"),
     ("m", "drv", "gw", "4 s reports keep arriving: 'online'"),
     ("n", "idx", "idx", "17:40:12 12 s of silence: they expire cleanly", "amber"),
     ("m", "rd", "api", "request a ride"), ("m", "api", "idx", "candidates nearby?"), ("r", "idx", "api", "0 drivers"),
     ("r", "api", "rd", "200 'no drivers available', 35 ms, 0 errors", dict(hl=True)),
     ("n", "drv", "drv", "18:30 drivers post: online, zero offers", "red")], size=22, row=58)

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



# ── chapter 1 · the H3 primer (sources: Uber Engineering's H3 post, 2018; h3geo.org resolution table) ──
def figure(name, w, h, units, extra=""):
    """units: [(key, svg)]: one <g data-k> per reveal unit, revealed in order (steps.json), then the always-on extra."""
    body = extra + "".join(f'<g data-k="{k}">{x}</g>' for k, x in units)
    (OUT / f"{name}.svg").write_text(svgdoc(w, h, body))
    (OUT / f"{name}.steps.json").write_text(json.dumps([[k] for k, _ in units]))


def why_hex():
    sq_, q = 92, []
    x0, y0 = 300, 330
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            corner = i and j
            fill, st = ("#fef7e0", AMBER) if not (i or j) else (("#f8f9fa", GREY) if corner else ("#e8f0fe", BLUE))
            q.append(R(x0 + i * sq_ - sq_ / 2, y0 + j * sq_ - sq_ / 2, sq_, sq_, fill, st, rx=0))
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            if i or j:
                q.append(f'<line x1="{x0}" y1="{y0}" x2="{x0 + i * sq_}" y2="{y0 + j * sq_}" stroke="{RED if i and j else BLUE}" '
                         f'stroke-width="3"/>')
    q += [T(x0, 520, "Squares: 4 neighbours at d, 4 at 1.41 d", 24, INK, 700, "middle"),
          T(x0, 556, "a ring of squares is a square, not a circle", 22, GREY, 500, "middle")]
    r, hx = 66, []
    cx, cy = 1050, 330
    dx = r * math.sqrt(3)
    hx.append(hexagon(cx, cy, r - 2, "#fef7e0", AMBER))
    for k in range(6):
        a = math.radians(60 * k)
        nx, ny = cx + dx * math.cos(a), cy + dx * math.sin(a)
        hx.append(hexagon(nx, ny, r - 2, "#e8f0fe", BLUE))
    for k in range(6):
        a = math.radians(60 * k)
        hx.append(f'<line x1="{cx}" y1="{cy}" x2="{cx + dx * math.cos(a):.1f}" y2="{cy + dx * math.sin(a):.1f}" '
                  f'stroke="{BLUE}" stroke-width="3"/>')
    hx += [T(cx, 520, "Hexagons: 6 neighbours, all at the same distance", 24, INK, 700, "middle"),
           T(cx, 556, "rings of hexagons approximate a circle", 22, GREY, 500, "middle")]
    figure("h3-why-hex", 1600, 600, [("sq", "".join(q)), ("hx", "".join(hx))])


def hier():
    R8, cx, cy = 190, 360, 330
    par = [hexagon(cx, cy, R8, "#e8f0fe", BLUE, 3), T(cx, cy - R8 - 16, "one resolution-8 cell (~0.74 km²)", 22, "#1967d2", 700, "middle")]
    rc = R8 / math.sqrt(7); rot = math.degrees(math.atan(math.sqrt(3) / 5))   # aperture 7: children are rotated ~19.1°
    def hexr(x, y, rr, fill, stroke, a0):
        pts = " ".join(f"{x + rr * math.cos(math.radians(60 * i + a0)):.1f},{y + rr * math.sin(math.radians(60 * i + a0)):.1f}"
                       for i in range(6))
        return f'<polygon points="{pts}" fill="{fill}" fill-opacity="0.75" stroke="{stroke}" stroke-width="2"/>'
    ch = [hexr(cx, cy, rc - 1, "#fef7e0", AMBER, 30 + rot)]
    d = rc * math.sqrt(3)
    for k in range(6):
        a = math.radians(60 * k + rot)
        ch.append(hexr(cx + d * math.cos(a), cy + d * math.sin(a), rc - 1, "#fef7e0", AMBER, 30 + rot))
    ch.append(T(cx, cy + R8 + 46, "7 children at resolution 9: they do not tile the parent exactly", 21, "#b06000", 700, "middle"))
    rows = [("res", "avg area", "avg edge", "used here for"), ("7", "5.2 km²", "1.4 km", "—"),
            ("8", "0.74 km²", "530 m", "every driver's cell"), ("9", "0.105 km²", "200 m", "cells over 300 drivers"),
            ("10", "0.015 km²", "76 m", "—")]
    tb = []
    for i, row in enumerate(rows):
        y = 150 + i * 62
        g = []
        if i == 2 or i == 3: g.append(R(760, y - 40, 800, 58, "#fef7e0" if i == 3 else "#e8f0fe", "none", rx=6))
        for j, c in enumerate(row):
            g.append(T(780 + [0, 90, 290, 470][j], y, c, 24, INK, 800 if i == 0 else 500))
        tb.append("".join(g))
    figure("h3-hier", 1600, 640, [("par", "".join(par)), ("ch", "".join(ch)), ("tb", "".join(tb)),
           ("note", T(780, 500, "16 resolutions (0–15); each finer one has ~1/7 the area.", 22, INK, 600) +
                    T(780, 538, "Parent and children are a few bit operations on the ID.", 22, INK, 600))])


def index_fig():
    r = 70; dx = r * math.sqrt(3); cx0, cy0 = 330, 330
    cells = [(0, 0, "…8281fffff"), (1, 0, "cell B"), (0, 1, "cell C"), (-1, 1, "cell D")]
    g1 = []
    for q, s_, lbl in cells:
        x = cx0 + dx * (q + s_ / 2); y = cy0 + 1.5 * r * s_
        g1 += [hexagon(x, y, r - 2, "#f8f9fa", GREY), T(x, y + 44, lbl, 17, GREY, 600, "middle")]
    dots = [(cx0 - 20, cy0 - 10, "d-42"), (cx0 + 30, cy0 + 12, "d-19"), (cx0 + dx + 10, cy0 - 5, "d-07"), (cx0 + dx / 2, cy0 + 1.5 * r, "d-51")]
    g2 = []
    for x, y, nm in dots:
        g2 += [f'<circle cx="{x:.0f}" cy="{y:.0f}" r="9" fill="{BLUE}"/>', T(x + 12, y - 10, nm, 18, "#1967d2", 700)]
    g3 = [R(740, 150, 820, 70, "#ffffff", INK, rx=10),
          T(764, 196, "latLngToCell(37.7759, -122.4180, 8) → 0x8828308281fffff", 24, INK, 700)]
    g4 = [R(740, 260, 820, 200, "#e6f4ea", GREEN, rx=10), T(764, 300, "The cell table: a hash map in RAM per city", 24, "#188038", 800),
          T(764, 346, "0x8828308281fffff → { d-42, d-19 }", 24, INK, 600),
          T(764, 388, "cell B → { d-07 }", 24, INK, 600),
          T(764, 430, "cell C → { d-51 }", 24, INK, 600)]
    g5 = [T(740, 520, "gridDisk(cell, k): the cell plus k rings → 1, 7, 19, 37 cells", 24, INK, 700),
          T(740, 560, "a 2-D \"near me\" becomes a handful of exact-key lookups", 22, GREY, 500)]
    figure("h3-index", 1600, 620, [("cells", "".join(g1)), ("dots", "".join(g2)), ("fn", "".join(g3)), ("map", "".join(g4)),
                                   ("disk", "".join(g5))])


def cell_geo_break():
    r = 120; dx = r * math.sqrt(3)
    ax, ay = 260, 330; bx = ax + dx
    g1 = [hexagon(ax, ay, r - 2, "#fce8e6", RED, 3), hexagon(bx, ay, r - 2, "#f8f9fa", GREY),
          T(ax, ay - r - 14, "cell A: 0 drivers", 22, "#c5221f", 700, "middle"), T(bx, ay - r - 14, "cell B", 22, GREY, 700, "middle"),
          f'<circle cx="{ax + dx / 2 - 22:.0f}" cy="{ay:.0f}" r="10" fill="{RED}"/>', T(ax + 10, ay + 40, "pickup", 20, "#c5221f", 700),
          f'<circle cx="{ax + dx / 2 + 26:.0f}" cy="{ay - 6:.0f}" r="10" fill="{GREEN}"/>',
          T(bx - 10, ay + 40, "d-19, 50 m", 20, "#188038", 700),
          T(ax + dx / 2, ay + r + 50, "07:15 suburb: one-cell lookup → 'no drivers'", 23, INK, 800, "middle")]
    cx, cy = 1180, 330
    g2 = [hexagon(cx, cy, r + 40, "#fef7e0", AMBER, 3), T(cx, cy - r - 54, "cell C, Midtown", 22, "#b06000", 700, "middle")]
    import random
    rnd = random.Random(39)
    for _ in range(260):
        a, rr = rnd.uniform(0, 2 * math.pi), (r + 10) * math.sqrt(rnd.random())
        g2.append(f'<circle cx="{cx + rr * math.cos(a):.0f}" cy="{cy + rr * math.sin(a):.0f}" r="4" fill="{BLUE}"/>')
    g2.append(T(cx, cy + r + 90, "18:00 downtown: 3,000 drivers → 3,000 routing pairs", 23, INK, 800, "middle"))
    figure("cell-geo-break", 1600, 640, [("sub", "".join(g1)), ("dt", "".join(g2))])


why_hex()
hier()
index_fig()
cell_geo_break()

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
