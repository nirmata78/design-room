from dsl import *
P = "[+]"

title_slide("SD-21 · Staff reference solution", "A data warehouse:<br>late beats wrong",
  ["100 sources", "50 TB / day", "tier 1 by 08:00", "0 wrong numbers"], "A system design round, driven by an interviewer's challenges · L6 / L7", [
 "N: S-D twenty-one. Design a data warehouse and batch analytics platform, at Staff level.", "[pause: 1.2]"])

# ───────────────────────── 1 · prompt, clarifying questions, C4 context ─────────────────────────
chapter(1, "Prompt, questions and context", 0, "Land once, build reproducibly, publish atomically", [
 "C: A data warehouse sounds like plumbing: copy the production databases somewhere every night and let analysts run SQL. It is asked at Staff level because the plumbing is the easy part. The hard part is the morning a finance dashboard shows a number that is wrong, and nobody can say why, or rebuild it."])

S(plain("Before you watch", "What this video assumes, and what it explains", cards(
  ("blu", "Assumed: you know these", "C4 diagrams (context, container, component) · SQL · Kafka topics and consumers · a DAG scheduler such as Airflow · object storage · back-of-the-envelope arithmetic."),
  ("grn", "Explained here, before it is used", "<b>Columnar files and partitions</b>: row groups, min/max statistics, pruning and why file size matters, in three slides at the end of this chapter. The table snapshot format is taught inside challenge 1, where it is first needed. Theory chapter: <code>theory/16-columnar-storage-and-table-formats.md</code>."))), [
 "C: Before we start, what this video assumes.", P,
 "C: You should know C4 diagrams, SQL, Kafka topics and consumers, a DAG scheduler like Airflow, object storage, and envelope arithmetic. Those aren't explained here.", P,
 "C: One thing is explained, because every number about cost depends on it: columnar files and partitions. Three slides at the end of this chapter. The table snapshot format comes later, inside challenge one, at the moment it is needed. The theory chapter on columnar storage and table formats goes deeper."])

qs("Interviewer · the prompt", "“Design the data platform for a company with about a hundred services: get their data into one place, build the reporting tables every night, and let analysts query them.”", [
 "I: Design the data platform for a company with about a hundred services: get their data into one place, build the reporting tables every night, and let analysts query them.", "[pause: 1.5]"])

S(dia("Why it is harder than it looks", "Three problems that look like one nightly ETL", "tension",
      chip=chips("~2,000 tables", "~1.5 bad inputs / week", "2 PB scans"), cap="The hook: a scheduling problem, a correctness problem and a cost problem, all called nightly ETL"), [
 "C: Here is the hook: three problems that look like one nightly ETL job.",
 "C: First, a scheduling problem. About two thousand tables in one dependency graph, and forty of them are due by eight in the morning, every night. That's a critical path, and it needs slack for a failure.",
 "C: Second, a correctness problem. A hundred source teams change their schemas without telling anyone. We'll compute about one and a half bad inputs a week. A job that succeeds on bad input publishes a wrong number, so late has to beat wrong.",
 "C: Third, a cost problem. One analyst's unfiltered query over two petabytes costs more than weeks of the whole pipeline. So cost is a rule enforced before a query runs, not a report afterwards."])

