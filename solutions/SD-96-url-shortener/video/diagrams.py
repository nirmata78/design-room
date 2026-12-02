"""SD-96: the pictures that are not C4 views -> ./svg/ (sequences, the data models, the link lifecycle, figures).
Every C4 view (context, containers, V1 -> V5, flows, challenge breaks and zooms, runner-ups, recap, alternate) comes from
../workspace.dsl + ../views.json through c4-diagrams; this file never draws a box of the architecture.
Run by ref_solution.py diagrams (which renders the C4 views first, into the same folder); never clears svg/."""
import json
import math
import pathlib
import sys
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


def figure(name, w, h, units, extra=""):
    """A figure revealed one unit per step (data-k groups + a .steps.json), like a sequence."""
    body = extra + "".join(f'<g data-k="{k}">{x}</g>' for k, x in units)
    (OUT / f"{name}.svg").write_text(svgdoc(w, h, body))
    (OUT / f"{name}.steps.json").write_text(json.dumps([[k] for k, _ in units]))


# ═════════ chapter 3.1 · one journey per functional requirement ═════════
seq("j-create",
    [("o", "Owner (bulk API)", "person"), ("c", "Create service", "container"), ("d", "Link store", "db")],
    [("m", "o", "c", "POST /v1/links {url, alias?}, Idempotency-Key: 7f3a"),
     ("n", "c", "c", "known: the URL, maybe an alias, who asks. Unknown: the code", "amber"),
     ("n", "c", "c", "pick a code: random, 7 characters → aZ3kQ9x", "blue"),
     ("m", "c", "d", "INSERT aZ3kQ9x → url; the code is the primary key"),
     ("r", "d", "c", "inserted (another owner's code would conflict)"),
     ("r", "c", "o", "201 https://sho.rt/aZ3kQ9x", dict(hl=True))], width=1600)

seq("j-redirect",
    [("b", "Browser", "person"), ("r", "Redirect service", "container"), ("c", "Shared cache", "db"), ("d", "Link store", "db")],
    [("m", "b", "r", "GET /aZ3kQ9x: the code is all it knows"),
     ("m", "r", "c", "GET link:aZ3kQ9x (~1 ms)"),
     ("r", "c", "r", "miss: a link clicked for the first time today"),
     ("m", "r", "d", "SELECT url, status, expires_at WHERE code = aZ3kQ9x"),
     ("r", "d", "r", "url, active"),
     ("m", "r", "c", "SET link:aZ3kQ9x, 1 h", dict(kind="async")),
     ("r", "r", "b", "302 Location: https://example.com/spring-sale", dict(hl=True))], width=1600)

seq("j-count",
    [("b", "Browser", "person"), ("r", "Redirect service", "container"), ("d", "Link store", "db"), ("c", "Create service", "container"),
     ("o", "Owner", "person")],
    [("r", "r", "b", "302 sent: the click has been answered"),
     ("m", "r", "d", "UPDATE daily_count +1 (aZ3kQ9x, 2026-11-02, DE)"),
     ("n", "d", "d", "V1: one row per link, day and country", "amber"),
     ("m", "o", "c", "stats for aZ3kQ9x: November, by day, country"),
     ("m", "c", "d", "SELECT rows for aZ3kQ9x, November"),
     ("r", "c", "o", "2026-11-02 · DE · 1,840 clicks", dict(hl=True))], width=1700)

seq("j-withdraw",
    [("t", "Trust and safety", "person"), ("c", "Create service", "container"), ("d", "Link store", "db"), ("k", "Shared cache", "db"),
     ("r", "Redirect service", "container"), ("b", "Next browser", "person")],
    [("m", "t", "c", "POST /v1/takedowns {k7Pq2mZ, phishing}"),
     ("m", "c", "d", "UPDATE link SET status = blocked"),
     ("m", "c", "k", "DEL link:k7Pq2mZ"),
     ("r", "c", "t", "200: blocked"),
     ("m", "b", "r", "GET /k7Pq2mZ"),
     ("r", "r", "b", "410 Gone, a warning page", dict(hl=True))], width=1800)

