from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope: every major number as a causal chain ─────────────────────────
# GUIDELINES §3.3 (issue #18): calculation → threshold (named, labelled) → the naive design and how it breaks → what it forces,
# and where the number is used later. A number that does not cross its threshold says so: that is a decision too.
chapter(2, "Estimates", 1, "Seven numbers, each one ending in a decision", [
 "C: Numbers next. I will not just compute them. For each one I say which capacity it is compared with, what the obvious design is, how that design breaks at this number, and what it forces. Seven numbers. All figures are illustrative."])

estimate("Estimates · 1 of 7 · driver locations", "1.25 million location writes a second",
  "5 M drivers ÷ 4 s = <b>1.25 M writes/s</b>; × ~100 B = 125 MB/s",
  "One relational primary: ~10–50 k small, durable, indexed writes/s <i>(illustrative)</i>. We are <b>25–125 ×</b> over",
  "<code>drivers(lat, lng)</code> with a spatial index: every report rewrites a row, a WAL record and an index entry; vacuum falls behind; a replica 4 s behind serves dead positions",
  "Live positions in <b>RAM, overwrite-only, loss is fine</b>. Durability only for 1 s batches of history",
  ["V1", "C4", "ch5"], [
 "C: The location write rate first, because this one number decides half of the round.", P,
 "C: Five million drivers, one report every four seconds: one point two five million writes a second. At a hundred bytes each, a hundred and twenty-five megabytes a second.", P,
 "C: What do I compare it with? One relational primary does roughly ten to fifty thousand small, durable, indexed writes a second. That's an illustrative figure, but the order of magnitude is what matters: we are twenty-five to a hundred and twenty-five times over. Even at twenty thousand a second per shard, that's sixty shards holding data that is stale in four seconds.", P,
 "C: The naive design is a drivers table with latitude, longitude and a spatial index. Every report rewrites a row, appends a write-ahead log record and moves a spatial index entry. Vacuum falls behind. And a read replica that lags four seconds serves positions that are already useless.", P,
 "C: So this number forces the first decision of the design: live positions live in memory, overwrite-only, and losing one is fine because the next arrives in four seconds. Only one-second batches of history are written durably.", P,
 "C: You will see it again in V1's two stores, in challenge four when a shard dies, and in chapter five as the crossover."],
 ref="E-loc")

estimate("Estimates · 2 of 7 · the live index in memory", "One gigabyte: it fits, so shard for blast radius",
  "5 M drivers × ~200 B per entry (id, cell, lat, lng, time) ≈ <b>1 GB</b> worldwide",
  "One commodity server: 64–256 GB of RAM. <b>Not crossed</b>: we use under 2 % of one box",
  "One global in-memory index is easy to fit, but one crash or one bad deploy blinds every city at once",
  "Shard by <b>city</b>, for blast radius and independent leadership, not for capacity",
  ["V1", "C4"], [
 "C: Second: how big is that memory?", P,
 "C: Five million entries at about two hundred bytes each: driver ID, cell, latitude, longitude, time. About one gigabyte worldwide.", P,
 "C: One commodity server has sixty-four to two hundred and fifty-six gigabytes. This number does not cross its threshold: we would use under two percent of one box.", P,
 "C: So the naive design, one global in-memory index, would fit. What breaks it is not memory, it's failure: one crash or one bad deploy blinds every city at once.", P,
 "C: That makes the decision: shard by city, because the interviewer said cities are independent. We shard for blast radius and leadership, not for capacity. A number that doesn't cross its threshold is still a decision.", P,
 "C: It comes back in V1 and in challenge four, where a shard dies."],
 ref="E-mem")

estimate("Estimates · 3 of 7 · ride requests", "2,100 requests a second, and one city at the same rate",
  "350 trips/s × 2 attempts × 3 peak = <b>2,100/s</b>. NYE: one city at 10 × its peak, also <b>2,100/s</b>",
  "One PostgreSQL primary: ~10–50 k small transactions/s <i>(illustrative)</i>. <b>Not crossed</b>: 4–20 × headroom",
  "Nothing breaks on volume. The danger is <b>two writers racing for one row</b>",
  "Claims as <b>durable conditional writes</b> in PostgreSQL; 4,200 per 2 s tick fit one process per city",
  ["C1", "V2"], [
 "C: Third, the request side.", P,
 "C: Thirty million trips a day is about three hundred and fifty a second. Doubled for retries and re-matches, tripled for the evening peak: two thousand one hundred requests a second worldwide. And on New Year's Eve, one big city at ten times its own peak reaches the same two thousand one hundred, for about ten minutes.", P,
 "C: Compared with one PostgreSQL primary, at ten to fifty thousand small transactions a second, this does not cross the threshold. Four to twenty times headroom.", P,
 "C: So the naive design does not break on volume. That's important: claims are six hundred times fewer than location writes. The danger on this path is not throughput. It's two writers racing for one row.", P,
 "C: So claims can be exact, durable conditional writes in regional PostgreSQL. And four thousand two hundred requests per two-second tick fit in one process per city.", P,
 "C: That is challenge one and version two."],
 ref="E-req")

