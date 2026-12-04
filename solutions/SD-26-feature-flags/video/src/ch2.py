from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope: every major number as a causal chain ─────────────────────────
# GUIDELINES §3.3 (issue #18): calculation → threshold (named, labelled) → the naive design and how it breaks → what it forces,
# and where the number is used later. A number that does not cross its threshold says so: that is a decision too.
chapter(2, "Estimates", 1, "Seven numbers, each one ending in a decision", [
 "C: Numbers next. For each one I say which capacity it's compared with, what the obvious design is, how that design breaks at this number, and what it forces. Seven numbers. Every figure is illustrative, and every one starts from the scale line."])

estimate("Estimates · 1 of 7 · flag checks", "200 million checks a second: no network allowed",
  "10,000 instances × 20,000 checks/s = <b>200 M/s</b> at peak; ~10 checks per request, so ~2,000 requests/s per instance",
  "A remote call in the same zone: <b>~0.5–1 ms</b>; one evaluation node: ~20–50 k calls/s <i>(illustrative)</i>. 200 M/s ≈ <b>4,000–10,000 nodes</b>",
  "A flag service called per check: +5–10 ms on every request, a second fleet bigger than the product, and an outage of it is an outage of everything",
  "Evaluate <b>in process</b>: 20,000 × ~1 µs = <b>2 % of a core</b>, from an <b>immutable</b> ruleset read without a lock",
  ["V1", "C2"], [
 "C: The check rate first, because it decides the shape of everything else.", P,
 "C: Ten thousand instances, each evaluating twenty thousand flags a second at the daily peak: two hundred million checks a second. That's about ten checks per request.", P,
 "C: Compared with what? A remote call inside a zone costs half a millisecond to a millisecond, and one evaluation node serves tens of thousands of calls a second. Two hundred million a second is four to ten thousand nodes. Illustrative, but the order of magnitude is the point.", P,
 "C: So the naive design, a flag service called per check, adds five to ten milliseconds to every request, needs a fleet bigger than the product it serves, and makes its own outage everyone's outage.", P,
 f"C: This forces the first decision: evaluate in process. Twenty thousand checks at about a microsecond each is two percent of a core, as long as the ruleset is immutable, so no check ever takes a lock. That is {ps('S1')}.", P,
 "C: V1 is built on it, and challenge two tests what happens when the thing that feeds that memory is down."],
 ref="E-checks")

estimate("Estimates · 2 of 7 · polling the ruleset", "A 30 s poll is six times the kill budget",
  "5,000 flags × ~1 KB = 5 MB; one service uses ~300 → <b>300 KB</b>. 10,000 × 300 KB ÷ 30 s = <b>100 MB/s</b>; ÷ 5 s = <b>600 MB/s</b> = 4.8 Gbps = <b>51.8 TB/day</b>",
  pid("L1") + ": a kill on 99 % of servers in <b>5 s</b>. Real change: 400 a day × ~1 KB × 10,000 = <b>4 GB/day</b>",
  "Poll the whole ruleset: every 30 s misses the kill by <b>25 s</b>; every 5 s ships 51.8 TB a day to deliver 4 GB, <b>13,000×</b> the bytes",
  "Send <b>only what changed</b>, as a <b>versioned delta</b>, and push it; a poll stays only as a fallback",
  ["C1", "ch5"], [
 "C: Second, how the ruleset gets there, and what polling costs.", P,
 "C: Five thousand flags at about a kilobyte each is five megabytes in total. A service uses about three hundred of them: three hundred kilobytes. Ten thousand instances polling that every thirty seconds is a hundred megabytes a second. Every five seconds, six hundred: almost five gigabits, or fifty-two terabytes a day.", P,
 f"C: The threshold is {ps('L1')}: a kill on ninety-nine percent of servers in five seconds. And the real change is tiny: four hundred changes a day, a kilobyte each, to ten thousand instances, is four gigabytes a day.", P,
 "C: So the naive design fails either way. Every thirty seconds misses the kill budget by twenty-five seconds. Every five seconds ships fifty-two terabytes a day to deliver four gigabytes: thirteen thousand times the bytes.", P,
 "C: This forces the second decision: send only what changed, as a versioned delta, and push it. Polling survives only as a fallback.", P,
 "C: Challenge one uses this number, and chapter five turns the thirty-second poll into the crossover."],
 ref="E-poll")