# ═════════ challenge 1 · one link, 40,000 clicks a second (the crux) ═════════
seq("seq-c1-viral",
    [("b", "Browsers", "person"), ("r", "Redirect servers", "container"), ("c", "Cache shard 4", "db"), ("d", "Link store", "db")],
    [("n", "b", "b", "14:02 k7Pq2mZ goes from 3 clicks/s to 40,000/s", "amber"),
     ("m", "b", "r", "40,000 GET /k7Pq2mZ a second, spread over 40 servers"),
     ("m", "r", "c", "40,000 GET link:k7Pq2mZ a second: one key, one shard"),
     ("n", "c", "c", "shard 4's p99: 0.8 ms → 9 ms; its other 3,000 codes slow too", "amber"),
     ("n", "c", "c", "14:05 a deploy restarts shard 4: 200 ms with no answer", "amber"),
     ("m", "r", "d", "8,000 identical SELECTs for k7Pq2mZ in 200 ms"),
     ("r", "d", "r", "one row, 8,000 queries queued: p99 600 ms", dict(hl=True))], width=1700)

seq("seq-ru1-how",
    [("r", "Redirect server", "container"), ("h", "Hot-key detector", "container"), ("c", "Shared cache", "db")],
    [("n", "h", "h", "counts reads per key; k7Pq2mZ crosses 5,000/s", "blue"),
     ("m", "h", "c", "SET k7Pq2mZ#1 … k7Pq2mZ#8 (8 slots, 8 shards)"),
     ("m", "h", "r", "k7Pq2mZ is hot: read a random copy", dict(kind="async")),
     ("m", "r", "c", "GET link:k7Pq2mZ#5"),
     ("r", "c", "r", "url: 5,000/s per shard instead of 40,000"),
     ("n", "r", "r", "replica reads add 2–3× more: the load is spread", "green")], width=1600)

seq("seq-ru1-breaks",
    [("b", "Browsers", "person"), ("r", "Redirect server", "container"), ("h", "Hot-key detector", "container"), ("c", "Shared cache", "db"),
     ("t", "Takedown", "container")],
    [("n", "h", "h", "14:02:00 the spike starts; the detector's window is 10 s", "amber"),
     ("m", "b", "r", "14:02:00–14:02:10: 400,000 clicks on one shard"),
     ("m", "h", "c", "14:02:10 SET 8 copies in 3 regions: 24 keys"),
     ("m", "r", "c", "every click still crosses the network: 0.8–2 ms"),
     ("m", "t", "c", "15:00 block k7Pq2mZ: delete 24 keys, in 3 regions"),
     ("n", "c", "c", "one delete fails: a copy answers for its full hour", "amber"),
     ("r", "c", "r", "the load is spread; the hop, the lag and 24 copies stay", dict(hl=True))], width=1700)

seq("seq-ru2-how",
    [("b", "Browsers", "person"), ("e", "Edge cache (CDN)", "container"), ("r", "Redirect service", "container")],
    [("m", "b", "e", "GET /k7Pq2mZ from 30 cities"),
     ("m", "e", "r", "first request per edge location: a miss"),
     ("r", "r", "e", "302, Cache-Control: max-age=3600"),
     ("r", "e", "b", "302 from the edge, ~5 ms from the user"),
     ("n", "e", "e", "the next 39,970 clicks a second never reach us", "green")], width=1600)

seq("seq-ru2-breaks",
    [("t", "Trust and safety", "person"), ("e", "Edge cache (CDN)", "container"), ("r", "Redirect service", "container"),
     ("b", "A victim's browser", "person")],
    [("n", "e", "e", "14:10 k7Pq2mZ cached at every edge, max-age 3600", "blue"),
     ("m", "t", "r", "15:00 block k7Pq2mZ: phishing"),
     ("n", "r", "r", "blocked in the store and in our caches", "green"),
     ("m", "b", "e", "15:20 GET /k7Pq2mZ"),
     ("r", "e", "b", "302 to the phishing page: our copy, until 16:10", dict(hl=True)),
     ("n", "r", "r", "and since 14:10 no click reached us: FR3 counts nothing", "amber")], width=1700)

