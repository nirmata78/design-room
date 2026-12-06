from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope: every major number as a causal chain ─────────────────────────
chapter(2, "Estimates", 1, "Seven numbers, each one ending in a decision", [
 "C: Numbers next. For each one I'll say what it's compared with, what the obvious design is, how that design breaks at this number, and what it forces. Seven numbers, all from the scale line, all illustrative, not any company's real figures."])

estimate("Estimates · 1 of 7 · what fits on a device", "The biggest workspace is 5 GB; a member's working set is 40 MB",
  "5 M objects × 1 KB = <b>5 GB</b>; at 10 Mbit/s ≈ <b>67 min</b>. A member: 20 projects × 2,000 = 40 k × 1 KB = <b>40 MB</b> ≈ 32 s",
  "A phone app's local store: about <b>200 MB</b> is a comfortable budget <i>(illustrative)</i>",
  "Sync the whole workspace: <b>25 ×</b> the budget, and an hour before the first screen",
  "<b>Partial sync by declarative projections</b>: the device holds what its member opens; search runs on the server",
  ["V1", "ch5"], [
 "C: The first number decides what a client even is.", P,
 "C: The largest workspace: five million objects at about a kilobyte each, five gigabytes. On a ten-megabit mobile link, sixty-seven minutes to download. A member's working set is about twenty projects of two thousand tasks: forty thousand objects, forty megabytes, about half a minute the first time.", P,
 "C: What do I compare it with? A phone app's local store is comfortable at around two hundred megabytes. That's illustrative; the order of magnitude is what matters.", P,
 "C: So the naive design, sync the whole workspace to every device, is twenty-five times the budget, and an hour before the first screen.", P,
 "C: That forces partial sync. The client asks for declarative projections, the board of project five, my tasks, and holds what its member opens. Anything beyond that, like full-text search, runs on the server.", P,
 "C: You'll see it in V1, and in chapter five as the crossover for the simple version."],
 ref="E-store")

estimate("Estimates · 2 of 7 · fan-out", "50 k writes a second become 400 k deliveries",
  "50 k writes/s × ~<b>8</b> open sessions per changed object = <b>400 k deltas/s</b>",
  "One PostgreSQL shard: about <b>10 k</b> projection queries a second <i>(illustrative)</i>",
  "Re-run each affected subscription's query: <b>400 k queries/s</b>; one automation in a hot workspace: 10,000 × 5,000 = <b>50 M</b> on one shard",
  "<b>Invalidate by key</b>: the change's own after-image is the data; diff in memory, no query per delivery",
  ["C2"], [
 "C: Second, fan-out.", P,
 "C: Fifty thousand writes a second at peak, and each changed object is open on about eight sessions: the people looking at that project. Four hundred thousand deliveries a second.", P,
 "C: The threshold: a PostgreSQL shard runs roughly ten thousand projection queries a second, illustrative.", P,
 "C: The naive design re-runs each affected subscription's query when something changes. Four hundred thousand queries a second. And one automation that edits ten thousand tasks in a workspace where five thousand people are online is fifty million queries, on the one shard that holds that workspace.", P,
 "C: So the change itself must be the data. The change feed carries the row's after-image; a server matches it to sessions by key and diffs in memory, with no query per delivery.", P,
 "C: That's challenge two."],
 ref="E-fanout")

estimate("Estimates · 3 of 7 · what crosses the wire", "A board is 2 MB; the change is 100 bytes",
  "A board: 2,000 tasks × 1 KB = <b>2 MB</b>; a status patch ≈ <b>100 B</b>, 20,000 × smaller. Fingerprints: 2 M sessions × 5 k objects × 16 B = <b>160 GB</b> = 40 × 4 GB",
  "A phone at 10 Mbit/s: 2 MB is <b>1.6 s</b> per change, three times the whole 500 ms budget",
  "Resend the query result: 400 k × 2 MB = <b>800 GB/s</b>, and 1.6 s on every phone for every change",
  "Per-session <b>fingerprints</b> (object → version) on the server; send only <b>changed fields</b>, and objects that <b>enter or leave</b>",
  ["V1", "C4"], [
 "C: Third: what actually crosses the wire.", P,
 "C: A project board is two thousand tasks, two megabytes. A status change is about a hundred bytes: twenty thousand times smaller. To send only the change, the server must know what each session already has: an object ID and a version, sixteen bytes. Two million sessions holding five thousand live objects each is a hundred and sixty gigabytes, four gigabytes on each of forty servers.", P,
 "C: The threshold is a phone: two megabytes on ten megabits is a second and a half, three times the whole half-second budget.", P,
 "C: The naive design resends the query's result on every change. Eight hundred gigabytes a second across the fleet, and a second and a half on every phone.", P,
 "C: So the server keeps fingerprints per session, and sends only changed fields, plus objects that enter or leave the view.", P,
 "C: V1 does this from the start. Challenge four asks where those fingerprints live when a server restarts."],
 ref="E-delta")