estimate("Estimates · 3 of 7 · polling with an ETag", "Cheap while idle; 5–8 s and 3 GB when it matters",
  "Every 5 s: 10,000 ÷ 5 = <b>2,000 requests/s</b>, nearly all <code>304</code>. A widely used flag changes: up to 10,000 × 300 KB = <b>3 GB</b> inside one 5 s window",
  pid("L1") + ": <b>5 s</b>. Worst case of a poll = period 5 s + jitter and a GC pause ~1–2 s + one retry ~1 s = <b>5–8 s</b>",
  "An ETag poll fixes the idle cost but not the change: the kill arrives after the slowest poll, and every instance misses its ETag at once, a <b>herd</b> on the flag service",
  "A poll can't carry a kill; it is the <b>fallback</b>. The version doubles as the <code>ETag</code>, so an unchanged ruleset costs a <code>304</code>",
  ["R1", "C1"], [
 "C: Third, the clever poll an interviewer will suggest: every five seconds, with an ETag.", P,
 "C: While nothing changes it's cheap: two thousand requests a second, nearly all answered three-oh-four, not modified. But when a widely used flag changes, every instance that holds it misses its ETag in the same five-second window. Up to ten thousand times three hundred kilobytes: three gigabytes at once, to deliver a one-kilobyte edit.", P,
 "C: The threshold is the kill budget again. A poll's worst case is its period, plus jitter and a garbage-collection pause, plus one retry when the herd makes the first fetch time out: five to eight seconds.", P,
 "C: So the ETag fixes the idle cost and nothing else. The kill still waits for the slowest poll, and every change starts a herd.", P,
 "C: It forces the poll into the role of a fallback. What it keeps: the version as the ETag, so an unchanged ruleset costs a three-oh-four.", P,
 "C: This is runner-up R1 in challenge one."],
 ref="E-etag")

estimate("Estimates · 4 of 7 · streams", "10,000 long-lived connections, and who holds them",
  "One stream per instance: <b>10,000</b>; ÷ 3 regions ≈ <b>3,300 per region</b>. Reconnect after a restart over 2 s of jitter: ~1,650/s per region",
  "One stream-serving process holds ~20–50 k idle connections <i>(illustrative)</i>: <b>not crossed</b> on count",
  "Give every instance a watch on a consensus store: 10,000 watchers on the cluster that runs locks and elections; after lost history, <b>3 GB</b> of re-lists",
  "A <b>relay tier</b> holds the streams (3 per region, for redundancy) and reads the store with ~9 connections; clients <b>resume by version</b>",
  ["R2", "C1"], [
 "C: Fourth: pushing means holding connections. Who holds them?", P,
 "C: One stream per instance is ten thousand streams, about thirty-three hundred per region. If a relay restarts, its clients reconnect over two seconds of jitter: about sixteen hundred reconnects a second per region.", P,
 "C: One process that serves streams can hold tens of thousands of idle connections. So this number does not cross its threshold on count. Three relays per region are for redundancy, not capacity.", P,
 "C: The naive design hands the streams to a store that can already watch, a consensus store. Then ten thousand watchers sit on the cluster that runs the company's locks and leader elections, and whenever its history is compacted, ten thousand instances re-list three hundred kilobytes each: three gigabytes from the most sensitive store we have.", P,
 "C: This forces a small relay tier between the store and the fleet. The store sees nine readers, not ten thousand, and a client that reconnects resumes from its version.", P,
 "C: That's runner-up R2 in challenge one, and the relays of version two."],
 ref="E-streams")