seq("seq-coalesce",
    [("b", "1,000 requests", "person"), ("r", "Redirect server", "container"), ("c", "Shared cache", "db"), ("d", "Link store", "db")],
    [("m", "b", "r", "GET /k7Pq2mZ: 1,000 arrive within 20 ms"),
     ("n", "r", "r", "in-process miss: the first request leads, 999 wait on it", "amber"),
     ("m", "r", "c", "one GET link:k7Pq2mZ"),
     ("r", "c", "r", "miss: shard 4 is restarting"),
     ("m", "r", "d", "one SELECT"),
     ("r", "d", "r", "url, active"),
     ("r", "r", "b", "1,000 × 302 from one lookup; kept 60 s in memory", dict(hl=True))], width=1600)

# ═════════ challenge 2 · 301 or 302 ═════════
seq("seq-c2-301",
    [("b", "A user's browser", "person"), ("r", "Redirect service", "container"), ("t", "Trust and safety", "person")],
    [("m", "b", "r", "Monday: GET /k7Pq2mZ"),
     ("r", "r", "b", "301 Moved Permanently"),
     ("n", "b", "b", "the browser keeps it, with no expiry", "amber"),
     ("n", "b", "b", "Tuesday: clicks again; the browser answers itself", "amber"),
     ("n", "r", "r", "the click is never counted", "amber"),
     ("m", "t", "r", "Tuesday 15:00: block k7Pq2mZ"),
     ("n", "b", "b", "Wednesday: the browser still goes straight to the page", "amber"),
     ("r", "r", "t", "blocked here; answered there, for ever", dict(hl=True))], width=1600)

# ═════════ challenge 3 · counting ═════════
seq("seq-c3-update",
    [("b", "Browsers", "person"), ("r", "Redirect servers", "container"), ("d", "Link store, shard 9", "db")],
    [("m", "b", "r", "40,000 clicks/s on k7Pq2mZ"),
     ("m", "r", "d", "UPDATE daily_count SET clicks = clicks + 1 (k7Pq2mZ, today, DE)"),
     ("n", "d", "d", "one row: each update waits for the last commit, ~1 ms", "amber"),
     ("n", "d", "d", "≤ 1,000 updates/s: 39,000 a second join the queue", "amber"),
     ("n", "r", "r", "V1 counted after the answer, but each worker waits on its update", "amber"),
     ("r", "r", "b", "workers exhausted: redirect p99 5 ms → 900 ms", dict(hl=True))], width=1700)

seq("seq-clicks",
    [("r", "Redirect server", "container"), ("u", "Local buffer", "db"), ("k", "Event log: clicks", "queue"),
     ("f", "Flink job", "container"), ("c", "ClickHouse", "db"), ("o", "Owner", "person")],
    [("n", "r", "r", "302 already sent", "green"),
     ("m", "r", "u", "append (k7Pq2mZ, DE, 14:05:07)"),
     ("n", "u", "u", "sum per code and country each second", "blue"),
     ("m", "u", "k", "one batch a second, keyed by code", dict(kind="async")),
     ("m", "k", "f", "consume, partition by code", dict(kind="async")),
     ("n", "f", "f", "1-minute windows; 30 s late data allowed", "blue"),
     ("m", "f", "c", "INSERT (k7Pq2mZ, 14:05, DE, 2,400,000)"),
     ("m", "o", "c", "stats for k7Pq2mZ by day"),
     ("r", "c", "o", "rows, asOf 14:06", dict(hl=True))], width=1700)

# ═════════ challenge 4 · dead everywhere in five minutes ═════════
seq("seq-c4-copies",
    [("t", "Trust and safety", "person"), ("d", "Link store", "db"), ("c", "Shared cache", "db"), ("r", "40 redirect servers", "container"),
     ("e", "Edge, 30 cities", "container"), ("b", "A victim", "person")],
    [("m", "t", "d", "15:00:00 status = blocked"),
     ("n", "c", "c", "still holds k7Pq2mZ: TTL 1 h", "amber"),
     ("n", "r", "r", "40 in-process copies: up to 60 s each", "amber"),
     ("n", "e", "e", "30 edge copies: up to 60 s each", "amber"),
     ("n", "b", "b", "and a browser that got a 301 last week", "amber"),
     ("m", "b", "e", "15:20 GET /k7Pq2mZ"),
     ("r", "c", "b", "302 to the phishing page: the shared cache's copy", dict(hl=True))], width=1800)

