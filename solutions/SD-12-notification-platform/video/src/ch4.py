from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 6   # challenges

# ───────────────────────── 4 · C4 evolution through interviewer challenges ─────────────────────────
chapter(4, "Design, driven by challenges", 3, "V1 is the C4 container view; every challenge changes or zooms it", [
 "C: Chapter four: the design. Version one is the simplest container view that obeys estimate one: accept an intent durably, answer at once, and deliver from a queue. Then the interviewer breaks it, six times."])

stage("C4 level 2 · containers", "V1: accept, record, queue, dispatch", "v1", [
 "C: Version one, in the order a notification travels.", P,
 "C: The product teams.", P,
 "C: The notification API: stateless pods that take intents, serve the inbox, and take preferences.", P,
 "C: The ledger store, holding notifications, templates and preferences.", P,
 "C: The delivery queue. In version one it is a single line.", P,
 "C: The channel dispatchers, which consume jobs and talk to vendors.", P,
 "C: The external channel providers.", P,
 "C: And the user, reading the inbox and setting preferences through the API."],
 vtag="V1", cap="V1: C4 container view: durable intake, one queue, channel dispatchers")

stage("Flow · FR1, FR3 and FR5 on V1", "The happy path on V1: six numbered arrows", "flow-v1", [
 "C: The happy path on version one, once, numbered.", P,
 "C: One: a team submits an intent with its retry key.", P,
 "C: Two: the API checks the ledger for that key and records the notification.", P,
 "C: Three: it publishes a dispatch job.", P,
 "C: Four: a dispatcher takes the job.", P,
 "C: Five: it sends to the provider.", P,
 "C: Six: the user opens the app and reads the inbox through the API. Correct on the happy path, and ready to break."],
 cap="V1 happy path: submit, record, queue, dispatch, read")

S(tech(**ST.tech("api")), ST.say("api"))
S(tech(**ST.tech("store")), ST.say("store"))

# ───────── Challenge 1 · five retries and a 3 a.m. spam storm (the crux) ─────────
# Beat order (GUIDELINES §4.2): options matrix → runner-ups R1, R2 deep-dived → the pick's mechanism, earned.
challenge(1, T, "Five retries and a 3 a.m. spam storm", "One team's retry loop sends the same notification again and again, while three marketing teams message the same user at three in the morning. Whose job is it to stop that, and how?",
          ["N: Challenge one is the crux. The question is not how to send; it's who is allowed to decide."], crux=True, race=True)

stage("Challenge 1 of 6 · the trace", "A check that races itself, and three teams who can't see each other", "seq-c1-race", [
 "C: Trace version one.", P,
 "C: At twelve minutes past three, the Orders team sends a notification with key ord-882. It lands on API pod A.", P,
 "C: Two hundred milliseconds later the client times out and sends the same key again. It lands on pod B.", P,
 "C: Pod A asks the ledger whether it has seen the key. No.", P,
 "C: Pod B asks the same question before A has written anything. Also no.", P,
 "C: A sends a push.", P,
 "C: B sends the same push again. That is estimate four's race.", P,
 "C: Two minutes later, three marketing teams each target the same user.", P,
 "C: Nobody checks the user's clock, so three promotions arrive in the middle of the night.", P,
 "C: And the user does the one thing no platform recovers from: turns notifications off."],
 q=True, red=True, cap="Challenge 1 trace: a read-then-write duplicate check and no shared view of the user")

stage("Challenge 1 of 6 · the break", "V1 has no place where one decision about a user is made", "v1-break", [
 "C: Version one, with the break marked.", P,
 "C: The API pods check and then write, with nothing atomic between.", P,
 f"C: And the ledger store holds history, not live per-user state. Each team's request is judged alone. Both {ps('S1')} and {ps('S2')} break."],
 cap="V1 break: non-atomic duplicate check in the API, no shared per-user state")

S(plain("Challenge 1 of 6 · the options", "Five places to make the decision", table(["Approach", "One claim per key", "Sees all teams", "Fails when"], [
  ["A · each team's SDK checks its own sends", "no", "<b>no</b>", "two teams cannot see each other"],
  ["B · each dispatcher checks, after the queue", "needs shared state", "yes", "a duplicate or a 3 a.m. job is already queued"],
  ["C · a transaction in sharded PostgreSQL", "<b>yes</b>", "yes", "runner-up R1: next"],
  ["D · one stream consumer per user partition", "<b>yes</b>", "yes", "runner-up R2: after that"],
  ["E · one central gate + one atomic script in memory", "yes", "yes", "to be earned: after R1 and R2"]], "bt xs mx")), [
 "C: Five places the decision could live.", P,
 "C: A, inside each team's own code. Team A's process has no idea that team B messaged this person a minute ago. Out.", P,
 "C: B, in the dispatchers, after the queue. The decision comes too late, with duplicates and night-time jobs already in line, and it still needs shared state to be atomic.", P,
 "C: C, a database transaction in sharded PostgreSQL. This is correct, and an interviewer will name it. Runner-up R1.", P,
 "C: D, a stream processor with one consumer owning each user. Also correct on one point, and elegant. Runner-up R2.", P,
 "C: And E, a central gate running one atomic script on in-memory state. I won't assert it. Let me earn it."])

runner_up(1, ST.runner(1, "R1"), dict(
  view=[
 "C: Runner-up R1, drawn on the same board.", P,
 "C: Here is version one, as we left it.", P,
 "C: R1 draws in one box: a policy database in sharded PostgreSQL, in the cell next to the API.", P,
 "C: The API pods are coloured: they run the decision as a transaction.", P,
 "C: And so is the new database. Everything else is unchanged."],
  how=[
 "C: How it works.", P,
 "C: A team sends its intent.", P,
 "C: The pod opens a transaction and inserts the key, doing nothing on conflict.", P,
 "C: One row means this call owns the key.", P,
 "C: In the same transaction it reads preferences and increments the user's daily counter, only if under the cap.", P,
 "C: It commits to a synchronous standby.", P,
 "C: And enqueues the job.", P,
 "C: A retry arrives with the same key.", P,
 "C: Zero rows inserted: a duplicate, answered with the first notification's ID. This is clean."],
  breaks=[
 "C: Where does it break?", P,
 "C: Run estimate two's campaign through it: four hundred million intents at a hundred and ten thousand a second.", P,
 "C: Each one inserts a key and updates a counter.", P,
 "C: That is two hundred and thirty-two thousand durable writes a second at peak.", P,
 "C: At ten to fifty thousand per primary, between five and twenty-three primaries, each with a synchronous standby.", P,
 "C: And the keys die after seventy-two hours, so something has to delete them.", P,
 "C: A billion deletes a day, with vacuum competing against intake exactly when the campaign runs.", P,
 f"C: To be fair: R1 keeps {ps('S1')} through any failover. It loses on estimate three, not on correctness. At a tenth of this volume I'd choose it."],
  keeps=[
 "C: So what does the pick keep from R1?", P,
 "C: The shape of the claim: set if absent, and everything about one user on one shard.", P,
 "C: What it adds: that state lives in memory with an expiry, so it cleans itself, and one atomic script replaces a transaction."]))

