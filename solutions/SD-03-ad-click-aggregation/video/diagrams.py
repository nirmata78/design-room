"""SD-03: the pictures that are not C4 views -> ./svg/ (journeys, sequences, the conceptual and the staged physical data model,
the hour's lifecycle, the primers' figures and the sub-designs' figures).
Every C4 view (context, containers, V1 -> V3, flows, challenge zooms, runner-up whiteboards, recap, alternate) comes from
../workspace.dsl + ../views.json through c4-diagrams; this file never draws a box of the architecture.
Run by ref_solution.py diagrams (which renders the C4 views first, into the same folder); never clears svg/."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]                     # the repo
sys.path.insert(0, str(ROOT / ".claude/skills/reference-solution/kit"))
import seqsvg as sq                                                     # noqa: E402
import erdsvg as er                                                     # noqa: E402
from statesvg import States                                             # noqa: E402
from figsvg import budget_bar, svgdoc, T, R, L, esc                    # noqa: E402,F401

OUT = pathlib.Path(__file__).resolve().parent / "svg"; OUT.mkdir(exist_ok=True)
INK, RED, GREEN, BLUE, GREY, AMBER = "#202124", "#ea4335", "#34a853", "#4285f4", "#5f6368", "#fbbc05"
DBLUE, DGREEN, DAMBER, DRED = "#1967d2", "#188038", "#b06000", "#c5221f"
LBLUE, LGREEN, LAMBER, LRED, LGREY = "#e8f0fe", "#e6f4ea", "#fef7e0", "#fce8e6", "#f8f9fa"


# ═════════ sequences: one message or note per reveal step ═════════
def seq(name, parts, steps, size=24, row=54, width=1500):
    q = sq.Seq(width, size=size, row=row)
    for p in parts: q.part(*p)
    for st in steps:
        k = st[0]
        if k == "m": q.msg(st[1], st[2], st[3], **(st[4] if len(st) > 4 else {}))
        elif k == "r": q.ret(st[1], st[2], st[3], **(st[4] if len(st) > 4 else {}))
        elif k == "n": q.note(st[1], st[2], st[3], *(st[4:5]))
    q.save(OUT / f"{name}.svg")

A = dict(kind="async")
H = dict(hl=True)

# ── chapter 3.1 · one journey per core functional requirement ──
seq("j-record",
    [("sdk", "Ad SDK", "person"), ("col", "Collector", "container"), ("kf", "Event log", "queue")],
    [("n", "sdk", "sdk", "known: the ID it minted at the impression, type, ad, impression (for a click), its clock", "blue"),
     ("m", "sdk", "col", "POST /v1/events: a batch of up to 500"),
     ("n", "col", "col", "known now: server time, collector ID; the campaign comes from the ad, never from the client", "blue"),
     ("m", "col", "kf", "append, key = event_id, acks=all"),
     ("r", "kf", "col", "ack: two zones have it"),
     ("r", "col", "sdk", "202 Accepted", H),
     ("n", "sdk", "sdk", "no answer? retry the same batch: the same IDs", "amber")])

seq("j-live",
    [("adv", "Advertiser", "person"), ("api", "Reporting API", "container"), ("live", "Live store", "db")],
    [("n", "adv", "adv", "known: campaign 42, the last hour, by minute", "blue"),
     ("m", "adv", "api", "GET /v1/campaigns/42/live?step=1m"),
     ("m", "api", "live", "minute rows, the latest version of each"),
     ("r", "live", "api", "60 rows, the newest at 20:14"),
     ("r", "api", "adv", "rows + as_of 20:14:06 + provisional", H),
     ("n", "adv", "adv", "the page asks again every 10 s: fresh enough, no push channel needed", "amber")])

seq("j-bill",
    [("inv", "Invoicing", "ext"), ("api", "Reporting API", "container"), ("bill", "Billing tables", "db")],
    [("n", "inv", "inv", "known: advertiser 7, October; it runs once a day", "blue"),
     ("m", "inv", "api", "GET /v1/billing/hours?month=2026-10"),
     ("m", "api", "bill", "final hours, the latest version of each"),
     ("r", "bill", "api", "hour, version, cost_micros, manifest_id"),
     ("r", "api", "inv", "final: true; integers, never floats", H),
     ("n", "inv", "inv", "a later version of a billed hour reaches it as an adjustment (FR4)", "amber")])

seq("j-correct",
    [("fr", "Fraud system", "ext"), ("top", "fraud.invalidations", "queue"), ("job", "Billing job", "container")],
    [("n", "fr", "fr", "known: 3.1 M click IDs from botnet 17, each with its hour", "blue"),
     ("m", "fr", "top", "append: event_id, hour, reason, rule_version", A),
     ("n", "top", "top", "append only: nothing is ever deleted", "amber"),
     ("m", "top", "job", "consumed: those hours are queued for a re-run", A),
     ("n", "job", "job", "the bill changes as a new version, never an edit (challenge 5)", "green")])

# ── V1 one level down · the event log ──
seq("seq-acks",
    [("col", "Collector", "container"), ("L", "Broker, zone a: leader", "queue"), ("F1", "Broker, zone b", "queue"),
     ("F2", "Broker, zone c", "queue")],
    [("m", "col", "L", "produce batch to p311 (pid 7, seq 41), acks=all"),
     ("n", "L", "L", "appended at offset 81,220, in its own log", "blue"),
     ("m", "F1", "L", "fetch from offset 81,220"),
     ("r", "L", "F1", "the batch"),
     ("m", "F2", "L", "fetch from offset 81,220"),
     ("r", "L", "F2", "the batch"),
     ("n", "L", "F2", "every in-sync replica has it: the high watermark moves past 81,220", "green"),
     ("r", "L", "col", "ack: only now does the collector answer 202", H),
     ("n", "F1", "F2", "zone c 30 s behind? it leaves the in-sync set; acks need a and b: still 2", "amber")],
    size=23, row=50)

seq("seq-zoneloss",
    [("col", "Collector", "container"), ("L", "Broker, zone a", "queue"), ("F1", "Broker, zone b", "queue"),
     ("F2", "Broker, zone c", "queue"), ("ctl", "Controller", "container")],
    [("m", "col", "L", "produce batch 42 to p311 (pid 7, seq 42)"),
     ("n", "L", "F1", "appended in a; copied to b; c has not fetched it yet", "blue"),
     ("n", "L", "L", "zone a fails before the ack", "red"),
     ("m", "ctl", "F1", "lead p311: b is in the in-sync set"),
     ("m", "col", "F1", "no ack: retry batch 42 (pid 7, seq 42)"),
     ("r", "F1", "col", "seq 42 already here: ack, no second copy", dict(colour=GREEN)),
     ("m", "F2", "F1", "fetch: c catches up"),
     ("n", "F1", "F2", "in-sync set {b, c} = 2 ≥ min.insync.replicas: writes go on", "green")],
    size=22, row=50, width=1560)

seq("seq-iceberg-commit",
    [("sink", "Lake sink", "container"), ("gcs", "Object store", "db"), ("cat", "Catalog", "ext"),
     ("rd", "A billing run", "container")],
    [("m", "sink", "gcs", "write new Parquet files for hour 14:00"),
     ("m", "sink", "gcs", "write a manifest: those files, their partition, stats"),
     ("m", "sink", "gcs", "write metadata v813: snapshot S813 = S812 + the manifest"),
     ("m", "sink", "cat", "swap the table pointer v812 → v813, only if it is still v812"),
     ("r", "cat", "sink", "ok: one atomic step", H),
     ("n", "rd", "rd", "a run that pinned S812 still reads exactly S812", "green"),
     ("n", "sink", "cat", "lost the swap to another writer? re-read v813, re-apply, retry", "amber")])

# ── challenge 1 · freshness ──
seq("seq-c1-case",
    [("adv", "Advertiser", "person"), ("pace", "Budget pacing", "ext"), ("v1", "V1: billing job", "container")],
    [("n", "adv", "adv", "20:00 campaign 42 starts, $50 k daily budget", "blue"),
     ("n", "adv", "pace", "20:07 a sports break: the budget is already spent", "amber"),
     ("m", "pace", "v1", "spend of campaign 42 so far?"),
     ("r", "v1", "pace", "the last final hour is Monday 19:00"),
     ("n", "pace", "pace", "keeps buying for two days: an overspend nobody sees", "red"),
     ("m", "adv", "v1", "dashboard: how is tonight going?"),
     ("r", "v1", "adv", "nothing until Wednesday 21:00", H)])

seq("seq-ru1-how",
    [("log", "Event log", "queue"), ("sp", "Speed layer: code A", "container"), ("bt", "Batch layer: code B", "container"),
     ("api", "Query", "container")],
    [("m", "log", "sp", "every event, as it arrives", A),
     ("n", "sp", "sp", "incremental counts in seconds; dedup over a short window", "blue"),
     ("m", "bt", "log", "the closed hour, as files"),
     ("n", "bt", "bt", "recompute from scratch; exact dedup over the hour", "blue"),
     ("m", "api", "bt", "closed hours: the batch view"),
     ("m", "api", "sp", "the hours since: the realtime view"),
     ("n", "api", "api", "answer = batch view up to H, realtime view after", "green")])

seq("seq-ru1-breaks",
    [("pm", "Product rule", "person"), ("bt", "Batch: code B", "container"), ("sp", "Speed: code A", "container"),
     ("adv", "Advertiser", "person")],
    [("n", "pm", "pm", "3 Mar: two clicks on one impression within 30 s bill once", "blue"),
     ("m", "pm", "bt", "shipped in code B (SQL) on 3 March"),
     ("m", "pm", "sp", "shipped in code A (Java) on 24 March", H),
     ("n", "sp", "sp", "for three weeks live runs 1.8 % above the bill", "red"),
     ("m", "sp", "adv", "Tuesday 20:00, live spend: $10,180"),
     ("m", "bt", "adv", "Thursday, final spend: $10,000"),
     ("n", "adv", "adv", "spend went down? a bug, or a rule? nobody can say", "red"),
     ("n", "bt", "sp", "dedup is where the money is: 0.3 % retried ≈ $375 M a month (chapter 2)", "amber")])

seq("seq-ru2-how",
    [("log", "Event log", "queue"), ("job", "Stream job v1", "container"), ("bill", "Billing tables", "db"),
     ("job2", "Stream job v2", "container")],
    [("m", "log", "job", "events, continuously", A),
     ("n", "job", "job", "dedup state and event-time windows, one per hour", "blue"),
     ("m", "job", "bill", "hour 14:00, once the watermark passes 15:00 + lateness"),
     ("n", "job2", "job2", "a bug fix: start v2 from the oldest offset", "amber"),
     ("m", "log", "job2", "replay everything still in the log", A),
     ("m", "job2", "bill", "write a second table; switch the readers; drop v1")])

seq("seq-ru2-breaks",
    [("ph", "Offline phone", "person"), ("job", "Stream job", "container"), ("bill", "Billing tables", "db"),
     ("fin", "Finance", "person")],
    [("n", "job", "job", "exact needs every hour open 48 h: 69 TB of seen IDs", "red"),
     ("m", "job", "bill", "16:00: hour 14:00 written; its state dropped"),
     ("m", "ph", "job", "Wed 06:00: 300 impressions from Tue 14:00", A),
     ("n", "job", "job", "the window is gone: drop them, or edit a sent bill?", "red"),
     ("m", "fin", "job", "re-run October, bit for bit"),
     ("r", "job", "fin", "the log keeps 3 days, and the result depended on arrival order", H),
     ("n", "fin", "fin", "a bill must be a pure function of a pinned input", "amber")])

seq("seq-checkpoint",
    [("co", "Checkpoint coordinator", "container"), ("src", "Source subtask", "component"),
     ("dd", "Dedup subtask", "component"), ("gcs", "Checkpoint store", "db")],
    [("m", "co", "src", "inject barrier 4,211"),
     ("n", "src", "src", "record offsets: p311 at 81,976", "blue"),
     ("m", "src", "dd", "barrier 4,211, behind the records before it", A),
     ("m", "dd", "gcs", "snapshot RocksDB: new files only"),
     ("r", "gcs", "co", "4,211 acknowledged by every subtask"),
     ("n", "co", "dd", "checkpoint 4,211 complete: state and offsets, one consistent cut", "green"),
     ("n", "dd", "dd", "crash at offset 81,990", "red"),
     ("m", "co", "dd", "restore state of 4,211; rewind p311 to 81,976"),
     ("n", "src", "dd", "81,976–81,990 replayed; the state counts each once", "green"),
     ("n", "dd", "gcs", "the store may receive a minute twice: it must replace, not add", "amber")],
    size=23, row=48)

seq("seq-batch-run",
    [("cl", "Hour closer", "component"), ("rd", "Reader", "component"), ("ops", "The same operators", "component"),
     ("wr", "Writer", "component"), ("bill", "Billing tables", "db")],
    [("n", "cl", "cl", "H + 48 h: hour 14:00 of 22 Nov closes", "blue"),
     ("m", "cl", "rd", "manifest: events S9,120, rate card v31, invalid list S77"),
     ("m", "rd", "ops", "every file of hour 14:00 in S9,120: a bounded input", A),
     ("n", "ops", "ops", "dedup over the whole hour: the first row per ID, by partition and offset", "blue"),
     ("n", "ops", "ops", "end of input: the watermark jumps to +∞; each window fires once", "green"),
     ("m", "ops", "wr", "hour totals, in integer micros"),
     ("m", "wr", "bill", "commit version 1 + manifest: one Iceberg snapshot", H),
     ("n", "wr", "bill", "re-run with the same manifest: the same rows, bit for bit", "green")],
    size=23, row=50, width=1560)

# ── challenge 2 · duplicates (the crux) ──
seq("seq-c2-case",
    [("sdk", "Ad SDK", "person"), ("col", "Collector", "container"), ("kf", "Partition 311", "queue"),
     ("cnt", "Counts", "db")],
    [("m", "sdk", "col", "10:00:00.000 batch B17, click e7f3…"),
     ("m", "col", "kf", "append at offset 81,220"),
     ("r", "kf", "col", "ack"),
     ("n", "col", "sdk", "the 202 is lost on the cell network", "amber"),
     ("m", "sdk", "col", "10:00:02.900 retry B17: the same IDs"),
     ("m", "col", "kf", "offset 81,977: a second copy", H),
     ("m", "sdk", "col", "10:00:04.900 and again"),
     ("m", "col", "kf", "offset 82,610: a third copy", H),
     ("n", "cnt", "cnt", "counted three times: on the dashboard and on the bill", "red")])

seq("seq-ru3-how",
    [("fl", "Flink subtask", "container"), ("rd", "Redis: dedup store", "db"), ("cnt", "Window counter", "component")],
    [("m", "fl", "rd", "SET e7f3 1 NX EX 600"),
     ("r", "rd", "fl", "OK: first time"),
     ("m", "fl", "cnt", "count it"),
     ("m", "fl", "rd", "SET e7f3 1 NX EX 600 (the retry)"),
     ("r", "rd", "fl", "nil: already seen"),
     ("n", "fl", "fl", "drop it", "green"),
     ("n", "rd", "rd", "30 M round trips a second; 0.72 TB of IDs in memory", "amber")])

seq("seq-ru3-breaks",
    [("kf", "Partition 311", "queue"), ("fl", "Flink subtask", "container"), ("rd", "Redis", "db"),
     ("co", "Checkpoint store", "db")],
    [("n", "co", "co", "the last checkpoint: offset 81,000", "blue"),
     ("m", "kf", "fl", "81,220: click e7f3", A),
     ("m", "fl", "rd", "SET e7f3 NX"),
     ("r", "rd", "fl", "OK"),
     ("n", "fl", "fl", "crash before the next checkpoint", "red"),
     ("m", "co", "fl", "restore: rewind to offset 81,000"),
     ("m", "kf", "fl", "81,220 again: click e7f3", A),
     ("m", "fl", "rd", "SET e7f3 NX"),
     ("r", "rd", "fl", "nil: seen, so drop it", H),
     ("n", "fl", "rd", "the only copy is never counted: lost, silently", "red")],
    size=23, row=48)

seq("seq-ru4-how",
    [("col", "Collector", "container"), ("br", "Broker: p311", "queue"), ("fl", "Flink job", "container")],
    [("m", "col", "br", "produce (pid 7, seq 41)"),
     ("n", "col", "br", "a network blip: the producer retries by itself", "amber"),
     ("m", "col", "br", "produce again (pid 7, seq 41)"),
     ("r", "br", "col", "seq 41 already appended: ack, no second copy", dict(colour=GREEN)),
     ("m", "fl", "br", "read, process, write: in one transaction with the offsets"),
     ("n", "fl", "fl", "committed on each checkpoint: output and offsets together", "green")])

seq("seq-ru4-breaks",
    [("sdk", "Ad SDK", "person"), ("c1", "Collector pod 1", "container"), ("c2", "Collector pod 2", "container"),
     ("br", "Broker: p311", "queue")],
    [("m", "sdk", "c1", "batch B17 over HTTPS"),
     ("m", "c1", "br", "produce (pid 7, seq 41)"),
     ("r", "br", "c1", "ack"),
     ("n", "sdk", "c1", "pod 1's 202 is lost on the network", "amber"),
     ("m", "sdk", "c2", "retry B17: a new HTTP request, routed to pod 2"),
     ("m", "c2", "br", "produce (pid 9, seq 3): a different producer", H),
     ("n", "br", "br", "a new pid: appended. Exactly-once saw two writes", "red"),
     ("n", "c2", "br", "duplicates are made before Kafka: 0.3 % of batches ≈ $375 M a month", "amber")])

seq("seq-retry",
    [("sdk", "Ad SDK", "person"), ("col", "Collector", "container"), ("kf", "Kafka partition 311", "queue"), ("fl", "Deduplicator", "container")],
    [("m", "sdk", "col", "batch B17 (click e7f3…)"),
     ("m", "col", "kf", "append: offset 81,220"),
     ("r", "kf", "col", "ack"),
     ("n", "col", "sdk", "202 lost on the cell network", "amber"),
     ("m", "sdk", "col", "retry B17: the same IDs"),
     ("m", "col", "kf", "append: offset 81,977 (same key, same partition)"),
     ("m", "kf", "fl", "both records", A),
     ("n", "fl", "fl", "e7f3 is in state since 81,220: drop the second", "green"),
     ("n", "fl", "fl", "billing run: the first row per event ID in hour 10:00", "green")])

seq("seq-replay",
    [("op", "On-call", "person"), ("fl", "Flink, new build", "container"), ("ch", "ClickHouse", "db"), ("job", "Billing job", "container"), ("bt", "Billing tables", "db")],
    [("m", "op", "fl", "redeploy; rewind offsets to 10:00"),
     ("m", "fl", "ch", "minutes 10:00 – 14:00 again, higher versions"),
     ("n", "ch", "ch", "same key, higher version: replaces, does not add", "green"),
     ("m", "op", "job", "re-run hour 10:00 with its manifest"),
     ("m", "job", "bt", "identical rows: the commit changes nothing", H)])

# ── challenge 3 · time ──
seq("seq-c3-case",
    [("ph", "Phone A", "person"), ("ph2", "Phone B", "person"), ("col", "Collector", "container"), ("w", "Windows", "container")],
    [("n", "ph", "ph", "Tue 21:10–23:40: 300 impressions with no signal, buffered", "blue"),
     ("n", "ph", "ph2", "Tue 23:59: the campaign's flight ends", "amber"),
     ("m", "ph", "col", "Wed 06:00:02: the 300 arrive"),
     ("n", "col", "col", "by arrival: billed Wednesday 06:00, after the flight", "red"),
     ("m", "ph2", "col", "an impression with client_ts = 2031-01-01"),
     ("m", "col", "w", "if trusted: the largest event time seen is 2031", A),
     ("n", "w", "w", "watermark = 2031 − 2 min: every real event is now late", "red")])

seq("seq-watermark",
    [("p1", "Partition 1", "queue"), ("p2", "Partition 2", "queue"), ("w", "Window: ad 77, 14:00", "container"), ("ch", "Live store", "db")],
    [("m", "p1", "w", "impression, event time 14:00:58", A),
     ("m", "p2", "w", "impression, event time 14:01:30", A),
     ("n", "w", "w", "watermark = min over partitions of (latest − 2 min) = 13:58:58", "blue"),
     ("m", "w", "ch", "early result: 1,212, version 1"),
     ("m", "p1", "w", "impression, event time 14:03:05", A),
     ("m", "p2", "w", "impression, event time 14:03:40", A),
     ("n", "w", "w", "watermark 14:01:05 passes 14:01: the minute is complete", "green"),
     ("m", "w", "ch", "on time: 1,318, version 2 replaces version 1", H),
     ("m", "p1", "w", "late: event time 14:00:40, within the hour", A),
     ("m", "w", "ch", "update: 1,319, version 3")], size=26, row=46, width=1760)

seq("seq-idle",
    [("p1", "Partition 17", "queue"), ("p2", "Partition 18: quiet", "queue"), ("w", "Window operator", "container")],
    [("m", "p1", "w", "event time 14:03:05", A),
     ("n", "p2", "p2", "no traffic since 14:00:40", "amber"),
     ("n", "w", "w", "watermark = min(14:01:05, 13:58:40) = 13:58:40: stuck", "red"),
     ("n", "p2", "w", "30 s idle: partition 18 is left out of the minimum", "green"),
     ("n", "w", "w", "watermark = 14:01:05: minute 14:00 fires", "green"),
     ("m", "p2", "w", "a new event: partition 18 rejoins the minimum", A)])

# ── challenge 4 · the hot ad ──
seq("seq-c4-case",
    [("kf", "1,024 partitions", "queue"), ("win", "Window subtask: ad 77", "container"), ("all", "Every other key", "container"),
     ("dash", "Dashboards", "person")],
    [("n", "win", "win", "20:14:00 the break: ad 77 from 3 k to 2 M impressions a second", "blue"),
     ("m", "kf", "win", "2 M updates a second, all to one subtask", A),
     ("n", "win", "win", "capacity ~300 k a second: its buffers fill in 5 s", "red"),
     ("m", "win", "kf", "backpressure: every source slows down", H),
     ("n", "all", "all", "every partition lags, not only ad 77's", "red"),
     ("n", "dash", "dash", "20:15:30 every dashboard 90 s stale; pacing flies blind", "red")])

# ── challenge 5 · corrections ──
seq("seq-c5-case",
    [("inv", "Invoicing", "ext"), ("bill", "Billing tables", "db"), ("fr", "Fraud system", "ext"), ("adv", "Advertiser A", "person")],
    [("m", "inv", "bill", "1 Nov: October's final hours"),
     ("r", "bill", "inv", "A: 155 M clicks, $77.5 M: invoiced"),
     ("m", "fr", "bill", "9 Nov: 3.1 M of A's clicks were botnet 17", A),
     ("n", "bill", "bill", "naive: the billed rows are updated in place", "red"),
     ("m", "adv", "inv", "15 Nov: I dispute this line"),
     ("n", "inv", "bill", "no stored version matches the invoice A holds", "red")])

seq("seq-correct",
    [("fr", "Fraud system", "ext"), ("iv", "Invalidations", "queue"), ("cl", "Hour closer", "container"), ("job", "Billing job", "container"), ("inv", "Invoicing", "ext")],
    [("m", "fr", "iv", "invalidate 3.1 M clicks: botnet 17, with their hours"),
     ("m", "iv", "cl", "hours from 4 Oct 13:00 marked dirty", A),
     ("m", "cl", "job", "re-run each dirty hour, new manifest"),
     ("n", "job", "job", "write version 2 of each hour; v1 stays", "green"),
     ("n", "job", "job", "version 2 − invoiced version 1 = −$1.55 M", "amber"),
     ("m", "job", "inv", "adjustment lines on the next invoice", H)])

# ── challenge 6 · observability ──
seq("seq-c6-case",
    [("ops", "Config push", "person"), ("dd", "Deduplicator", "container"), ("mon", "Lag, CPU, errors", "ext"),
     ("adv", "Advertiser", "person")],
    [("m", "ops", "dd", "Mon 09:00: dedup lifetime = 10 s (meant 10 min)"),
     ("n", "dd", "dd", "retries after 10 s now count twice on the live path", "red"),
     ("n", "mon", "mon", "lag, CPU and errors: all normal", "blue"),
     ("n", "dd", "mon", "Wed: Monday's final hours are right (the whole-hour dedup)", "green"),
     ("m", "adv", "ops", "Thu: your live clicks are 3 % above our logs", H)])


# ═════════ chapter 3.2 · the conceptual model (Chen): identity only ═════════
c = er.Chen(1600, 620, size=24)
c.entity("ck", 150, 320, "CLICK")
c.entity("im", 610, 320, "IMPRESSION", w=250)
c.entity("ad", 1060, 320, "AD")
c.entity("cp", 1470, 320, "CAMPAIGN", w=230)
c.rel("on", 380, 320, "ON")
c.rel("of", 840, 320, "OF")
c.rel("in", 1270, 320, "IN")
c.attr("cid", 150, 160, "event_id", of="ck", key=True)
c.attr("iid", 610, 160, "event_id", of="im", key=True)
c.attr("aid", 1060, 160, "ad_id", of="ad", key=True)
c.attr("pid", 1470, 160, "campaign_id", of="cp", key=True)
c.link("ck", "on", "N"); c.link("on", "im", "1")
c.link("im", "of", "N", total=True); c.link("of", "ad", "1")
c.link("ad", "in", "N", total=True); c.link("in", "cp", "1")
c.note(150, 480, 1100, "Many clicks may arrive ON one impression; it bills at most ONE: that cardinality is count-once")
c.legend(1330, 470, size=18, rows=["rect", "dia", "key", "dbl"])
c.save(OUT / "erd-concept.svg", order=["im", "ck", "on", "ad", "of", "cp", "in"])


# ═════════ chapter 3.3 and the challenges: ONE physical model, built column group by column group ═════════
STAGES = ("3a", "3b", "C1", "C2", "C3", "C4", "C5")
e = er.ERD(1700, 780, size=22, stages=STAGES)
e.entity("ev", 10, 24, 390, "events  (Iceberg)", [
    ("event_id", "uuid", "PK"), ("type", "enum", ""), ("impression_id", "uuid", "IX"),
    ("ad_id", "bigint", ""), ("device_hash", "bytes", ""),
    ("client_ts", "ts", ""), ("server_ts", "ts", ""),
    ("event_time", "ts", "", "C3"), ("clamped", "bool", "", "C3")],
    kind="focus", caption="partitioned by event hour")
e.entity("lm", 432, 24, 395, "live_minute", [
    ("campaign_id", "bigint", "PK"), ("ad_id", "bigint", "PK"), ("minute", "ts", "PK"),
    ("shard", "uint8", "PK", "C4"), ("impressions", "uint64", ""), ("clicks", "uint64", ""),
    ("version", "uint64", "", "C2")], kind="redis", since="C1", caption="ClickHouse; replaced by version")
e.entity("bh", 859, 24, 395, "billing_hour  (Iceberg)", [
    ("campaign_id", "bigint", "PK"), ("ad_id", "bigint", "PK"), ("hour", "ts", "PK"), ("version", "int", "PK"),
    ("impressions", "bigint", ""), ("clicks", "bigint", ""), ("cost_micros", "bigint", ""),
    ("manifest_id", "uuid", "FK")], since="3b", caption="a correction is a new version")
e.entity("mf", 1286, 24, 404, "manifest", [
    ("manifest_id", "uuid", "PK"), ("events_snapshot", "bigint", ""), ("rate_card_v", "int", ""),
    ("image_digest", "text", ""), ("invalid_snapshot", "bigint", "", "C5")], kind="ext", since="3b",
    caption="what one billing run read")
e.entity("iv", 10, e.below("ev", gap=44), 390, "invalidation", [
    ("event_id", "uuid", "PK"), ("hour", "ts", "IX"), ("reason", "text", ""), ("rule_version", "int", "")],
    since="C5", caption="append-only")
e.entity("aj", 859, e.below("bh", gap=44), 395, "adjustment", [
    ("campaign_id", "bigint", "PK"), ("hour", "ts", "PK"), ("to_version", "int", "PK"), ("delta_micros", "bigint", "")],
    since="C5", caption="what invoicing applies")
e.rel("bh", "mf", "N", "1", src="r:@manifest_id", dst="l:@manifest_id", via="elbow", since="3b")
e.rel("iv", "ev", "N", "1", src="t:0.5", dst="b:0.5", since="C5")
e.rel("aj", "bh", "N", "1", src="t:0.5", dst="b:0.5", since="C5")
e.legend()
e.save(OUT / "erd-3a.svg", upto="3a",
       order=[("ev", "ev.event_id", "ev.type", "ev.impression_id"), ("ev.ad_id", "ev.device_hash"), ("ev.client_ts", "ev.server_ts")])
e.save(OUT / "erd-3b.svg", upto="3b", reveal="new",
       order=[("bh", "bh.campaign_id", "bh.ad_id", "bh.hour"), "bh.version", ("bh.impressions", "bh.clicks", "bh.cost_micros"),
              ("bh.manifest_id", "mf")])
e.save(OUT / "erd-c1.svg", upto="C1", reveal="new", order=["lm"])
e.save(OUT / "erd-c2.svg", upto="C2", reveal="new", order=["lm.version"])
e.save(OUT / "erd-c3.svg", upto="C3", reveal="new", order=[("ev.event_time", "ev.clamped")])
e.save(OUT / "erd-c4.svg", upto="C4", reveal="new", order=["lm.shard"])
e.save(OUT / "erd-c5.svg", upto="C5", reveal="new", order=["iv", "aj", "mf.invalid_snapshot"])
e.save(OUT / "erd-physical.svg", reveal="none")                 # the recap: the whole model, once


# ═════════ the lifecycle of one billing hour: chapter 3 from the FRs; challenge 5 adds dirty and the re-run ═════════
m = States(1640, 420, box=(380, 150), size=30)
m.state("open", 60, 60, "Open", "provisional")
m.start("open")
m.state("v1", 630, 60, "Final v1", "invoiced", kind="final")
m.go("open", "v1", "at the cutoff")
m.state("vn", 1200, 60, "Final v n + 1", "an adjustment", kind="final")
m.go("v1", "vn", "a correction")
m.save(OUT / "state-hour-v1.svg")

m = States(1640, 600, box=(340, 150), size=32)
m.state("open", 70, 70, "Open", "provisional")
m.start("open")
m.state("v1", 650, 70, "Final v1", "invoiced", kind="final")
m.go("open", "v1", "at H + 48 h")
m.state("dirty", 1230, 70, "Dirty", "re-run pending", kind="warn")
m.go("v1", "dirty", "fraud flags")
m.state("vn", 940, 410, "Final v+1", "adjustment sent", kind="final")
m.go("dirty", "vn", "re-run")
m.go("vn", "dirty", "flags again", bend=150)
m.save(OUT / "state-hour.svg")


# ═════════ figures: one <g data-k> per reveal unit ═════════
def figure(name, w, h, units, extra=""):
    """units: [(key, svg)]: one <g data-k> per reveal unit, revealed in order (steps.json), then the always-on extra."""
    body = extra + "".join(f'<g data-k="{k}">{x}</g>' for k, x in units)
    (OUT / f"{name}.svg").write_text(svgdoc(w, h, body))
    (OUT / f"{name}.steps.json").write_text(json.dumps([[k] for k, _ in units]))


ARROW = (f'<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto">'
         f'<path d="M0,1 L10,5 L0,9 z" fill="{GREY}"/></marker></defs>')


def arrow(x1, y1, x2, y2, col=GREY, sw=3, dash=False):
    d = ' stroke-dasharray="9 7"' if dash else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="{sw}"{d} marker-end="url(#ar)"/>'


def box(x, y, w, h, title, lines=(), fill=LBLUE, stroke=BLUE, size=24, sub=21, tcol=INK):
    out = [R(x, y, w, h, fill, stroke, rx=12), T(x + w / 2, y + 38, title, size, tcol, 800, "middle")]
    for i, l in enumerate(lines):
        out.append(T(x + w / 2, y + 38 + 32 * (i + 1), l, sub, INK, 500, "middle"))
    return "".join(out)


def pill(x, y, text, fill=LRED, stroke=RED, col=DRED, size=22):
    w = len(text) * size * 0.56 + 40
    return R(x, y, w, 44, fill, stroke, rx=22) + T(x + w / 2, y + 30, text, size, col, 800, "middle")


def tension():
    """One hour's number, three times: fast and provisional, exact and final, corrected."""
    p = [T(40, 50, "One hour's number, three times: each later one is slower, more exact, and the one that counts", 28, INK, 800)]
    stages = [("+10 s", "Live", "1,319,402", "provisional: duplicates within 10 min removed; late events still coming", BLUE, LBLUE),
              ("+48 h", "Final, version 1", "1,318,977", "exact: every duplicate removed, late events in; invoiced", GREEN, LGREEN),
              ("+9 days", "Version 2", "1,291,045", "fraud invalidated 2 %: an adjustment line, never an edit", AMBER, LAMBER)]
    for i, (t, name, n, note, col, fill) in enumerate(stages):
        x = 60 + i * 510
        p += [R(x, 110, 470, 250, fill, col, rx=14), T(x + 24, 160, t, 30, col, 800), T(x + 24, 205, name, 26, INK, 800),
              T(x + 24, 258, n, 34, INK, 800)]
        words, line, ys = note.split(), "", 300
        for w_ in words:
            if len(line) + len(w_) > 36: p.append(T(x + 24, ys, line, 21, INK, 500)); line, ys = w_, ys + 28
            else: line = (line + " " + w_).strip()
        p.append(T(x + 24, ys, line, 21, INK, 500))
        if i < 2: p.append(arrow(x + 480, 235, x + 502, 235))
    p.insert(0, ARROW)
    p += [L(60, 420, 1540, 420, BLUE, 4), T(60, 462, "← faster, cheaper, provisional", 24, BLUE, 800),
          T(1540, 462, "exact, auditable, billed →", 24, GREEN, 800, "end")]
    (OUT / "tension.svg").write_text(svgdoc(1600, 490, "".join(p)))


