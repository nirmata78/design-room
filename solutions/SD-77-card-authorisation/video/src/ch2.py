from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope: every major number as a causal chain ─────────────────────────
chapter(2, "Estimates", 1, "Seven numbers, each one ending in a decision", [
 "C: Numbers next. For each one I'll say what capacity or promise it is compared with, what the obvious design is, how that design breaks, and what it forces. Seven numbers, all illustrative."])

estimate("Estimates · 1 of 7 · state reads", "12,000 balance reads a second, at the worst hour of the ledger",
  "4,000/s × 3 reads (account, card, holds) = <b>12,000 reads/s</b>",
  "The core ledger: ~<b>2,000 reads/s</b> for others, p99 ~<b>1.5 s</b> during its 01:00–03:00 posting batch <i>(illustrative)</i>",
  "Read the balance from the core ledger per authorisation: at night every answer is late, and the network <b>stands in</b>",
  "<b>Our own auth store</b> of balances and holds, beside the decision",
  ["V1", "R1"], [
 "C: The first question: can we ask the core ledger for the balance on every authorisation?", P,
 "C: At four thousand a second, each decision reads the account, the card and the holds. Twelve thousand reads a second.", P,
 "C: The core ledger belongs to another team. It serves maybe two thousand reads a second to other systems, and during its nightly posting batch its p99 is about a second and a half. Illustrative, but typical of a ledger.", P,
 "C: The naive design asks the ledger per authorisation. Every night from one to three, answers arrive too late, and the network decides for our cardholders.", P,
 "C: So we keep our own store of balances and holds, next to the decision, fed by the ledger.", P,
 "C: That's version one, and the first runner-up leans on it too."],
 ref="E-reads")

estimate("Estimates · 2 of 7 · the hold book", "36 million holds fit in 7 gigabytes",
  "12 M approvals/day × ~3 days open × 200 B = <b>36 M holds, 7 GB</b>; writes 4,000/s × (hold + message) = <b>8,000/s</b>",
  "One PostgreSQL primary: ~10–50 k small durable writes/s, hundreds of GB of RAM <i>(illustrative)</i>: <b>not crossed</b>",
  "Shard “for scale” by card: the balance is per <b>account</b>, so two cards on one account land on different shards",
  "<b>Partition by account</b>, for blast radius and failover, not capacity",
  ["V1", "C1"], [
 "C: Second: how big is the book of promises?", P,
 "C: About twelve million approvals a day, each open about three days, at two hundred bytes: thirty-six million holds, seven gigabytes. Writes at peak: a hold and a message record per authorisation, eight thousand a second.", P,
 "C: One PostgreSQL primary does ten to fifty thousand small durable writes a second and holds this in memory easily. This threshold is not crossed, and that's a decision too.", P,
 "C: The naive move is to shard anyway, by card. But the balance belongs to the account, and a family has several cards: two cards on one account would decide on two shards.", P,
 "C: So we partition by account, eight ways, to limit a failover to an eighth of the cards. Not for capacity.", P,
 "C: That's the auth store in version one, and the key of challenge one."],
 ref="E-holds")

estimate("Estimates · 3 of 7 · contention", "22,000 duplicates a day, and one account that races itself",
  "20 M × 0.1 % retried = 20,000 + ~2,000 reversals before their original; fleet: 2,000 cards ÷ 600 s = 3.3/s × 50 ms ≈ <b>16 % overlap</b>",
  pid("S1") + " and " + pid("S2") + " allow <b>zero</b>",
  "Read available, then insert the hold; treat each arrival as new: <b>~22,000 double effects a day</b>, and an overdrawn fleet account",
  "<b>One conditional write</b> keyed by the network reference",
  ["C1"], [
 "C: Third, the number most candidates never compute. How often do two messages race on the same money?", P,
 "C: Assume one message in a thousand is retried by the network, because our answer was lost or late: twenty thousand a day. About two thousand reversals a day arrive before the authorisation they reverse. And the fleet account: two thousand cards fuelling in a ten-minute window is three point three a second; with a fifty-millisecond decision, about one authorisation in six overlaps another. The ratios are assumptions I'd confirm.", P,
 f"C: The threshold is not a capacity. {ps('S1')} and {ps('S2')} allow zero.", P,
 "C: The naive design reads the available balance, checks it, inserts a hold, and treats each arrival as new. That is twenty-two thousand double holds or lost reversals a day, and an overdrawn fleet account every morning.", P,
 "C: So one conditional write, keyed by the network's reference, decides the money.", P,
 "C: That is the heart of challenge one."],
 ref="E-race", kind="contention")