estimate("Estimates · 4 of 7 · revocation", "One project made private: 4,950 messages, not 10 million",
  "p7 made private, 5,000 sessions open, <b>4,950</b> lose it × ~2,000 tasks each = <b>9.9 M</b> per-object tombstones ≈ 400 MB. Resync instead: 4,950 × 40 MB ≈ <b>200 GB</b>",
  pid("S1") + ": gone from the device within <b>1 s</b> online",
  "A tombstone per object, or a full resync of every affected session: 400 MB or 200 GB, for one admin's click",
  "<b>One tombstone per lost scope</b> per session, on a <b>priority lane</b>; reach re-checked for each held object",
  ["R2", "C1", "C2"], [
 "C: Fourth, the number behind the crux.", P,
 "C: An admin makes project seven private while five thousand people have it open. Four thousand nine hundred and fifty of them lose access, and each holds about two thousand of its tasks. One tombstone per object is nine point nine million messages, about four hundred megabytes. Resyncing those sessions instead is four thousand nine hundred and fifty times forty megabytes: two hundred gigabytes.", P,
 f"C: The threshold is the property, {ps('S1')}: gone within one second.", P,
 "C: So the naive answers, a tombstone per object or a full resync, cost four hundred megabytes or two hundred gigabytes for one click.", P,
 "C: That forces one tombstone per lost scope, per session: evict project seven. Sent on a lane that overtakes data. And the server re-checks reach for each held object, because a task can still be visible through another project.", P,
 "C: It's the number that breaks runner-up R2, it's challenge one's fix, and it comes back in challenge two."],
 ref="E-revoke")

estimate("Estimates · 5 of 7 · sockets and restarts", "40 servers; one naive restart reads 250 M rows",
  "2 M sessions ÷ ~50 k per server = <b>40</b>. Restart one that also loads data: 50 k sessions × 5 k rows = <b>250 M rows</b> in ~30 s ≈ <b>8 M rows/s</b>",
  "The database fleet's spare read capacity: about <b>1 M rows/s</b> <i>(illustrative)</i>",
  "Sync servers that hold sockets <i>and</i> run queries, rolled one at a time: <b>40 stampedes</b> per deploy",
  "Servers that hold sockets <b>apart from</b> loaders; <b>resumable cursors</b>; a slow, jittered drain: 2 M over 30 min ≈ <b>1,100/s</b>",
  ["C4"], [
 "C: Fifth, connections.", P,
 "C: Two million sessions at about fifty thousand per server: forty servers. Now restart one that also loads data. Fifty thousand sessions reconnect elsewhere, each re-hydrating five thousand rows: two hundred and fifty million row reads in about thirty seconds. Eight million rows a second.", P,
 "C: The database fleet has maybe a million rows a second to spare, illustrative.", P,
 "C: So the naive design, one tier that holds sockets and runs queries, rolled one server at a time, is forty stampedes every deploy.", P,
 "C: It forces three things: the socket tier apart from the loading tier, cursors so a reconnect is a catch-up and not a reload, and a slow, jittered drain. Two million over thirty minutes is eleven hundred a second.", P,
 "C: Challenge four."],
 ref="E-reconnect")

estimate("Estimates · 6 of 7 · conflicts after offline", "50 offline edits: ~12 collide on the object, ~1–2 on the field",
  "5 days offline, 50 queued edits; 5 % of a working set changes a day → 25 % → <b>~12</b> edits on changed objects; 15 fields, ~2 touched → 12 × 2/15 ≈ <b>1.6</b>",
  pid("S2") + ": no edit is lost silently",
  "Last write wins on the <b>whole object</b>: ~12 edits silently lost, one side or the other",
  "<b>Field-level</b> order by the server; <b>named mutators</b> re-run on current rows (rebase); rejections shown",
  ["C3"], [
 "C: Sixth, a contention estimate, because offline editing is a race with a long window.", P,
 "C: A phone is offline for five days with fifty queued edits. About five percent of a working set changes each day, so a quarter of it in five days: about twelve of the fifty edits touch an object someone else changed. A task has about fifteen fields and each side touches one or two, so same-field collisions are about one or two.", P,
 f"C: The threshold is a property: {ps('S2')}.", P,
 "C: The naive design is last write wins on the whole object: twelve edits silently lost, one side or the other.", P,
 "C: It forces two things: order per field, decided by the server, which removes ten of the twelve; and named mutators that re-run against current rows, which handles the rest and the invariants. That's rebase.", P,
 "C: Challenge three."],
 ref="E-conflict", kind="contention")

