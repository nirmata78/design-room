from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope: every major number as a causal chain ─────────────────────────
# GUIDELINES §3.3: calculation → threshold (named, labelled) → the naive design and how it breaks → what it forces → where used.
chapter(2, "Estimates", 1, "Seven numbers, each one ending in a decision", [
 "C: Numbers next. For each one I'll say what it's compared with, what the obvious design is, how that design breaks at this number, and what it forces. Seven numbers. All figures are illustrative."])

estimate("Estimates · 1 of 7 · landing", "580 megabytes a second, all day",
  "50 TB ÷ 86,400 s ≈ <b>580 MB/s</b> on average. As one 2-hour nightly dump: 50 TB ÷ 7,200 s ≈ <b>7 GB/s</b>",
  "A production replica spares ~50–100 MB/s for extraction <i>(illustrative)</i>; a dump needs ~70 MB/s per source on average, the largest ~700 MB/s",
  "A nightly full extract: re-reads every unchanged row, inside the window, and the biggest sources take hours just to copy",
  "Read each database's <b>change log continuously</b> (CDC) and events from their topics; land hourly. The night only transforms",
  ["V1", "C2"], [
 "C: The landing rate first, because it decides how data leaves the sources.", P,
 "C: Fifty terabytes a day over eighty-six thousand four hundred seconds is about five hundred and eighty megabytes a second, around the clock. If we squeeze it into a two-hour nightly dump instead, it's seven gigabytes a second.", P,
 "C: What do I compare it with? A production replica can spare roughly fifty to a hundred megabytes a second for extraction without hurting the service. That's illustrative. A dump needs seventy megabytes a second per source on average, and the largest ones about ten times that.", P,
 "C: So the naive design, a nightly full extract, breaks: it re-reads every row that didn't change, it competes with the night's own build for the same hours, and the biggest sources can't even be copied in time.", P,
 "C: This forces the first decision: read each database's change log continuously, which is change data capture, take events from the topics they already go to, and land hourly. The night then only transforms data that is already here.", P,
 "C: It's used in V1's ingest box and again in challenge two, when a source changes its schema mid-day."],
 ref="E-land")

estimate("Estimates · 2 of 7 · storage", "About five petabytes, kept",
  "50 TB ÷ ~6 (columnar) ≈ 8.3 TB/day × 395 days ≈ <b>3.3 PB raw</b>, + ~1.7 PB clean, marts, old snapshots ≈ <b>5 PB</b>",
  "Object storage ~$21/TB-month → <b>~$105 k</b>/month. 3 × replicated local SSD → <b>~$1.5 M</b>. One database node holds ~50 TB",
  "One warehouse cluster on local disks: ~100 nodes for disk alone, paid 24/7, and builds and analysts fight for them",
  "<b>One durable copy on object storage</b>, columnar; compute <b>separate and elastic</b>",
  ["V1", "C4", "ch5"], [
 "C: Second, how much we keep.", P,
 "C: Columnar compression is about six times on event data, so fifty terabytes becomes about eight point three a day. Over thirteen months, three hundred and ninety-five days, that's three point three petabytes of raw. Add the clean layer, the marts and a few days of old snapshots: about five petabytes.", P,
 "C: The comparison is money and nodes. Object storage at about twenty-one dollars a terabyte-month is about a hundred and five thousand dollars a month. The same bytes three-times replicated on local SSD is around one and a half million. And one database node holds about fifty terabytes.", P,
 "C: So the naive design, one warehouse cluster with its own disks, needs about a hundred nodes just to hold the bytes. They're paid for all day, and the nightly build and the morning analysts compete for the same machines.", P,
 "C: This forces one durable copy on object storage, in a columnar format, with compute separate and elastic: it scales up for the night and the morning, and storage doesn't care.", P,
 "C: It's used in V1, in challenge four's monthly bill, and in chapter five as the crossover."],
 ref="E-store")

estimate("Estimates · 3 of 7 · compute", "About 7,000 core-hours a night",
  "50 TB × ~5 passes (raw → clean → marts) = 250 TB ÷ ~10 MB/s per core ≈ 25 M core-s ≈ <b>7,000 core-h</b>; tier-1 path ≈ 40 % = <b>2,800 core-h</b>",
  "The tier-1 critical path must fit <b>3 h</b> (the budget, estimate 4) → ~<b>950 cores</b> at night",
  "One shared cluster: the 09:00 analyst peak lands on a late build; a midday backfill starves the analysts",
  "<b>Separate pools</b> over the same storage: night build (~1,000 cores), analysts, backfill last",
  ["V1", "C3"], [
 "C: Third, how much compute the night needs.", P,
 "C: Each byte is read about five times on its way from raw through clean to the marts: two hundred and fifty terabytes processed. At roughly ten megabytes a second per core for a typical transformation, that's twenty-five million core-seconds, about seven thousand core-hours. The tier-one path is about forty percent of it: two thousand eight hundred core-hours.", P,
 "C: The threshold comes from the next estimate: the tier-one critical path must fit in three hours. Two thousand eight hundred core-hours in three hours is about nine hundred and fifty cores, at night.", P,
 "C: So the naive design, one shared cluster, breaks on timing, not size: a late build runs into the nine o'clock analyst peak, and a backfill at noon starves the analysts.", P,
 "C: This forces separate pools over the same storage: about a thousand cores for the night build, an analyst pool, and backfills that run last.", P,
 "C: It's used in V1 and in challenge three, the backfill."],
 ref="E-compute")

