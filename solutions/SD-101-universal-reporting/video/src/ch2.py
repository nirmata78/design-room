from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope: every major number as a causal chain ─────────────────────────
# GUIDELINES §3.3: calculation → threshold (named, labelled) → the naive design and how it breaks → what it forces, and where
# the number is used later. A number that does not cross its threshold says so: that is a decision too.
chapter(2, "Estimates", 1, "Seven numbers, each one ending in a decision", [
 "C: Numbers next. For each one I'll say what it's compared with, what the obvious design is, how that design breaks at this number, and what it forces. Seven numbers, all from the scale line, all illustrative, not any company's real figures."])

estimate("Estimates · 1 of 7 · reads against writes", "4,000 scans a second, against 5,000 small writes",
  "1.3 B loads ÷ 2.6 M s ≈ 500/s × 8 = <b>4,000 charts/s</b>, each a <code>GROUP BY</code>. Writes: 3 B ÷ 2.6 M s ≈ 1,150/s × 4 ≈ <b>5 k/s</b>",
  "A MySQL shard is sized for its edits; a row store spends ~<b>1 s of a core per 1 M rows</b> grouped <i>(illustrative)</i>",
  "<code>GROUP BY</code> on the work graph or its replicas: reporting competes with editing, and one 40 M-row chart holds a core for <b>40 s</b>",
  "A <b>separate, scan-shaped copy</b> fed by change capture. 5 k writes/s does <b>not</b> cross anything: one pipeline carries it",
  ["V1", "ch5"], [
 "C: The first number is a contrast, because it decides the shape of version one.", P,
 "C: One point three billion chart loads a month, over two point six million seconds: five hundred a second, eight times that on Monday morning. Four thousand a second, and each one is a GROUP BY. Writes: three billion changes, about eleven hundred a second, five thousand at peak.", P,
 "C: What do I compare it with? The transactional MySQL shards are sized for their edits. And a row store grouping a million rows spends roughly a second of a core. That's illustrative; the order of magnitude is what matters.", P,
 "C: So the naive design, GROUP BY on the work graph or on its read replicas, puts reporting next to editing, which the interviewer said must never slow down. And one forty-million-task chart would hold a core for forty seconds.", P,
 "C: That forces the first decision: a separate copy, shaped for scanning, fed by change capture. And the write side doesn't cross anything: five thousand changes a second is one pipeline. A number that doesn't cross its threshold is still a decision.", P,
 "C: You'll see it in V1, and again in chapter five, as the crossover for the simple version."],
 ref="E-reads")

estimate("Estimates · 2 of 7 · the big organisation", "One executive chart: 240 MB, 0.4 s of a node",
  "40 M tasks × 3 columns × 2 B ≈ <b>240 MB</b> scanned ≈ <b>0.4 s</b> of a 16-core node",
  "p95 <b>2.5 s</b> for an org-wide chart; one node per query is affordable, one node per <i>viewer</i> is not",
  "Compute every load: if 10 % of the peak is such a chart, 400/s × 0.4 s = <b>160 nodes</b> busy, for answers that mostly repeat",
  "<b>Share results</b> between viewers; the largest orgs on <b>their own shards</b>; a <b>cost guard</b> before anything runs",
  ["C2"], [
 "C: Second, the organisation that makes this hard.", P,
 "C: Forty million tasks, three columns, two bytes a value after compression: two hundred and forty megabytes. On a sixteen-core node, about four tenths of a second.", P,
 "C: Against the target of two and a half seconds at the ninety-fifth percentile, one chart fits easily. One node per query is affordable. One node per viewer is not.", P,
 "C: Because the naive design computes every load. If one load in ten at the peak were such a chart, that's four hundred a second times four tenths: a hundred and sixty nodes busy, mostly recomputing the same answers.", P,
 "C: So results must be shared between viewers, the largest organisations get their own shards, and a cost guard looks at a query before it runs.", P,
 "C: That's challenge two."],
 ref="E-bigorg")