estimate("Estimates · 4 of 7 · contention", "How often do two riders want the same driver?",
  "4,200 per tick; 30 % downtown over 17 cells ≈ <b>74 per cell</b> vs ~180 drivers. 74 × 73 ÷ 2 ÷ 180 ≈ <b>15 pairs per cell per tick</b>",
  pid("S1") + " allows <b>zero</b> double assignments: any rate above 0 needs a claim",
  "&ldquo;Nearest available wins&rdquo;: ~15 pairs per hot cell pick the same driver; <b>~1 in 5</b> loses",
  "An <b>atomic claim</b>, plus retries or a <b>single writer per city</b>",
  ["C1", "R2"], [
 "C: Fourth, the number most candidates never compute: contention. How often do two riders want the same driver?", P,
 "C: In the New Year's Eve city, two thousand one hundred requests a second times a two-second window is four thousand two hundred requests per tick. Say thirty percent are downtown, spread over seventeen cells: about seventy-four requests per cell per tick, against about a hundred and eighty drivers. If nearest choices were uniform, the expected colliding pairs are seventy-four times seventy-three over two, divided by a hundred and eighty: about fifteen pairs per cell, every tick. Uniform is optimistic; real requests cluster.", P,
 f"C: The threshold here is not a capacity. It's the property: {ps('S1')} allows zero double assignments. So any rate above zero needs a claim primitive.", P,
 "C: The naive design, nearest available driver wins, hands the same driver to about fifteen pairs per hot cell every two seconds. About one request in five loses its first choice.", P,
 "C: So this number forces an atomic claim per driver. And it forces a choice we'll make in challenge one: retry the losers, or have a single writer per city so the race never happens.", P,
 "C: It's used in challenge one, and it's the number that breaks runner-up R2."],
 ref="E-contention", kind="contention")

estimate("Estimates · 5 of 7 · density", "Downtown: 180 drivers a cell. Suburb: half a driver",
  "Res-8 cell ≈ 0.74 km². Downtown 3,000 ÷ 17 cells ≈ <b>180/cell</b>, busiest > 300. Suburb ≈ <b>0.5/cell</b>",
  "The ETA ranker wants ~<b>20 candidates</b> per request: enough to choose, few enough to route",
  "One fixed cell: <b>0</b> candidates when the car is 50 m over the edge; <b>300+</b> downtown",
  "Expand rings <code>k = 1 → 2 → 3</code> until 20; index cells over 300 drivers at <b>res 9</b> (0.1 km²) as well",
  ["C3"], [
 "C: Fifth, density, because one number would hide the problem.", P,
 "C: An H3 resolution-eight cell is about three quarters of a square kilometre. Downtown at rush hour, three thousand drivers inside two kilometres, over seventeen cells: about a hundred and eighty per cell, and the busiest over three hundred. In a quiet suburb, half a driver per cell.", P,
 "C: The threshold comes from the next stage: the ETA ranker wants about twenty candidates per request. Enough to choose well, few enough to route.", P,
 "C: A fixed one-cell lookup fails at both ends: zero candidates in the suburb, when the nearest car is fifty metres over the edge, and three hundred downtown, flooding the ranker.", P,
 "C: So the query must adapt: expand rings until twenty candidates, and give crowded cells a finer resolution-nine index as well.", P,
 "C: That's challenge three."],
 ref="E-density")

