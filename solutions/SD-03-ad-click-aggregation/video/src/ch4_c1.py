from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 6   # challenges

# ───────── Challenge 1 · freshness: Lambda, Kappa, and one code run twice ─────────
challenge(1, T, "An hour is too late", "Advertisers want to see a campaign's spend within ten seconds, and budget pacing needs it to stop campaigns. Your V1 answers in two days. Now what?",
          ["N: Challenge one is the freshness requirement, held back on purpose. It decides the shape of the whole design, and it's where Lambda and Kappa come up. The grade is for knowing what each one costs, not for naming them."])

stage("Challenge 1 of 6 · the case", "A budget spent at 20:07, seen on Wednesday", "seq-c1-case", [
 "C: The case, as a sequence.", P,
 "C: At twenty hundred, campaign forty-two starts, with a fifty-thousand-dollar daily budget.", P,
 "C: At twenty-oh-seven, a sports break: the budget is already spent.", P,
 "C: Budget pacing asks for the campaign's spend so far.", P,
 "C: Version one's answer: the last final hour is Monday at nineteen hundred.", P,
 "C: So pacing keeps buying, for two days, an overspend nobody sees.", P,
 "C: The advertiser opens the dashboard: how is tonight going?", P,
 "C: Nothing until Wednesday at twenty-one hundred."],
 q=True, red=True, cap="Challenge 1 case: V1 answers spend questions two days late")

stage("Challenge 1 of 6 · the break", "V1 cannot answer in ten seconds", "v1-break", [
 "C: Version one, with the problem marked.", P,
 f"C: The billing job only runs when an hour is closed, forty-eight hours later. That protects {ps('S3')}, but it can never meet {ps('L2')}: ten seconds."],
 cap="V1: the billing job is hourly by design")

S(plain("Challenge 1 of 6 · the options", "Five ways to be fast and exact, before picking one", table(["Approach", "Fresh", "Exact, replayable", "Fails when"], [
  ["A · a counter per event in a database", "yes", "no", "30 M writes a second; every retry counts (estimate 1)"],
  ["B · batch only, over the lake (V1)", "no", "yes", "the dashboard is two days behind"],
  ["C · Lambda: a speed layer and a batch layer", "yes", "yes", "runner-up R1: next"],
  ["D · Kappa: the stream's result is the bill", "yes", "partly", "runner-up R2: after R1"],
  ["E · one aggregation code, run twice", "yes", "yes", "to be earned: after R1 and R2"]], "bt xs mx")), [
 "C: Five ways to be both fast and exact. I'll go fast on the two that fail on one obvious axis, and slow on the two an interviewer would actually argue for.", P,
 "C: A, a counter per event in a database: estimate one already ruled it out, and every retry counts.", P,
 "C: B is version one: exact, and two days behind.", P,
 "C: C, Lambda, from primer A: a speed layer for now and a batch layer for truth. It works, and it's what many real systems did for years. Runner-up one.", P,
 "C: D, Kappa: one stream job, and its result is the bill. Runner-up two.", P,
 "C: E, one aggregation code, run twice. I won't assert it. Let me earn it against Lambda and Kappa first."])