runner_up(1, ST.runner(1, "R2"), dict(
  view=[
 "C: Runner-up R2, the strongest rival, on the same board.", P,
 "C: Version one again. I've erased the policy database.", P,
 "C: R2 puts a consumer between the queue and delivery, drawn where a gate would sit.", P,
 "C: The queue is coloured: it becomes a log of intents keyed by user.", P,
 "C: And so is the consumer: one instance owns each user's partition and keeps their state on its own disk."],
  how=[
 "C: How it works.", P,
 "C: The API only appends the intent to the log, keyed by user.", P,
 "C: All of one user's records reach one consumer, in order.", P,
 "C: It checks its local state: key not seen, one of three today.", P,
 "C: It emits the notification for delivery.", P,
 "C: A retry arrives on the same partition.", P,
 "C: the key is there, and it drops it. No locks, no network call, no race at all. That is a genuinely good property."],
  breaks=[
 "C: Where does it break?", P,
 "C: Marketing appends a campaign: four hundred million intents.", P,
 "C: Ten seconds later, user u-ninety-nine asks for a password reset.", P,
 "C: A partition is read strictly in order.", P,
 "C: So the reset waits behind the user's whole share of the campaign, and everyone else's in that partition.", P,
 "C: The code arrives an hour later, long expired.", P,
 "C: The obvious repair is one log per priority. But then this user's state is split across three consumers, and the daily cap and the duplicate claim race again.", P,
 "C: Estimate two breaks it: an hour against three seconds. R2 couples the decision to the order of the line."],
  keeps=[
 "C: What does the pick keep from R2?", P,
 "C: The best idea in it: one serial owner for each user. An in-memory shard runs one script at a time for that user's keys.", P,
 "C: What it adds: that state sits outside every queue, so consumers of any priority share one claim and one count."]))

mech_slide(1, 5, "A central gate: one atomic script per user", pid("S1") + " and " + pid("S2"),
           "Every intent passes one policy gate. One script on the user's shard claims the key if absent, reads preferences, applies quiet hours, and counts against the cap.",
           "Racing duplicates; opt-outs ignored; night-time marketing; twenty teams each within their own limit and together far over.",
           "About 400 GB of replicated memory; a gate on every send; a recent write can be lost in a failover.", [
 "C: Now the mechanism, earned.", P,
 f"C: It protects {ps('S1')} and {ps('S2')}.", P,
 "C: Every intent goes through one policy gate. For each one, a single script runs on the shard that holds everything about that user: claim the key if absent, read the preferences, check quiet hours, count against the cap. The shard runs one script at a time, so nothing interleaves.", P,
 "C: That rules out racing duplicates, ignored opt-outs, night-time marketing, and twenty polite teams adding up to spam.", P,
 "C: It costs about four hundred gigabytes of replicated memory, one more hop on every send, and, honestly, a recent write can be lost in a failover. We'll come back to that."], part="Mechanism")

stage("Challenge 1 of 6 · the C4 delta", "V2 adds the policy gate and the state cache", "v2", [
 "C: That gives version two on the same board; version one's boxes don't move.", P,
 "C: New: the policy gate, between the API and the queue. Nothing reaches a queue without passing it.", P,
 "C: And the state cache: Redis, sharded by user, holding retry keys, daily counters and a copy of preferences."],
 vtag="V2", cap="V2: adds the policy gate and the Redis state cache")

stage("C4 level 3 · the policy gate", "Inside the policy gate: six components in pipeline order", "comp-gov", [
 "C: One level down, inside the policy gate.", P,
 "C: An intent from the API meets the idempotency gate and the consent and preference check, both on the state cache.", P,
 "C: Then the quiet-hour clock and the frequency capper.", P,
 "C: And finally the template renderer, which reads the template from the store, and the lane and kill router, which publishes to the queues."],
 cap="C4 component view: inside the policy gate")

zoom("Challenge 1 of 6 · the fix, one level down", "Claim, consent, quiet hours and cap in one script", "gov-fix",
  strip(("fixb", "Mechanism", "<code>notif_id</code> is a hash of (team, user, key). One Lua script on shard <code>{user}</code>: claim <code>dedup:{u}:{key}</code> if absent for 72 h; check consent; in quiet hours and not urgent, defer to the 08:00 wake bucket; else count against the daily cap."),
        ("whyb", "Covers, and does not", "Covers concurrent retries, cross-team spam and night sends. A sweeper republishes rows stuck in accepted. Not covered: a lost cache write.")) + rejl(*ST.rej(1)), [
 "C: On the gate, four components carry the fix.", P,
 "C: The idempotency gate.", P, "C: the consent and preference check.", P, "C: the quiet-hour clock.", P, "C: and the frequency capper.", P,
 "C: One level down. The notification ID is a hash of team, user and key, so a retry computes the same ID. Then one script on that user's shard claims the key if absent, with a seventy-two-hour expiry; checks consent; if it's quiet hours and the template isn't urgent, defers to the user's eight o'clock bucket; and otherwise counts against the daily cap.", P,
 "C: That covers concurrent retries, cross-team spam and night sends. A deferred message, or one stranded by a crash, is republished and checked against consent again, without a new claim. A lost cache write it does not cover, yet.", P,
 "C: Rejected: Memcached, because it can't claim a key, read consent and count a cap in one atomic step."],
 cap="C4 component zoom: idempotency, consent, quiet hours and cap")

S(plain("Challenge 1 of 6 · the script", "The whole decision, in the order it runs",
  pseudo('def decide(u, key, tmpl, now):          # on shard {u}\n  if not set_if_absent(dedup(u, key), ttl=72h):\n    return DUPLICATE\n  p = pref(u)\n  if not p.allows(tmpl.category):\n    return SUPPRESSED\n  if quiet(p, now) and not tmpl.urgent:\n    return DEFER(next_wake(p))\n  if tmpl.marketing and incr(cap(u)) > 3:\n    return SUPPRESSED\n  return SEND', hl=(2, 7, 9))), [
 "C: As pseudocode, eleven lines. Line two is the claim: set if absent, with the expiry, and a duplicate returns at once. Line seven defers rather than drops during quiet hours, unless the template is urgent. Line nine counts only marketing against the cap, so a login code never loses to three promotions. The whole function runs on one shard without interruption. One hole to close: if the gate dies after the claim and before publishing, the retry looks like a duplicate. So a sweeper republishes any notification still in accepted after thirty seconds, without claiming again. A deferred one waits in its wake bucket, and comes back through the gate the same way."])