estimate("Estimates · 4 of 7 · the latency budget", "Where the 300 milliseconds go",
  "5 parse + 10 state + 3 counters + 10 rules + ≤ <b>60 model</b> + 10 reserve + 5 reply ≈ <b>103 ms</b>; spare ≈ 197 ms",
  pid("L1") + ": our answer at p99 ≤ <b>300 ms</b>, inside the network's ~2 s",
  "Wait for every dependency: one slow tail, the model or a lock, becomes ours, and past 2 s the network stands in",
  "<b>The model is the only step allowed to be slow, and it has a cut-off</b>; the spare covers jitter and a failover",
  ["C3", "R1", "R2"], [
 "C: Fourth, a derived budget. Why three hundred milliseconds, and what is it made of?", P,
 "C: Five milliseconds to parse, ten to read state, three for counters, ten for rules, up to sixty for the model, ten for the reserve, five to reply. About a hundred. The rest, nearly two hundred, is spare.", P,
 f"C: The threshold is our own promise, {ps('L1')}: three hundred milliseconds at p99, chosen so a retry and a failover still land well inside the network's two seconds.", P,
 "C: The naive design waits for everything. Then any slow dependency, the model, a lock, a network hop, becomes our tail, and past two seconds the network decides for us.", P,
 "C: So every step has a slice, and only the model may be slow: it gets a hard cut-off, and the spare is for jitter, pauses and a failover, not for features.", P,
 "C: That is challenge three, and both runner-ups break on it."],
 ref="E-budget", kind="budget")

estimate("Estimates · 5 of 7 · the cost of a late model", "About $13,000 a minute of unscored exposure",
  "1,500/s × 60 s = <b>90,000 unscored decisions/min</b> × $45 × 32 bps (4 × the base 8 bps) ≈ <b>$13 k/min</b>",
  "An hourly exposure cap signed by risk and finance: <b>$250 k</b> <i>(initial target)</i>",
  "“Fail open” as a slogan: <b>$780 k an hour</b>, and a fraud ring that notices within minutes",
  "<b>A fail table</b> by amount × merchant risk, with a live exposure cap",
  ["C3"], [
 "C: Fifth: what does it cost when the model is late?", P,
 "C: On an evening, fifteen hundred a second is ninety thousand decisions a minute. Without the model, assume the fraud rate on what we approve rises four times, from eight basis points to thirty-two. At forty-five dollars a purchase, that is about thirteen thousand dollars of exposure a minute.", P,
 "C: The threshold is a number a business signs: say a quarter of a million dollars an hour, an initial target from risk and finance.", P,
 "C: The naive answer is fail open. That's seven hundred and eighty thousand dollars an hour, three times the cap, and fraud rings test for exactly that.", P,
 "C: So falling back is a table: by amount and merchant risk, with an exposure counter per cell.", P,
 "C: That's challenge three."],
 ref="E-degrade")

estimate("Estimates · 6 of 7 · stand-in", "360,000 decisions we did not make",
  "20 min × 60 s × <b>300/s</b> at 02:00 = <b>360,000</b> approvals by the network",
  pid("S1") + " is about <b>our</b> approvals: the network's are facts",
  "Refuse advices that take an account below zero: the network has already paid; <b>our books disagree with its file</b>",
  "<b>Record every advice once</b>, over the balance if need be; over-limit is an account state",
  ["C5", "R2"], [
 "C: Sixth: what happens to decisions we didn't make?", P,
 "C: Twenty minutes down at two in the morning, at three hundred a second: three hundred and sixty thousand authorisations the network approves on our behalf, under limits we set months ago.", P,
 f"C: The threshold is a careful reading of {ps('S1')}: it is about our own approvals. The network's are facts.", P,
 "C: The naive design checks the balance on advices too, and refuses the ones that overdraw. But the network has already approved and the merchant will be paid; refusing the record only makes our books disagree with the file.", P,
 "C: So every advice is recorded once, even past the balance, and over-limit becomes a state of the account.", P,
 "C: That's challenge five, and the second runner-up of challenge one breaks on it."],
 ref="E-standin")