runner_up(1, ST.runner(1, "R1"), dict(
  view=[
 "C: Runner-up one, Lambda, drawn on the same board.", P,
 "C: Version one, exactly where we left it: the batch layer is already there. The billing job is Lambda's batch layer.", P,
 "C: Lambda adds a speed layer: a stream job on the same log, writing a realtime view.", P,
 "C: Coloured: the stream job, the speed layer, with its own code.", P,
 "C: The live store, its realtime view.", P,
 "C: And the reporting API, which now merges the two: batch view for closed hours, realtime for the rest."],
  how=[
 "C: How it works, step by step.", P,
 "C: Every event goes to the speed layer as it arrives.", P,
 "C: It counts incrementally, in seconds, and deduplicates over a short window.", P,
 "C: The batch layer takes each closed hour as files,", P,
 "C: and recomputes from scratch, with exact dedup over the whole hour.", P,
 "C: A query takes closed hours from the batch view,", P,
 "C: and the hours since from the realtime view.", P,
 "C: And merges them. It's correct, today."],
  breaks=[
 "C: Where it breaks. Not today: over time.", P,
 "C: In March, product changes a rule: two clicks on one impression within thirty seconds bill once.", P,
 "C: The batch team ships it in code B, in SQL, on the third of March.", P,
 "C: The stream team ships it in code A, in Java, three weeks later.", P,
 "C: For three weeks, live runs one point eight percent above the bill.", P,
 "C: The advertiser sees ten thousand one hundred and eighty dollars live on Tuesday,", P,
 "C: and ten thousand final on Thursday.", P,
 "C: Spend went down? Is that a bug or a rule? With two codebases, nobody can say without reading both.", P,
 "C: And the rule most likely to drift is dedup, which estimate five priced at three hundred and seventy-five million dollars a month. Two implementations of the money rule is the failure."],
  keeps=[
 "C: So what does the pick keep from Lambda?", P,
 "C: Two runs over one log: a fast one for people and an exact one for money, and the exact one has the last word.", P,
 "C: What it adds: one codebase. The same operators, run streaming and in batch mode. A difference between live and final is then always data, lateness or the dedup window, never logic."]))

runner_up(1, ST.runner(1, "R2"), dict(
  view=[
 "C: Runner-up two, Kappa, on the same board. Lambda's drawing is erased.", P,
 "C: The log, the collector, the API, the live store, and the billing tables, where they were. The lake and the billing job are gone: Kappa has no batch.", P,
 "C: One stream job, the only code.", P,
 "C: Coloured: the stream job, which writes the dashboard's minutes and the bill.", P,
 "C: And the billing tables, now written directly by the stream."],
  how=[
 "C: How it works, from primer A.", P,
 "C: Events flow from the log, continuously.", P,
 "C: One job keeps dedup state and an event-time window per ad and hour.", P,
 "C: When the watermark passes the end of the hour plus its allowed lateness, the hour is written to the billing tables.", P,
 "C: To fix a bug, version two of the job starts from the oldest offset,", P,
 "C: replays everything still in the log,", P,
 "C: writes a second table, and the readers switch. One codebase, and it's elegant."],
  breaks=[
 "C: Where it breaks. On the bill, three ways.", P,
 "C: First, state. To be exact, every hour must stay open long enough to catch late events and repeats: forty-eight hours. Estimate three: sixty-nine terabytes of seen IDs, kept by a stream.", P,
 "C: And the moment an hour's window closes, its state is dropped.", P,
 "C: Second, lateness: on Wednesday at six, the offline phone delivers three hundred impressions from Tuesday afternoon.", P,
 "C: The window is gone. Drop them, and under-bill? Or edit a bill that was sent?", P,
 "C: Third, finance asks for October, re-run bit for bit.", P,
 "C: The log keeps three days. And a stream's result depended on what had arrived when the watermark passed: a different arrival order gives a different answer.", P,
 f"C: A bill must be a pure function of a pinned input. {ps('S3')}. A stream's output isn't. Kappa's lesson is right; its bill is not."],
  keeps=[
 "C: What does the pick keep from Kappa?", P,
 "C: One implementation of the counting rules, and the log as the source of truth every number comes from.", P,
 "C: What it adds: a bounded second run over each closed hour, read from a pinned lake snapshot. Exact dedup over the whole hour without forty-eight hours of state, and the same rows bit for bit on every re-run."]))

