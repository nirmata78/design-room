from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 5   # challenges

# ───────────────────────── 4 · C4 evolution through interviewer challenges ─────────────────────────
chapter(4, "Design, driven by challenges", 3, "V1 is the C4 container view; every challenge changes or zooms it", [
 "C: Chapter four: the design. Version one is our C4 container view. Chapter two already decided three things: change capture instead of a nightly dump, one copy on object storage, and compute in separate pools. So V1 starts there, and then the interviewer breaks it, five times."])

stage("C4 level 2 · containers", "V1: land raw, build by day, query the files", "v1", [
 "C: Version one, in the order data flows.", P,
 "C: The hundred source services.", P,
 "C: Ingest: change readers on the databases' logs and consumers on the event topics, buffered in Kafka, landed as hourly Parquet files.", P,
 "C: Lake storage: one bucket on object storage, with raw, clean and mart prefixes, every table partitioned by day.", P,
 "C: The orchestrator, Airflow, running one graph generated from the dataset specs. A task starts when its inputs' partitions exist, and failed tasks retry.", P,
 "C: Batch compute, Spark on Kubernetes, building one day of one table per job: read the inputs, write the output partition.", P,
 "C: The query engine, Trino, in its own pool, reading those files.", P,
 "C: The analysts.", P,
 "C: And the BI dashboards, reading the marts."],
 vtag="V1", cap="V1: C4 container view — CDC into immutable raw, Spark per-day builds run by a data-aware DAG, Trino on the files")

stage("Flow · FR1, FR2 and FR4 on V1", "The happy path on V1: six numbered arrows", "flow-v1", [
 "C: Walk the happy path on V1 once, numbered.", P,
 "C: One: ingest tails each source's log and topics.", P,
 "C: Two: it lands hourly raw files, partitioned by the day of the change.", P,
 "C: Three: after midnight, the orchestrator submits each table's job for yesterday as soon as its inputs exist.", P,
 "C: Four: Spark reads raw and writes the clean and mart partitions for that day.", P,
 "C: Five: an analyst submits SQL.", P,
 "C: Six: Trino scans the mart's files. Simple, cheap, and ready to break."],
 cap="V1 happy path: land (1–2), build (3–4), query (5–6)")

S(tech(**ST.tech("ingest")), ST.say("ingest"))
S(tech(**ST.tech("lake")), ST.say("lake"))
S(tech(**ST.tech("orch")), ST.say("orch"))

# ───────── Challenge 1 · the 3 a.m. job fails (the crux) ─────────
challenge(1, T, "The 3 a.m. job fails", "At three in the morning, the job rebuilding yesterday's clean orders loses an executor at sixty percent and fails. At three fifteen, the APAC dashboard refreshes. Walk me through what it shows.",
          ["N: Challenge one is the crux. Candidates who stop at ‘Spark writes the table’ fail here, because they never decided what a reader sees while a table is being written."], crux=True)

stage("Challenge 1 of 5 · the trace", "A half-written day, read as if it were whole", "seq-c1-fail", [
 "C: Trace what V1 does.", P,
 "C: At three, the orchestrator starts clean orders for the fourth of December. In V1 a re-build overwrites the day.", P,
 "C: So Spark first deletes the day's eighteen hundred old files,", P,
 "C: and starts writing new ones. Sixty percent done,", P,
 "C: an executor is lost at three twelve, and the job fails.", P,
 "C: At three fifteen, the APAC dashboard refreshes, on schedule.", P,
 "C: Trino lists the directory and reads whatever is there.", P,
 "C: Revenue is down forty percent: it's reading sixty percent of a day.", P,
 "C: The retry at three forty succeeds by four twenty-five, and the table is right again.", P,
 "C: But the email saying revenue fell forty percent left at three sixteen, and nobody on the platform knows it went."],
 q=True, red=True, cap="Challenge 1 trace: a failed overwrite leaves 60 % of the day, and a reader takes it as the whole day")
stage("Challenge 1 of 5 · the break", "V1 writes in place, and readers read in place", "v1-break", [
 "C: Here is V1 with the break marked.", P,
 "C: Lake storage has no notion of a version: whatever files exist are the table,", P,
 f"C: and batch compute deletes and rewrites a day's files right where readers read them. That breaks {ps('S1')}, and nothing at all stops a wrong but complete day, which is {ps('S2')}."],
 cap="V1 break: in-place overwrite of a day's files, with no version and no check between writer and reader")

S(plain("Challenge 1 of 5 · the options", "Five ways to make a day appear whole, before picking one", table(["Approach", "Keeps " + pid("S1") + " / " + pid("S2"), "Fails when"], [
  ["A · overwrite the day in place (V1)", "no / no", "every failure or slow write is visible"],
  ["B · overwrite, then a <code>_SUCCESS</code> marker", "<b>only for readers that check</b>", "runner-up R1: next"],
  ["C · write a new path, swap a view", "yes / no", "a view per table per day; listing still slow; no history"],
  ["D · atomic snapshot to main, test after", "<b>yes / no</b>", "runner-up R2: correct, but publishes wrong days whole"],
  ["E · branch → audit → fast-forward main", "yes / yes", "to be earned: after R1 and R2"]], "bt xs mx")), [
 "C: Five options. Fast on the ones that fail on one obvious axis, slow on the two an interviewer would argue for.", P,
 "C: A is V1: every failure and every slow write is visible to readers.", P,
 "C: B, overwrite and then write a success marker. This is the classic one, so it gets a deep dive: runner-up R1.", P,
 "C: C, write each day to a new path and swap a view over it. It works for one table, but it's a view per table per day, listing stays slow, and there's no history.", P,
 "C: D, an atomic snapshot committed straight to main, with tests afterwards. This one is correct about atomicity. It's the closest rival, runner-up R2.", P,
 "C: And E, branch, audit, then fast-forward main. I won't assert it. Let me earn it against R1 and R2."])

runner_up(1, ST.runner(1, "R1"), dict(
  view=[
 "C: Runner-up R1, drawn on the same board.", P,
 "C: Here's V1, exactly where we left it.", P,
 "C: Lake storage is coloured: a marker file will live next to the data.", P,
 "C: And batch compute is coloured: it still overwrites the day, and writes that marker last. No new box; everything in blue is unchanged."],
  how=[
 "C: How it works, step by step.", P,
 "C: The job deletes the day's files,", P,
 "C: writes eighteen hundred new ones,", P,
 "C: and writes an empty success marker last.", P,
 "C: A downstream sensor polls: is the marker there?", P,
 "C: Yes: it starts revenue daily.", P,
 "C: On a normal night, this works. It's what most pipelines do."],
  breaks=[
 "C: Where it breaks.", P,
 "C: A re-run starts by deleting the day, the good day.", P,
 "C: And for one big table that's seventy-two thousand files a day to list and delete, minutes of half-states.", P,
 "C: Meanwhile an analyst queries that day.", P,
 "C: Trino lists the directory. It has never heard of the marker.", P,
 "C: So it returns a third of the day, as if it were complete.", P,
 "C: Then the re-run fails: the good day is deleted, and there's no marker. The table is now worse than before the fix.", P,
 "C: And chapter two's file count says how wide these windows are: one point one five million files a day, every one of them listed while readers watch. The marker protects only the readers that choose to look for it."],
  keeps=[
 "C: So what does the pick keep from R1?", P,
 "C: One day as the unit of work, and done as a single fact written last.", P,
 "C: What it adds: that fact becomes a pointer swap in a catalog that every reader resolves, so no reader can bypass it. And the old files stay until the swap, so a failed re-run deletes nothing."]))