stage("Mechanism 1 · at protocol level", "The second copy loses the claim, and the caller learns it", "seq-governance", [
 "C: At protocol level.", P,
 "C: A team submits with key ord-882.", P,
 "C: The API asks the gate to evaluate it.", P,
 "C: The gate runs the script on the user's shard.", P,
 "C: Claimed, opted in, first of three today.", P,
 "C: It routes the notification to the queue.", P,
 "C: The team's retry arrives with the same key.", P,
 "C: The gate evaluates again.", P,
 "C: the script tries the claim.", P,
 "C: and finds it taken, pointing at the first notification.", P,
 "C: The team gets two hundred and that ID. Nothing is sent twice."],
 cap="Atomic claim: the retry gets the original notification ID and nothing is sent")

stage("Challenge 1 of 6 · the data delta", "The gate's state, and a time to wake", "erd-c1", [
 "C: The model gets what the script needs, marked new.", P,
 "C: In the cache, sharded by user: the retry key, the daily counter, and a copy of the preferences. Everything here either expires or can be rebuilt from the store.", P,
 "C: And on the notification, deliver after: the time a deferred message wakes."],
 cap="Data delta, challenge 1: cache keys per user, and deliver_after")

api_build("Challenge 1 of 6 · the API delta", "A retry gets an answer, and a deferral says so", "POST /v1/notifications", [
  ("POST /v1/notifications\n  ...same request...", (), "old"),
  ("HTTP/1.1 200 OK        (a retry)", ("S1",)),
  ('{"duplicate": true,\n "original": "n-901"}', ("S1",)),
  ("HTTP/1.1 202 Accepted  (quiet hours)", (), "old"),
  ('{"deliver_after": "2026-04-01T08:00+02:00"}', ("S2",))], [
 "C: The contract changes in two places.", P,
 "C: A retry now answers two hundred.", P,
 "C: with a duplicate flag and the original notification's ID, so the caller can stop retrying.", P,
 "C: And a deferred notification says when it will go out, so a team doesn't mistake silence for failure."], delta=True)

S(tech(**ST.tech("gov")), ST.say("gov"))
S(tech(**ST.tech("cache")), ST.say("cache"))

push("Your Redis primary fails over and loses the last second of writes. The retry key is gone, and the retry arrives. Now what?")
S(plain("Challenge 1 of 6 · one level deeper", "The cache is the fast filter; the durable row is the backstop", cards(
  ("grn", "Same ID, same row", "<code>notif_id</code> is derived from (team, user, key): a duplicate writes the same ledger row, and carries the same push collapse ID."),
  ("grn", "Conditional insert before SMS and email", "The dispatcher inserts the attempt <code>IF NOT EXISTS</code> before calling the vendor: only 15 % of sends, ~17,000/s at peak, pay for it."),
  ("red", "What is still at-least-once", "A crash after the vendor accepted and before we recorded it: we send again. For a login code, twice beats never."), cols=3)), [
 P, "C: Redis replicates asynchronously, so this can happen, and I won't pretend otherwise. First, because the notification ID is derived from team, user and key, the duplicate writes the same ledger row, and a duplicate push carries the same collapse ID, so it replaces the first one.", P,
 "C: Second, for the channels where a duplicate can't be replaced, SMS and email, the dispatcher inserts the attempt only if it doesn't exist, before calling the vendor. That costs a coordination round on fifteen percent of sends, about seventeen thousand a second at peak.", P,
 "C: Third, the honest limit. If a worker dies after the vendor accepted and before it recorded that, we will send again. Between us and a vendor, delivery is at-least-once, and for a login code, twice is better than never."])

say_slide([
 "<b>One central gate</b>: no team publishes straight to a delivery queue",
 "<b>One atomic script per user</b>: claim the key, check consent and quiet hours, count the cap",
 "<b>Exact on intents, at-least-once at the vendor</b>: a durable row and a conditional insert back the cache"], [
 P, "V: If asked, I'd say: every notification passes one central gate; no team publishes straight to a queue.",
 P, "V: One atomic script on the user's shard claims the retry key, checks consent and quiet hours, and counts against the cap, so a race can't slip between those steps.",
 P, "V: And I'm exact about intents and honest about vendors: a derived notification ID and a conditional insert back up the cache, and between us and a vendor it's at-least-once.",
 "[pause: 1.0]",
 "N: That fix creates the next question: everything approved now enters one queue. What happens when four hundred million approved messages arrive at once?"])

# ───────── Challenge 2 · 400 M marketing blast vs a password reset ─────────
challenge(2, T, "A 400 million blast and a password reset", "A marketing campaign to four hundred million users is queued. A password reset comes in ten seconds later. What happens to it?",
          ["N: Challenge two is the question that separates strong from average."])

stage("Challenge 2 of 6 · the trace", "One queue puts the reset code behind the whole campaign", "seq-c2-blast", [
 "C: Trace it.", P,
 "C: At nine, marketing launches the spring sale: four hundred million messages into the queue.", P,
 "C: Ten seconds later a user asks to reset a password. The code is valid for ten minutes.", P,
 "C: The dispatchers drain at full bulk speed, in arrival order.", P,
 "C: Thirty-six hundred seconds of messages are ahead of the code.", P,
 "C: At ten o'clock, the code arrives.", P,
 "C: It expired fifty minutes ago."],
 q=True, red=True, cap="Challenge 2 trace: a reset code behind 400 M campaign messages")

zoom("Challenge 2 of 6 · the break", "The router has one line to publish into", "lane-break",
  strip(("case", "Naive answer", "“Put a priority field on the message and let the workers sort.”"),
        ("case", "Why it fails", "A worker can only sort what it has already fetched. The reset is behind hundreds of millions of records it has not read.")), [
 "C: Inside the gate, the lane router.", P,
 "C: It is marked: it publishes everything into one line.", P,
 "C: The naive answer: add a priority field and let workers sort.", P,
 f"C: But a worker can only sort what it has fetched, and the reset is hundreds of millions of records further back. {ps('L1')} breaks."],
 q=True, red=True, cap="C4 component zoom: the lane router writes one queue")

mech_slide(2, 5, "Physically separate lanes, and a class nobody can claim", pid("L1"),
           "Separate topics for critical, high and bulk, each with its own consumers. The class comes from the registered template, never from the request.",
           "A campaign delaying a login code; bulk work occupying the workers that serve it.",
           "Three topic families and fleets; reserved critical capacity that idles most of the day.", [
 "C: The mechanism.", P,
 f"C: It protects {ps('L1')}.", P,
 "C: Three separate sets of topics, critical, high and bulk, each with consumers of its own. And the class is a property of the approved template, not a field the caller fills in.", P,
 "C: That rules out a campaign delaying a login code, and bulk work occupying the workers the code needs.", P,
 "C: It costs three families of topics and workers, and critical capacity that sits mostly idle. That idleness is what we're buying."], part="Mechanism")

