"""SD-08: the pictures that are not C4 views -> ./svg/ (sequences, the physical data model, a post's lifecycle, figures).
Every C4 view (context, containers, V1 -> V3, flows, challenge zooms, recap, alternate) comes from ../workspace.dsl +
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


# ── the physical data model ──
e = er.ERD(1620, 710, size=26)
e.entity("ox", 30, 28, 480, "outbox  (same PG shard)",
         [("event_id", "bigint", "PK"), ("post_id", "bigint", "FK"), ("author_id", "bigint", "IX"),
          ("event_type", "text", ""), ("created_at", "ts", "")],
         caption="committed in same SQL txn as post")
e.entity("po", 560, 28, 500, "post  (sharded PostgreSQL)",
         [("post_id", "bigint", "PK"), ("author_id", "bigint", "IX"), ("client_key", "uuid", "UQ"),
          ("audience", "text", ""), ("status", "text", "")],
         kind="focus", caption="truth; 64-bit ID embeds ms + shard")
e.entity("ai", 1110, 28, 480, "author_index  (Cassandra)",
         [("author_id", "bigint", "PK"), ("created_at", "ts", "IX"), ("post_id", "bigint", "FK"),
          ("status", "text", "")],
         caption="1 partition/author: pull & rebuild")

y2 = e.below("ox", "po", "ai", gap=36)
e.entity("tc", 30, y2, 760, "timeline_cache  (Redis Cluster)",
         [("tl:{viewer_id}", "ZSET <= 500", "PK"),
          ("celeb:{author_id}", "ZSET <= 100", "PK"),
          ("sess:{viewer_id}", "LIST TTL 5m", "")],
         kind="redis", caption="derived: 16 B IDs = 4 TB (never bodies)")
e.entity("pc", 830, y2, 760, "post_cache  (Memcached, isolated)",
         [("post:{post_id}", "body + status", "PK"),
          ("removed:recent", "SET TTL 1h", "")],
         kind="redis", caption="4.5 M hydrations/s; delete invalidated")

e.rel("ox", "po", "N", "1", src="r:@post_id", dst="l:@post_id", via="elbow")
e.rel("ai", "po", "N", "1", src="l:@post_id", dst="r:@post_id", via="elbow")
e.legend()
e.save(OUT / "erd-physical.svg", order=["po", "ox", "ai", "tc", "pc"])


# ── the lifecycle of one post (challenges 1, 3, 5) ──
m = States(1640, 580, box=(340, 140), size=28)
m.state("pub", 60, 60, "Published", "post + outbox committed")
m.start("pub")
m.state("fan", 650, 60, "FannedOut", "pushed or in celeb list", kind="final")
m.go("pub", "fan", "worker / celeb")
m.state("del", 1240, 60, "Deleted", "tombstone + cache drop", kind="warn")
m.go("fan", "del", "DELETE (< 5 s)")
m.state("res", 650, 380, "Restricted", "audience narrowed")
m.go("fan", "res", "PATCH audience")
m.go("res", "del", "DELETE (< 5 s)")
m.state("prg", 1240, 380, "Purged", "IDs trimmed; row aged", kind="final")
m.go("del", "prg", "lazy cleanup")
m.state("reb", 60, 380, "Rebuilt", "pulled from author_index")
m.go("fan", "reb", "shard miss / 30d")
m.save(OUT / "state-post.svg")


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
