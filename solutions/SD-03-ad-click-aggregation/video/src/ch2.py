from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope: every major number as a causal chain ─────────────────────────
# GUIDELINES §3.3: calculation → threshold (named, labelled) → the naive design and how it breaks → what it forces, and where
# the number is used later. A number that does not cross its threshold says so: that is a decision too.
chapter(2, "Estimates", 1, "Seven numbers, each one ending in a decision", [
 "C: Numbers next. For each one I'll say what it's compared with, what the obvious design is, how that design breaks at this number, and what it forces. Seven numbers, all from the scale line, all illustrative, not any company's real figures."])

estimate("Estimates · 1 of 7 · the write rate", "Ten million events a second, thirty at the peak",
  "2.5 × 10¹³ impressions ÷ 2.6 × 10⁶ s ≈ <b>10 M/s</b> on average; × 3 in the evening = <b>30 M/s</b>",
  "One relational primary: ~<b>10–50 k</b> small durable indexed writes a second <i>(illustrative)</i>",
  "<code>UPDATE counters SET n = n + 1</code> per event: ~<b>1,500 primaries</b>; the hot ad's row takes 2 M/s through one lock; a retry adds one more",
  "Nothing is counted on the write path: <b>append to a partitioned log</b>, derive every number from it later",
  ["V1", "C1"], [
 "C: The first number is the write rate, from the monthly volume.", P,
 "C: Twenty-five trillion impressions over two point six million seconds in a month: about ten million a second. Three times that in the evening: thirty million a second.", P,
 "C: What do I compare it with? One relational primary takes roughly ten to fifty thousand small, durable, indexed writes a second. Illustrative; the order of magnitude is what matters.", P,
 "C: So the naive design, a counter row incremented per event, needs about fifteen hundred primaries. Worse, the prime-time ad's row would take two million updates a second through one row lock. And a client's retry would add one more, silently.", P,
 "C: That forces the first decision: nothing is counted on the write path. Events are appended to a partitioned log, and every number is derived from it later.", P,
 "C: You'll see it in version one, and as option A of challenge one."],
 ref="E-rate")

estimate("Estimates · 2 of 7 · the log's shape", "6 GB a second: 1,024 partitions, ~80 brokers",
  "30 M/s × 200 B = <b>6 GB/s</b>; × 3 replicas = <b>18 GB/s</b> of disk writes. 30 M/s ÷ 30 k = <b>1,000</b> partitions",
  "One consumer subtask: ~<b>30 k events/s</b> (~6 MB/s) with a state lookup each; one broker: ~<b>250 MB/s</b> of writes <i>(illustrative)</i>",
  "64 partitions: <b>470 k/s</b> each, and the job's parallelism capped at 64. Keyed by ad: one partition takes the hot ad's <b>2 M/s</b>, 400 MB/s",
  "<b>1,024</b> partitions, a power of two, fixed from day one, <b>keyed by event ID</b>; 18 GB/s ÷ 250 MB/s ≈ <b>80 brokers</b>",
  ["V1", "C4"], [
 "C: Second, the shape of that log, because an interviewer will ask how many partitions, and why.", P,
 "C: At two hundred bytes an event, the peak is six gigabytes a second. Three replicas: eighteen gigabytes a second of disk writes across the cluster. And thirty million events a second, divided by what one consumer can handle, about thirty thousand, is a thousand partitions.", P,
 "C: Those two thresholds: one consumer subtask processes about thirty thousand events a second when each one costs a state lookup. One broker sustains about two hundred and fifty megabytes a second of writes. Both illustrative.", P,
 "C: The naive choices both break. Sixty-four partitions, a common starting point, puts four hundred and seventy thousand events a second on each, and caps the consuming job at sixty-four parallel readers forever. And keying by ad puts the hot ad's two million a second, four hundred megabytes, on one partition: more than a whole broker.", P,
 "C: So: one thousand and twenty-four partitions, a power of two, chosen once, keyed by event ID so the load is even. And eighteen gigabytes a second over two hundred and fifty megabytes is about eighty brokers.", P,
 "C: Version one goes one level down into exactly this. And challenge four leans on the even keying."],
 ref="E-partitions")

