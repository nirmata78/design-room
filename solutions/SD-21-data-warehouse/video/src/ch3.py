from dsl import *
P = "[+]"

# ───────────────────────── 3 · API contracts and the data model, derived (GUIDELINES §3.4, §3.5) ─────────────────────────
chapter(3, "API and data model", 2, "Journeys → contracts → entities → columns, one step at a time", [
 "C: Chapter three. A data platform's API isn't one REST service: it's the change event, the dataset spec engineers write, the status that dashboards read, and the SQL endpoint. I'll walk each requirement as a journey, let each contract fall out of it, and add each field only when something needs it. Then the entities, their names, and the columns."])

# ═════════ 3.1 · journeys → API ═════════
subchapter("3.1", "Journeys → API", ["N: Three point one: one journey per functional requirement. Watch what is known at each step; that decides the contract."])

# ── FR1 · a change lands ──
stage("3.1 · journey for FR1", "An order is paid: how the change reaches raw storage", "j-land", [
 "C: FR1 first: an order is paid at two minutes past two in the afternoon.", P,
 "C: The orders database commits it, at a position in its replication log, the log sequence number.", P,
 "C: The change reader picks it up from that log. It never queries the table, so the service doesn't feel us.", P,
 "C: It appends one change event to a Kafka topic for that table, keyed by the primary key, so changes to one order stay in order.", P,
 "C: The raw lander consumes it within seconds,", P,
 "C: and buffers ten minutes per topic partition, so files aren't tiny.", P,
 "C: Then it writes one Parquet file under the day and hour of the change.", P,
 "C: Written once, never rewritten. That's raw."],
 cap="Journey FR1: a committed change, read from the replication log, through Kafka, to an hourly raw file")

api_build("3.1 · contract for FR1", "The change event, one field at a time", "change event", [
  ("topic: cdc.orders.orders", ("FR1",)),
  ('{"source": "orders", "table": "orders",', ("FR1",)),
  (' "op": "u", "pk": 9182,', ("FR2",)),
  (' "lsn": 88213400117,', ("S3",)),
  (' "ts_ms": 1764856931000,', ("FR2",)),
  (' "after": {"status": "paid", …}}', ("FR1",))], [
 "C: The change event falls out of that journey, field by field.", P,
 "C: One topic per source table. At five hundred and eighty megabytes a second we can't pull; the log pushes changes to us.", P,
 "C: The source and table, so the lander knows where the row goes. That's FR1.", P,
 "C: The operation and the primary key. The clean layer needs both for FR2: it folds inserts, updates and deletes into the current state of each order.", P,
 f"C: The log sequence number. It totally orders changes within a source, so replaying raw rebuilds exactly the same table. That's {ps('S3')}.", P,
 "C: The commit time at the source, so the change lands in the right day's partition. FR2 builds by day.", P,
 "C: And the row after the change: the data itself.",
 "N: Two fields are cut aloud: the row before the change, which nothing downstream reads, and any personal-data flags, which belong to the source's contract. A schema version arrives in challenge two, marked new."], lang="pseudo", label="Kafka · JSON")

# ── FR2 · a table is built ──
stage("3.1 · journey for FR2", "A new table: declared once, built every night", "j-build", [
 "C: FR2: an engineer adds a table. Revenue daily.", P,
 "C: They don't write a cron job. They open a pull request with a dataset spec: its inputs, its partition, its tier and its deadline.", P,
 "C: The orchestrator's planner reads every spec and turns them into one graph.", P,
 "C: At ten past one, both inputs, clean orders and clean exchange rates, exist for the fourth of December.", P,
 "C: So revenue daily runs, for that one day,", P,
 "C: reading only that day of its inputs,", P,
 "C: and writing that day of its output.", P,
 "C: When it succeeds, whatever depends on it becomes ready. Nothing waits for a clock."],
 cap="Journey FR2: a spec in git becomes part of one DAG; a task runs when its inputs exist, one day at a time")

