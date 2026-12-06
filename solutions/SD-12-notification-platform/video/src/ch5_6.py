from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])

# ───────────────────────── 5 · when you don't need all this ─────────────────────────
chapter(5, "When you don't need all this", 4, "The simpler design, and the number where it stops being enough", [
 "C: Chapter five. Before the recap, the much simpler design that is correct at a smaller scale, and the number where it stops being."])

zoom("Alternate path", "One service and one PostgreSQL primary", "alt",
  strip(("fixb", "How it works", "One transaction: insert the intent under a unique (team, user, key), read preferences, set <code>send_at</code>. Workers take due rows by priority with <code>FOR UPDATE SKIP LOCKED</code>, check a cancelled flag, and call the vendors."),
        ("case", "What it gives up", "Physical priority lanes; sub-millisecond governance; 90 days of history at volume; isolation between teams; a second vendor per channel.")), [
 "C: The alternate: no log, no cache cluster, no separate gate.", P,
 "C: One notification worker on one PostgreSQL primary.", P,
 "C: A single transaction inserts the intent under a unique key, reads the preferences and sets a send time. Workers take due rows in priority order, skipping locked ones, check whether the campaign was cancelled, and send. Notice that this is runner-up R1, and at small scale it's the right answer: dedup, quiet hours and the kill switch all fall out of one database.", P,
 "C: What it gives up: physical lanes, fast governance at volume, long history, isolation between teams, and vendor failover."],
 cap="The alternate design: one service and one PostgreSQL primary with SKIP LOCKED")

key("Alternate · the crossover", [
 "<b>~1,000 notifications/s</b> × ~5 durable writes each = <b>5,000 writes/s</b>: one tuned primary",
 "<b>Below that, with a handful of calling teams</b>, ship the single-database design",
 "<b>We peak at 116,000/s</b>: 580,000 writes/s, over a hundred times past the line"], [
 P, "C: The crossover. Each notification costs about five durable writes: the intent, the claim, the attempt, the status and the receipt. At a thousand notifications a second, that's five thousand writes, well inside one tuned primary.",
 P, "V: Below about a thousand a second, with a handful of calling teams, I would ship the single-database design, and say what would make me move.",
 P, "V: At our peak of a hundred and sixteen thousand a second, it's more than a hundred times past that line.", "[pause: 0.8]"],
 heading="When the single-database design wins")

# ───────────────────────── 6 · recap ─────────────────────────
chapter(6, "Recap", 5, "The final design, the component views, the trade-offs, and follow-ups", [
 "C: Chapter six, the recap: the final container view, the two containers we opened, the data model once, the stack against its rivals, the mistakes and the follow-ups."])

stage("Recap · the final container view", "V4, with each mechanism on the box that owns it", "recap", [
 "C: Version four, its mechanisms one at a time.", P,
 "C: The notification API: validated intake and an immediate two-oh-two.", P,
 "C: The policy gate: duplicate claim, preferences and quiet hours.", P,
 "C: The ledger store: history partitioned by user and day.", P,
 "C: The state cache: seventy-two-hour keys, counters and halted campaigns.", P,
 "C: The delivery queues: three separate lanes.", P,
 "C: The dispatchers: vendor breakers and receipt-gated fallback.", P,
 "C: Webhook ingest: bounces and opt-outs.", P,
 "C: And the canary prober: receipts by route and synthetic sends."], vtag="V4", cap="Final C4 container view (V4) with mechanism badges")

stage("Recap · inside the policy gate", "Every component a challenge touched", "recap-gov", [
 "C: Inside the policy gate.", P,
 "C: The idempotency gate's seventy-two-hour claim.", P,
 "C: Consent and legal opt-out.", P,
 "C: The local wake window.", P,
 "C: The daily cap.", P,
 "C: The priority class locked on the template.", P,
 "C: And the three lanes, with the halt check."],
 cap="C4 component recap: inside the policy gate")

