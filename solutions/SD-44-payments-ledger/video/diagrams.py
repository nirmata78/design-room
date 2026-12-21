"""SD-44: the pictures that are not C4 views -> ./svg/ (sequences, the data model, lifecycles, figures).
Every C4 view (context, containers, V1 -> V5, flows, challenge zooms, runner-ups, recap, alternate) comes from
../workspace.dsl + ../views.json through c4-diagrams; this file never draws a box of the architecture.
Run by ref_solution.py diagrams (which renders the C4 views first, into the same folder); never clears svg/."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]                     # the repo
sys.path.insert(0, str(ROOT / ".claude/skills/reference-solution/kit"))
import seqsvg as sq                                                     # noqa: E402
import erdsvg as er                                                     # noqa: E402
from statesvg import States                                             # noqa: E402
from figsvg import budget_bar, svgdoc, T, R, L                          # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent / "svg"; OUT.mkdir(exist_ok=True)
INK, RED, GREEN, BLUE, GREY, AMBER = "#202124", "#ea4335", "#34a853", "#4285f4", "#5f6368", "#fbbc05"
HL = dict(hl=True)
ASYNC = dict(kind="async")


# ── sequences ──
def seq(name, parts, steps, size=25, row=52, width=1680):
    q = sq.Seq(width, size=size, row=row)
    for p in parts: q.part(*p)
    for st in steps:
        k = st[0]
        if k == "m": q.msg(st[1], st[2], st[3], **(st[4] if len(st) > 4 else {}))
        elif k == "r": q.ret(st[1], st[2], st[3], **(st[4] if len(st) > 4 else {}))
        elif k == "n": q.note(st[1], st[2], st[3], *(st[4:5]))
    q.save(OUT / f"{name}.svg")


MERCH = ("m", "Merchant app", "person")
PAY   = ("p", "Payment service", "container")
DB    = ("db", "Ledger database", "db")
ADP   = ("a", "Processor adapter", "container")
PROC  = ("pr", "Card processor", "ext")
INQ   = ("iq", "Inquiry job", "container")
LOG   = ("lg", "Outbox & Kafka", "queue")
WH    = ("wh", "Webhook sender", "container")
REC   = ("rc", "Reconciliation", "container")
FIN   = ("fn", "Finance ops", "person")

# ── chapter 3.1: one journey per core FR ──
seq("j-pay",
    [MERCH, PAY, DB, PROC],
    [("n", "m", "m", "knows: order, $50.00 USD, token, Idempotency-Key K-9", "blue"),
     ("m", "m", "p", "POST /v1/payments (K-9, 5000, USD, tok_8a)"),
     ("m", "p", "db", "persist payment P-4401 (CREATED) in merchant shard"),
     ("m", "p", "pr", "authorise + capture $50.00 (ref A-101)"),
     ("r", "pr", "p", "captured (processor ref PR-771)", HL),
     ("m", "p", "db", "one txn: state CAPTURED + 3 zero-sum journal entries", HL),
     ("r", "p", "m", "201 Created: payment_id P-4401, status CAPTURED")])

seq("j-adjust",
    [MERCH, PAY, DB, PROC],
    [("n", "m", "m", "knows: original P-4401, $20.00 partial refund, key K-12", "blue"),
     ("m", "m", "p", "POST /v1/payments/P-4401/refunds (2000, K-12)"),
     ("m", "p", "db", "check captured 5000 - refunded 0 >= 2000"),
     ("m", "p", "pr", "refund $20.00 against PR-771"),
     ("r", "pr", "p", "refunded", HL),
     ("m", "p", "db", "append NEW balanced journal txn (never edit capture)", HL),
     ("r", "p", "m", "201 Created: refund_id R-91, remaining_minor 3000")])

seq("j-notify",
    [PAY, DB, LOG, WH, MERCH],
    [("m", "p", "db", "commit capture + outbox row E-501 together", HL),
     ("m", "db", "lg", "WAL CDC publishes E-501 in commit order", ASYNC),
     ("m", "lg", "wh", "consume E-501", ASYNC),
     ("m", "wh", "m", "POST webhook (event_id E-501, HMAC signature)", ASYNC),
     ("r", "m", "wh", "200 OK (merchant dedups by E-501)", HL),
     ("n", "p", "p", "webhook never sits inside the 2 s checkout budget", "green")])

seq("j-recon",
    [PROC, REC, DB, FIN],
    [("m", "rc", "pr", "02:00 fetch daily settlement file via SFTP"),
     ("r", "pr", "rc", "290 M lines stored raw (58 GB)", HL),
     ("m", "rc", "db", "export expected captures by attempt_ref"),
     ("n", "rc", "rc", "Spark outer join on attempt_ref (~5 min)", "blue"),
     ("m", "rc", "db", "stamp settled_at on matches; write breaks for gaps", HL),
     ("m", "fn", "rc", "triage breaks by type & owner; post reversing entries")])

# ── challenge 1 (crux): the bank timed out ──
seq("seq-c1-timeout",
    [MERCH, PAY, DB, PROC],
    [("m", "m", "p", "14:00:00.000 POST /v1/payments P-4401 $50.00"),
     ("m", "p", "pr", "14:00:00.025 capture $50.00"),
     ("n", "pr", "pr", "bank captures $50.00, ACK drops on the wire", "amber"),
     ("r", "pr", "p", "14:00:01.525 TCP read timeout (1,500 ms)", HL),
     ("n", "p", "p", "naive rule: treat timeout as decline and retry", "red"),
     ("m", "p", "pr", "14:00:01.600 retry capture $50.00 (no stable ref)"),
     ("r", "pr", "p", "14:00:01.900 captured again!", HL),
     ("n", "m", "m", "customer charged $100.00 for one $50.00 order", "red")])

# runner-up R1: fail over to a backup processor on timeout
seq("seq-ru1-how",
    [PAY, ADP, ("p1", "Processor A", "ext"), ("p2", "Backup processor B", "ext")],
    [("m", "p", "a", "capture P-4401 $50.00"),
     ("m", "a", "p1", "send to primary Processor A"),
     ("r", "p1", "a", "timeout after 1,000 ms", HL),
     ("m", "a", "p2", "immediately fail over to Processor B"),
     ("r", "p2", "a", "approved in 400 ms", HL),
     ("n", "a", "a", "fast answer inside 2 s — if A never processed it", "amber")])

seq("seq-ru1-breaks",
    [PAY, ADP, ("p1", "Processor A", "ext"), ("p2", "Backup processor B", "ext")],
    [("m", "a", "p1", "14:00:00 capture P-4401 $50.00"),
     ("n", "p1", "p1", "Processor A captures $50.00; response delayed", "amber"),
     ("r", "p1", "a", "14:00:01 timeout at adapter"),
     ("m", "a", "p2", "14:00:01 fail over P-4401 $50.00 to Processor B", HL),
     ("r", "p2", "a", "14:00:01.4 Processor B captures $50.00 too!", HL),
     ("n", "p1", "p2", "both processors settle $50.00: customer charged twice", "red"),
     ("n", "a", "a", "estimate 3: 10 timeouts/s x 50% silent = 5 double charges/s", "red")])

# runner-up R2: Redis lock + in-request retry loop
seq("seq-ru2-how",
    [MERCH, PAY, ("lk", "Lock store (Redis)", "db"), PROC],
    [("m", "m", "p", "POST /v1/payments P-4401 $50.00"),
     ("m", "p", "lk", "SET lock:P-4401 NX PX 2000"),
     ("r", "lk", "p", "OK: pod owns P-4401", HL),
     ("m", "p", "pr", "capture ref A-101 -> timeout at 1,500 ms"),
     ("m", "p", "pr", "retry inquire/capture ref A-101 in same request"),
     ("r", "pr", "p", "captured -> DEL lock -> 201 Created", HL)])

seq("seq-ru2-breaks",
    [MERCH, PAY, ("lk", "Lock store (Redis)", "db"), PROC],
    [("m", "m", "p", "14:00:00 POST P-4401 (client timeout 2,000 ms)"),
     ("m", "p", "lk", "SET lock:P-4401 NX PX 2000"),
     ("m", "p", "pr", "capture A-101 -> 1,500 ms timeout"),
     ("m", "p", "pr", "in-request retry -> hangs another 1,500 ms", HL),
     ("n", "m", "m", "14:00:02 client times out and fires retry #2", "amber"),
     ("n", "lk", "lk", "14:00:02 Redis lease expires while retry #1 is live", "amber"),
     ("n", "p", "p", "worker pool saturates + two concurrent pods act on P-4401", "red"),
     ("n", "p", "p", "estimate 4: 1,500 ms + retry breaks the 2,000 ms budget", "red")])

# challenge 1 mechanism at protocol level
seq("seq-c1-fix",
    [MERCH, PAY, DB, PROC, INQ],
    [("m", "m", "p", "POST /v1/payments P-4401 $50.00"),
     ("m", "p", "db", "TXN 1: INSERT payment_attempt (A-101, ATTEMPTING)", HL),
     ("m", "p", "pr", "capture $50.00 with attempt_ref = A-101"),
     ("r", "pr", "p", "1,500 ms timeout (ambiguous error class)"),
     ("m", "p", "db", "TXN 2: UPDATE attempt = UNKNOWN WHERE state = ATTEMPTING", HL),
     ("r", "p", "m", "202 Accepted: status UNKNOWN (inside 2 s budget)"),
     ("m", "iq", "db", "14:00:15 poll due UNKNOWNs -> A-101"),
     ("m", "iq", "pr", "GET status?ref=A-101"),
     ("r", "pr", "iq", "CAPTURED (PR-771)", HL),
     ("m", "iq", "db", "TXN 3: state CAPTURED + zero-sum journal + outbox", HL)], width=1700)

# ── challenge 2: three concurrent retries + hash mismatch ──
seq("seq-c2-retries",
    [MERCH, ("p1", "Payment pod 1", "container"), ("p2", "Payment pod 2", "container"), DB, PROC],
    [("m", "m", "p1", "14:05:00.000 POST K-9 ($50.00)"),
     ("m", "m", "p2", "14:05:00.002 retry K-9 ($50.00)"),
     ("m", "p1", "db", "SELECT * FROM idempotency WHERE key = K-9 -> 0 rows"),
     ("m", "p2", "db", "SELECT * FROM idempotency WHERE key = K-9 -> 0 rows", HL),
     ("m", "p1", "pr", "capture $50.00"),
     ("m", "p2", "pr", "capture $50.00 (second attempt!)", HL),
     ("n", "pr", "pr", "both succeed: customer charged $100.00", "red"),
     ("m", "m", "p1", "buggy client reuses K-9 with $75.00 -> silently ignored!", HL)], width=1700)

seq("seq-c2-fix",
    [MERCH, ("p1", "Payment pod 1", "container"), ("p2", "Payment pod 2", "container"), DB],
    [("m", "m", "p1", "POST K-9 ($50.00, hash H50)"),
     ("m", "m", "p2", "concurrent retry K-9 ($50.00, hash H50)"),
     ("m", "p1", "db", "INSERT idempotency_key (K-9, H50, IN_PROGRESS) -> 1 row", HL),
     ("m", "p2", "db", "INSERT idempotency_key (K-9, H50) -> unique conflict!", HL),
     ("r", "p2", "m", "409 Conflict (Retry-After: 1 s)"),
     ("n", "p1", "db", "pod 1 finishes -> UPDATE key = COMPLETED, response_body", "green"),
     ("m", "m", "p2", "client retries K-9 ($50.00) -> same hash, COMPLETED"),
     ("r", "p2", "m", "201 Created (stored response, Idempotency-Replayed: true)", HL),
     ("m", "m", "p2", "client reuses K-9 with $75.00 (hash H75 != H50)"),
     ("r", "p2", "m", "422 Unprocessable Entity (key reused with different body)", HL)], width=1700)

# ── challenge 3: crash between ledger commit and event publish ──
seq("seq-c3-crash",
    [PAY, DB, LOG, MERCH],
    [("m", "p", "db", "BEGIN; state = CAPTURED; INSERT 3 journal entries; COMMIT", HL),
     ("n", "p", "p", "1 ms later: pod OOM-killed before kafka.produce()", "red"),
     ("n", "lg", "lg", "event payment.captured never reaches Kafka", "amber"),
     ("n", "m", "m", "merchant never notified: order cancelled, card charged", "red")])

seq("seq-c3-fix",
    [PAY, DB, LOG, WH, MERCH],
    [("m", "p", "db", "BEGIN; CAPTURED + journal entries + outbox_event E-501; COMMIT", HL),
     ("n", "p", "p", "pod crashes 1 ms later: outbox row is already durable", "green"),
     ("m", "db", "lg", "Debezium tails PostgreSQL WAL slot -> Kafka (commit order)", ASYNC),
     ("m", "lg", "wh", "Webhook sender reads E-501", ASYNC),
     ("m", "wh", "m", "POST webhook (E-501, X-Webhook-Signature HMAC)", ASYNC),
     ("r", "m", "wh", "200 OK (at-least-once; merchant dedups on E-501)", HL)], width=1700)

# ── challenge 4: hot merchant at 5,000/s ──
seq("seq-c4-hot",
    [("m1", "Flash sale (5,000/s)", "person"), PAY, DB],
    [("m", "m1", "p", "t=0.0 ms: 5,000 captures/s for Merchant M-1"),
     ("m", "p", "db", "naive: UPDATE account SET balance = balance + 9700 WHERE id = M-1", HL),
     ("n", "db", "db", "row lock held ~1.5 ms -> max ~670 updates/s", "amber"),
     ("n", "db", "db", "4,330/s wait in lock queue -> p99 explodes past 2,000 ms", "red"),
     ("n", "p", "p", "estimate 2: 7.5x over one row lock's ceiling", "red")])

# ── challenge 5: 999,998 vs 1,000,000 ──
seq("seq-c5-mismatch",
    [PROC, REC, DB, FIN],
    [("m", "rc", "pr", "02:00 settlement file: total $999,998 (290 M lines)"),
     ("m", "rc", "db", "ledger daily total: $1,000,000"),
     ("n", "rc", "rc", "naive total check: $2 gap — which of 290 M rows?", "red"),
     ("n", "rc", "rc", "worse: +$100 missing & -$100 duplicate look '$0 diff'!", "red"),
     ("n", "fn", "fn", "spreadsheet triage fails; late chargeback arrives Day 90", "amber")])

seq("seq-c5-fix",
    [PROC, REC, DB, FIN],
    [("m", "rc", "pr", "store raw SFTP file unchanged (checksum verified)"),
     ("m", "rc", "db", "export expected settled captures by attempt_ref"),
     ("n", "rc", "rc", "Spark outer join by attempt_ref (290 M lines in ~5 min)", "blue"),
     ("m", "rc", "db", "matched -> stamp settled_at; gaps -> recon_break (4 types)", HL),
     ("m", "fn", "rc", "triage owned breaks within 1 business day SLA"),
     ("m", "fn", "db", "POST /v1/adjustments -> NEW reversing/adjusting txn", HL)], width=1700)

# ── challenge 6: silent failure at 3 a.m. ──
seq("seq-c6-silent",
    [PROC, ADP, PAY, ("ds", "Infra dashboards", "container"), FIN],
    [("n", "pr", "pr", "02:10 processor adds new soft-decline code 912", "amber"),
     ("m", "pr", "a", "returns code 912 on 4 % of payments"),
     ("n", "a", "a", "unmapped code falls into UNKNOWN -> inquiry loop stalls", "amber"),
     ("m", "p", "ds", "HTTP 5xx = 0 %, p99 = 180 ms, CPU = 35 %", HL),
     ("n", "ds", "ds", "every infra panel stays green all night", "amber"),
     ("n", "fn", "fn", "09:15 finance opens settlement report -> 120 k stuck payments", "red")], width=1700)


# ── chapter 3.2: conceptual model (Chen) ──
c = er.Chen(1600, 700, size=24)
c.entity("mr", 170, 170, "MERCHANT")
c.rel("owns", 450, 170, "OWNS")
c.entity("ac", 760, 170, "ACCOUNT")
c.rel("tch", 1090, 170, "TOUCHES")
c.entity("je", 1420, 170, "JOURNAL ENTRY", kind="focus")
c.entity("py", 170, 500, "PAYMENT", kind="focus")
c.rel("tr", 460, 500, "TRIES")
c.entity("at", 760, 500, "ATTEMPT")
c.rel("pst", 1090, 500, "POSTS")
c.entity("jt", 1420, 500, "JOURNAL TXN", kind="focus")
c.rel("has", 1420, 335, "HAS")
c.attr("mid", 170, 50, "merchant_id", of="mr", key=True)
c.attr("aid", 760, 50, "account_id", of="ac", key=True)
c.attr("pid", 170, 355, "payment_id", of="py", key=True)
c.attr("aref", 760, 355, "attempt_ref", of="at", key=True)
c.link("mr", "owns", "1"); c.link("owns", "ac", "N")
c.link("ac", "tch", "1"); c.link("tch", "je", "N")
c.link("py", "tr", "1"); c.link("tr", "at", "1..N", total=True)
c.link("at", "pst", "1"); c.link("pst", "jt", "0..1")
c.link("jt", "has", "1"); c.link("has", "je", "2..N", total=True)
c.note(120, 620, 1080, "One payment intent -> at most 1 captured attempt; every journal txn sums to 0")
c.legend(1360, 600, size=18, rows=["rect", "dia", "key", "dbl"])
c.save(OUT / "erd-concept.svg", order=["py", ("mr", "owns", "ac"), ("tr", "at"), ("pst", "jt"), ("has", "je", "tch")])


# ── chapter 3.3 and challenges: ONE physical model, built column group by column group ──
STAGES = ("3a", "3b", "C1", "C2", "C3", "C4", "C5", "C6")
e = er.ERD(1700, 820, size=24, stages=STAGES)
e.entity("py", 10, 10, 380, "payment", [
    ("payment_id", "uuid", "PK"), ("merchant_id", "int", "PK"), ("amount_minor", "int", ""),
    ("currency", "txt", ""), ("state", "enum", ""), ("version", "int", "", "C1")], kind="focus")
e.entity("jt", 426, 10, 380, "journal_txn", [
    ("txn_id", "uuid", "PK"), ("merchant_id", "int", "PK"), ("payment_id", "uuid", "FK"),
    ("kind", "enum", ""), ("created_at", "ts", "")], kind="focus", since="3b")
e.entity("je", 864, 10, 415, "journal_entry", [
    ("entry_id", "int", "PK"), ("txn_id", "uuid", "FK"), ("account_id", "uuid", "FK"),
    ("signed_minor", "int", "")], kind="focus", since="3b")
e.entity("ac", 1318, 10, 372, "account", [
    ("account_id", "uuid", "PK"), ("merchant_id", "int", "PK"), ("type", "enum", ""), ("currency", "txt", "")])

y2 = e.below("py", "ac", "jt", "je", gap=48)
e.entity("at", 10, y2, 316, "payment_attempt", [
    ("attempt_ref", "txt", "PK"), ("payment_id", "uuid", "FK"), ("processor", "txt", ""),
    ("state", "enum", ""), ("next_inquire", "ts", ""),
    ("settled_at", "ts", "", "C5"), ("resolved_at", "ts", "", "C6")], since="C1")
e.entity("ik", 360, y2, 326, "idempotency_key", [
    ("merchant_id", "int", "PK"), ("idem_key", "txt", "PK"), ("req_hash", "hash", ""),
    ("state", "enum", ""), ("resp_body", "json", ""), ("expires_at", "ts", "")], since="C2")
e.entity("ob", 720, y2, 300, "outbox_event", [
    ("event_id", "uuid", "PK"), ("merchant_id", "int", ""), ("payment_id", "uuid", ""),
    ("event_type", "txt", ""), ("payload", "json", "")], kind="ext", since="C3")
e.entity("ab", 1054, y2, 316, "account_balance", [
    ("account_id", "uuid", "PK"), ("merchant_id", "int", ""), ("avail_minor", "int", ""),
    ("as_of_entry", "int", "")], kind="redis", since="C4")
e.entity("rb", 1404, y2, 286, "recon_break", [
    ("break_id", "uuid", "PK"), ("attempt_ref", "txt", "FK"), ("break_type", "enum", ""),
    ("ledger_amt", "int", ""), ("bank_amt", "int", ""), ("owner", "txt", ""),
    ("status", "enum", ""), ("sla_due_at", "ts", "", "C6")], since="C5")

e.rel("py", "at", "1", "N", src="b:0.35", dst="t:0.35")
e.rel("jt", "je", "1", "N", src="r:@txn_id", dst="l:@txn_id", via="elbow")
e.rel("ac", "ab", "1", "1", src="b:0.25", dst="t:0.75")
e.legend()

e.save(OUT / "erd-3a.svg", upto="3a",
       order=["py", ("py.payment_id", "py.merchant_id"), ("py.amount_minor", "py.currency", "py.state"), "ac"])
e.save(OUT / "erd-3b.svg", upto="3b", reveal="new",
       order=["jt", ("je", "je.entry_id", "je.txn_id", "je.account_id", "je.signed_minor")])
e.save(OUT / "erd-c1.svg", upto="C1", reveal="new", order=["py.version", "at"])
e.save(OUT / "erd-c2.svg", upto="C2", reveal="new", order=["ik"])
e.save(OUT / "erd-c3.svg", upto="C3", reveal="new", order=["ob"])
e.save(OUT / "erd-c4.svg", upto="C4", reveal="new", order=["ab"])
e.save(OUT / "erd-c5.svg", upto="C5", reveal="new", order=["at.settled_at", "rb"])
e.save(OUT / "erd-c6.svg", upto="C6", reveal="new", order=["at.resolved_at", "rb.sla_due_at"])
e.save(OUT / "erd-physical.svg", reveal="none")


# ── lifecycles: chapter 3 has FRs only; challenge 1 adds UNKNOWN and challenge 5 adds DISPUTED ──
m = States(1720, 560, box=(290, 132), size=28)
m.state("cr", 90, 60, "Created", "intent persisted")
m.start("cr")
m.state("au", 560, 60, "Authorized", "funds held")
m.go("cr", "au", "auth ok")
m.state("cp", 1030, 60, "Captured", "journal posted", kind="final")
m.go("au", "cp", "capture")
m.state("rf", 1420, 60, "Refunded", "new reversing txn", kind="final")
m.go("cp", "rf", "refund (part/full)")
m.state("dc", 560, 360, "Declined", "terminal error", kind="final")
m.go("cr", "dc", "decline")
m.state("vd", 1030, 360, "Voided", "hold cancelled", kind="final")
m.go("au", "vd", "void")
m.save(OUT / "state-payment-v1.svg")

m = States(1720, 600, box=(280, 132), size=27)
m.state("cr", 80, 50, "Created", "attempt row written")
m.start("cr")
m.state("uk", 540, 390, "Unknown", "timeout; inquire", kind="warn")
m.go("cr", "uk", "ambiguous timeout")
m.state("au", 540, 50, "Authorized", "funds held")
m.go("cr", "au", "auth ok")
m.go("uk", "au", "inquiry: ok")
m.state("dc", 80, 390, "Declined", "safe to retry new", kind="final")
m.go("uk", "dc", "inquiry: failed")
m.state("cp", 1010, 50, "Captured", "balanced posting")
m.go("au", "cp", "capture")
m.go("uk", "cp", "inquiry/file: captured")
m.state("rf", 1410, 50, "Refunded", "offsetting entry", kind="final")
m.go("cp", "rf", "refund")
m.state("dp", 1410, 390, "Disputed", "Day 90 chargeback", kind="warn")
m.go("cp", "dp", "chargeback")
m.save(OUT / "state-payment.svg")


# ── figures (hook + primer) ──
def figure(name, w, h, units, extra=""):
    body = extra + "".join(f'<g data-k="{k}">{x}</g>' for k, x in units)
    (OUT / f"{name}.svg").write_text(svgdoc(w, h, body))
    (OUT / f"{name}.steps.json").write_text(json.dumps([[k] for k, _ in units]))


ARROW = (f'<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto">'
         f'<path d="M0,1 L10,5 L0,9 z" fill="{GREY}"/></marker></defs>')


def box(x, y, w, h, title, lines, col, fill):
    p = [R(x, y, w, h, fill, col, rx=14), T(x + w / 2, y + 48, title, 27, col, 800, "middle")]
    p += [T(x + w / 2, y + 92 + 34 * i, s, 22, INK, 500, "middle") for i, s in enumerate(lines)]
    return "".join(p)


def arrow(x1, y1, x2, y2, label="", dy=-14, col=GREY):
    return (f'<path d="M{x1},{y1} L{x2},{y2}" stroke="{col}" stroke-width="3" fill="none" marker-end="url(#ar)"/>' +
            (T((x1 + x2) / 2, (y1 + y2) / 2 + dy, label, 21, col, 700, "middle") if label else ""))


def hook():
    p = [T(40, 50, "One $50 payment, three moments", 30, INK, 800)]
    stages = [("14:00:00 at checkout", "timeout", ["answer due in 2 s;", "bank call times out:", "did it charge?"], RED, "#fce8e6"),
              ("14:00:05 client retries", "3x at once", ["mobile app retries", "concurrently: must", "charge at most once"], BLUE, "#e8f0fe"),
              ("Day 14 chargeback", "immutable", ["dispute pulls $50", "back: history cannot", "be edited — adjust"], GREEN, "#e6f4ea")]
    for i, (name, n, note, col, fill) in enumerate(stages):
        x = 60 + i * 510
        p += [R(x, 100, 470, 290, fill, col, rx=14), T(x + 24, 152, name, 28, col, 800), T(x + 24, 222, n, 46, INK, 800)]
        p += [T(x + 24, 280 + 32 * j, s, 23, INK, 500) for j, s in enumerate(note)]
        if i < 2: p.append(arrow(x + 476, 240, x + 504, 240))
    p += [L(60, 440, 1540, 440, BLUE, 4),
          T(60, 482, "the truth about a payment arrives over months; the answer is due in two seconds", 24, BLUE, 800)]
    (OUT / "hook.svg").write_text(svgdoc(1600, 510, ARROW + "".join(p)))


def primer_de():
    """Primer 1: double-entry posting for a $100 capture with a $3 platform fee."""
    units = [
        ("bad", R(40, 30, 1520, 110, "#fce8e6", RED, rx=12) +
                T(70, 74, "Why NOT: UPDATE accounts SET balance = balance + 9700", 25, RED, 800) +
                T(70, 114, "no audit trail, silent money creation on bugs, and one row lock serialises hot merchants", 22, INK, 500)),
        ("hdr", R(40, 175, 1520, 62, "#f1f3f4", GREY, rx=8) +
                T(70, 215, "One $100.00 capture ($3.00 fee) = 3 immutable rows in ONE ACID transaction (minor units, USD)", 23, INK, 800)),
        ("l1", box(40, 265, 470, 165, "Processor clearing", ["Asset (bank owes us)", "+10000  (debit $100.00)"], BLUE, "#e8f0fe")),
        ("l2", box(565, 265, 470, 165, "Merchant payable", ["Liability (we owe shop)", "-9700  (credit $97.00)"], GREEN, "#e6f4ea")),
        ("l3", box(1090, 265, 470, 165, "Platform fee revenue", ["Revenue (our fee)", "-300  (credit $3.00)"], AMBER, "#fef7e0")),
        ("sum", R(40, 465, 1520, 82, "#e6f4ea", GREEN, rx=12) +
                T(800, 515, "+10000  +  (-9700)  +  (-300)  =  0   ·   enforced at COMMIT; balances are derived by summing entries", 24, GREEN, 800, "middle")),
    ]
    figure("primer-de", 1600, 570, units)


def primer_life():
    """Primer 2: one payment across time from checkout to Day 90."""
    pts = [("au", 150, "t = 0 (<= 2 s)", "authorise", "hold on card", BLUE),
           ("cp", 500, "t = 0 or hours", "capture", "post 3 balanced legs", BLUE),
           ("st", 860, "T+1 to T+3 days", "settlement file", "bank wires net cash", GREEN),
           ("rf", 1220, "Days to Day 90", "refund / dispute", "NEW offsetting entry", AMBER)]
    units = [("axis", L(80, 240, 1540, 240, GREY, 4))]
    for k, x, when, what, eff, col in pts:
        units.append((k, f'<circle cx="{x}" cy="240" r="16" fill="{col}"/>' + T(x, 190, when, 23, col, 800, "middle") +
                      T(x, 300, what, 24, INK, 700, "middle") + T(x, 340, eff, 22, GREY, 500, "middle")))
    units.append(("rule", R(80, 405, 1460, 110, "#e8f0fe", BLUE, rx=12) +
                  T(110, 452, "Never UPDATE or DELETE history", 26, BLUE, 800) +
                  T(110, 492, "a partial refund or Day-90 chargeback appends a new balanced transaction referencing the original", 22, INK, 500)))
    figure("primer-life", 1600, 540, units)


hook()
primer_de()
primer_life()
budget_bar(OUT / "budget.svg", [("ours", 90, "service"), ("processor p99", 1500, "ext")],
           total=2000, unit="ms", spare="spare: 410 ms",
           title="A 2,000 ms checkout budget: the bank takes 1,500 ms, our stack takes 90 ms")
print(sorted(p.name for p in OUT.glob("*.svg")))