zoom("Challenge 2 of 6 · the fix, one level down", "Three lanes, and the class locked to the template", "lane-fix",
  strip(("fixb", "Mechanism", "<code>notif.critical</code> (login codes, fraud) with a reserved fleet sized for 7,000/s; <code>notif.high</code> (orders, messages); <code>notif.bulk</code> fed by a rate-paced campaign expander. The router reads <code>template.priority_class</code>."),
        ("whyb", "Covers, and does not", "A bulk backlog adds nothing to the critical lane. It does not stop one team from flooding the critical lane itself.")) + rejl(*ST.rej(2)), [
 "C: Two components change.", P,
 "C: The template renderer, which reads the class.", P, "C: and the lane router.", P,
 "C: One level down: critical carries login codes and fraud alerts, with a fleet reserved for about seven thousand a second. High carries orders and messages and can borrow idle bulk workers. Bulk is fed by a campaign expander that releases audience chunks at the rate vendors will accept, so four hundred million jobs never sit in the log at once.", P,
 "C: A bulk backlog now adds nothing to the critical lane. A team abusing the critical lane is another matter.", P,
 "C: Rejected: one topic with a priority number in the payload. It is still read in order."],
 cap="C4 component zoom: three priority lanes, class read from the template")

stage("Challenge 2 of 6 · the data delta", "The class lives on the template, the quota per team", "erd-c2", [
 "C: Two additions.", P,
 "C: The template gets a priority class, set when it is reviewed.", P,
 "C: And the cache gets a token bucket per team, which the next push needs."],
 cap="Data delta, challenge 2: template.priority_class and a per-team bucket")

api_build("Challenge 2 of 6 · the API delta", "The job gets a class; a team over its rate is told", "DispatchJob", [
  ("message DispatchJob {\n  string notif_id = 1; ...", (), "old"),
  ("  Priority priority = 5;   // from template", ("L1",)),
  ("}\n// POST /v1/notifications, team over rate:", (), "old"),
  ("HTTP 429  Retry-After: 2", ("L1",))], [
 "C: The contracts.", P,
 "C: The dispatch job carries a priority, filled in by the router from the template. The submit request still has no such field.", P,
 "C: And a team that exceeds its rate gets four-twenty-nine with a retry-after, at intake, before it costs anything."],
 label="protobuf", lang="pseudo", delta=True)

S(tech(**ST.tech("bus")), ST.say("bus"))

push("One team has a bug and submits fifty thousand notifications a second with a critical template. How do the other nineteen survive?")
S(plain("Challenge 2 of 6 · one level deeper", "A bucket per team and class, and a place to put the flood", cards(
  ("grn", "Per-team token bucket", "Each team has a contracted rate per class; above it, <code>429</code> at intake."),
  ("amb", "Quarantine, don't drop", "A team over its critical rate for 10 s is shunted to its own overflow topic, drained when the critical lane is idle."),
  ("red", "Page the owner", "The alert goes to the team that flooded, not to the platform's on-call."), cols=3)), [
 P, "C: Each team gets a contracted rate for each class, enforced at intake with a token bucket.", P,
 "C: A team that stays over its critical rate is diverted into its own overflow topic, so nothing is lost, and it is drained when the lane has room.", P,
 "C: And the page goes to that team. The other nineteen never notice."])

say_slide([
 "<b>Separate lanes with separate workers</b>, not a priority field",
 "<b>The class belongs to the reviewed template</b>, never to the caller",
 "<b>A rate per team and class</b> protects the critical lane from its own users"], [
 P, "V: If asked, I'd say: priority is physical, separate topics with separate workers, so a campaign can't sit in front of a login code.",
 P, "V: The class is set on the reviewed template, because every team believes its own message is urgent.",
 P, "V: And each team has a rate per class, so one bug can't take the critical lane from everyone.",
 "[pause: 1.0]",
 "N: That fix creates the next question: the campaign now drains safely for an hour. What if it's wrong?"])

# ───────── Challenge 3 · the campaign has a typo and 80 M have gone out ─────────
challenge(3, T, "The typo, 80 million in", "That campaign has an embarrassing typo, and eighty million have already gone out when someone presses cancel. What can you actually do, and how fast does it stop?",
          ["N: Challenge three tests the stop, and whether the candidate is honest about its limits."])

stage("Challenge 3 of 6 · the trace", "Marking a row cancelled stops nothing that is already queued", "seq-c3-cancel", [
 "C: Trace it.", P,
 "C: At nine, campaign c-fifty-five starts.", P,
 "C: It expands into jobs on the bulk lane.", P,
 "C: Twelve minutes in, eighty million are sent and forty million more are already queued.", P,
 "C: The marketing lead spots the typo and cancels.", P,
 "C: The campaign row is marked cancelled.", P,
 "C: The dispatchers never read that row. They keep receiving the queued jobs.", P,
 "C: And that goes on for six more minutes."],
 q=True, red=True, cap="Challenge 3 trace: a database cancel does not reach messages already queued")

zoom("Challenge 3 of 6 · the break", "Once routed, a job is out of the control plane's reach", "kill-break",
  strip(("case", "Naive answer", "“Stop the campaign job, then delete its messages from the queue.”"),
        ("case", "Why it fails", "A log cannot delete by campaign from the middle of its partitions. Stopping the expander leaves what is already inside.")), [
 "C: The lane router is the last place that knows about campaigns.", P,
 "C: It is marked: after it publishes, nothing looks back.", P,
 "C: The naive answer: stop the expander and delete the queued messages.", P,
 f"C: But a log can't delete by campaign from the middle of its partitions. Without a check after the queue, {ps('S3')} fails for tens of millions of messages."],
 q=True, red=True, cap="C4 component zoom: routed jobs cannot be recalled from the log")

mech_slide(3, 5, "Stop the source, and check at the socket", pid("S3"),
           "Mark the campaign halted, publish it to every dispatcher, stop the expander; each dispatcher checks an in-memory halted set just before calling the vendor.",
           "Queued jobs firing after a cancel; a dispatcher that missed the message, because it also re-reads the set every 2 s.",
           "A lookup on every send; a few seconds in which sends already on the wire complete.", [
 "C: The mechanism.", P,
 f"C: It protects {ps('S3')}.", P,
 "C: Two stages. Stop the source: mark the campaign halted and stop expanding it. And check at the last moment: publish the halt to every dispatcher, which keeps the halted set in memory and looks at it just before calling the vendor.", P,
 "C: That rules out queued jobs firing after the cancel, including on a dispatcher that missed the broadcast, because each one re-reads the set every two seconds.", P,
 "C: It costs a memory lookup on every send, and whatever is already on the wire completes."], part="Mechanism")