estimate("Estimates · 5 of 7 · contention on the version", "Changes collide 0.2 % of the time: one counter row is enough",
  "400 changes/day = <b>0.005/s</b>; a busy minute: ~20 = <b>0.33/s</b>. Row held ~5 ms: P(wait) ≈ 0.33 × 0.005 ≈ <b>0.2 %</b>",
  "One row lock serialises ~1 ÷ 5 ms = <b>200 commits/s</b>: <b>not crossed</b> by ~600×",
  "A database <b>sequence</b>: numbers are handed out outside the transaction, so 814 can commit before 813 and a rollback leaves a hole; a reader that saw 814 skips 813 for ever",
  "A <b>counter row per environment</b>, incremented in the change's transaction: <b>in order, no gaps</b>; the queueing is free",
  ["ch3", "C1"], [
 "C: Fifth, contention, because the whole delivery design will hang on one number per environment that only ever goes up by one.", P,
 "C: Twelve thousand changes a month is four hundred a day: one every three and a half minutes on average. A busy incident minute might see twenty: a third of a change per second. If each change holds a counter row for about five milliseconds, the chance that one change waits for another is about two tenths of a percent.", P,
 "C: One row lock serialises about two hundred commits a second. We're six hundred times below that. Not crossed.", P,
 "C: So the naive risk isn't contention; it's the obvious tool. A database sequence hands out numbers outside the transaction. Eight fourteen can commit before eight thirteen, and a rolled-back change leaves a hole that never fills. A reader that already saw eight fourteen would skip eight thirteen for ever.", P,
 "C: This forces a counter row per environment, incremented inside the change's own transaction. Versions commit in order, with no gaps, and at this rate the queueing is free.", P,
 "C: Chapter three writes that transaction, and challenge one builds delivery on it."],
 ref="E-versions", kind="contention")

estimate("Estimates · 6 of 7 · phones", "50,000 fetches a second when a campaign lands",
  "30 M × 10 opens ÷ 86,400 s ≈ <b>3,500/s</b>; a campaign: 10 % of 30 M in 60 s = <b>50,000/s</b>. ~200 flags ≈ <b>18 KB</b> gzip",
  "A flag service sized for edits: a few nodes, a few thousand per-user evaluations/s each <i>(illustrative)</i>; an edge cache serves the same object at ~any rate",
  "Phones ask the flag service to evaluate: 50,000 uncachable calls/s with user data; p99 40 ms → seconds, and edits time out",
  "<b>One cacheable object per app and schema version</b> at the edge, evaluated on the device; 50,000/s × 18 KB = 900 MB/s at worst, mostly <code>304</code>s",
  ["C3"], [
 "C: Sixth, phones: a client we can't redeploy and can't trust with secrets.", P,
 "C: Thirty million daily users opening the app ten times a day is about thirty-five hundred fetches a second. A marketing push that gets a tenth of them to open in one minute is fifty thousand a second. A phone needs about two hundred flags: a hundred kilobytes, eighteen compressed.", P,
 "C: The flag service is sized for edits: a few nodes, a few thousand per-user evaluations a second each. An edge cache serves one object at almost any rate.", P,
 "C: So the naive design, phones asking the flag service to evaluate for them, sends fifty thousand uncachable calls a second, each carrying user data. Latency goes from forty milliseconds to seconds, and the engineers' edits time out with it.", P,
 "C: This forces one cacheable object per app and schema version, at the edge, evaluated on the device. Even if every fetch missed, that's nine hundred megabytes a second from a CDN, and most are three-oh-fours.", P,
 "C: Challenge three builds it."],
 ref="E-phones")