estimate("Estimates · 3 of 7 · dedup state", "0.72 TB of seen IDs for ten minutes; 69 TB for two days",
  "30 M/s × 600 s = 1.8 × 10¹⁰ IDs × 40 B ≈ <b>0.72 TB</b>; ÷ 512 subtasks ≈ <b>1.4 GB</b> each. For 48 h at 10 M/s: <b>69 TB</b>",
  "One Redis shard: ~<b>25 GB</b> of memory and ~<b>100 k</b> operations a second on its thread <i>(illustrative)</i>",
  "One central <code>SET NX</code> per event: <b>300 shards</b>, a network round trip per event, and the set lives outside the job's checkpoint",
  "Seen IDs as <b>keyed state inside the stream job</b>, 1.4 GB per subtask, a 10-minute lifetime; the bill's whole-hour dedup in <b>batch</b>, not in state",
  ["C2", "R3", "R2"], [
 "C: Third, the memory that removing duplicates needs.", P,
 "C: Ten minutes of event IDs at the peak is eighteen billion IDs. At about forty bytes each, with overhead, that's point seven two terabytes. Over five hundred and twelve stream subtasks, one point four gigabytes each. And if we wanted to deduplicate over the bill's forty-eight hours in a stream, at the average rate: sixty-nine terabytes.", P,
 "C: Compare with one Redis shard: about twenty-five gigabytes of memory, and about a hundred thousand operations a second on its one thread.", P,
 "C: The naive design is one central store, a SET-if-not-exists per event. That's three hundred shards, a network round trip for every event, and, worse, a store that lives outside the stream job's checkpoint. Challenge two shows why that last part loses money.", P,
 "C: So the ten-minute set lives inside the stream job, as keyed state, a gigabyte and a half per subtask. And the forty-eight-hour dedup is not done in a stream at all: it's done in batch, over the hour's files.", P,
 "C: It decides challenge two and runner-up three, and the sixty-nine terabytes is what breaks runner-up two."],
 ref="E-dedup")

estimate("Estimates · 4 of 7 · the hot ad", "One key at 2 million a second",
  "One prime-time ad: <b>2 M impressions/s</b> on one key, ad 77",
  "One keyed subtask: ~<b>300 k</b> state updates a second <i>(illustrative)</i>",
  "<code>keyBy(ad)</code> then count: one subtask at <b>6.7 ×</b> its capacity; its backpressure slows <b>all 1,024 partitions</b>, every advertiser's dashboard",
  "<b>Combine before the shuffle</b>: each subtask sums its own share for 1 s, so the ad's subtask sees <b>512 partial sums a second</b>",
  ["C4"], [
 "C: Fourth, the number that breaks a perfectly partitioned design: one hot key.", P,
 "C: During a sports break, one ad takes two million impressions a second.", P,
 "C: One keyed subtask manages roughly three hundred thousand state updates a second.", P,
 "C: The naive job keys by ad and counts. Every one of ad seventy-seven's events goes to one subtask, at six point seven times its capacity. And in a streaming job, a slow subtask slows its inputs: backpressure reaches every source, every partition, and every advertiser's dashboard goes stale, not just ad seventy-seven's.", P,
 "C: So the job must combine before the shuffle. Each subtask sums its own share for a second and sends one partial sum. The hot ad's subtask then sees five hundred and twelve updates a second, not two million.", P,
 "C: That's challenge four."],
 ref="E-hot")

estimate("Estimates · 5 of 7 · the money in duplicates", "Retries are worth $375 M a month",
  "0.3 % of batches retried × 2.5 × 10¹¹ clicks = 7.5 × 10⁸ duplicate clicks × $0.50 ≈ <b>$375 M a month</b>",
  "The bill's tolerance: <b>zero</b>. Exact and auditable, from clarifying question 2",
  "Trust the pipeline's “exactly-once” and count what arrives: <b>$375 M</b> overbilled a month, then refunded, with interest in trust",
  "Dedup on an <b>ID minted at the source</b>, end to end, is the crux of this question, not an optimisation",
  ["C2", "R1", "R4"], [
 "C: Fifth, what duplicates cost, because it decides where the depth goes.", P,
 "C: If three tenths of a percent of SDK batches are retried, a modest guess for mobile networks, that's seven hundred and fifty million duplicate clicks a month. At fifty cents a click: about three hundred and seventy-five million dollars.", P,
 "C: The tolerance for the bill is zero. The interviewer said exact and auditable.", P,
 "C: The naive design trusts a pipeline that says exactly-once, and counts what arrives. That overbills by three hundred and seventy-five million dollars a month.", P,
 "C: So dedup on an ID minted where the event happens, end to end, is the crux of this question. Not an optimisation.", P,
 "C: It's challenge two, the crux. And it's the number behind two runner-ups: the Lambda codebases drifting on exactly this rule, and Kafka's exactly-once not seeing these retries at all."],
 ref="E-money")