stage("Mechanism 3 · at protocol level", "Cancel, broadcast, and a barrier at the socket", "seq-killswitch", [
 "C: At protocol level.", P,
 "C: The marketing lead cancels c-fifty-five.", P,
 "C: The API marks the campaign row halted, with the time.", P,
 "C: It adds the campaign to the halted set in the cache and publishes it.", P,
 "C: It answers with the state and how many already went.", P,
 "C: Every dispatcher gets the broadcast within about a second.", P,
 "C: And, because broadcasts can be missed, re-reads the set every two seconds.", P,
 "C: Before each send it checks: is this campaign halted? Then drop.", P,
 "C: Dropped jobs are counted as halted, so every intent still resolves.", P,
 "C: Five seconds at worst, and nothing new leaves."],
 cap="Kill switch: broadcast plus a pre-send barrier, with a 2 s re-read as the backstop")

zoom("Challenge 3 of 6 · the fix, one level down", "The router releases in chunks and stops releasing", "kill-fix",
  strip(("fixb", "Mechanism", "The expander releases 10,000-user chunks and checks the halt before each one. Dispatchers hold the halted set in memory: broadcast in ~1 s, re-read every 2 s; a halted job is recorded, not sent."),
        ("whyb", "Covers, and does not", "Stops everything not yet handed to a vendor, including deferred messages. It cannot recall what a vendor has accepted.")) + rejl(*ST.rej(3)), [
 "C: The router carries the fix.", P,
 "C: It is marked.", P,
 "C: It releases the audience in chunks of ten thousand and checks for a halt before each, and every dispatcher holds the halted set, with a two-second re-read.", P,
 "C: That stops everything not yet handed to a vendor, deferred messages included. What a vendor accepted is gone.", P,
 "C: Rejected: deleting messages out of the queue. The log is append-only; check at the reader instead."],
 cap="C4 component zoom: chunked release and the halt check")

S(plain("Challenge 3 of 6 · the barrier", "A few lines in the dispatcher, just before the socket",
  pseudo('# halted: set in memory, fed by broadcast\nevery 2s: halted = cache.members("halted")\n\ndef before_send(job):\n  if job.campaign_id in halted:\n    ledger.resolve(job.notif_id, HALTED)\n    return DROP\n  if job.expired():\n    ledger.resolve(job.notif_id, FAILED)\n    return DROP\n  return SEND', hl=(2, 5, 6))), [
 "C: The barrier in pseudocode. Line two is the backstop for a missed broadcast. Line five is the check itself, in memory, so it costs nothing worth measuring. Line six records the outcome: a halted notification is resolved, not lost. And line eight applies the same idea to staleness: a message past its useful life is not sent."])

stage("Challenge 3 of 6 · the data delta", "What the halt needs to remember", "erd-c3", [
 "C: The model.", P,
 "C: On the campaign: how many were sent, and when it was halted. That's the honest answer to how many got it.", P,
 "C: In the cache: the set of halted campaigns."],
 cap="Data delta, challenge 3: sent_count, halted_at, and the halted set")

api_build("Challenge 3 of 6 · the API delta", "Cancel answers with the truth; the job knows its campaign", "POST cancel", [
  ('{"campaign_id": "c-55", "state": "halted",', (), "old"),
  (' "sent": 80100000,', ("S3", "audit")),
  (' "halted_at": "2026-04-01T09:12:09Z"}', ("audit",)),
  ("message DispatchJob { ...", (), "old"),
  ("  string campaign = 6; }", ("S3",))], [
 "C: The contracts.", P,
 "C: The cancel response now says how many already went out.", P,
 "C: and when the halt took effect. That's what the marketing lead needs in the next five minutes.", P,
 "C: And the job carries its campaign, because the barrier can't check what it doesn't know."], delta=True)

push("And the eighty million that already went out? Can you take any of them back?")
S(plain("Challenge 3 of 6 · one level deeper", "Be honest, channel by channel", table(["Channel", "After send", "What we do"], [
  ["<b>In-app inbox</b>", "<b>yes</b>: we own it", "hide or correct the item; every later read sees the fix"],
  ["<b>Push</b>", "partly", "a quiet replacement with the same collapse ID replaces a banner still on screen; one already swiped away would appear again"],
  ["<b>Email</b>", "<b>no</b>", "send a second message only if the mistake is harmful"],
  ["<b>SMS</b>", "<b>no</b>", "nothing; say so"]], "bt sm")), [
 "C: Channel by channel, and the honesty is the point.", P,
 "C: The in-app inbox: yes. We own it, so we correct or hide the item.", P,
 "C: Push: partly. A replacement with the same collapse ID takes the place of a banner that's still showing. But for someone who swiped it away, it shows up as a new one, so use it only if the mistake is worth that.", P,
 "C: Email: no, once the receiving server has it. A second apology to eighty million people is usually worse than the typo.", P,
 "C: And SMS: no. Say that plainly."])

say_slide([
 "<b>Stop the source and check at the socket</b>: chunked release, plus a halted set in every dispatcher",
 "<b>A broadcast with a 2 s re-read</b> keeps the 5-second promise even when a message is missed",
 "<b>State what cannot be recalled</b>: correct the inbox, replace some pushes, never promise email or SMS"], [
 P, "V: If asked, I'd say: cancel stops the campaign expander and publishes the halt to every dispatcher, which checks it in memory right before calling the vendor.",
 P, "V: A re-read every two seconds covers a missed broadcast, so the five-second promise doesn't depend on one message arriving.",
 P, "V: And I say what I can't take back: I can correct our inbox and replace some push banners, not a delivered email or text.",
 "[pause: 1.0]",
 "N: That fix creates the next question: a message is cleared to send. The vendor doesn't answer. Now what?"])

# ───────── Challenge 4 · push times out, fallback duplicates ─────────
challenge(4, T, "The push that failed, and arrived", "A push times out, so you fall back to another channel. Then the push arrives anyway, and the user gets both. How do you handle provider failure and fallback?",
          ["N: Challenge four goes inside the dispatchers: unknown outcomes, and a twelve-million-dollar fallback."])

stage("Challenge 4 of 6 · the trace", "A timeout treated as failure, and the bill", "seq-c4-dup", [
 "C: Trace it.", P,
 "C: At two in the afternoon a dispatcher sends push n-nine-oh-one.", P,
 "C: A second passes with no answer.", P,
 "C: The naive worker calls that failure and sends an SMS.", P,
 "C: The SMS arrives.", P,
 "C: Then the push, which the gateway had accepted all along, arrives too.", P,
 "C: The user has the same alert twice.", P,
 "C: And if the push gateway is slow for half an hour, that is estimate six: thirteen and a half million texts."],
 q=True, red=True, cap="Challenge 4 trace: a timeout read as failure duplicates the alert and burns SMS")