runner_up(1, ST.runner(1, "R2"), dict(
  view=[
 "C: Runner-up R2, the strongest rival, on the same board.", P,
 "C: V1 again.", P,
 "C: With one box drawn in: a table catalog, which the query engine asks before it reads.", P,
 "C: Batch compute is coloured: it writes new files and commits a snapshot.", P,
 "C: And the catalog is coloured: it holds, per table, a pointer to the current snapshot. Everything else is V1."],
  how=[
 "C: How it works.", P,
 "C: The job writes new files. The old files stay where they are.", P,
 "C: It writes new metadata: manifests that list exactly which files make up the table.", P,
 "C: Then one compare-and-swap in the catalog: revenue daily moves from metadata forty-one to forty-two, only if it's still forty-one.", P,
 "C: Committed: snapshot forty-two.", P,
 "C: A reader resolves the table,", P,
 "C: and gets forty-two, the whole new day. A second earlier it would have got forty-one, the whole old day. Never a mix."],
  breaks=[
 f"C: Where does it break? On {ps('S1')}, it doesn't. Readers see a day whole or not at all, through any failure.", P,
 "C: It breaks on the input. The EU payments connector lagged, and only sixty percent of the fourth's EU rows landed.", P,
 "C: The job succeeds on sixty percent and commits snapshot forty-two to main.", P,
 "C: At eight, the CFO dashboard resolves main,", P,
 "C: and gets a complete, atomic day, with EU revenue forty percent short.", P,
 "C: The tests on main run at eight thirty and fail. The email is already out.", P,
 f"C: And chapter two's number says how often: about one and a half bad inputs a week, seventy-five complete, atomic, wrong days a year. R2 fails {ps('S2')}, not {ps('S1')}."],
  keeps=[
 "C: What does the pick keep from R2?", P,
 "C: The snapshot commit, exactly: new files, one compare-and-swap of the table pointer, readers never see a mix.", P,
 "C: What it adds: commit to a branch first, run the blocking checks on that branch, and only then fast-forward main. Same atomic swap, one step later. So the pick is R2 plus one named fix."]))

mech_slide(1, 5, "Write-audit-publish on table snapshots", pid("S1") + " and " + pid("S2"),
           "Each build commits a snapshot to an audit branch; the gate runs blocking checks there, then fast-forwards main with one compare-and-swap.",
           "Partial reads; a failed re-run deleting good data; a wrong day reaching main.",
           "A catalog every engine uses; 30 min on the critical path; snapshot expiry.", [
 "C: Now the mechanism, earned.", P, f"C: It protects {ps('S1')} and {ps('S2')}.", P,
 "C: Every build commits a snapshot to an audit branch of the table. The quality gate runs the blocking checks on that branch, and only if all pass, it fast-forwards main with one compare-and-swap in the catalog.", P,
 "C: That rules out partial reads, a failed re-run destroying good data, and a wrong but complete day reaching main.", P,
 "C: It costs a catalog that every engine must go through, half an hour on the critical path, which the budget already holds, and expiring old snapshots to reclaim their files."], part="Mechanism")

stage("Mechanism 1 · the table format", "A table is a tree of metadata, and one pointer", "snap-tree", [
 "C: First, what a snapshot is, because this is where the table format earns its place.", P,
 "C: The catalog holds one row per table: main points to metadata m-forty-one. That pointer is the only mutable cell in the whole table.", P,
 "C: m-forty-one names a manifest list, which names manifests, which list the data files with their statistics. So nothing is ever listed at query time. That was estimate six.", P,
 "C: A new build writes new files and a new tree, m-forty-two, that reuses manifests A and B and adds C. Nothing old is touched.", P,
 "C: And committing is one conditional update of that one row: set main to m-forty-two, where main is still m-forty-one. Readers resolve main once and read exactly that tree. A lost race changes nothing."],
 cap="An Iceberg-style table: catalog pointer → metadata → manifest list → manifests → files; a commit is one compare-and-swap")

stage("Mechanism 1 · at protocol level", "Branch, audit, fast-forward", "seq-wap", [
 "C: Now write-audit-publish at protocol level.", P,
 "C: The job commits snapshot forty-two to a branch, audit r-seven. Main still says forty-one, and every reader still sees forty-one.", P,
 "C: The gate reads the branch,", P,
 "C: and runs the blocking checks there: EU rows against a twenty-eight-day baseline, revenue against the payments ledger within a tenth of a percent.", P,
 "C: All pass: it fast-forwards main from forty-one to forty-two, only if main is still forty-one.", P,
 "C: A reader resolves main,", P,
 "C: and gets snapshot forty-two, whole.", P,
 "C: If a check fails, the branch is kept for debugging, main stays at forty-one, and the table is marked stale. Late, not wrong."],
 cap="Write-audit-publish: commit to a branch, audit it, fast-forward main with one compare-and-swap")

stage("Challenge 1 of 5 · the C4 delta", "V2 adds the table catalog and the quality gate", "v2", [
 "C: That gives us version two on the container view; V1's boxes never move.", P,
 "C: New: the table catalog, holding each table's snapshots and branches. Batch compute now commits to a branch, and the query engine resolves main before reading.", P,
 "C: And the quality gate, which the orchestrator calls after every build. Only the gate fast-forwards main."],
 vtag="V2", cap="V2: adds the table catalog (snapshots, branches) and the quality gate (audit, then fast-forward)")

S(plain("Challenge 1 of 5 · the publish, in SQL", "The whole guarantee is one branch and one fast-forward",
  code("SET spark.wap.branch = 'audit_r7';\nINSERT OVERWRITE mart.revenue_daily\n  SELECT … FROM clean.orders WHERE dt = '2026-12-04';\n-- the gate: blocking checks, on the branch\nSELECT count(*) FROM mart.revenue_daily\n  VERSION AS OF 'audit_r7' WHERE dt = '2026-12-04';\n-- all pass: one atomic pointer move\nCALL system.fast_forward('mart.revenue_daily',\n                         'main', 'audit_r7');", "sql", hl=(1, 8, 9)) +
  rejl(*ST.rej(1))), [
 "C: Here is the publish in SQL. Line one: the session writes to the branch, so the insert can't touch main.",
 "C: The gate's checks read the branch by name. And lines eight and nine: one fast-forward of main to the branch, which is the catalog's compare-and-swap.", P,
 "C: Rejected: success markers on overwritten partitions. We just walked it: readers that never check the marker see a half-written day, and a failed re-run has already deleted the good one."])

