"""SD-77: the pictures that are not C4 views -> ./svg/ (sequences, the data model, the lifecycles, figures).
Every C4 view (context, containers, V1 -> V3, flows, challenge zooms, runner-ups, recap, alternate) comes from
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


NET = ("net", "Card network", "ext")
AUTH = ("au", "Auth service", "container")
STORE = ("db", "Auth store", "db")

# chapter 3.1: one journey per functional requirement
seq("j-auth",
    [("ch", "Cardholder at a till", "person"), NET, AUTH, STORE],
    [("m", "ch", "net", "20:14 taps the card: $60 at a restaurant"),
     ("n", "net", "net", "knows: token, amount, merchant, its reference R-5521", "blue"),
     ("m", "net", "au", "authorise R-5521: $60, restaurant, chip"),
     ("m", "au", "db", "available for the account? hold $60", HL),
     ("r", "au", "net", "approved, code 4F21, 90 ms", HL),
     ("n", "au", "au", "no money moved: a promise of $60", "green")])

seq("j-reverse",
    [NET, AUTH, STORE],
    [("n", "net", "net", "the merchant voided R-6610: knows the original reference", "blue"),
     ("m", "net", "au", "reversal R-6611 of R-6610, $25"),
     ("m", "au", "db", "release the hold of R-6610"),
     ("r", "au", "net", "acknowledged", HL),
     ("n", "net", "net", "we were down at 02:00: the network approved R-7001", "amber"),
     ("m", "net", "au", "advice R-7001: approved by stand-in, $40"),
     ("m", "au", "db", "record a hold of $40, whatever the balance", HL),
     ("r", "au", "net", "acknowledged")])

seq("j-clear",
    [("nc", "Network clearing", "ext"), ("cl", "Clearing & posting", "container"), STORE,
     ("lg", "Core ledger", "ext")],
    [("m", "cl", "nc", "Thu 04:00 fetch the day's file"),
     ("r", "nc", "cl", "10 M records; one is C-88: R-5521, $72", HL),
     ("m", "cl", "db", "find the hold of R-5521 ($60)"),
     ("m", "cl", "db", "post $72, release the $60 hold"),
     ("m", "cl", "lg", "post $72, posting ID = C-88", HL),
     ("n", "cl", "cl", "the file is the money: the hold was the promise", "green")])

seq("j-rules",
    [("an", "Fraud analyst", "person"), ("rs", "Rule service", "container"), AUTH],
    [("n", "an", "an", "knows: the change, and which version it edits", "blue"),
     ("m", "an", "rs", "rule set from v14: decline $1 tests then $400"),
     ("r", "rs", "an", "stored as v15, not live", HL),
     ("m", "an", "rs", "promote v15"),
     ("m", "rs", "au", "snapshot v15 to every instance", ASYNC),
     ("n", "au", "au", "every decision records: rule set v15", "green")])

# challenge 1: the case
seq("seq-c1-race",
    [("p1", "Pump at 12:00", "ext"), ("p2", "Online shop", "ext"), ("a", "Auth instance A", "container"),
     ("b", "Auth instance B", "container"), STORE],
    [("m", "p1", "a", "12:00:00.000 R-1 fuel $80 (available $100)"),
     ("m", "p2", "b", "12:00:00.002 R-2 online $60"),
     ("m", "a", "db", "read available: $100"),
     ("m", "b", "db", "read available: $100", HL),
     ("m", "a", "db", "insert hold $80"),
     ("m", "b", "db", "insert hold $60", HL),
     ("n", "db", "db", "available −$40: we approved both", "red"),
     ("m", "p1", "a", "R-1 answer lost: the network retries R-1"),
     ("m", "a", "db", "a new message: hold $80 again", HL),
     ("n", "db", "db", "and a reversal that arrived first was dropped", "red")], width=1700)

# runner-up R1: a lock per account in Redis
seq("seq-ru1-how",
    [("a", "Auth instance A", "container"), ("lk", "Account locks", "db"), STORE],
    [("m", "a", "lk", "SET lock:A-19 NX PX 200"),
     ("r", "lk", "a", "OK: A owns A-19 for 200 ms", HL),
     ("m", "a", "db", "read available: $100"),
     ("m", "a", "db", "insert hold R-1 $80"),
     ("m", "a", "lk", "DEL lock:A-19"),
     ("n", "a", "a", "B waits for the lock, then reads $20: declines", "green")])

seq("seq-ru1-breaks",
    [("a", "Auth instance A", "container"), ("lk", "Account locks", "db"), ("b", "Auth instance B", "container"), STORE],
    [("m", "a", "lk", "lock A-19, lease 200 ms"),
     ("m", "a", "db", "read available: $100"),
     ("n", "a", "a", "a 250 ms pause: GC, a slow model call", "amber"),
     ("n", "lk", "lk", "lease expires at 200 ms", "amber"),
     ("m", "b", "lk", "lock A-19: granted", HL),
     ("m", "b", "db", "read $100, hold $60"),
     ("m", "a", "db", "wakes, holds $80 on a stale read", HL),
     ("n", "db", "db", "two writers: −$40 again", "red"),
     ("n", "a", "a", "estimate 4: a 300 ms budget leaves no safe lease", "red")])

# runner-up R2: one writer per account behind a partitioned log
seq("seq-ru2-how",
    [("a", "Auth instance", "container"), ("lg", "Request log", "queue"), ("w", "Writer of partition 7", "container"),
     STORE],
    [("m", "a", "lg", "append R-1 for account A-19", ASYNC),
     ("m", "lg", "w", "A-19's requests arrive in order"),
     ("m", "w", "db", "R-1: available $100, hold $80"),
     ("m", "lg", "w", "R-2: available $20, decline"),
     ("r", "w", "a", "answer R-1 via a reply topic", HL),
     ("n", "w", "w", "one writer per account: no race, no lock", "green")])

seq("seq-ru2-breaks",
    [NET, ("a", "Auth instance", "container"), ("lg", "Request log", "queue"), ("w", "Writers", "container")],
    [("m", "net", "a", "19:30 R-900, deadline 2 s"),
     ("m", "a", "lg", "append, then wait for the reply", ASYNC),
     ("n", "w", "w", "a writer restarts: the group rebalances", "amber"),
     ("n", "lg", "lg", "partitions paused 20 s", "amber"),
     ("r", "net", "net", "2 s: no answer, the network stands in", HL),
     ("n", "net", "net", "20 s × 1,500/s = 30,000 stand-in decisions", "red"),
     ("n", "a", "a", "estimate 6: every late answer is one we did not make", "red")])

# challenge 1 mechanism at protocol level
seq("seq-reserve",
    [NET, AUTH, ("db", "Auth store (partition of A-19)", "db")],
    [("m", "net", "au", "authorise R-1, $80"),
     ("m", "au", "db", "BEGIN; INSERT message R-1 ON CONFLICT DO NOTHING"),
     ("r", "db", "au", "1 row: R-1 is new", HL),
     ("m", "au", "db", "UPDATE account SET holds = holds + 80 WHERE posted − holds ≥ 80"),
     ("m", "au", "db", "INSERT hold; store the answer on R-1; COMMIT"),
     ("r", "au", "net", "approved"),
     ("m", "net", "au", "retry R-1"),
     ("r", "db", "au", "0 rows: R-1 seen, stored answer: approved", HL),
     ("n", "au", "au", "R-2 for $60: the UPDATE matches 0 rows: decline", "green")], width=1700)

seq("seq-early-rev",
    [NET, AUTH, STORE],
    [("m", "net", "au", "19:02:10.120 reversal of R-8840"),
     ("m", "au", "db", "INSERT message R-8840 as reversed-before-seen"),
     ("r", "au", "net", "acknowledged", HL),
     ("m", "net", "au", "19:02:10.180 authorise R-8840, $35"),
     ("m", "au", "db", "INSERT message R-8840: conflict"),
     ("r", "db", "au", "tombstone: already reversed", HL),
     ("r", "au", "net", "answered as the network expects; no hold"),
     ("n", "au", "au", "order of arrival no longer matters", "green")])

# challenge 2: the case, then the mechanism
seq("seq-c2-tip",
    [NET, AUTH, ("db", "Account A-19", "db"), ("nc", "Network clearing", "ext")],
    [("m", "net", "au", "Mon 20:14 R-5521 restaurant $60"),
     ("m", "au", "db", "debit $60: balance $500 → $440", HL),
     ("n", "db", "db", "Mon 20:16 the tip: $12 more", "amber"),
     ("m", "nc", "db", "Thu 06:00 clearing C-88: $72", HL),
     ("n", "db", "db", "a second debit: $368, or $12 missing", "red"),
     ("n", "net", "net", "a hotel pre-auths $300, checks out at $180", "amber"),
     ("n", "net", "net", "a fuel pump asks $1, clears $64", "amber")])

seq("seq-clearing",
    [("cl", "Clearing & posting", "container"), ("db", "Account A-19", "db"), ("lg", "Core ledger", "ext")],
    [("n", "db", "db", "Mon: posted $500, holds $60 → available $440", "blue"),
     ("n", "db", "db", "Mon 20:16 incremental R-5530: hold → $72; available $428", "blue"),
     ("m", "cl", "db", "Thu: C-88 $72 for R-5521: exact match"),
     ("m", "cl", "db", "one txn: posted −72, holds −72, hold = cleared", HL),
     ("n", "db", "db", "posted $428, holds $0: available still $428", "green"),
     ("m", "cl", "lg", "post $72, posting ID C-88"),
     ("n", "cl", "cl", "no reference? card, merchant, ±20 %, 7 days", "amber"),
     ("n", "cl", "cl", "nothing matches: post anyway, queue for review", "amber")])

# challenge 3: the case
seq("seq-c3-slow",
    [NET, AUTH, ("ms", "Model scorer", "container")],
    [("n", "ms", "ms", "20:00 a model release doubles feature fetches", "amber"),
     ("m", "net", "au", "20:01 R-3001, deadline 2 s"),
     ("m", "au", "ms", "score R-3001, and wait"),
     ("r", "ms", "au", "p99 1.8 s", HL),
     ("n", "net", "net", "30 % of answers miss 2 s: stand-in on old limits", "red"),
     ("n", "au", "au", "or 'fail open': 90,000 unscored a minute", "red"),
     ("n", "au", "au", "estimate 5: about $13 k a minute of exposure", "red")])

# challenge 4: the case
seq("seq-c4-burst",
    [NET, AUTH, ("sp", "Stream counter", "queue"), ("fs", "Counter store", "db")],
    [("m", "net", "au", "03:12:01 T-55 online $240"),
     ("m", "au", "fs", "swipes in 10 min? 0"),
     ("m", "au", "sp", "event", ASYNC),
     ("m", "net", "au", "03:12:04 $240: reads 1"),
     ("m", "net", "au", "03:12:06 $240: reads 1", HL),
     ("m", "net", "au", "03:12:09 $240: reads 2", HL),
     ("n", "sp", "sp", "the stream lags 5-8 s behind", "amber"),
     ("m", "sp", "fs", "03:12:15 count = 4", ASYNC),
     ("n", "au", "au", "'more than 3 in 10 min' never fired: $960", "red")], width=1700)

# challenge 5: the case
seq("seq-c5-standin",
    [NET, AUTH, ("db", "Account A-19", "db"), ("nc", "Network clearing", "ext")],
    [("n", "au", "au", "02:00-02:20 we are down", "red"),
     ("n", "net", "net", "stand-in: up to $150 each, $400 a day", "amber"),
     ("m", "net", "au", "02:21 advice R-7001 $60, then R-7002 $80"),
     ("m", "au", "db", "available $35: 'never below zero'?", HL),
     ("r", "db", "au", "refused: advices dropped"),
     ("m", "nc", "db", "Thu: clearing $60 and $80, no holds", HL),
     ("n", "db", "db", "posted −$105; the books disagree with the network", "red")])

# challenge 6: the case
seq("seq-c6-typo",
    [("an", "Analyst", "person"), ("rs", "Rule service", "container"), AUTH, ("dash", "Dashboards", "container")],
    [("m", "an", "rs", "19:40 enforce v212 (typo widens a merchant list)"),
     ("m", "rs", "au", "v212 everywhere", ASYNC),
     ("n", "au", "au", "19:41 grocery approvals 96 % → 71 %", "amber"),
     ("m", "au", "dash", "errors 0, p99 92 ms, CPU 40 %", HL),
     ("n", "dash", "dash", "every panel green", "amber"),
     ("n", "an", "an", "19:55 complaints online; 20:10 support pages", "red")])


# ── chapter 3.2: the conceptual model (Chen) ──
c = er.Chen(1600, 700, size=24)
c.entity("ac", 180, 170, "ACCOUNT")
c.rel("car", 480, 170, "CARRIES")
c.entity("h", 830, 170, "HOLD", kind="focus")
c.rel("cre", 1180, 170, "CREATES")
c.entity("m", 1460, 170, "MESSAGE")
c.entity("cd", 180, 500, "CARD")
c.rel("has", 180, 340, "HAS")
c.entity("cr", 830, 500, "CLEARING REC.")
c.rel("set", 830, 340, "SETTLES")
c.entity("d", 1460, 500, "DECISION")
c.rel("ans", 1460, 340, "ANSWERS")
c.attr("aid", 180, 50, "account_id", of="ac", key=True)
c.attr("hid", 830, 50, "hold_id", of="h", key=True)
c.attr("ref", 1460, 50, "network_ref", of="m", key=True)
c.link("ac", "car", "1"); c.link("car", "h", "N", total=True)
c.link("m", "cre", "1"); c.link("cre", "h", "≤1")
c.link("ac", "has", "1"); c.link("has", "cd", "N")
c.link("h", "set", "1"); c.link("set", "cr", "0..N")
c.link("m", "ans", "1"); c.link("ans", "d", "1", total=True)
c.note(380, 610, 1000, "One network reference changes money at most ONCE: that cardinality is the protected property")
c.legend(1380, 600, size=18, rows=["rect", "dia", "key", "dbl"])
c.save(OUT / "erd-concept.svg", order=["h", ("ac", "car"), ("m", "cre"), ("cd", "has"), ("cr", "set"), ("d", "ans")])


# ── chapter 3.3 and the challenges: ONE physical model, built column group by column group ──
STAGES = ("3a", "3b", "C1", "C2", "C3", "C4", "C5", "C6")
e = er.ERD(1720, 880, size=23, stages=STAGES)
e.entity("ac", 10, 16, 375, "account", [
    ("account_id", "bigint", "PK"), ("posted_balance", "cents", ""), ("holds_total", "cents", ""),
    ("state", "enum", "", "C5")], kind="focus")
e.entity("hd", 455, 16, 375, "hold", [
    ("account_id", "bigint", "PK"), ("hold_id", "bigint", "PK"), ("amount", "cents", ""), ("state", "enum", ""),
    ("network_ref", "text", "UQ", "3b"), ("auth_code", "text", "", "3b"), ("mcc", "smallint", "", "3b"),
    ("expires_at", "timestamp", "", "C2"), ("cleared_amount", "cents", "", "C2")], kind="focus")
e.entity("ms", 900, 16, 365, "message", [
    ("network_ref", "text", "PK"), ("account_id", "bigint", ""), ("type", "enum", ""), ("answer", "text", ""),
    ("decided_by", "enum", "", "C5")], since="C1")
e.entity("cd", 1345, 16, 365, "card", [
    ("token", "text", "PK"), ("account_id", "bigint", "FK"), ("status", "enum", ""), ("limits", "json", "")], since="3b")
y2 = e.below("ac", "hd", "ms", "cd", gap=60)
e.entity("dc", 10, y2, 310, "decision", [
    ("decision_id", "bigint", "PK"), ("network_ref", "text", ""), ("result", "enum", ""), ("ruleset_ver", "int", ""),
    ("degraded", "cell", "", "C3"), ("features", "json", "", "C4")], since="3b")
e.entity("rs", 352, y2, 310, "ruleset", [
    ("version", "int", "PK"), ("parent", "int", ""), ("rules", "text", ""),
    ("mode", "enum", "", "C6"), ("slice", "pct", "", "C6"), ("expires_at", "time", "", "C6")], since="3b")
e.entity("cr", 694, y2, 310, "clearing_record", [
    ("record_id", "text", "PK"), ("file_id", "text", ""), ("network_ref", "text", ""), ("hold_id", "bigint", ""),
    ("amount", "cents", "")], since="C2")
e.entity("cf", 1036, y2, 310, "clearing_file", [
    ("file_id", "text", "PK"), ("checksum", "text", "UQ"), ("received_at", "time", "")], since="C5")
e.entity("fs", 1378, y2, 330, "counters", [
    ("card:{t}:{m}", "15m", "", "C4"), ("exp:{c}:{h}", "$", "", "C3")], kind="redis", since="C3")
e.rel("ac", "hd", "1", "N", src="r:@account_id", dst="l:@account_id", via="elbow")
e.rel("rs", "dc", "1", "N", src="l:@version", dst="r:@ruleset_ver", via="elbow")
e.rel("hd", "cr", "1", "N", src="b:0.8", dst="t:0.5")
e.legend()
e.save(OUT / "erd-3a.svg", upto="3a",
       order=["ac", ("ac.account_id", "ac.posted_balance", "ac.holds_total"), "hd",
              ("hd.account_id", "hd.hold_id"), ("hd.amount", "hd.state")])
e.save(OUT / "erd-3b.svg", upto="3b", reveal="new",
       order=["cd", ("hd.network_ref", "hd.auth_code", "hd.mcc"), "dc", "rs"])
e.save(OUT / "erd-c1.svg", upto="C1", reveal="new", order=["ms"])
e.save(OUT / "erd-c2.svg", upto="C2", reveal="new", order=[("hd.expires_at", "hd.cleared_amount"), "cr"])
e.save(OUT / "erd-c3.svg", upto="C3", reveal="new", order=["dc.degraded", "fs"])
e.save(OUT / "erd-c4.svg", upto="C4", reveal="new", order=["fs.card:{t}:{m}", "dc.features"])
e.save(OUT / "erd-c5.svg", upto="C5", reveal="new", order=["ac.state", "ms.decided_by", "cf"])
e.save(OUT / "erd-c6.svg", upto="C6", reveal="new", order=[("rs.mode", "rs.slice", "rs.expires_at")])
e.save(OUT / "erd-physical.svg", reveal="none")                 # the recap: the whole model, once


# ── lifecycles: chapter 3 has only what the FRs need; challenge 2 adds expiry and the real amount ──
m = States(1720, 560, box=(300, 136), size=29)
m.state("ap", 120, 60, "Approved", "hold placed")
m.start("ap")
m.state("cl", 700, 60, "Cleared", "posted by file", kind="final")
m.go("ap", "cl", "clearing record")
m.state("rv", 700, 360, "Reversed", "hold released", kind="final")
m.go("ap", "rv", "reversal")
m.save(OUT / "state-hold-v1.svg")

m = States(1720, 600, box=(300, 136), size=29)
m.state("ap", 120, 60, "Approved", "incrementals raise it")
m.start("ap")
m.state("cl", 700, 60, "Cleared", "real amount posted", kind="final")
m.go("ap", "cl", "clearing, ±")
m.state("rv", 700, 400, "Reversed", "hold released", kind="final")
m.go("ap", "rv", "reversal")
m.state("ex", 1280, 400, "Expired", "7-30 days by MCC", kind="warn")
m.go("ap", "ex", "lifetime over")
m.state("lt", 1280, 60, "Posted late", "file after expiry", kind="warn")
m.go("ex", "lt", "late clearing")
m.save(OUT / "state-hold.svg")

m = States(1720, 560, box=(300, 136), size=29)
m.state("op", 120, 60, "Open", "decides normally")
m.start("op")
m.state("ol", 700, 60, "Over limit", "declines new auths", kind="warn")
m.go("op", "ol", "advice or late clearing")
m.go("ol", "op", "deposit covers it", bend=130)
m.state("co", 1280, 60, "Collections", "after 30 days", kind="warn")
m.go("ol", "co", "unpaid")
m.save(OUT / "state-account.svg")


# ── figures ──
def figure(name, w, h, units, extra=""):
    """units: [(key, svg)]: one <g data-k> per reveal unit, revealed in order (steps.json), then the always-on extra."""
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


def parties():
    """Primer 1: who sits between the till and us."""
    W = 300
    xs = [20, 420, 820, 1220]
    names = [("Merchant", ["the till or the shop", "asks to be paid"], GREY, "#f8f9fa"),
             ("Acquirer", ["the merchant's bank", "forwards the request"], GREY, "#f8f9fa"),
             ("Card network", ["routes by card number", "sets the deadline"], GREY, "#f8f9fa"),
             ("Issuer: us", ["the cardholder's bank", "says yes or no"], BLUE, "#e8f0fe")]
    units = []
    for i, (n, lines, col, fill) in enumerate(names):
        u = box(xs[i], 70, W + 40, 190, n, lines, col, fill)
        if i: u = arrow(xs[i - 1] + W + 40, 165, xs[i] - 6, 165, "request") + u
        units.append((f"p{i}", u))
    units.append(("back", arrow(1220, 300, 400, 300, "approved + code, inside ~2 s", 34, BLUE) +
                  T(800, 400, "pass 1, at the till: a decision and a hold, no money moves", 26, BLUE, 800, "middle")))
    units.append(("files", T(800, 470, "pass 2, days later: the network's clearing file moves the money", 26, GREEN, 800, "middle") +
                  T(800, 530, "and if we are late, the network answers for us: stand-in, then an advice", 24, RED, 700, "middle")))
    figure("parties", 1600, 570, units, extra=ARROW)


def timeline():
    """Primer 2: one purchase from the till to settlement."""
    pts = [("auth", 140, "Mon 20:14", "authorise $60", "hold $60", BLUE),
           ("inc", 500, "Mon 20:16", "incremental +$12", "hold $72", BLUE),
           ("clr", 860, "Thu 06:00", "clearing record $72", "post $72, release hold", GREEN),
           ("stl", 1220, "Thu", "settlement", "network moves the funds", GREY)]
    units = [("axis", L(80, 250, 1540, 250, GREY, 4))]
    for k, x, when, what, eff, col in pts:
        units.append((k, f'<circle cx="{x}" cy="250" r="16" fill="{col}"/>' + T(x, 200, when, 24, col, 800, "middle") +
                      T(x, 310, what, 24, INK, 700, "middle") + T(x, 350, eff, 22, GREY, 500, "middle")))
    units.append(("never", R(80, 410, 1460, 110, "#fef7e0", AMBER, rx=12) +
                  T(110, 460, "Never cleared?", 26, AMBER, 800) +
                  T(110, 500, "the hold expires after its merchant category's lifetime: 7 days, 30 for hotels", 22, INK, 500)))
    figure("timeline", 1600, 540, units)


def hook():
    p = [T(40, 50, "One $60 dinner, three moments", 30, INK, 800)]
    stages = [("Mon 20:14 at the till", "90 ms", ["approved inside the", "network's ~2 s: a hold,", "no money moves"], BLUE, "#e8f0fe"),
              ("Thu 06:00 the file", "$72", ["the tip arrived: a", "different amount, posted", "three days later"], GREEN, "#e6f4ea"),
              ("If we had been down", "stand-in", ["the network answers", "for us, then tells us:", "we must record it"], RED, "#fce8e6")]
    for i, (name, n, note, col, fill) in enumerate(stages):
        x = 60 + i * 510
        p += [R(x, 100, 470, 290, fill, col, rx=14), T(x + 24, 152, name, 28, col, 800), T(x + 24, 222, n, 46, INK, 800)]
        p += [T(x + 24, 280 + 32 * j, s, 23, INK, 500) for j, s in enumerate(note)]
        if i < 2: p.append(arrow(x + 476, 240, x + 504, 240))
    p += [L(60, 440, 1540, 440, BLUE, 4),
          T(60, 482, "approving is the easy part: the promise, the real amount and what others decided are the system", 24, BLUE, 800)]
    (OUT / "hook.svg").write_text(svgdoc(1600, 510, ARROW + "".join(p)))


parties()
timeline()
hook()
budget_bar(OUT / "budget.svg", [("parse", 5, "edge"), ("state + counters", 13, "data"), ("rules", 10, "service"),
                                ("model cut-off", 60, "service"), ("reserve", 10, "data"), ("reply", 5, "edge")],
           total=300, unit="ms", spare="spare: jitter, pauses, a failover",
           title="An answer in 300 ms p99: what each step may spend")
print(sorted(p.name for p in OUT.glob("*.svg")))