# ── primer A · stream and batch, Lambda and Kappa ──
def pr_batch_stream():
    files = "".join(R(70 + i * 34, 100 + (i % 2) * 8, 28, 40, LGREY, GREY, rx=4) for i in range(6))
    batch = (T(40, 60, "Batch job: a bounded input", 28, DBLUE, 800) + files +
             T(70, 180, "hour 14:00: every file", 21, GREY, 600) + arrow(300, 120, 400, 120) +
             box(410, 70, 330, 110, "the job runs once", ["reads everything, then ends"], fill=LBLUE) +
             arrow(750, 120, 850, 120) +
             box(860, 70, 420, 110, "one answer: 1,318,977", ["complete; a re-run gives the same"], fill=LGREEN, stroke=GREEN) +
             T(1310, 115, "hours late,", 22, INK, 600) + T(1310, 145, "exact", 22, DGREEN, 800))
    dots = "".join(f'<circle cx="{80 + i * 34}" cy="340" r="9" fill="{BLUE}"/>' for i in range(6))
    stream = (T(40, 270, "Stream job: an unbounded input", 28, DBLUE, 800) + dots +
              T(70, 390, "events, forever", 21, GREY, 600) + arrow(300, 340, 400, 340) +
              box(410, 290, 330, 110, "the job never ends", ["keeps state between events"], fill=LBLUE) +
              arrow(750, 340, 850, 340) +
              box(860, 290, 420, 110, "1,212 → 1,318 → 1,319", ["an answer that keeps changing"], fill=LAMBER, stroke=AMBER) +
              T(1310, 335, "seconds,", 22, INK, 600) + T(1310, 365, "provisional", 22, DAMBER, 800))
    note = (T(40, 470, "Same counting rules, two ways to run them. Flink can run one job either way: streaming, or in", 24, INK, 700) +
            T(40, 506, "batch mode over a bounded input. Chapter four uses both.", 24, INK, 700))
    figure("pr-batch-stream", 1600, 540, [("batch", batch), ("stream", stream), ("note", note)], ARROW)