mech_slide(1, T, "One aggregation, run twice", pid("L2") + " fresh, without giving up " + pid("S3"),
           "The same aggregation code runs twice over the same immutable log: streaming for the dashboard, then in batch mode over each closed hour, read from a pinned snapshot, for the bill.",
           "A fast number that disagrees with the bill forever; two codebases that drift; a bill that depends on arrival order.",
           "Computing twice; the bill still waits 48 hours; a live number that can move.", [
 "C: Now the mechanism, earned: one aggregation, run twice.", P,
 f"C: It protects {ps('L2')}, without giving up {ps('S3')}.", P,
 "C: The same aggregation code runs twice over the same immutable log. Streaming, for the dashboard. Then, in batch mode, over each closed hour read from a pinned snapshot, for the bill.", P,
 "C: It rules out a fast number that disagrees with the bill forever, two codebases that drift, and a bill that depends on the order things arrived in.", P,
 "C: It costs computing twice, a bill that still waits forty-eight hours, and a live number that can move. The dashboard has to say so."], part="Mechanism")

key("The one-line version", "<em>Kappa in code, Lambda in time</em>: one codebase, run twice over one log. The stream is a preview; the batch run over a pinned snapshot is the bill.", [
 "V: Kappa in code, Lambda in time. One codebase, run twice over one log. The stream is a preview; the batch run over a pinned snapshot is the bill.", "[pause: 0.8]"])

stage("Challenge 1 of 6 · the fix", "A live aggregator and a live store, on the same log", "v2", [
 "C: Version two. Everything from version one stays exactly where it was.", P,
 "C: New: a live aggregator. A stream job on the same log, with the same aggregation code as the billing job. It counts by the minute and fires early.", P,
 "C: New: a live store, holding live minutes. The API now reads open hours from it, and closed hours from the billing tables, and always says which."],
 vtag="V2", cap="V2: the live path added; V1's boxes do not move")

stage("Flow · FR2 on V2", "An impression, from the phone to the dashboard", "flow-live", [
 "C: The live path, numbered.", P,
 "C: One: the SDK posts a batch.", P, "C: Two: the collector appends it and answers two-oh-two.", P,
 "C: Three: the live aggregator consumes it.", P, "C: Four: it upserts minute rows, early every two seconds, final when the watermark passes.", P,
 "C: Five: the advertiser opens a dashboard.", P, "C: Six: the API queries the live store. About six and a half seconds end to end, inside the budget."],
 cap="V2 live path: inside the 10 s budget")

stage("Challenge 1 of 6 · the ERD delta", "live_minute: what the live path stores", "erd-c1", [
 "C: The live path needs one new table, in the live store.", P,
 "C: Live minute: campaign, ad and minute as the key, impressions and clicks. That's all for now. Notice it has no version yet. Challenge two will show why it needs one."],
 cap="ERD delta, challenge 1: live_minute")

# ═════════ the live aggregator, one level down, from three angles ═════════
stage("C4 level 3 · the live aggregator", "Angle one: its components, what each one does", "comp-stream", [
 "C: Now the stream job one level down, because Flink is the next word the interviewer will push on. I'll show it from three angles: what its parts do, how it runs in parallel, and how it survives a crash. Angle one, the components.", P,
 "C: A Kafka source reads the event log's partitions; its position, the offsets, is part of every checkpoint.", P,
 "C: A time assigner gives every event its event time and produces the watermarks from primer B.", P,
 "C: A deduplicator remembers the event IDs it has seen, and the checkpoints keep that state, with the offsets.", P,
 "C: A combiner sums per ad for one second, and the window counter counts per ad and minute, with early firings.", P,
 "C: And a store sink writes versioned rows into the live store. The next challenges each mark two or three of these boxes."],
 cap="C4 component view: the live aggregator, from the event log to the live store")