stage("Challenge 1 of 5 · the data delta", "Publishing needs three things the model didn't have", "erd-c1", [
 "C: This needs three things chapter three didn't have, and now they arrive, marked new.", P,
 "C: A snapshot table: snapshot ID, the run that produced it, its branch, and when it was committed. The catalog owns it.", P,
 "C: On the dataset, the published snapshot: the pointer readers see.", P,
 "C: And check results: per run and check, pass or fail. That's the audit trail behind every published day."],
 cap="Data delta, challenge 1: snapshot, dataset.published_snapshot and check_result")

api_build("Challenge 1 of 5 · the API delta (spec)", "The spec declares its blocking checks", "dataset spec", [
  ("dataset: mart.revenue_daily\n...\ntier: 1", (), "old"),
  ("checks:\n  - rows_vs_baseline: {by: region,\n      max_drop: 20%, blocking: true}\n  - ties_to: {ledger.payments, ±0.1%}", ("S2",))], [
 "C: The contracts change too. First, the spec.", P,
 f"C: It now declares its checks: row counts per region against a baseline, and revenue tied to the payments ledger. Blocking means the gate won't fast-forward main if it fails. That's {ps('S2')}, written by the team that owns the table, in the same pull request as the table."],
 lang="pseudo", label="YAML", delta=True)

api_build("Challenge 1 of 5 · the API delta (status)", "The status names the exact snapshot", "table status", [
  ('{"as_of": "2026-12-04",\n "published_at": "2026-12-05T07:12Z",\n "state": "fresh",', (), "old"),
  (' "snapshot_id": 42}', ("S1",))], [
 "C: And the status.", P,
 f"C: It now names the snapshot. A dashboard that reads with that ID reads exactly what the status described, even if main moves a second later. That's {ps('S1')} across two calls."],
 label="HTTP", delta=True)

S(dia("Challenge 1 of 5 · the lifecycle, with the audit", "A run now ends published, or blocked: never half-visible", "state-run",
      cap="The run lifecycle after challenge 1: waiting, running (writes a branch), auditing, then published or blocked"), [
 "C: Chapter three's lifecycle, with what this challenge added.", P,
 "C: A run waits until its inputs are published, not just written.", "[+2]",
 "C: It runs, writing a branch.", "[+2]",
 "C: When the branch is committed, it's audited.", "[+2]",
 "C: When every blocking check passes, it's published: main is fast-forwarded.", "[+3]",
 "C: An error fails it, and a retry runs it again, as before.", "[+2]",
 "C: And a failed blocking check blocks it: main unchanged, the table marked stale."])

S(tech(**ST.tech("catalog")), ST.say("catalog"))
S(tech(**ST.tech("gate")), ST.say("gate"))
S(tech(**ST.tech("spark")), ST.say("spark"))

push("At 06:10 the gate blocks revenue_daily: EU is 40 % short. The CFO presents at 08:00. What do you do?")
S(plain("Challenge 1 of 5 · one level deeper", "Late is a state you design, not an accident", cards(
  ("grn", "Severity per check", "<b>Blocking</b> checks stop the fast-forward; <b>warning</b> checks publish and flag. Only checks a wrong number would fail are blocking."),
  ("amb", "Publish nothing new", "Main stays on 12-03; status says <code>late</code> with the failing check; the dashboard shows “as of 3 Dec, 12-04 held: EU incomplete”."),
  ("red", "Fix forward, then publish", "The connector backfills the missing hours; the run re-audits and publishes at 09:40. Late, never wrong."), cols=3)), [
 P, "C: First, not every check blocks. Blocking checks are the ones a wrong number would fail: a missing region, revenue not tying to payments. The rest warn and publish.", P,
 "C: Second, publish nothing new. Main stays on the third, the status says late with the failing check, and the dashboard says so in plain words. The CFO presents yesterday's numbers, labelled.", P,
 "C: Third, fix forward: the connector backfills the missing hours, the run re-audits, and the day publishes at nine forty. Late, never wrong. That was the answer to clarifying question two."])

say_slide([
 "<b>Readers resolve a pointer</b>: a day is visible whole, or not at all",
 "<b>A marker protects only readers who look; a commit to main publishes wrong days whole</b>",
 "<b>Commit to a branch, audit it, fast-forward main</b>: late, never wrong"], [
 "[+]", "V: If asked, I'd say: readers resolve one pointer per table, so a day is visible whole, or not at all.",
 "[+]", "V: A success marker protects only the readers who check it, and an atomic commit straight to main publishes about seventy-five wrong days a year, whole.",
 "[+]", "V: So every build commits to a branch, the gate audits it, and only then fast-forwards main. A failed check makes the table late, never wrong.",
 "[pause: 1.0]",
 "N: That fix creates the next question: the gate caught a bad input fifteen hours after it arrived. Can we catch it at the door?"])

# ───────── Challenge 2 · a source renames a column ─────────
challenge(2, T, "A source renames a column", "Tuesday at two p.m., the orders team ships a migration: amount, in dollars, becomes amount_cents. Nobody tells you. Walk me through the next eighteen hours.",
          ["N: Challenge two is schema change: with a hundred sources, it isn't an incident, it's a weekly event."])

stage("Challenge 2 of 5 · the trace", "Every job succeeds; the gate finds it at 5 a.m.", "seq-c2-rename", [
 "C: Trace it on V2.", P,
 "C: Tuesday, two p.m.: the orders migration renames amount to amount cents.", P,
 "C: From that second, change events carry amount cents and no amount.", P,
 "C: The lander lands them as they are: a new column, and nulls in the old one.", P,
 "C: For ten hours, every order has a null amount in raw.", P,
 "C: At one twenty on Wednesday, the clean job reads raw and succeeds. Nothing in it fails on a null.", P,
 "C: At five ten the gate audits revenue: down thirty-eight percent against its baseline,", P,
 "C: and blocks it. V2 works: late, not wrong.", P,
 "C: But it was found fifteen hours after the change, in the middle of the night, by the platform team, who can't fix the orders service."],
 q=True, red=True, cap="Challenge 2 trace: a rename lands as nulls; jobs succeed; the gate catches it 15 hours later")

stage("C4 level 3 · inside Ingest", "Six components inside the Ingest container", "comp-ingest", [
 "C: Open the ingest container's C4 component view, once in full.", P,
 "C: Changes arrive from the sources two ways: a CDC reader tailing each database's binlog or write-ahead log, and an event consumer on the thirty event topics. Both append to change topics in Kafka, one per table, kept seven days.", P,
 "C: A contract check reads every record and looks up the source's contract in a contract registry, which holds schemas and owners.", P,
 "C: And the raw lander writes hourly Parquet files to lake storage and commits them to the table catalog."],
 cap="C4 component view: inside Ingest (shown whole before zooming)")