def pr_lambda():
    log = box(40, 230, 250, 130, "Immutable log", ["every event, kept"], fill=LGREY, stroke=GREY)
    bat = (arrow(295, 270, 420, 160) + box(430, 90, 400, 130, "Batch layer: code B", ["recompute everything, hours"]) +
           arrow(840, 155, 930, 155) + box(940, 100, 300, 110, "batch view", ["exact, old"], fill=LGREEN, stroke=GREEN))
    spd = (arrow(295, 320, 420, 430) + box(430, 370, 400, 130, "Speed layer: code A", ["incremental, seconds"]) +
           arrow(840, 435, 930, 435) + box(940, 380, 300, 110, "realtime view", ["fresh, approximate"], fill=LAMBER, stroke=AMBER))
    mrg = (arrow(1245, 155, 1330, 255) + arrow(1245, 435, 1330, 335) +
           box(1340, 230, 240, 130, "query", ["batch + realtime"], fill=LBLUE))
    bad = pill(430, 540, "Two codebases for the same rules")
    src = T(1560, 590, "Lambda: Nathan Marz, 2011", 20, GREY, 600, "end")
    figure("pr-lambda", 1600, 610, [("log", log), ("batch", bat), ("speed", spd), ("merge", mrg), ("bad", bad + src)], ARROW)