estimate("Estimates · 3 of 7 · the scope", "As a list, 480 KB; compiled, 3 KB",
  "An executive sees 60 k of 400 k projects × 8 B = <b>480 KB</b> per query; × 4,000/s ≈ <b>1.9 GB/s</b> of predicate",
  "A statement of a <b>few KB</b> parses in well under a millisecond <i>(illustrative)</i>; it is also part of every cache key",
  "Pass the visible project IDs in an <code>IN</code> list: half a megabyte in every statement and every key, rebuilt on every share",
  "Compile: org-visible ∨ <b>~40 teams</b> ∨ <b>~300 private projects</b> ∨ assigned to me: <b>~3 KB</b>",
  ["R1", "C1"], [
 "C: Third, the number behind the crux: how big is a viewer's scope?", P,
 "C: An executive in the big organisation can see about sixty thousand of its four hundred thousand projects. As a list of eight-byte IDs, that's four hundred and eighty kilobytes, in every query. At four thousand a second, almost two gigabytes a second of predicate.", P,
 "C: A statement of a few kilobytes parses in well under a millisecond. And whatever the scope is, it will also have to be part of the cache key.", P,
 "C: The naive design is exactly that list, in an IN clause. Half a megabyte per statement and per key, and a new list every time a project is shared.", P,
 "C: But most of those projects are visible to the whole organisation, or to a team. So it compiles: org-visible, or one of about forty teams, or one of about three hundred private projects, or assigned to me. About three kilobytes.", P,
 "C: That's runner-up R1 in challenge one, and challenge one's fix."],
 ref="E-scope")

estimate("Estimates · 4 of 7 · sharing", "2,000 viewers, about 20 scopes",
  "2,000 viewers × 8 charts = <b>16,000 queries</b> × 0.4 s = 6,400 node-s in a minute ≈ <b>107 nodes</b>",
  "One dashboard must not need a hundred nodes; but viewers fall into only <b>~20 distinct scopes</b>",
  "Key the result by chart: <b>leaks</b> across scopes. Key it by user: safe, and <b>2,000 ×</b> the work",
  "Key by <b>scope fingerprint</b>: 8 × 20 = <b>160</b> computations, 100 × fewer, never crossing a scope",
  ["R2", "C2"], [
 "C: Fourth: how much sharing is there to be had?", P,
 "C: Two thousand people open the executive dashboard at nine. Eight charts each: sixteen thousand queries, at four tenths of a second: six thousand four hundred node-seconds in one minute. About a hundred and seven nodes.", P,
 "C: That's absurd for one dashboard. But those two thousand people fall into only about twenty distinct scopes: most of them see the same org-visible projects and a few teams.", P,
 "C: The naive caches both fail. Key the result by chart, and it leaks across scopes. Key it by user, and it's safe, and two thousand times the work.", P,
 "C: So key it by the scope's fingerprint: eight charts times twenty scopes, a hundred and sixty computations. A hundred times fewer, and no answer ever crosses a scope.", P,
 "C: It's the number that breaks runner-up R2, and it's challenge two's fix."],
 ref="E-sharing")

estimate("Estimates · 5 of 7 · multi-homing", "1.3 homes a task: sums are 30 % high",
  "5 B tasks in <b>1.3 projects</b> each on average ≈ <b>6.5 B memberships</b>",
  pid("S2") + ": the bar equals its list, <b>exactly</b>; zero tolerance",
  "Count per project, <b>sum</b> into a portfolio: a task in three projects counts three times, about <b>30 % high</b>",
  "A task stored <b>once</b>; its homes as membership rows; a <b>distinct count</b> over a semi-join",
  ["C3"], [
 "C: Fifth, a ratio rather than a rate.", P,
 "C: Tasks can live in several projects at once. On average one point three, so five billion tasks have about six and a half billion memberships.", P,
 f"C: The threshold is a property: {ps('S2')}. The bar must equal the list behind it, exactly.", P,
 "C: The naive design counts per project and sums into the portfolio. A task in three projects counts three times; on average the portfolio is about thirty percent high.", P,
 "C: So a task is stored once, its homes are membership rows, and counts are distinct over a semi-join.", P,
 "C: Challenge three tests whether that survives the cache."],
 ref="E-homing")

estimate("Estimates · 6 of 7 · history", "Snapshots: 3.7 trillion rows. Intervals: 72 billion",
  "Snapshots: 5 B tasks × 730 days = <b>3.7 T rows</b>. Intervals: 3 B changes × 24 months = <b>72 B rows</b> × 40 B ≈ 2.9 TB",
  "The current state is ~<b>0.8 TB</b> compressed and replicated; history may cost a few × that, not <b>50 ×</b>",
  "A snapshot of every task every day: <b>3.7 trillion rows</b>, almost all of them copies of yesterday",
  "History as <b>validity intervals</b>, closed by each change: 50 × fewer rows, and every past day answerable",
  ["ch3", "C3"], [
 "C: Sixth, history, for the burn-up charts.", P,
 "C: The obvious way: a snapshot of every task every day. Five billion times seven hundred and thirty days: three point seven trillion rows. The other way: one row per change, with a valid-from and a valid-to. Three billion a month for two years: seventy-two billion rows, about three terabytes raw.", P,
 "C: Compare that with the current state: five billion tasks and thirty billion custom-field values come to under a terabyte compressed and replicated. History may cost a few times that. Not fifty times.", P,
 "C: And snapshots are almost all copies of yesterday: a task that didn't change is written again every day.", P,
 "C: So history is validity intervals, closed by each change. Fifty times fewer rows, and any past day still answerable.", P,
 "C: The table arrives in chapter three; the mechanism that writes it in challenge three."],
 ref="E-history")