estimate("Estimates · 7 of 7 · the clearing file", "10 million records a day, and 100,000 without a usable reference",
  "10 M records × 500 B = <b>5 GB/day</b>; ~1 % without a usable reference = <b>~100,000</b>",
  "Posted by <b>09:00</b>, from a file at ~06:00: a <b>3-hour</b> window",
  "Match on amount and time: the tip changes the amount, and two $45 coffees release <b>the wrong hold</b>",
  "<b>Exact by reference</b>, then a bounded fuzzy pass, unmatched both ways queued",
  ["C2", "C5"], [
 "C: Last: the file that moves the money.", P,
 "C: About ten million clearing records a day at half a kilobyte: five gigabytes. Around one percent arrive without a reference we can use: a hundred thousand.", P,
 "C: The threshold is a deadline: posted by nine, from a file that lands around six. Three hours.", P,
 "C: The naive match uses amount and time. But the tip changes the amount, and two forty-five-dollar coffees at the same café release each other's holds.", P,
 "C: So: exact by the network's reference first, then a bounded fuzzy pass, and anything unmatched, on either side, goes to a queue a person owns.", P,
 "C: That's challenge two, and the late, duplicated file of challenge five."],
 ref="E-clear")

S(dia("Estimates · the budget as one bar", "300 milliseconds, step by step, with the spare named", "budget",
      chip=chips("initial target", "p99 ≤ 300 ms"), cap="The derived 300 ms budget: parse, state, counters, rules, a 60 ms model cut-off, reserve, reply and the spare"), [
 "C: The same budget as one bar: parse, state, counters, rules, the model's sixty-millisecond slice, the reserve, the reply, and a spare that covers pauses and a failover."])

S(plain("Estimates · summary", "The numbers and the decision each one made", table(["Number", "Arithmetic", "Decision it forced"], [
  ["<b>12,000 reads/s</b>", "4,000/s × 3", "our own auth store beside the decision"],
  ["<b>7 GB</b> · 8,000 writes/s", "36 M holds × 200 B", "partition by account, for blast radius"],
  ["<b>22,000/day</b> · 16 %", "20 M × 0.1 % + early reversals", "one conditional write per reference"],
  ["<b>300 ms</b>", "≈ 103 ms of steps + spare", "the model gets a cut-off"],
  ["<b>$13 k/min</b>", "90,000 × $45 × 32 bps", "a fail table with a cap"],
  ["<b>360,000</b>", "20 min × 300/s", "record advices; over-limit as a state"],
  ["<b>10 M</b> · 100,000 fuzzy", "file of 5 GB, 1 % no reference", "exact, then fuzzy, then a queue"]], "bt xs mx") +
  line("Kept for later: decisions 20 M × 2 KB = 40 GB/day, 100 TB over 7 years; fraud 20 M × $45 × 8 bps ≈ $720 k/day.", "")), [
 "C: On one slide, as I'd leave it on the whiteboard.", P,
 "C: Twelve thousand reads a second: our own store.", P,
 "C: Seven gigabytes: partition by account, for blast radius.", P,
 "C: Twenty-two thousand races a day: one conditional write.", P,
 "C: Three hundred milliseconds: the model gets a cut-off.", P,
 "C: Thirteen thousand dollars a minute: a fail table with a cap.", P,
 "C: Three hundred and sixty thousand stand-in decisions: record them all.", P,
 "C: And ten million clearing records: exact first, then fuzzy, then a person.", P,
 "C: Two more numbers for later: the decision archive, a hundred terabytes over seven years, and fraud losses of about seven hundred and twenty thousand dollars a day, which chapter five turns into a crossover.",
 "N: Every row ends in a decision. That is what is graded in this chapter."])