estimate("Estimates · 6 of 7 · road ETAs", "42,000 ETA pairs a second, not 6 million",
  "2,100 req/s × 20 shortlisted = <b>42,000 pairs/s</b>. Without a shortlist: × 3,000 nearby drivers ≈ <b>6.3 M/s</b>",
  "A routing call answers a few thousand pairs in ~100–300 ms <i>(illustrative)</i>; millions/s is a fleet",
  "Route every nearby driver: <b>150 ×</b> the work, mostly for drivers nobody picks",
  "Shortlist 20 by straight line first, then <b>one batched ETA matrix per tick</b>, cached by cell pair",
  ["C5"], [
 "C: Sixth: road travel times, because straight-line distance lies near rivers and one-way streets.", P,
 "C: Two thousand one hundred requests a second, twenty shortlisted drivers each, is forty-two thousand ETA pairs a second. Without a shortlist, against three thousand nearby drivers, six point three million a second.", P,
 "C: A routing service answers a matrix of a few thousand pairs in roughly a hundred to three hundred milliseconds. Millions a second would be a routing fleet of its own.", P,
 "C: So the naive design, rank every nearby driver by road ETA, costs a hundred and fifty times more routing work, almost all of it for drivers nobody will pick.", P,
 "C: This forces a funnel: shortlist twenty by straight line, then one batched ETA matrix per tick, cached by cell pair.", P,
 "C: That's challenge five."],
 ref="E-eta")

estimate("Estimates · 7 of 7 · the latency budget", "Why the batch window is 2 seconds and not 4",
  "5 s − 0.5 s push − 0.7 s lookup, ETA, claim = <b>3.8 s</b> of room",
  pid("L1") + ": an offer on the driver's phone within <b>5 s</b>, p95 (the clarifying answer)",
  "A 4 s window fits once; one slow ETA call or lost claim goes <b>past 5 s</b>",
  "A window of <b>≤ 2 s</b>, leaving <b>1.8 s</b> spare for one ETA fallback or one claim retry",
  ["R2", "C5"], [
 "C: The last number is a derived budget, not a volume. Why would the batch window be two seconds?", P,
 "C: Start from five seconds at the ninety-fifth percentile. Subtract what is fixed: half a second to push the offer to the phone, and seven tenths of a second for the cell lookup, the ETA matrix and the claim. That leaves three point eight seconds of room for waiting.", P,
 f"C: The threshold is the requirement itself: {ps('L1')}, five seconds from tap to offer.", P,
 "C: A four-second window would fit exactly once. Then one slow ETA call, or one lost claim that has to retry, pushes the request past five seconds.", P,
 "C: So the window is at most two seconds, and one point eight seconds stay spare for one ETA fallback or one claim retry.", P,
 "C: We spend that spare in runner-up R2, and the window itself in challenge five."],
 ref="E-budget", kind="budget")

S(dia("Estimates · the budget as one bar", "5 seconds, stage by stage, with the spare named", "budget",
      chip=chips("initial target", "p95 ≤ 5 s"), cap="The derived 5 s budget: 0.5 s push + 0.7 s lookup, ETA and claim + 2 s window = 3.2 s; 1.8 s spare for one retry"), [
 "C: The same budget as one bar: half a second of push, seven tenths of a second of lookup, ETA and claim, a two-second window, and one point eight seconds spare, which is exactly one retry."])

S(plain("Estimates · summary", "Seven numbers and the decision each one made", table(["Number", "Arithmetic", "Decision it forced"], [
  ["<b>1.25 M writes/s</b>", "5 M drivers ÷ 4 s", "positions in RAM, overwrite-only"],
  ["<b>1 GB</b>", "5 M × 200 B", "fits one box: shard by city for blast radius"],
  ["<b>2,100 req/s</b>", "350/s × 2 × 3", "claims as conditional writes in PostgreSQL"],
  ["<b>~15 pairs / cell / tick</b>", "74 requests vs 180 drivers", "an atomic claim; a single writer per city"],
  ["<b>180 vs 0.5 per cell</b>", "3,000 ÷ 17 cells; suburb", "k-ring expansion to 20; res 9 for hot cells"],
  ["<b>42,000 pairs/s</b>", "2,100 × 20", "shortlist; one ETA matrix per tick"],
  ["<b>2 s window</b>", "5 − 0.5 − 0.7 = 3.8 s", "1.8 s spare for one retry"]], "bt xs mx")), [
 "C: On one slide, as I'd leave it on the whiteboard.", P,
 "C: One point two five million writes a second: positions in memory.", P,
 "C: One gigabyte: shard by city for blast radius.", P,
 "C: Two thousand one hundred requests a second: claims in PostgreSQL.", P,
 "C: Fifteen colliding pairs per cell per tick: an atomic claim and a single writer.", P,
 "C: A hundred and eighty against half a driver per cell: expanding rings.", P,
 "C: Forty-two thousand pairs: a shortlist and one matrix per tick.", P,
 "C: And a two-second window that keeps one retry inside five seconds.",
 "N: Notice every row ends in a decision, not a number. That is what is graded in this chapter."])