stage("C4 level 3 · the channel dispatchers", "Inside the dispatchers: six components", "comp-disp", [
 "C: Before marking the break, the whole dispatcher container.", P,
 "C: The pre-send guard consumes the lanes and checks the cache; the provider pacer holds each vendor's rate limit.", P,
 "C: The channel adapters talk to the vendors, and the ledger writer records every attempt.", P,
 "C: And on the second row, the fallback engine, and token and bounce hygiene, which will receive what vendors send back."],
 cap="C4 component view: inside the channel dispatchers")

zoom("Challenge 4 of 6 · the break", "An adapter reports 'timeout' and the fallback believes it", "fb-break",
  strip(("case", "Naive answer", "“Wrap the push in try/except; on any error, call the SMS adapter.”"),
        ("case", "Why it fails", "A timeout is not a no. The outcome is unknown, so a second channel may be a second copy.")), [
 "C: Two components.", P,
 "C: The adapters, which return only success or error.", P, "C: and the fallback engine, which acts on it at once.", P,
 "C: The naive answer: catch the error and call the next channel.", P,
 "C: But a timeout isn't a no. The outcome is unknown."],
 q=True, red=True, cap="C4 component zoom: adapters and fallback engine")

mech_slide(4, 5, "Unknown is not failed: wait for proof, with an expiry", pid("S1") + " and " + pid("L2"),
           "A permanent error falls back at once. A timeout retries the same push; the push expires; after the receipt wait, one compare-and-set claims the next channel if nothing was delivered.",
           "Two channels for one alert while the first is still in flight; a fallback with no end.",
           "A receipt path back from vendors and the app; 15 s or more before a second channel.", [
 "C: The mechanism.", P,
 f"C: It protects {ps('S1')} and {ps('L2')}.", P,
 "C: Separate two kinds of error. A permanent one, such as an unregistered token, falls back at once. A timeout is unknown: retry the same push with the same IDs; give the push an expiry shorter than our patience, so the gateway stops trying; and after the wait, claim the next channel with a compare-and-set that succeeds only if nothing has reported delivery.", P,
 "C: That rules out two channels racing for one alert, and a fallback that never resolves.", P,
 "C: It costs a path for receipts and acks to come back, and fifteen seconds or more before the second channel."], part="Mechanism")

stage("Challenge 4 of 6 · the C4 delta", "V3 adds webhook ingest: the way back", "v3", [
 "C: Version three adds the way back.", P,
 "C: Webhook ingest: vendors call it with SMS delivery reports, email bounces and opt-out replies. It writes them to the cache and passes them to the dispatchers. Push proof arrives from our own app through the API, because the gateway sends none."],
 vtag="V3", cap="V3: adds webhook ingest for vendor receipts, bounces and opt-outs")

stage("Mechanism 4 · at protocol level", "The app's ack arrives, and the fallback is refused", "seq-fallback", [
 "C: At protocol level.", P,
 "C: The dispatcher sends the push with a collapse ID, and an expiry fifteen seconds out.", P,
 "C: A socket timeout: unknown.", P,
 "C: It retries the same push, same IDs.", P,
 "C: At four seconds the push arrives.", P,
 "C: Our app acknowledges it.", P,
 "C: and the API marks it delivered.", P,
 "C: At eighteen seconds, both the wait and the push's expiry have passed.", P,
 "C: The fallback engine tries to claim email, only if not delivered.", P,
 "C: Refused.", P,
 "C: No second channel."],
 cap="Receipt-gated fallback: the compare-and-set is refused because the app already acknowledged")

zoom("Challenge 4 of 6 · the fix, one level down", "Guard, pacer and fallback engine", "fb-fix",
  strip(("fixb", "Mechanism", "Permanent error: fall back now. Timeout or 5xx: retry with jitter, same collapse ID; over 20 % errors opens that vendor's breaker and shifts to a second one. Push expiry ≤ the wait, then compare-and-set to the next channel."),
        ("whyb", "Covers, and does not", "Removes the common duplicate. A delivered push whose ack is lost can still be followed by a fallback: we accept that for critical messages.")) + rejl(*ST.rej(4)), [
 "C: Three components.", P,
 "C: The pre-send guard, which holds the attempt claim.", P, "C: the provider pacer.", P, "C: and the fallback engine.", P,
 "C: One level down: permanent errors fall back immediately. Timeouts and server errors retry with jitter and the same collapse ID. If a vendor passes twenty percent errors, its circuit breaker opens and traffic shifts to the second vendor. And the push expires no later than our wait, before the compare-and-set claims the next channel.", P,
 "C: This removes the common duplicate. It doesn't remove all: a push that arrived whose ack got lost can still be followed by a fallback. For a critical message I accept that.", P,
 "C: Rejected: falling back the instant a push call times out."],
 cap="C4 component zoom: guard, pacer and receipt-gated fallback")

S(dia("Challenge 4 of 6 · the lifecycle", "Two waiting states, each with its own clock", "state-notif",
      cap="The lifecycle now: deferred until the wake time; awaiting a receipt before fallback"), [
 "C: The lifecycle gains its two waiting states.", "[+*]",
 "C: Deferred, from challenge one, wakes at the user's morning and goes back through the gate. Awaiting, new here, waits for a receipt, and leaves either to delivered, or to the next channel, or to failed. Every state has an exit and a clock."])

stage("Challenge 4 of 6 · the data delta", "A notification gets attempts", "erd-c4", [
 "C: And the attempts table promised in chapter three.", P,
 "C: Delivery attempt: the notification, the attempt number, the channel, the vendor's message ID so a receipt can find it, and the status."],
 cap="Data delta, challenge 4: delivery_attempt")

api_build("Challenge 4 of 6 · the API delta", "Receipts come back in: from vendors, and from our app", "POST webhooks", [
  ("POST /v1/webhooks/{vendor}", ("L2",)),
  ("X-Signature: hmac-sha256=…", ("S2",)),
  ('{"vendor_msg_id": "SM81",', ("L2",)),
  (' "status": "undelivered"}', ("L2",)),
  ("POST /v1/notifications/n-901:ack   (app)", ("S1",)),
  ("message DispatchJob { ...", (), "old"),
  ("  int32 attempt = 7; }", ("S1",))], [
 "C: The new contracts.", P,
 "C: A webhook endpoint per vendor.", P,
 "C: It is signed, because an opt-out or a delivery report that anyone can forge is worthless.", P,
 "C: with the vendor's message ID.", P,
 "C: and the status.", P,
 "C: An acknowledgement from our app, which is push's only proof.", P,
 "C: And the job carries an attempt number, so a retry and a fallback are told apart."], delta=True)

S(tech(**ST.tech("disp")), ST.say("disp"))
S(tech(**ST.tech("hook")), ST.say("hook"))

