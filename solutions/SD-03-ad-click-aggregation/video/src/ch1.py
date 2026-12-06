from dsl import *
P = "[+]"

title_slide("SD-03 · Staff reference solution", "Ad clicks &amp; impressions:<br>live counts and exact billing",
  ["25 T ads/month", "30 M events/s peak", "live in 10 s", "final in 48 h"], "A system design round, derived step by step · L6 / L7", [
 "N: S-D three. Design the system that counts ad impressions and clicks, at Staff level.", "[pause: 1.2]"])

# ───────────────────────── 1 · prompt, clarifying questions, C4 context ─────────────────────────
chapter(1, "Prompt, questions and context", 0, "Count ad events that are money", [
 "C: Counting clicks sounds like n equals n plus one. It is one of the most asked questions at Google and Meta, because at thirty million events a second the hard part is not counting fast. It is counting once, in the right hour, and being able to prove it."])

S(plain("Before you watch", "What this video assumes, and what it explains", cards(
  ("", "Assumed", "C4 diagrams. SQL. What a Kafka topic, a partition and a consumer group are. JSON over HTTPS."),
  ("grn", "Explained here", "Batch and stream jobs, Lambda and Kappa (primer A); event time, server time and watermarks (primer B), both at the end of chapter 1. The Kafka log, Iceberg and Flink each get a one-level-down section where the design first needs them. Theory: <code>theory/15-stream-processing-time.md</code>."))), [
 "C: Before we start: what this video assumes, and what it explains.", P,
 "C: Assumed: C4 diagrams, SQL, and the basic words of Kafka: a topic, a partition, a consumer group. JSON over HTTPS.", P,
 "C: Explained here: two ideas the whole design leans on. First, batch jobs and stream jobs, and the two classic ways to combine them, Lambda and Kappa. Second, the three clocks an event has, and the watermark. Each gets a short primer at the end of this chapter, before any number uses it. And the three pieces of technology an interviewer will drill into, the Kafka log, the Iceberg lake and the Flink job, each get their own one-level-down section at the moment the design first needs them."])

qs("Interviewer · the prompt", "“Design the system that counts ad impressions and clicks. Advertisers watch their numbers live on a dashboard, and they are billed on the hourly totals.”", [
 "I: Design the system that counts ad impressions and clicks. Advertisers watch their numbers live on a dashboard, and they are billed on the hourly totals.", "[pause: 1.5]"])

S(dia("Why it is harder than it looks", "One hour's number, three times", "tension",
      chip=chips("fast and provisional", "exact and billed", "corrected, never edited"), cap="One hour of one campaign: live, final, corrected"), [
 "C: Here is the hook, as one picture: the same hour of one campaign has three numbers.",
 "C: Ten seconds in, the live number: fast and provisional, because duplicates and late events are still arriving. At forty-eight hours, the final number: exact, and invoiced. Nine days later fraud invalidates two percent, and a third number must become an adjustment, never an edit.",
 "C: The whole design is about producing all three from one source, and saying which one you are looking at."])

S(plain("Before the design", "What this question grades", table(["Axis", "Weak signal", "Strong signal"], [
  ["<b>Requirements</b>", "“Count clicks”, one number for everything", "Asks which numbers are money, how late events arrive, who can invalidate them"],
  ["<b>Correctness</b>", "<code>n = n + 1</code>; “exactly-once” by name", "IDs minted at the source; dedup; event time; replace, never increment"],
  ["<b>Trade-offs</b>", "Lambda or Kappa, recited", "One aggregation code run twice, and what each run gives up"],
  ["<b>Depth</b>", "Stops at “Kafka and Flink”", "Partitions and replicas, watermarks, keyed state, checkpoints, snapshots"],
  ["<b>Operations</b>", "CPU and consumer lag", "Conservation checks, live against final, canaries, an audit trail"]], "bt xs sig") +
  grade("The bill is the product; the dashboard is a preview of it.")), [
 "N: What this question grades.", P,
 "N: Requirements: which numbers are money, and who can take them back.", P,
 "N: Correctness: an ID minted at the source, event time, numbers replaced rather than incremented.", P,
 "N: Trade-offs: not Lambda or Kappa recited, but what you run twice, and what each run gives up.", P,
 "N: Depth: when the interviewer says Kafka, how many partitions and why. When they say Flink, what a checkpoint holds and what a watermark is.", P,
 "N: Operations: checks on the numbers, because lag and CPU stay green while the count is wrong.", P,
 "C: And the rule I'll keep for the whole round: the bill is the product. The dashboard is a preview of it, and must say so."])