def pr_kappa():
    log = box(40, 200, 280, 140, "Log, long retention", ["the only source"], fill=LGREY, stroke=GREY)
    v1 = (arrow(325, 245, 450, 160) + box(460, 100, 340, 110, "stream job v1", ["one codebase"]) +
          arrow(810, 155, 900, 155) + box(910, 100, 300, 110, "table v1", ["readers use it"], fill=LGREEN, stroke=GREEN) +
          box(1300, 100, 260, 110, "readers", [], fill=LBLUE))
    v1 += arrow(1295, 155, 1215, 155)
    v2 = (arrow(325, 295, 450, 380) + box(460, 330, 340, 110, "stream job v2", ["replays from offset 0"], fill=LAMBER, stroke=AMBER) +
          arrow(810, 385, 900, 385) + box(910, 330, 300, 110, "table v2", ["catching up"], fill=LAMBER, stroke=AMBER))
    sw = (f'<path d="M1430,215 C1430,300 1300,385 1215,385" fill="none" stroke="{GREEN}" stroke-width="3" '
          f'stroke-dasharray="9 7" marker-end="url(#ar)"/>' + T(1585, 330, "switch readers,", 22, DGREEN, 700, "end") +
          T(1585, 360, "drop v1", 22, DGREEN, 700, "end"))
    bad = pill(460, 490, "One codebase; history only as long as the log") + T(1560, 590, "Kappa: Jay Kreps, 2014", 20, GREY, 600, "end")
    figure("pr-kappa", 1600, 610, [("log", log), ("v1", v1), ("v2", v2), ("switch", sw), ("bad", bad)], ARROW)


