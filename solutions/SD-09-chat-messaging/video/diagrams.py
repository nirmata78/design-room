"""SD-09: the pictures that are not C4 views -> ./svg/ (sequences, Chen & staged physical ERDs, state machine, figures).
Every C4 view comes from ../workspace.dsl + ../views.json through c4-diagrams; this file never draws an architecture box.
Run by ref_solution.py diagrams (which renders the C4 views first, into the same folder); never clears svg/."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / ".claude/skills/reference-solution/kit"))
import seqsvg as sq                                                     # noqa: E402
import erdsvg as er                                                     # noqa: E402
from statesvg import States                                             # noqa: E402
from figsvg import budget_bar, svgdoc, T, R                             # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent / "svg"; OUT.mkdir(exist_ok=True)
INK, RED, GREEN, BLUE, GREY, AMBER = "#202124", "#ea4335", "#34a853", "#4285f4", "#5f6368", "#fbbc05"


def seq(name, parts, steps, size=22, row=54, width=1680):
    q = sq.Seq(width, size=size, row=row)
    for p in parts: q.part(*p)
    for st in steps:
        k = st[0]
        if k == "m": q.msg(st[1], st[2], st[3], **(st[4] if len(st) > 4 else {}))
        elif k == "r": q.ret(st[1], st[2], st[3], **(st[4] if len(st) > 4 else {}))
        elif k == "n": q.note(st[1], st[2], st[3], *(st[4:5]))
    q.save(OUT / f"{name}.svg")


# ── Chapter 1: hook figure & mailbox-cursor primer figure ──
def draw_hook():
    els = [
        R(40, 40, 500, 320, "#e8f0fe", BLUE, sw=2, rx=16),
        T(290, 130, "100 M", size=72, w=800, fill=BLUE, anchor="middle"),
        T(290, 195, "concurrent WebSockets", size=26, w=700, fill=INK, anchor="middle"),
        T(290, 245, "~2 TB RAM · ~200–300 gateways", size=22, fill=GREY, anchor="middle"),
        T(290, 295, "500 k drop if one host dies", size=22, fill=RED, anchor="middle"),

        R(590, 40, 500, 320, "#fef7e0", AMBER, sw=2, rx=16),
        T(840, 130, "1 M / s", size=72, w=800, fill="#b06000", anchor="middle"),
        T(840, 195, "peak messages", size=26, w=700, fill=INK, anchor="middle"),
        T(840, 245, "~21.6 PB over 5 years (3x)", size=22, fill=GREY, anchor="middle"),
        T(840, 295, "zero loss after ACK; zero dups", size=22, fill=INK, anchor="middle"),

        R(1140, 40, 500, 320, "#fce8e6", RED, sw=2, rx=16),
        T(1390, 130, "100 M / s", size=72, w=800, fill=RED, anchor="middle"),
        T(1390, 195, "naive group read receipts", size=26, w=700, fill=INK, anchor="middle"),
        T(1390, 245, "1,000 members x 999 x 100 msg/s", size=22, fill=GREY, anchor="middle"),
        T(1390, 295, "100x the entire message rate", size=22, fill=RED, anchor="middle"),

        R(200, 410, 1280, 110, "#e6f4ea", GREEN, sw=2, rx=14),
        T(840, 460, "Start from the mailbox, not the socket", size=32, w=800, fill="#137333", anchor="middle"),
        T(840, 500, "Durable sequenced log + per-device cursors unify online push, offline sync, and 5 devices.", size=22, fill=INK, anchor="middle"),
    ]
    (OUT / "fig-hook.svg").write_text(svgdoc(1680, 560, "".join(els)))


def draw_primer_mailbox():
    els = [
        R(60, 50, 1560, 160, "#e8f0fe", BLUE, sw=2, rx=14),
        T(95, 92, "Shared conversation log  (conv_id = c-700)", size=26, w=700, fill=BLUE),
        R(95, 115, 290, 72, "#ffffff", BLUE, sw=2, rx=10),
        T(240, 146, "seq 41 · Alice", size=22, w=700, fill=INK, anchor="middle"),
        T(240, 174, "\"Dinner at 7?\"", size=20, fill=GREY, anchor="middle"),
        R(415, 115, 290, 72, "#ffffff", BLUE, sw=2, rx=10),
        T(560, 146, "seq 42 · Bob", size=22, w=700, fill=INK, anchor="middle"),
        T(560, 174, "\"On my way\"", size=20, fill=GREY, anchor="middle"),
        R(735, 115, 290, 72, "#fef7e0", AMBER, sw=2, rx=10),
        T(880, 146, "seq 43 · Carol", size=22, w=700, fill=INK, anchor="middle"),
        T(880, 174, "\"Bringing dessert\"", size=20, fill=GREY, anchor="middle"),
        R(1055, 115, 290, 72, "#e6f4ea", GREEN, sw=2, rx=10),
        T(1200, 146, "seq 44 · Alice", size=22, w=700, fill=INK, anchor="middle"),
        T(1200, 174, "\"Table is ready\"", size=20, fill=GREY, anchor="middle"),
        T(1480, 158, "append ->", size=24, w=700, fill=BLUE, anchor="middle"),

        R(60, 265, 740, 180, "#e6f4ea", GREEN, sw=2, rx=14),
        T(95, 310, "Bob's phone (online · WebSocket)", size=26, w=700, fill="#137333"),
        T(95, 355, "cursor: delivered_seq = 44, read_seq = 44", size=22, fill=INK),
        T(95, 398, "Receives seq 44 via live push in < 500 ms -> advances cursor.", size=21, fill=GREY),

        R(880, 265, 740, 180, "#fef7e0", AMBER, sw=2, rx=14),
        T(915, 310, "Bob's laptop (offline 2 hours -> reconnects)", size=26, w=700, fill="#b06000"),
        T(915, 355, "cursor: delivered_seq = 41  ->  SYNC { c-700: 41 }", size=22, fill=INK),
        T(915, 398, "Streams seq 42, 43, 44 in exact order -> converges to 44.", size=21, fill=GREY),

        R(60, 480, 1560, 70, "#f8f9fa", GREY, sw=1.5, rx=10),
        T(840, 524, "Same log, same seq, same cursor advance: WebSocket push is only an early-delivery optimisation.", size=24, w=700, fill=INK, anchor="middle"),
    ]
    (OUT / "fig-primer-mailbox.svg").write_text(svgdoc(1680, 580, "".join(els)))


# ── Chapter 2: latency budget bar ──
def draw_budget():
    budget_bar(
        OUT / "fig-budget.svg",
        [
            ("Client -> GW (WS)", 60, "edge"),
            ("Seq + ScyllaDB quorum", 90, "service"),
            ("Kafka + Redis lookup", 60, "cache"),
            ("GW -> Recipient (WS)", 90, "data"),
        ],
        total=500,
        unit="ms",
        spare="Spare (GC, AZ, mobile)",
        title="Online delivery latency budget: 500 ms p99 target (300 ms allocated, 200 ms spare)",
    )


# ── Chapter 3.1: Journeys ──
seq("seq-j1-send",
    [("al", "Alice's phone", "person"), ("gw", "Chat gateway", "container"),
     ("ms", "Message service", "container"), ("db", "Message store", "db")],
    [("m", "al", "gw", "SEND { conv_id: c-700, client_msg_id: m-91, body }"),
     ("m", "gw", "ms", "Route(c-700, m-91, body)"),
     ("m", "ms", "db", "Append(c-700, seq=42, m-91, body) [LOCAL_QUORUM]"),
     ("r", "db", "ms", "Durable OK"),
     ("r", "ms", "gw", "ACK { client_msg_id: m-91, seq: 42, server_ts }"),
     ("r", "gw", "al", "ACK -> show single check (sent)", dict(hl=True))])

seq("seq-j2-deliver-sync",
    [("db", "Message store", "db"), ("gw", "Chat gateway", "container"),
     ("ph", "Bob's phone (online)", "person"), ("lp", "Bob's laptop (offline)", "person")],
    [("m", "gw", "ph", "MSG { conv_id: c-700, seq: 42, sender: Alice, body }"),
     ("r", "ph", "gw", "RECEIPT { conv_id: c-700, type: delivered, up_to_seq: 42 }"),
     ("n", "lp", "lp", "Laptop wakes up 2 hours later (local cursor = 41)", "amber"),
     ("m", "lp", "gw", "SYNC { device_id: d-2, cursors: { c-700: 41 } }"),
     ("m", "gw", "db", "Read c-700 WHERE seq > 41"),
     ("r", "db", "lp", "MSG seq=42, 43, 44 -> LIVE", dict(hl=True))])

seq("seq-j3-receipt-hist",
    [("ph", "Bob's phone", "person"), ("gw", "Chat gateway", "container"),
     ("rc", "Receipt & sync svc", "container"), ("db", "Message store", "db")],
    [("m", "ph", "gw", "RECEIPT { conv_id: c-700, type: read, up_to_seq: 44 }"),
     ("m", "gw", "rc", "Advance read_seq(Bob, phone, c-700) = 44"),
     ("m", "rc", "db", "Update device_cursors + notify sender (1:1)"),
     ("n", "ph", "ph", "Bob scrolls up past local cache", "blue"),
     ("m", "ph", "rc", "GET /v1/conversations/c-700/messages?before_seq=41&limit=50"),
     ("r", "db", "ph", "200 OK { items: [seq 40 .. 1], next_before_seq }")])


# ── Chapter 3.2: Conceptual Chen ERD ──
def draw_chen():
    c = er.Chen(1600, 660, size=22)
    c.entity("u", 200, 260, "USER")
    c.entity("c", 790, 260, "CONVERSATION")
    c.entity("m", 1380, 260, "MESSAGE")
    c.entity("d", 200, 520, "DEVICE")
    c.entity("cur", 790, 520, "CURSOR")
    c.rel("mem", 495, 260, "MEMBER OF")
    c.rel("app", 1085, 260, "APPENDS")
    c.rel("own", 200, 390, "OWNS")
    c.rel("trk", 495, 520, "TRACKS")
    c.rel("for", 790, 390, "FOR")
    c.attr("uid", 200, 110, "user_id", of="u", key=True)
    c.attr("cid", 790, 110, "conv_id", of="c", key=True)
    c.attr("seq", 1290, 110, "seq", of="m", key=True)
    c.attr("body", 1470, 110, "body", of="m")
    c.link("u", "mem", "M"); c.link("mem", "c", "N (<=1k)")
    c.link("c", "app", "1"); c.link("app", "m", "N", total=True)
    c.link("u", "own", "1"); c.link("own", "d", "N (<=5)")
    c.link("d", "trk", "1"); c.link("trk", "cur", "N")
    c.link("c", "for", "1"); c.link("for", "cur", "N")
    c.note(990, 470, 560, "Every conversation appends messages in one strict seq order (S3-per-conv-total-order)")
    c.legend(990, 565, size=18, rows=["rect", "dia", "key", "dbl"])
    c.save(OUT / "erd-concept.svg", order=["u", "c", "mem", "m", "app", "d", "own", "cur", "trk", "for"])


# ── Chapter 3.3 & Chapter 4: Staged Physical ERD ──
def draw_erds():
    d = er.ERD(1600, 760, size=22, stages=("3a", "3b", "C1", "C2", "C3"))
    # Row 1: conversations, messages (hinge/focus), conv_sequencer (C1)
    d.entity("conversations", 20, 20, 420, "conversations", [
        ("conv_id", "uuid", "PK"),
        ("type", "dm | group", ""),
        ("member_count", "int", ""),
        ("created_at", "timestamp", ""),
    ])
    d.entity("messages", 500, 20, 500, "messages", [
        ("conv_id", "uuid", "PK"),
        ("seq", "bigint DESC", "CK"),
        ("sender_id", "uuid", ""),
        ("body", "text", ""),
        ("server_ts", "timestamp", ""),
        ("client_msg_id", "uuid", "UK", "C1"),
        ("edited_at", "timestamp?", "", "C2"),
        ("deleted_at", "timestamp?", "", "C2"),
    ], kind="focus")
    d.entity("conv_sequencer", 1060, 20, 510, "conv_sequencer", [
        ("conv_id", "uuid", "PK"),
        ("last_seq", "bigint", ""),
        ("raft_term", "bigint", ""),
        ("dedup_window", "map<id,seq>", ""),
    ], kind="redis", since="C1")

    y2 = d.below("conversations", "messages", "conv_sequencer", gap=44)
    # Row 2: device_cursors, session_registry, inbox_index (C2), group_read_counts (C3)
    d.entity("device_cursors", 20, y2, 370, "device_cursors", [
        ("user_id", "uuid", "PK"),
        ("device_id", "uuid", "CK"),
        ("conv_id", "uuid", "CK"),
        ("delivered_seq", "bigint", ""),
        ("read_seq", "bigint", ""),
    ], since="3b")
    d.entity("session_registry", 425, y2, 355, "session_registry", [
        ("user_id", "uuid", "PK"),
        ("device_id", "uuid", "CK"),
        ("gateway_id", "text", ""),
        ("ttl_at", "60 s TTL", ""),
    ], kind="redis", since="3b")
    d.entity("inbox_index", 815, y2, 365, "inbox_index", [
        ("user_id", "uuid", "PK"),
        ("updated_at", "ts DESC", "CK"),
        ("conv_id", "uuid", ""),
        ("last_seq", "bigint", ""),
    ], since="C2")
    d.entity("group_read_counts", 1215, y2, 355, "group_read_counts", [
        ("conv_id", "uuid", "PK"),
        ("seq", "bigint", "CK"),
        ("read_count", "counter", ""),
        ("updated_at", "timestamp", ""),
    ], since="C3")

    d.rel("conversations", "messages", "1", "N", src="r:@conv_id", dst="l:@conv_id", via="elbow")
    d.rel("messages", "conv_sequencer", "N", "1", src="r:@conv_id", dst="l:@conv_id", via="elbow")
    d.rel("device_cursors", "session_registry", "1", "0..1", src="r:@device_id", dst="l:@device_id", via="elbow")
    d.rel("session_registry", "inbox_index", "N", "N", src="r:@user_id", dst="l:@user_id", via="elbow")
    d.rel("inbox_index", "group_read_counts", "N", "0..1", src="r:@conv_id", dst="l:@conv_id", via="elbow")
    d.legend()

    d.save(OUT / "erd-3a.svg", upto="3a",
           order=["conversations", ("messages.conv_id", "messages.seq"),
                  ("messages.sender_id", "messages.body", "messages.server_ts")])
    d.save(OUT / "erd-3b.svg", upto="3b", reveal="new",
           order=["device_cursors", "session_registry"])
    d.save(OUT / "erd-c1.svg", upto="C1", reveal="new",
           order=["messages.client_msg_id", "conv_sequencer"])
    d.save(OUT / "erd-c2.svg", upto="C2", reveal="new",
           order=["inbox_index", ("messages.edited_at", "messages.deleted_at")])
    d.save(OUT / "erd-c3.svg", upto="C3", reveal="new",
           order=["group_read_counts"])
    d.save(OUT / "erd-physical.svg", reveal="none")


# ── Chapter 3.3: Message lifecycle state machine ──
def draw_lifecycle():
    m = States(1640, 560, box=(330, 140), size=28)
    m.state("pend", 40, 60, "Pending", "local client_msg_id")
    m.start("pend")
    m.state("sent", 450, 60, "Sent (✓)", "durable seq + ACK")
    m.go("pend", "sent", "quorum ACK")
    m.state("deliv", 860, 60, "Delivered (✓✓)", "device cursor >= seq")
    m.go("sent", "deliv", "MSG or SYNC")
    m.state("read", 1270, 60, "Read (✓✓ blue)", "read_seq >= seq", kind="final")
    m.go("deliv", "read", "READ upToSeq")
    m.state("ret", 450, 380, "Retry", "ACK lost / timeout", kind="warn")
    m.go("pend", "ret", "no ACK", bend=50)
    m.go("ret", "pend", "same ID", bend=-110)
    m.save(OUT / "state-lifecycle.svg")


# ── Chapter 4: Challenge 1 traces, runner-ups, and mechanism ──
seq("seq-c1-race",
    [("al", "Alice", "person"), ("pa", "Msg pod A", "container"), ("db", "Message store", "db"),
     ("pb", "Msg pod B", "container"), ("bo", "Bob", "person")],
    [("m", "al", "pa", "SEND c-700 'Hi' (18:00:00.100)"),
     ("m", "bo", "pb", "SEND c-700 'Yo' (18:00:00.105)"),
     ("m", "pa", "db", "SELECT MAX(seq) -> 41"),
     ("m", "pb", "db", "SELECT MAX(seq) -> 41 (stale!)", dict(hl=True)),
     ("m", "pa", "db", "INSERT (c-700, seq=42, 'Hi')"),
     ("m", "pb", "db", "INSERT (c-700, seq=42, 'Yo') -> overwrites Alice!", dict(hl=True)),
     ("n", "al", "bo", "Lost ACK retry without dedup creates duplicate seq=43", "red")])

seq("seq-ru1-how",
    [("al", "Alice", "person"), ("pa", "Msg pod A", "container"),
     ("pb", "Msg pod B", "container"), ("db", "Message store", "db")],
    [("m", "al", "pa", "SEND c-700 'Hi'"),
     ("n", "pa", "pa", "Mint Snowflake ID 900100 (pod A clock)", "blue"),
     ("m", "pa", "db", "INSERT (c-700, id=900100, 'Hi')"),
     ("r", "db", "pa", "ACK id=900100"),
     ("m", "pb", "db", "INSERT (c-700, id=900095, 'Yo') (pod B clock 5 ms behind)")])

seq("seq-ru1-breaks",
    [("pa", "Msg pod A (+5 ms)", "container"), ("pb", "Msg pod B (-5 ms)", "container"),
     ("db", "Message store", "db"), ("lp", "Carol's laptop", "person")],
    [("m", "pa", "db", "Write id=900100 ('Hi') at t=00.100"),
     ("m", "lp", "db", "SYNC WHERE id > 900000 -> gets 900100; cursor = 900100"),
     ("m", "pb", "db", "Write id=900095 ('Yo') arrives at t=00.108 (clock skew)", dict(hl=True)),
     ("m", "lp", "db", "Next SYNC WHERE id > 900100 -> 0 rows!"),
     ("n", "db", "lp", "id=900095 is permanently skipped by Carol's cursor", "red"),
     ("n", "pa", "db", "At ~86% colliding windows in a hot group, clock skew silently drops messages", "blue")])

seq("seq-ru2-how",
    [("al", "Alice", "person"), ("ms", "Msg service", "container"),
     ("rs", "Redis sequencer", "db"), ("db", "Message store", "db")],
    [("m", "al", "ms", "SEND c-700, client_msg_id=m-91"),
     ("m", "ms", "rs", "INCR seq:c-700"),
     ("r", "rs", "ms", "42"),
     ("m", "ms", "db", "INSERT (c-700, seq=42, m-91)"),
     ("r", "db", "al", "ACK seq=42")])

seq("seq-ru2-breaks",
    [("ms", "Msg service", "container"), ("rp", "Redis primary", "db"),
     ("rr", "Redis replica", "db"), ("db", "Message store", "db")],
    [("m", "ms", "rp", "INCR seq:c-700 -> 42 (acked before async repl)"),
     ("m", "ms", "db", "Write (c-700, seq=42, 'Hi') -> ACK Alice"),
     ("n", "rp", "rr", "Redis primary dies; replica promoted at seq=41", "amber"),
     ("m", "ms", "rr", "INCR seq:c-700 -> 42 AGAIN!", dict(hl=True)),
     ("m", "ms", "db", "Write (c-700, seq=42, 'Yo') -> overwrites Alice's acked message", dict(hl=True)),
     ("n", "ms", "db", "Breaks S1-no-loss-after-ack and S3-per-conv-total-order under ~86% hot-group contention", "red")])

seq("seq-c1-fix",
    [("al", "Alice", "person"), ("ld", "Raft leader (c-700)", "container"),
     ("fl", "Raft followers", "container"), ("db", "Message store", "db")],
    [("m", "al", "ld", "SEND (c-700, client_msg_id=m-91, 'Hi')"),
     ("n", "ld", "ld", "Check dedup_window[m-91] -> miss -> propose seq=42", "blue"),
     ("m", "ld", "fl", "AppendEntries(term=7, seq=42, m-91)"),
     ("r", "fl", "ld", "Quorum committed (2/3)"),
     ("m", "ld", "db", "Write (c-700, seq=42, m-91) [LOCAL_QUORUM]"),
     ("r", "ld", "al", "ACK { seq: 42 } (if lost, retry m-91 hits dedup -> returns 42)", dict(hl=True))])


# ── Chapter 4: Challenges 2, 3, 4, 5 traces & fixes ──
seq("seq-c2-fanout",
    [("al", "Alice", "person"), ("ms", "Message service", "container"),
     ("db", "Message store", "db"), ("gw", "300 Gateways", "container")],
    [("m", "al", "ms", "SEND to 1,000-member group g-900"),
     ("m", "ms", "db", "Write 1,000 inbox copies -> 100 k writes/s for ONE group", dict(hl=True)),
     ("m", "ms", "gw", "Sync loop: 1,000 gateway RPCs before ACK"),
     ("n", "al", "gw", "Sender ACK stalls > 2 s; Edit requires 1,000 row updates", "red")])

seq("seq-c3-receipts",
    [("gr", "1,000 members", "person"), ("gw", "Chat gateways", "container"),
     ("dl", "Delivery workers", "container")],
    [("m", "gr", "gw", "1,000 members open g-900 within 10 s"),
     ("m", "gr", "gw", "1,000 READ frames for seq=42"),
     ("m", "gw", "dl", "Fan out each READ to 999 other members"),
     ("r", "dl", "gw", "999,000 receipt frames for ONE message!", dict(hl=True)),
     ("n", "gr", "dl", "At 100 msg/s = 100 M frames/s: real chat messages starve", "red")])

seq("seq-c4-storm",
    [("cl", "500 k clients", "person"), ("lb", "Layer-4 NLB", "container"),
     ("gw", "Surviving GWs", "container"), ("rc", "Receipt & sync svc", "container")],
    [("n", "gw", "gw", "Gateway #42 crashes -> 500 k WebSockets drop at t=0", "red"),
     ("m", "cl", "lb", "500 k immediate reconnects in 5 s = 100 k TLS/s", dict(hl=True)),
     ("m", "lb", "gw", "CPU pins at 100% on TLS handshakes"),
     ("m", "gw", "rc", "100 k full SYNC queries/s hit ScyllaDB", dict(hl=True)),
     ("n", "cl", "rc", "Cascading overload knocks out surviving gateways", "red")])

seq("seq-c4-fix",
    [("cl", "500 k clients", "person"), ("gw", "Surviving GWs", "container"),
     ("rc", "Receipt & sync svc", "container")],
    [("n", "cl", "cl", "Jittered backoff [0..60 s] -> ~8.3 k reconnects/s", "green"),
     ("m", "cl", "gw", "TLS 1.3 session resumption (1-RTT, low CPU)"),
     ("m", "cl", "rc", "SYNC { cursors } -> token-bucket admission control"),
     ("r", "rc", "cl", "Stream only changed convs (delta > cursor), newest 20 first", dict(hl=True)),
     ("n", "gw", "rc", "Zero message loss; surviving fleet stays under 50% CPU", "blue")])

seq("seq-c5-silent",
    [("al", "Alice", "person"), ("ms", "Message service", "container"),
     ("kf", "Kafka (conv_id)", "db"), ("dl", "Delivery workers", "container"),
     ("bo", "Bob (online)", "person")],
    [("m", "al", "ms", "SEND c-700 -> ACK in 80 ms (HTTP/ACK metrics 99.99% green)"),
     ("m", "ms", "kf", "Publish event seq=42"),
     ("n", "kf", "dl", "Delivery consumer group lags 12 s after a bad deploy", "red"),
     ("m", "dl", "bo", "MSG arrives 12 s late (24x over 500 ms SLO)", dict(hl=True)),
     ("n", "al", "bo", "Dashboards show green CPU and 0% 5xx while users complain", "amber")])


draw_hook()
draw_primer_mailbox()
draw_budget()
draw_chen()
draw_erds()
draw_lifecycle()
print("diagrams.py ok")