zoom("Challenge 2 of 5 · the break", "The lander accepts whatever arrives", "contract-break",
     strip(("case", "Naive answer", "“Schema evolution: the lander adds new columns automatically, so nothing breaks.”"),
           ("case", "Break", "Nothing breaks loudly. A rename is a new column plus nulls in the old one: every job succeeds on wrong data.")), [
 "C: Zoom into the path from the change topics to raw.", P,
 "C: The raw lander is marked breaks.", P,
 "C: The naive answer is automatic schema evolution: the lander adds new columns, so nothing breaks.", P,
 f"C: That's the problem: nothing breaks loudly. A rename becomes a new column and nulls, and every job succeeds on wrong data. Raw is immutable, so {ps('S3')} now preserves ten hours of nulls forever."],
 q=True, red=True, cap="C4 component zoom: the Raw lander lands any shape the source sends")

mech_slide(2, 5, "Contracts checked at ingest, with quarantine", pid("S2") + " and " + pid("S3"),
           "A versioned contract per source table; the check validates every record, quarantines incompatible ones and pages the source's owner within a minute.",
           "A rename landing as nulls; the platform team finding a source change at 5 a.m.",
           "Sources publish contract versions; quarantined data is late until replayed.", [
 "C: Mechanism two: contracts, checked at the door.", P,
 f"C: It protects {ps('S2')} and {ps('S3')}.", P,
 "C: Every source has a versioned contract in the registry. The contract check validates every record against it, diverts incompatible records to a quarantine topic, and pages the source's own on-call within a minute.", P,
 "C: That rules out a rename landing as nulls, and the platform team discovering a source change at five in the morning.", P,
 "C: It costs a discipline for sources, publishing a contract version with each migration, and quarantined data is late until it's replayed."], part="Mechanism")

stage("Mechanism 2 · at protocol level", "The record is held at the door, and its owner is paged", "seq-contract", [
 "C: The same Tuesday, with contracts.", P,
 "C: Three seconds after the migration, a record arrives without amount, with amount cents.", P,
 "C: The check asks the registry: is this compatible with orders contract version seven?", P,
 "C: No: a required field, amount, is missing.", P,
 "C: So the record is diverted to quarantine, kept thirty days, in order.", P,
 "C: And at one minute past two, the orders team is paged: you broke contract seven.", P,
 "C: They publish version eight, amount in cents, with its unit declared, and quarantine replays in log order. Raw never held a null."],
 cap="Contract check: an incompatible record is quarantined and its owner paged within a minute")

zoom("Challenge 2 of 5 · the fix", "A contract check and a registry at the door", "contract-fix",
     strip(("fixb", "Mechanism", "Contract per source table, versioned: fields, types, units, <b>compatibility mode</b> (adding an optional field is fine; renaming, dropping or retyping is breaking). Breaking records → quarantine; owner paged."),
           ("whyb", "Covers, and does not", "Renames, drops, type changes, missing required fields. Not a <b>compatible</b> change that means something else: that is the push.")) + rejl(*ST.rej(2)), [
 "C: On the ingest zoom, two components are marked fixed.", P,
 "C: The contract check, which now validates and quarantines,", P,
 "C: and the registry, holding each source table's contract and its owner.", P,
 "C: Every contract is versioned: fields, types, units, and a compatibility mode. Adding an optional field is fine. Renaming, dropping or retyping a field is breaking: those records go to quarantine and the owner is paged.", P,
 "C: That covers renames, drops, type changes and missing fields. It doesn't cover a change that is compatible in shape but different in meaning. That's the push.", P,
 "C: Rejected: silent schema evolution in the lander. A renamed column becomes a new column plus nulls in the old one; every job still succeeds, and revenue drops to zero."],
 cap="C4 component zoom: the contract check and registry are fixed; breaking records are quarantined")

stage("Challenge 2 of 5 · the data delta", "A contract becomes a row, with a version", "erd-c2", [
 "C: The model grows by one table, because of this failure.", P,
 "C: Contract: the source, a version, the schema, and its compatibility mode. One row per version, so a replay can be checked against the contract that was in force when the data was written."],
 cap="Data delta, challenge 2: the contract table")

api_build("Challenge 2 of 5 · the API delta", "Every change event names its contract version", "change event", [
  ('{"source": "orders", "table": "orders",\n "op": "u", "pk": 9182,\n "lsn": 88213400117,', (), "old"),
  (' "schema_version": 8,', ("S2",)),
  (' "after": {"status": "paid", …}}', (), "old")], [
 "C: And the change event gains one field.", P,
 f"C: The contract version the record claims to follow. The check compares it with the registry before anything lands, and raw keeps it, so every row says which contract it was written under. That's {ps('S2')} at the door."],
 lang="pseudo", label="Kafka · JSON", delta=True)

push("Version 8 is compatible: amount stays a number. But the team changed it from dollars to cents. What catches that?")
S(plain("Challenge 2 of 5 · one level deeper", "Shape is a contract; meaning needs units and distributions", cards(
  ("grn", "Declared units", "Money fields carry a unit in the contract (<code>unit: cents</code>); a unit change is breaking by rule, even when the type is unchanged."),
  ("amb", "Distribution checks", "The gate compares each tier-1 input's median and sum per day with its 28-day baseline: a 100 × jump in <code>amount</code> blocks."),
  ("red", "The owner signs it", "Every contract names an owning team; their on-call is paged, and their review is required to change a unit."), cols=3)), [
 P, "C: First, units are part of the contract. A money field declares its unit, and changing it is breaking by rule, even when the type stays a number.", P,
 "C: Second, the gate checks distributions, not just counts: the median and sum per day against a twenty-eight-day baseline. A hundred-times jump in amount blocks.", P,
 "C: Third, every contract has an owning team, and a unit change needs their review. The people who can fix it are the people who get paged."])

say_slide([
 "<b>Schema change is weekly, not an incident</b>: check it at the door",
 "<b>A versioned contract per source</b>; breaking records are quarantined, the owner paged",
 "<b>Units and distributions</b> catch changes that are compatible in shape"], [
 "[+]", "V: If asked, I'd say: with a hundred sources, schema change is weekly, so we check it at the door, not at five in the morning.",
 "[+]", "V: Each source table has a versioned contract; incompatible records go to quarantine, and the source's own on-call is paged within a minute.",
 "[+]", "V: Units and distribution checks catch the changes that are compatible in shape but not in meaning.",
 "[pause: 1.0]",
 "N: That fix creates the next question: the bad data from before the fix is still in thirty published days. How do you rebuild them?"])

