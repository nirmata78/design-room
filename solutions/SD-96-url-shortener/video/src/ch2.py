from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope: every major number as a causal chain ─────────────────────────
# GUIDELINES §3.3 (issue #18): calculation → threshold (named, labelled) → the naive design and how it breaks → what it forces,
# and where the number is used later. A number that does not cross its threshold says so: that is a decision too.
chapter(2, "Estimates", 1, "Seven numbers, each one ending in a decision", [
 "C: Numbers next. For each one I say which capacity it's compared with, what the obvious design is, how that design breaks at this number, and what it forces. Seven numbers. Every figure is illustrative, and every one starts from the scale line."])

estimate("Estimates · 1 of 7 · how many codes", "12 billion links: seven characters, not six",
  "100 M/month × 12 × 10 years = <b>1.2 × 10¹⁰</b> links. 62⁶ = 5.7 × 10¹⁰ (<b>21 %</b> full); 62⁷ = 3.5 × 10¹² (<b>0.34 %</b> full)",
  "A random code collides with probability = <b>how full the space is</b> (the primer's rule)",
  "Six characters, or a hash of the URL cut to six: at year ten <b>one create in five</b> collides, and the space runs out after ~50 years",
  "<b>Seven characters</b>: 290× headroom, one collision in ~300 draws at year ten. Creates average <b>40/s</b>: throughput is not the problem",
  ["ch3", "C5"], [
 "C: First, how many codes we need, because that sets the length.", P,
 "C: A hundred million links a month, twelve months, ten years: twelve billion links. Six characters of base sixty-two are fifty-seven billion codes, so we'd be twenty-one percent full. Seven characters are three and a half trillion: a third of one percent.", P,
 "C: The threshold is the primer's rule: a random code collides with probability equal to how full the space is.", P,
 "C: So the naive design, six characters, or a hash of the URL cut to six, collides on one create in five by year ten, and the space is gone in about fifty years.", P,
 "C: This forces seven characters: two hundred and ninety times headroom. And notice the create rate: a hundred million a month is forty a second on average. Writes are tiny; uniqueness is the problem, not throughput.", P,
 "C: Chapter three uses it to choose how codes are made, and challenge five comes back to it."],
 ref="E-codes")

estimate("Estimates · 2 of 7 · collisions and the alias race", "1.4 retries a second, and one alias asked for twice",
  "Peak 400 creates/s × 0.34 % = <b>1.4 retries/s</b>; a second retry: 0.34 %² ≈ <b>10⁻⁵</b>. An alias: two owners ask for <code>spring-sale</code> 3 ms apart",
  "A retry is one more insert, <b>~5 ms</b>, against a <b>200 ms</b> create p99: <b>not crossed</b>",
  "<b>Check, then insert</b>: both requests read “free” at 10:00:00.001, both insert; one owner's printed flyer opens the other's page",
  "<b>The primary key decides</b>: <code>INSERT … ON CONFLICT DO NOTHING</code>. A random code retries; an alias gets <code>409</code>. No lock, no read first",
  ["ch3", "C5"], [
 "C: Second, contention: how often two creates want the same code.", P,
 "C: At the peak of four hundred creates a second, with the space a third of a percent full, about one and a half creates a second draw a code that's taken. A second collision in a row is one in a hundred thousand. And aliases collide on purpose: two owners asking for spring sale three milliseconds apart.", P,
 "C: A retry costs one more insert, about five milliseconds, against a two-hundred-millisecond create budget. Not crossed.", P,
 "C: So the naive risk isn't the rate; it's the pattern. Check whether the code exists, then insert it. Both requests read free in the same millisecond, both insert, and one owner's printed flyer now opens somebody else's page.", P,
 f"C: This forces the store to decide: the code is the primary key, and an insert that conflicts does nothing and says so. A random code just draws again; an alias gets a four-oh-nine. No lock, and no read before the write. That's {ps('S1')} and {ps('L1')} together.", P,
 "C: Chapter three writes that insert, and challenge five revisits it across regions."],
 ref="E-collide", kind="contention")

estimate("Estimates · 3 of 7 · redirects", "4,000 redirects a second: the store must not be on the path",
  "10 B ÷ 2.6 M s ≈ <b>3,900/s</b>, call it 4,000; <b>100 : 1</b> against creates",
  "One PostgreSQL primary: <b>~10–50 k</b> primary-key reads/s <i>from memory</i> (illustrative); from disk, a few ms each",
  "Every redirect reads the store: the average fits, but the table is <b>6 TB</b> (next), so reads hit disk, p99 misses 20 ms, and the store's availability is the redirect's",
  "<b>Cache-aside in V1</b>: the store sees only misses, ~1 % = <b>~40/s</b>",
  ["V1", "C1"], [
 "C: Third, the read rate.", P,
 "C: Ten billion redirects over the two and a half million seconds of a month is about thirty-nine hundred a second. Call it four thousand: a hundred reads for every create.", P,
 "C: One PostgreSQL primary serves tens of thousands of primary-key reads a second, if the rows are in memory. From disk, each read costs milliseconds.", P,
 "C: So the naive design, every redirect reading the store, fits on average and fails anyway. The table is six terabytes, as the next number shows, so reads hit disk and the tail misses twenty milliseconds. And four nines for the redirect would mean four nines for the database.", P,
 "C: This forces a cache in version one: read the cache, and only on a miss, the store. At a ninety-nine percent hit rate, the store sees about forty reads a second.", P,
 "C: V1 is built on it, and challenge one tests what happens when one key is all of that traffic."],
 ref="E-reads")

