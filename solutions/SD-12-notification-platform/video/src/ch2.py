from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope: every major number as a causal chain ─────────────────────────
chapter(2, "Estimates", 1, "Seven numbers, each one ending in a decision", [
 "C: Numbers next. For each one I'll say what capacity or promise it is compared with, what the obvious design is, how that design breaks, and what it forces. Seven numbers, all illustrative."])

estimate("Estimates · 1 of 7 · intake", "58,000 vendor calls in flight, if we send in the request",
  "1 B ÷ 86,400 s ≈ <b>11,600/s</b>; × 10 = <b>116,000/s</b>; × 0.5 s per vendor call = <b>58,000 in flight</b>",
  "An API pod comfortably holds ~<b>1,000</b> requests in flight <i>(illustrative)</i>: ~58 pods just waiting",
  "Call the vendor inside the team's request: a vendor slowing to 5 s means <b>580,000</b> held calls, then timeouts and retries",
  "<b>Accept durably, answer 202, send later</b> from a queue",
  ["V1", "C4"], [
 "C: The first question: can a team's request wait for the vendor?", P,
 "C: A billion a day is about eleven thousand six hundred a second. Ten times that at the campaign peak: a hundred and sixteen thousand. A vendor call takes about half a second, so by Little's law fifty-eight thousand calls would be in flight at any instant.", P,
 "C: Compare that with a pod. An API pod comfortably holds around a thousand requests in flight. So about fifty-eight pods exist only to wait. That figure is illustrative.", P,
 "C: The naive design calls the vendor inside the team's request. The day a vendor slows from half a second to five, it holds five hundred and eighty thousand calls, the teams time out, and they retry, which adds load to the thing that is already slow.", P,
 "C: So this forces the first decision: accept the intent durably, answer two-oh-two, and send later from a queue.", P,
 "C: You'll see it in version one, and again when a vendor times out in challenge four."],
 ref="E-rate")

estimate("Estimates · 2 of 7 · the campaign backlog", "A campaign occupies the pipe for an hour",
  "400 M recipients ÷ ~110,000/s of bulk capacity ≈ <b>3,600 s</b>",
  "A critical alert must reach the device in <b>3 s</b> (" + pid("L1") + ")",
  "One first-in, first-out queue: a password reset sent just after the campaign waits <b>an hour</b>",
  "<b>Physically separate lanes</b>, each with its own consumers",
  ["R2", "C2"], [
 "C: Second: how long does a campaign occupy us?", P,
 "C: Four hundred million recipients, at about a hundred and ten thousand a second of bulk capacity, is thirty-six hundred seconds. One hour.", P,
 f"C: The threshold here is a promise: {ps('L1')}, three seconds for a critical alert. We're more than a thousand times over.", P,
 "C: The naive design is one queue, first in, first out. A password reset that arrives ten seconds after the campaign waits behind all of it.", P,
 "C: So priority can't be a field. It has to be a separate line with its own workers.", P,
 "C: That number breaks one of the runner-ups in challenge one, and it is challenge two."],
 ref="E-blast")

estimate("Estimates · 3 of 7 · governance state", "350,000 operations a second on per-user state",
  "116,000/s × (claim the key + count against the cap + read preferences) ≈ <b>232,000 writes/s</b> + 116,000 reads/s",
  "One relational primary: ~10–50 k small durable writes/s; one in-memory shard: ~100 k simple operations/s <i>(illustrative)</i>",
  "A SQL transaction per notification: <b>5–23 primaries</b>, for keys that are dead after 72 hours",
  "<b>Per-user state in memory</b>, sharded by user, changed in one atomic step",
  ["C1", "R1", "V2"], [
 "C: Third: what does deciding cost? Every notification needs three things looked up or changed.", P,
 "C: Claim its retry key, so a duplicate is caught. Count it against the user's daily cap. Read the user's preferences. At peak that's about two hundred and thirty-two thousand writes a second, plus a hundred and sixteen thousand reads.", P,
 "C: One relational primary handles roughly ten to fifty thousand small durable writes a second. One in-memory shard handles around a hundred thousand simple operations. Illustrative, but the gap is what matters.", P,
 "C: The naive design, a SQL transaction per notification, needs between five and twenty-three primaries, and spends them on keys that are worthless after three days.", P,
 "C: So the state about a user lives in memory, sharded by user, and changes in one atomic step.", P,
 "C: That's challenge one, its first runner-up, and version two."],
 ref="E-gov")