# ───────── Challenge 3 · re-run last month ─────────
challenge(3, T, "Re-run last month", "Finance finds that the currency-conversion table used the wrong rate source for all of November. They want November restated by Friday, and tonight's 8 a.m. deadline still stands. What do you run?",
          ["N: Challenge three is the backfill: the operation every warehouse needs and most designs leave to a script."])

stage("Challenge 3 of 5 · the trace", "A month republished a day at a time, in front of tonight", "seq-c3-backfill", [
 "C: Trace the obvious answer on V2.", P,
 "C: At eleven, an engineer starts a backfill of the conversion table for the first to the thirtieth of November.", P,
 "C: Thirty days times a hundred and forty downstream tables: four thousand two hundred tasks, queued in the shared pool.", P,
 "C: Days publish one at a time as they finish: the first to the twelfth are re-published by evening.", P,
 "C: So the November report now mixes twelve days at the new rates and eighteen at the old. Each day is whole, but the month is not.", P,
 "C: At half past midnight, tonight's tier-one run queues behind what's left,", P,
 "C: and at eight, revenue daily isn't published. One fix broke two promises."],
 q=True, red=True, cap="Challenge 3 trace: a backfill in the shared pool publishes day by day and delays tonight's tier 1")

stage("C4 level 3 · inside the Orchestrator", "Six components inside the Orchestrator container", "comp-orch", [
 "C: Open the orchestrator's C4 component view, once in full.", P,
 "C: Dataset specs in git, read by a DAG planner that turns them into one run graph.", P,
 "C: A scheduler with data-aware triggers: it watches the table catalog for commits, gets the ready tasks from the planner, and calls the quality gate after every build.", P,
 "C: Priority pools, which take the queued tasks and submit jobs to batch compute.", P,
 "C: And a backfill planner, which gets a subgraph from the planner and queues at low priority, plus the run store, where every attempt and its pinned inputs are recorded."],
 cap="C4 component view: inside the Orchestrator (shown whole before zooming)")

zoom("Challenge 3 of 5 · the break", "A backfill is just more tasks in the same pool", "backfill-break",
     strip(("case", "Naive answer", "“Clear the tasks for November and let the scheduler re-run them: it's what backfill is for.”"),
           ("case", "Break", "Same pool, same priority as tonight; each day publishes alone; inputs are read as they are now, not as they were.")), [
 "C: Zoom into the scheduling path.", P,
 "C: The priority pools are marked breaks.", P,
 "C: The naive answer: clear November's tasks and let the scheduler re-run them.", P,
 f"C: Three things break. They share a pool and a priority with tonight, which breaks {ps('L1')}. Each day publishes alone, so the month is inconsistent. And each re-run reads its inputs as they are today, not as they were, so the result isn't reproducible."],
 q=True, red=True, cap="C4 component zoom: backfill tasks share the priority pools with tonight's tier-1 run")

mech_slide(3, 5, "Backfill as a first-class, pinned, low-priority run", pid("L1") + " and " + pid("S1"),
           "Lineage subgraph, inputs pinned to snapshot IDs, a preemptible pool, one branch for all days, one fast-forward after the audit.",
           "Tier 1 waiting behind a backfill; a half-old month; non-reproducible re-runs.",
           "A second copy of the month until it publishes; a backfill may take days.", [
 "C: Mechanism three: the backfill is a first-class run, not a script.", P,
 f"C: It protects {ps('L1')} and {ps('S1')}, at the scale of a month.", P,
 "C: A backfill planner takes the lineage below the fixed table, pins every input to a snapshot ID, queues the days in a preemptible pool, commits every day to one backfill branch, and fast-forwards main once, for the whole month, after the audit.", P,
 "C: That rules out tonight waiting behind a backfill, a month that's half old and half new, and a re-run reading different inputs from the original.", P,
 "C: It costs a second copy of the month on the branch until it publishes, more metadata, and a backfill that may take two or three days."], part="Mechanism")

stage("Mechanism 3 · at protocol level", "Pinned, preemptible, published once", "seq-backfill", [
 "C: The same request, as a first-class backfill.", P,
 "C: The planner walks the lineage below the conversion table: a hundred and forty datasets. And it records the raw snapshots for each day of November.", P,
 "C: It queues thirty days at backfill priority, which tier one can preempt.", P,
 "C: Each day runs with its inputs read at the pinned snapshot IDs, so a re-run of a re-run gives the same bytes.", P,
 "C: Each day commits to one branch, b-f-fx-nov.", P,
 "C: At half past midnight, tier one preempts the pool; the backfill resumes at seven thirty.", P,
 "C: And when all thirty days pass audit, main is fast-forwarded once. November changes for every reader at the same instant."],
 cap="Backfill: lineage subgraph, pinned inputs, a preemptible pool, one branch, one fast-forward for the month")

zoom("Challenge 3 of 5 · the fix", "A backfill planner, a pool of its own, and pinned inputs", "backfill-fix",
     strip(("fixb", "Mechanism", "<code>backfill(fx_convert, 2026-11-01..30)</code> → lineage from <code>dataset_input</code> → runs with <code>input_snapshots</code> pinned, <code>kind = backfill</code>, <code>priority = low</code> → one branch → one fast-forward."),
           ("whyb", "Covers, and does not", "Corrections, logic changes, restatements, re-runs of re-runs. Not data that arrives late for a day already published: that is follow-up 1.")) + rejl(*ST.rej(3)), [
 "C: On the orchestrator zoom, the backfill planner, the pools and the run store are marked fixed.", P,
 "C: The pools, now with a backfill priority that tier one preempts,", P,
 "C: the backfill planner,", P,
 "C: and the run store, which keeps the pinned input snapshots for every run.", P,
 "C: So a backfill is a call: the table and a date range. Lineage comes from the dataset input table, every run records its pinned inputs, its kind and its priority, and the month publishes once.", P,
 "C: That covers corrections, logic changes and restatements. It doesn't cover data that arrives late for a day already published. That's follow-up one.", P,
 "C: Rejected: looping the scheduler's backfill over the shared pool. Thirty days of jobs queue in front of tonight's tier-one path, and each day publishes on its own, so the month is half old, half new."],
 cap="C4 component zoom: the backfill planner, preemptible pools and pinned runs are fixed")

stage("Challenge 3 of 5 · the data delta", "A run remembers what it read", "erd-c3", [
 "C: The run table grows, because of this failure.", P,
 "C: Input snapshots: the exact snapshot ID of every input the run read. That's what makes a re-run reproducible.", P,
 "C: And its kind, scheduled or backfill, and its priority, so the pools can tell tonight from November."],
 cap="Data delta, challenge 3: run.input_snapshots, run.kind and run.priority")

