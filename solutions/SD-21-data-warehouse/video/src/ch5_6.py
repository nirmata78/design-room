from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])

# ───────────────────────── 5 · when you don't need all this ─────────────────────────
chapter(5, "When you don't need all this", 4, "The simpler design, and the number where it stops being enough", [
 "C: Chapter five: when you don't need all this. Before the recap, the simpler design that works for a smaller company, and the crossover number from chapter two."])

zoom("Alternate path", "One columnar database and dbt on a nightly schedule", "alt",
     strip(("fixb", "How it works", "A nightly extract from each source's replica into one columnar database (ClickHouse, or one managed warehouse); dbt builds raw → clean → marts inside it; <code>dbt test</code> runs before a view swap; analysts query the same box."),
           ("case", "What it gives up", "Storage and compute in one place (builds and analysts share it); one engine (no Spark on the same tables); a ceiling around one large node's disk.")), [
 "C: The alternate path: no lake, no separate catalog, no Spark.", P,
 "C: A dbt scheduler, running nightly extracts and models,", P,
 "C: and one columnar database, like ClickHouse, or one managed warehouse, holding raw, models and queries.", P,
 "C: Each night it extracts from each source's replica, dbt builds raw to clean to marts inside the database, dbt tests run before a view is swapped, and analysts query the same box. A view swap is this design's atomic publish, and dbt tests are its audit.", P,
 "C: What it gives up: storage and compute live together, so builds and analysts share the machines; there's one engine, so the ML teams can't read the same tables from Spark; and there's a ceiling."],
 cap="The alternate design: nightly extracts and dbt models inside one columnar database")

key("Alternate · the crossover", [
 "<b>One large node holds ~50 TB</b> compressed: 13 months × X ÷ 6 ≤ 50 TB → <b>X ≲ 0.75 TB a day</b>",
 "<b>Below ~0.5 TB a day</b> and a few dozen sources, ship one columnar database with dbt",
 "<b>We land 50 TB a day</b>: about <b>65 ×</b> past that line, and 13 months must stay rebuildable"], [
 "[+]",
 "C: One large node holds about fifty terabytes compressed. Thirteen months of a daily volume X, compressed six times, fits if X is at most about three quarters of a terabyte a day.",
 "[+]",
 "V: So below about half a terabyte a day and a few dozen sources, I would ship one columnar database with dbt, or buy one managed warehouse, and skip everything in chapter four except the audit before the swap,",
 "[+]",
 "V: and state the crossover out loud: we land fifty terabytes a day, about sixty-five times past that line, and thirteen months must stay rebuildable from raw.", "[pause: 0.8]"],
 heading="When the single-database design wins")

# ───────────────────────── 6 · recap ─────────────────────────
chapter(6, "Recap", 5, "The final design, the component zooms, the trade-offs, and follow-ups", [
 "C: Chapter six: the recap. The final C4 container view with its mechanisms, the three component views we opened, the data model, the stack against its rivals, common mistakes, and follow-ups."])

stage("Recap · the final container view", "V3 with every mechanism placed on the box that owns it", "recap", [
 "C: Version three, the final container view, with its mechanisms one at a time.", P,
 "C: Ingest: change capture from the logs, and contracts checked at the door.", P,
 "C: Lake storage: immutable raw, and half-gigabyte files.", P,
 "C: The orchestrator: a DAG that runs on data, not on the clock, and first-class backfills.", P,
 "C: Batch compute: pinned inputs, and writes one day at a time.", P,
 "C: The table catalog: atomic snapshots and branches.", P,
 "C: The quality gate: audit before publish.", P,
 "C: The query engine: a scan guard and a pool per team.", P,
 "C: And the SLA monitor: watermarks and a projected finish."],
 vtag="V3", cap="Final C4 container view (V3) with mechanism badges")

stage("Recap · inside Ingest", "Every component inside Ingest, badged", "recap-ingest", [
 "C: Inside ingest.", P,
 "C: The CDC reader: its position in the source log is the log sequence number, so a replay is exact.", P,
 "C: The change topics: a seven-day replay buffer.", P,
 "C: The contract check: compatibility, and quarantine.", P,
 "C: The registry: versioned contracts, with owners.", P,
 "C: And the raw lander: hourly files, and the watermark that says how complete they are."],
 cap="C4 component recap: inside Ingest")

stage("Recap · inside the Orchestrator", "Every component inside the Orchestrator, badged", "recap-orch", [
 "C: Inside the orchestrator.", P,
 "C: Dataset specs: declared and reviewed in git.", P,
 "C: The planner: lineage straight from the inputs.", P,
 "C: The scheduler: triggers on data, not on time.", P,
 "C: The pools: tier one first, and it preempts.", P,
 "C: The backfill planner: one atomic publish for many days.", P,
 "C: And the run store: the pinned input snapshots of every run."],
 cap="C4 component recap: inside the Orchestrator")