S(dia("The live aggregator · as a parallel dataflow", "Angle two: where the work runs, and where the network is", "flink-jobgraph",
      cap="The job graph: five hundred and twelve parallel subtasks per operator, two network shuffles by key"), [
 "C: Angle two: the same job as Flink actually runs it. Every operator runs as many parallel subtasks.", P,
 "C: Five hundred and twelve source subtasks, two partitions each. The time assigner is chained to the source: same thread, no network hop.", P,
 "C: Then the first shuffle: key by event ID. The network moves each event to the subtask that owns its ID, by hash. So all copies of one event meet one deduplicator, whichever partition they came from.", P,
 "C: Five hundred and twelve dedup subtasks, each with its own RocksDB state: one and a half gigabytes, estimate three. The combiner is chained to it, summing what that subtask has for one second.", P,
 "C: The second shuffle: key by ad and minute. Now every partial sum of one ad-minute meets one window subtask.", P,
 "C: Five hundred and twelve window counters, firing early every two seconds, and finally on the watermark.", P,
 "C: Then sixty-four sink subtasks write to ClickHouse in batches. Fewer, because the store prefers fewer, larger inserts.", P,
 "C: So two network shuffles, both by key, and everything else in one thread. When an interviewer asks where the cost is, it's those two arrows."])

stage("The live aggregator · checkpoints", "Angle three: how it survives a crash", "seq-checkpoint", [
 "C: Angle three: a crash. This is what “exactly-once” means inside Flink, precisely.", P,
 "C: Every thirty seconds the checkpoint coordinator injects a barrier, number forty-two eleven, into every source.", P,
 "C: The source records where it is: partition three-eleven at offset eighty-one nine seventy-six.", P,
 "C: The barrier flows downstream behind the records before it, like a marker in the stream.", P,
 "C: When it reaches the deduplicator, that operator snapshots its RocksDB state to the checkpoint store. Incrementally: only new files.", P,
 "C: Every subtask acknowledges.", P,
 "C: Checkpoint forty-two eleven is complete: the state of every operator and the offsets of every source, as one consistent cut.", P,
 "C: Now a crash, at offset eighty-one nine ninety.", P,
 "C: Restore: every operator's state from forty-two eleven, and every source rewound to its offsets in forty-two eleven.", P,
 "C: Records from nine seventy-six to nine ninety are replayed. The state had not seen them, so it counts each exactly once. State is exactly-once.", P,
 "C: But output is not. The sink may already have written a minute from those records, and will write it again. So the store must replace a row, never add to it. That's challenge two's push."],
 cap="A Flink checkpoint: a barrier, a snapshot of state and offsets together, and a restore that rewinds both")

S(tech(**ST.tech("stream")), ST.say("stream"))

# ═════════ the same code in batch mode: the billing run ═════════
stage("C4 level 3 · the billing job", "Inside the billing job: the same operators, bounded", "comp-billing", [
 "C: The other half: the billing job, one level down. The same Flink code, in batch mode.", P,
 "C: An hour closer decides when hour H is complete, and a reader scans exactly that hour from the lake.", P,
 "C: Exact dedup keeps the first copy of each ID over the whole hour, and the invalid filter drops what the fraud system flagged.", P,
 "C: Price and sum turns events into money, in integer micros, and the writer commits the hour to the billing tables as a new version.", P,
 "C: An adjuster turns a new version into an adjustment line for invoicing, and a reconciler checks the live numbers against the final ones. Those two matter in challenges five and six."],
 cap="C4 component view: the billing job, from the event lake to the billing tables")

S(plain("Flink batch mode", "The same job, run over a bounded input", table(["", "Streaming (the live aggregator)", "Batch mode (the billing job)"], [
  ["<b>input</b>", "Kafka: unbounded", "Iceberg: hour H at snapshot S, bounded"],
  ["<b>time</b>", "watermark = latest − 2 min; early firings", "all data present: the watermark jumps to +∞ at the end; each window fires once"],
  ["<b>dedup</b>", "keyed state, 10-minute lifetime", "the whole hour: first row per ID, by partition and offset"],
  ["<b>shuffles</b>", "pipelined over the network", "blocking: sorted and spilled to disk, stage by stage"],
  ["<b>failure</b>", "restore a checkpoint, rewind offsets", "re-run the failed stage from its inputs"],
  ["<b>output</b>", "versioned rows every 2 s", "one Iceberg commit: version v of hour H"]], "bt xs mx")), [
 "C: So what does batch mode mean? The same operators, the same code, with a bounded input. Row by row.", P,
 "C: Input: instead of Kafka, never ending, it reads hour H from the lake at snapshot S. It has an end.", P,
 "C: Time: all data is present, so no guessing. At the end of the input the watermark jumps to infinity, and every window fires exactly once, final. No early firings.", P,
 "C: Dedup: over the whole hour, not ten minutes. Keep the first row per ID, ordered by partition and offset, which, thanks to the key, is the same row on every run.", P,
 "C: Shuffles: instead of streaming records over the network, each stage sorts and spills to disk, then the next reads it. Slower per record, far cheaper for a big bounded input.", P,
 "C: Failure: no checkpoints. A failed stage simply re-runs from its inputs, because the inputs don't change.", P,
 "C: And output: one Iceberg commit, version v of the hour. That's the whole difference. One codebase, two execution modes."])