api_build("3.1 · contract for FR2", "The dataset spec, one field at a time", "dataset spec", [
  ("dataset: mart.revenue_daily", ("FR2",)),
  ("inputs: [clean.orders, clean.fx]", ("FR2",)),
  ("partition: dt", ("FR2", "S3")),
  ("tier: 1", ("L1",)),
  ('deadline: "08:00 UTC"', ("L1",))], [
 "C: The spec, field by field. Two thousand tables are declared and reviewed, not hand-scheduled.", P,
 "C: The dataset's name, with its layer as a prefix.", P,
 "C: Its inputs. These are the edges of the graph: FR2 says build in dependency order.", P,
 f"C: Its partition, the day. One day is the unit of build and of rebuild, so a past day can be built again alone. That's FR2 and {ps('S3')}.", P,
 f"C: Its tier, because only tier one is on the critical path: {ps('L1')}.", P,
 "C: And its deadline, so the platform knows when late begins.",
 "N: One field is cut aloud: a cron schedule. A task runs when its inputs exist, not at a time. Checks arrive in challenge one, and an owner in challenge five."], lang="pseudo", label="YAML")

# ── FR3 · the dashboard asks before it reads ──
stage("3.1 · journey for FR3", "Before it refreshes, the finance dashboard asks", "j-status", [
 P, "C: FR3: it's five to eight, and the finance dashboard is about to refresh.", P,
 "C: Before it reads, it asks the platform about the table.", P,
 "C: As of the fourth of December, published at twelve past seven, fresh.", P,
 "C: Only then does it query that day,", P,
 "C: and gets the rows.", P,
 "C: And it shows the reader a banner: as of the fourth, published at seven twelve. A number with its date on it."],
 cap="Journey FR3: the dashboard reads the table's freshness first, then the data, and shows both")

api_build("3.1 · contract for FR3", "GET /v1/tables/{name}/status", "table status", [
  ("GET /v1/tables/mart.revenue_daily/status", ("FR3",)),
  ("200 OK", ("FR3",)),
  ('{"as_of": "2026-12-04",', ("FR3",)),
  (' "published_at": "2026-12-05T07:12Z",', ("L1",)),
  (' "state": "fresh"}', ("bi",))], [
 "C: The status contract, field by field.", P,
 "C: GET the status of one table. Forty dashboards ask this before they read.", P,
 "C: Two hundred: the table exists.", P,
 "C: As of: the last complete day that readers will see. That's FR3.", P,
 f"C: Published at, so anyone can check {ps('L1')} against the clock.", P,
 "C: And a state, fresh or late, that the BI dashboards turn into a banner.",
 "N: Row counts are cut aloud: they live inside the checks. A snapshot ID arrives in challenge one."], label="HTTP")

# ── FR4 · the analyst asks a question ──
stage("3.1 · journey for FR4", "An analyst asks for revenue by country", "j-query", [
 P, "C: FR4: an analyst asks for revenue by country since the first of November.", P,
 "C: The engine plans it: only thirty-four day partitions, and only three columns.", P,
 "C: It reads thirty-four days times three column chunks,", P,
 "C: four point one gigabytes of a forty-terabyte table.", P,
 "C: And returns the rows, with the bytes it processed. That figure is the cost of the query."],
 cap="Journey FR4: the plan prunes to 34 days and 3 columns; the answer carries its processed bytes")

api_build("3.1 · contract for FR4", "POST /v1/statement: SQL is the contract", "statement", [
  ("POST /v1/statement", ("FR4",)),
  ("X-Trino-User: ana.k", ("FR4",)),
  ("SELECT country, sum(revenue)\nFROM mart.revenue_daily\nWHERE dt >= DATE '2026-11-01'\nGROUP BY 1", ("FR4",)),
  ('"stats": {"processedBytes": 4100000000}', ("FR4",))], [
 "C: The query contract.", P,
 "C: POST a statement: the engine's own protocol. SQL is the language analysts already speak, so it's the contract.", P,
 "C: The user, because FR4 attributes cost, and a cost needs a who.", P,
 "C: The SQL itself, with a filter on the day. FR4 promises seconds, and the day filter is what makes it seconds.", P,
 "C: And the response's processed bytes: what this query cost.",
 "N: Result-caching hints are cut aloud. A team tag arrives in challenge four, when a user turns out not to be enough."], label="HTTP · Trino protocol")