estimate("Estimates · 7 of 7 · the freshness budget", "Why a pushed signal, and not a poll",
  "5 s − 0.6 binlog and CDC − 1.2 Kafka and a 1 s batch − 0.5 until visible = <b>2.7 s</b> left",
  pid("L1") + ": an edit on an open project chart within <b>5 s</b> (the clarifying answer)",
  "Poll every chart every 5 s: the poll interval <b>alone</b> spends the whole budget, and 4,000 polls/s ask about nothing",
  "<b>Push a signal</b>, refetch with the edit's position: 1.1 s, leaving <b>1.6 s</b> spare for a slow batch",
  ["C4"], [
 "C: The last number is a derived budget, not a volume.", P,
 "C: Start from five seconds. Subtract what the pipeline costs: six tenths of a second through the binlog and the connector, one point two through Kafka and a one-second batch in the ingester, half a second until the insert is visible. Two point seven seconds are left.", P,
 f"C: The threshold is the requirement itself: {ps('L1')}, five seconds for an open project chart.", P,
 "C: The naive design polls every chart every five seconds. The polling interval alone spends the whole budget, and most of those polls ask about numbers that didn't move.", P,
 "C: So the system pushes a signal, and the client refetches with the edit's position: about one point one seconds. One point six seconds stay spare for a slow batch.", P,
 "C: That's challenge four."],
 ref="E-budget", kind="budget")

S(dia("Estimates · the budget as one bar", "5 seconds, stage by stage, with the spare named", "budget", chip=chips("initial target", "worst case"),
      cap="The freshness budget for a project chart: 0.6 + 1.2 + 0.5 + 1.1 = 3.4 s of 5; 1.6 s spare"), [
 "C: The same budget as one bar: six tenths through the binlog and the connector, one point two through Kafka and the batch, half a second until visible, one point one to signal and refetch, and one point six seconds spare."])

S(plain("Estimates · summary", "Nine numbers and the decision each one made", table(["Number", "Arithmetic", "Decision it forced"], [
  ["<b>4,000 charts/s · 5 k writes/s</b>", "1.3 B ÷ 2.6 M × 8 · 3 B ÷ 2.6 M × 4", "a scan-shaped copy; one CDC pipeline"],
  ["<b>0.8 TB</b> current state", "5 B × 200 B + 30 B fields × 30 B", "size is not the problem"],
  ["<b>240 MB · 0.4 s</b>", "40 M × 3 × 2 B", "share results; own shards; a cost guard"],
  ["<b>480 KB → 3 KB</b>", "60 k projects × 8 B", "scope compiled, not listed"],
  ["<b>16,000 → 160</b>", "2,000 viewers, ~20 scopes", "cache keyed by scope fingerprint"],
  ["<b>1.3 homes · 3.7 T → 72 B</b>", "6.5 B memberships · 5 B × 730", "distinct counts; history as intervals"],
  ["<b>5 s budget</b>", "5 − 0.6 − 1.2 − 0.5 − 1.1", "push a signal; 1.6 s spare"]], "bt xs mx")), [
 "C: On one slide, as I'd leave it on the whiteboard.", P,
 "C: Four thousand charts a second against five thousand small writes: a scan-shaped copy, one pipeline.", P,
 "C: Under a terabyte of current state: size is not the problem.", P,
 "C: Two hundred and forty megabytes a chart: share results, own shards, a cost guard.", P,
 "C: Four hundred and eighty kilobytes down to three: compile the scope.", P,
 "C: Sixteen thousand computations down to a hundred and sixty: key by scope.", P,
 "C: One point three homes and three point seven trillion snapshot rows: distinct counts, and intervals.", P,
 "C: And five seconds, with one point six spare: push, don't poll.",
 "N: Every row ends in a decision, not a number. That's what is graded in this chapter."])
