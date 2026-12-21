from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope: every major number as a causal chain ─────────────────────────
chapter(2, "Estimates", 1, "Five numbers, each one ending in a decision", [
 "C: Numbers next. For each one: the arithmetic, what it's compared with, the obvious design and how it breaks, and what it forces. Five numbers, all from the scale line, all illustrative."])

estimate("Estimates · 1 of 5 · fan-out", "15,000 inbox items a second at peak",
  "50 k writes/s × <b>10%</b> that notify × <b>3</b> recipients each = <b>15 k items/s</b>",
  "A task write today: <b>~50 ms p99</b>; one push-vendor call: <b>~500 ms</b> <i>(illustrative)</i>",
  "Notify inside the task write: a follower lookup, 3 inbox writes and a vendor call per edit; one slow vendor slows <b>every</b> edit",
  "Generate <b>asynchronously</b> from the database's <b>change log</b>, never in the write",
  ["V1", "C1"], [
 "C: First, the fan-out.", P,
 "C: Fifty thousand writes a second at peak; about ten percent notify someone, and each reaches about three people. Fifteen thousand inbox items a second.", P,
 "C: Compare that with the task write itself, about fifty milliseconds, and one push-vendor call, about five hundred.", P,
 "C: Notify inside the write, and one slow vendor slows every edit in the product.", P,
 "C: So it's asynchronous, from the database's change log.", P,
 "C: Version one; challenge one re-keys it."],
 ref="E-fanout")

estimate("Estimates · 2 of 5 · bursts", "Eight stories and eight buzzes for one edit session",
  "<b>60%</b> of notifying writes come in bursts of <b>~8</b> in 90 s <i>(illustrative)</i> → stories = 15 k × (0.4 + 0.6 ÷ 8) ≈ <b>7 k/s</b>",
  pid("S1") + ": <b>one</b> story and at most <b>one</b> push per person per burst",
  "One inbox row and one push per event: a follower of Bob's task gets <b>8</b>; a 10,000-task rule sends <b>10,000</b>",
  "<b>Fold</b> per (user, task) in a <b>90 s</b> window; automation per (user, actor, run)",
  ["C1", "R1"], [
 "C: Second, bursts.", P,
 "C: About sixty percent of notifying writes come in bursts of about eight in ninety seconds. Folded, fifteen thousand items become about seven thousand stories a second.", P,
 f"C: The threshold is {ps('S1')}: one story, and at most one push, per person per burst.", P,
 "C: A row and a push per event: eight buzzes per edit session, ten thousand for one rule.", P,
 "C: It forces folding: one story per user and task inside a ninety-second window, and per user, actor and rule run for automation.", P,
 "C: Challenge one, and runner-up R1."],
 ref="E-fold")

estimate("Estimates · 3 of 5 · two writers, one user", "About 150 lost updates a second",
  "A lead follows 2,000 tasks → <b>3 items/s</b> for one user at 9 a.m., from different tasks · log keyed by task → different workers · 2 × 5 ms read-modify-write → overlap ≈ <b>3%</b> per item; fleet-wide ≈ 15 k × 1% = <b>150/s</b>",
  pid("S1") + " and a correct badge: <b>zero</b> lost counter updates or duplicate stories",
  "Workers partitioned by task, each updating the user's open story and unread counter",
  "<b>Re-key by recipient</b>: one partition, one writer per user, no locks",
  ["C1"], [
 "C: Third, a contention estimate, because folding is a race.", P,
 "C: A team lead following two thousand tasks gets about three items a second at nine on Monday, from different tasks, so on different workers when the log is keyed by task. Each update of her story and count is a five-millisecond read-modify-write: about three percent overlap. Fleet-wide, a hundred and fifty lost updates a second.", P,
 f"C: The threshold is zero: {ps('S1')}, and a badge that's right.", P,
 "C: The naive design is workers partitioned by task, all writing the same user's state.", P,
 "C: It forces a second key: re-key the items by recipient, so one partition, and one writer, owns each user. No locks.", P,
 "C: Challenge one."],
 ref="E-race", kind="contention")