push("It's 23:50 and the backfill is still running. Tonight's tier-1 run starts at 00:30. What exactly happens?")
S(plain("Challenge 3 of 5 · one level deeper", "Tier 1 never waits: preempt, checkpoint per day, resume", cards(
  ("grn", "Preemption by priority", "At 00:30 the tier-1 pool claims its ~950 cores; running backfill jobs are stopped, not waited for."),
  ("amb", "A day is the checkpoint", "A backfill day already committed to the branch is kept; a day in progress restarts from its pinned inputs. Nothing half-written is reused."),
  ("red", "Resume after the deadline", "The backfill resumes at 07:30 and continues for a few nights; the branch publishes once, when all 30 days pass."), cols=3)), [
 P, "C: At half past midnight, the tier-one pool claims its nine hundred and fifty cores. Running backfill jobs are stopped, not waited for.", P,
 "C: A day is the checkpoint. Days already committed to the branch are kept. A day in progress restarts later from its pinned inputs, so nothing half-written is ever reused.", P,
 "C: The backfill resumes after the deadline, possibly over a few nights. Finance gets November on Friday, all at once."])

say_slide([
 "<b>A backfill is a run, not a script</b>: lineage, pinned inputs, its own priority",
 "<b>One branch, one fast-forward</b>: the month changes for every reader at once",
 "<b>Tier 1 preempts it</b>; a committed day is the checkpoint"], [
 "[+]", "V: If asked, I'd say: a backfill is a first-class run. Lineage gives the subgraph, every run pins its input snapshots, and it has its own priority.",
 "[+]", "V: Every day commits to one branch, and main is fast-forwarded once, so the month changes for every reader at the same instant.",
 "[+]", "V: Tier one preempts it, and a committed day is the checkpoint.",
 "[pause: 1.0]",
 "N: That fix creates the next question: the platform is correct and on time. Now an analyst forgets a WHERE clause."])

# ───────── Challenge 4 · an analyst scans 2 PB ─────────
challenge(4, T, "An analyst scans two petabytes", "At ten in the morning, a new analyst runs SELECT user_id, count(*) FROM events GROUP BY 1, with no date filter. What does it cost, and what happens to the other four hundred and ninety-nine?",
          ["N: Challenge four is cost: in a warehouse, the expensive incident is usually a query, not a failure."])

stage("Challenge 4 of 5 · the trace", "One query, thirteen months, every core", "seq-c4-scan", [
 "C: Trace it on V2.", P,
 "C: The analyst submits a count per user over the events table.", P,
 "C: No date filter: thirteen months, two petabytes, about thirty million files.", P,
 "C: The coordinator schedules every split,", P,
 "C: and the workers scan two petabytes, at about sixty gigabytes a second.", P,
 "C: That's about nine hours of the whole cluster, and the other four hundred and ninety-nine analysts queue behind it.", P,
 "C: Or, on an engine that prices by scan, two petabytes at five dollars a terabyte: ten thousand dollars, for one query."],
 q=True, red=True, cap="Challenge 4 trace: an unfiltered query scans 13 months: 9 hours of the cluster, or about $10,000")

stage("C4 level 3 · inside the Query engine", "Five components inside the Query engine", "comp-query", [
 "C: Open the query engine's C4 component view, once in full.", P,
 "C: The analyst submits SQL to the coordinator, which resolves the snapshot in the table catalog, parses, prunes and plans.", P,
 "C: A scan guard checks each plan's estimated bytes, using the team's spend from a cost meter, which records every finished query.", P,
 "C: Resource groups admit queries by team and schedule their splits on the workers, which read row groups from lake storage."],
 cap="C4 component view: inside the Query engine (shown whole before zooming)")

zoom("Challenge 4 of 5 · the break", "The coordinator plans anything it is given", "scan-break",
     strip(("case", "Naive answer", "“Set a query timeout of an hour.”"),
           ("case", "Break", "Nothing looks at a plan's size before it runs; every query shares one pool; nobody pays for what they scan.")), [
 "C: Zoom into the planning path.", P,
 "C: The coordinator is marked breaks: it plans whatever it's given.", P,
 "C: And the workers: they run it in one shared pool.", P,
 "C: The naive answer is a timeout of an hour.", P,
 "C: But nothing looks at a plan's size before it runs, every query competes for the same cores, and nobody sees what they spent. The cost is discovered on the invoice."],
 q=True, red=True, cap="C4 component zoom: no plan-time check, one shared pool, no attribution")

mech_slide(4, 5, "A plan-time scan guard, team pools and a cost meter", "FR4 and " + pid("L1"),
           "Required partition filters; plans over 5 TB or the team's budget rejected at plan time; a resource group per team; bytes charged to the team.",
           "One forgotten filter costing $10,000 or a morning; spend nobody owns.",
           "A reviewed exception for rare huge queries; every query tagged with a team.", [
 "C: Mechanism four: price it before it runs.", P,
 f"C: It protects FR4's cost attribution, and {ps('L1')}, because the analyst pool must never steal the night's cores.", P,
 "C: Large tables require a partition filter. The scan guard reads the planner's byte estimate and rejects any plan over a cap, five terabytes, or over the team's remaining budget. Resource groups give each team its own concurrency, and the cost meter charges processed bytes to the team.", P,
 "C: That rules out one forgotten filter costing ten thousand dollars or a morning, and spend nobody owns.", P,
 "C: It costs a reviewed exception for the rare legitimate huge query, and every query carrying a team tag."], part="Mechanism")

stage("Mechanism 4 · at protocol level", "Rejected at plan time, charged after", "seq-guard", [
 "C: The same query, with the guard.", P,
 "C: It arrives tagged with the analyst's team, growth.", P,
 "C: The coordinator plans it and asks the guard: an estimated two petabytes, with no partition filter on events.", P,
 "C: Rejected in under a second: events needs a date filter, and the cap is five terabytes. Zero bytes read, zero dollars spent.", P,
 "C: The analyst adds the last seven days.", P,
 "C: The estimate is now fifty gigabytes: within the cap and within growth's budget.", P,
 "C: It runs, and the meter charges forty-eight gigabytes to growth."],
 cap="Scan guard: a plan over the cap is rejected before it reads a byte; the finished query is charged to its team")

zoom("Challenge 4 of 5 · the fix", "A scan guard, team resource groups and a cost meter", "scan-fix",
     strip(("fixb", "Mechanism", "Required <code>dt</code> filter on facts &gt; 10 TB · reject plans &gt; 5 TB or over the team's budget · resource groups per team (concurrency, memory) · every finished query: bytes × $/TB → team."),
           ("whyb", "Covers, and does not", "Careless scans, noisy neighbours, unowned spend. Not a well-filtered query on a badly laid-out table: compaction and clustering handle that.")) + rejl(*ST.rej(4)), [
 "C: On the query zoom, the guard, the resource groups and the meter are marked fixed.", P,
 "C: The scan guard,", P,
 "C: the cost meter,", P,
 "C: and the resource groups, one per team.", P,
 "C: So: a required date filter on every fact table over ten terabytes, a five-terabyte cap and a team budget at plan time, a resource group per team, and every finished query charged as bytes times price to its team.", P,
 "C: That covers careless scans, noisy neighbours and spend nobody owns. It doesn't cover a well-filtered query on a badly laid-out table. That's compaction and clustering: half-gigabyte files sorted by country, from chapter three.", P,
 "C: Rejected: a per-query timeout. The two-petabyte query has already read one petabyte and cost five thousand dollars when it fires, and a legitimate one-hour query dies with it."],
 cap="C4 component zoom: the scan guard, team resource groups and cost meter are fixed")