key("The thesis", "Count once, from <em>one log</em>, with <em>one piece of code run twice</em>: fast and provisional for the dashboard, exact and pinned for the bill. Never increment what you can recompute: <em>replace</em> it.", [
 "V: Count once, from one log, with one piece of code run twice: fast and provisional for the dashboard, exact and pinned for the bill. Never increment a number you can recompute. Replace it.", "[pause: 1.0]"])

S(plain("Requirements · the scale line", "Three numbers every estimate starts from", '<div class="tiles" style="--n:3">'
  '<div class="tile blue"><b>25 T · 250 B</b><span>impressions · clicks a month</span></div>'
  '<div class="tile"><b>6 months</b><span>of raw events kept: ~150 trillion</span></div>'
  '<div class="tile red"><b>30 M/s</b><span>evening peak; one ad at 2 M/s</span></div></div>' +
  line("Size for the peak, not the average: 30 M/s, and one ad at 2 M/s.", "a")), [
 "C: The interviewer gives me the scale, and I write it down first.", P,
 "C: Twenty-five trillion impressions and two hundred and fifty billion clicks a month. A one percent click-through rate.", P,
 "C: Raw events are kept six months, about a hundred and fifty trillion of them.", P,
 "C: And the peak: thirty million events a second in the evening, three times the average. Inside it, one prime-time ad during a sports break takes two million impressions a second on its own.", P,
 "C: So I size for the evening peak, not the average: thirty million a second, and one ad at two million."])

def clar(n, q, a, ask, ans, so):
    S(f'<div class="who">Clarifying question {n} of 5</div><div class="qq">{q}</div><div class="ans">{a}</div>',
      ["C: " + ask, P, "I: " + ans, "C: " + so], cls="qs")

clar(1, "How fresh must the dashboard be?", "Within about 10 seconds. The bill: hourly totals, final within two days.",
     "How fresh does the dashboard have to be, and the bill?", "Within about ten seconds for the dashboard. The bill is hourly totals, final within two days.",
     "So two clocks. If someone asks for sub-second, I'd ask back: for one headline number, maybe; for slicing by country and hour, it costs a different system.")
clar(2, "Which numbers have to be exact?", "The bill: exact and auditable. The dashboard may be slightly off, but it must converge to the bill.",
     "Which numbers have to be exact?", "The bill: exact, and auditable. The dashboard can be slightly off, but it has to converge to the bill.",
     "That sentence is the design. One exact run for money, one fast run for people, and the fast one never disagrees for long.")
clar(3, "Do events arrive twice, or late?", "SDKs retry. Phones buffer offline for hours, sometimes days. Client clocks are skewed.",
     "Can the same event arrive twice, or late?", "Yes. SDKs retry on network errors. Phones buffer offline for hours, sometimes days. And client clocks are skewed.",
     "Duplicates mean an ID per event. Late means event time, not arrival time. Skewed means I can't trust that time blindly. Three challenges already.")
clar(4, "What about fraud?", "A separate system. It can invalidate events after invoices have gone out.",
     "Who decides that a click was fraud, and when?", "A separate system. It can invalidate events after the invoices have gone out.",
     "So a closed hour can change. I need versions of an hour, and a way to bill the difference without editing an invoice.")
clar(5, "How long is everything kept?", "Raw events six months; disputes within 90 days; billing totals seven years. A re-run must give the same numbers.",
     "How long do we keep events, and do re-runs have to match?", "Raw events six months. Disputes come within ninety days. Billing totals seven years. And yes: a re-run of any day must give the same numbers.",
     "Same numbers on a re-run means a billing run must read a pinned, unchanging input. That is why the lake will be a table format with snapshots, not a folder of files.")

S(plain("Requirements · functional", "Four things the system must do", cards(
  ("", "FR1 · Record", "Accept impression and click events; acknowledge once durable; a retry changes nothing."),
  ("grn", "FR2 · Live", "Per ad and campaign: impressions, clicks, spend and approximate reach, within 10 seconds."),
  ("amb", "FR3 · Bill", "Exact hourly totals per campaign and ad, final at a cutoff, versioned, exported."),
  ("red", "FR4 · Correct", "Late events and invalidations reach closed hours as new versions and adjustment lines."))), [
 "C: Four functional requirements.", P,
 "C: One, record: accept the events, acknowledge only once they are durable, and a retry changes nothing.", P,
 "C: Two, live: impressions, clicks, spend and an approximate unique reach per ad and campaign, within ten seconds.", P,
 "C: Three, bill: exact hourly totals, final at a cutoff, versioned, and exported to invoicing.", P,
 "C: Four, correct: late events and invalidations reach a closed hour as a new version and an adjustment line. A sent invoice is never edited."])