seq("seq-takedown",
    [("t", "Trust and safety", "person"), ("c", "Create service", "container"), ("d", "Link store", "db"), ("k", "Event log", "queue"),
     ("r", "Redirect servers", "container"), ("e", "Edge", "container")],
    [("m", "t", "c", "POST /v1/takedowns {k7Pq2mZ, phishing}"),
     ("m", "c", "d", "status = blocked + takedown row, one transaction"),
     ("m", "c", "k", "invalidate k7Pq2mZ", dict(kind="async")),
     ("m", "k", "r", "every server: drop it; one per region: DEL the shared key", dict(kind="async")),
     ("m", "c", "e", "purge surrogate key c/k7Pq2mZ (retried)"),
     ("r", "c", "t", "202, deadline 15:05:00"),
     ("n", "r", "r", "next click reads blocked: 410 Gone", "green")], width=1800)

# ═════════ challenge 5 · a region goes dark ═════════
seq("seq-c5-region",
    [("o", "Owner in Europe", "person"), ("c", "Create, Europe", "container"), ("s", "Shard 7 primary, Americas", "db"),
     ("b", "Browser in Europe", "person"), ("r", "Redirect, Europe", "container")],
    [("n", "s", "s", "03:10 the Americas region is lost", "amber"),
     ("m", "o", "c", "POST /v1/links"),
     ("n", "c", "c", "random code 4tR8wQe hashes to shard 7", "blue"),
     ("m", "c", "s", "INSERT 4tR8wQe: shard 7's primary is in the Americas"),
     ("r", "s", "c", "timeout: a third of creates fail, and every insert paid 90 ms"),
     ("m", "b", "r", "GET /aZ3kQ9x"),
     ("r", "r", "b", "302 from the regional cache and replica: redirects are fine", dict(hl=True))], width=1800)

seq("seq-lease",
    [("a", "Create server A, eu", "container"), ("l", "etcd leader, eu", "db"), ("f", "etcd followers", "db"), ("b", "Create server B, eu", "container")],
    [("m", "a", "l", "Txn: if mod_rev(/alloc/eu/next) = 17, put next = 41,000"),
     ("m", "l", "f", "append entry 18", dict(kind="async")),
     ("r", "f", "l", "1 of 2 acks: a majority has it"),
     ("r", "l", "a", "committed: you own 40,000 – 40,999"),
     ("m", "b", "l", "Txn: if mod_rev = 17, put next = 41,000"),
     ("r", "l", "b", "fails: mod_rev is 18; read again, take 41,000 – 41,999", dict(hl=True)),
     ("n", "a", "a", "hand out IDs locally; lease the next block at half-used", "green")], width=1700)

seq("seq-c5-new",
    [("b", "Browser in Europe", "person"), ("r", "Redirect, Europe", "container"), ("s", "Link store, Asia", "db")],
    [("n", "r", "r", "code 9Hc2LxP was created in Asia 200 ms ago; not replicated yet", "amber"),
     ("m", "b", "r", "GET /9Hc2LxP"),
     ("n", "r", "r", "local miss; un-shuffle: the ID's region bits say Asia", "blue"),
     ("m", "r", "s", "one cross-region lookup"),
     ("r", "s", "r", "url, active: cache it here"),
     ("r", "r", "b", "302, one round trip slower: no 404", dict(hl=True))], width=1600)

# ═════════ challenge 6 · observability ═════════
seq("seq-c6-ttl0",
    [("o", "A config change", "person"), ("c", "Shared cache", "db"), ("r", "Redirect servers", "container"), ("d", "Link store", "db"),
     ("m", "Dashboards", "container")],
    [("m", "o", "c", "01:50 a typo: TTL 0 on link:*"),
     ("n", "c", "c", "every GET misses from now on", "amber"),
     ("m", "r", "d", "02:00 store reads: 40/s → 4,000/s"),
     ("n", "r", "r", "p50 fine; p99 6 ms → 18 ms; no errors", "amber"),
     ("r", "m", "o", "CPU, error rate: green all night"),
     ("n", "d", "d", "09:00 the daily peak: the store saturates, the first page", "amber")], width=1700)

