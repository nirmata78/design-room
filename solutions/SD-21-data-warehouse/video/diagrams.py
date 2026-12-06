"""SD-21: the pictures that are not C4 views -> ./svg/ (sequences, the physical data model, the run lifecycle, figures).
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
def seq(name, parts, steps, size=22, row=56, width=1680):
    q = sq.Seq(width, size=size, row=row)
    for p in parts: q.part(*p)
    for st in steps:
        k = st[0]
        if k == "m": q.msg(st[1], st[2], st[3], **(st[4] if len(st) > 4 else {}))
        elif k == "r": q.ret(st[1], st[2], st[3], **(st[4] if len(st) > 4 else {}))
        elif k == "n": q.note(st[1], st[2], st[3], *(st[4:5]))
    q.save(OUT / f"{name}.svg")


HL = dict(hl=True)

# ── chapter 3.1: one journey per core FR ──
seq("j-land",
    [("db", "Orders DB (source)", "db"), ("cdc", "CDC reader", "container"), ("top", "Kafka topic", "container"),
     ("lnd", "Raw lander", "container"), ("lake", "Lake (S3)", "db")],
    [("n", "db", "db", "14:02:11 order 9182 → paid, committed at lsn 88213400117", "blue"),
     ("m", "db", "cdc", "the change, read from the replication log (no query on the table)"),
     ("m", "cdc", "top", "append {op: u, pk: 9182, lsn, ts_ms, after}, keyed by the pk"),
     ("m", "top", "lnd", "consumed within seconds"),
     ("n", "lnd", "lnd", "buffers 10 min per topic partition", "amber"),
     ("m", "lnd", "lake", "write raw/orders/dt=12-04/hour=14/", HL),
     ("n", "lake", "lake", "written once, never rewritten", "green")])

seq("j-build",
    [("eng", "Data engineer", "person"), ("git", "Spec repo (git)", "container"), ("orch", "Orchestrator", "container"),
     ("spk", "Spark", "container"), ("lake", "Lake (S3)", "db")],
    [("m", "eng", "git", "PR: mart.revenue_daily — inputs, partition, tier, deadline"),
     ("m", "orch", "git", "the planner reads every spec → one DAG"),
     ("n", "orch", "orch", "01:10 inputs clean.orders and clean.fx exist for 12-04", "blue"),
     ("m", "orch", "spk", "run revenue_daily for dt = 2026-12-04"),
     ("m", "spk", "lake", "read the inputs, that day only"),
     ("m", "spk", "lake", "write mart/revenue_daily/dt=12-04/", HL),
     ("n", "orch", "orch", "04:40 succeeded: downstream tasks become ready", "green")])

seq("j-status",
    [("bi", "Finance dashboard", "container"), ("st", "Status API", "container"), ("q", "Query engine", "container")],
    [("n", "bi", "bi", "07:55 before it refreshes, it asks", "blue"),
     ("m", "bi", "st", "GET /v1/tables/mart.revenue_daily/status"),
     ("r", "st", "bi", "as_of 2026-12-04, published 07:12, fresh", HL),
     ("m", "bi", "q", "SELECT … WHERE dt = DATE '2026-12-04'"),
     ("r", "q", "bi", "rows"),
     ("n", "bi", "bi", "banner: as of 4 Dec, published 07:12", "green")])

seq("j-query",
    [("an", "Analyst", "person"), ("q", "Query engine", "container"), ("lake", "Lake (S3)", "db")],
    [("m", "an", "q", "SQL: revenue by country since 1 Nov"),
     ("n", "q", "q", "plan: only dt = 11-01 … 12-04 (34 days), 3 columns", "blue"),
     ("m", "q", "lake", "read 34 day partitions × 3 column chunks"),
     ("r", "lake", "q", "4.1 GB of a 40 TB table"),
     ("r", "q", "an", "rows, and processedBytes = 4.1 GB", HL)])

# ── challenge 1: the trace, the runner-ups, the mechanism ──
seq("seq-c1-fail",
    [("orch", "Orchestrator", "container"), ("spk", "Spark job", "container"), ("lake", "Lake (S3)", "db"),
     ("q", "Query engine", "container"), ("apac", "APAC dashboard", "person")],
    [("m", "orch", "spk", "03:00 build clean.orders for 12-04 (overwrite the day)"),
     ("m", "spk", "lake", "delete the day's 1,800 old files"),
     ("m", "spk", "lake", "write new files … 60 % done"),
     ("n", "spk", "spk", "03:12 executor lost: the job fails", "red"),
     ("m", "apac", "q", "03:15 scheduled refresh: revenue for 12-04"),
     ("m", "q", "lake", "list the directory, read what is there"),
     ("r", "q", "apac", "revenue −40 %: 60 % of the day", HL),
     ("n", "orch", "orch", "03:40 retry; 04:25 succeeds", "amber"),
     ("n", "apac", "apac", "the −40 % email left at 03:16; nobody knows", "red")])

seq("seq-ru1-how",
    [("spk", "Spark job", "container"), ("lake", "Lake (S3)", "db"), ("sen", "Downstream sensor", "container")],
    [("m", "spk", "lake", "delete dt=2026-12-04/*"),
     ("m", "spk", "lake", "write 1,800 new files"),
     ("m", "spk", "lake", "write dt=2026-12-04/_SUCCESS last", HL),
     ("m", "sen", "lake", "is _SUCCESS there?"),
     ("r", "lake", "sen", "yes: start revenue_daily"),
     ("n", "spk", "sen", "on a normal night, this works", "blue")], row=60)

seq("seq-ru1-breaks",
    [("spk", "Spark re-run", "container"), ("lake", "Lake (S3)", "db"), ("q", "Query engine", "container"),
     ("an", "Analyst", "person")],
    [("m", "spk", "lake", "re-run: delete dt=12-04/* (the good day)"),
     ("n", "lake", "lake", "one big table: 72 k files a day to list and delete", "amber"),
     ("m", "an", "q", "query dt = 12-04"),
     ("m", "q", "lake", "list the directory; no marker check"),
     ("r", "q", "an", "a third of the day, as if complete", HL),
     ("n", "spk", "spk", "the re-run fails: good day deleted, no marker", "red"),
     ("n", "spk", "an", "~1.15 M files a day: every listing is minutes of half-states", "blue")])

seq("seq-ru2-how",
    [("spk", "Spark job", "container"), ("lake", "Lake (S3)", "db"), ("cat", "Catalog", "db"),
     ("q", "Query engine", "container")],
    [("m", "spk", "lake", "write new files; the old ones stay"),
     ("m", "spk", "lake", "write new metadata: manifests list the files"),
     ("m", "spk", "cat", "swap revenue_daily: m-41 → m-42 IF it is still m-41"),
     ("r", "cat", "spk", "committed: snapshot 42"),
     ("m", "q", "cat", "resolve revenue_daily"),
     ("r", "cat", "q", "m-42: the whole new day (before it, the whole old one)", HL)], row=60)

seq("seq-ru2-breaks",
    [("src", "EU payments source", "db"), ("spk", "Spark job", "container"), ("cat", "Catalog", "db"),
     ("bi", "CFO dashboard", "container")],
    [("n", "src", "src", "connector lag: 12-04 landed only 60 % of EU rows", "amber"),
     ("m", "spk", "cat", "job succeeds on 60 %: commit snapshot 42 to main"),
     ("m", "bi", "cat", "08:00 resolve main"),
     ("r", "cat", "bi", "snapshot 42: complete, atomic, EU −40 %", HL),
     ("n", "cat", "bi", "tests on main at 08:30 fail: the email is out", "red"),
     ("n", "src", "bi", "~1.5 bad inputs a week ≈ 75 wrong days a year", "blue")], row=60)

seq("seq-wap",
    [("spk", "Spark job", "container"), ("cat", "Catalog", "db"), ("gate", "Quality gate", "container"),
     ("rd", "Readers", "person")],
    [("m", "spk", "cat", "commit snapshot 42 to branch audit_r7 (main stays 41)"),
     ("m", "gate", "cat", "read branch audit_r7"),
     ("n", "gate", "gate", "EU rows vs 28-day baseline; revenue vs payments ±0.1 %", "blue"),
     ("m", "gate", "cat", "all pass: fast-forward main 41 → 42 IF main = 41", HL),
     ("m", "rd", "cat", "resolve main"),
     ("r", "cat", "rd", "snapshot 42, whole"),
     ("n", "gate", "rd", "a failed check: branch kept, main stays 41, marked stale", "amber")])

# ── challenge 2 ──
seq("seq-c2-rename",
    [("db", "Orders DB", "db"), ("cdc", "CDC reader", "container"), ("lnd", "Raw lander", "container"),
     ("spk", "Clean job", "container"), ("gate", "Quality gate", "container")],
    [("n", "db", "db", "Tue 14:00 migration: amount (dollars) → amount_cents", "amber"),
     ("m", "db", "cdc", "events now carry amount_cents, no amount"),
     ("m", "cdc", "lnd", "land as-is: a new column, the old one null"),
     ("n", "lnd", "lnd", "Tue 14:00 → Wed 00:00: rows with amount = null", "red"),
     ("m", "spk", "lnd", "Wed 01:20 clean job reads raw: succeeds"),
     ("m", "gate", "spk", "05:10 audit revenue: −38 % vs baseline"),
     ("n", "gate", "gate", "blocked: late, not wrong", "green"),
     ("n", "db", "gate", "found 15 hours after the change, at night, by the wrong team", "red")])

seq("seq-contract",
    [("cdc", "CDC reader", "container"), ("chk", "Contract check", "container"), ("reg", "Contract registry", "db"),
     ("quar", "Quarantine topic", "container"), ("own", "Orders team on-call", "person")],
    [("m", "cdc", "chk", "Tue 14:00:03 record without amount, with amount_cents"),
     ("m", "chk", "reg", "orders contract v7: compatible?"),
     ("r", "reg", "chk", "no: required field amount is missing"),
     ("m", "chk", "quar", "divert the record, keep it 30 days", HL),
     ("m", "chk", "own", "14:01 page: orders broke contract v7", HL),
     ("n", "reg", "own", "they publish v8 (amount_cents, unit: cents); quarantine replays in lsn order", "blue")])

# ── challenge 3 ──
seq("seq-c3-backfill",
    [("eng", "Data engineer", "person"), ("orch", "Scheduler", "container"), ("pool", "Shared pool", "container"),
     ("rd", "Readers", "person")],
    [("m", "eng", "orch", "11:00 backfill fx_convert for 1–30 Nov"),
     ("m", "orch", "pool", "30 days × 140 downstream tasks = 4,200 queued"),
     ("m", "pool", "rd", "1 Nov … 12 Nov republished, one day at a time"),
     ("n", "rd", "rd", "the November report: 12 days new FX, 18 old", "red"),
     ("n", "pool", "pool", "00:30 the tier-1 night run queues behind the rest", "red"),
     ("r", "pool", "rd", "08:00 revenue_daily not published", HL)])

seq("seq-backfill",
    [("bp", "Backfill planner", "container"), ("runs", "Run store", "db"), ("pools", "Backfill pool", "container"),
     ("spk", "Spark", "container"), ("cat", "Catalog", "db")],
    [("m", "bp", "runs", "lineage below fx_convert: 140 datasets; raw snapshots for 1–30 Nov"),
     ("m", "bp", "pools", "queue 30 days at priority backfill (preemptible)"),
     ("m", "pools", "spk", "run day d with inputs @ pinned snapshot IDs"),
     ("m", "spk", "cat", "commit each day to branch bf_fx_nov"),
     ("n", "pools", "pools", "00:30 tier-1 preempts the pool; it resumes at 07:30", "amber"),
     ("m", "bp", "cat", "30 days pass audit: fast-forward main once", HL)])

# ── challenge 4 ──
seq("seq-c4-scan",
    [("an", "Analyst", "person"), ("co", "Coordinator", "container"), ("wk", "Workers", "container"),
     ("lake", "Lake (S3)", "db")],
    [("m", "an", "co", "SELECT user_id, count(*) FROM events GROUP BY 1"),
     ("n", "co", "co", "no dt filter: 13 months, 2 PB, ~30 M files", "amber"),
     ("m", "co", "wk", "schedule every split"),
     ("m", "wk", "lake", "scan 2 PB at ~60 GB/s"),
     ("n", "wk", "lake", "≈ 9 h of the whole cluster; 499 analysts queue", "red"),
     ("n", "an", "lake", "or, priced per scan: 2 PB × $5 ≈ $10,000", "red")])

seq("seq-guard",
    [("an", "Analyst (growth)", "person"), ("co", "Coordinator", "container"), ("gd", "Scan guard", "container"),
     ("mt", "Cost meter", "container")],
    [("m", "an", "co", "the same query, tagged team = growth"),
     ("m", "co", "gd", "plan estimate: 2 PB, no partition filter on events"),
     ("r", "gd", "an", "rejected: events needs a dt filter; cap 5 TB", HL),
     ("m", "an", "co", "… WHERE dt >= current_date - 7"),
     ("m", "co", "gd", "estimate 50 GB: within cap and growth's budget"),
     ("m", "co", "mt", "finished: 48 GB charged to growth", HL)])

# ── challenge 5 ──
seq("seq-c5-short",
    [("cdc", "CDC reader", "container"), ("cat", "Catalog", "db"), ("orch", "Orchestrator", "container"),
     ("gate", "Quality gate", "container"), ("bi", "Finance dashboard", "container")],
    [("n", "cdc", "cdc", "22:40 one of 8 partitions of orders stalls", "amber"),
     ("m", "cdc", "cat", "raw hours keep committing: 7 of 8 partitions"),
     ("n", "orch", "orch", "01:00 every hour of 12-04 exists: inputs ready", "amber"),
     ("m", "orch", "gate", "audit revenue_daily for 12-04"),
     ("r", "gate", "orch", "volume −12 % vs baseline: inside ±20 % (a Sunday)"),
     ("r", "cat", "bi", "06:50 published: EU revenue 12 % short", HL),
     ("n", "cdc", "bi", "every task green; finance finds it on Tuesday", "red")])

seq("seq-watermark",
    [("cdc", "CDC reader", "container"), ("cat", "Catalog", "db"), ("sla", "SLA monitor", "container"),
     ("orch", "Orchestrator", "container"), ("own", "Owner on-call", "person")],
    [("m", "cdc", "cat", "commit raw hour; watermark: partition 5 at 22:40, others 23:59"),
     ("m", "sla", "orch", "orders complete for 12-04?"),
     ("r", "orch", "sla", "min watermark 22:40 (from catalog commits)"),
     ("n", "sla", "sla", "not complete: revenue_daily may not start", "amber"),
     ("m", "sla", "orch", "remaining tier-1 path: p90 3.1 h"),
     ("n", "sla", "sla", "start ≥ 05:00 → projected 08:35 > 08:00", "red"),
     ("m", "sla", "own", "05:00 page: projected 08:35; orders partition 5 stalled", HL),
     ("n", "cat", "own", "status API: late, as_of 12-03, reason attached", "blue")])


# ── chapter 3.2: the conceptual model (Chen) ──
c = er.Chen(1600, 780, size=24)
c.entity("s", 230, 420, "SOURCE")
c.entity("d", 800, 420, "DATASET")
c.entity("r", 1370, 420, "RUN")
c.rel("fd", 515, 420, "FEEDS")
c.rel("bb", 1085, 420, "BUILT BY")
c.rel("dep", 800, 170, "DEPENDS ON")
c.attr("sid", 230, 260, "source_id", of="s", key=True)
c.attr("did", 800, 570, "dataset_id", of="d", key=True)
c.attr("rid", 1370, 260, "run_id", of="r", key=True)
c.attr("day", 1500, 560, "day", of="r")
c.link("s", "fd", "1"); c.link("fd", "d", "N")
c.link("d", "bb", "1"); c.link("bb", "r", "N", total=True)
c.link("d", "dep", "M", src="t:0.15", role="reads", card_at=0.35, role_at=0.7)
c.link("dep", "d", "N", dst="t:0.85", role="feeds", card_at=0.65, role_at=0.3)
c.note(200, 640, 1080, "Per dataset and day, exactly ONE run's output is what readers see: that cardinality is no-partial-reads")
c.legend(1330, 40, size=18, rows=["rect", "dia", "key", "dbl"])
c.save(OUT / "erd-concept.svg", order=["s", "d", "fd", "dep", "r", "bb"])


# ── chapter 3.3 and the challenges: ONE physical model, built column group by column group ──
STAGES = ("3a", "3b", "C1", "C2", "C3", "C5")
W, X = 372, (10, 430, 850, 1270)
e = er.ERD(1652, 740, size=22, stages=STAGES)
e.entity("source", X[0], 24, W, "source", [
    ("source_id", "text", "PK"), ("kind", "enum", ""), ("owner_team", "text", ""), ("watermark", "timestamp", "", "C5")])
e.entity("dataset", X[1], 24, W, "dataset", [
    ("dataset_id", "text", "PK"), ("source_id", "text", "FK"), ("layer", "enum", ""), ("partition_key", "text", ""),
    ("tier", "int", ""), ("deadline", "time", ""), ("published_snapshot", "bigint", "FK", "C1"),
    ("p90_minutes", "int", "", "C5")], kind="focus")
e.entity("run", X[2], 24, W, "run", [
    ("run_id", "bigint", "PK"), ("dataset_id", "text", "FK"), ("day", "date", ""), ("state", "enum", ""),
    ("started_at", "timestamp", ""), ("ended_at", "timestamp", ""),
    ("input_snapshots", "json", "", "C3"), ("kind", "enum", "", "C3"), ("priority", "int", "", "C3")], since="3b")
e.entity("snap", X[3], 24, W, "snapshot", [
    ("snapshot_id", "bigint", "PK"), ("run_id", "bigint", "FK"), ("branch", "text", ""),
    ("committed_at", "timestamp", "")], since="C1")
y2 = e.below("source", "dataset", "run", "snap", gap=56)
e.entity("contract", X[0], y2, W, "contract", [
    ("source_id", "text", "PK"), ("version", "int", "PK"), ("schema", "json", ""), ("compat", "enum", "")], since="C2")
e.entity("dinput", X[1], y2, W, "dataset_input", [
    ("dataset_id", "text", "PK"), ("input_id", "text", "PK")])
e.entity("check", X[2], y2, W, "check_result", [
    ("run_id", "bigint", "PK"), ("check_name", "text", "PK"), ("status", "enum", "")], since="C1")
e.rel("contract", "source", "N", "1", src="t:0.5", dst="b:0.5")
e.rel("dataset", "source", "N", "1", src="l:@source_id", dst="r:@source_id", via="elbow")
e.rel("dinput", "dataset", "N", "1", src="t:0.5", dst="b:0.5")
e.rel("run", "dataset", "N", "1", src="l:@dataset_id", dst="r:@dataset_id", via="elbow")
e.rel("check", "run", "N", "1", src="t:0.5", dst="b:0.5")
e.rel("snap", "run", "N", "1", src="l:@run_id", dst="r:@run_id", via="elbow")
e.legend(X[0], 712)
e.save(OUT / "erd-3a.svg", upto="3a",
       order=["source", "dataset", "dataset.source_id", ("dataset.layer", "dataset.partition_key"),
              ("dataset.tier", "dataset.deadline"), "dinput"])
e.save(OUT / "erd-3b.svg", upto="3b", reveal="new",
       order=["run", ("run.day", "run.state"), ("run.started_at", "run.ended_at")])
e.save(OUT / "erd-c1.svg", upto="C1", reveal="new", order=["snap", "dataset.published_snapshot", "check"])
e.save(OUT / "erd-c2.svg", upto="C2", reveal="new")
e.save(OUT / "erd-c3.svg", upto="C3", reveal="new", order=["run.input_snapshots", ("run.kind", "run.priority")])
e.save(OUT / "erd-c5.svg", upto="C5", reveal="new", order=["source.watermark", "dataset.p90_minutes"])
e.save(OUT / "erd-physical.svg", reveal="none")                 # the recap: the whole model, once


# ── the run lifecycle: chapter 3 has only what the FRs need; challenge 1 adds the audit and the block ──
m = States(1880, 560, box=(300, 140), size=30)
m.state("wt", 20, 60, "Waiting", "inputs not ready")
m.start("wt")
m.state("rn", 520, 60, "Running", "one day, one job")
m.go("wt", "rn", "inputs exist")
m.state("ok", 1020, 60, "Succeeded", "files written", kind="final")
m.go("rn", "ok", "job ends")
m.state("fl", 520, 380, "Failed", "after 2 retries", kind="warn")
m.go("rn", "fl", "error")
m.go("fl", "rn", "retry", bend=-120)
m.save(OUT / "state-run-v1.svg")

m = States(1880, 600, box=(300, 140), size=30)
m.state("wt", 20, 60, "Waiting", "inputs published")
m.start("wt")
m.state("rn", 520, 60, "Running", "writes a branch")
m.go("wt", "rn", "inputs ready")
m.state("au", 1020, 60, "Auditing", "checks on the branch")
m.go("rn", "au", "committed")
m.state("pb", 1520, 60, "Published", "main fast-forwarded", kind="final")
m.go("au", "pb", "checks pass")
m.state("fl", 520, 400, "Failed", "after 2 retries", kind="warn")
m.go("rn", "fl", "error")
m.go("fl", "rn", "retry", bend=-120)
m.state("bk", 1020, 400, "Blocked", "main unchanged, stale", kind="warn")
m.go("au", "bk", "a blocking check fails")
m.save(OUT / "state-run.svg")


# ── figures ──
def figure(name, w, h, units, extra=""):
    """units: [(key, svg)]: one <g data-k> per reveal unit, revealed in order (steps.json), then the always-on extra."""
    body = extra + "".join(f'<g data-k="{k}">{x}</g>' for k, x in units)
    (OUT / f"{name}.svg").write_text(svgdoc(w, h, body))
    (OUT / f"{name}.steps.json").write_text(json.dumps([[k] for k, _ in units]))


def wrap(x, y, text, width_chars, size, col=INK, weight=500, lh=30):
    out, line, yy = [], "", y
    for w_ in text.split():
        if len(line) + len(w_) + 1 > width_chars:
            out.append(T(x, yy, line, size, col, weight)); line, yy = w_, yy + lh
        else:
            line = (line + " " + w_).strip()
    out.append(T(x, yy, line, size, col, weight))
    return "".join(out)


def tension():
    """Hook figure: three problems that look like one 'nightly ETL'."""
    p = [T(40, 50, "Three problems that look like one nightly ETL", 28, INK, 800)]
    cards = [
        ("1 · A scheduling problem", "~2,000 tables in one DAG; 40 of them due by 08:00, every night", "a critical path, with slack", BLUE, "#e8f0fe"),
        ("2 · A correctness problem", "100 sources that change without warning; ~1.5 bad inputs a week", "late beats wrong: audit first", RED, "#fce8e6"),
        ("3 · A cost problem", "one unfiltered query over 2 PB ≈ $10,000, weeks of the pipeline", "price it before it runs", AMBER, "#fef7e0"),
    ]
    for i, (t, s, n, col, fill) in enumerate(cards):
        x = 60 + i * 510
        p += [R(x, 105, 470, 255, fill, col, rx=14), T(x + 24, 158, t, 27, col if col != AMBER else "#b06000", 800),
              wrap(x + 24, 206, s, 34, 22), T(x + 24, 330, n, 22, col if col != AMBER else "#b06000", 800)]
    (OUT / "tension.svg").write_text(svgdoc(1600, 400, "".join(p)))


def col_rows():
    """Primer 1: the same table as rows and as columns; a query reads 3 columns of 100."""
    cols = ["dt", "country", "revenue", "user", "device", "…"]
    g1 = [T(80, 120, "Row layout: each row's values together", 24, INK, 800)]
    for r in range(5):
        y = 150 + r * 62
        g1.append(R(80, y, 620, 50, "#f8f9fa", GREY, rx=6))
        for j, c in enumerate(cols):
            g1.append(T(100 + j * 100, y + 33, f"{c}{r + 1}" if c != "…" else "…", 19, GREY, 600))
    g1.append(T(80, 490, "a query on 3 columns reads all 100", 22, "#c5221f", 700))
    g2 = [T(900, 120, "Column layout: each column's values together", 24, INK, 800)]
    for j, c in enumerate(cols):
        x = 900 + j * 108
        hot = c in ("dt", "country", "revenue")
        g2.append(R(x, 150, 92, 300, "#e8f0fe" if hot else "#f8f9fa", BLUE if hot else GREY, rx=6))
        g2.append(T(x + 46, 185, c, 19, "#1967d2" if hot else GREY, 700, "middle"))
        for r in range(4):
            g2.append(T(x + 46, 230 + r * 52, f"{c}{r + 1}" if c != "…" else "…", 17, INK if hot else GREY, 500, "middle"))
    g3 = [T(900, 490, "reads 3 % of the bytes; like values compress ~6 ×", 22, "#188038", 700)]
    figure("col-rows", 1600, 540, [("rows", "".join(g1)), ("cols", "".join(g2)), ("gain", "".join(g3))])


def col_file():
    """Primer 2: one Parquet file: row groups, column chunks, min/max statistics in the footer; a filter skips row groups."""
    g1 = [T(80, 70, "One Parquet file (~512 MB)", 26, INK, 800)]
    rgs = [("row group 1", "country: AT … DE", False), ("row group 2", "country: DE … FR", True), ("row group 3", "country: FR … US", False)]
    for i, (n, s, hit) in enumerate(rgs):
        y = 110 + i * 120
        g1 += [R(80, y, 640, 100, "#e8f0fe", BLUE, rx=8), T(100, y + 40, n, 22, "#1967d2", 800),
               T(100, y + 76, "dt · country · revenue · … one chunk per column", 19, INK, 500)]
    g1 += [R(80, 470, 640, 70, "#fef7e0", AMBER, rx=8), T(100, 514, "footer: min / max per column, per row group", 21, "#b06000", 800)]
    g2 = [T(860, 160, "WHERE country = 'FR'", 26, INK, 800, "start")]
    for i, (n, s, hit) in enumerate(rgs):
        y = 220 + i * 70
        g2.append(T(860, y, f"{n}: {s}", 22, INK, 600))
        g2.append(T(1340, y, "read" if hit else "skipped", 22, "#188038" if hit else "#c5221f", 800))
    g3 = [T(860, 470, "The footer is read first: 2 of 3 row groups never leave S3.", 22, INK, 600),
          T(860, 510, "Sorting by country inside a file makes ranges narrow.", 22, GREY, 500)]
    figure("col-file", 1600, 580, [("file", "".join(g1)), ("skip", "".join(g2)), ("why", "".join(g3))])


def col_parts():
    """Primer 3: a table as directories per day; a date filter skips days; why file size matters."""
    g1 = [T(80, 70, "A table is files in directories, one per day", 26, INK, 800)]
    days = ["dt=2026-12-01", "dt=2026-12-02", "dt=2026-12-03", "dt=2026-12-04"]
    for i, d in enumerate(days):
        y = 110 + i * 82
        hit = i >= 2
        g1 += [R(80, y, 560, 66, "#e6f4ea" if hit else "#f8f9fa", GREEN if hit else GREY, rx=8),
               T(100, y + 42, f"events/{d}/  (40 files)", 21, INK, 600)]
    g2 = [T(720, 150, "WHERE dt >= DATE '2026-12-03'", 24, INK, 800),
          T(720, 196, "→ only 2 of 395 day directories are opened", 22, "#188038", 700),
          T(720, 236, "that is partition pruning, before any file", 22, GREY, 500)]
    g3 = [R(720, 300, 820, 170, "#fef7e0", AMBER, rx=10),
          T(744, 344, "File size matters", 24, "#b06000", 800),
          T(744, 386, "7 MB files: 70 × more files to list and open", 21, INK, 600),
          T(744, 424, "~512 MB files: few footers, long sequential reads", 21, INK, 600)]
    figure("col-parts", 1600, 520, [("dirs", "".join(g1)), ("prune", "".join(g2)), ("size", "".join(g3))])


def snap_tree():
    """Mechanism 1 figure: the snapshot tree and the one pointer the catalog swaps."""
    g1 = [R(60, 90, 360, 90, "#fce8e6", RED, rx=10), T(80, 130, "catalog row: revenue_daily", 21, "#c5221f", 800),
          T(80, 162, "main → m-41   (the only mutable cell)", 19, INK, 600)]
    g2 = [R(520, 60, 330, 70, "#e8f0fe", BLUE, rx=8), T(540, 104, "metadata m-41 (snapshot 41)", 20, "#1967d2", 800),
          R(520, 170, 330, 70, "#e8f0fe", BLUE, rx=8), T(540, 214, "manifest list", 20, "#1967d2", 700),
          R(520, 280, 150, 70, "#e8f0fe", BLUE, rx=8), T(536, 322, "manifest A", 19, INK, 600),
          R(700, 280, 150, 70, "#e8f0fe", BLUE, rx=8), T(716, 322, "manifest B", 19, INK, 600),
          T(520, 400, "files of 12-01 … 12-03, with min/max", 19, GREY, 500),
          L(420, 135, 520, 95, BLUE), L(685, 130, 685, 170, BLUE), L(600, 240, 595, 280, BLUE), L(770, 240, 775, 280, BLUE)]
    g3 = [R(1000, 60, 340, 70, "#e6f4ea", GREEN, rx=8), T(1020, 104, "metadata m-42 (snapshot 42)", 20, "#188038", 800),
          R(1000, 170, 340, 70, "#e6f4ea", GREEN, rx=8), T(1020, 214, "manifest list: A, B + C", 20, "#188038", 700),
          R(1190, 280, 150, 70, "#e6f4ea", GREEN, rx=8), T(1206, 322, "manifest C", 19, INK, 600),
          T(1000, 400, "+ the new files of 12-04; A and B shared", 19, GREY, 500),
          L(1170, 130, 1170, 170, GREEN), L(1265, 240, 1265, 280, GREEN), L(1060, 240, 850, 300, GREEN, dash=True)]
    g4 = [T(60, 470, "Commit = UPDATE catalog SET main = m-42 WHERE main = m-41", 23, INK, 800),
          T(60, 510, "Readers resolve main once and read exactly that tree; a lost race changes nothing.", 21, GREY, 500)]
    figure("snap-tree", 1600, 540, [("ptr", "".join(g1)), ("old", "".join(g2)), ("new", "".join(g3)), ("swap", "".join(g4))])


col_rows()
col_file()
col_parts()
tension()
snap_tree()
budget_bar(
    OUT / "budget.svg",
    [("land and settle", 1, "edge"),
     ("critical path", 3, "service"),
     ("one full retry", 3, "data"),
     ("audit + publish", 0.5, "edge")],
    total=8, unit="h", spare="spare",
    title="00:00 → 08:00: a 3 h critical path leaves room for one full retry and 0.5 h spare"
)
print(sorted(p.name for p in OUT.glob("*.svg")))