S(plain("Requirements · non-functional", "The numbers, and what each is for", '<p class="chips">all initial targets, not measurements</p><div class="tiles" style="--n:4">'
  '<div class="tile blue"><b>30 M/s</b><span>ingest at peak; ack p99 50 ms</span></div>'
  '<div class="tile blue"><b>10 s</b><span>live freshness, p99</span></div>'
  '<div class="tile"><b>H + 48 h</b><span>bill final; re-run bit for bit</span></div>'
  '<div class="tile red"><b>99.99 %</b><span>ingest: a dropped event is lost money</span></div></div>' +
  line("An acknowledged event survives the loss of a zone.", "a")), [
 "C: The numbers, and they are initial targets.", P,
 "C: Thirty million events a second at peak, acknowledged within fifty milliseconds at the ninety-ninth percentile.", P,
 "C: Live counts within ten seconds.", P,
 "C: The bill final forty-eight hours after the hour, and a re-run of any day gives the same numbers, bit for bit.", P,
 "C: Four nines on ingest, because an event we drop is revenue we cannot bill.", P,
 "C: And an acknowledged event survives losing a whole zone. Hold on to that one: it decides how the log replicates."])

S(plain("Requirements · properties", "What must never happen, and what must eventually happen", cards(
  ("red", pid("S1"), "Never lost, never billed twice."),
  ("red", pid("S2"), "Billed in its hour; not at all once invalid; an invoice is never edited."),
  ("red", pid("S3"), "Every billed number recomputed and traced to its events."),
  ("grn", pid("L1"), "Every event reaches a final hour or an adjustment within 48 h."),
  ("grn", pid("L2"), "Live counts reflect an event within 10 s."), cols=3)), [
 "C: As properties, so every fix can say which one it protects. Safety first.", P,
 f"V: {ps('S1')}: an accepted event is never lost, and never billed twice.", P,
 f"V: {ps('S2')}: billed in the hour it happened, not at all once invalidated, and a sent invoice is never edited.", P,
 f"V: {ps('S3')}: every billed number can be recomputed and traced to its events.", P,
 f"C: Liveness. {ps('L1')}: every event reaches a final hour or an adjustment within forty-eight hours.", P,
 f"C: {ps('L2')}: live counts within ten seconds. The only one with seconds in it: that is the tension."])

S(plain("Requirements · scope", "In, and out on purpose", cards(
  ("grn", "In scope", "Ingest, dedup, live counts, approximate reach, hourly billing totals, versions, corrections, an audit trail, reconciliation."),
  ("red", "Out, on purpose", "Fraud detection itself. Ad serving and auctions. Budget pacing. Invoicing and payment. Attribution.")) +
  line("Budget pacing is a consumer of the live counts: it is why they must be fast.", "")), [
 P, "C: In scope: ingest, dedup, live counts, approximate reach, the hourly billing totals with versions and corrections, an audit trail and reconciliation.", P,
 "C: Out, on purpose: fraud detection itself, ad serving and the auction, budget pacing, invoicing and payment, and conversion attribution.", P,
 "C: One of those I'd say aloud: budget pacing reads the live counts to stop a campaign that has spent its budget. That is why the live numbers must be fast, even though they are not the bill."])

stage("C4 level 1 · system context", "The system in its context, before any boxes inside it", "c4-context", [
 "C: Before any boxes inside it, the system in its context. I draw this first, in every round.", P,
 "C: Ad clients: SDKs in apps, browsers, and ad servers. They send every impression and click, in batches, over HTTPS. Ninety-nine percent of the traffic.", P,
 "C: In the middle, the system, one box for now: live counts and exact hourly totals.", P,
 "C: Advertisers read dashboards, and are billed.", P,
 "C: A fraud system invalidates events, and it can do that late, after the bill. That arrives as events on a topic, not calls.", P,
 "C: And invoicing reads our final hours as a daily batch. Nothing on the ingest path waits for any of them."],
 cap="C4 system context: who sends events, who reads them, and the two systems around the bill")

# ═════════ background primer A · batch and stream, Lambda and Kappa ═════════
S(dia("Background · stream and batch 1 of 4", "A batch job ends; a stream job never does", "pr-batch-stream",
      cap="A bounded input gives one complete answer; an unbounded input gives an answer that keeps changing"), [
 "C: The first primer: two ways to run a computation, because the whole design is a choice between them.", P,
 "C: A batch job reads a bounded input. Here, every file of one hour. It runs once, reads everything, and ends with one complete answer. Run it again on the same files and you get the same answer. It's exact, and it's hours late.", P,
 "C: A stream job reads an unbounded input: events that never stop arriving. It never ends. It keeps state between events, a running count, and its answer keeps changing as events arrive. It's seconds behind, and provisional.", P,
 "C: The same counting rules can be run either way. Some engines, Flink among them, run one job in both modes: streaming, or in batch mode over a bounded input. Remember that sentence: chapter four is built on it."])