api_build("Challenge 4 of 5 · the API delta", "Every statement says which team it is for", "statement", [
  ("POST /v1/statement\nX-Trino-User: ana.k", (), "old"),
  ("X-Trino-Client-Tags: team=growth", ("FR4",)),
  ("SELECT … WHERE dt >= current_date - 7", (), "old")], [
 "C: And the query contract gains one header.", P,
 "C: A team tag. A user isn't enough: analysts move between teams, and service accounts belong to none. The guard reads the team's budget from it, and the meter charges the team. That completes FR4's attribution."],
 label="HTTP · Trino protocol", delta=True)

S(tech(**ST.tech("query")), ST.say("query"))

push("Finance asks: what does this platform cost a month, and can you halve it?")
S(plain("Challenge 4 of 5 · one level deeper", "The bill, line by line, and where half of it goes", table(["Line", "Per month", "Lever", "Saves"], [
  ["storage, ~5 PB", "~$105 k", "raw older than 30 days → an infrequent-access tier (~$4/TB); expire snapshots after 7 days", "~$60 k"],
  ["analyst queries", "~$29 k", "the guard and pruning already in place; cache dashboard queries", "~$5 k"],
  ["night build, ~7,000 core-h/day", "~$17 k", "spot nodes for clean and mart (a day is the checkpoint)", "~$7 k"],
  ["Kafka and ingest", "~$10 k", "7-day retention is enough: raw is the long copy", "—"],
  ("pick", ["<b>total</b>", "<b>~$160 k</b>", "<b>storage is two thirds of the bill</b>", "<b>~$72 k ≈ 45 %</b>"])], "bt xs mx") +
  line("Trade-off said aloud: a month's restatement now reads ~250 TB from the colder tier: a retrieval fee of a few thousand dollars, a few times a year.", "a")), [
 P, "C: The bill, line by line. All figures illustrative. Storage: five petabytes at about a hundred and five thousand a month. Raw older than thirty days moves to an infrequent-access tier at about four dollars a terabyte, and old snapshots expire after seven days. That saves about sixty thousand.", P,
 "C: Analyst queries, about twenty-nine thousand. The guard and pruning are already in; caching the dashboards' repeated queries saves a little more.", P,
 "C: The night build, about seventeen thousand. Spot nodes for clean and mart builds, because a day is already the checkpoint: about seven thousand saved.", P,
 "C: Kafka and ingest, about ten thousand: seven days is enough, since raw is the long copy.", P,
 "C: About a hundred and sixty thousand a month, two thirds of it storage. The levers save about seventy-two thousand, forty-five percent.", P,
 "C: And the trade-off, said aloud: restating a month now reads two hundred and fifty terabytes from the colder tier, a retrieval fee of a few thousand dollars, a few times a year. Worth it."])

say_slide([
 "<b>The expensive incident is a query</b>: price it at plan time, not on the invoice",
 "<b>Required partition filters, a scan cap, team pools</b>, and bytes charged to a team",
 "<b>Storage is two thirds of the bill</b>: tier raw, expire snapshots, spot builds"], [
 "[+]", "V: If asked, I'd say: in a warehouse, the expensive incident is usually a query. So we price it at plan time, not on the invoice.",
 "[+]", "V: Large tables require a partition filter, a scan guard caps plans by bytes and by the team's budget, each team has its own pool, and every query is charged to a team.",
 "[+]", "V: And storage is two thirds of the bill: tier old raw, expire snapshots, and run builds on spot nodes.",
 "[pause: 1.0]",
 "N: That fix creates the last question: every check passes, every task is green, and finance still finds a number short."])

# ───────── Challenge 5 · all green, but the number is short ─────────
challenge(5, T, "All green, but the number is short", "Monday: every task succeeded, every check passed, revenue_daily published at 06:50. On Tuesday, finance finds EU revenue twelve percent short. Your dashboards were green all night. How did it happen, and how would you have known by 5 a.m.?",
          ["N: Challenge five is observability: a pipeline can be on time, audited, and still incomplete."])

stage("Challenge 5 of 5 · the trace", "Inputs “ready”, audit inside tolerance, data incomplete", "seq-c5-short", [
 "C: Trace it on V2.", P,
 "C: At twenty to eleven on Sunday night, one of eight Kafka partitions for orders stalls.", P,
 "C: The lander keeps committing raw hours from the other seven.", P,
 "C: At one, every hour of the fourth exists, so the orchestrator says inputs are ready.", P,
 "C: It asks the gate to audit revenue daily.", P,
 "C: Volume is twelve percent down against the baseline, inside the twenty percent tolerance, because it's a Sunday.", P,
 "C: At six fifty it's published, with EU revenue twelve percent short.", P,
 "C: Every task is green, and finance finds it on Tuesday. Hours existing isn't the same as hours complete."],
 q=True, red=True, cap="Challenge 5 trace: a stalled partition; every hour “exists”; the audit tolerance hides 12 %")

mech_slide(5, 5, "Completeness from watermarks, and a projected finish", pid("L1") + " and " + pid("L2"),
           "Raw commits record per-partition watermarks; a day is complete when the minimum passes midnight. The SLA monitor projects each tier-1 finish from p90s and pages early.",
           "Publishing an incomplete day; finding a late chain at 08:01.",
           "A day waits for its slowest partition; p90s per dataset; owners on call.", [
 "C: Mechanism five: measure completeness and time, not task status.", P,
 f"C: It protects {ps('L1')} and {ps('L2')}.", P,
 "C: Every raw commit records each source partition's watermark: the latest change time it has fully landed. A day is complete only when the minimum watermark passes midnight. And an SLA monitor projects each tier-one table's finish from the ninetieth-percentile durations of its remaining path, and pages the owner the moment the projection passes the deadline.", P,
 "C: That rules out publishing a day before it's complete, and discovering a late chain at one minute past eight, when nothing can save it.", P,
 "C: It costs a day waiting for its slowest partition, keeping duration percentiles per dataset, and owners who are on call."], part="Mechanism")