seq("seq-probe",
    [("p", "Prober, each region", "container"), ("c", "Create service", "container"), ("e", "Edge → redirect", "container")],
    [("m", "p", "c", "every minute: create a test link"),
     ("r", "c", "p", "201 tZ0prb1"),
     ("m", "p", "e", "follow it, through the edge"),
     ("r", "e", "p", "302 in 6 ms: create-to-first-redirect 0.4 s"),
     ("m", "p", "c", "every hour: block a test link"),
     ("n", "p", "p", "ask every layer until each says 410: takedown in 74 s", "green")], width=1600)

# ═════════ chapter 3.2 · the conceptual model (Chen) ═════════
c = er.Chen(1600, 680, size=23)
c.entity("ow", 150, 290, "OWNER")
c.entity("lk", 620, 290, "LINK")
c.entity("ck", 1320, 290, "CLICK", weak=True)
c.entity("td", 620, 590, "TAKEDOWN", weak=True)
c.rel("cr", 385, 290, "CREATES")
c.rel("rc", 970, 290, "RECEIVES", identifying=True)
c.rel("wd", 620, 440, "WITHDRAWN BY", identifying=True)
c.attr("oid", 150, 140, "owner_id", of="ow", key=True)
c.attr("cd", 530, 140, "code", of="lk", key=True)
c.attr("ur", 720, 140, "long_url", of="lk")
c.attr("ct", 1320, 140, "country, time", of="ck", partial=True)
c.attr("rs", 880, 600, "reason", of="td")
c.link("ow", "cr", "1"); c.link("cr", "lk", "N", total=True)
c.link("lk", "rc", "1"); c.link("rc", "ck", "N", total=True)
c.link("lk", "wd", "1"); c.link("wd", "td", "0..1", total=True)
c.note(1000, 410, 540, "A code names exactly one LINK. The long URL is only an attribute: one URL may be shortened many times, by many owners")
c.legend(40, 470, size=18, rows=["rect", "dia", "key", "dbl"])
c.save(OUT / "erd-concept.svg", order=["ow", "lk", "cr", "ck", "rc", "td", "wd"])

# ═════════ chapter 3.3 and the challenges: ONE physical model, built column group by column group ═════════
STAGES = ("3a", "3b", "C1", "C2", "C3", "C4", "C5")
e = er.ERD(1600, 730, size=22, stages=STAGES)
e.entity("lk", 20, 24, 380, "link", [
    ("code", "char(7)", "PK"), ("url", "text", ""), ("owner_id", "bigint", ""), ("created_at", "time", ""),
    ("expires_at", "time", ""), ("status", "enum", "", "3b"), ("permanent", "bool", "", "C2")], kind="focus",
    caption="16 shards by code: the PK decides")
e.entity("ik", 440, 24, 340, "idempotency", [
    ("key", "text", "PK"), ("owner_id", "bigint", ""), ("code", "char(7)", "FK")], caption="same transaction as the link")
e.entity("lo", 820, 24, 360, "link_by_owner", [
    ("owner_id", "bigint", "PK"), ("created_at", "time", "PK"), ("code", "char(7)", "")], since="3b",
    caption="the owner's list")
e.entity("dc", 1220, 24, 360, "daily_count", [
    ("code", "char(7)", "PK"), ("day", "date", "PK"), ("country", "text", "PK"), ("clicks", "bigint", "")], since="3b",
    caption="per link, day, country")
y2 = e.below("lk", "ik", "lo", "dc", gap=44)
e.entity("cl", 20, y2, 290, "cached_link", [("key", "link:code", ""), ("url", "text", ""), ("status", "enum", ""), ("ttl", "1 h ± 10 %", "")],
         kind="redis", since="3b", caption="Redis")
e.entity("le", 342, y2, 290, "local_entry", [("code", "key", ""), ("url", "text", ""), ("status", "enum", ""), ("ttl", "60 s", "")],
         kind="redis", since="C1", caption="each redirect server; a 404 for 10 s")
e.entity("ce", 664, y2, 290, "click_event", [("code", "char(7)", ""), ("second", "time", ""), ("country", "text", ""), ("clicks", "int", "")],
         kind="ext", since="C3", caption="Kafka, keyed by code")