S(plain("Before the design", "What this question grades", table(["Axis", "Weak signal", "Strong signal"], [
  ["<b>Requirements</b>", "“Move the data nightly”", "Asks which tables the deadline covers, and whether late or wrong is worse"],
  ["<b>Estimates</b>", "No numbers", "580 MB/s → change capture, not a dump; 5 PB → object storage; one 2 PB scan vs a day of pipeline"],
  ["<b>Correctness</b>", "Jobs overwrite the final tables", "Immutable raw, reproducible layers, an atomic, audited publish"],
  ["<b>Depth</b>", "“Use Airflow”", "A data-aware DAG, pinned input snapshots, branch → audit → fast-forward, schema contracts"],
  ["<b>Operations</b>", "An alert at 08:01", "A page at 05:00 from a projected finish, freshness labels, cost per team"]], "bt xs sig") +
  grade("A table may be late. A published number may never be wrong.")), [
 "N: Five grading axes.", P,
 "N: Requirements: asking which tables the deadline covers, and whether late or wrong is worse.", P,
 "N: Estimates: from fifty terabytes a day to change capture, from five petabytes to object storage, and pricing one careless query against a day of the pipeline.", P,
 "N: Correctness: immutable raw data, reproducible layers, and a publish that is atomic and audited.", P,
 "N: Depth: a data-aware DAG, pinned input snapshots, branch, audit and fast-forward, and schema contracts.", P,
 "N: Operations: paging at five in the morning from a projected finish, not at one minute past eight.", P,
 "C: And the rule for the round: a table may be late; a published number may never be wrong."])

key("The thesis", [
 "<b>Land everything once</b>, immutable and partitioned by day",
 "<b>Build every table</b> as a reproducible function of the layer below",
 "<b>Publish only</b> as an atomic, audited snapshot: late beats wrong"], [
 P, "V: Land everything once, immutable and partitioned by day.", P,
 "V: Build every table as a reproducible function of the layer below it.", P,
 "V: And publish a table only as an atomic, audited snapshot, because a wrong number on time is worse than a right number late. The eight o'clock deadline is then a critical path we manage, and cost is a pruning rule we enforce.", "[pause: 0.8]"],
 heading="The data warehouse: one sentence for the whole round")

S(plain("Requirements · the scale line", "Three numbers every estimate starts from", '<div class="tiles" style="--n:3">'
  '<div class="tile blue"><b>100 · 50 TB</b><span>source services · terabytes a day, as they emit it (≈ 1.5 PB a month)</span></div>'
  '<div class="tile"><b>13 months · ~5 PB</b><span>kept · stored as compressed columnar files, all layers</span></div>'
  '<div class="tile red"><b>00:00 → 08:00</b><span>the night: ~40 tier-1 tables, then 500 analysts at 3 × in 09–11</span></div></div>' +
  line("Size ingest for the day's volume; size the build for one night's critical path; size queries for the morning.", "a")), [
 "C: Let's fix the scale line first.", P,
 "C: A hundred source services, sending fifty terabytes a day as they emit it. About one and a half petabytes a month.", P,
 "C: Thirteen months kept, which is about five petabytes once it's compressed into columnar files, across all layers.", P,
 "C: And the peak has a clear cause: the night. Every source closes its day at midnight UTC, and about forty tier-one tables must be published by eight. Then five hundred analysts, ten thousand queries a day, about three times the average between nine and eleven, when the fresh day lands.", P,
 "C: So ingest is sized for the day, the build for one night's critical path, and queries for the morning."])

def clar(n, q, a, ask, ans, so):
    S(f'<div class="who">Clarifying question {n} of 6</div><div class="qq">{q}</div><div class="ans">{a}</div>',
      ["C: " + ask, P, "I: " + ans, "C: " + so], cls="qs")

clar(1, "What exactly is due by 8 a.m.?", "About 40 tier-1 tables (finance, exec), complete for yesterday by 08:00 UTC; ~2,000 others by noon; a few hourly.",
     "What exactly is due by eight in the morning?", "About forty tier-one tables, finance and the executive dashboards, complete for yesterday by eight UTC. The other two thousand or so by noon. A few are hourly.",
     "So we have tiers, and only tier one has a hard critical path. The other two thousand tables must never delay it.")
clar(2, "Which is worse: late or wrong?", "Wrong. Finance once restated a quarter after a silent pipeline bug.",
     "Which is worse, a table that's late, or one that's wrong?", "Wrong. Finance once had to restate a quarter because of a silent pipeline bug.",
     "Then late beats wrong is a requirement, not a preference. Nothing reaches a tier-one reader without being checked first.")