estimate("Estimates · 6 of 7 · lateness", "One event in a thousand arrives over an hour late",
  "Assumed: 99 % within 2 min, 99.9 % within 1 h, <b>99.99 % within 36 h</b>. 0.1 % × 2.5 × 10¹¹ clicks × $0.50 ≈ <b>$125 M a month</b> after 1 h",
  "The live path's patience: <b>1 h</b> of allowed lateness; the bill's: whatever it takes to be exact <i>(initial targets, to measure)</i>",
  "Count by arrival: <b>the wrong hour</b>. Close the bill an hour after the hour: <b>$125 M</b> a month never billed",
  "Three horizons: a <b>2 min</b> watermark, <b>1 h</b> live lateness, a <b>48 h</b> bill cutoff; anything later becomes <b>a new version</b>",
  ["C3", "C5", "R2"], [
 "C: Sixth, lateness. These are assumptions to be measured in the first week, and I'd say so.", P,
 "C: Say ninety-nine percent of events arrive within two minutes, ninety-nine point nine within an hour, and ninety-nine point nine nine within thirty-six hours. Then one click in a thousand arrives more than an hour late: two hundred and fifty million clicks a month, a hundred and twenty-five million dollars.", P,
 "C: The live path can afford an hour of patience. The bill must wait for whatever it takes to be exact.", P,
 "C: Count by arrival, and those clicks land in the wrong hour. Close the bill an hour after the hour, and a hundred and twenty-five million dollars a month is never billed.", P,
 "C: So three horizons: the watermark waits two minutes for the dashboard's on-time result; the live path accepts an hour of lateness; the bill closes at forty-eight hours. Anything later becomes a new version of the hour.", P,
 "C: Challenge three builds the horizons, challenge five the versions, and runner-up two breaks on them."],
 ref="E-late")

estimate("Estimates · 7 of 7 · the freshness budget", "Ten seconds, spent backwards from the dashboard",
  "10 s − 1 s query − 1 s store insert − 1 s SDK batching − 0.5 s collector and log = <b>6.5 s</b> for the stream job",
  "The NFR: <b>10 s p99</b>, from an impression to a dashboard",
  "Wait for the watermark before showing anything: the <b>2 min</b> bound alone is twelve times the budget",
  "<b>Early firings every 2 s</b>, plus <b>1 s</b> for the combiner: 3 s of the 6.5; <b>3.5 s spare</b> for a slow minute, not for a synchronous call",
  ["C1", "C4"], [
 "C: Last, the freshness budget, derived backwards from the requirement.", P,
 "C: Ten seconds. Take off a second for the dashboard's query, a second for the store to make an insert visible, a second for the SDK to fill a batch, and half a second through the collector and the log. That leaves six and a half seconds for the stream job.", P,
 "C: The bar is the non-functional requirement: ten seconds at the ninety-ninth percentile, impression to dashboard.", P,
 "C: The naive stream job waits for the watermark before it says anything. The watermark's two-minute bound alone is twelve times the budget.", P,
 "C: So the job fires early, every two seconds, and the combiner from the hot-ad estimate takes one more second. Three of the six and a half. Three and a half seconds spare: for a slow minute, never for a synchronous call to anything.", P,
 "C: The early firings arrive in challenge one, the combiner in challenge four."],
 ref="E-budget", kind="budget")

S(dia("Estimates · the budget as one bar", "Six and a half seconds used, three and a half spare", "budget", chip=chips("initial target", "worst case"),
      cap="The freshness budget, worst case, against the 10 s target"), [
 "C: The same budget as one bar. SDK batching, the collector and the log, the combiner, the early firing, the insert and the query: six and a half seconds. The green is the spare. Anything that wants to sit on this path has to fit in it."])

S(plain("Estimates · summary", "Every number, its arithmetic, and the decision", table(["Number", "Arithmetic", "Decision"], [
  ["<b>30 M/s</b> events", "2.5 × 10¹³ ÷ 2.6 × 10⁶ s × 3", "a partitioned log; no counter per event"],
  ["<b>1,024</b> partitions", "30 M/s ÷ 30 k; 18 GB/s ÷ 250 MB/s ≈ 80 brokers", "fixed, keyed by event ID"],
  ["<b>390 TB</b> log, 3 days", "2 GB/s × 259,200 s ÷ 4 compressed × 3", "older replays read the lake"],
  ["<b>0.6 PB</b> lake a month", "2.5 × 10¹³ × 25 B; × 6 months ≈ 3.8 PB", "Iceberg on object storage, by event hour"],
  ["<b>0.72 TB</b> dedup state", "30 M/s × 600 s × 40 B", "keyed state in the job; hour-wide dedup in batch"],
  ["<b>2 M/s</b> one ad", "vs ~300 k per subtask", "combine before the shuffle"],
  ["<b>$375 M</b> · <b>$125 M</b>", "duplicates · late clicks, a month", "dedup is the crux; a 48 h cutoff, then versions"]], "bt xs")), [
 "C: The summary, the compact form I'd leave on the whiteboard.", P,
 "C: Thirty million events a second: a log, no counters.", P,
 "C: A thousand and twenty-four partitions, about eighty brokers.", P,
 "C: Three days of log on the brokers is three hundred and ninety terabytes compressed and replicated, so a replay older than three days reads the lake.", P,
 "C: The lake: point six petabytes a month at about twenty-five bytes an event in columns, three point eight for six months. Object storage, partitioned by the hour the event happened.", P,
 "C: Dedup state inside the job.", P,
 "C: The hot ad: combine first.", P,
 "C: And the two money numbers: duplicates make dedup the crux; late clicks set a forty-eight-hour cutoff and versions after it."])