S(dia("Background · stream and batch 2 of 4", "Lambda: two layers, two codebases, a merge", "pr-lambda",
      cap="The Lambda architecture: a batch layer for truth, a speed layer for now, and a query that merges them"), [
 "C: The classic way to get both is called Lambda. Nathan Marz described it in twenty eleven, in a post called “How to beat the CAP theorem”, and later in his book, Big Data.", P,
 "C: Everything starts from an immutable log of every event.", P,
 "C: The batch layer recomputes everything from that log, every few hours, with code B, often SQL. Its batch view is exact, and old.", P,
 "C: The speed layer processes each event as it arrives, with code A, often a stream framework. Its realtime view is fresh, and approximate.", P,
 "C: A query merges them: the batch view for the past, the realtime view for the hours since.", P,
 "C: And the cost is written underneath: two codebases for the same rules. Keep that in mind; it's the first runner-up in chapter four."])

S(dia("Background · stream and batch 3 of 4", "Kappa: one stream job; reprocess by replaying the log", "pr-kappa",
      cap="The Kappa architecture: one codebase; to fix history, run a new version of the job from the start of the log"), [
 "C: The answer to Lambda is called Kappa. Jay Kreps proposed it in twenty fourteen, in an O'Reilly article called “Questioning the Lambda Architecture”.", P,
 "C: There is only a log, kept long enough to replay.", P,
 "C: One stream job, one codebase, writes a table that readers use.", P,
 "C: To fix a bug, or change a rule, you start version two of the job from the oldest offset in the log, writing a second table.", P,
 "C: When it has caught up, you switch the readers to the new table and drop the old one.", P,
 "C: One codebase. The cost: history only goes back as far as the log does, and every answer is a stream's answer. That's the second runner-up in chapter four."])

S(plain("Background · stream and batch 4 of 4", "The words, and where this video uses them", table(["Term", "Meaning", "Used in"], [
  ["<b>bounded / unbounded</b>", "an input that ends (an hour's files) / one that never does (a topic)", "V1's lake; V2's stream"],
  ["<b>batch job</b>", "runs once over a bounded input; complete, repeatable", "the billing job, V1"],
  ["<b>stream job</b>", "runs forever, keeps state, answers continuously", "the live aggregator, V2"],
  ["<b>Lambda</b>", "batch layer + speed layer, two codebases, merged on read", "runner-up R1, challenge 1"],
  ["<b>Kappa</b>", "one stream job; reprocess by replaying the log", "runner-up R2, challenge 1"],
  ["<b>one code, run twice</b>", "the same operators run streaming and in batch mode", "the pick, challenge 1"]], "bt xs") +
  line("Sources: Marz (2011); Kreps, O'Reilly Radar (2014); Akidau et al., “The Dataflow Model”, VLDB (2015); Flink docs, batch execution mode.", "")), [
 "C: The vocabulary as one table, with where each word is used.", P,
 "C: Bounded and unbounded: an input that ends, like an hour's files, and one that never does, like a topic.", P,
 "C: A batch job runs once over a bounded input. Our billing job, in version one.", P,
 "C: A stream job runs forever and keeps state. Our live aggregator, in version two.", P,
 "C: Lambda: two layers, two codebases, merged on read. Runner-up one.", P,
 "C: Kappa: one stream job, history by replay. Runner-up two.", P,
 "C: And what I'll pick: one code, run twice. The same operators, streaming for the dashboard and in batch mode for the bill.", P,
 "C: If you want to read further: Marz's post, Kreps's article, and Google's paper “The Dataflow Model” from twenty fifteen, which is where most of the next primer comes from."])

# ═════════ background primer B · three clocks and a watermark ═════════
S(dia("Background · time 1 of 4", "One impression, three clocks", "pr-clocks",
      cap="Event time, server time and processing time of one impression from an offline phone"), [
 "C: The second primer: time. Every event has three timestamps, and confusing them is the most common way to get this question wrong. Follow one impression.", P,
 "C: Tuesday at twenty-one ten, it happens, on a phone. The phone's own clock stamps it. That is the event time: when it happened. It's the only time that says which hour to bill. But it comes from a device we don't control.", P,
 "C: The phone has no signal, so the SDK buffers it, for nine hours.", P,
 "C: Wednesday at six, the collector receives it and stamps its own time: the server time. That's our clock, synchronised, trustworthy. But it says when the event arrived, not when it happened.", P,
 "C: A second later Flink processes it. That's processing time. It depends on lag, on restarts, on everything.", P,
 "C: And on Thursday, after a bug fix, we replay the log, and the same event is processed again: a new processing time, a day later. Count by processing time and a replay moves every event to the day of the replay.", P,
 "C: So: event time decides the hour. Server time is the clock we check it against. Processing time is never used for counting."])

