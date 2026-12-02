"""SD-26: the pictures that are not C4 views -> ./svg/ (sequences, the physical data model, the flag lifecycle, figures).
Every C4 view (context, containers, V1 -> V5, flows, challenge zooms, recap, alternate) comes from ../workspace.dsl +
../views.json through c4-diagrams; this file never draws a box of the architecture.
Run by ref_solution.py diagrams (which renders the C4 views first, into the same folder); never clears svg/."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]                     # the repo
sys.path.insert(0, str(ROOT / ".claude/skills/reference-solution/kit"))
import seqsvg as sq                                                     # noqa: E402
import erdsvg as er                                                     # noqa: E402
from statesvg import States                                             # noqa: E402
from figsvg import budget_bar, svgdoc, T, R, L                         # noqa: E402
import json                                                             # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent / "svg"; OUT.mkdir(exist_ok=True)
INK, RED, GREEN, BLUE, GREY, AMBER = "#202124", "#ea4335", "#34a853", "#4285f4", "#5f6368", "#fbbc05"


def seq(name, parts, steps, size=25, row=56, width=1600):
    q = sq.Seq(width, size=size, row=row)
    for p in parts: q.part(*p)
    for st in steps:
        k = st[0]
        if k == "m": q.msg(st[1], st[2], st[3], **(st[4] if len(st) > 4 else {}))
        elif k == "r": q.ret(st[1], st[2], st[3], **(st[4] if len(st) > 4 else {}))
        elif k == "n": q.note(st[1], st[2], st[3], *(st[4:5]))
    q.save(OUT / f"{name}.svg")


# challenge 2: a kill switch, from the click to every instance
seq("seq-kill",
    [("e", "On-call engineer", "person"), ("f", "Flag service", "container"), ("r", "Relay, eu-west", "container"),
     ("s", "SDK, checkout-7f2", "container")],
    [("m", "e", "f", "kill new-checkout (reason: INC-1)"),
     ("n", "f", "f", "kill flag: pre-approved; commit v813 and audit row", "blue"),
     ("m", "r", "f", "NOTIFY env prod: v813", dict(kind="async")),
     ("r", "f", "r", "rows with version > 812"),
     ("m", "r", "s", "event id 813: new-checkout → off", dict(kind="async")),
     ("n", "s", "s", "813 = 812 + 1: apply, swap the ruleset", "green"),
     ("r", "s", "r", "ack 813 (applied at +0.9 s)", dict(hl=True))], width=1700)

# challenge 2 push: a relay restarts; resume by version: a compacted batch for a small gap, a snapshot for a large one
seq("seq-resume",
    [("s", "SDK", "container"), ("r", "Relay (new pod)", "container"), ("o", "Snapshot store", "container")],
    [("n", "s", "r", "the old relay pod is gone; reconnect after 0–2 s of jitter", "amber"),
     ("m", "s", "r", "GET /v1/stream, Last-Event-ID: 812"),
     ("n", "r", "r", "latest is 835: 23 behind; latest rule per flag", "blue"),
     ("r", "r", "s", "event batch, id 835: 812 → 835, one swap"),
     ("n", "s", "r", "instead, if more than 50 behind (say 235):", "amber"),
     ("r", "r", "s", "event resync_snapshot"),
     ("m", "s", "o", "GET …/prod/checkout/latest (~40 KB gzip)"),
     ("m", "s", "r", "stream again from the snapshot's version")], width=1600)

# challenge 3: start-up when everything upstream is gone
seq("seq-boot",
    [("b", "Bootstrapper", "container"), ("r", "Relay", "container"), ("o", "Snapshot store", "container"),
     ("d", "Local disk", "container")],
    [("m", "b", "r", "stream from my version: no answer in 200 ms"),
     ("m", "b", "o", "GET snapshot prod/checkout/latest"),
     ("n", "o", "o", "same region unreachable: try the replica region", "amber"),
     ("m", "b", "d", "read last-known-good: v790, 40 min old"),
     ("r", "d", "b", "ruleset v790, signature valid", dict(hl=True)),
     ("n", "b", "b", "serve now; keep retrying stream and snapshot in the background", "green")], width=1600)

# challenge 4: a mobile app in the foreground, and a silent push for a kill
seq("seq-mobile",
    [("a", "Mobile app", "container"), ("c", "Edge cache", "container"), ("o", "Snapshot store", "container"),
     ("p", "Push service", "container")],
    [("m", "a", "c", "foreground: GET client/ios/prod?schema=3, If-None-Match v812"),
     ("r", "c", "a", "304 Not Modified (99 % of calls)"),
     ("n", "c", "o", "a kill publishes v813; the edge object is replaced", "blue"),
     ("m", "p", "a", "silent push: refresh flags", dict(kind="async")),
     ("m", "a", "c", "GET …, If-None-Match v812"),
     ("r", "c", "a", "200 v813: 18 KB; evaluated on the device", dict(hl=True))], width=1700)

# ── chapter 3.1: one journey per functional requirement ──
seq("j-eval",
    [("h", "Checkout handler", "container"), ("s", "Flag SDK (in process)", "container"), ("m", "Ruleset in memory", "db")],
    [("m", "h", "s", "flag(\"new-checkout\", user u-4411, default false)"),
     ("m", "s", "m", "get(\"new-checkout\"): one pointer read, no lock"),
     ("r", "m", "s", "v14: rules [segment beta: on], then 10 %"),
     ("n", "s", "s", "u-4411 is not in beta: decide the 10 %, the same way every time", "amber"),
     ("r", "s", "h", "true, in ~1 µs, no network", dict(hl=True))], width=1600)

seq("j-poll",
    [("s", "Flag SDK, checkout-7f2", "container"), ("f", "Flag service", "container"), ("d", "Flag store", "db")],
    [("n", "s", "s", "every 30 s, on its own clock", "blue"),
     ("m", "s", "f", "GET /v1/rulesets/prod/checkout"),
     ("m", "f", "d", "latest version of the ~300 flags checkout uses"),
     ("r", "d", "f", "rows, as of env_version 812"),
     ("r", "f", "s", "200: ruleset v812, ~300 KB"),
     ("n", "s", "s", "build an immutable ruleset; swap one pointer", "green")], width=1600)

seq("j-change",
    [("e", "Engineer", "person"), ("f", "Flag service", "container"), ("d", "Flag store", "db")],
    [("m", "e", "f", "new-checkout in prod: 10 % → 20 %, reason, If-Match v14"),
     ("n", "f", "f", "still v14? a concurrent edit would have made it v15", "amber"),
     ("m", "f", "d", "one transaction: env_version 813, flag_version 15, change row"),
     ("r", "d", "f", "committed"),
     ("r", "f", "e", "200: version 15, env_version 813", dict(hl=True)),
     ("n", "f", "f", "a kill is the same write with rollout 0, and no review", "blue")], width=1600)

seq("j-explain",
    [("p", "PM", "person"), ("f", "Flag service", "container"), ("d", "Flag store", "db")],
    [("m", "p", "f", "why did u-4411 get the new checkout at 14:00?"),
     ("m", "f", "d", "which env_version was live at 14:00?"),
     ("r", "d", "f", "813: new-checkout v15, rollout 20 %"),
     ("n", "f", "f", "run the SDK's evaluator on v15 and u-4411", "blue"),
     ("r", "f", "p", "true: rollout, bucket 731 < 2,000; changed by eng@ at 11:02", dict(hl=True))], width=1600)

# ── challenge traces, as sequences ──
seq("seq-c1-kill",
    [("e", "On-call", "person"), ("f", "Flag service", "container"), ("a", "SDK on server A", "container"),
     ("b", "SDK on server B", "container")],
    [("n", "f", "f", "14:02 new-checkout at 50 %: payment errors climb to 4 %", "amber"),
     ("m", "e", "f", "14:05:00 kill new-checkout"),
     ("n", "f", "f", "commit env_version 813: rollout 0", "blue"),
     ("m", "a", "f", "14:05:01 poll (last one at 14:04:31)"),
     ("r", "f", "a", "v813: off after 1 s"),
     ("n", "b", "b", "B polled at 14:04:59.9: its next poll is 30 s away", "amber"),
     ("m", "b", "f", "14:05:29.9 poll"),
     ("r", "f", "b", "v813: 29.9 s of failed payments on B", dict(hl=True))], width=1700)

seq("seq-ru1-how",
    [("s", "SDK", "container"), ("f", "Flag service", "container"), ("d", "Flag store", "db")],
    [("m", "s", "f", "GET …/prod/checkout, If-None-Match: \"v812\""),
     ("r", "f", "s", "304 Not Modified: a few hundred bytes"),
     ("n", "s", "s", "5 s later, the same: 2,000 of these a second, fleet-wide", "blue"),
     ("n", "d", "d", "an edit commits env_version 813", "blue"),
     ("m", "s", "f", "GET …, If-None-Match: \"v812\""),
     ("r", "f", "s", "200 v813: the whole 300 KB ruleset", dict(hl=True)),
     ("n", "s", "s", "the version is the ETag: unchanged costs a 304", "green")], width=1600)

seq("seq-ru1-breaks",
    [("e", "On-call", "person"), ("f", "Flag service", "container"), ("s", "SDK, server B", "container"),
     ("x", "Other 9,999 SDKs", "container")],
    [("m", "s", "f", "14:04:59.9 poll: 304"),
     ("m", "e", "f", "14:05:00.0 kill: env_version 813"),
     ("n", "s", "s", "next poll due 14:05:04.9; GC pause and jitter: +1.4 s", "amber"),
     ("m", "s", "f", "14:05:06.3 poll"),
     ("n", "f", "f", "the other 9,999 miss their ETag in the same 5 s", "amber"),
     ("m", "x", "f", "9,999 × GET: 9,999 × 300 KB = 3 GB in 5 s"),
     ("r", "f", "s", "times out at 1 s under the herd; retry at 14:05:08.1", dict(hl=True)),
     ("n", "s", "s", "8.1 s, against a 5 s kill budget: estimate 3", "amber")], width=1700)

seq("seq-ru2-how",
    [("f", "Flag service", "container"), ("k", "Watch store (etcd)", "db"), ("s", "SDK × 10,000", "container")],
    [("m", "s", "k", "watch /flags/prod/checkout/ from revision 812", dict(kind="async")),
     ("m", "f", "k", "put /flags/prod/checkout/new-checkout = killed"),
     ("n", "k", "k", "consensus commit: revision 813, in order", "blue"),
     ("m", "k", "s", "watch event, revision 813", dict(kind="async")),
     ("n", "s", "s", "applied in well under a second: ordered, resumable", "green")], width=1600)

seq("seq-ru2-breaks",
    [("s", "SDKs in zone b (3,300)", "container"), ("k", "Watch store (etcd)", "db"), ("l", "Lock and leader users", "container")],
    [("n", "s", "s", "a network flap in zone b: 3,300 watches drop for 20 min", "amber"),
     ("n", "k", "k", "a bulk import runs: history is compacted below 900", "blue"),
     ("m", "s", "k", "re-watch from revision 812"),
     ("r", "k", "s", "error: required revision has been compacted"),
     ("m", "s", "k", "3,300 × list /flags/prod/…: 3,300 × 300 KB ≈ 1 GB"),
     ("m", "l", "k", "leader-election heartbeats and lock renewals"),
     ("r", "k", "l", "slow: the consensus leader is busy serving re-lists", dict(hl=True)),
     ("n", "k", "k", "10,000 watchers on the company's coordination store: estimate 4", "amber")], width=1700)

seq("seq-c2-deploy",
    [("k", "Deploy (checkout)", "container"), ("s", "New SDK × 2,000", "container"), ("r", "Relay", "container"),
     ("d", "Flag store", "db")],
    [("n", "d", "d", "09:00 the primary fails; failover is stuck", "amber"),
     ("m", "r", "d", "09:01 relay restart: load changes after 812"),
     ("r", "d", "r", "connection refused"),
     ("m", "k", "s", "09:04 start 2,000 new pods"),
     ("m", "s", "r", "stream from: no version yet"),
     ("n", "s", "s", "waiting for a first ruleset: readiness probe fails", "amber"),
     ("r", "s", "k", "09:06 not ready; the old pods are already gone", dict(hl=True))], width=1700)

seq("seq-c3-campaign",
    [("a", "3 M apps", "container"), ("f", "Flag service", "container"), ("e", "Engineers", "person")],
    [("n", "a", "a", "10:00 a marketing push lands: 50,000 opens a second", "amber"),
     ("m", "a", "f", "POST /v1/evaluate {user, country, app 4.9} × 50,000/s"),
     ("n", "f", "f", "p99 40 ms → 2 s: every response is per user, uncachable", "amber"),
     ("m", "e", "f", "PUT a flag change"),
     ("r", "f", "e", "timeout", dict(hl=True)),
     ("r", "f", "a", "10:00:20 apps time out: the banner flag shows its default, off", dict(hl=True))], width=1700)

seq("seq-c4-change",
    [("p", "PM", "person"), ("f", "Flag service", "container"), ("r", "Relays, 3 regions", "container"),
     ("s", "Payments, everywhere", "container")],
    [("m", "p", "f", "11:00:00 payments-v2: segment EU → everyone, 100 %"),
     ("n", "f", "f", "saved: env_version 1,207, live at once", "blue"),
     ("m", "f", "r", "patch 1,207", dict(kind="async")),
     ("m", "r", "s", "11:00:02 every instance, every region", dict(kind="async")),
     ("n", "s", "s", "payments-v2 has a bug for non-EU cards: failures everywhere", "amber"),
     ("n", "p", "p", "11:09 found through a support spike; the kill itself takes 2 s", "amber")], width=1700)

seq("seq-c5-stale",
    [("x", "Proxy, zone b", "container"), ("s", "300 SDKs, zone b", "container"), ("r", "Relay", "container"),
     ("m", "Monitoring", "ext")],
    [("m", "x", "s", "13:30 cuts every connection after 60 s"),
     ("m", "s", "r", "reconnect: fallback URL has a typo, never reached"),
     ("n", "s", "s", "13:31 stuck at env_version 790", "amber"),
     ("m", "r", "s", "14:10 kill new-search: reaches every stream it holds", dict(kind="async")),
     ("n", "s", "s", "… except these 300, which hold no stream", "amber"),
     ("r", "r", "m", "relays, flag service, store: all green", dict(hl=True))], width=1700)

# ── chapter 3.2: the conceptual model (Chen) ──
c = er.Chen(1600, 640, size=23)
c.entity("sv", 150, 330, "SERVICE")
c.entity("fl", 590, 330, "FLAG")
c.entity("fv", 1030, 330, "VERSION", weak=True)
c.entity("ch", 1460, 330, "CHANGE")
c.rel("us", 370, 330, "USES")
c.rel("ha", 810, 330, "HAS")
c.rel("by", 1245, 330, "MADE BY")
c.attr("svn", 150, 160, "service", of="sv", key=True)
c.attr("fk", 520, 160, "flag_key", of="fl", key=True)
c.attr("kd", 680, 160, "kind", of="fl")
c.attr("vv", 960, 160, "env, version", of="fv", partial=True)
c.attr("ev", 1360, 160, "env_version", of="ch", key=True)
c.attr("ac", 1530, 220, "actor", of="ch")
c.link("sv", "us", "N"); c.link("us", "fl", "M")
c.link("fl", "ha", "1"); c.link("ha", "fv", "N", total=True)
c.link("fv", "by", "1", total=True); c.link("by", "ch", "1")
c.note(140, 500, 1120, "Each CHANGE makes exactly one VERSION and takes the next env_version of its environment: one gapless sequence per environment")
c.legend(1330, 470, size=18, rows=["rect", "dia", "key", "dbl"])
c.save(OUT / "erd-concept.svg", order=["sv", "fl", "us", "fv", "ha", "ch", "by"])

# ── chapter 3.3 and the challenges: ONE physical model, built column group by column group ──
STAGES = ("3a", "3b", "C2", "C3", "C4", "C5")
e = er.ERD(1600, 760, size=22, stages=STAGES)
e.entity("fl", 20, 24, 360, "flag", [
    ("flag_key", "text", "PK"), ("kind", "enum", ""), ("owner", "team", ""), ("default", "variant", ""),
    ("client_safe", "bool", "", "C3"), ("risk", "enum", "", "C4"), ("expires_at", "date", "", "C5")])
e.entity("fv", 420, 24, 400, "flag_version", [
    ("flag_key", "text", "PK"), ("env", "text", "PK"), ("version", "int", "PK"), ("rules", "jsonb", ""),
    ("rollout_bp", "0 … 10,000", ""), ("salt", "text", ""), ("state", "enum", "")], kind="focus",
    caption="immutable: a change is a new row")
e.entity("cl", 860, 24, 400, "change_log", [
    ("env", "text", "PK"), ("env_version", "bigint", "PK"), ("flag_key", "text", "FK"), ("version", "int", "FK"),
    ("actor", "text", ""), ("reason", "text", ""), ("approved_by", "text", "", "C4")], since="3b",
    caption="the delivery feed and the audit")
e.entity("eh", 1300, 24, 280, "env_head", [("env", "text", "PK"), ("version", "bigint", "")], since="3b",
    caption="its row lock orders commits")
y2 = e.below("fl", "fv", "cl", "eh", gap=44)
e.entity("rs", 20, y2, 345, "ruleset", [
    ("env_version", "bigint", ""), ("flags", "compiled map", ""), ("loaded_from", "enum", "", "C2")],
    kind="redis", since="3b", caption="in each SDK's memory")
e.entity("sn", 400, y2, 360, "snapshot", [
    ("prod/checkout/813", "path", "PK"), ("flags", "json", ""), ("signature", "bytes", "")], kind="ext", since="C2", caption="blob store, every region")
e.entity("cr", 800, y2, 360, "client_ruleset", [
    ("ios/prod/schema-3", "path", "PK"), ("etag", "\"v813\"", ""), ("rules", "client-safe only", "")], kind="redis", since="C3", caption="on the CDN")
e.entity("ro", 1200, y2, 380, "rollout", [
    ("env_version", "bigint", "PK"), ("step_pct", "int", ""), ("region", "text", ""), ("verdict", "enum", "")],
    since="C4")
e.rel("fv", "fl", "N", "1", src="l:@flag_key", dst="r:@flag_key", via="elbow")
e.rel("cl", "fv", "1", "1", src="l:@version", dst="r:@version", via="elbow")
e.legend()
e.save(OUT / "erd-3a.svg", upto="3a",
       order=["fl", ("fl.kind", "fl.owner", "fl.default"), "fv", ("fv.rules", "fv.rollout_bp", "fv.salt"), "fv.state"])
e.save(OUT / "erd-3b.svg", upto="3b", reveal="new", order=["cl", "eh", "rs"])
e.save(OUT / "erd-c2.svg", upto="C2", reveal="new", order=["sn", "rs.loaded_from"])
e.save(OUT / "erd-c3.svg", upto="C3", reveal="new", order=["cr", "fl.client_safe"])
e.save(OUT / "erd-c4.svg", upto="C4", reveal="new", order=[("fl.risk", "cl.approved_by"), "ro"])
e.save(OUT / "erd-c5.svg", upto="C5", reveal="new")
e.save(OUT / "erd-physical.svg", reveal="none")                 # the recap: the whole model, once

# ── the lifecycle of one flag: only what the FRs need ──
m = States(1640, 560, box=(330, 140), size=31)
m.state("off", 40, 60, "Off", "created; default served")
m.start("off")
m.state("roll", 460, 60, "Rolling out", "0 < rollout < 100 %", kind="warn")
m.go("off", "roll", "rollout > 0")
m.state("on", 880, 60, "Fully on", "100 %, both branches live")
m.go("roll", "on", "rollout 100 %")
m.state("arch", 1290, 60, "Archived", "branch removed", kind="final")
m.go("on", "arch", "code cleaned up")
m.state("kill", 670, 370, "Killed", "rollout 0 at once", kind="bad")
m.go("roll", "kill", "kill")
m.go("on", "kill", "kill")
m.save(OUT / "state-flag.svg")


# ── chapter 1 · background primer: what a flag is, and server-sent events ──
def figure(name, w, h, units, extra=""):
    body = extra + "".join(f'<g data-k="{k}">{x}</g>' for k, x in units)
    (OUT / f"{name}.svg").write_text(svgdoc(w, h, body))
    (OUT / f"{name}.steps.json").write_text(json.dumps([[k] for k, _ in units]))


def anatomy_fig():
    head = [R(60, 70, 700, 80, INK, INK, rx=10), T(84, 122, "new-checkout   kind: release   env: prod", 25, "#ffffff", 800)]
    rows = [("1", "if user.segment = beta-testers", "→ on", BLUE, "#e8f0fe"),
            ("2", "if user.country in [BR, IN]", "→ off", BLUE, "#e8f0fe"),
            ("3", "else 10 % of users", "→ on", GREEN, "#e6f4ea"),
            ("4", "everyone else", "→ off (the default)", GREY, "#f1f3f4")]
    units = [("head", "".join(head))]
    for i, (n, cond, out, col, fill) in enumerate(rows):
        y = 170 + i * 84
        units.append((f"r{n}", R(60, y, 700, 70, fill, col, rx=8) + T(84, y + 45, f"{n}.  {cond}", 24, INK, 700) +
                      T(740, y + 45, out, 24, col, 800, "end")))
    side = [("ruleset", "every flag a service uses, as data, in its memory: ~300 per service"),
            ("evaluate", "top to bottom; the first rule that matches decides"),
            ("default", "what the code ran before the flag existed")]
    for i, (k, t) in enumerate(side):
        y = 190 + i * 110
        units.append((f"s{i}", R(830, y, 720, 90, "#ffffff", "#dadce0", rx=10) + T(854, y + 38, k, 24, BLUE, 800) +
                      T(854, y + 72, t, 21, INK, 500)))
    figure("ff-anatomy", 1600, 540, units)


def sse_fig():
    lines = [("req", "GET /v1/stream?env=prod&service=checkout", "the SDK opens one HTTP request …"),
             ("acc", "Last-Event-ID: 812", "… saying the last event it applied"),
             ("ok", "200 OK   Content-Type: text/event-stream", "… and the response never ends"),
             ("hb", ": keepalive", "a comment line every 5 s keeps proxies open"),
             ("ev", "id: 813   event: patch   data: {…}", "an event: an ID, a type, the data, a blank line")]
    units = []
    for i, (k, code_, note) in enumerate(lines):
        y = 70 + i * 92
        units.append((k, R(60, y, 860, 72, "#f8f9fa", "#dadce0", rx=8) + T(84, y + 46, code_, 23, INK, 700) +
                      T(950, y + 46, note, 22, GREY, 600)))
    figure("sse-wire", 1600, 540, units)


anatomy_fig()
sse_fig()


def tension():
    """Three requirements that pull against each other."""
    p = [T(40, 50, "5,000 flags, 10,000 instances, 100 M phones: three things the design must do at once", 28, INK, 800)]
    stages = [("Fast", "Evaluate locally", "~1 µs, no network", "every check reads a ruleset already in memory", BLUE, "#e8f0fe"),
              ("Unbreakable", "Delivery can't hurt", "always starts", "an outage of the flag system never stops a service", GREEN, "#e6f4ea"),
              ("Urgent", "A kill in seconds", "≤ 5 s to servers", "the one change that must beat every cache", RED, "#fce8e6")]
    for i, (t, name, n, note, col, fill) in enumerate(stages):
        x = 60 + i * 510
        p += [R(x, 100, 470, 270, fill, col, rx=14), T(x + 24, 150, t, 30, col, 800), T(x + 24, 196, name, 26, INK, 800),
              T(x + 24, 250, n, 32, INK, 800)]
        words, line, ys = note.split(), "", 296
        for w_ in words:
            if len(line) + len(w_) > 36: p.append(T(x + 24, ys, line, 22, INK, 500)); line, ys = w_, ys + 30
            else: line = (line + " " + w_).strip()
        p.append(T(x + 24, ys, line, 22, INK, 500))
    p += [L(60, 420, 1540, 420, BLUE, 4), T(60, 462, "caches make it fast and safe …", 24, BLUE, 800),
          T(1540, 462, "… and a kill switch has to beat every cache", 24, RED, 800, "end")]
    (OUT / "tension.svg").write_text(svgdoc(1600, 490, "".join(p)))


def bucketing():
    """Deterministic buckets: a rollout from 10 % to 20 % only adds users."""
    p = [T(40, 48, "bucket b = hash(salt + key) mod 10,000; on if b < rollout_bp; 1 bucket = 0.01 %", 28, INK, 800)]
    rows = [("rollout_bp 1000", 1000, "10 %: buckets 0–999 are on"),
            ("rollout_bp 2000", 2000, "20 %: 0–999 stay on, 1,000 more join")]
    y = 110
    for title, upto, note in rows:
        p.append(T(60, y + 40, title, 26, INK, 800))
        p.append(R(300, y, 1240, 60, "#f1f3f4", GREY, rx=6, sw=1.6))
        p.append(R(300, y, 1240 * upto / 10000, 60, "#e6f4ea", GREEN, rx=6))
        p.append(T(300 + 1240 * upto / 10000 + 20, y + 40, note, 23, INK, 600))
        y += 120
    p.append(T(60, y + 30, "user 4411 → bucket 731: in at 10 %, in at 20 %, on every server, after every restart", 25, GREEN, 800))
    p.append(T(60, y + 80, "a new salt per flag: a different 10 % of users for each experiment", 24, GREY, 700))
    (OUT / "bucketing.svg").write_text(svgdoc(1600, 470, "".join(p)))


tension()
bucketing()
budget_bar(OUT / "budget.svg", [("commit + notify", 0.5, "data"), ("relay fan-out", 1.0, "service"), ("apply in the SDK", 0.5, "service")],
           total=5, unit="s", title="A kill on a stream against the 5 s budget: 2 s used, 3 s spare for a reconnect (illustrative)")
print(sorted(p.name for p in OUT.glob("*.svg")))