estimate("Estimates · 4 of 7 · the deadline budget", "Why the critical path must be 3 hours, not 6",
  "08:00 − 00:00 = 8 h; − 1 h to land and settle − 0.5 h audit and publish = <b>6.5 h</b>. One full retry must fit: 2 × CP ≤ 6.5 h → <b>CP ≤ 3 h</b>",
  pid("L1") + ": tier 1 by 08:00 on <b>99 %</b> of days, at most 3 misses a year",
  "A 6-hour critical path fits <b>exactly once</b>: one failure and the retry ends near 13:00",
  "<b>CP ≤ 3 h</b> with 0.5 h spare; tier 1 runs first; alert on a <b>projected</b> finish, not at 08:01",
  ["C1", "C3", "C5"], [
 "C: The fourth number is a derived budget, not a volume. Why must the critical path be three hours?", P,
 "C: We have eight hours, midnight to eight. The last hour of the day needs about an hour to land and settle, and publishing with its checks takes half an hour. That leaves six and a half hours. And at ninety-nine percent, I can't assume nothing fails: one full retry must fit. Two times the critical path at most six and a half: three hours.", P,
 f"C: The threshold is the requirement itself: {ps('L1')}, on ninety-nine percent of days. That's at most three misses a year.", P,
 "C: A six-hour critical path, which is what you get if nobody manages it, fits exactly once. One executor failure at three in the morning, and the retry finishes around one in the afternoon.", P,
 "C: So the critical path is held at three hours with half an hour spare, tier one runs before everything else, and we alert on a projected finish, long before eight.", P,
 "C: It's used in challenge one, in the backfill of challenge three, and in challenge five's projected-finish page."],
 ref="E-budget", kind="budget")

S(dia("Estimates · the night as one bar", "Eight hours, stage by stage, with the spare named", "budget",
      chip=chips("initial target", "tier 1 by 08:00"), cap="The night: 1 h land and settle + 3 h critical path + 3 h one retry + 0.5 h audit and publish = 7.5 h; 0.5 h spare"), [
 "C: The same budget as one bar: an hour to land and settle, a three-hour critical path, three more for one full retry, half an hour to audit and publish, and half an hour spare."])

estimate("Estimates · 5 of 7 · bad inputs", "About one and a half bad inputs a week",
  "~2 schema changes a week, ~1 in 4 breaking, + ~1 volume anomaly a week (a stalled connector, a duplicate replay) ≈ <b>1.5 a week ≈ 75 a year</b>",
  pid("S2") + " allows <b>zero</b> unaudited tier-1 publishes",
  "Publish when the job succeeds: a job <b>succeeds on bad input</b>; ~75 wrong tables a year reach dashboards before anyone looks",
  "<b>Audit before publish</b>, and <b>contracts at ingest</b>, caught at change time",
  ["R1", "C2"], [
 "C: Fifth, the number most candidates never compute: how often the input is wrong.", P,
 "C: A hundred source teams ship about two schema changes a week between them, and about one in four breaks something downstream. Add about one volume anomaly a week: a connector that stalls, or a replay that duplicates a day. About one and a half bad inputs a week, seventy-five a year.", P,
 f"C: The threshold here is not a capacity. It's the property: {ps('S2')}. For tier one it allows zero.", P,
 "C: The naive design publishes a table when its job succeeds. But a job succeeds on bad input. It happily sums a column that's now null. That's about seventy-five wrong tables a year reaching dashboards before anyone looks.", P,
 "C: So this number forces two things: an audit between building and publishing, and contracts checked at ingest, at the moment a source changes.", P,
 "C: It's the number that breaks runner-up R1 in challenge one, and it drives challenge two."],
 ref="E-change")