estimate("Estimates · 4 of 7 · memory", "6 terabytes in all, 100 gigabytes that matter",
  "1.2 × 10¹⁰ × ~500 B (code, URL ~200 B, owner, dates, index) = <b>6 TB</b>; 18 TB with replicas. Clicked in a month: ~200 M links × 500 B = <b>100 GB</b> <i>(to measure)</i>",
  "A cache node: <b>~25–60 GB</b> usable; a database primary is comfortable to <b>~1–2 TB</b> <i>(illustrative)</i>",
  "Cache the whole table: 6 TB of RAM, 100+ nodes. Or one primary with 6 TB and 12 B rows: one failure domain, and a vacuum that never ends",
  "A <b>shared cache of ~100 GB</b> (6 shards of 17 GB, LFU); the store <b>sharded by code</b>, 16 shards of ~375 GB",
  ["V1", "ch5"], [
 "C: Fourth, memory: what fits where.", P,
 "C: Twelve billion links at about five hundred bytes each, the code, a two-hundred-byte URL on average, the owner, the dates and the index, is six terabytes; eighteen with replicas. But only the links people actually click need to be fast. Say two hundred million are clicked in a month: a hundred gigabytes. That's an assumption to measure, not a fact.", P,
 "C: A cache node holds a few tens of gigabytes usefully. A database primary is comfortable up to a terabyte or two.", P,
 "C: So both naive designs fail. Caching the whole table needs six terabytes of RAM. And one primary with six terabytes and twelve billion rows is one failure domain with maintenance that never finishes.", P,
 "C: This forces a shared cache of about a hundred gigabytes, six shards with least-frequently-used eviction, and the store sharded by code: sixteen shards of a few hundred gigabytes. The code is the only key the redirect uses, so it's the shard key.", P,
 "C: V1 uses both; chapter five turns the hundred gigabytes into the crossover."],
 ref="E-memory")

estimate("Estimates · 5 of 7 · one hot key", "40,000 clicks a second on one code",
  "One key lives on <b>one</b> cache shard: 40,000/s = <b>40 %</b> of a ~100 k ops/s shard <i>(illustrative)</i>. A 200 ms restart: 40,000 × 0.2 = <b>8,000</b> identical misses",
  "<b>One shard</b> for the key; <b>one row</b> in the store behind it",
  "“It's cached”: one copy on one node. Its p99 climbs for every code on it, and a cold moment sends <b>8,000 queries to one row</b>",
  "A copy of the hot answer <b>on every redirect server</b>: 40 servers × 1,000/s from memory, and <b>one miss per server</b> (single flight)",
  ["C1", "R1"], [
 "C: Fifth: the peak that isn't spread out.", P,
 "C: A viral link is forty thousand clicks a second on one code. A key lives on one cache shard, so that's forty percent of a shard that does about a hundred thousand simple operations a second. And if that shard restarts and doesn't answer for two hundred milliseconds, forty thousand times nought point two is eight thousand misses, all for the same key.", P,
 "C: The threshold is one shard for the key, and one row in the store behind it.", P,
 "C: So the naive answer, it's cached, means one copy on one node. That node's tail grows for every other code it holds, and one cold moment sends eight thousand identical queries to one row.", P,
 "C: This forces copies of the hot answer on every redirect server. Forty servers at a thousand a second each, from their own memory, and when they miss, one lookup per server, not one per click.", P,
 "C: That's challenge one, and the number runner-up R1 is measured against."],
 ref="E-hot")