stage("Mechanism 5 · at protocol level", "Not complete at 22:40, projected late at 05:00", "seq-watermark", [
 "C: The same Sunday, with watermarks.", P,
 "C: Each raw commit records watermarks: partition five at twenty to eleven, the others at one minute to midnight.", P,
 "C: The SLA monitor asks the orchestrator, which sees every catalog commit: is orders complete for the fourth?", P,
 "C: The minimum watermark is twenty to eleven.", P,
 "C: Not complete, so revenue daily may not start, whatever files exist.", P,
 "C: The remaining tier-one path takes three point one hours at the ninetieth percentile.", P,
 "C: Starting at five or later, the projected finish is eight thirty-five, past eight.", P,
 "C: So at five, the owner is paged: projected eight thirty-five, orders partition five stalled. Three hours earlier than eight oh one.", P,
 "C: And the status API already says late, as of the third, with the reason attached. Every reader knows before they read."],
 cap="Watermarks gate completeness; the projected finish from p90 durations pages the owner at 05:00")

stage("Challenge 5 of 5 · the C4 delta", "V3 adds the SLA monitor", "v3", [
 "C: Version three adds the last container.", P,
 "C: The SLA monitor. It reads runs, their durations and the source watermarks from the orchestrator, which already watches every catalog commit. It gates completeness, projects finishes, sets freshness labels, and pages owners."],
 vtag="V3", cap="V3: adds the SLA monitor (completeness from watermarks, projected finish, freshness labels)")

stage("Challenge 5 of 5 · the data delta", "Completeness and duration become columns", "erd-c5", [
 "C: The model's last delta, because of this failure.", P,
 "C: The source's watermark: the latest change time fully landed, per source. It's what complete means.", P,
 "C: And on the dataset, its ninetieth-percentile duration in minutes, so the monitor can project a finish without guessing."],
 cap="Data delta, challenge 5: source.watermark and dataset.p90_minutes")

api_build("Challenge 5 of 5 · the API delta", "Every spec names who is paged", "dataset spec", [
  ("dataset: mart.revenue_daily\n...\ndeadline: \"08:00 UTC\"", (), "old"),
  ("owner: finance-data-oncall", ("L2",))], [
 "C: And the spec gains its last field.", P,
 f"C: An owner: the on-call rotation paged when the projection passes the deadline, or when a blocking check fails. That's {ps('L2')}: a late table is announced to someone who can act."],
 lang="pseudo", label="YAML", delta=True)

S(tech(**ST.tech("sla")), ST.say("sla"))

S(plain("Challenge 5 of 5 · SLIs", "Four signals that measure what readers actually get", cards(
  ("grn", "1 · Tier-1 on time", "Share of tier-1 tables published by 08:00, per day; SLO 99 %. Paged on the <b>projection</b>, not the miss."),
  ("grn", "2 · Completeness", "Minimum source watermark per day vs midnight; a day not complete by 01:30 pages the source's owner."),
  ("grn", "3 · Blocked publishes", "Blocking-check failures per tier-1 table per week; each one has an owner and a reason."),
  ("grn", "4 · Freshness at read", "Share of dashboard reads that show a <code>late</code> banner: what readers saw, not what tasks did."), cols=2) +
  rejl(*ST.rej(5))), [
 "C: Four service-level indicators replace task status.", P,
 "C: First, tier one on time, per day, with a ninety-nine percent objective. Paged on the projection, not on the miss.", P,
 "C: Second, completeness: the minimum source watermark against midnight. A day not complete by one thirty pages the source's owner.", P,
 "C: Third, blocked publishes per tier-one table per week, each with an owner and a reason.", P,
 "C: Fourth, freshness at read: the share of dashboard reads that showed a late banner. That's what readers experienced.", P,
 "C: Rejected: alerting on task failure at one minute past eight. A task that succeeds on seventy percent of the day is green, and a late chain is found after the deadline it could have been saved from."])

S(plain("Challenge 5 of 5 · symptom pairs", "One metric is an alert; a pair is a diagnosis", table(["Symptom A", "Paired with symptom B", "Cause and first action"], [
  ["projected finish > 08:00", "one source's watermark stalled", "a stalled connector partition: restart it, page the source owner"],
  ["projected finish > 08:00", "all watermarks on time; one job's runtime 2 × p90", "data skew or a bad deploy: roll back, or give the job more cores"],
  ["blocking check failed", "contract quarantine non-empty for that source", "a source change: the owner publishes a contract; replay"],
  ["blocking check failed", "no quarantine; inputs complete", "a real-world anomaly or a logic bug: owner reviews, then publish or fix"],
  ["dashboard late banners up", "all tier-1 published on time", "a dashboard pinned to an old snapshot ID: fix the dashboard query"]], "bt xs mx")), [
 "C: Pair the symptoms, so the page carries a diagnosis.", P,
 "C: Projected late with one source's watermark stalled: a stuck connector. Restart it and page the source.", P,
 "C: Projected late with every watermark on time but one job running twice its usual time: skew or a bad deploy.", P,
 "C: A blocked check with records in quarantine: a source change. The owner publishes a contract and we replay.", P,
 "C: A blocked check with no quarantine and complete inputs: a real anomaly or a logic bug. The owner decides.", P,
 "C: And late banners while everything published on time: a dashboard pinned to an old snapshot."])

push("The monitor is green and every watermark passed midnight, yet an analyst finds 2 % of orders missing from raw. How?")
S(plain("Challenge 5 of 5 · one level deeper", "Watermarks prove “nothing is still coming”; only a count proves “nothing was lost”", cards(
  ("grn", "How 2 % goes missing", "A CDC connector restarted from a bad offset and skipped a range of the log; the watermark kept advancing."),
  ("amb", "Daily reconciliation", "Every morning, per source table: row count and a hash of keys per day, at the source replica vs in raw. A gap > 0.01 % pages the owner."),
  ("red", "Repair is a backfill", "Re-snapshot the missing range from the source into raw, then challenge 3's backfill republishes the affected days once."), cols=3)), [
 P, "C: Watermarks prove nothing is still coming. They don't prove nothing was lost. A connector restarted from a bad offset can skip a range of the log while its watermark keeps advancing.", P,
 "C: So every morning, per source table, we reconcile: the row count and a hash of the keys per day at the source replica, against raw. A gap over a hundredth of a percent pages the owner.", P,
 "C: And repair is challenge three's backfill: re-snapshot the missing range from the source into raw, and republish the affected days once."])

say_slide([
 "<b>Green tasks are not complete data</b>: completeness is a watermark, not a file",
 "<b>Project the finish from p90 durations</b> and page at 05:00, not at 08:01",
 "<b>Reconcile counts with the source daily</b>: a watermark can't prove nothing was lost"], [
 "[+]", "V: If asked, I'd say: green tasks are not complete data. A day is complete when every source partition's watermark has passed midnight, not when its files exist.",
 "[+]", "V: The SLA monitor projects each tier-one finish from ninetieth-percentile durations and pages the owner at five, not at one minute past eight.",
 "[+]", "V: And a daily reconciliation of counts against the source catches what a watermark can't: data that was skipped, not delayed.",
 "[pause: 1.0]"])