clar(3, "How does data leave the sources?", "~70 relational databases whose replication log we may read; ~30 services emit events to Kafka. Schemas change weekly, without warning.",
     "How does data leave the sources today?", "About seventy are relational databases, and we're allowed to read their replication logs. About thirty services already emit events to Kafka. Schemas change weekly, and nobody warns us.",
     "So we capture changes from the logs rather than querying tables, and schema change is a normal Tuesday, not an incident. That's challenge two.")
clar(4, "Build on open formats, or buy one managed warehouse?", "One cloud. Leadership wants an open table format on object storage: ML teams read the same tables from Spark, and 5 PB is not locked in one vendor.",
     "Do we build on open formats, or buy one managed warehouse?", "We're on one cloud. Leadership wants an open table format on object storage, so the machine-learning teams read the same tables from Spark, and five petabytes aren't locked into one vendor.",
     "So, a lakehouse with separate engines over one copy of the data. In chapter five I'll say at what size buying one warehouse is the better answer.")
clar(5, "What do analysts run, and who pays?", "500 analysts, 10,000 queries a day, mostly seconds over recent days, a few an hour over a year. Cost per team is a board question.",
     "What do the analysts run, and who pays for it?", "Five hundred analysts, ten thousand queries a day. Most take seconds over recent days; a few run for an hour over a year. And cost per team is a question the board asks.",
     "So storage and compute are separate, pruning is the main cost lever, and every query is attributed to a team. That's challenge four.")
clar(6, "How far back must we rebuild?", "Any day in 13 months: finance restates a month when a bug is found.",
     "How far back must we be able to rebuild?", "Any day in thirteen months. When a bug is found, finance restates the month.",
     "So raw data is kept thirteen months and never rewritten, and a backfill is a first-class operation, not a script. That's challenge three.")

S(plain("Requirements · functional", "Four things the platform must do", cards(
  ("", "FR1 · Land", "Capture every change from the 100 sources into immutable raw storage, within an hour."),
  ("grn", "FR2 · Build", "Build the clean and modelled tables for each day (some each hour), each from the layer below, in dependency order, including any past day again."),
  ("amb", "FR3 · Publish", "Make a day of a table visible only as a whole, with its freshness readable by every consumer."),
  ("red", "FR4 · Query", "Let 500 analysts run SQL over published tables, seconds to an hour, with cost attributed per team."))), [
 "C: Four functional requirements.", P,
 "C: FR1, land: capture every change from the hundred sources into immutable raw storage, within an hour.", P,
 "C: FR2, build: build the clean and modelled tables for each day, each from the layer below, in dependency order, and any past day again.", P,
 "C: FR3, publish: a day of a table becomes visible only as a whole, and every consumer can read how fresh it is.", P,
 "C: FR4, query: five hundred analysts run SQL over published tables, from seconds to an hour, with the cost attributed to a team."])

S(plain("Requirements · non-functional", "The numbers, and what each is for", '<p class="chips">all initial targets, not measurements</p><div class="tiles" style="--n:3">'
  '<div class="tile blue"><b>08:00 · 99 %</b><span>tier 1 published by 08:00 UTC on ≥ 99 % of days; the rest by noon</span></div>'
  '<div class="tile red"><b>0</b><span>wrong tier-1 numbers published: a failed check makes a table late</span></div>'
  '<div class="tile"><b>≤ 1 h</b><span>from a source change to raw landed, p99</span></div>'
  '<div class="tile"><b>13 months</b><span>kept; any day rebuildable from raw</span></div>'
  '<div class="tile blue"><b>p95 ≤ 30 s</b><span>a query over 90 days of one mart</span></div>'
  '<div class="tile"><b>100 %</b><span>of query spend attributed to a team</span></div></div>'), [
 "C: The non-functional targets.", P,
 "C: Tier one published by eight UTC on at least ninety-nine percent of days. That's at most three misses a year. Everything else by noon.", P,
 "C: Zero wrong tier-one numbers published. A failed check makes a table late, never wrong.", P,
 "C: Raw data landed within an hour of the change at the source.", P,
 "C: Thirteen months kept, and any day rebuildable from raw.", P,
 "C: Thirty seconds at the ninety-fifth percentile for a query over ninety days of one mart.", P,
 "C: And every dollar of query spend attributed to a team."])