push("The push gateway is down for a whole country, and everything wants to fall back to SMS. What stops that?")
S(dia("Challenge 4 of 6 · one level deeper", "SMS fallback is a permission, with a money limit", "cost",
      chip=chips("critical templates only", "daily $ cap per team"), cap="Monthly bill by channel, and what naive push-to-SMS fallback adds"), [
 "C: Look at the bill. Email is under half a million a month and SMS is twelve million. A half-hour push outage with naive fallback adds a quarter of a million. A whole day of it adds thirteen million, more than a normal month. So two rules in the fallback engine: only templates marked critical and explicitly allowed may fall back to SMS, everything else goes to the inbox or waits; and each team has a daily money limit for SMS, checked in the cache, that stops non-essential texts before they overspend."])

say_slide([
 "<b>A permanent error falls back at once; a timeout means unknown</b>",
 "<b>Retry the same ID, let the push expire, then compare-and-set</b> the next channel",
 "<b>SMS fallback only for critical templates</b>, under a money limit"], [
 P, "V: If asked, I'd say: a rejected token falls back immediately, but a timeout is not a failure, it's an unknown.",
 P, "V: So I retry with the same collapse ID, let the push expire, wait for a receipt or our app's ack, and only then claim the next channel with a compare-and-set.",
 P, "V: And SMS is a permission on critical templates with a money limit, because one outage could cost more than a month.",
 "[pause: 1.0]",
 "N: That fix creates the next question: vendors now send things back. What do we do with dead tokens, bounces, and phones that change hands?"])

# ───────── Challenge 5 · dead tokens, bounces, a shared device ─────────
challenge(5, T, "Dead tokens, a 6 % bounce rate, a shared tablet", "Months in, a third of your device tokens are dead, one team's campaign hits a six percent bounce rate and your sending domain is being throttled, and someone sees another person's message preview on a shared tablet. Fix it.",
          ["N: Challenge five is about what rots outside the send path: tokens, reputation and ownership."])

stage("Challenge 5 of 6 · the trace", "Three slow failures from ignoring what comes back", "seq-c5-rot", [
 "C: Trace three slow failures.", P,
 "C: Six months in, we're pushing to a hundred and fifty million dead tokens.", P,
 "C: The gateway says unregistered, nobody listens, and we send again tomorrow.", P,
 "C: One Tuesday, a team emails a two-year-old list.", P,
 "C: Six percent hard-bounce, on the one domain we send everything from.", P,
 "C: The mailbox providers throttle it, and password-reset mail lands in spam.", P,
 "C: Meanwhile, on a shared tablet, one person logs out and another logs in.", P,
 "C: and the first person's message preview appears on the second person's screen."],
 q=True, red=True, cap="Challenge 5 trace: dead tokens, a poisoned domain and a leaked preview")

zoom("Challenge 5 of 6 · the break", "Nothing acts on what the vendors tell us", "rep-break",
  strip(("case", "Naive answer", "“Keep a list of tokens per user; send everything from one mail domain.”"),
        ("case", "Why it fails", "The list only grows; one bad campaign damages every team's mail; a token outlives the login it was registered under.")), [
 "C: Token and bounce hygiene.", P,
 "C: It is marked: it receives, and does nothing.", P,
 "C: The naive answer: append tokens to the user, one mail domain for all.", P,
 f"C: The list only grows, one campaign hurts every team, and a token outlives its login, which breaks {ps('S2')}."],
 q=True, red=True, cap="C4 component zoom: token and bounce hygiene")

mech_slide(5, 5, "Act on feedback, and separate reputations", pid("S2") + " and " + pid("L1"),
           "Revoke a token on 410; suppress a hard-bounced address for every team; halt a campaign over 3 % bounces; send critical mail from its own domain and IPs; one user per installation.",
           "Wasted sends; one team's list blocking another team's login codes; previews for the wrong person.",
           "Warming and running separate sending pools; a logout hook in the apps.", [
 "C: The mechanism.", P,
 f"C: It protects {ps('S2')} and {ps('L1')}.", P,
 "C: Act on every piece of feedback. Revoke a token the moment the gateway says it's gone. Suppress a hard-bounced address for all teams. Halt a campaign whose bounce rate crosses three percent, well before the level around five percent where mail providers start reviewing senders. Send critical mail from a domain and addresses of its own. And let one installation belong to one user.", P,
 "C: That rules out endless dead sends, one team's list blocking another's login codes, and previews on the wrong screen.", P,
 "C: It costs separate sending pools to warm and run, and a logout hook in every app."], part="Mechanism")

zoom("Challenge 5 of 6 · the fix, one level down", "Hygiene writes what the next send reads", "rep-fix",
  strip(("fixb", "Mechanism", "410 / UNREGISTERED sets <code>revoked_at</code>; a hard bounce adds the address to <code>suppressed</code>; &gt; 3 % bounces halts the campaign through challenge 3's switch; <code>auth.</code> and <code>news.</code> mail domains are separate; a login rebinds the installation."),
        ("whyb", "Covers, and does not", "Keeps dead tokens and bad addresses out of the next send and shields critical mail. It cannot undo a reputation already lost.")) + rejl(*ST.rej(5)), [
 "C: Two components.", P,
 "C: Hygiene.", P, "C: and the ledger writer that records it.", P,
 "C: One level down: an unregistered answer revokes the token; a hard bounce suppresses the address; crossing three percent halts the campaign using the switch from challenge three; login codes go from their own mail domain; and a login rebinds the installation to the new user.", P,
 "C: The next send reads clean data. A reputation already lost still takes weeks to rebuild.", P,
 "C: Rejected: one mail domain and address pool for everything."],
 cap="C4 component zoom: revocation, suppression, bounce halt")

stage("Challenge 5 of 6 · the data delta", "Two columns that stop the repeat", "erd-c5", [
 "C: The model.", P,
 "C: On preferences, the suppressed addresses, so every team's next send sees them.", P,
 "C: And on the device token, revoked at."],
 cap="Data delta, challenge 5: suppressed addresses and revoked tokens")

api_build("Challenge 5 of 6 · the API delta", "Logout says so, and the push carries no private text", "device binding", [
  ("PUT /v1/users/42/devices/d-7  (rebinds)", (), "old"),
  ("DELETE /v1/users/42/devices/d-7  (logout)", ("S2",)),
  ('{"aps": {"mutable-content": 1},', ("FR3",)),
  (' "notif_id": "n-901"}   // no private text', ("S2",))], [
 "C: The contracts.", P,
 "C: Logout deletes the binding.", P,
 "C: And for sensitive templates the push payload carries no private text. It lets the app's extension run.", P,
 "C: It runs with only the notification ID, and the app fetches the text with the current user's session."], lang="http", delta=True)

push("The user logged out in airplane mode, so your server never heard. What protects them?")
S(plain("Challenge 5 of 6 · one level deeper", "Three layers, none of which needs the logout call", cards(
  ("grn", "Rebind on the next login", "The installation ID is the key: the new login takes it over, whether or not the old logout arrived."),
  ("grn", "ID-only payload", "The app extension fetches the text with the current session; wrong user, nothing to show."),
  ("amb", "Clear the tray locally", "The app removes its own notifications at logout, offline included."), cols=3)), [
 P, "C: First, the next login takes the installation over, whether or not the logout ever arrived.", P,
 "C: Second, sensitive pushes carry only an ID, and the app fetches the text with whoever is logged in now. Wrong person, nothing to show.", P,
 "C: And third, the app clears its own banners from the tray at logout, which works offline."])