S(dia("Background · time 2 of 4", "Events arrive out of order; a watermark is a guess", "pr-skew",
      cap="Event time against processing time; the watermark is the job's estimate of how complete the input is"), [
 "C: Now many events, plotted.", P,
 "C: Across: processing time, when the job sees each event. Up: event time, when it happened. If nothing were ever delayed, every event would sit on the dashed diagonal.", P,
 "C: In reality events arrive a little after they happen, so they sit just under the diagonal, and not in order.", P,
 "C: So when can the job say “the minute of fourteen hundred is complete”? It can't know. It guesses, with a watermark: a moving line that says “I believe no event older than this is still coming”. The simplest rule, and ours: the largest event time seen so far, minus two minutes.", P,
 "C: And the guess can be wrong. The red point is the offline phone: it happened at fourteen hundred and thirty seconds and arrived five minutes later, under the line. An event under the watermark is called late. A design has to say what it does with late events. That's challenge three. This framing is from Tyler Akidau's “Streaming 101” and “Streaming 102” articles, and the book Streaming Systems."])

S(dia("Background · time 3 of 4", "One minute's window: early, on time, late", "pr-window",
      cap="One window, ad 77 at 14:00: early provisional results, one on-time result, late updates, then the live path lets go"), [
 "C: What a window does with that guess.", P,
 "C: One window: ad seventy-seven, the minute starting at fourteen hundred.", P,
 "C: The dashboard can't wait two minutes for the watermark. So the window fires early, every two seconds: a provisional count so far.", P,
 "C: When the watermark passes fourteen-oh-one, the window fires on time: the job believes the minute is complete.", P,
 "C: Then a late event arrives, within an hour of allowed lateness. The window fires again, a late update. The minute is replaced, not added to.", P,
 "C: After that hour, the live path lets go of the window. A later event no longer changes the dashboard. But the bill still gets it, because the bill waits forty-eight hours and reads the event from the lake. Two paths, two patience levels."])

S(plain("Background · time 4 of 4", "The words, and where this video uses them", table(["Term", "Meaning", "Used in"], [
  ["<b>event time</b>", "when it happened, by the client's clock: decides the hour", "chapter 3, challenge 3"],
  ["<b>server time</b>", "when the collector received it, by our clock: the check", "the collector, challenge 3"],
  ["<b>processing time</b>", "when the job saw it: never used to count", "challenge 3's rejected option"],
  ["<b>watermark</b>", "“nothing older is coming”: latest event time − 2 min", "V2, challenge 3"],
  ["<b>early / on-time / late firing</b>", "a window's provisional, complete and corrected results", "the budget, V2"],
  ["<b>allowed lateness</b>", "how long a window still accepts late events: 1 h live", "challenge 3"]], "bt xs") +
  line("Sources: Akidau, “Streaming 101” and “102”, O'Reilly (2015–16); <i>Streaming Systems</i> (2018); Flink docs, “Timely stream processing”.", "")), [
 "C: The time vocabulary, and where each word comes back.", P,
 "C: Event time: when it happened. It decides the hour, from chapter three on.", P,
 "C: Server time: when the collector received it. The check we hold the client's clock against.", P,
 "C: Processing time: when the job saw it. Never used to count.", P,
 "C: The watermark: nothing older is coming. For us, the latest event time minus two minutes.", P,
 "C: Early, on-time and late firings: a window's provisional, complete and corrected results.", P,
 "C: And allowed lateness: how long a window still accepts late events. An hour on the live path.", P,
 "C: The sources are named on the slide. The Flink documentation's page on timely stream processing is the practical one."])

key("The core", "The core is three things: an <em>idempotent, durable intake</em>; <em>one aggregation, run twice</em>; and <em>versioned final hours</em> with a correction path.", [
 "V: The core is three things. An idempotent, durable intake. One aggregation, run twice. And versioned final hours, with a correction path.", "[pause: 0.8]",
 "N: Notice the candidate fixed the scale, named the properties, drew the context, and made sure the two ideas the design leans on were on the table before any internals. That is the scoping signal."])
