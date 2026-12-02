"""SD-08: the pictures that are not C4 views -> ./svg/ (sequences, the physical data model, a post's lifecycle, figures).
Every C4 view (context, containers, V1 -> V3, flows, challenge zooms, recap, alternate) comes from ../workspace.dsl +
../views.json through c4-diagrams; this file never draws a box of the architecture.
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


# challenge 1 mechanism: ordinary post pushed to active timelines; celebrity post is 1 write + read-time merge
seq("seq-celebrity",
    [("ps", "Post service", "container"), ("ev", "Post events", "queue"), ("fo", "Fan-out worker", "container"),
     ("tl", "Timeline cache", "db"), ("fd", "Feed service", "container")],
    [("m", "ps", "ev", "PostCreated(p1, @ana, 200 followers, tier=push)", dict(kind="async")),
     ("m", "ev", "fo", "consumes from feed.fast / feed.general", dict(kind="async")),
     ("m", "fo", "tl", "pipelined ZADD tl:{follower} p1 (30d active), trim 500"),
     ("m", "ps", "ev", "PostCreated(p2, @star, 110 M followers, tier=pull)", dict(kind="async")),
     ("m", "ev", "fo", "consumes celebrity event", dict(kind="async")),
     ("m", "fo", "tl", "ZADD celeb:@star p2, trim 100 — one write, done", dict(hl=True)),
     ("n", "fo", "fo", "partition free in 1 ms; no 110 M fan-out", "green"),
     ("m", "fd", "tl", "GET /v1/feed: read tl:{viewer} + celeb:{stars}"),
     ("r", "tl", "fd", "500 IDs + ~6 celeb lists merged in 10 ms", dict(hl=True))], size=26, row=46, width=1680)

# challenge 2 mechanism: crossing the threshold with hysteresis (100k up, 50k down) and no backfill
seq("seq-tier",
    [("gr", "Social graph", "ext"), ("tr", "Tier router", "container"), ("tl", "Timeline cache", "db"), ("fd", "Feed service", "container")],
    [("n", "tr", "tr", "Monday: @newstar has 9,000 followers (tier = push)", "blue"),
     ("m", "tr", "tl", "yesterday's 20 posts were pushed into followers' timelines"),
     ("m", "gr", "tr", "Tuesday: @newstar surges to 2 M followers (> 100k promote line)"),
     ("n", "tr", "tr", "promotes @newstar to pull; demotes only below 50k (hysteresis)", "green"),
     ("m", "tr", "tl", "new post p99 → ZADD celeb:@newstar (no follower backfill)", dict(hl=True)),
     ("m", "fd", "tl", "follower opens feed: reads tl:{viewer} + celeb:@newstar"),
     ("r", "tl", "fd", "old posts come from tl:{viewer}; p99 comes from celeb:@newstar", dict(hl=True)),
     ("n", "fd", "fd", "deduped by post_id: seamless transition, zero backfill writes", "green")], size=24, row=50, width=1700)

# challenge 3 mechanism: delete is one write + post cache invalidation + read-time filter (cleanup is cosmetic)
seq("seq-delete",
    [("au", "Author", "person"), ("ps", "Post service", "container"), ("db", "Posts store", "db"),
     ("pc", "Post cache", "db"), ("fd", "Feed service", "container")],
    [("m", "au", "ps", "DELETE /v1/posts/7311"),
     ("m", "ps", "db", "UPDATE post SET status='deleted' + outbox row (one txn)"),
     ("r", "ps", "au", "200 OK (gone from every feed within 5 s)"),
     ("m", "ps", "pc", "delete post:7311 + SADD removed:recent 7311 (1 h TTL)", dict(kind="async", hl=True)),
     ("n", "pc", "pc", "3 M viewer timelines still hold ID 7311", "amber"),
     ("m", "fd", "pc", "viewer opens feed: multi-get 50 post IDs (includes 7311)"),
     ("r", "pc", "fd", "7311 is in removed:recent / status='deleted' → dropped", dict(hl=True)),
     ("n", "fd", "fd", "viewer never sees 7311; lazy background job trims timelines later", "green")], size=24, row=50, width=1700)

# challenge 4 mechanism: worker crash & replay absorbed by ZADD; cursor + session snapshot prevents scroll shift
seq("seq-dedupe",
    [("ev", "Post events", "queue"), ("fo", "Fan-out worker", "container"), ("tl", "Timeline cache", "db"),
     ("fd", "Feed service", "container"), ("rd", "Reader", "person")],
    [("m", "ev", "fo", "W3 reads p9, ZADDs 1,000 timelines, crashes", dict(kind="async")),
     ("m", "ev", "fo", "W7 replays p9 from uncommitted offset", dict(kind="async")),
     ("m", "fo", "tl", "ZADD tl:{viewer} ts p9 — same key, no-op", dict(hl=True)),
     ("m", "rd", "fd", "GET /v1/feed?limit=50 (page 1)"),
     ("m", "fd", "tl", "stores 200-ID snapshot sess:{viewer} (5m TTL)"),
     ("r", "fd", "rd", "50 items + next_cursor=(0.82, 51)"),
     ("n", "tl", "tl", "12 new posts land in tl:{viewer}", "amber"),
     ("m", "rd", "fd", "GET /v1/feed?limit=50&cursor=(0.82, 51)"),
     ("r", "fd", "rd", "slices sess:{viewer} after (0.82, 51): 0 dupes", dict(hl=True))], size=26, row=46, width=1680)

# challenge 5 mechanism: shard-loss rebuild with singleflight + token bucket, and 80 ms ranking deadline fallback
seq("seq-rebuild",
    [("rd", "Reader", "person"), ("fd", "Feed service", "container"), ("tl", "Timeline cache", "db"),
     ("db", "Posts store (CQL)", "db"), ("rk", "Ranking service", "ext")],
    [("m", "rd", "fd", "GET /v1/feed (shard lost: 5 M timelines cold)"),
     ("m", "fd", "tl", "ZREVRANGE tl:{viewer} → cache miss"),
     ("n", "fd", "fd", "singleflight per user + global token bucket (500 rebuilds/s max)", "blue"),
     ("m", "fd", "db", "with token: read 200 followees' author_index; without: top 20 close ties"),
     ("m", "fd", "tl", "backfill tl:{viewer} asynchronously", dict(kind="async")),
     ("m", "fd", "rk", "Rank(viewer, 200 IDs, deadline=80 ms)"),
     ("n", "rk", "rk", "model spike: takes 300 ms → 80 ms deadline fires", "amber"),
     ("r", "fd", "rd", "fallback=true: recency + close-tie order in 140 ms (within 200 ms SLO)", dict(hl=True))], size=24, row=50, width=1700)


# ── challenge traces and the runner-ups' how / breaks, as sequences (GUIDELINES §7.2: an exchange is never a table) ──
seq("seq-c1-melt",
    [("rd", "Readers (90,000/s)", "person"), ("fd", "Feed service", "container"), ("gr", "Social graph", "ext"),
     ("db", "Posts store (author index)", "db"), ("rk", "Ranking service", "ext")],
    [("m", "rd", "fd", "GET /v1/feed  (19:00, 90,000 opens a second)"),
     ("m", "fd", "gr", "followees of u-7?"), ("r", "gr", "fd", "200 authors"),
     ("m", "fd", "db", "200 slice reads, one per followee", dict(hl=True)),
     ("n", "fd", "db", "90,000 × 200 = 18 M author-index reads a second", "red"),
     ("n", "db", "db", "p99 5 ms → 900 ms as queues build", "red"),
     ("m", "fd", "rk", "Rank 200 IDs, after waiting for the slowest slice"),
     ("r", "fd", "rd", "1.2 s, or a timeout: pull pays on every read", dict(hl=True))], size=22, row=56)

seq("seq-ru1-how",
    [("au", "@ana (200 followers)", "person"), ("ps", "Post service", "container"), ("ev", "Post events", "queue"),
     ("fo", "Fan-out worker", "container"), ("tl", "Timeline cache", "db"), ("rd", "Reader u-7", "person")],
    [("m", "au", "ps", "POST p-1"), ("m", "ps", "ev", "PostCreated(p-1, @ana)  via the outbox", dict(kind="async")),
     ("m", "ev", "fo", "consume, keyed by author", dict(kind="async")),
     ("m", "fo", "tl", "ZADD tl:{follower} p-1  ×200, trim to 500"),
     ("n", "fo", "tl", "200 inserts, under 2 ms", "green"),
     ("m", "rd", "tl", "open: ZREVRANGE tl:u-7 0 199"), ("r", "tl", "rd", "one key, one read", dict(hl=True))], size=22, row=58)

seq("seq-ru1-breaks",
    [("st", "@star (110 M followers)", "person"), ("ev", "Post events", "queue"), ("fo", "Fan-out fleet", "container"),
     ("tl", "Timeline cache", "db"), ("an", "@ana's followers", "person")],
    [("m", "st", "ev", "PostCreated(p-2)  (20:00:00)", dict(kind="async")),
     ("m", "ev", "fo", "page 110 M followers, 1,000 at a time", dict(kind="async")),
     ("m", "fo", "tl", "110 M ZADDs at 120,000 a second", dict(hl=True)),
     ("n", "fo", "tl", "900 s: the whole fleet, for one post", "red"),
     ("m", "ev", "fo", "@ana posts p-3  (20:00:30), waits for a free worker", dict(kind="async")),
     ("r", "tl", "an", "p-3 visible at 20:14: 14 minutes late", dict(hl=True)),
     ("n", "st", "an", "pure push pays per follower: estimate 3", "blue")], size=22, row=58)

seq("seq-ru2-how",
    [("au", "@ana", "person"), ("ps", "Post service", "container"), ("ac", "Author cache (Redis)", "db"),
     ("fd", "Feed service", "container"), ("gr", "Social graph", "ext"), ("rd", "Reader u-7", "person")],
    [("m", "au", "ps", "POST p-1"), ("m", "ps", "ac", "LPUSH recent:@ana p-1, trim to 100"),
     ("n", "ps", "ac", "one write per post, whatever the follower count", "green"),
     ("m", "rd", "fd", "GET /v1/feed"), ("m", "fd", "gr", "followees of u-7?"), ("r", "gr", "fd", "200 authors"),
     ("m", "fd", "ac", "pipelined LRANGE on 200 recent lists"), ("r", "ac", "fd", "200 short lists, merged by time", dict(hl=True)),
     ("n", "fd", "fd", "a delete is one place: nothing to chase", "green")], size=22, row=56)

seq("seq-ru2-breaks",
    [("rd", "Readers (90,000/s)", "person"), ("fd", "Feed service", "container"), ("s1", "Redis shard 1", "db"),
     ("s2", "Redis shard 2 … 100", "db"), ("s9", "Redis shard 37", "db")],
    [("n", "rd", "s9", "safety holds: one copy of every list, deletes trivial", "green"),
     ("m", "rd", "fd", "90,000 opens a second"),
     ("m", "fd", "s1", "2 of the 200 lists"), ("m", "fd", "s2", "196 more, across almost every shard"),
     ("m", "fd", "s9", "2 lists: shard 37 is pausing, 40 ms", dict(hl=True)),
     ("n", "fd", "s9", "90,000 × 200 = 18 M key reads a second: estimate 1", "red"),
     ("n", "fd", "s9", "every open waits for its slowest of ~100 shards", "red"),
     ("n", "rd", "s9", "read cost grows with followees, on every open, forever", "amber")], size=22, row=58)

seq("seq-c2-line",
    [("tr", "Tier router", "container"), ("fo", "Fan-out workers", "container"), ("tl", "Timeline cache", "db"),
     ("fd", "Feed service", "container"), ("pr", "Power reader", "person")],
    [("n", "tr", "tr", "a guessed line: push below 1 M followers", "amber"),
     ("m", "tr", "fo", "@big (900 k followers) posts: push"),
     ("m", "fo", "tl", "900 k ZADDs: 7.5 s of the fleet", dict(hl=True)),
     ("m", "tr", "fo", "@newstar 9 k → 2 M overnight, then back to 990 k"),
     ("n", "tr", "fo", "flips push ↔ pull at the line, every hour", "red"),
     ("n", "fo", "tl", "half of all pushed inserts go to accounts idle for months", "red"),
     ("m", "pr", "fd", "open: follows 300 celebrities"),
     ("m", "fd", "tl", "300 recent lists × 0.5 ms", dict(hl=True)),
     ("n", "fd", "pr", "150 ms of a 200 ms budget, before ranking", "red")], size=22, row=54)

seq("seq-c3-race",
    [("au", "@ana (3 M followers)", "person"), ("ps", "Post service", "container"), ("w4", "Worker W4", "container"),
     ("w9", "Delete job W9", "container"), ("tl", "Timeline cache", "db"), ("db", "Posts store", "db")],
    [("m", "au", "ps", "POST p-7311  (21:00:00)"), ("m", "w4", "tl", "ZADD p-7311 into 3 M timelines, page by page"),
     ("m", "au", "ps", "DELETE p-7311  (21:00:40)"), ("m", "w9", "tl", "ZREM p-7311 from 3 M timelines"),
     ("m", "w4", "tl", "a late page: ZADD p-7311 after the ZREM", dict(hl=True)),
     ("n", "w4", "tl", "p-7311 stays in those timelines forever", "red"),
     ("m", "tl", "db", "hydrate 50 posts per open from SQL"),
     ("n", "tl", "db", "90,000 × 50 = 4.5 M point reads a second: estimate 5", "red")], size=22, row=56)

seq("seq-c4-dupes",
    [("ev", "Post events", "queue"), ("w3", "Worker W3", "container"), ("w7", "Worker W7", "container"),
     ("tl", "Timeline (a plain list)", "db"), ("fd", "Feed service", "container"), ("rd", "Reader", "person")],
    [("m", "ev", "w3", "p-9", dict(kind="async")), ("m", "w3", "tl", "append p-9 to 1,000 timelines"),
     ("n", "w3", "w3", "crashes before committing its offset", "red"),
     ("m", "ev", "w7", "p-9 again: at-least-once", dict(kind="async")),
     ("m", "w7", "tl", "append p-9 again", dict(hl=True)),
     ("m", "rd", "fd", "GET /v1/feed?offset=0&limit=50"), ("r", "fd", "rd", "items 0–49, p-9 twice"),
     ("n", "tl", "tl", "12 new posts land on top", "amber"),
     ("m", "rd", "fd", "GET /v1/feed?offset=50"), ("r", "fd", "rd", "12 repeated, 12 never shown", dict(hl=True))],
    size=22, row=52)

seq("seq-c5-cascade",
    [("rd", "Readers on shard 37", "person"), ("fd", "Feed service", "container"), ("tl", "Timeline cache", "db"),
     ("db", "Posts store (author index)", "db"), ("rk", "Ranking service", "ext")],
    [("n", "tl", "tl", "20:00 shard 37 dies: 5 M timelines gone", "red"),
     ("m", "rd", "fd", "1,700 cold opens a second"), ("m", "fd", "tl", "ZREVRANGE → miss"),
     ("m", "fd", "db", "rebuild: 200 followees each", dict(hl=True)),
     ("n", "fd", "db", "1,700 × 200 = 340,000 reads a second: estimate 6", "red"),
     ("n", "db", "db", "p99 5 → 400 ms, for every reader", "red"),
     ("m", "fd", "rk", "Rank: a new model answers in 300 ms"),
     ("r", "fd", "rd", "feed p99 420 ms, then timeouts", dict(hl=True))], size=22, row=58)

seq("seq-c6-silent",
    [("cf", "Config push", "container"), ("tr", "Tier router", "container"), ("fo", "Fan-out workers", "container"),
     ("fd", "Feed service", "container"), ("rd", "Followers", "person")],
    [("m", "cf", "tr", "Mon 10:00: 30 % of mid-tier authors marked pull"),
     ("m", "tr", "fo", "their posts: skip the push"),
     ("n", "fo", "fo", "0 errors, lag flat", "amber"),
     ("m", "rd", "fd", "GET /v1/feed"),
     ("n", "fd", "fd", "merges only authors over 100 k as celebrities", "amber"),
     ("r", "fd", "rd", "200 OK in 140 ms, without those posts", dict(hl=True)),
     ("n", "cf", "rd", "+7 days: engagement down 2 %, every dashboard green", "red")], size=22, row=58)


# ── chapter 3.1: one journey per core FR ──
seq("j-publish",
    [("app", "Author app", "person"), ("ps", "Post service", "container"), ("db", "Posts store", "db")],
    [("n", "app", "app", "knows: who (token), text, media IDs already uploaded", "blue"),
     ("m", "app", "ps", "publish: text, media IDs, audience + a retry-safe key"),
     ("m", "ps", "db", "commit the post: the durable truth"),
     ("m", "ps", "db", "index it under its author, newest first"),
     ("r", "ps", "app", "created: the post's ID and time", dict(hl=True)),
     ("n", "ps", "db", "followers learn of it later: not inside this request", "amber")])

seq("j-read",
    [("app", "Reader app", "person"), ("fd", "Feed service", "container"), ("gr", "Social graph", "ext"),
     ("db", "Posts store", "db"), ("rk", "Ranking service", "ext")],
    [("n", "app", "app", "knows: who (token), and where the last page ended", "blue"),
     ("m", "app", "fd", "open the feed: first 50"),
     ("m", "fd", "gr", "who does u-7 follow, and block?"),
     ("m", "fd", "db", "recent post IDs of those authors"),
     ("m", "fd", "rk", "score 200 candidate IDs"),
     ("m", "fd", "db", "the 50 winning posts' bodies"),
     ("r", "fd", "app", "50 posts + where to continue", dict(hl=True))])

seq("j-follow",
    [("app", "Reader app", "person"), ("fd", "Feed service", "container"), ("gr", "Social graph", "ext")],
    [("m", "app", "fd", "follow u-42"), ("m", "fd", "gr", "add the edge u-7 → u-42"),
     ("r", "fd", "app", "done: the next open includes u-42", dict(hl=True)),
     ("n", "fd", "gr", "the graph is the partner team's: we only call it", "amber")])

seq("j-remove",
    [("app", "Author app", "person"), ("ps", "Post service", "container"), ("db", "Posts store", "db"),
     ("rd", "Every reader", "person")],
    [("m", "app", "ps", "delete p-7311"), ("m", "ps", "db", "mark p-7311 deleted: one row"),
     ("r", "ps", "app", "done"),
     ("n", "rd", "rd", "within 5 s, no feed may return p-7311", "red")])


# ── chapter 3.2: the conceptual model (Chen) ──
c = er.Chen(1600, 640, size=24)
c.entity("r", 230, 330, "READER")
c.entity("a", 800, 330, "AUTHOR")
c.entity("p", 1370, 330, "POST")
c.rel("fo", 515, 330, "FOLLOWS")
c.rel("wr", 1085, 330, "WRITES")
c.attr("rid", 230, 160, "user_id", of="r", key=True)
c.attr("aid", 800, 160, "user_id", of="a", key=True)
c.attr("pid", 1260, 160, "post_id", of="p", key=True)
c.attr("tx", 1480, 160, "text", of="p")
c.link("r", "fo", "N"); c.link("fo", "a", "M")
c.link("a", "wr", "1"); c.link("wr", "p", "N", total=True)
c.note(160, 500, 1100, "READER and AUTHOR are one USER in two roles. FOLLOWS is N:M and skewed: 200 followees on average, up to 110 M followers")
c.legend(1330, 470, size=18, rows=["rect", "dia", "key", "dbl"])
c.save(OUT / "erd-concept.svg", order=["r", "a", "fo", "p", "wr"])


# ── chapter 3.3 and the challenges: ONE physical model, built column group by column group ──
STAGES = ("3a", "3b", "C1", "C2", "C3", "C4")
e = er.ERD(1600, 700, size=22, stages=STAGES)
e.entity("ox", 20, 24, 340, "outbox", [
    ("event_id", "bigint", "PK"), ("post_id", "bigint", "FK"), ("type", "enum", ""), ("created_at", "ts", "")], since="C1", caption="same shard, same transaction")
e.entity("po", 400, 24, 400, "post (PostgreSQL)", [
    ("post_id", "bigint", "PK"), ("author_id", "bigint", "IX"), ("text", "text", ""), ("media_ids", "text[]", ""),
    ("client_key", "uuid", "UK"), ("created_at", "ts", ""), ("audience", "enum", "", "3b"), ("status", "enum", "", "3b")],
    kind="focus")
e.entity("ai", 840, 24, 390, "author_index", [
    ("author_id", "bigint", "PK"), ("created_at", "ts", "IX"), ("post_id", "bigint", "FK")], since="3b", caption="Cassandra: one partition per author")
e.entity("at", 1270, 24, 310, "author_tier", [
    ("author_id", "bigint", "PK"), ("tier", "enum", ""), ("followers", "bigint", ""), ("changed_at", "ts", "")], since="C2")
y2 = e.below("ox", "po", "ai", "at", gap=44)
e.entity("tc", 20, y2, 790, "timeline_cache (Redis)", [
    ("tl:{viewer_id}", "ZSET ≤ 500 IDs", "PK"), ("celeb:{author_id}", "ZSET ≤ 100 IDs", "PK"),
    ("sess:{viewer_id}", "200 ranked IDs, 5 min", "", "C4")], kind="redis", since="C1")
e.entity("pc", 850, y2, 730, "post_cache (Memcached)", [
    ("post:{post_id}", "body + status, 5 min", "PK"), ("removed:recent", "SET of IDs, 1 h", "")], kind="redis", since="C3")
e.rel("ox", "po", "N", "1", src="r:@post_id", dst="l:@post_id", via="elbow")
e.rel("ai", "po", "N", "1", src="l:@post_id", dst="r:@post_id", via="elbow")
e.legend()
e.save(OUT / "erd-3a.svg", upto="3a",
       order=["po", ("po.author_id", "po.text", "po.media_ids"), "po.client_key", "po.created_at"])
e.save(OUT / "erd-3b.svg", upto="3b", reveal="new", order=["ai", ("po.audience", "po.status")])
e.save(OUT / "erd-c1.svg", upto="C1", reveal="new", order=["ox", "tc"])
e.save(OUT / "erd-c2.svg", upto="C2", reveal="new")
e.save(OUT / "erd-c3.svg", upto="C3", reveal="new")
e.save(OUT / "erd-c4.svg", upto="C4", reveal="new")
e.save(OUT / "erd-physical.svg", reveal="none")                 # the recap: the whole model, once


# ── the lifecycle: only what the FRs need ──
m = States(1640, 330, box=(340, 140), size=30)
m.state("pub", 60, 60, "Published", "post committed")
m.start("pub")
m.state("res", 650, 60, "Restricted", "audience narrowed")
m.go("pub", "res", "change audience")
m.state("del", 1240, 60, "Deleted", "hidden within 5 s", kind="warn")
m.go("res", "del", "delete")
m.go("pub", "del", "delete", bend=-150)
m.save(OUT / "state-post.svg")


# ── chapter 1 · background primer: a timeline as a sorted set, and time-ordered IDs ──
def figure(name, w, h, units, extra=""):
    body = extra + "".join(f'<g data-k="{k}">{x}</g>' for k, x in units)
    (OUT / f"{name}.svg").write_text(svgdoc(w, h, body))
    (OUT / f"{name}.steps.json").write_text(json.dumps([[k] for k, _ in units]))


def zset_fig():
    rows = [("1860371549", "18:04:11"), ("1860369902", "18:03:52"), ("1860355117", "18:01:07"), ("…", "…"),
            ("1859120004", "two days ago")]
    g1 = [R(60, 90, 640, 70, "#202124", "#202124", rx=10), T(84, 136, "tl:u-7   (one key per reader)", 26, "#ffffff", 800)]
    for i, (pid_, ts) in enumerate(rows):
        y = 160 + i * 64
        g1 += [R(60, y, 640, 64, "#f8f9fa" if i % 2 else "#ffffff", "#dadce0", rx=0),
               T(84, y + 42, pid_, 24, INK, 700), T(420, y + 42, ts, 22, GREY, 500)]
    g1 += [T(84, 510, "member: post ID", 21, "#1967d2", 700), T(420, 510, "score: its time", 21, "#1967d2", 700)]
    ops = [("ZADD tl:u-7 <time> <post_id>", "insert; the same member again changes nothing new"),
           ("ZREVRANGE tl:u-7 0 49", "the newest 50, already in order"),
           ("ZREMRANGEBYRANK tl:u-7 0 -501", "trim: keep the newest 500")]
    units = [("set", "".join(g1))]
    for i, (op, what) in enumerate(ops):
        y = 140 + i * 130
        units.append((f"op{i}", R(780, y, 780, 104, "#e8f0fe", BLUE, rx=10) + T(804, y + 44, op, 24, INK, 800) +
                      T(804, y + 82, what, 22, GREY, 500)))
    figure("tl-zset", 1600, 560, units)


def id_fig():
    x0, y0, W = 80, 150, 1440
    parts = [(42, "milliseconds since an epoch", "#e8f0fe", BLUE), (12, "shard", "#fef7e0", AMBER), (10, "sequence", "#e6f4ea", GREEN)]
    units, x = [], x0
    for i, (bits, lbl, fill, col) in enumerate(parts):
        w = W * bits / 64
        units.append((f"f{i}", R(x, y0, w, 110, fill, col, rx=8) + T(x + w / 2, y0 + 50, f"{bits} bits", 26, INK, 800, "middle") +
                      T(x + w / 2, y0 + 88, lbl, 21, GREY, 600, "middle")))
        x += w
    units.append(("sort", T(x0, 360, "Sorting by ID is sorting by time: no extra column, no clock lookup", 26, INK, 800) +
                  T(x0, 400, "Minted by the post service itself: 1,024 IDs per millisecond per shard, no coordination", 22, GREY, 500)))
    units.append(("size", T(x0, 470, "A timeline entry = 8-byte ID + 8-byte score = 16 bytes", 26, "#1967d2", 800) +
                  T(x0, 510, "Chapter 2 multiplies it by 500 entries and 500 M readers", 22, GREY, 500)))
    figure("tl-id", 1600, 560, units, extra=T(x0, 110, "One 64-bit post ID", 24, INK, 800))


zset_fig()
id_fig()


# ── figures ──
def hook():
    """The follower distribution spans six orders of magnitude: the tail decides the architecture."""
    p = [T(40, 50, "One post, copied to every follower: harmless for the median, fatal for the tail", 28, INK, 800)]
    tiers = [
        ("Ordinary author (99 %)", "~200 followers", "1 post = 200 Redis inserts (< 2 ms). Cheap to push on write.", BLUE, "#e8f0fe"),
        ("Mid-tier creator (top 1 %)", "10 k – 100 k followers", "1 post = up to 100 k inserts. Push only to followers active in 24 h.", AMBER, "#fef7e0"),
        ("Celebrity tail (top 0.01 %)", "110 M followers", "1 post = 110 M inserts (15 min of the whole fleet). Never push: pull on read.", RED, "#fce8e6"),
    ]
    for i, (name, n, note, col, fill) in enumerate(tiers):
        x = 50 + i * 515
        p += [R(x, 100, 485, 270, fill, col, rx=14), T(x + 24, 152, name, 27, col, 800), T(x + 24, 218, n, 44, INK, 800)]
        words, line, ys = note.split(), "", 274
        for w_ in words:
            if len(line) + len(w_) > 38: p.append(T(x + 24, ys, line, 22, INK, 500)); line, ys = w_, ys + 30
            else: line = (line + " " + w_).strip()
        p.append(T(x + 24, ys, line, 22, INK, 500))
    p += [L(50, 420, 1565, 420, BLUE, 4),
          T(50, 462, "Timelines hold 16-byte post IDs (4 TB RAM), never 1 KB post bodies (250 TB); correctness filters run on read.", 24, BLUE, 800)]
    (OUT / "hook.svg").write_text(svgdoc(1620, 495, "".join(p)))


hook()
budget_bar(OUT / "budget.svg",
           [("Fetch + filter", 20, "service"),
            ("Ranking (80 ms)", 80, "queue"), ("Post cache", 20, "data"),
            ("Network", 20, "edge")],
           total=200, unit="ms", title="Read latency budget for GET /v1/feed (initial target p99 200 ms: 140 ms used, 60 ms spare)")
print(sorted(p.name for p in OUT.glob("*.svg")))