estimate("Estimates · 7 of 7 · the latency budget", "Why a push on a held socket, and no read on the way",
  "500 − 100 CDC − 80 invalidator (50 ms window) − 20 match and diff − 150 socket to a phone − 30 apply = <b>120 ms</b> spare",
  pid("L1") + ": a remote edit on an open view within <b>500 ms</b>, p95",
  "Poll every 2 s: the wait alone averages <b>1 s</b>; a database read per delivery adds a queue on a busy shard",
  "<b>Push</b> on the open socket; the after-image travels, <b>no read</b> on the path; a window of at most 50 ms",
  ["V1", "R1", "C1", "C2"], [
 "C: The last number is a derived budget.", P,
 "C: Start from five hundred milliseconds. Change capture to the log, a hundred. The invalidator, eighty, including a fifty-millisecond window to coalesce. Matching and diffing on the sync server, twenty. The socket to a phone, a hundred and fifty. Applying and rendering, thirty. A hundred and twenty milliseconds are spare.", P,
 f"C: The threshold is the requirement: {ps('L1')}.", P,
 "C: The naive design polls every two seconds: the wait alone averages one second. And a database read per delivery puts a queue in the path exactly when a shard is busy.", P,
 "C: So it's a push on a socket that's already open, the after-image travels with the change, no read on the path, and any coalescing window stays under fifty milliseconds.", P,
 "C: V1 uses it; so does the revocation target, runner-up R1, and challenge two's lanes."],
 ref="E-budget", kind="budget")

S(dia("Estimates · the budget as one bar", "500 milliseconds, stage by stage, with the spare named", "budget", chip=chips("initial target", "p95"),
      cap="The freshness budget for a remote edit: 100 + 80 + 20 + 150 + 30 = 380 ms of 500; 120 ms spare"), [
 "C: The same budget as one bar: a hundred for change capture, eighty in the invalidator, twenty on the sync server, a hundred and fifty to the phone, thirty to apply, and a hundred and twenty spare, for a slow mobile network."])

S(plain("Estimates · summary", "Eight numbers and the decision each one made", table(["Number", "Arithmetic", "Decision it forced"], [
  ["<b>5 GB → 40 MB</b>", "5 M × 1 KB · 40 k × 1 KB", "partial sync by projection; search on the server"],
  ["<b>400 k deltas/s</b>", "50 k/s × ~8 sessions", "invalidate by key; after-images; no re-query"],
  ["<b>2 MB → 100 B</b>", "2,000 × 1 KB; 160 GB of fingerprints", "fingerprints; changed fields only"],
  ["<b>9.9 M → 4,950</b>", "4,950 sessions × 2,000 tasks", "scope tombstones, priority lane"],
  ["<b>250 M rows a restart</b>", "50 k × 5 k rows in ~30 s", "sockets apart from loaders; cursors; drain"],
  ["<b>~12 → ~1.6</b>", "50 × 25 %; × 2/15", "field-level order; named mutators; rebase"],
  ["<b>10 k vs 40 MB</b>", "5 days × 5 % × 40 k; 7-day log", "catch up by cursor; reset past 7 days"]], "bt xs mx")), [
 "C: On one slide, as I'd leave it on the whiteboard.", P,
 "C: Five gigabytes down to forty megabytes: partial sync by projection, search on the server.", P,
 "C: Four hundred thousand deltas a second: invalidate by key, no re-query.", P,
 "C: Two megabytes down to a hundred bytes: fingerprints and changed fields.", P,
 "C: Nine point nine million down to four thousand nine hundred and fifty: tombstones by scope, on a priority lane.", P,
 "C: Two hundred and fifty million rows a restart: sockets apart from loaders, cursors, a drain.", P,
 "C: Twelve collisions down to one or two: order per field, and named mutators.", P,
 "C: And one more I haven't said: five days offline is about ten thousand patches, a megabyte, against a forty-megabyte reset. The log keeps seven days, about a terabyte, so I catch up by cursor, and reset past seven days.",
 "N: Every row ends in a decision, not a number. That's what is graded in this chapter."])