estimate("Estimates · 6 of 7 · counting", "4,000 counts a second, 40,000 on one row",
  "4,000 clicks/s × ~200 B = <b>0.8 MB/s</b>, ~70 GB a day raw. One link: <b>40,000</b> increments/s on one row",
  "One row: each update waits for the last commit, <b>~1 ms</b> → <b>≤ 1,000</b> updates/s <i>(illustrative)</i>",
  "<code>UPDATE … SET clicks = clicks + 1</code> per click: 40× over on the viral row; workers queue on the lock and the redirect waits",
  "Record the click <b>after the answer</b>, into a <b>log</b>, and count <b>per minute</b> off the path; say how fresh (<code>asOf</code>)",
  ["C3"], [
 "C: Sixth, counting.", P,
 "C: Four thousand clicks a second at about two hundred bytes an event is under a megabyte a second: seventy gigabytes a day. Not much. But on the viral link it's forty thousand increments a second, on one row.", P,
 "C: One row can take about a thousand serial updates a second, because each one waits for the previous commit.", P,
 "C: So the naive count, an update per click, is forty times over on the viral row. Workers queue on the row lock, and the redirect, which waits for its worker, slows with them.", P,
 "C: This forces the click to be recorded after the answer, into a log, and counted per minute somewhere else, with the counts saying how fresh they are.", P,
 "C: Challenge three builds it."],
 ref="E-clicks")

estimate("Estimates · 7 of 7 · the redirect budget", "20 ms: 8 used, 12 spare, and none for a write",
  "0.5 parse + 2 shared cache + 5 store miss + 0.5 respond = <b>8 ms</b> on the worst normal path; <b>12 ms</b> spare",
  pid("L2") + ": <b>p99 &lt; 20 ms</b> at the server",
  "A synchronous click write (1 ms to 900 ms on a hot row), a cross-region read (<b>70–150 ms</b>) or a safety check per click (~50 ms): each one alone blows it",
  "<b>One miss</b> allowed; <b>nothing synchronous</b> after the lookup; <b>every read regional</b>",
  ["C1", "C3", "C5"], [
 "C: The last number is a budget, derived by subtraction.", P,
 "C: Half a millisecond to parse the request. Two for the shared cache. Five if we also miss to the store. Half to write the response. Eight milliseconds on the worst normal path, twelve spare.", P,
 f"C: The threshold is the requirement itself: {ps('L2')}.", P,
 "C: The naive additions can't fit. A synchronous click write is a millisecond on a quiet row and nine hundred on a hot one. A read from another region is seventy to a hundred and fifty. A safety check on every click is about fifty. Any one of them alone blows the budget.", P,
 "C: So the spare is for a garbage-collection pause and a slow shard, never for a write: one miss allowed, nothing synchronous after the lookup, and every read served in the user's region.", P,
 "C: Challenges one, three and five each spend from this budget."],
 ref="E-budget", kind="budget")

S(dia("Estimates · the budget as one bar", "Twenty milliseconds, stage by stage, with the spare named", "budget",
      chip=chips("initial target", "p99 < 20 ms"),
      cap="The 20 ms redirect budget: 8 ms on a double miss, 12 ms spare"), [
 "C: The same budget as one bar: three milliseconds to parse, ask the shared cache and respond, five for a miss to the store. Eight milliseconds used, twelve spare, and the spare is not for sale."])

S(plain("Estimates · summary", "Seven numbers and the decision each one made", table(["Number", "Arithmetic", "Decision it forced"], [
  ["<b>12 B links</b>", "100 M × 120 months; 62⁷ is 0.34 % full", "seven characters"],
  ["<b>1.4 retries/s</b>", "400/s × 0.34 %; an alias asked twice", "the primary key decides"],
  ["<b>4,000/s</b>", "10 B ÷ 2.6 M s; 100 : 1", "cache-aside; the store sees misses"],
  ["<b>6 TB · 100 GB</b>", "12 B × 500 B; 200 M hot", "16 store shards; a 100 GB cache"],
  ["<b>40,000/s on one key</b>", "40 % of a shard; 8,000 cold misses", "copies in memory; single flight"],
  ["<b>40,000 updates/s</b>", "one row ≤ 1,000/s", "a click log, counted per minute"],
  ["<b>8 of 20 ms</b>", "0.5 + 2 + 5 + 0.5; 12 spare", "nothing synchronous after the lookup"]], "bt xs mx") +
  line("Smaller numbers kept for later: creates are 40/s on average; a range of 1,000 IDs lasts 2.5 s at the 400/s peak; the click log is 70 GB a day.", "")), [
 "C: On one slide, as I'd leave it on the whiteboard.", P,
 "C: Twelve billion links: seven characters.", P,
 "C: One and a half retries a second, and an alias asked for twice: the primary key decides.", P,
 "C: Four thousand redirects a second: the store sees only misses.", P,
 "C: Six terabytes, a hundred gigabytes hot: sixteen shards and a hundred-gigabyte cache.", P,
 "C: Forty thousand on one key: copies in every server's memory, and one miss per server.", P,
 "C: Forty thousand updates on one row: a click log, counted per minute.", P,
 "C: And eight of twenty milliseconds: nothing synchronous after the lookup.", P,
 "C: Two smaller numbers I'll need later: creates are forty a second on average, and a block of a thousand I-Ds lasts two and a half seconds at the peak. The click log is seventy gigabytes a day."])