S(plain("Requirements · properties", "Safety and liveness, with the slugs every fix will cite", cards(
  ("red", pid("S1"), "A reader sees a day of a table whole, or the previous version whole: never half of a write."),
  ("red", pid("S2"), "No tier-1 table becomes visible before its blocking checks pass."),
  ("red", pid("S3"), "Raw data is written once and never rewritten, so any day can be rebuilt the same way."),
  ("grn", pid("L1"), "Every tier-1 table is published for yesterday by 08:00 UTC, on 99 % of days."),
  ("grn", pid("L2"), "A late table is announced before its deadline, with a reason, to its owner and its readers."), cols=3)), [
 "C: As properties, so every fix names the one it protects.", P,
 f"V: {ps('S1')}: a reader sees a day of a table whole, or the previous version whole, never half of a write.", P,
 f"V: {ps('S2')}: no tier-one table becomes visible before its blocking checks pass.", P,
 f"V: {ps('S3')}: raw data is written once and never rewritten, so any day can be rebuilt the same way.", P,
 f"C: Liveness. {ps('L1')}: every tier-one table published by eight, on ninety-nine percent of days.", P,
 f"C: And {ps('L2')}: a late table is announced before its deadline, with a reason."])

S(plain("Requirements · scope", "In, and out on purpose", cards(
  ("grn", "In scope", "Change capture and event landing, raw → clean → mart layers on object storage, the table format and catalog, the orchestrator and backfill, quality gates, schema contracts, the analyst query engine and its cost controls, freshness and SLA monitoring."),
  ("red", "Out, on purpose", "Sub-minute streaming analytics (SD-03), the BI tool itself, an ML feature store, reverse ETL back into products, a data discovery UI.")) +
  line("Said aloud: deleting one person's rows from immutable raw (privacy erasure) is a real requirement. It is follow-up 2.", "")), [
 P, "C: In scope: change capture and event landing, the three layers on object storage, the table format and catalog, the orchestrator and backfills, quality gates, schema contracts, the query engine and its cost controls, and freshness monitoring.", P,
 "C: Out, on purpose: sub-minute streaming analytics, which is a different question, the BI tool itself, a feature store, reverse ETL, and a discovery UI.", P,
 "C: And one thing I say aloud because it collides with immutable raw: deleting one person's rows for privacy. It's a real requirement, and it's follow-up two."])

stage("C4 level 1 · system context", "The platform in its context: sources, analysts, dashboards", "c4-context", [
 "C: Before any internal boxes, the platform in its C4 level-one context.", P,
 "C: The analytics platform sits in the middle: it lands, builds, publishes and serves.", P,
 "C: Five hundred analysts run SQL over JDBC.", P,
 "C: The BI dashboards for finance and the executives read the published marts, also over JDBC. They're the readers the eight o'clock deadline is for.", P,
 "C: And it captures changes from a hundred source services, asynchronously: replication logs and Kafka topics. Nothing on the sources' request path waits for us."],
 cap="C4 system context: asynchronous capture from 100 sources; analysts and BI dashboards read over JDBC")