stage("Flink batch mode · one billing run", "Hour 14:00 of 22 November, from close to commit", "seq-batch-run", [
 "C: One billing run, step by step.", P,
 "C: Forty-eight hours after the hour, hour fourteen hundred of the twenty-second closes.", P,
 "C: The closer writes a manifest: events snapshot ninety-one twenty, rate card thirty-one, invalid list seventy-seven.", P,
 "C: The reader reads every file of hour fourteen hundred in that snapshot. A bounded input.", P,
 "C: The same dedup operator keeps the first row per ID over the whole hour.", P,
 "C: At the end of the input the watermark jumps to infinity, and each window fires once.", P,
 "C: Hour totals, in integer micros.", P,
 "C: The writer commits version one with its manifest: one Iceberg snapshot.", P,
 "C: Run it again with the same manifest, today or in March, and you get the same rows, bit for bit. No wall clock in the code, integers not floats, a sort before every reduce."],
 cap="One billing run: a manifest pins the input; the batch job's output is one commit")

push("Hour 14:00's live total and its final total differ by 0.4 %. Which one is right, and why do they differ?")
S(plain("Challenge 1 of 6 · one level deeper", "The final is right by definition; the gap is data, never logic", cards(
  ("amb", "Late events", "Live stops at 1 h of lateness; the bill waits 48 h. The final is higher by what came late."),
  ("amb", "Repeats after 10 min", "Live forgets IDs after 10 minutes; the bill dedups the whole hour. The final is lower by those."),
  ("grn", "One codebase", "No rule can differ between the two runs, so the gap has only these causes, and the reconciler watches its size: challenge 6."), cols=3) + rejl(*ST.rej(1))), [
 "C: The final is right, by definition: it's the bill. The question is why they differ, and with one codebase there are only two reasons.", P,
 "C: Late events. The live path lets go after an hour; the bill waits forty-eight. The final is higher by what came late.", P,
 "C: Repeats after ten minutes. The live path forgets an ID after ten minutes; the bill deduplicates the whole hour. The final is lower by those.", P,
 "C: No rule can differ between the runs, because there is one implementation. So the gap is explained by data, and its size is something we watch. Challenge six alerts above half a percent.", P,
 "C: Which is exactly why Lambda stays rejected: with two codebases, this gap would have a third cause, the logic, and nobody could tell which."])

say_slide([
  "One aggregation, run twice over one log: streaming for a provisional dashboard, batch mode over a pinned snapshot for the bill.",
  "Lambda's two codebases drift; Kappa's bill needs 48 h of state and isn't reproducible.",
  "The live number converges to the final one, and says which one it is."], [
 P, "V: If asked, I'd say: one aggregation, run twice over one log. Streaming for a provisional dashboard within ten seconds, and the same code in batch mode over a pinned snapshot of each closed hour, for an exact, reproducible bill.", P,
 "V: Lambda gives you that, with two codebases that drift. Kappa gives you one codebase, but a bill that needs forty-eight hours of state and depends on arrival order.", P,
 "V: The dashboard says which number you are looking at, and the fast one converges to the final one.", "[pause: 1.0]",
 "N: That fix creates the next question: two runs over a log that contains repeats. Who removes them?"])
