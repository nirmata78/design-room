"""SD-02: the pictures that are not C4 views -> ./svg/ (sequences, the physical data model, the sub-window bucket lifecycle, figures).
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
def seq(name, parts, steps, size=24, row=54, width=1600):
    q = sq.Seq(width, size=size, row=row)
    for p in parts: q.part(*p)
    for st in steps:
        k = st[0]
        if k == "m": q.msg(st[1], st[2], st[3], **(st[4] if len(st) > 4 else {}))
        elif k == "r": q.ret(st[1], st[2], st[3], **(st[4] if len(st) > 4 else {}))
        elif k == "n": q.note(st[1], st[2], st[3], *(st[4:5]))
    q.save(OUT / f"{name}.svg")

seq("seq-slide",
    [("pl", "Player app", "person"), ("col", "Collector", "container"), ("ring", "60-slot ring + CMS", "container"), ("hp", "Top-K ranker", "container")],
    [("m", "pl", "col", "POST /v1/views: event_id e9a1, show s-42 (after 5-s dwell)"),
     ("n", "col", "col", "Geo-IP -> US-NY; clamp client_ts to +/- 60 s; append to Kafka", "amber"),
     ("m", "col", "ring", "1-s combined delta: (US-NY, s-42, +310) and (NATIONAL, s-42, +310)", dict(kind="async")),
     ("n", "ring", "ring", "slot s = floor(t / 10) mod 60: add +310 to bucket[s] and rolling_sum", "blue"),
     ("n", "ring", "ring", "10-s tick advances to s+1: subtract expiring bucket[s+1] from rolling_sum, zero it", "green"),
     ("m", "ring", "hp", "updated 10-min sum for s-42 -> sift into Top-1,000 min-heap"),
     ("r", "hp", "ring", "emit Top-25 snapshot every 2 s (as_of, version)", dict(hl=True))],
    size=24, row=52, width=1700)

seq("seq-read",
    [("vw", "Viewer (1 M/s)", "person"), ("cdn", "Edge CDN", "container"), ("api", "Leaderboard API", "container"), ("rd", "Redis cache", "db")],
    [("m", "rd", "api", "1-s background ticker: MGET 201 Top-25 blobs (400 KB total)", dict(kind="async")),
     ("n", "api", "api", "filter Top 25 against takedowns -> swap Top-10 pointer", "green"),
     ("m", "vw", "cdn", "GET /v1/trending?region=US-NY"),
     ("n", "cdn", "cdn", "98 % edge hit (max-age=2, SWR=3 s)", "blue"),
     ("m", "cdn", "api", "on edge revalidate: conditional GET (If-None-Match)"),
     ("r", "api", "cdn", "200 OK from pod RAM in 0.2 ms (X-Leaderboard-As-Of)", dict(hl=True)),
     ("r", "cdn", "vw", "Top-10 JSON in 12 ms; 0 per-request Redis reads", dict(hl=True))],
    size=24, row=52, width=1700)

# ── the physical data model ──
e = er.ERD(1600, 825, size=25)
e.entity("lb", 30, 30, 470, "leaderboard_blob  (Redis)", [
    ("region", "text", "PK"),
    ("version", "bigint", ""),
    ("as_of", "ts", ""),
    ("top25_json", "jsonb", ""),
    ("_canary_count", "int", "")],
    kind="focus", caption="201 keys (200 regions + US); 2 KB each")
e.entity("wr", 570, 30, 470, "window_ring  (Flink state)", [
    ("region", "text", "PK"),
    ("title_id", "text", "PK"),
    ("head_slot", "uint8", ""),
    ("buckets_60", "uint32[60]", ""),
    ("rolling_sum", "uint32", "")],
    kind="redis", caption="exact ring for studio / top-1,000 titles")
e.entity("tm", 1110, 30, 460, "title_meta  (Catalog)", [
    ("title_id", "text", "PK"),
    ("title_name", "text", ""),
    ("poster_url", "text", ""),
    ("playable", "bool", "IX")],
    kind="ext", caption="broadcast to ranker & API filter")
e.entity("cm", 30, e.below("lb", "wr", "tm", gap=32), 470, "cms_bucket  (Flink state)", [
    ("region", "text", "PK"),
    ("slot_idx", "uint8", "PK"),
    ("matrix_4x32k", "uint32[]", ""),
    ("window_end", "ts", "")],
    kind="redis", caption="512 KB/slot x 60 = 30 MB/region")
e.entity("mb", 570, e.below("lb", "wr", "tm", gap=32), 470, "baseline  (ClickHouse)", [
    ("region", "text", "PK"),
    ("title_id", "text", "PK"),
    ("minute", "ts", "PK"),
    ("views_1m", "uint32", ""),
    ("mean_7d_10m", "float32", "")],
    caption="30 days of minute counts; 280 GB")
e.entity("dd", 1110, e.below("lb", "wr", "tm", gap=32), 460, "seen_event  (RocksDB)", [
    ("event_id", "uuid", "PK"),
    ("title_id", "text", ""),
    ("first_seen", "ts", "")],
    kind="redis", caption="2-min TTL; drops retry duplicates")
e.rel("wr", "lb", "N", "1", src="l:@region", dst="r:@region", via="elbow")
e.rel("wr", "tm", "N", "1", src="r:@title_id", dst="l:@title_id", via="elbow")
e.rel("cm", "lb", "N", "1", src="t:0.3", dst="b:0.3", label="")
e.rel("mb", "wr", "N", "1", src="t:0.5", dst="b:0.5", label="")
e.legend()
e.save(OUT / "erd-physical.svg", order=["lb", "wr", "tm", "cm", "mb", "dd"])

# ── the lifecycle of one 10-second sub-window bucket (challenges 1 and 3) ──
m = States(1640, 560, box=(340, 145), size=30)
m.state("act", 70, 70, "Active slot s", "accumulating 10 s")
m.start("act")
m.state("win", 650, 70, "In 10-min window", "slots s-1 .. s-59", kind="final")
m.go("act", "win", "10-s tick")
m.state("exp", 1230, 70, "Expiring at +600 s", "subtract from sum", kind="warn")
m.go("win", "exp", "60th tick")
m.state("zer", 650, 360, "Zeroed & recycled", "ready for next lap")
m.go("exp", "zer", "clear slot")
m.go("zer", "act", "ring wraps", bend=-120)
m.save(OUT / "state-bucket.svg")

# ── hook figure: two ways a Top-K leaderboard lies ──
def tension():
    """Why Top-K is harder than sorting: the partition-merge trap and the silent-freeze trap."""
    p = [T(40, 48, "Two ways a Top-10 leaderboard lies at 9 p.m. — while every server reports 200 OK", 27, INK, 800)]
    cards = [
        ("1 · The partition-merge trap", "Rank #11 everywhere > Rank #1 once",
         "Show A is #11 on all 32 partitions (900 views each = 28,800). Show B is #1 on one partition (1,000 views total). Merging local Top-10 lists drops Show A completely.",
         RED, "#fce8e6"),
        ("2 · The memory cliff", "100k shows = 6 GB · 50M clips = 3 TB",
         "Exact 60-bucket ring buffers fit in RAM for a studio catalog, then blow up 500x when user-generated clips launch — forcing a windowed Count-Min Sketch.",
         AMBER, "#fef7e0"),
        ("3 · The silent freeze", "A stuck job looks like a quiet evening",
         "When the read path is properly cached, a stalled stream job leaves a valid Top 10 frozen in Redis. Only an as_of age SLI and a synthetic canary show notice.",
         BLUE, "#e8f0fe")
    ]
    for i, (kicker, head, body, col, fill) in enumerate(cards):
        x = 50 + i * 515
        p += [R(x, 95, 485, 285, fill, col, rx=14),
              T(x + 22, 142, kicker, 23, col, 800),
              T(x + 22, 184, head, 25, INK, 800)]
        words, line, ys = body.split(), "", 232
        for w_ in words:
            if len(line) + len(w_) > 38:
                p.append(T(x + 22, ys, line, 21, INK, 500))
                line, ys = w_, ys + 28
            else:
                line = (line + " " + w_).strip()
        if line:
            p.append(T(x + 22, ys, line, 21, INK, 500))
    p += [L(50, 425, 1565, 425, GREEN, 4),
          T(50, 464, "Write path: 100,000 view-starts/s -> precompute 10-s sub-buckets, sum counts before Top-K", 22, BLUE, 800),
          T(1565, 464, "Read path: 1,000,000 reads/s -> 2 KB cached blob →", 22, GREEN, 800, "end")]
    (OUT / "tension.svg").write_text(svgdoc(1620, 495, "".join(p)))

tension()
budget_bar(OUT / "budget.svg", [
    ("Player beacon", 0.5, "client"),
    ("Collector + Kafka", 0.2, "edge"),
    ("1-s combine + 2-s emit", 2.0, "service"),
    ("Top-K merge + Redis SET", 0.3, "data"),
    ("API poller + Edge CDN", 1.0, "cache")
], total=5, unit="s", title="From a view-start to the served Top-10 carousel, worst case (initial target p99 5 s)")
print(sorted(p.name for p in OUT.glob("*.svg")))