estimate("Estimates · 6 of 7 · files", "1.15 million files a day, at 7 MB each",
  "~8,000 topic partitions × 144 ten-minute flushes ≈ <b>1.15 M files/day</b>; 8.3 TB ÷ 1.15 M ≈ <b>7 MB</b> each. One big table, 90 days ≈ <b>6.5 M files</b>",
  "Parquet scans well at <b>128 MB–1 GB</b> per file; one object-store LIST call returns 1,000 keys",
  "The engine lists directories and opens every footer: <b>6,500 LIST calls</b> and minutes of planning before the first byte",
  "<b>Compaction</b> to ~512 MB, and table metadata with per-file statistics <b>instead of listing</b>",
  ["C1", "C4"], [
 "C: Sixth, a number that only shows up if you follow the bytes into files.", P,
 "C: Landing every ten minutes from about eight thousand topic partitions writes about one point one five million files a day. Eight point three terabytes over that many files is about seven megabytes each. One big table over ninety days is six and a half million files.", P,
 "C: Parquet scans well at a hundred and twenty-eight megabytes to a gigabyte per file. And one listing call on object storage returns a thousand keys.", P,
 "C: So the naive design, a query engine that lists the day directories and opens every footer, makes six and a half thousand listing calls and millions of opens before it reads a byte of data. Minutes of planning for a query that should take seconds.", P,
 "C: This forces compaction to about half a gigabyte per file, and table metadata that already lists every file with its statistics, so nothing is listed at query time.", P,
 "C: That metadata is the table format we meet in challenge one, and compaction comes back in challenge four."],
 ref="E-files")

estimate("Estimates · 7 of 7 · one careless query", "$10,000, or 9 hours of the whole cluster",
  "Pruned: 7 days × 1 country ≈ <b>50 GB</b>. Unpruned: the largest fact, ~<b>2 PB</b> × $5/TB ≈ <b>$10,000</b>; or 2 PB ÷ 60 GB/s (600 cores) ≈ <b>9 h</b>",
  "The whole nightly build ≈ 7,000 core-h × ~$0.08 ≈ <b>$560 a day</b>",
  "No guard: one forgotten <code>WHERE dt</code> costs <b>~18 days</b> of the pipeline, or blocks every analyst for 9 hours",
  "<b>Required partition filters</b>, a <b>plan-time scan estimate and cap</b>, pools and attribution <b>per team</b>",
  ["C4"], [
 "C: The last number is about one query.", P,
 "C: A typical analyst query, seven days of one country, reads about fifty gigabytes after pruning. The same query with the date filter forgotten scans the largest fact table: about two petabytes. Priced like a serverless engine, five dollars a terabyte, that's ten thousand dollars. On our own cluster, at sixty gigabytes a second, it's nine hours of every core.", P,
 "C: Compared with what? The whole nightly build is about seven thousand core-hours, at about eight cents each: five hundred and sixty dollars a day.", P,
 "C: So the naive design, any SQL runs, means one forgotten filter costs about eighteen days of the pipeline, or blocks every analyst for a morning.", P,
 "C: This forces required partition filters on the big tables, a scan estimate at plan time with a cap, and pools and cost attribution per team.", P,
 "C: That's challenge four."],
 ref="E-scan")

S(plain("Estimates · summary", "Seven numbers and the decision each one made", table(["Number", "Arithmetic", "Decision it forced"], [
  ["<b>580 MB/s</b>", "50 TB ÷ 86,400 s", "change capture and hourly landing, not a nightly dump"],
  ["<b>~5 PB</b>", "8.3 TB/day × 395 + other layers", "one copy on object storage; compute separate"],
  ["<b>~7,000 core-h</b>", "250 TB ÷ 10 MB/s per core", "separate pools: night build, analysts, backfill"],
  ["<b>CP ≤ 3 h</b>", "(8 − 1 − 0.5) ÷ 2", "room for one retry; tier 1 first; projected-finish alerts"],
  ["<b>~1.5 bad inputs / week</b>", "schema changes + anomalies", "audit before publish; contracts at ingest"],
  ["<b>1.15 M files / day</b>", "8,000 partitions × 144 flushes", "compaction to 512 MB; metadata instead of listing"],
  ["<b>$10,000 per query</b>", "2 PB × $5/TB", "partition filters, a scan cap, cost per team"]], "bt xs mx")), [
 "C: On one slide, as I'd leave it on the whiteboard.", P,
 "C: Five hundred and eighty megabytes a second: change capture, not a dump.", P,
 "C: Five petabytes: one copy on object storage, compute separate.", P,
 "C: Seven thousand core-hours: separate pools.", P,
 "C: A three-hour critical path: room for one retry.", P,
 "C: One and a half bad inputs a week: audit before publish.", P,
 "C: One point one five million files a day: compaction and table metadata.", P,
 "C: And ten thousand dollars for one careless query: a guard before it runs.",
 "N: Notice every row ends in a decision, not a number. That is what is graded in this chapter."])