# ── primer B · three clocks and a watermark ──
def pr_clocks():
    base = L(80, 300, 1540, 300, GREY, 3)
    def mark(x, title, sub, col, name, above=True):
        y = 300
        ty = 150 if above else 380
        return (f'<circle cx="{x}" cy="{y}" r="11" fill="{col}"/>' + L(x, y - 12 if above else y + 12, x, ty + (40 if above else -30), col, 2) +
                T(x, ty, title, 24, col, 800, "middle") + T(x, ty + 30 if not above else ty - 34, sub, 21, INK, 600, "middle") +
                T(x, ty + 62 if not above else ty + 30, name, 21, GREY, 700, "middle"))
    happened = mark(180, "Tue 21:10:07", "it happened, on the phone", BLUE, "client clock: event time")
    offline = (R(300, 282, 520, 36, LAMBER, AMBER, rx=8) + T(560, 307, "offline: buffered for nine hours", 21, DAMBER, 700, "middle"))
    received = mark(960, "Wed 06:00:02", "the collector receives it", GREEN, "our clock: server time", above=False)
    processed = mark(1180, "Wed 06:00:03", "Flink processes it", GREY, "processing time")
    replay = mark(1440, "Thu 11:00", "processed again, in a replay", RED, "processing time, again", above=False)
    note = T(80, 560, "Only event time says which hour to bill. Only server time is a clock we control.", 24, INK, 800)
    figure("pr-clocks", 1600, 590, [("happened", happened + base), ("offline", offline), ("received", received),
                                    ("processed", processed), ("replay", replay), ("note", note)])