S(plain("3.1 · every interface", "Four contracts, each tagged with what needs it", table(["Interface", "Serves", "The deciding field or choice"], [
  ["change event on <code>cdc.&lt;source&gt;.&lt;table&gt;</code>", "FR1", "pushed from the log; <code>lsn</code> orders replay"],
  ["dataset spec in git", "FR2", "<code>inputs</code> are the DAG's edges; <code>partition: dt</code>; <code>tier</code>"],
  ["<code>GET /v1/tables/{name}/status</code>", "FR3", "<code>as_of</code> and <code>state</code>: readers check before they read"],
  ["<code>POST /v1/statement</code>", "FR4", "SQL with a <code>dt</code> filter; <code>processedBytes</code> is the cost"]], "bt xs mx")), [
 "C: All four interfaces on one slide.", P,
 "C: The change event, pushed from the log, ordered by its sequence number.", P,
 "C: The dataset spec, whose inputs are the graph.", P,
 "C: The status, that readers check before they read.", P,
 "C: And SQL, whose processed bytes are its cost."])

# ═════════ 3.2 · entities and names ═════════
subchapter("3.2", "Entities and names", ["N: Three point two: which things the journeys talk about, how they relate, and why each is called what it is."])

stage("3.2 · conceptual model", "Three entities, three relationships, and one cardinality", "erd-concept", [
 "C: The journeys talk about three things. Identity only, for now.", P,
 "C: A source, identified by source ID.", P,
 "C: A dataset, with its ID. A table, in everyday language.", P,
 "C: A source feeds many raw datasets; each raw dataset has one source.", P,
 "C: And datasets depend on datasets: many to many. That relationship is the whole DAG.", P,
 "C: A run, with its ID and its day.", P,
 "C: A dataset is built by many runs, one or more per day, and every run builds exactly one dataset.", P,
 "C: But read the note: per dataset and day, exactly one run's output is what readers see. That cardinality is the no-partial-reads property. The whole design protects that one line."],
 cap="Conceptual model (Chen): SOURCE feeds DATASET; DATASET depends on DATASET; DATASET built by RUN")

S(plain("3.2 · naming", "&ldquo;Table&rdquo; is three things, and only one of them changes", table(["Part of a table", "What it is", "Changes", "Lives in"], [
  ["<b>spec</b>", "inputs, partition, tier, deadline", "by pull request", "git; the <code>dataset</code> row"],
  ["<b>data</b>", "immutable Parquet files, many versions", "never: new files only", "object storage"],
  ["<b>pointer</b>", "which version readers see", "<b>once per publish</b>", "<b>the only mutable cell</b>"]], "bt sm") +
  line("Say &ldquo;dataset&rdquo; for the spec, &ldquo;snapshot&rdquo; for a version of the data, &ldquo;published&rdquo; for the pointer.", "a")), [
 "C: Before any table, a naming question. In this round, table is three different things.", P,
 "C: The spec: the declaration in git. It changes by pull request.", P,
 "C: The data: Parquet files on object storage. Many versions, and none of them is ever modified; we only write new files.", P,
 "C: And the pointer: which version readers see. That's the only thing that changes when we publish. Challenge one is entirely about that one cell.", P,
 "C: So from here on: dataset for the spec, snapshot for a version of the data, and published for the pointer."])

S(plain("3.2 · naming the layers", "Raw, clean, mart: why each layer has its own name", cards(
  ("", "raw", "As the source said it, in the order it said it. Append-only, never rewritten, kept 13 months. The only layer we can't rebuild."),
  ("grn", "clean", "Typed, deduplicated, folded to the current state of each entity. Rebuilt from raw for any day."),
  ("amb", "mart", "Modelled for a question: facts and dimensions, revenue by day and country. Tier 1 lives here."), cols=3) +
  line("Medallion vocabulary (bronze, silver, gold) means the same three. The rule that matters: each layer is a function of the one below.", "")), [
 "C: And the three layers, because each name carries a rule.", P,
 "C: Raw: as the source said it, in the order it said it. Append-only, never rewritten, kept thirteen months. It's the only layer we can't rebuild, so it's the one we protect.", P,
 "C: Clean: typed, deduplicated, folded to the current state of each order or user. Any day of it can be rebuilt from raw.", P,
 "C: Mart: modelled for a question. Facts and dimensions, like revenue by day and country. Tier one lives here.", P,
 "C: Some teams say bronze, silver and gold. Same idea. The rule that matters: each layer is a function of the one below, so a fix is a rebuild, never a patch."])