e.entity("td", 986, y2, 290, "takedown", [("code", "char(7)", "PK"), ("reason", "text", ""), ("actor", "text", ""), ("at", "time", "")],
         since="C4", caption="the audit")
e.entity("rl", 1308, y2, 290, "range_lease", [("region", "key", "PK"), ("next_id", "int64", "")], kind="ext", since="C5",
         caption="etcd, per region")
e.rel("ik", "lk", "N", "1", src="l:@code", dst="r:@code", via="elbow")
e.legend()
e.save(OUT / "erd-3a.svg", upto="3a",
       order=["lk", "lk.url", ("lk.owner_id", "lk.created_at"), "lk.expires_at", "ik"])
e.save(OUT / "erd-3b.svg", upto="3b", reveal="new", order=["lk.status", "lo", "dc", "cl"])
e.save(OUT / "erd-c1.svg", upto="C1", reveal="new", order=["le"])
e.save(OUT / "erd-c2.svg", upto="C2", reveal="new", order=["lk.permanent"])
e.save(OUT / "erd-c3.svg", upto="C3", reveal="new", order=["ce"])
e.save(OUT / "erd-c4.svg", upto="C4", reveal="new", order=["td"])
e.save(OUT / "erd-c5.svg", upto="C5", reveal="new", order=["rl"])
e.save(OUT / "erd-physical.svg", reveal="none")                 # the recap: the whole model, once

# ═════════ the lifecycle of one link: only what the FRs need ═════════
m = States(1640, 560, box=(330, 140), size=31)
m.state("act", 60, 200, "Active", "302 to the URL")
m.start("act")
m.state("exp", 650, 30, "Expired", "410 Gone", kind="final")
m.go("act", "exp", "expires_at passed")
m.state("del", 650, 370, "Deleted", "404 Not Found", kind="final")
m.go("act", "del", "owner deletes")
m.state("blk", 1240, 200, "Blocked", "410 + a warning page", kind="bad")
m.go("act", "blk", "trust and safety")
m.save(OUT / "state-link.svg")


# ═════════ chapter 1 · the hook and the background primer ═════════
def tension():
    p = [T(40, 50, "100 M links a month, 10 B clicks: three places where it is not simple", 28, INK, 800)]
    cols = [("Codes", "Unique, unguessable", "no lock per create", "two servers must never hand out one code", BLUE, "#e8f0fe"),
            ("The redirect", "One memory read", "p99 < 20 ms", "even when one link takes 40,000 clicks a second", GREEN, "#e6f4ea"),
            ("Beside it", "Counts, takedowns", "never in the way", "and yet a phishing link dies everywhere in 5 min", RED, "#fce8e6")]
    for i, (t, name, n, note, col, fill) in enumerate(cols):
        x = 60 + i * 510
        p += [R(x, 100, 470, 270, fill, col, rx=14), T(x + 24, 150, t, 30, col, 800), T(x + 24, 196, name, 26, INK, 800),
              T(x + 24, 250, n, 32, INK, 800)]
        words, line, ys = note.split(), "", 296
        for w_ in words:
            if len(line) + len(w_) > 36: p.append(T(x + 24, ys, line, 22, INK, 500)); line, ys = w_, ys + 30
            else: line = (line + " " + w_).strip()
        p.append(T(x + 24, ys, line, 22, INK, 500))
    p += [L(60, 420, 1540, 420, BLUE, 4), T(60, 462, "caches make the redirect fast …", 24, BLUE, 800),
          T(1540, 462, "… and every cached copy is one a takedown must reach", 24, RED, 800, "end")]
    (OUT / "tension.svg").write_text(svgdoc(1600, 490, "".join(p)))