stage("Recap · inside the Query engine", "Every component inside the Query engine, badged", "recap-query", [
 "C: And inside the query engine.", P,
 "C: The coordinator prunes from the table's manifests, without listing.", P,
 "C: The scan guard: a cap, and a required partition filter.", P,
 "C: The cost meter: spend per team.", P,
 "C: The resource groups: a pool per team.", P,
 "C: And the workers skip row groups by their statistics."],
 cap="C4 component recap: inside the Query engine")

stage("Recap · the data model", "The whole platform model, once, as the challenges left it", "erd-physical", [
 "C: And the platform's whole metadata model, once. Chapter three built source, dataset, its inputs and the run. Challenge one added the snapshot, the published pointer and check results. Challenge two the contract. Challenge three the pinned inputs and priority on the run. Challenge five the watermark and the duration. Every column on this picture arrived with the problem that needed it."],
 cap="The final metadata model: source, contract, dataset, dataset_input, run, check_result, snapshot")

S(plain("Recap · the stack against its rivals", "Every technology choice, what we rejected, and the deciding property",
        table(["Container", "Choice", "Rejected", "The deciding reason"], ST.summary(), "bt xs mx")),
  ST.summary_say() + [
 "N: Naming a product is not the signal. Naming the property or failure mode that rules out its rival is."])

S(plain("Recap · the mistakes that cost most", "Six traps interviewers watch for in a warehouse design", table(["Common mistake", "What to do instead"], [
  ["A nightly full dump of every source", "change capture from the logs; land hourly; the night only transforms"],
  ["Jobs overwrite the tables readers read", "snapshots: commit to a branch, audit, fast-forward main"],
  ["Publish when the job succeeds", "blocking checks before publish; late beats wrong"],
  ["Schema evolution handled silently", "versioned contracts at ingest; quarantine; page the owner"],
  ["Backfill as “clear the tasks”", "lineage, pinned inputs, a preemptible pool, one atomic publish"],
  ["Alerting at 08:01 on task failure", "watermarks for completeness; page on the projected finish"]], "bt sm")), [
 "N: Six mistakes that cost most in this round.", P,
 "N: A nightly full dump of every source. Instead, change capture, landed hourly.", P,
 "N: Jobs overwriting the tables readers read. Instead, snapshots on a branch, fast-forwarded.", P,
 "N: Publishing when the job succeeds. Instead, blocking checks first: late beats wrong.", P,
 "N: Silent schema evolution. Instead, versioned contracts at the door.", P,
 "N: Backfill as clearing tasks. Instead, a first-class run with pinned inputs and one publish.", P,
 "N: And alerting at one minute past eight. Instead, watermarks and a projected finish."])

followups([
  ("Late data arrives for a day already published", "land it in its true day; a small backfill rebuilds that day and its descendants; one fast-forward"),
  ("Privacy erasure: delete one person from immutable raw", "rewrite only the files holding the key, commit a snapshot, expire the old; or drop a per-person key"),
  ("Some tables must be hourly, or fresher", "the same build at hour grain; sub-minute is a stream on the same topics (SD-03)"),
  ("A second region, for disaster recovery", "replicate storage and catalog metadata; compute on demand; raw + specs rebuild the rest"),
  ("Week-one build order at the manager layer", "CDC + raw first (it can't be rebuilt); then tier 1 behind write-audit-publish; teams: ingest · platform · analytics eng.")], [
 "C: Five follow-ups interviewers ask next.", P,
 "C: Late data for a day already published: land it into raw in its true day, and a small backfill rebuilds that day and everything downstream, published once. The status shows a revision.", P,
 "C: Privacy erasure from immutable raw: immutable means per file, not forever. An erasure job rewrites the few files that hold the person's key, commits a new snapshot, and expires the old ones. Or encrypt per person, and delete the key.", P,
 "C: Tables that must be hourly: the same per-partition build at hour grain, for those few. Anything sub-minute is a streaming system reading the same change topics.", P,
 "C: A second region for disaster recovery: replicate object storage and the catalog's metadata, and bring compute up on demand. Raw plus the specs can rebuild everything else.", P,
 "C: And week one at the manager layer: change capture and raw first, because it's the only thing you can't rebuild later. Then the forty tier-one tables behind write-audit-publish. Then contracts and the scan guard. And three team seams: ingest, platform, and analytics engineering."])

key("The close", [
 "<b>Land once, immutable</b>: change capture into raw, partitioned by day, kept 13 months",
 "<b>Build reproducibly, publish atomically</b>: pinned inputs, a branch, an audit, one fast-forward",
 "<b>Manage the deadline and the bill</b>: a 3-hour critical path, watermarks, a scan guard per team"], [
 P, "V: Land everything once, immutable: change capture into raw, partitioned by day, kept thirteen months.", P,
 "V: Build every table reproducibly from pinned inputs, and publish it only as an atomic, audited snapshot: a branch, an audit, one fast-forward. Late beats wrong.", P,
 "V: And manage the deadline and the bill as designs of their own: a three-hour critical path with room for one retry, watermarks and a projected finish, and a scan guard per team.", "[pause: 1.0]",
 "C: Thanks for watching. The written design, generated from this same script, is linked below."],
 heading="The data warehouse: late beats wrong")