stage("Recap · inside the channel dispatchers", "Every component a challenge touched", "recap-disp", [
 "C: Inside the dispatchers.", P,
 "C: The guard's check just before sending.", P,
 "C: The pacer's rate limits and breakers.", P,
 "C: The adapters' warm connections.", P,
 "C: The fallback engine's wait and compare-and-set.", P,
 "C: Hygiene: revoke and suppress.", P,
 "C: And the ledger writer's audit of every attempt."],
 cap="C4 component recap: inside the channel dispatchers")

stage("Recap · the data model, once", "Every table the design ended with", "erd-physical", [
 "C: The whole data model, once. From the requirements: the notification ledger, preferences, device tokens, templates and campaigns. Challenge one added the cache and the wake time; two, the template's class; three, the halt; four, attempts; five, revocation and suppression; and six, the receipt rollup."], cap="The whole physical model after six challenges")

S(plain("Recap · the trade-offs", "The stack, against its rivals", table(["Container", "Choice", "Rejected", "The deciding reason"], ST.summary(), "bt xs mx")), ST.summary_say() + [
 "N: Naming a product is not the signal. The property that rules out its rival is."])

S(plain("Recap · the mistakes", "What costs most in this round", table(["Mistake", "Instead"], [
  ["Designing only the calls to vendors", "make the decision before the call the centre of the design"],
  ["Look up the key, then send", "claim the key atomically as the first step"],
  ["A priority field in one queue", "separate lanes, class set on the template"],
  ["Cancel by updating a row", "stop the source and check at the socket"],
  ["Fallback on timeout", "unknown is not failed: wait, expire, then compare-and-set"],
  ["Trusting vendor success codes", "receipts by route, canaries, conservation"]], "bt xs mx")), [
 "N: Six mistakes.", P,
 "N: Designing only the vendor calls. The decision before the call is the question.", P,
 "N: Reading for the key and then sending. Claim it first, atomically.", P,
 "N: A priority field in one queue. Separate the lanes.", P,
 "N: Cancelling by updating a row. Queued messages never read it.", P,
 "N: Falling back on a timeout. Unknown is not failed.", P,
 "N: And believing a vendor's success. It means queued."])

followups([
  ("Digests: “Ana and 9 others…”", "a short window per (user, group) in the gate, then one intent"),
  ("Two regions, active-active", "home each user's state in one region; derived IDs make a cross-region replay replace, not repeat"),
  ("Template experiments in a campaign", "the expander hashes (user, campaign) to a variant and records it"),
  ("A fifth channel, such as a chat app", "one adapter behind the pacer, one consent bit, one price"),
  ("Running it as a team", "template review in CI, quotas with chargeback, pages split by owner")], [
 "C: Five follow-ups, and where each plugs in.", P,
 "C: Digests: hold similar events for a short window per user inside the gate, then emit one intent.", P,
 "C: Two active regions: each user's live state has one home region, and because notification IDs are derived, a replay after failover replaces rather than repeats.", P,
 "C: Experiments: the campaign expander assigns a variant from a hash of user and campaign, and records it.", P,
 "C: A new channel: an adapter behind the pacer, a consent bit and a price. Intake and governance don't change.", P,
 "C: And operating it: templates reviewed in the build pipeline, quotas with chargeback, and pages split by who caused them."])

key("The close", [
 "<b>Decide once, centrally</b>: one atomic step per user for duplicate, consent, quiet hours and caps",
 "<b>Keep urgent free and bad stoppable</b>: separate lanes, and a barrier at the socket",
 "<b>Believe only receipts</b>: they drive fallback, hygiene, cost and the alerts"], [
 P, "V: Governance is the product. One central gate decides, in one atomic step per user, whether that person may be disturbed.",
 P, "V: Urgent messages have their own lane, and a wrong campaign stops at the socket within seconds.",
 P, "V: And I believe only receipts, not success codes: they drive fallback, hygiene, the bill and the pager.", "[pause: 1.0]",
 "C: Thanks for watching. The written design, generated from this same script, is linked below."], heading="Notification platform: govern once, deliver with proof")