estimate("Estimates · 4 of 7 · contention", "A million times a day, two copies race",
  "1 B/day × 1 % retried × 10 % of retries inside the ~200 ms the first copy is still in flight ≈ <b>1 M racing pairs a day</b>",
  pid("S1") + " allows <b>zero</b> duplicates: any rate above 0 needs an atomic claim",
  "“Look up the key; if absent, send and record it”: both copies look, both find nothing: <b>~1 M double sends a day</b>",
  "<b>Set-if-absent</b> as the first operation: exactly one caller wins the key",
  ["C1"], [
 "C: Fourth, the number most candidates never compute. How often do two copies of the same notification race each other?", P,
 "C: Assume one percent of submissions are retried, and one retry in ten arrives while the first copy is still being processed, within about two hundred milliseconds. That's ten million retries and about a million racing pairs a day. Both ratios are assumptions I'd confirm.", P,
 f"C: The threshold is not a capacity. {ps('S1')} allows zero.", P,
 "C: The naive design reads the ledger for the key, and if it isn't there, sends and records it. In a race both copies read before either writes. A million double buzzes a day.", P,
 "C: So the very first thing that happens to an intent is an atomic set-if-absent on its key. One caller wins.", P,
 "C: That is the heart of challenge one."],
 ref="E-contention", kind="contention")

estimate("Estimates · 5 of 7 · the ledger", "45 terabytes of history",
  "1 B/day × ~500 B = 500 GB/day; × 90 days = <b>45 TB</b> (135 TB with three copies)",
  "One relational primary is comfortable to a <b>few TB</b> <i>(illustrative)</i>: we are ~10 × over",
  "One <code>notifications</code> table: 90 B rows, index bloat, and deletes that never catch up",
  "<b>Partition by (user, day)</b>, with expiry, in a store built for appends",
  ["V1", "ch5"], [
 "C: Fifth: history. Support, audit and the inbox all need it.", P,
 "C: A billion rows a day at about half a kilobyte is five hundred gigabytes a day. Over ninety days, forty-five terabytes, and three times that with replicas.", P,
 "C: One relational primary stays comfortable up to a few terabytes. We're about ten times past that.", P,
 "C: The naive design is one notifications table: ninety billion rows, indexes that bloat, and a nightly delete that never finishes.", P,
 "C: So the ledger is partitioned by user and day, old partitions expire whole, and it lives in a store built for appends.", P,
 "C: That's the store in version one, and one of the reasons the simple design in chapter five stops working."],
 ref="E-ledger")

estimate("Estimates · 6 of 7 · the bill", "$12 million a month, 97 % of it SMS",
  "20 M SMS/day × $0.02 = <b>$400 k/day</b>; email 130 M × $0.10/1,000 = $13 k/day; push ≈ $0",
  "A guardrail of ~<b>$450 k/day</b> of SMS <i>(initial target)</i>: only ~2.5 M extra messages of headroom",
  "“Push failed, send an SMS”: a 30-minute push outage at 7,500 pushes/s = 13.5 M SMS = <b>$270 k</b>",
  "SMS fallback <b>only for critical templates</b>, under a per-team money limit",
  ["C4"], [
 "C: Sixth: money, because it changes the failure handling.", P,
 "C: Twenty million SMS a day at two cents is four hundred thousand dollars a day, about twelve million a month. Email is thirteen thousand a day. Push costs nothing per message. So two percent of the volume is ninety-seven percent of the bill. Prices are illustrative.", P,
 "C: Say we set a guardrail of four hundred and fifty thousand dollars of SMS a day. That's only two and a half million messages of headroom.", P,
 "C: Now the naive fallback: if push fails, send SMS. Push runs at about seven and a half thousand a second on average. A thirty-minute outage is thirteen and a half million text messages, two hundred and seventy thousand dollars, in half an hour.", P,
 "C: So SMS is never a default fallback. Only templates marked critical may use it, under a money limit per team.", P,
 "C: That's challenge four."],
 ref="E-sms")