def pr_skew():
    ox, oy, sx, sy = 170, 560, 166, 76
    P = lambda pt, et: (ox + pt * sx, oy - et * sy)
    axes = (L(ox, oy, ox + 1010, oy, INK, 2.4) + L(ox, oy, ox, oy - 470, INK, 2.4) +
            T(ox + 505, oy + 50, "processing time: when the job sees it (14:00 → 14:06)", 22, INK, 700, "middle") +
            T(ox + 14, oy - 482, "↑ event time: when it happened", 22, INK, 700) +
            f'<line x1="{ox}" y1="{oy}" x2="{ox + 6 * sx}" y2="{oy - 6 * sy}" stroke="{GREY}" stroke-width="2" stroke-dasharray="6 6"/>' +
            T(ox + 5.1 * sx, oy - 6.0 * sy, "ideal: no delay", 21, GREY, 700, "end"))
    pts = [(0.3, 0.2), (0.8, 0.6), (1.2, 0.9), (1.6, 1.5), (2.1, 1.8), (2.6, 2.4), (3.0, 2.7), (3.5, 3.3), (4.1, 3.8),
           (4.6, 4.4), (5.2, 4.9)]
    dots = "".join(f'<circle cx="{P(a, b)[0]:.0f}" cy="{P(a, b)[1]:.0f}" r="9" fill="{BLUE}"/>' for a, b in pts)
    dots += T(ox + 20, oy - 420, "events arrive a little after they happen", 21, DBLUE, 700)
    lx, ly = P(5.7, 0.5)
    late = (f'<circle cx="{lx:.0f}" cy="{ly:.0f}" r="11" fill="{RED}"/>' +
            T(lx - 20, ly + 18, "the offline phone: happened 14:00:30, seen 14:05:40", 21, DRED, 700, "end"))
    x1, y1 = P(2.3, 0); x2, y2 = P(6.0, 3.7)
    wm = (f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{AMBER}" stroke-width="5"/>' +
          T(x2 - 20, y2 - 18, "watermark", 22, DAMBER, 800, "end"))
    side = (R(1230, 90, 350, 330, LAMBER, AMBER, rx=12) + T(1250, 130, "Watermark W:", 23, DAMBER, 800) +
            T(1250, 166, "“nothing older than W", 21, INK, 600) + T(1250, 194, "is still coming”", 21, INK, 600) +
            T(1250, 240, "W = latest event time", 21, INK, 600) + T(1250, 268, "seen − 2 min", 21, INK, 600) +
            T(1250, 314, "a heuristic, not a fact:", 21, DRED, 700) + T(1250, 342, "a point under the line", 21, INK, 600) +
            T(1250, 370, "is a late event", 21, INK, 600))
    figure("pr-skew", 1600, 640, [("axes", axes), ("dots", dots), ("wm", wm + side), ("late", late)])