estimate("Estimates · 4 of 5 · the badge", "35,000 badge reads a second",
  "10 M members × ~60 reads a day (app opens, page loads, pushes) = 600 M/day ≈ <b>7 k/s</b>, × 5 = <b>35 k/s</b>",
  "Counting on read: a heavy user has <b>3,000</b> unread rows → <b>100 M rows/s</b>; a node reads ~50 k rows/s <i>(illustrative)</i>",
  "<code>COUNT(*)</code> of unread stories per read; or each device keeps its own count",
  "A <b>maintained counter</b> and a <b>sequence</b> per user, written by the single writer; one row read",
  ["R1", "C2"], [
 "C: Fourth, the badge.", P,
 "C: Ten million members read the count about sixty times a day: thirty-five thousand reads a second at peak.", P,
 "C: Counting on read, with three thousand unread rows for a heavy user, is a hundred million rows a second.", P,
 "C: The naive designs: count on every read, or let each device keep its own count, which drifts the moment you read on another device.", P,
 "C: It forces a counter and a sequence per user, written by that same single writer. The badge is one row.", P,
 "C: It's the number that breaks runner-up R1, and challenge two uses the sequence."],
 ref="E-badge")

estimate("Estimates · 5 of 5 · the mention budget", "Three seconds, and a 90-second window in the way",
  "3,000 − 300 capture − 200 pipeline − 100 inbox − 200 presence + dispatch − 900 APNs/FCM to the phone = <b>1,300 ms</b> spare",
  pid("L1") + ": an @mention on the phone within <b>3 s</b>, p99",
  "One 90 s fold window for everything: a mention waits <b>90 s</b>",
  "An <b>urgent class</b>: its first event pushes at once; the window only stops the <b>next</b> pushes",
  ["C1", "C2"], [
 "C: The last number is a derived budget.", P,
 "C: Start from three seconds. Change capture, three hundred milliseconds. The pipeline, two hundred. The inbox write, a hundred. Presence and dispatch, two hundred. And the push services to the phone, about nine hundred. One point three seconds spare.", P,
 f"C: The threshold is the requirement, {ps('L1')}.", P,
 "C: And the naive design collides with the second estimate: one ninety-second window for everything makes a mention wait ninety seconds.", P,
 "C: So there's an urgent class. Its first event pushes at once; the window only stops the pushes after it.", P,
 "C: Challenges one and two."],
 ref="E-budget", kind="budget")

S(dia("Estimates · the budget as one bar", "Three seconds, stage by stage, with the spare named", "budget", chip=chips("initial target", "p99"),
      cap="The @mention budget: 1,700 ms of 3,000 used; 1,300 ms spare"), [
 "C: The same budget as one bar: we own eight hundred milliseconds, the push services take nine hundred, and one point three seconds are spare."])

S(plain("Estimates · summary", "Seven numbers and the decision each one made", table(["Number", "Arithmetic", "Decision it forced"], [
  ["<b>15 k items/s</b>", "50 k × 10% × 3", "async from the change log"],
  ["<b>8 → 1</b>", "60% in bursts of ~8 in 90 s", "fold per (user, task), 90 s"],
  ["<b>150 races/s</b>", "15 k × ~1% overlap", "re-key by recipient: one writer"],
  ["<b>35 k badge reads/s</b>", "600 M a day × 5", "counter + sequence per user"],
  ["<b>3 s budget</b>", "3,000 − 1,700", "urgent pushes at once"],
  ["<b>1.35 M held</b>", "15 k/s × 90 s in the window", "re-check access at send"],
  ["<b>4.5 TB</b>", "11 B stories × 400 B, 90 days", "wide-column by user, TTL"]], "bt xs mx")), [
 "C: On one slide, as I'd leave it on the whiteboard.", "[+5]",
 "C: The five you've heard, and two I haven't said.", P,
 "C: Fifteen thousand a second held for ninety seconds is one point three five million stories waiting at any moment, so access is checked again when they're sent.", P,
 "C: And eleven billion stories over ninety days at four hundred bytes is four and a half terabytes: a wide-column store, partitioned by user, with a TTL.",
 "N: Every row ends in a decision. That's what is graded here."])