say_slide([
 "<b>Every vendor answer changes data</b>: revoke, suppress, halt",
 "<b>Reputation is a bulkhead</b>: critical mail on its own domain and addresses",
 "<b>One installation, one user, no private text in the payload</b>"], [
 P, "V: If asked, I'd say: every answer from a vendor changes something. Dead tokens are revoked, bad addresses suppressed for everyone, and a bouncing campaign halts itself.",
 P, "V: Critical mail has its own reputation, so a marketing mistake can't block a password reset.",
 P, "V: And a device belongs to one user at a time, with private text fetched under the current session.",
 "[pause: 1.0]",
 "N: That fix creates the last question: everything is in place. How would you know it stopped working?"])

# ───────── Challenge 6 · how would you know it is broken ─────────
challenge(6, T, "Green dashboards, silent phones", "Queues are empty, every vendor call succeeds, and login codes by SMS have not reached a single phone in one country for forty minutes. How did that happen, and how would you know first?",
          ["N: Challenge six is observability, and at the manager bar, twenty teams and one on-call."])

stage("Challenge 6 of 6 · the trace", "'Queued' is not 'delivered'", "seq-c6-silent", [
 "C: Trace it.", P,
 "C: A user in Germany asks for a login code.", P,
 "C: Our adapter sends it to SMS vendor A.", P,
 "C: The vendor answers: queued, in forty-five milliseconds.", P,
 "C: It hands the message to a carrier route", P,
 "C: that has stalled. Nothing reaches phones.", P,
 "C: Our dashboards show full success and no queue lag.", P,
 "C: The only signal is delivery receipts for that country prefix, falling from ninety-eight percent to four.", P,
 "C: And forty minutes later, users tell us."],
 q=True, red=True, cap="Challenge 6 trace: the vendor accepts every send while a carrier route delivers none")

stage("Challenge 6 of 6 · the C4 delta", "V4 adds the canary prober", "v4", [
 "C: Version four adds the last box.", P,
 "C: The canary prober: it sends real notifications to test phones and mailboxes through the front door, and computes, from the ledger, what share of accepted sends produced a receipt."],
 vtag="V4", cap="V4: adds the canary prober measuring receipts and synthetic loopbacks")

S(plain("Challenge 6 of 6 · the fix, one level down", "Three signals that measure what the user got", cards(
  ("grn", "1 · Receipt rate per route", "<code>receipts ÷ accepted</code> over 2 minutes, by channel, vendor and country prefix. Below 80 %: shift that route to the second vendor."),
  ("grn", "2 · Canaries", "Every minute, a critical send to test phones and inboxes; page if it takes longer than 3 s."),
  ("grn", "3 · Conservation", "Every minute: accepted = delivered + suppressed + deferred + halted + failed + in flight."), cols=3) +
  rejl(*ST.rej(6))), [
 "C: Three signals.", P,
 "C: First, receipts divided by accepted sends, over two minutes, for every channel, vendor and country prefix. Under eighty percent on one route, and traffic moves to the other vendor automatically.", P,
 "C: Second, canaries every minute to real test phones and mailboxes, which catches what receipts can't, such as a message that arrives late.", P,
 f"C: Third, conservation: every accepted intent is in exactly one place. That is {ps('L2')}, checked.", P,
 "C: Rejected: alerting on queue lag and vendor success codes. Both stayed green."])

S(plain("Challenge 6 of 6 · symptom pairs", "One signal alerts; a pair diagnoses", table(["Signal", "Paired with", "Diagnosis and action"], [
  ["vendor success 100 %", "receipts under 80 % on one prefix", "carrier route dead: shift vendor"],
  ["push accepted, normal", "app acks fall for one app version", "client bug: roll back that release"],
  ["bulk lag growing", "critical p99 flat", "lanes working: do not page"],
  ["suppressions up 10 ×", "one team's duplicate rate 90 %", "their retry loop: tell the team"],
  ["bounces over 3 % on a campaign", "critical mail bounces normal", "bad audience: halted; pool safe"]], "bt xs mx")), [
 "C: Read them in pairs.", P,
 "C: The vendor says yes and receipts say no, on one prefix: a dead carrier route.", P,
 "C: Pushes accepted but acks falling for one app version: our client broke.", P,
 "C: Bulk lag growing while critical stays flat: the lanes are doing their job. Nobody gets paged.", P,
 "C: Suppressions up tenfold with one team's duplicate rate: their retry loop, and the gate is absorbing it.", P,
 "C: And bounces up on one campaign only: a bad list, already halted."])

stage("Challenge 6 of 6 · the data delta", "A rollup per minute, route and prefix", "erd-c6", [
 "C: The last table.", P,
 "C: A receipt rollup: per minute, per channel and vendor, per country prefix, how many were accepted and how many produced a receipt. It's small, and it's the SLI."],
 cap="Data delta, challenge 6: receipt_rollup")

push("Twenty teams depend on this. What is the quota model, and what does your on-call actually own?")
S(plain("Challenge 6 of 6 · one level deeper", "The contract with twenty teams", cards(
  ("grn", "Fail on the caller's thread", "Unknown template or missing variable: <code>422</code> at intake, not a failed job at 2 a.m."),
  ("amb", "Three limits per team", "Rate per class, bulk volume per day, SMS money per day, charged back to the team."),
  ("red", "Split the pages", "A team's rejected sends, bounce halt or exhausted budget page that team; the platform pages on its own SLIs."), cols=3)), [
 P, "C: At the manager bar, three agreements. Mistakes fail on the caller's own request: a missing variable is a four-twenty-two at intake.", P,
 "C: Each team has three limits, rate per class, daily bulk volume, and daily SMS money, and pays for what it uses.", P,
 "C: And pages are split. A team's own errors go to that team. The platform on-call owns intake availability, critical latency, receipt rate and the kill switch."])

say_slide([
 "<b>A vendor's success is not delivery</b>: measure receipts by route and country",
 "<b>Canaries and conservation</b> catch what receipts alone cannot",
 "<b>Team mistakes page the team</b>; the platform pages on platform promises"], [
 P, "V: If asked, I'd say: a vendor's success code means queued, so my indicator is receipts over accepted sends, by channel, vendor and country, with automatic vendor shift.",
 P, "V: I add canaries to real devices and a per-minute conservation check, so nothing can quietly disappear.",
 P, "V: And with twenty teams, their mistakes fail on their requests and page them, while we page only on what we promised.",
 "[pause: 1.0]"])