def pr_window():
    y = 300
    axis = (L(60, y, 1540, y, GREY, 3) + T(60, y + 44, "14:00", 21, GREY, 700) + T(560, y + 44, "14:01", 21, GREY, 700, "middle") +
            T(820, y + 44, "14:03", 21, GREY, 700, "middle") + T(1180, y + 44, "15:03", 21, GREY, 700, "middle") +
            T(1540, y + 44, "Wednesday", 21, GREY, 700, "end"))
    win = R(60, 120, 500, 60, LBLUE, BLUE, rx=8) + T(310, 160, "window: ad 77, 14:00 – 14:01", 22, DBLUE, 800, "middle")
    early = "".join(L(x, y - 34, x, y, BLUE, 4) for x in range(110, 800, 70)) + T(110, 245, "early, every 2 s: provisional", 22, DBLUE, 800)
    ontime = (L(820, y - 70, 820, y, GREEN, 6) + T(820, y - 80, "on time: the watermark passed 14:01", 22, DGREEN, 800, "middle"))
    late = (L(960, y - 34, 960, y, AMBER, 5) + L(1090, y - 34, 1090, y, AMBER, 5) +
            T(1025, y + 90, "late: within 1 h of allowed lateness", 22, DAMBER, 800, "middle") +
            T(1025, y + 120, "each one updates the minute", 21, INK, 600, "middle"))
    after = (R(1200, y - 24, 340, 48, LRED, RED, rx=8) + T(1370, y + 8, "after 15:03: not live", 21, DRED, 800, "middle") +
             T(1370, y + 90, "the bill still gets it:", 21, INK, 600, "middle") + T(1370, y + 120, "48 h later", 21, INK, 600, "middle"))
    figure("pr-window", 1600, 460, [("axis", axis + win), ("early", early), ("ontime", ontime), ("late", late), ("after", after)])


# ── V1 one level down · the event log ──
def log_partitions():
    key = (box(30, 60, 400, 110, "event_id 0190f3c2-…", ["minted on the phone"], fill=LGREY, stroke=GREY, size=23) +
           arrow(435, 115, 520, 115) + box(530, 60, 300, 110, "murmur2 hash", ["mod 1,024 = 311"], fill=LBLUE))
    cells = []
    for i, lab in enumerate(["P0", "P1", "P2", "…", "P310", "P311", "P312", "…", "P1022", "P1023"]):
        x = 30 + i * 150
        hot = lab == "P311"
        cells.append(R(x, 230, 130, 70, LAMBER if hot else LBLUE, AMBER if hot else BLUE, rx=8) +
                     T(x + 65, 274, lab, 23, DAMBER if hot else DBLUE, 800, "middle"))
    parts = "".join(cells) + arrow(680, 175, 790, 225) + T(30, 335, "1,024 partitions; ~30 k events a second each at the peak", 22, INK, 700)
    reps = ""
    for i, (z, b, role) in enumerate([("zone a", "broker 17", "leader"), ("zone b", "broker 42", "follower"), ("zone c", "broker 66", "follower")]):
        x = 300 + i * 380
        reps += box(x, 390, 330, 110, f"P311 · {z}", [f"{b}: {role}"], fill=LGREEN if role == "leader" else LGREY,
                    stroke=GREEN if role == "leader" else GREY, size=23)
    reps += arrow(860, 305, 470, 385) + arrow(860, 305, 860, 385) + arrow(860, 305, 1250, 385)
    cons = T(30, 560, "512 Flink source subtasks read exactly two partitions each; 3,072 replicas on ~80 brokers ≈ 38 each", 23, DBLUE, 800)
    figure("log-partitions", 1600, 590, [("key", key), ("parts", parts), ("reps", reps), ("cons", cons)], ARROW)


def iceberg_layers():
    cat = box(40, 40, 360, 110, "Catalog", ["events → metadata v813"], fill=LGREY, stroke=GREY)
    meta = arrow(405, 95, 480, 95) + box(490, 40, 420, 110, "metadata v813", ["schema, partition spec, snapshots"])
    ml = arrow(700, 155, 700, 200) + box(490, 205, 420, 110, "snapshot S813", ["its list of manifests"])
    mans = (arrow(700, 320, 440, 365) + arrow(700, 320, 960, 365) +
            box(240, 370, 400, 110, "manifest A", ["files of hour 14:00, stats"]) +
            box(760, 370, 400, 110, "manifest B", ["files of hour 15:00, stats"]))
    files = "".join(R(260 + i * 60, 520, 48, 60, LGREEN, GREEN, rx=4) for i in range(6))
    files += "".join(R(780 + i * 60, 520, 48, 60, LGREEN, GREEN, rx=4) for i in range(6))
    files += T(1180, 560, "Parquet files, never changed", 22, DGREEN, 800)
    note = (R(1000, 40, 580, 270, LAMBER, AMBER, rx=12) + T(1020, 80, "A commit:", 23, DAMBER, 800) +
            T(1020, 116, "writes new files and new metadata,", 21, INK, 600) + T(1020, 144, "then swaps one pointer, atomically.", 21, INK, 600) +
            T(1020, 190, "A reader that pinned S812", 21, INK, 600) + T(1020, 218, "keeps reading exactly S812.", 21, INK, 600) +
            T(1020, 264, "Replace an hour = one commit.", 21, DAMBER, 800))
    figure("iceberg-layers", 1600, 610, [("cat", cat), ("meta", meta), ("ml", ml), ("mans", mans), ("files", files), ("note", note)], ARROW)