def codespace_fig():
    x0, W = 470, 860
    lg = lambda v: (math.log10(v) - 9) / (13 - 9) * W
    units = [("axis", "".join([L(x0, 381, x0 + W, 381, GREY, 2)] +
                              [L(x0 + lg(v), 375, x0 + lg(v), 388, GREY, 2) + T(x0 + lg(v), 414, lab, 20, GREY, 600, "middle")
                               for v, lab in ((1e9, "10⁹"), (1e10, "10¹⁰"), (1e11, "10¹¹"), (1e12, "10¹²"), (1e13, "10¹³"))]) +
              T(60, 60, "a–z, A–Z, 0–9: 62 characters per position (log scale below)", 26, INK, 800))]
    rows = [("links", "links in ten years", 1.2e10, BLUE, "#e8f0fe", "1.2 × 10¹⁰"),
            ("six", "6 characters: 62⁶", 5.7e10, AMBER, "#fef7e0", "5.7 × 10¹⁰ · 21 % full"),
            ("seven", "7 characters: 62⁷", 3.5e12, GREEN, "#e6f4ea", "3.5 × 10¹² · 0.34 % full")]
    for i, (k, lab, v, col, fill, txt) in enumerate(rows):
        y = 100 + i * 90
        units.append((k, T(60, y + 36, lab, 25, INK, 700) + R(x0, y, lg(v), 54, fill, col) +
                      T(x0 + lg(v) + 14, y + 37, txt, 24, col if col != AMBER else "#b06000", 800)))
    units.append(("rule", T(60, 470, "A random code collides with probability = how full the space is: 21 % at six characters, 0.34 % at seven.",
                            23, INK, 700)))
    figure("codespace", 1600, 510, units)


def redirect_fig():
    lines = [("req", "GET /aZ3kQ9x   Host: sho.rt", "the browser knows only the code …"),
             ("st", "HTTP/1.1 302 Found", "302: ask again next time · 301: never ask again"),
             ("loc", "Location: https://example.com/spring-sale", "… and goes there next, on its own"),
             ("cc", "Cache-Control: private, max-age=0", "who may keep this answer, and for how long"),
             ("who", "browser · edge (CDN) · our servers · the store", "every copy is faster, and one more to take back")]
    units = []
    for i, (k, code_, note) in enumerate(lines):
        y = 60 + i * 92
        units.append((k, R(60, y, 780, 72, "#f8f9fa", "#dadce0", rx=8) + T(84, y + 46, code_, 23, INK, 700) +
                      T(870, y + 46, note, 22, GREY, 600)))
    figure("redirect-wire", 1600, 530, units)


def feistel_fig():
    ins = ["40,017", "40,018", "40,019"]; outs = ["aZ3kQ9x", "Pq07mWd", "3fLx9Tb"]
    units = [("box", R(560, 170, 480, 160, "#d2e3fc", "#1967d2", rx=16) + T(800, 225, "4-round Feistel over 42 bits", 24, INK, 800, "middle") +
              T(800, 262, "secret round key · cycle-walk below 62⁷", 21, INK, 600, "middle") +
              T(800, 298, "then base 62: 7 characters", 21, INK, 600, "middle"))]
    for i, (a, o) in enumerate(zip(ins, outs)):
        y = 110 + i * 110
        units.append((f"p{i}", R(60, y, 260, 80, "#e8f0fe", BLUE, rx=10) + T(190, y + 50, "ID " + a, 25, INK, 800, "middle") +
                      L(322, y + 40, 556, 250, GREY, 2.5) + L(1044, 250, 1276, y + 40, GREY, 2.5) +
                      R(1280, y, 260, 80, "#e6f4ea", GREEN, rx=10) + T(1410, y + 50, o, 26, INK, 800, "middle")))
    units.append(("rule", T(60, 480, "A bijection: two different IDs never give one code. The counter gives uniqueness; the key, unpredictability.",
                            23, INK, 700)))
    figure("feistel", 1600, 520, units)


tension()
codespace_fig()
redirect_fig()
feistel_fig()
budget_bar(OUT / "budget.svg", [("parse, cache, respond", 3, "cache"), ("store miss", 5, "data")],
           total=20, unit="ms", title="A redirect that misses both caches, against 20 ms p99: 8 ms used, 12 spare (illustrative)")
budget_bar(OUT / "takedown-budget.svg", [("event + in-process", 62, "service"), ("edge 60 s", 60, "edge"), ("purge retries", 10, "ext")],
           total=300, unit="s", title="A takedown with the event lost: 132 s of the 5 min, the lifetimes are the backstop")
print(sorted(p.name for p in OUT.glob("*.svg")))