estimate("Estimates · 7 of 7 · the kill budget", "5 seconds: 2 to deliver, 3 to survive a reconnect",
  "5 s − 0.5 commit and wake the relays − 1.0 relay read and fan-out to 3,300 streams − 0.5 apply in the SDK = <b>3 s</b> spare",
  pid("L1") + ": <b>99 % of servers in 5 s</b> (the clarifying answer)",
  "A 5 s poll has no spare at all: its period alone is the budget; a relay restart with 0–5 s of reconnect jitter would also blow it",
  "Push, ≤ 2 s; reconnect jitter capped at <b>2 s</b> + ~0.5 s to resume, so a reconnect fits the 3 s spare; relays rolled <b>one at a time</b>",
  ["C1", "C5"], [
 "C: The last number is a budget, derived by subtraction.", P,
 "C: Start from five seconds. Half a second to commit the change and wake the relays. A second for each relay to read it and write it to its thirty-three hundred streams. Half a second for the SDK to build and swap the new ruleset. Two seconds used, three spare.", P,
 f"C: The threshold is the requirement itself: {ps('L1')}.", P,
 "C: The naive designs can't fit. A five-second poll spends the whole budget on its period. And even a stream would blow it if a restarted relay let clients reconnect over five seconds of jitter.", P,
 "C: So the spare decides two settings: reconnect jitter is capped at two seconds, plus about half a second to resume, which fits inside the three spare; and relays are restarted one at a time, never together.", P,
 "C: Challenge one spends this budget, and challenge five measures it."],
 ref="E-budget", kind="budget")

S(dia("Estimates · the budget as one bar", "Five seconds, stage by stage, with the spare named", "budget",
      chip=chips("initial target", "p99 ≤ 5 s"),
      cap="The 5 s kill budget: 2 s across commit, fan-out and apply; 3 s spare for a reconnect"), [
 "C: The same budget as one bar: half a second to commit and notify, a second to fan out, half a second to apply. Two seconds used, three spare, and the spare has a job: a reconnect."])

S(plain("Estimates · summary", "Seven numbers and the decision each one made", table(["Number", "Arithmetic", "Decision it forced"], [
  ["<b>200 M checks/s</b>", "10,000 × 20,000/s", "evaluate in process, ~1 µs, lock-free"],
  ["<b>100 MB/s · 30 s</b>", "10,000 × 300 KB ÷ 30 s; 4 GB/day of real change", "versioned deltas, pushed"],
  ["<b>5–8 s · 3 GB a change</b>", "5 s poll + jitter + retry; 10,000 × 300 KB", "a poll is only the fallback"],
  ["<b>10,000 streams</b>", "3,300 per region", "a relay tier; resume by version"],
  ["<b>0.2 % collisions</b>", "0.33 changes/s × 5 ms", "one counter row: gapless, in order"],
  ["<b>50,000 fetches/s</b>", "10 % of 30 M in 60 s; 18 KB each", "one cached object per app version"],
  ["<b>2 s of 5 s</b>", "0.5 + 1.0 + 0.5; 3 s spare", "jitter ≤ 2 s; relays one at a time"]], "bt xs mx") +
  line("Smaller numbers kept for later: the audit is 12,000 × 2 KB = 24 MB a month, ~2 GB in 7 years; 100 M users ÷ 10,000 buckets = 10,000 users a bucket.", "")), [
 "C: On one slide, as I'd leave it on the whiteboard.", P,
 "C: Two hundred million checks: in process.", P,
 "C: A hundred megabytes a second and thirty seconds: push deltas.", P,
 "C: Five to eight seconds and three gigabytes a change: polling is only the fallback.", P,
 "C: Ten thousand streams: a relay tier that resumes by version.", P,
 "C: Two tenths of a percent of collisions: one counter row is enough.", P,
 "C: Fifty thousand phone fetches: one cached object per app version.", P,
 "C: And two seconds of five: jitter capped, relays restarted one at a time.", P,
 "C: Two smaller numbers I'll need later: the audit is twenty-four megabytes a month, two gigabytes in seven years, so it fits in the same relational database as the flags. And ten thousand buckets over a hundred million users is ten thousand users a bucket."])
