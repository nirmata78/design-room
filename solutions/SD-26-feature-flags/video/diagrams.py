"""SD-26: the pictures that are not C4 views -> ./svg/ (sequences, the physical data model, the flag lifecycle, figures).
Every C4 view (context, containers, V1 -> V5, flows, challenge zooms, recap, alternate) comes from ../workspace.dsl +
../views.json through c4-structurizr; this file never draws a box of the architecture.
Run by ref_solution.py diagrams (which renders the C4 views first, into the same folder); never clears svg/."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]                     # the repo
sys.path.insert(0, str(ROOT / ".claude/skills/reference-solution/kit"))
import seqsvg as sq                                                     # noqa: E402
import erdsvg as er                                                     # noqa: E402
from statesvg import States                                             # noqa: E402
from figsvg import budget_bar, svgdoc, T, R, L                         # noqa: E402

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
    [("n", "s", "r", "the old relay pod is gone; reconnect after 0–5 s of jitter", "amber"),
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

# ── the physical data model ──
e = er.ERD(1600, 800, size=26)
e.entity("fl", 30, 40, 470, "flag  (PostgreSQL)", [("flag_key", "text", "PK"), ("kind", "release | kill | config", ""), ("owner", "team", ""),
         ("expires_at", "date", ""), ("default", "variant", "")], caption="5,000 flags; an owner and an expiry each")
e.entity("fv", 570, 40, 470, "flag_version  (PostgreSQL)", [("flag_key", "text", "PK"), ("env", "text", "PK"), ("version", "int", "PK"),
         ("rules", "jsonb", ""), ("salt", "text", ""), ("state", "text", "")], kind="focus", caption="immutable; a change is a new row")
e.entity("ch", 1110, 40, 460, "change_log  (PostgreSQL)", [("env", "text", "PK"), ("env_version", "bigint", "PK"), ("flag_key, version", "ref", "FK"),
         ("actor, reason", "text", ""), ("approved_by", "text", "")], caption="the feed and the audit; kept 7 years")
e.entity("sn", 30, e.below("fl", "fv", "ch"), 470, "snapshot  (blob store)", [("env/service/v813", "path", "PK"), ("flags", "json", ""), ("signature", "bytes", "")],
         kind="ext", caption="one object per version; replicated per region")
e.entity("rs", 570, e.below("fl", "fv", "ch"), 470, "ruleset  (SDK memory)", [("env_version", "bigint", ""), ("flags", "compiled", ""), ("loaded_from", "stream | disk", "")],
         kind="redis", caption="swapped whole, never edited in place")
e.entity("cr", 1110, e.below("fl", "fv", "ch"), 460, "client ruleset  (CDN)", [("app/env/schema", "path", "PK"), ("ETag", "v813", ""), ("rules", "client-safe", "")],
         kind="redis", caption="no user lists; one object per version")
e.rel("fv", "fl", "N", "1", src="l:@flag_key", dst="r:@flag_key", via="elbow")
e.rel("ch", "fv", "1", "1", src="l:@flag_key, version", dst="r:@version", via="elbow")
e.legend()
e.save(OUT / "erd-physical.svg", order=["fl", "fv", "ch", "sn", "rs", "cr"])

# ── the lifecycle of one flag (chapter 3, challenge 5, challenge 6) ──
m = States(1640, 600, box=(330, 140), size=31)
m.state("prop", 40, 60, "Proposed", "edit + reason")
m.start("prop")
m.state("roll", 460, 60, "Rolling out", "1 → 10 → 50 %", kind="warn")
m.go("prop", "roll", "approved")
m.state("on", 880, 60, "Fully on", "100 %, both branches live")
m.go("roll", "on", "SLOs held")
m.state("stale", 1290, 400, "Cleanup due", "30 days at 100 %", kind="warn")
m.go("on", "stale", "30 days")
m.state("arch", 1290, 60, "Archived", "code removed", kind="final")
m.go("stale", "arch", "branch deleted")
m.state("rev", 460, 400, "Reverted", "previous version", kind="bad")
m.go("roll", "rev", "SLO breach")
m.go("on", "rev", "kill")
m.save(OUT / "state-flag.svg")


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
           total=5, unit="s", title="A kill switch on a stream, against the 5 s budget (illustrative); a 30 s poll is six times over")
print(sorted(p.name for p in OUT.glob("*.svg")))