# ── challenge 1 · the live aggregator as a parallel dataflow ──
def flink_jobgraph():
    def op(x, title, sub, par, fill=LBLUE, stroke=BLUE):
        return (R(x, 150, 250, 170, fill, stroke, rx=12) + T(x + 125, 195, title, 23, INK, 800, "middle") +
                T(x + 125, 232, sub, 20, INK, 500, "middle") + T(x + 125, 300, par, 22, DBLUE, 800, "middle"))
    def shuffle(x, label):
        lines = "".join(f'<line x1="{x}" y1="{170 + i * 40}" x2="{x + 90}" y2="{290 - i * 40}" stroke="{AMBER}" stroke-width="2.5" '
                        f'stroke-dasharray="7 5"/>' for i in range(4))
        return lines + T(x + 45, 120, label, 20, DAMBER, 800, "middle") + T(x + 45, 350, "network", 19, DAMBER, 700, "middle")
    src = (op(20, "Kafka source", "2 partitions each", "× 512") +
           R(20, 330, 250, 70, LGREY, GREY, rx=10) + T(145, 360, "+ time and watermarks", 19, INK, 700, "middle") +
           T(145, 388, "chained: same thread", 19, GREY, 600, "middle"))
    sh1 = shuffle(285, "keyBy(event_id)")
    dd = (op(390, "Dedup", "RocksDB, TTL 10 min", "× 512") +
          R(390, 330, 250, 70, LGREY, GREY, rx=10) + T(515, 360, "+ combiner, 1 s sums", 19, INK, 700, "middle") +
          T(515, 388, "chained: same thread", 19, GREY, 600, "middle"))
    sh2 = shuffle(655, "keyBy(ad, minute)")
    win = op(760, "Window counter", "early 2 s, final on W", "× 512")
    snk = arrow(1015, 235, 1090, 235) + op(1100, "Store sink", "versioned rows", "× 64", fill=LGREEN, stroke=GREEN)
    snk += arrow(1355, 235, 1420, 235) + box(1425, 180, 160, 110, "ClickHouse", [], fill=LGREY, stroke=GREY, size=22)
    leg = T(20, 470, "Two network shuffles, by key hash: all copies of one ID meet one dedup subtask; all partial sums of one", 22, INK, 700)
    leg += T(20, 504, "ad-minute meet one window subtask. Everything else is chained in one thread, with no network hop.", 22, INK, 700)
    figure("flink-jobgraph", 1600, 530, [("src", src), ("sh1", sh1), ("dd", dd), ("sh2", sh2), ("win", win), ("snk", snk),
                                         ("leg", leg)], ARROW)


# ── challenge 3 · the clamp rule and the three lateness horizons ──
def clamp():
    y = 330
    axis = L(40, y, 1560, y, GREY, 3) + T(1560, y + 40, "server time →", 21, GREY, 700, "end")
    band = (R(160, y - 40, 1010, 80, LGREEN, GREEN, rx=8) + T(665, y + 8, "client time accepted as the event time", 22, DGREEN, 800, "middle") +
            T(160, y + 74, "server − 72 h", 21, DGREEN, 700, "middle") + T(1170, y + 74, "server + 5 min", 21, DGREEN, 700, "middle") +
            L(1130, y - 90, 1130, y + 40, INK, 3) + T(1130, y - 100, "server_ts: Wed 06:00:02", 22, INK, 800, "middle"))
    a = (f'<circle cx="760" cy="{y - 130}" r="12" fill="{BLUE}"/>' + L(760, y - 118, 760, y - 40, BLUE, 2) +
         T(760, y - 150, "A: Tue 21:10 → event time = client time", 22, DBLUE, 800, "middle"))
    b = (f'<circle cx="1480" cy="{y - 130}" r="12" fill="{RED}"/>' + T(1500, y - 160, "B: 2031-01-01 →", 22, DRED, 800, "end") +
         T(1500, y - 190, "server time, clamped", 22, DRED, 800, "end") + arrow(1480, y - 118, 1150, y - 46, RED))
    c = (f'<circle cx="80" cy="{y - 130}" r="12" fill="{RED}"/>' + T(60, y - 190, "C: 5 days old →", 22, DRED, 800) +
         T(60, y - 160, "server time, clamped", 22, DRED, 800) + arrow(80, y - 118, 1110, y - 46, RED, dash=True))
    note = (T(40, 510, "Why 72 h back: the SDK keeps an offline buffer for 3 days. Why only 5 min ahead: the future is the dangerous", 22, INK, 700) +
            T(40, 544, "side. One clock in 2031 would drag the watermark to 2031 and make every real event late.", 22, INK, 700))
    figure("clamp", 1600, 570, [("band", axis + band), ("a", a), ("b", b), ("c", c), ("note", note)], ARROW)


def horizons():
    y = 260
    axis = L(40, y, 1560, y, GREY, 3) + T(40, y + 44, "end of minute / hour H", 21, GREY, 700)
    def h(x, top, sub, sub2, col, dark):
        return (L(x, y - 60, x, y + 10, col, 6) + T(x, y - 120, top, 24, dark, 800, "middle") + T(x, y - 88, sub, 21, INK, 600, "middle") +
                T(x, y + 80, sub2, 21, GREY, 700, "middle"))
    w = h(330, "+ 2 min", "the watermark bound", "on-time result, live", BLUE, DBLUE)
    lt = h(720, "+ 1 h", "allowed lateness", "late updates stop, live", AMBER, DAMBER)
    cut = h(1110, "+ 48 h", "the bill's cutoff", "hour H final: version 1", GREEN, DGREEN)
    aft = (R(1250, y - 30, 310, 60, LRED, RED, rx=8) + T(1405, y + 8, "later: version n + 1", 22, DRED, 800, "middle") +
           T(1405, y + 80, "and an adjustment (challenge 5)", 21, GREY, 700, "middle"))
    figure("horizons", 1600, 380, [("axis", axis + w), ("late", lt), ("cut", cut), ("after", aft)])


tension()
pr_batch_stream(); pr_lambda(); pr_kappa()
pr_clocks(); pr_skew(); pr_window()
log_partitions(); iceberg_layers(); flink_jobgraph()
clamp(); horizons()
budget_bar(OUT / "budget.svg", [("SDK, collector, log", 1.5, "client"), ("combiner", 1.0, "service"),
                                ("early firing", 2.0, "service"), ("store insert", 1.0, "data"), ("query", 1.0, "cache")],
           total=10, unit="s", title="From an impression to the dashboard, worst case (initial target p99 10 s)")
print(sorted(p.name for p in OUT.glob("*.svg")))