# ── Background: columnar files and partitions (sources: the Apache Parquet documentation; Melnik et al., Dremel, VLDB 2010) ──
stage("Background · columnar 1 of 3", "Rows or columns: a query reads 3 columns of 100", "col-rows", [
 "C: Before the numbers, the one piece of background this design leans on: columnar files.", P,
 "C: A production database stores each row's values together. That's right for reading one order. But an analytic query asks for three columns out of a hundred, over millions of rows, and a row layout reads all hundred.", P,
 "C: A columnar file stores each column's values together. The query reads only date, country and revenue.", P,
 "C: That's about three percent of the bytes. And values of one column look alike, so they compress well: about six times for typical event data. That factor is in every storage number in the next chapter."],
 cap="Row layout vs column layout: a 3-column query reads 3 % of the bytes; like values compress ~6 ×")

stage("Background · columnar 2 of 3", "Inside one Parquet file: row groups and statistics", "col-file", [
 "C: Inside one Parquet file.", P,
 "C: The file is cut into row groups, each holding one chunk per column. And the footer stores the minimum and maximum of every column, per row group.", P,
 "C: So a filter on country equals France reads the footer first, and skips every row group whose range can't contain France.", P,
 "C: Two of three row groups never leave object storage. And sorting by country inside a file makes those ranges narrow, so more of them are skipped."],
 cap="One Parquet file: row groups, a chunk per column, min/max statistics in the footer; a filter skips row groups")

stage("Background · columnar 3 of 3", "A table is directories per day, and file size matters", "col-parts", [
 "C: And a table is files in directories, one directory per day.", P,
 "C: A filter on the date opens only the days it needs: two of three hundred and ninety-five.", P,
 "C: That's partition pruning, and it happens before a single file is opened.", P,
 "C: File size matters too. Every file is a listing entry, an open and a footer read. Seven-megabyte files mean seventy times more of those than half-gigabyte files. We'll compute exactly how many files we'd create, and it's a lot."],
 cap="Partitions by day: a date filter opens 2 of 395 directories; ~512 MB files keep listing and opening cheap")

S(plain("Background · the words", "The columnar words this video uses, and where", table(["Term", "Meaning", "Used in"], [
  ["<b>column chunk · row group</b>", "one column's values for a slice of rows; the slice", "the fact table's layout, chapter 3"],
  ["<b>statistics</b>", "min / max per column per row group, in the footer", "challenge 4: clustering"],
  ["<b>partition</b>", "one directory per day: the unit of build, rebuild and pruning", "the dataset spec, chapter 3"],
  ["<b>pruning</b>", "skipping partitions and row groups a filter cannot match", "the scan estimate, chapter 2"],
  ["<b>file size</b>", "~512 MB is healthy; 7 MB is the small-file problem", "the file-count estimate, chapter 2"]], "bt sm")), [
 "C: Five words, so nothing later is new vocabulary.", P,
 "C: A column chunk and a row group: one column's values for a slice of rows, and the slice. The fact table's layout in chapter three uses both.", P,
 "C: Statistics: the minimum and maximum in the footer. Challenge four sorts files so they prune well.", P,
 "C: A partition: one directory per day. It's the unit we build, rebuild and prune.", P,
 "C: Pruning: skipping what a filter can't match. The scan estimate in chapter two depends on it.", P,
 "C: And file size: half a gigabyte is healthy; seven megabytes is the small-file problem."])

key("The core", [
 "<b>Immutable, partitioned raw</b>, landed continuously from change logs and topics",
 "<b>Every table a reproducible, per-day function</b> of its inputs, run by a data-aware DAG",
 "<b>Publish as an atomic, audited snapshot swap</b>: readers see a day whole, or not at all"], [
 "V: The core is three things.", P,
 "V: Immutable, partitioned raw data, landed continuously from change logs and topics.", P,
 "V: Every table a reproducible, per-day function of its inputs, run by a DAG that starts a task when its inputs exist.", P,
 "V: And publication as an atomic, audited snapshot swap, so readers see a day whole or not at all.", "[pause: 0.8]",
 "N: Notice the candidate named the publish step as its own decision before drawing a single box. Most answers stop at the build."],
 heading="The data warehouse: the core, in three lines")