# ═════════ 3.3 · the physical model, column group by column group ═════════
subchapter("3.3", "The physical model", ["N: Three point three: the platform's own metadata model, built a few columns at a time. Each column appears with the reason it exists, and not before."])

stage("3.3 · physical · specs", "source, dataset, and the edges of the DAG", "erd-3a", [
 "C: The metadata tables, built from the FR1 and FR2 journeys.", P,
 "C: The source: its ID, its kind, database or event stream, and the team that owns it. FR1: who sends what.", P,
 "C: The dataset: its ID.", P,
 "C: A raw dataset has a source.", P,
 "C: Its layer, and its partition key, the day. That's the spec's partition field.", P,
 "C: Its tier and its deadline, for the eight o'clock rule.", P,
 "C: And dataset input: one row per edge. Dataset, and an input it reads. The whole DAG is this table."],
 cap="Physical model, step 1: source, dataset (layer, partition key, tier, deadline) and dataset_input, the DAG's edges")

stage("3.3 · physical · runs", "run: one per dataset and day, plus its retries", "erd-3b", [
 "C: Now the runs, on the same picture: the specs stay where they are.", P,
 "C: A run: its ID, the dataset it builds, and the day. One dataset, one day, one or more attempts.", P,
 "C: Its state: waiting, running, succeeded, failed.", P,
 "C: And when it started and ended, because a retry needs to know, and later a deadline does."],
 cap="Physical model, step 2: run (dataset, day, state, start and end)")

S(plain("3.3 · the analytic tables' own layout", "How the largest fact is laid out on disk, and why", table(["Choice", "Value", "Because"], [
  ["partition", "event day (<code>dt</code>)", "80 % of queries filter the last 7–90 days; one day is the unit of rebuild"],
  ["sort inside a day", "country, then customer", "most queries group or filter by country: narrow min/max per row group"],
  ["file size", "~512 MB Parquet", "few footers to open; long sequential reads (estimate 6)"],
  ["compression", "zstd", "~6 × on event data at fast decode (estimate 2)"],
  ("pick", ["<b>not</b> partitioned by country", "—", "200 countries × 395 days = 79 k directories of tiny files"])], "bt sm")), [
 "C: The analytic tables themselves need a layout too. The largest fact table:", P,
 "C: Partitioned by event day, because eighty percent of queries filter the last week to three months, and one day is what we rebuild.", P,
 "C: Sorted inside each day by country, then customer, so the minimum and maximum statistics are narrow and a country filter skips most row groups.", P,
 "C: Files of about half a gigabyte, for estimate six.", P,
 "C: Z-standard compression, the six times from estimate two.", P,
 "C: And not partitioned by country as well: two hundred countries times three hundred and ninety-five days is seventy-nine thousand directories of tiny files. Sorting gives most of the benefit without the files."])

S(dia("3.3 · the run's lifecycle", "What a run's state can hold, from the FRs alone", "state-run-v1",
      cap="The run lifecycle as the requirements define it: waiting, running, succeeded; an error fails it, a retry runs it again"), [
 "C: The state column's lifecycle, from the requirements alone.", P,
 "C: A run waits until its inputs exist.", "[+2]",
 "C: Then it runs: one day, one job.", "[+2]",
 "C: When the job ends, it has succeeded, and its files are written.", "[+3]",
 "C: An error fails it, and a retry runs it again, twice at most.",
 "N: Notice what is not here: no audit, no published state, no snapshot. In this version, a run that succeeds is what readers see. That is exactly what challenge one breaks."])
