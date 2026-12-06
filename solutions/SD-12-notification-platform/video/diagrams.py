"""SD-12: the pictures that are not C4 views -> ./svg/ (sequences, the data model, a notification's lifecycle, figures).
Every C4 view (context, containers, V1 -> V4, flows, challenge zooms, runner-ups, recap, alternate) comes from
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


# chapter 3.1: one journey per functional requirement
seq("j-submit",
    [("tm", "Product team", "person"), ("api", "Notification API", "container"), ("db", "Ledger store", "db"),
     ("q", "Delivery queue", "queue")],
    [("n", "tm", "tm", "knows: user, template, variables, its own retry key", "blue"),
     ("m", "tm", "api", "send this template to user u-42, key ord-882"),
     ("m", "api", "db", "record the intent: n-901, accepted"),
     ("m", "api", "q", "hand it on for delivery", ASYNC),
     ("r", "api", "tm", "acknowledged at once: n-901", HL)])

seq("j-prefs",
    [("app", "User's app", "person"), ("api", "Notification API", "container"), ("db", "Ledger store", "db")],
    [("n", "app", "app", "knows: choices, time zone, quiet hours, device token", "blue"),
     ("m", "app", "api", "no marketing email; quiet from 22:00 to 08:00"),
     ("m", "api", "db", "store the user's preferences"),
     ("m", "app", "api", "this phone's push token is T1"),
     ("m", "api", "db", "bind device d-7 and its token to u-42", HL)])

seq("j-deliver",
    [("q", "Delivery queue", "queue"), ("w", "Dispatcher", "container"), ("db", "Ledger store", "db"),
     ("pv", "Channel provider", "ext")],
    [("m", "q", "w", "next job: n-901 for u-42", ASYNC),
     ("m", "w", "db", "read preferences and device tokens"),
     ("n", "w", "w", "render the template in the user's language", "blue"),
     ("m", "w", "pv", "send on the chosen channel"),
     ("r", "pv", "w", "accepted by the provider", HL),
     ("m", "w", "db", "n-901: sent, or failed")])

seq("j-halt",
    [("pm", "Campaign owner", "person"), ("api", "Notification API", "container"), ("db", "Ledger store", "db")],
    [("n", "pm", "pm", "knows: the campaign ID, and that it is wrong", "blue"),
     ("m", "pm", "api", "stop campaign c-55"),
     ("m", "api", "db", "mark c-55 halted"),
     ("r", "api", "pm", "halted: no new sends", HL)])

seq("j-inbox",
    [("app", "User's app", "person"), ("api", "Notification API", "container"), ("db", "Ledger store", "db")],
    [("n", "app", "app", "knows: who the user is, the oldest item shown", "blue"),
     ("m", "app", "api", "my notifications older than n-870"),
     ("m", "api", "db", "read this user's recent partition"),
     ("r", "api", "app", "20 items, newest first, with read marks", HL),
     ("m", "app", "api", "n-901 has been read")])

# challenge 1: the case
seq("seq-c1-race",
    [("tm", "Orders team", "person"), ("a", "API pod A", "container"), ("b", "API pod B", "container"),
     ("db", "Ledger store", "db"), ("u", "User u-42", "person")],
    [("m", "tm", "a", "03:12:04.100 send, key ord-882"),
     ("m", "tm", "b", "03:12:04.300 client timeout: same key again"),
     ("m", "a", "db", "key ord-882 seen? no"),
     ("m", "b", "db", "key ord-882 seen? no", HL),
     ("m", "a", "u", "push"),
     ("m", "b", "u", "the same push again", HL),
     ("n", "tm", "tm", "03:14: three marketing teams also target u-42", "amber"),
     ("m", "a", "u", "three promos while u-42 sleeps (03:14 local)", HL),
     ("n", "u", "u", "u-42 turns notifications off, for good", "red")], width=1700)

# runner-up R1: a transaction in sharded PostgreSQL
seq("seq-ru1-how",
    [("tm", "Product team", "person"), ("a", "API pod", "container"), ("pg", "Policy database (shard of u-42)", "db"),
     ("q", "Delivery queue", "queue")],
    [("m", "tm", "a", "send, key ord-882, user u-42"),
     ("m", "a", "pg", "BEGIN; INSERT key ON CONFLICT DO NOTHING"),
     ("r", "pg", "a", "1 row: this call owns the key"),
     ("m", "a", "pg", "read preferences; UPDATE cap + 1 if < 3"),
     ("m", "a", "pg", "COMMIT (synchronous standby)", HL),
     ("m", "a", "q", "enqueue n-901", ASYNC),
     ("m", "tm", "a", "retry with ord-882"),
     ("r", "pg", "a", "0 rows: duplicate, answer with n-901")])

seq("seq-ru1-breaks",
    [("c", "Campaign expander", "container"), ("a", "API pods", "container"), ("pg", "Policy database", "db")],
    [("m", "c", "a", "400 M intents at ~110,000/s", ASYNC),
     ("m", "a", "pg", "per intent: insert a key, update a counter"),
     ("n", "pg", "pg", "232,000 durable writes/s at peak", "amber"),
     ("n", "pg", "pg", "one primary: ~10-50 k, so 5-23 primaries", "red"),
     ("m", "a", "pg", "hourly: delete keys older than 72 h", HL),
     ("n", "pg", "pg", "1 B deletes a day: vacuum competes with intake", "red"),
     ("n", "c", "c", "correct on every send; breaks on estimate 3", "blue")])

# runner-up R2: one stream consumer per user partition
seq("seq-ru2-how",
    [("a", "API pod", "container"), ("log", "Intent log, keyed by user", "queue"),
     ("g", "Consumer of partition 17", "container"), ("q", "Delivery queue", "queue")],
    [("m", "a", "log", "append: u-42, key ord-882", ASYNC),
     ("m", "log", "g", "records of u-42 arrive in order"),
     ("n", "g", "g", "local state: key unseen, 1 of 3 today", "blue"),
     ("m", "g", "q", "emit n-901 for delivery", HL),
     ("m", "log", "g", "retry of ord-882, same partition"),
     ("n", "g", "g", "key seen: drop. No lock, no network call", "green")])

seq("seq-ru2-breaks",
    [("mk", "Marketing", "person"), ("log", "Partition 17", "queue"), ("g", "Its one consumer", "container"),
     ("u", "User u-99", "person")],
    [("m", "mk", "log", "09:00:00 campaign: 400 M intents", ASYNC),
     ("m", "u", "log", "09:00:10 password reset for u-99", HL),
     ("m", "log", "g", "records are read strictly in order"),
     ("n", "g", "g", "the reset waits behind the whole campaign", "amber"),
     ("m", "g", "u", "10:00 the code arrives, expired", HL),
     ("n", "log", "log", "split topics by priority: u-99's count splits too", "red"),
     ("n", "mk", "mk", "estimate 2: about an hour against 3 s", "red")])

# challenge 1 mechanism at protocol level
seq("seq-governance",
    [("tm", "Product team", "person"), ("api", "Notification API", "container"), ("gov", "Policy gate", "container"),
     ("rd", "State cache", "db"), ("bus", "Delivery queues", "queue")],
    [("m", "tm", "api", "POST /v1/notifications, key ord-882"),
     ("m", "api", "gov", "evaluate n-901 for u-42"),
     ("m", "gov", "rd", "script on {u-42}: claim key, consent, cap"),
     ("r", "rd", "gov", "claimed; opted in; 1 of 3 today", HL),
     ("m", "gov", "bus", "route n-901", ASYNC),
     ("m", "tm", "api", "retry with ord-882"),
     ("m", "api", "gov", "evaluate again"),
     ("m", "gov", "rd", "script: claim key"),
     ("r", "rd", "gov", "exists, value n-901", HL),
     ("r", "api", "tm", "200: duplicate of n-901, nothing sent")])

# challenge 2: the case
seq("seq-c2-blast",
    [("mk", "Marketing", "person"), ("q", "One shared queue", "queue"), ("w", "Dispatchers", "container"),
     ("u", "User u-99", "person")],
    [("m", "mk", "q", "09:00:00 spring_sale: 400 M messages", ASYNC),
     ("m", "u", "q", "09:00:10 forgot password: code, valid 10 min", HL),
     ("m", "q", "w", "drain at ~110,000/s, in arrival order"),
     ("n", "w", "w", "400 M / 110,000 per second = 3,600 s", "amber"),
     ("m", "w", "u", "10:00 the code arrives", HL),
     ("n", "u", "u", "expired 50 minutes ago", "red")])

# challenge 3: the case, then the mechanism
seq("seq-c3-cancel",
    [("pm", "Marketing PM", "person"), ("api", "Notification API", "container"), ("db", "Campaign row", "db"),
     ("q", "Bulk queue", "queue"), ("w", "Dispatchers", "container")],
    [("m", "pm", "api", "09:00 start campaign c-55: 400 M users"),
     ("m", "api", "q", "expand into jobs", ASYNC),
     ("n", "w", "w", "09:12 80 M sent; 40 M already queued", "amber"),
     ("m", "pm", "api", "09:12:08 there is a typo: cancel"),
     ("m", "api", "db", "state = cancelled"),
     ("m", "q", "w", "40 M queued jobs keep coming", HL),
     ("n", "w", "w", "six more minutes of the typo", "red")])

seq("seq-killswitch",
    [("pm", "Marketing PM", "person"), ("api", "Notification API", "container"), ("db", "Campaign row", "db"),
     ("rd", "State cache", "db"), ("wk", "Dispatchers", "container")],
    [("m", "pm", "api", "POST /v1/campaigns/c-55:cancel"),
     ("m", "api", "db", "state = halted, halted_at = now"),
     ("m", "api", "rd", "add c-55 to halted set; publish halt c-55", HL),
     ("r", "api", "pm", "200: halted, sent 80.1 M"),
     ("m", "rd", "wk", "push: halt c-55 (< 1 s)", ASYNC),
     ("m", "wk", "rd", "every 2 s: re-read the halted set"),
     ("n", "wk", "wk", "before each send: c-55 halted? drop", "blue"),
     ("m", "wk", "db", "count dropped jobs as halted"),
     ("n", "pm", "pm", "no new send for c-55 after 5 s at worst", "green")], width=1700)

# challenge 4: the case, then the mechanism
seq("seq-c4-dup",
    [("w", "Dispatcher", "container"), ("fcm", "Push provider", "ext"), ("sms", "SMS provider", "ext"),
     ("ph", "Phone", "person")],
    [("m", "w", "fcm", "14:00:00.0 push n-901"),
     ("n", "w", "w", "no answer after 1,000 ms", "amber"),
     ("m", "w", "sms", "14:00:01.0 'failed', so send SMS ($0.02)", HL),
     ("m", "sms", "ph", "SMS arrives"),
     ("m", "fcm", "ph", "14:00:02.4 the push arrives too", HL),
     ("n", "ph", "ph", "the same alert twice", "red"),
     ("n", "w", "w", "30-min push outage: 13.5 M SMS = $270 k", "red")])

seq("seq-fallback",
    [("wk", "Dispatcher", "container"), ("pv", "Push provider", "ext"), ("app", "User's app", "person"),
     ("api", "Notification API", "container"), ("rd", "State cache", "db")],
    [("m", "wk", "pv", "push n-901, collapse n-901, expires +15 s"),
     ("r", "pv", "wk", "socket timeout at 1 s: unknown", HL),
     ("m", "wk", "pv", "retry the same push, same IDs"),
     ("m", "pv", "app", "delivered at t = 4 s", ASYNC),
     ("m", "app", "api", "ack n-901"),
     ("m", "api", "rd", "n-901 = delivered"),
     ("n", "wk", "wk", "t = 18 s: wait and expiry both passed", "amber"),
     ("m", "wk", "rd", "set channel = email IF not delivered"),
     ("r", "rd", "wk", "refused: already delivered", HL),
     ("n", "wk", "wk", "no second channel", "green")], width=1700)

# challenge 5: the case
seq("seq-c5-rot",
    [("gr", "Growth team", "person"), ("w", "Dispatchers", "container"), ("pv", "Providers", "ext"),
     ("al", "Shared tablet", "person")],
    [("m", "w", "pv", "month 6: push to 150 M dead tokens"),
     ("r", "pv", "w", "410 Unregistered, ignored, sent again", HL),
     ("m", "gr", "w", "Tue 11:00 email a two-year-old list"),
     ("r", "pv", "w", "6.2 % hard bounces on our one domain", HL),
     ("n", "pv", "pv", "domain throttled: reset mail goes to spam", "red"),
     ("n", "al", "al", "Alice logs out; Bob logs in", "amber"),
     ("m", "w", "al", "Alice's message preview, on Bob's screen", HL)])

# challenge 6: the case
seq("seq-c6-silent",
    [("u", "User in Germany", "person"), ("w", "SMS adapter", "container"), ("v", "SMS vendor A", "ext"),
     ("c", "Carrier (+49)", "ext"), ("d", "Dashboards", "container")],
    [("m", "u", "w", "16:00 request a login code"),
     ("m", "w", "v", "send SMS"),
     ("r", "v", "w", "201 queued, 45 ms"),
     ("m", "v", "c", "hand to the carrier route", ASYNC),
     ("n", "c", "c", "route stalled: nothing reaches phones", "red"),
     ("m", "w", "d", "success 100 %, queue lag 0", HL),
     ("n", "v", "v", "delivery receipts for +49: 98 % to 4 %", "amber"),
     ("n", "u", "u", "16:40 users report: still no codes", "red")], width=1700)


# ── chapter 3.2: the conceptual model (Chen) ──
c = er.Chen(1600, 700, size=24)
c.entity("te", 180, 170, "TENANT")
c.rel("sub", 480, 170, "SUBMITS")
c.entity("n", 830, 170, "NOTIFICATION", kind="focus")
c.rel("rcv", 1180, 170, "RECEIVES")
c.entity("u", 1460, 170, "USER")
c.entity("tm", 220, 470, "TEMPLATE")
c.rel("rnd", 500, 340, "RENDERS")
c.entity("cp", 830, 500, "CAMPAIGN")
c.rel("grp", 830, 340, "GROUPS")
c.entity("dv", 1460, 500, "DEVICE")
c.rel("own", 1460, 340, "OWNS")
c.attr("tid", 180, 50, "tenant_id", of="te", key=True)
c.attr("nid", 690, 50, "notif_id", of="n", key=True)
c.attr("key", 990, 50, "idempotency_key", of="n")
c.attr("uid", 1460, 50, "user_id", of="u", key=True)
c.link("te", "sub", "1"); c.link("sub", "n", "N", total=True)
c.link("n", "rcv", "N", total=True); c.link("rcv", "u", "1")
c.link("tm", "rnd", "1"); c.link("rnd", "n", "N")
c.link("cp", "grp", "1"); c.link("grp", "n", "N")
c.link("u", "own", "1"); c.link("own", "dv", "N")
c.note(150, 575, 1180, "One (tenant, user, idempotency key) is at most ONE notification: that cardinality is the protected property")
c.legend(1380, 560, size=18, rows=["rect", "dia", "key", "dbl"])
c.save(OUT / "erd-concept.svg", order=["n", "te", "sub", "u", "rcv", "tm", "rnd", "cp", "grp", "dv", "own"])


# ── chapter 3.3 and the challenges: ONE physical model, built column group by column group ──
STAGES = ("3a", "3b", "C1", "C2", "C3", "C4", "C5", "C6")
e = er.ERD(1720, 880, size=23, stages=STAGES)
e.entity("nt", 10, 16, 375, "notification", [
    ("user_id", "bigint", "PK"), ("day", "date", "PK"), ("notif_id", "uuid", "PK"),
    ("tenant_id", "int", ""), ("idem_key", "text", ""), ("template_id", "text", ""), ("vars", "json", ""),
    ("state", "enum", ""), ("campaign_id", "uuid", "", "3b"), ("deliver_after", "timestamp", "", "C1")], kind="focus")
e.entity("pr", 455, 16, 375, "user_preference", [
    ("user_id", "bigint", "PK"), ("channels", "bitmask", ""), ("tz", "text", ""), ("quiet_hours", "range", ""),
    ("suppressed", "text[]", "", "C5")], since="3b")
e.entity("tp", 900, 16, 365, "template", [
    ("template_id", "text", "PK"), ("tenant_id", "int", ""), ("body", "per locale", ""), ("var_schema", "json", ""),
    ("priority_class", "enum", "", "C2")], since="3b")
e.entity("cp", 1345, 16, 365, "campaign", [
    ("campaign_id", "uuid", "PK"), ("template_id", "text", "FK"), ("audience_ref", "uri", ""), ("state", "enum", ""),
    ("sent_count", "bigint", "", "C3"), ("halted_at", "timestamp", "", "C3")], since="3b")
y2 = e.below("nt", "pr", "tp", "cp", gap=60)
e.entity("da", 10, y2, 375, "delivery_attempt", [
    ("notif_id", "uuid", "PK"), ("attempt_no", "int", "PK"), ("channel", "enum", ""), ("vendor_msg_id", "text", ""),
    ("status", "enum", "")], since="C4")
e.entity("dv", 455, y2, 375, "device_token", [
    ("device_id", "uuid", "PK"), ("user_id", "bigint", "FK"), ("token", "text", ""), ("platform", "enum", ""),
    ("revoked_at", "timestamp", "", "C5")], since="3b")
e.entity("rs", 900, y2, 365, "cache by {u}", [
    ("dedup:{u}:{key}", "72 h", ""), ("cap:{u}:{day}", "24 h", ""), ("pref:{u}", "copy", ""),
    ("bucket:{tenant}", "tokens", "", "C2"), ("halted", "set", "", "C3")], kind="redis", since="C1")
e.entity("rr", 1345, y2, 365, "receipt_rollup", [
    ("minute", "timestamp", "PK"), ("route", "chan+vendor", "PK"), ("prefix", "text", "PK"), ("accepted", "bigint", ""),
    ("receipts", "bigint", "")], since="C6")
e.rel("pr", "nt", "1", "N", src="l:@user_id", dst="r:@user_id", via="elbow")
e.rel("tp", "cp", "1", "N", src="r:@template_id", dst="l:@template_id", via="elbow")
e.rel("pr", "dv", "1", "N", src="b:0.5", dst="t:0.5")
e.rel("nt", "da", "1", "N", src="b:0.5", dst="t:0.5")
e.legend()
e.save(OUT / "erd-3a.svg", upto="3a",
       order=["nt", ("nt.user_id", "nt.day", "nt.notif_id"), ("nt.tenant_id", "nt.idem_key"),
              ("nt.template_id", "nt.vars"), "nt.state"])
e.save(OUT / "erd-3b.svg", upto="3b", reveal="new", order=["pr", "dv", "tp", "cp", "nt.campaign_id"])
e.save(OUT / "erd-c1.svg", upto="C1", reveal="new", order=["rs", "nt.deliver_after"])
e.save(OUT / "erd-c2.svg", upto="C2", reveal="new", order=["tp.priority_class", "rs.bucket:{tenant}"])
e.save(OUT / "erd-c3.svg", upto="C3", reveal="new", order=[("cp.sent_count", "cp.halted_at"), "rs.halted"])
e.save(OUT / "erd-c4.svg", upto="C4", reveal="new", order=["da"])
e.save(OUT / "erd-c5.svg", upto="C5", reveal="new", order=["pr.suppressed", "dv.revoked_at"])
e.save(OUT / "erd-c6.svg", upto="C6", reveal="new", order=["rr"])
e.save(OUT / "erd-physical.svg", reveal="none")                 # the recap: the whole model, once


# ── the lifecycle: chapter 3 has only what the FRs need; challenges 1 and 4 add the waiting states ──
m = States(1720, 600, box=(284, 136), size=29)
m.state("ac", 90, 60, "Accepted", "202 + notif ID")
m.start("ac")
m.state("sn", 650, 60, "Sent", "a provider took it")
m.go("ac", "sn", "governed, sent")
m.state("ok", 1210, 60, "Delivered", "receipt or inbox", kind="final")
m.go("sn", "ok", "receipt")
m.state("sp", 90, 400, "Suppressed", "opted out", kind="warn")
m.go("ac", "sp", "preferences")
m.state("hl", 650, 400, "Halted", "campaign stopped", kind="warn")
m.go("ac", "hl", "halt")
m.state("fl", 1210, 400, "Failed", "gave up", kind="warn")
m.go("sn", "fl", "no route")
m.save(OUT / "state-notif-v1.svg")

m = States(1720, 600, box=(284, 136), size=29)
m.state("ac", 90, 60, "Accepted", "202 + notif ID")
m.start("ac")
m.state("sn", 500, 60, "Sent", "provider took it")
m.go("ac", "sn", "governed")
m.state("wt", 910, 60, "Awaiting", "receipt, 15 s")
m.go("sn", "wt", "no receipt")
m.state("ok", 1320, 60, "Delivered", "receipt or ack", kind="final")
m.go("wt", "ok", "ack")
m.state("df", 90, 400, "Deferred", "until 08:00")
m.go("ac", "df", "quiet", bend=130)
m.go("df", "ac", "wake", bend=130)
m.state("sp", 500, 400, "Suppressed", "duplicate, cap", kind="warn")
m.go("ac", "sp", "blocked")
m.state("hl", 910, 400, "Halted", "kill switch", kind="warn")
m.go("sn", "hl", "halt")
m.state("fl", 1320, 400, "Failed", "channels spent", kind="warn")
m.go("wt", "fl", "give up")
m.save(OUT / "state-notif.svg")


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


def push_chain():
    """Primer 1: how a push reaches a phone, and what each answer means."""
    figure("push-chain", 1600, 620, [
        ("app", box(40, 70, 380, 190, "Our app on a phone", ["asks the OS to register", "gets a device token"], BLUE, "#e8f0fe")),
        ("us", box(610, 70, 380, 190, "Our platform", ["stores token to user", "cannot reach the phone"], INK, "#f8f9fa") +
               arrow(420, 165, 604, 165, "token")),
        ("gw", box(1180, 70, 380, 190, "APNs / FCM", ["the OS vendor's", "push gateway"], GREY, "#f8f9fa") +
               arrow(990, 130, 1174, 130, "send") + arrow(1174, 205, 996, 205, "200: accepted", 30)),
        ("dev", arrow(1370, 262, 1370, 394, "", 0, BLUE) +
                T(1350, 337, "delivered later, if the phone is reachable", 21, BLUE, 700, "end") +
                box(1180, 400, 380, 150, "The phone", ["may be off for hours"], BLUE, "#e8f0fe")),
        ("ack", box(610, 400, 380, 150, "The app's own ack", ["our only proof of arrival"], GREEN, "#e6f4ea") +
                arrow(1178, 475, 996, 475, "ack", -14, GREEN) + arrow(800, 398, 800, 266, "", 0, GREEN)),
    ], extra=ARROW)


def token_life():
    """Primer 2: a device token changes without telling us."""
    rows = [("a", "Reinstall or restore", "the OS issues a new token; the old one dies", BLUE, "#e8f0fe"),
            ("b", "Uninstall", "we learn it only on the next send: APNs 410, FCM UNREGISTERED", RED, "#fce8e6"),
            ("c", "Logout, then another login", "same phone, same token, a different person", AMBER, "#fef7e0"),
            ("d", "So", "a token is a lease on an installation, not a property of a user", GREEN, "#e6f4ea")]
    units = []
    for i, (k, a, b, col, fill) in enumerate(rows):
        y = 40 + i * 130
        units.append((k, R(40, y, 1520, 104, fill, col, rx=12) + T(70, y + 64, a, 28, col, 800) + T(560, y + 64, b, 25, INK, 500)))
    figure("token-life", 1600, 580, units)


def hook():
    p = [T(40, 50, "One user, twenty product teams, four channels", 30, INK, 800)]
    stages = [("20 teams firing", "1 B / day", ["116,000/s at campaign peak:", "retries, promos and 2FA", "codes arrive together"], BLUE, "#e8f0fe"),
              ("1 phone, 1 person", "500 M", ["asleep, opted out, or on", "a new device: someone", "must decide before we send"], AMBER, "#fef7e0"),
              ("4 channels", "$0 → $0.02", ["push and in-app ~$0,", "email $0.10 per thousand,", "SMS $0.02 each"], GREEN, "#e6f4ea")]
    for i, (name, n, note, col, fill) in enumerate(stages):
        x = 60 + i * 510
        p += [R(x, 100, 470, 290, fill, col, rx=14), T(x + 24, 152, name, 30, col, 800), T(x + 24, 222, n, 46, INK, 800)]
        p += [T(x + 24, 280 + 32 * j, s, 23, INK, 500) for j, s in enumerate(note)]
        if i < 2: p.append(arrow(x + 476, 240, x + 504, 240))
    p += [L(60, 440, 1540, 440, BLUE, 4),
          T(60, 482, "calling the provider is the easy part; deciding whether we may call it is the platform", 25, BLUE, 800)]
    (OUT / "hook.svg").write_text(svgdoc(1600, 510, ARROW + "".join(p)))


def cost():
    """The monthly bill by channel against what naive push-to-SMS fallback adds (illustrative prices)."""
    W, H, x0, y0, top = 1600, 580, 150, 470, 130
    sc = (y0 - top) / 14.0
    p = [T(40, 48, "SMS is 2 % of volume and 97 % of the bill ($ millions, illustrative)", 28, INK, 800), L(x0, y0, W - 40, y0, GREY, 2)]
    for v in (0, 7, 14):
        y = y0 - v * sc
        p += [L(x0 - 8, y, x0, y, GREY, 2), T(x0 - 16, y + 8, f"${v} M", 22, GREY, 600, "end")]
    bars = [("Push", 0.0, "$0", "19.5 B / month", GREY), ("In-app", 0.0, "$0", "6 B / month", GREY),
            ("Email", 0.39, "$0.4 M", "3.9 B / month", BLUE), ("SMS", 12.0, "$12 M", "600 M / month", AMBER),
            ("30-min push outage", 0.27, "$0.27 M", "all push → SMS", RED), ("1-day push outage", 13.0, "$13 M", "all push → SMS", RED)]
    gw = (W - 40 - x0) / len(bars)
    for i, (label, v, txt, sub, col) in enumerate(bars):
        bx = x0 + i * gw + 46; bh = max(v * sc, 6)
        p += [R(bx, y0 - bh, gw - 92, bh, "#fce8e6" if col == RED else "#fef7e0" if col == AMBER else "#e8f0fe", col, rx=6),
              T(bx + (gw - 92) / 2, y0 - bh - 14, txt, 24, INK, 800, "middle"),
              T(bx + (gw - 92) / 2, y0 + 36, label, 22, INK, 700, "middle"),
              T(bx + (gw - 92) / 2, y0 + 68, sub, 20, GREY, 500, "middle")]
    (OUT / "cost.svg").write_text(svgdoc(W, H, "".join(p)))


push_chain()
token_life()
hook()
cost()
budget_bar(OUT / "budget.svg", [("intake + gate", 0.2, "service"), ("critical queue", 0.2, "queue"),
                                ("vendor call", 0.9, "edge"), ("vendor to device", 0.8, "data")],
           total=3.0, unit="s", spare="spare: one retry",
           title="A critical alert in 3 s p99: what is fixed, and what we may spend")
print(sorted(p.name for p in OUT.glob("*.svg")))