estimate("Estimates · 7 of 7 · the latency budget", "Where the 3 seconds go",
  "3 s − 0.9 s vendor call (p99) − 0.8 s vendor to device = <b>1.3 s</b> that is ours",
  pid("L1") + ": a critical alert on the device within <b>3 s</b>, p99",
  "Any shared backlog: just 0.1 % of the campaign ahead of us is 400,000 messages, about <b>3.6 s</b>",
  "<b>0.2 s</b> intake and gate, <b>0.2 s</b> queue wait, <b>0.9 s</b> spare for one retry; channel fallback sits outside",
  ["C2", "C4"], [
 "C: Last, a derived budget. What are the three seconds made of?", P,
 "C: Take away what isn't ours: about nine hundred milliseconds for the vendor call at the ninety-ninth percentile, and eight hundred for the vendor to reach the device. One point three seconds are ours.", P,
 f"C: The threshold is the requirement, {ps('L1')}.", P,
 "C: The naive design lets critical share any backlog. Even a tenth of one percent of the campaign ahead of us, four hundred thousand messages, is about three and a half seconds. The budget is gone.", P,
 "C: So: two hundred milliseconds for intake and the gate, two hundred for waiting in a queue, and nine hundred spare, which is exactly one retry of the vendor call. Falling back to another channel cannot fit inside this; it's a second promise with its own clock.", P,
 "C: That shapes challenge two and challenge four."],
 ref="E-budget", kind="budget")

S(dia("Estimates · the budget as one bar", "3 seconds, stage by stage, with the spare named", "budget",
      chip=chips("initial target", "p99 ≤ 3 s"), cap="The derived 3 s budget: 0.2 s intake and gate, 0.2 s queue, 0.9 s vendor call, 0.8 s to the device, 0.9 s spare"), [
 "C: The same budget as one bar: intake and gate, the critical queue, the vendor call, the vendor's delivery to the device, and a spare large enough for one retry."])

S(plain("Estimates · summary", "The numbers and the decision each one made", table(["Number", "Arithmetic", "Decision it forced"], [
  ["<b>116,000/s</b>", "1 B ÷ 86,400 × 10", "202 intake; send from a queue"],
  ["<b>60 min</b> backlog", "400 M ÷ 110,000/s", "separate priority lanes"],
  ["<b>350 k ops/s</b> · <b>~400 GB</b>", "3 per intent; 192 GB keys + 16 GB caps + hot profiles", "in-memory state, sharded by user"],
  ["<b>1 M races/day</b>", "1 B × 1 % × 10 %", "atomic set-if-absent"],
  ["<b>45 TB</b>", "500 GB/day × 90", "partitions by (user, day), expiry"],
  ["<b>$12 M/month</b>", "20 M SMS × $0.02 × 30", "SMS fallback only for critical"],
  ["<b>3 s</b>", "0.2 + 0.2 + 0.9 + 0.8 + spare", "critical never shares a backlog"]], "bt xs mx")), [
 "C: On one slide, as I'd leave it on the whiteboard.", P,
 "C: The peak rate: answer first, send later.", P,
 "C: The hour-long backlog: separate lanes.", P,
 "C: Three hundred and fifty thousand operations a second, and about four hundred gigabytes of working state: memory, sharded by user.", P,
 "C: A million races a day: an atomic claim.", P,
 "C: Forty-five terabytes: partitioned history that expires.", P,
 "C: Twelve million dollars a month: SMS is a privilege.", P,
 "C: And three seconds: critical never queues behind anything.",
 "N: Every row ends in a decision. That is what is graded in this chapter."])
