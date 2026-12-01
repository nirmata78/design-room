"""SD-47: the pictures that are not C4 views -> ./svg/ (sequences, the physical data model, a seat's lifecycle, figures).
Every C4 view (context, containers, V1 -> V4, flows, challenge zooms, recap, alternate) comes from ../workspace.dsl +
../views.json through c4-diagrams; this file never draws a box of the architecture.
Run by ref_solution.py diagrams (which renders the C4 views first, into the same folder); never clears svg/."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]                     # the repo
sys.path.insert(0, str(ROOT / ".claude/skills/reference-solution/kit"))
import seqsvg as sq                                                     # noqa: E402
import erdsvg as er                                                     # noqa: E402
from statesvg import States                                             # noqa: E402
from figsvg import budget_bar, svgdoc, T, R, L                          # noqa: E402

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


# challenge 1 mechanism: sorted FOR UPDATE NOWAIT + conditional UPDATE with lazy expiry + fast 409 bitmap
seq("seq-claim",
    [("fa", "Fan A", "person"), ("fb", "Fan B", "person"), ("inv", "Inventory service", "container"), ("db", "Booking DB", "db")],
    [("m", "fa", "inv", "POST /holds [101, 102], Idempotency-Key: k-a1"),
     ("m", "inv", "db", "SELECT 101, 102 ORDER BY seat_id FOR UPDATE NOWAIT"),
     ("m", "fb", "inv", "POST /holds [102, 103] (same millisecond)"),
     ("m", "inv", "db", "SELECT 102, 103 FOR UPDATE NOWAIT → lock busy"),
     ("r", "inv", "fb", "409 Conflict + fresh 6.25 KB bitmap (8 ms)", dict(hl=True)),
     ("m", "inv", "db", "UPDATE state=HELD, token=901 WHERE AVAIL or expired"),
     ("m", "inv", "db", "INSERT hold + outbox 'SeatsHeld', COMMIT"),
     ("r", "inv", "fa", "201 Created: hold h-77, token 901, +5 min", dict(hl=True))], size=25, row=48, width=1680)

# challenge 2 mechanism: fenced freeze before PSP call, 202 Accepted, timeout -> UNKNOWN, webhook/reconciler race
seq("seq-payment",
    [("fa", "Fan A", "person"), ("ord", "Order service", "container"), ("inv", "Inventory service", "container"),
     ("psp", "Payment provider", "ext")],
    [("m", "fa", "ord", "POST /orders {hold: h-77, token: 901}"),
     ("m", "ord", "inv", "freeze h-77 (token=901): PAYMENT_PENDING +10m", dict(hl=True)),
     ("r", "ord", "fa", "202 Accepted: order o-55, AUTHORIZING"),
     ("m", "ord", "psp", "authorize(psp_key=o-55, 10 s timeout)"),
     ("n", "ord", "ord", "10 s timeout → state = UNKNOWN (frozen)", "amber"),
     ("m", "ord", "psp", "reconciler: GET /charges?key=o-55"),
     ("m", "psp", "ord", "webhook: charge.authorized (key=o-55)", dict(kind="async")),
     ("n", "ord", "inv", "first answer moves UNKNOWN -> CONFIRMING", "blue"),
     ("m", "ord", "inv", "sell(o-55, token=901) + INSERT ticket", dict(hl=True)),
     ("m", "ord", "psp", "capture(psp_key=o-55)", dict(kind="async"))], size=26, row=45, width=1680)

# challenge 4 mechanism: outbox -> Kafka offset -> 1 Hz 6.25 KB bitmap -> HTTP 304
seq("seq-seatmap",
    [("inv", "Inventory service", "container"), ("db", "Booking DB", "db"), ("bus", "Seat event log", "queue"),
     ("map", "Seat-map cache", "db"), ("br", "Shopper browser", "person")],
    [("m", "inv", "db", "claim commits seat 102 + outbox row"),
     ("m", "db", "bus", "relay publishes SeatsHeld (offset 815)", dict(kind="async")),
     ("m", "bus", "map", "builder flips bit 102, writes v=815 (1 Hz)", dict(kind="async", hl=True)),
     ("m", "br", "map", "GET /availability?v=812"),
     ("r", "map", "br", "200 OK: X-Map-Version: 815 + 6.25 KB"),
     ("m", "br", "map", "2 s later: GET /availability?v=815"),
     ("r", "map", "br", "304 Not Modified (0 B body)", dict(hl=True))], size=25, row=50, width=1680)


# ── the physical data model ──
e = er.ERD(1620, 745, size=26)
e.entity("es", 30, 26, 490, "event_seat", [
    ("event_id, seat_id", "int, i16", "PK"),
    ("state", "text", ""),
    ("hold_id", "uuid", "FK"),
    ("token, expires_at", "i64, ts", "IX"),
    ("order_id", "uuid", "")],
    kind="focus", caption="seat_id 0..49999 = bit index")
e.entity("hd", 570, 26, 490, "hold", [
    ("hold_id", "uuid", "PK"),
    ("event_id", "int", "IX"),
    ("user_key", "text", "UQ"),
    ("seat_ids", "i16[]", ""),
    ("token, expires_at", "i64, ts", "")],
    caption="unique user+key: retry returns hold")
e.entity("ox", 1110, 26, 480, "outbox", [
    ("id", "bigint", "PK"),
    ("event_id", "int", "IX"),
    ("hold_id", "uuid", "FK"),
    ("type", "text", ""),
    ("payload", "jsonb", "")],
    caption="commits with seat; relayed in order")

y2 = e.below("es", "hd", "ox", gap=32)
e.entity("od", 80, y2, 680, "orders", [
    ("order_id", "uuid", "PK"),
    ("hold_id", "uuid", "FK"),
    ("token", "bigint", ""),
    ("state, psp_key", "text", "UQ")],
    caption="1 order per hold; unique psp_key")
e.entity("tk", 860, y2, 680, "ticket", [
    ("ticket_id", "uuid", "PK"),
    ("order_id", "uuid", "FK"),
    ("event_id, seat_id", "int, i16", "UQ"),
    ("issued_at", "ts", "")],
    caption="2nd guard: UNIQUE (event_id, seat_id)")

e.rel("es", "hd", "N", "1", src="r:@hold_id", dst="l:@hold_id", via="elbow")
e.rel("ox", "hd", "N", "1", src="l:@hold_id", dst="r:@hold_id", via="elbow")
e.rel("od", "es", "1", "N", src="t:0.3", dst="b:0.4")
e.rel("tk", "od", "N", "1", src="l:@order_id", dst="r:@order_id", via="elbow")
e.legend()
e.save(OUT / "erd-physical.svg", order=["es", "hd", "ox", "od", "tk"])


# ── the lifecycle of one seat and its payment (challenges 1, 2) ──
m = States(1640, 600, box=(330, 140), size=28)
m.state("av", 40, 60, "Available", "bit = 1 in bitmap")
m.start("av")
m.state("hd", 450, 60, "Held", "5 min TTL + token")
m.go("av", "hd", "NOWAIT claim")
m.state("pp", 860, 60, "Payment pending", "frozen +10 min")
m.go("hd", "pp", "fenced freeze")
m.state("sd", 1270, 60, "Sold", "ticket row issued", kind="final")
m.go("pp", "sd", "PSP authorized")
m.state("uk", 860, 400, "Unknown", "PSP timed out", kind="warn")
m.go("pp", "uk", "10 s timeout")
m.go("uk", "sd", "webhook / poll OK")
m.state("ex", 450, 400, "Released", "back to available")
m.go("hd", "ex", "lazy or sweeper")
m.go("uk", "ex", "declined or voided")
m.save(OUT / "state-seat.svg")


# ── figures ──
def hook():
    """The 20:1 contention funnel: 1,000,000 fans at the door -> 10,000 shoppers inside -> 20,000 winning orders (2 %)."""
    p = [T(40, 50, "One stadium sale: 98 % leave without a ticket, so the design converts a stampede into a stream", 27, INK, 800)]
    stages = [
        ("At the door", "1,000,000", "fans in 60 s: 100,000 polls/s collapsed by a 1 s CDN cache to ~200/s", RED, "#fce8e6"),
        ("In the shop", "10,000", "active shoppers (Little's law: 2,000/min); 6.25 KB bitmap off the DB", AMBER, "#fef7e0"),
        ("At the database", "20,000 orders", "50,000 seats (~2.5 each) = 2 % win; ~50 atomic claims/s on PostgreSQL", GREEN, "#e6f4ea")]
    for i, (name, n, note, col, fill) in enumerate(stages):
        x = 60 + i * 510
        p += [R(x, 100, 470, 260, fill, col, rx=14), T(x + 24, 152, name, 30, col, 800), T(x + 24, 220, n, 46, INK, 800)]
        words, line, ys = note.split(), "", 278
        for w_ in words:
            if len(line) + len(w_) > 36: p.append(T(x + 24, ys, line, 22, INK, 500)); line, ys = w_, ys + 30
            else: line = (line + " " + w_).strip()
        p.append(T(x + 24, ys, line, 22, INK, 500))
        if i < 2: p.append(f'<path d="M{x+480},230 l22,0" stroke="{GREY}" stroke-width="3" marker-end="url(#ar)"/>')
    p.insert(0, f'<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0,1 L10,5 L0,9 z" fill="{GREY}"/></marker></defs>')
    p += [L(60, 420, 1540, 420, BLUE, 4),
          T(60, 462, "two invariants on every seat: never sold twice (S1-no-double-sale), never stuck in limbo (L1-no-seat-in-limbo)", 23, BLUE, 800)]
    (OUT / "hook.svg").write_text(svgdoc(1600, 490, "".join(p)))


hook()
budget_bar(OUT / "budget.svg", [
    ("edge + JWT", 35, "edge"),
    ("NOWAIT claim", 40, "data"),
    ("outbox commit", 25, "data"),
    ("response", 20, "service")],
    total=300, unit="ms", title="Hold request latency budget, worst case (initial target p99 300 ms; 180 ms spare)")
print(sorted(p.name for p in OUT.glob("*.svg")))
