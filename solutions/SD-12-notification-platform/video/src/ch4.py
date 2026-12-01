from dsl import *
import stack
P = "[+]"
B = lambda x: f'<span class="bad">{x}</span>'
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 6   # challenges

# ───────────────────────── 4 · C4 evolution through interviewer challenges ─────────────────────────
chapter(4, "Design, driven by challenges", 3, "V1 is the C4 container view; every challenge evolves it", [
 "C: Now chapter four: the architecture. We start with version one—the simplest C4 container view that separates intent intake from delivery—and then let the interviewer break it six times."])

stage("C4 level 2 · containers", "The simplest correct baseline: intent intake decoupled from delivery", "v1", [
 "C: Here is version one, drawn in the order a notification travels.", P,
 "C: On the top left, our twenty product teams.", P,
 "C: They call the notification API in Go, which authenticates the tenant, checks the template schema, and returns two-oh-two Accepted.", P,
 "C: The API records the intent and reads templates in the ledger store—Cassandra for the high-write ledger and inbox, alongside PostgreSQL for templates and campaigns.", P,
 "C: The API publishes the job to a durable Kafka queue.", P,
 "C: Channel dispatchers consume from the queue, format the provider payload, and update the ledger.", P,
 "C: Dispatchers deliver out to the external channel providers—APNs, FCM, SES, and Twilio.", P,
 "C: And on the bottom left, the user reads their in-app inbox and updates preferences through the API. Intent and delivery are cleanly separated from day one."],
 vtag="V1", cap="V1: the C4 container view: intake and delivery decoupled by a durable queue")

stage("Flow · FR1 and FR3 on V1", "Trace an intent on the happy path: six numbered steps", "flow-v1", [
 "C: Let's walk the happy path on version one once, numbered.", P,
 "C: Step one: a product team POSTs an intent with an idempotency key to the notification API and gets two-oh-two Accepted.", P,
 "C: Step two: the API writes the accepted intent row to the ledger store.", P,
 "C: Step three: the API enqueues the job onto the Kafka queue.", P,
 "C: Step four: a channel dispatcher consumes the job.", P,
 "C: Step five: the dispatcher sends the message through the external channel provider.", P,
 "C: Step six: when the user opens the app, they read their in-app inbox or update preferences through the API."],
 cap="V1 happy path: intake, durable queue, dispatch, and inbox read")

S(tech(**ST.tech("api")), ST.say("api"))
S(tech(**ST.tech("store")), ST.say("store"))

# ───────── Challenge 1 · five retries and a 3 a.m. spam storm ─────────
challenge(1, T, "Five retries and a 3 a.m. spam storm", "A team's retry loop sends the same order notification five times, while three marketing teams each blast the same user at 3 a.m. local time. Whose job is it to stop that, and how?",
          ["N: Challenge one is the crux of the platform: central governance versus twenty independent product teams."])

S(trace("Challenge 1 of 6 · the trace", "Concurrent retries and uncoordinated teams hit one phone", [
  ("03:12:04.100", "Orders times out and fires 5 retries with <code>key: ord-882</code>"),
  ("03:12:04.105", "Non-atomic check sees no row → " + B("5 identical pushes buzz the phone")),
  ("03:14:00", "3 marketing teams each enqueue a promo to <code>u-42</code> (Berlin, 03:14 CET)"),
  ("03:14:02", "No central quiet-hour or cap gate → " + B("3 marketing buzzes at 3:14 a.m."))],
  hedge=("Result", "Eight notifications in three minutes; the user disables OS notifications forever.")), [
 "C: Trace what happens on version one.", P,
 "C: At three-twelve a.m., Orders times out and fires five concurrent retries with key ord-882.", P,
 "C: A non-atomic read-before-write lets all five pass, buzzing the phone five times.", P,
 "C: Two minutes later, three marketing teams each target user u-42, asleep in Berlin at three-fourteen a.m.", P,
 "C: With no central gate, three marketing blasts fire in the middle of the night.", P,
 "C: By three-fifteen, the user turns off OS notifications for our app forever."])

stage("Challenge 1 of 6 · the break", "V1 lets every team enqueue straight to the delivery bus", "v1-break", [
 "C: Here is version one with the break marked.", P,
 "C: The notification API accepts whatever a team sends and pushes it straight to the queue,", P,
 f"C: and the ledger store cannot run a hundred and sixteen thousand multi-row transactional checks a second for deduplication, quiet hours, and cross-team frequency caps. Both {ps('S1')} and {ps('S2')} break."],
 cap="V1 break: no central policy gate or atomic in-memory state between intake and the queue")

mech_slide(1, 5, "A central governance gate on in-memory state", pid("S1") + " and " + pid("S2"),
           "Run every intent through one policy pipeline backed by Redis on {user_id}: atomic 72h SET NX dedup, consent check, local quiet-hour deferral, and a rolling 24h counter.",
           "Duplicate sends from caller retry loops; marketing blasts during local sleep hours; twenty teams spamming one user.",
           "A 400 GB Redis Cluster; time-bucketed delay topics for quiet hours; a 180 ms governance stage.", [
 "C: The mechanism.", P, f"C: It protects {ps('S1')} and {ps('S2')}.", P,
 "C: Every intent passes through one central policy gate backed by Redis hash-tagged on the user ID: a single atomic Lua script claims a seventy-two-hour dedup key, checks channel consent, evaluates local quiet hours, and increments the user's rolling twenty-four-hour frequency counter.", P,
 "C: It rules out duplicate sends from caller retry loops, marketing messages during local sleep hours, and twenty teams spamming the same user.", P,
 "C: It costs about four hundred gigabytes of Redis memory across sixty-four shards, wake-window delay buckets for deferred messages, and a hundred and eighty milliseconds on the intake budget."], part="Mechanism")

S(plain("Challenge 1 of 6 · the options", "Four places to enforce dedup, quiet hours and frequency caps", table(["Approach", "Stops cross-team spam", "Handles 116,000/s", "Fails when"], [
  ["A · trust each product team's SDK", "no", "yes", "Team A cannot see Team B's sends or the user's quiet hours"],
  ["B · SQL transaction in Postgres per message", "yes", "no", "116,000 row locks and joins a second melt the primary"],
  ["C · drop quiet-hour messages at the provider adapter", "partial", "yes", "messages are lost instead of held until 08:00 local time"],
  ("pick", ["<b>D · central policy gate + Redis Lua on {user_id} + wake buckets</b>", "yes", "yes (&lt; 1 ms)", "needs write-through on STOP opt-outs and Cassandra fallback"])], "bt xs mx") +
  line("Centralize policy once in memory; defer quiet-hour traffic into 15-minute wake buckets instead of dropping it.", "a")), [
 "C: We have four serious options for where governance lives.", P,
 "C: Option A, an SDK inside each product team's service: fast, but Team A's process has no idea that Team B and Team C already messaged this user today.", P,
 "C: Option B, a relational SQL transaction per send: expressive, but a hundred and sixteen thousand row locks a second during a campaign melts the database.", P,
 "C: Option C, dropping messages at the provider adapter during quiet hours: that throws away valid engagement notifications instead of holding them until morning.", P,
 "C: Option D, which I pick: a central policy gate running an atomic Redis Lua script on the user's shard, paired with fifteen-minute wake-window topics for quiet-hour deferral.", P,
 "V: Centralize policy once in memory, and defer quiet-hour messages to the user's morning window instead of dropping them."])

stage("Challenge 1 of 6 · the C4 delta", "A policy gate and an in-memory state cache", "v2", [
 "C: That produces version two on our container view. Version one's boxes stay right where they were.", P,
 "C: First new container: the policy gate, sitting between the notification API and the priority queues.", P,
 "C: Second new container: the state cache in Redis Cluster, hash-tagged by user ID, holding seventy-two-hour dedup locks, rolling twenty-four-hour counters, cached consent, and campaign halt flags."],
 vtag="V2", cap="V2: the policy gate and Redis state cache sit between intake and the queues")

stage("C4 level 3 · the policy gate", "Inside the policy gate: six components in pipeline order", "comp-gov", [
 "C: Let's open the policy gate one level down to see its six components.", P,
 "C: An intent from the API hits the idempotency gate first, then the consent and preferences check, both talking to the Redis state cache.", P,
 "C: Next, the quiet-hour clock checks the user's local timezone and the frequency capper checks their rolling twenty-four-hour counter.", P,
 "C: Finally, the template renderer fills the localised template from the store, and the lane and kill router publishes the rendered payload to the right Kafka queue."],
 cap="C4 component view: inside the policy gate")

zoom("Challenge 1 of 6 · the fix, one level down", "One Lua script on {user_id} for dedup, consent, quiet hours and cap", "gov-fix", strip(("fixb", "Mechanism", "Lua on <code>{user_id}</code>: <code>SET dedup:{u}:{key} NX EX 259200</code>; check channel consent bitmask; if in quiet hours and not <code>critical</code>, route to <code>delay.{wake_15m}</code>; else <code>INCR cap:{u}:{day}</code> (reject if &gt; 3 bulk)."),
                  ("whyb", "Covers, and does not", "Concurrent retries, cross-team spam, local sleep hours. Critical 2FA and fraud alerts bypass quiet hours and the daily cap by template policy.")) + rejl(*ST.rej(1)), [
 "C: On the policy gate zoom, four components carry this fix.", P,
 "C: The idempotency gate,", P, "C: the consent and preference check,", P, "C: the quiet-hour clock,", P, "C: and the frequency capper.", P,
 "C: One level down: all four keys for user u-42 carry the Redis hash tag u-42, so they live on one shard. One Lua script runs atomically: first, SET dedup user key NX with a seventy-two-hour expiry—if it exists, stop immediately as Suppressed. Second, check the consent bitmask. Third, convert the current UTC timestamp to the user's IANA timezone; if it falls inside their quiet window and the template is not critical, compute their eight a.m. wake bucket and route to a fifteen-minute delay topic. Fourth, increment the user's twenty-four-hour bulk counter and suppress if it exceeds three.", P,
 "C: That covers concurrent retries, twenty-team spam, and 3 a.m. wake-ups, while letting critical two-factor codes through immediately.", P,
 "C: Rejected: leaving deduplication and frequency caps to each calling team's SDK. Twenty independent services cannot enforce a shared per-user cap."], cap="C4 component zoom: idempotency, consent, quiet-hour clock, and frequency capper")

S(tech(**ST.tech("gov")), ST.say("gov"))
S(tech(**ST.tech("cache")), ST.say("cache"))

push("A user replies STOP to an SMS—or clicks one-click email unsubscribe—while a campaign is running. Your Redis cache still says opted-in for the next ten minutes. What happens?")
stage("Challenge 1 of 6 · one level deeper", "Atomic Lua evaluation, and write-through on STOP opt-out", "seq-governance", [
 "C: Here is the protocol sequence, and how we eliminate the stale-consent window.", P,
 "C: A product team submits notification ord-882 for user u-42.", P,
 "C: The API returns two-oh-two Accepted with ID n-901.", P,
 "C: The API hands n-901 to the policy gate.", P,
 "C: The gate runs the single Lua script on the user's Redis shard: SET NX dedup, consent check, and twenty-four-hour cap.", P,
 "C: Redis returns OK: first attempt, opted in, message one of three today.", P,
 "C: Now the team's retry loop fires a second time with the same key ord-882.", P,
 "C: It reaches the policy gate,", P,
 "C: SET NX sees the key already exists,", P,
 "C: and the gate suppresses the retry with zero second send.", P,
 "C: And when a user replies STOP or unsubscribes, our webhook receiver writes straight through to Cassandra and updates the user's Redis consent bit in under a second—and when a deferred quiet-hour message wakes up at eight a.m., it re-runs the consent check before entering the dispatch queue."],
 cap="Atomic dedup and consent check in Redis, with re-check after quiet-hour deferral")

say_slide([
 "<b>One central policy gate</b>: callers never talk straight to a delivery queue",
 "<b>One atomic Lua script on <code>{user_id}</code></b>: 72h dedup, consent, local quiet hours, 24h cap",
 "<b>Defer, don't drop</b>: quiet-hour traffic waits in 15-minute wake buckets and re-checks consent at 08:00"], [
 "[+]", "V: If asked, I'd say: no product team enqueues directly to a dispatcher; every intent passes through a central policy gate.",
 "[+]", "V: Because all Redis keys for a user share the user-ID hash tag, one atomic Lua script enforces seventy-two-hour deduplication, channel consent, local quiet hours, and the rolling daily cap in under a millisecond.",
 "[+]", "V: Non-critical messages during quiet hours wait in fifteen-minute wake buckets and re-verify consent at eight a.m., while STOP webhooks write straight through to Redis in under a second.",
 "[pause: 1.0]",
 "N: That fix creates the next question: every approved message now enters the queue. What happens when marketing drops four hundred million approved messages into it at once?"])

# ───────── Challenge 2 · 400 M marketing blast vs a password reset ─────────
challenge(2, T, "400 M marketing blast vs a password reset", "A marketing campaign to 400 million users is queued. Ten seconds later, a user requests a password reset. What happens to that password reset?",
          ["N: Challenge two is the probe that separates strong from average: head-of-line blocking between bulk and critical traffic."])

S(trace("Challenge 2 of 6 · the trace", "One FIFO queue puts 400 million promos ahead of a 10-minute reset code", [
  ("09:00:00", "Marketing launches <code>spring_sale</code>: 400 M messages enter the Kafka queue"),
  ("09:00:10", "User <code>u-99</code> clicks 'Forgot password': reset code <code>839201</code> (expires in 10 min) enters at offset 400,000,001"),
  ("09:00 → 10:02", "Dispatchers drain at peak 110,000/s: 400 M ÷ 110,000/s = " + B("3,636 seconds (60.6 minutes)")),
  ("10:00:46", B("Password reset arrives 1 hour later; the code expired 50 minutes ago"))],
  hedge=("The trap", "Putting a priority integer inside a single Kafka topic does nothing—consumers read partitions sequentially.")), [
 "C: Let's trace the arithmetic.", P,
 "C: At nine a.m., marketing launches spring_sale, queuing four hundred million messages.", P,
 "C: Ten seconds later, user u-99 clicks Forgot Password. Their ten-minute reset code lands at offset four hundred million and one.", P,
 "C: Even draining at our full hundred-and-ten-thousand-a-second bulk capacity, four hundred million divided by a hundred and ten thousand is three thousand six hundred and thirty-six seconds—one full hour.", P,
 "C: The password reset arrives fifty minutes after its code expired.", P,
 "C: And notice: adding a priority column to a single Kafka topic doesn't fix this, because Kafka partitions are read sequentially from the head."])

zoom("Challenge 2 of 6 · the break", "One shared queue starves critical traffic behind bulk fan-out", "lane-break", strip(("case", "Naive answer", "“Add a priority field to the message payload and sort in the worker.”"),
                  ("case", "Break", "A worker can only sort what is already in its memory buffer; 399.9 million messages in Kafka still sit ahead of the password reset.")), [
 "C: Inside the policy gate, look at the template renderer and the lane router.", P,
 "C: The lane router is marked.", P,
 "C: The naive answer is to add a priority field to the JSON payload.", P,
 f"C: That fails because a consumer only sees the few hundred messages in its prefetch buffer while four hundred million records sit ahead of the reset code on disk, breaking {ps('L1')}."], q=True, red=True, cap="C4 component zoom: the lane router writing to a single queue")

mech_slide(2, 5, "Physically isolated priority lanes and worker pools", pid("L1"),
           "Split the bus into physically separate topics (notif.critical, notif.high, notif.bulk) with dedicated dispatcher pools, and lock priority class to the registered template ID.",
           "A 400 M campaign delaying a 2FA code or password reset; a bulk backlog consuming critical worker threads.",
           "Three topic families and consumer fleets to operate; reserved critical capacity that sits partly idle off-peak.", [
 "C: The mechanism.", P, f"C: It protects {ps('L1')}.", P,
 "C: Split the message bus into physically separate Kafka topics—critical, high, and bulk—each with its own dedicated dispatcher consumer group, and bind the priority class to the registered template ID rather than caller input.", P,
 "C: It rules out any marketing campaign delaying a password reset or two-factor code, and stops bulk traffic from stealing critical worker threads.", P,
 "C: It costs three topic families to run and a reserved critical worker fleet sized for seven thousand messages a second."], part="Mechanism")

zoom("Challenge 2 of 6 · the fix, one level down", "Three physical Kafka lanes, priority locked to the template", "lane-fix", strip(("fixb", "Mechanism", "<code>notif.critical</code> (2FA, password reset, fraud: p99 ≤ 3 s, dedicated pool); <code>notif.high</code> (DMs, order updates: &lt; 30 s); <code>notif.bulk</code> (campaigns: rate-paced expander). Priority is read from <code>template.priority_class</code>."),
                  ("whyb", "Covers, and does not", "Complete bulk isolation: 400 M jobs in <code>notif.bulk</code> add 0 ms to <code>notif.critical</code>. Does not stop a tenant from flooding a critical template unless we quota each tenant.")) + rejl(*ST.rej(2)), [
 "C: On the policy gate zoom, two components enforce this.", P,
 "C: The template renderer,", P, "C: and the lane router.", P,
 "C: One level down: we run three physically separate Kafka topics. Critical is for two-factor codes, password resets, and security alerts, with a dedicated worker pool sized for seven thousand a second. High is for direct messages and order updates, which can borrow idle bulk workers. Bulk is for campaigns, fed by a rate-paced campaign expander so four hundred million rows aren't even dumped into Kafka all at the same second. And priority is locked to the approved template row in PostgreSQL.", P,
 "C: That guarantees zero head-of-line blocking between a four-hundred-million-user campaign and a password reset.", P,
 "C: Rejected: one FIFO Kafka topic with a priority integer in the payload. Sequential partition reads still block behind the four hundred million bulk records."], cap="C4 component zoom: template-locked priority and three isolated lanes")

S(tech(**ST.tech("bus")), ST.say("bus"))

push("One buggy service enters a loop and submits 50,000 notifications a second using a critical transactional template. How do you stop one tenant from starving the other nineteen?")
S(plain("Challenge 2 of 6 · one level deeper", "Per-tenant token buckets and fair-share partitioning on the critical lane", cards(
  ("grn", "Template-locked priority", "Callers cannot pass <code>priority=critical</code>; only security-reviewed templates carry the critical class."),
  ("amb", "Per-tenant token bucket", "Each of the 20 tenants has a Redis token bucket per priority class (e.g. Orders = 1,500/s critical); excess gets <code>429 Retry-After</code> at intake."),
  ("red", "Quarantine lane on runaway", "A tenant that trips its critical quota for > 10 s is shunted to a quarantine topic and pages that tenant's on-call, leaving the other 19 tenants at 100 %."), cols=3)), [
 P, "C: Three defenses stop a runaway tenant on the critical lane. First, priority is locked to security-reviewed templates, so a marketing service cannot even reference a critical template ID.", P,
 "C: Second, each of our twenty tenants has a contracted token bucket in Redis per priority class—for example, fifteen hundred critical sends a second for Orders. Anything above their burst limit is rejected at the API with four-twenty-nine Retry-After or overflowed into a tenant quarantine topic.", P,
 "C: Third, tripping the critical quota pages the owning tenant team while the other nineteen tenants continue on the critical lane with zero queuing delay."])

say_slide([
 "<b>Three physical Kafka lanes</b>: <code>notif.critical</code>, <code>notif.high</code>, and <code>notif.bulk</code>",
 "<b>Dedicated critical dispatchers</b>: a 400 M bulk backlog adds 0 ms to a password reset",
 "<b>Priority locked to the template ID</b> + per-tenant token buckets at intake"], [
 "[+]", "V: If asked, I'd say: we separate critical, high, and bulk notifications into physically distinct Kafka topics with isolated dispatcher worker pools, so a four-hundred-million-user marketing blast adds zero milliseconds to a password reset.",
 "[+]", "V: Priority is bound to the registered template ID rather than chosen by the caller,",
 "[+]", "V: and each of the twenty product teams has a per-priority token bucket at intake so a runaway loop in one service cannot starve the other nineteen.",
 "[pause: 1.0]",
 "N: That fix creates the next question: the bulk lane is now safely draining four hundred million campaign messages. What if the campaign itself has a bad typo?"])

# ───────── Challenge 3 · the campaign has a typo and 80 M have gone out ─────────
challenge(3, T, "The campaign has a typo and 80 M have gone out", "That 400-million-user campaign has an embarrassing typo in the title, and 80 million have already gone out when the PM hits cancel. What can you actually do, and how fast does it stop?",
          ["N: Challenge three tests the kill switch—and whether the candidate states its real-world limits honestly."])

S(trace("Challenge 3 of 6 · the trace", "Cancelling a DB row leaves 40 million messages draining", [
  ("09:00:00", "Campaign <code>c-55</code> (400 M users) expands into <code>notif.bulk</code>"),
  ("09:12:08", "80.1 M sent; PM clicks Cancel; 40 M more sit in Kafka partitions"),
  ("09:12:09", "Naive cancel sets <code>state='cancelled'</code> in Postgres → stops expander only"),
  ("09:12 → 09:18", B("Dispatchers keep draining the 40 M queued jobs for 6 more minutes"))],
  hedge=("Target", "Zero new sends within 5 s of Cancel, plus exact sent vs halted counts.")), [
 "C: Trace twelve minutes into a four-hundred-million-user campaign.", P,
 "C: Campaign c-55 is expanding into bulk partitions.", P,
 "C: At eighty million sent, the PM spots a typo and clicks Cancel while forty million more sit in Kafka.", P,
 "C: Updating PostgreSQL stops the expander,", P,
 "C: but dispatchers keep draining those forty million queued jobs for six more minutes.", P,
 "C: We need zero external sends within five seconds of Cancel."])

zoom("Challenge 3 of 6 · the break", "Messages already in Kafka bypass a control-plane database update", "kill-break", strip(("case", "Naive answer", "“Stop the campaign generator job and delete the queued messages from Kafka.”"),
                  ("case", "Break", "Kafka logs are immutable append-only segments: you cannot delete by campaign_id from the middle of 512 partitions.")), [
 "C: Look at the lane router at the tail of the policy gate.", P,
 "C: Once the lane router writes a batch of campaign messages into Kafka's five hundred and twelve bulk partitions, those logs are append-only.", P,
 "C: You cannot run a DELETE WHERE campaign_id equals c-55 against Kafka.", P,
 f"C: Without a check downstream of the queue, {ps('S3')} fails for tens of millions of queued messages."], q=True, red=True, cap="C4 component zoom: once routed into Kafka, messages cannot be deleted from the log")

mech_slide(3, 5, "Two-stage kill switch + pre-send dispatcher barrier", pid("S3"),
           "Set campaign=halted in Postgres, broadcast halt:{id} via Redis pub/sub to every worker's RAM (< 1 s), stop the chunked expander, and drop queued jobs right before the socket.",
           "Millions of queued Kafka records draining after cancel.",
           "1-ns in-memory map check per send; fast-draining halted jobs in the ledger.", [
 "C: Mechanism three: a two-stage kill switch.", P, f"C: It protects {ps('S3')}.", P,
 "C: Halt the chunked expander, broadcast the halted ID via Redis pub/sub into every dispatcher's RAM in under a second, and check that set right before the provider socket.", P,
 "C: It rules out queued Kafka records continuing to fire after cancel.", P,
 "C: It costs one nanosecond map lookup per send."], part="Mechanism")

stage("Mechanism 3 · at protocol level", "Cancel broadcast in under a second, enforced right before the provider call", "seq-killswitch", [
 "C: Here is the kill switch at protocol level.", P,
 "C: The PM calls POST campaigns c-55 cancel after eighty million have gone out.", P,
 "C: The API updates campaign c-55 to halted in PostgreSQL,", P,
 "C: adds c-55 to the Redis halted set, and publishes halt c-55 on Redis pub/sub.", P,
 "C: The API returns two hundred immediately.", P,
 "C: Every dispatcher worker receives the pub/sub push in under one second—with a two-second poll fallback in case a pub/sub message drops—and inserts c-55 into its local in-process halt set.", P,
 "C: As the remaining queued jobs for c-55 drain off Kafka,", P,
 "C: the dispatcher's pre-send guard sees c-55 in its local halt set and drops the send before opening a provider socket.", P,
 "C: It batch-writes state equals halted to the ledger and increments the campaign's halted counter.", P,
 "C: Zero messages reach APNs, FCM, SES, or Twilio after second one."],
 cap="Two-stage campaign kill switch: Redis pub/sub broadcast + pre-send guard at the dispatcher")

zoom("Challenge 3 of 6 · the fix, one level down", "Chunked expansion + in-process pre-send cancel barrier", "kill-fix", strip(("fixb", "Mechanism", "Expander reads 10k-user chunks, checking <code>campaigns:halted</code>. Dispatchers keep a local <code>halted</code> map via Redis pub/sub (1 s) + 2 s poll; halted jobs skip provider and mark <code>halted</code>."),
                  ("whyb", "Covers, and does not", "Halts 320 M remaining jobs in 1–2 s (≤ 5 s target). Cannot recall delivered SMS or email.")) + rejl(*ST.rej(3)), [
 "C: On the zoom, the lane and kill router works with the dispatcher's pre-send guard.", P,
 "C: The lane and kill router is marked.", P,
 "C: Rather than dumping four hundred million jobs at once, the expander checkpoints ten-thousand-user chunks, while every dispatcher checks its local halted map right before the socket.", P,
 "C: That stops all three hundred and twenty million remaining notifications in one to two seconds.", P,
 "C: Rejected: scanning and deleting pending messages out of Kafka partitions."], cap="C4 component zoom: chunked expansion and pre-send cancel barrier")

S(plain("Challenge 3 of 6 · the pre-send guard in code", "Ten lines in the dispatcher worker guarantee a halted campaign never fires",
  pseudo('# local_halted synced via Redis pub/sub + 2 s poll\ndef dispatch(msg):\n  cid = msg.campaign_id\n  if cid in local_halted:\n    ledger.mark_halted(msg.user_id, msg.notif_id)\n    return HALTS_DROPPED\n  if not redis.sismember("campaigns:halted", cid):\n    return adapter.send(msg)\n  local_halted.add(cid)\n  ledger.mark_halted(msg.user_id, msg.notif_id)',
         hl=(4, 5, 7))), [
 "C: Here is the pre-send guard in pseudocode, ten lines.",
 "C: Line three checks the worker's in-process local_halted set in nanoseconds. If the campaign ID is present, line four marks the ledger row halted and returns without touching the network.",
 "C: Even if a worker missed the pub/sub packet during a brief reconnect, its two-second background refresh—or a Redis membership check per batch on line seven—catches the halt within our five-second bound."])

push("The PM asks: what about the 80 million that already went out? Can you recall or fix any of them?")
S(plain("Challenge 3 of 6 · one level deeper", "Be honest by channel: you cannot recall SMS or email, but you can retract in-app and overwrite push", table(["Channel", "Can we recall after send?", "What we actually do for the 80 M already sent"], [
  ["<b>In-app inbox</b>", "<b>Yes (100 %)</b>", "We own the Cassandra store: mark <code>campaign c-55</code> retracted or update its rendered text so every subsequent inbox read sees the fix"],
  ["<b>Mobile push (APNs / FCM)</b>", "<b>Overwrite if unread</b>", "Send a silent replacement push with the same <code>apns-collapse-id</code> / FCM <code>collapse_key = c-55</code> to overwrite the lock-screen banner in place"],
  ["<b>Email (SES / SendGrid)</b>", "<b>No (once SMTP 250)</b>", "Cannot recall delivered email; never send an 'oops' blast to 80 M unless the typo is legally or financially harmful"],
  ["<b>SMS (Twilio / Sinch)</b>", "<b>No (once at carrier)</b>", "Cannot recall delivered SMS; only cancel future-scheduled batches still sitting in a provider hold queue"]], "bt xs mx")), [
 "C: Here is the exact answer I give the PM, broken down by channel—because honesty here is a major Staff signal.", P,
 "C: First, for the in-app inbox: yes, one hundred percent. We own that database, so we mark campaign c-55 retracted—or update its template text—and every user who opens the app from this second on sees the clean state.", P,
 "C: Second, for mobile push: we cannot un-buzz a pocket, but both APNs and FCM support collapse identifiers. Because every campaign push carries apns-collapse-id or FCM collapse_key set to the notification or campaign key, we can push an updated banner with the same collapse ID, which silently replaces the typo on the lock screen of every phone where the user hasn't swiped it away yet.", P,
 "C: Third, for email: once the receiving mail server returns SMTP two-fifty OK, it cannot be recalled. Unless the typo is legally or financially dangerous, do not send a second 'oops' email to eighty million people—that doubles the annoyance.", P,
 "C: Fourth, for SMS: once handed to the carrier, it cannot be recalled. State that limit plainly upfront."])

say_slide([
 "<b>Two-stage kill switch</b>: halt the chunked expander + broadcast <code>halt:{campaign_id}</code> via Redis pub/sub in &lt; 1 s",
 "<b>Pre-send barrier at the dispatcher</b>: drops queued Kafka and quiet-hour jobs before the provider socket",
 "<b>Honest recall boundary</b>: retract in-app, overwrite unread push via <code>collapse-id</code>, never promise email/SMS recall"], [
 "[+]", "V: If asked, I'd say: cancelling a campaign halts the chunked expander and broadcasts the campaign ID over Redis pub/sub into every dispatcher worker's memory within a second.",
 "[+]", "V: Every dispatcher checks that in-memory halt set right before the provider socket, so the remaining three hundred and twenty million queued messages drain into the halted ledger state without a single external send.",
 "[+]", "V: For the eighty million already sent, I state the channel boundary honestly: we retract in-app rows immediately, overwrite unread lock-screen push banners using APNs and FCM collapse IDs, and state plainly that delivered emails and SMS messages cannot be recalled.",
 "[pause: 1.0]",
 "N: That fix creates the next question: when a message is cleared to send, what happens when the external push provider times out and we try to fall back to email or SMS?"])

# ───────── Challenge 4 · push times out, fallback duplicates & burns SMS ─────────
challenge(4, T, "Push fails, you fall back, and the push actually arrived", "Push times out, so your worker falls back to email or SMS. Then it turns out the push actually arrived, and the user gets both. How do you handle provider failures and fallback without duplicating or blowing up the SMS bill?",
          ["N: Challenge four goes inside the channel dispatchers: ambiguous timeouts, duplicate fallback, and the twelve-million-dollar SMS cliff."])

S(trace("Challenge 4 of 6 · the trace", "An ambiguous push timeout triggers duplicates and a $500k spike", [
  ("14:00:00.0", "Dispatcher sends push <code>n-901</code> to FCM; socket times out at 1,000 ms"),
  ("14:00:01.0", "Naive worker treats timeout as failure and fires fallback SMS ($0.02)"),
  ("14:00:02.4", "FCM delivers the push anyway → " + B("phone gets both push and SMS")),
  ("14:00 → 14:30", "30-min push brownout on 25 M alerts → " + B("$500,000 SMS burned in 30 min"))],
  hedge=("Why it happens", "An HTTP timeout is ambiguous, and $0.02 SMS is never a free fallback target.")), [
 "C: Trace the failure.", P,
 "C: At two p.m., push n-901 to FCM times out at one second.", P,
 "C: A naive worker immediately fires fallback SMS.", P,
 "C: Two seconds later, FCM delivers the packet it had already received—so the user gets both.", P,
 "C: Worse, a thirty-minute push brownout across twenty-five million alerts burns five hundred thousand dollars in SMS.", P,
 "C: An HTTP timeout is not a negative ack, and two-cent SMS is not free."])

stage("C4 level 3 · the channel dispatchers", "Inside the channel dispatchers: six components", "comp-disp", [
 "C: Let's open the channel dispatchers container at C4 level three before marking the break.", P,
 "C: On the top row, the pre-send guard consumes from the priority queues and checks the Redis kill flag and lease, then hands off to the provider pacer—which enforces per-vendor token buckets and circuit breakers—and the channel adapters for push, email, SMS, and in-app.", P,
 "C: The adapters talk to external providers and record every attempt through the ledger writer into Cassandra.", P,
 "C: On the left of row two, the fallback engine handles timeouts and step-up rules, while the token and bounce hygiene component processes delivery receipts and bounces arriving from the webhook receiver."],
 cap="C4 component view: inside the channel dispatchers")

zoom("Challenge 4 of 6 · the break", "Immediate fallback on an ambiguous timeout violates no-duplicate-send", "fb-break", strip(("case", "Naive answer", "“Wrap the push call in a try/catch; on timeout or 5xx, call the email or SMS adapter.”"),
                  ("case", "Break", "A timeout is ambiguous—the provider often delivers it seconds later. Immediate fallback sends a duplicate across channels.")), [
 "C: On the dispatcher component view, look at the channel adapters and the fallback engine.", P,
 "C: The channel adapters are marked,", P,
 "C: and so is the fallback engine.", P,
 "C: The naive answer wraps the push call in a try-catch and calls the next channel on any error or timeout.", P,
 f"C: Because a network timeout after sending the request bytes is ambiguous, immediate fallback violates {ps('S1')} and turns any push hiccup into a duplicate storm."], q=True, red=True, cap="C4 component zoom: channel adapters and fallback engine")

mech_slide(4, 5, "Receipt-gated CAS fallback + vendor circuit breakers", pid("S1") + " and " + pid("L2"),
           "Permanent 410 → fall back immediately. Ambiguous timeout/5xx → retry with jitter + collapse key, wait T_wait (15 s) for webhook receipt, and run Redis CAS before stepping up.",
           "Cross-channel duplicate notifications and retry storms on a brown vendor.",
           "Webhook receipt receiver, 15–30 s fallback hold on timeouts, and secondary vendors.", [
 "C: Mechanism four: receipt-gated CAS fallback plus circuit breakers.", P, f"C: It protects {ps('S1')} and {ps('L2')}.", P,
 "C: Permanent four-ten errors fall back immediately. Ambiguous timeouts retry with jitter and the same collapse ID, wait fifteen seconds for a late delivery receipt, and require an atomic Redis compare-and-swap before stepping up.", P,
 "C: It rules out cross-channel duplicates and retry storms.", P,
 "C: It costs a webhook receiver, a fifteen-second hold on timeouts, and secondary vendor contracts."], part="Mechanism")

stage("Challenge 4 of 6 · the C4 delta", "A webhook receiver closes the delivery feedback loop", "v3", [
 "C: That brings us to version three on our master container view.", P,
 "C: We add the webhook receiver container: external providers call it with delivery receipts, bounces, and opt-outs, which it writes to the state cache and dispatchers so the fallback engine knows whether an ambiguous push actually arrived."],
 vtag="V3", cap="V3: adding the webhook receiver to close the delivery loop")

stage("Mechanism 4 · at protocol level", "A late delivery receipt blocks the fallback via compare-and-swap", "seq-fallback", [
 "C: Watch how the compare-and-swap prevents the duplicate at protocol level.", P,
 "C: The dispatcher sends push n-901 to APNs with collapse-id n-901.", P,
 "C: The socket times out at one second—we don't know if APNs accepted it.", P,
 "C: Instead of firing an email immediately, the fallback engine schedules a fifteen-second receipt timer in Redis.", P,
 "C: At second four, the phone wakes up and the delivery ack reaches our webhook receiver.", P,
 "C: The webhook receiver sets notif n-901 status to delivered in Redis.", P,
 "C: At second fifteen, the fallback timer fires.", P,
 "C: The fallback engine runs an atomic compare-and-swap in Redis: set channel to email only if status is not delivered.", P,
 "C: Redis rejects the swap because status is already delivered.", P,
 "C: The fallback is aborted—zero duplicate email or SMS—", P,
 "C: and the ledger row closes cleanly as delivered via push."],
 cap="Receipt-gated fallback: atomic CAS aborts the fallback when a late push ack arrives")

zoom("Challenge 4 of 6 · the fix, one level down", "Provider circuit breakers and CAS receipt fallback", "fb-fix", strip(("fixb", "Mechanism", "<code>410</code> → revoke &amp; fall back now. Timeout/<code>5xx</code> → retry + collapse key; &gt; 20 % errors trips breaker (SES → SendGrid, Twilio → Sinch); cross-channel fallback waits <code>T_wait</code> via Redis CAS."),
                  ("whyb", "Covers, and does not", "Prevents duplicates on slow push and survives single-vendor outages. Still needs an SMS cost gate.")) + rejl(*ST.rej(4)), [
 "C: On the dispatcher zoom, three components work together.", P,
 "C: The pre-send guard,", P, "C: the provider pacer,", P, "C: and the fallback engine.", P,
 "C: If Twilio or SES crosses twenty percent errors, the circuit breaker shifts traffic to Sinch or SendGrid, while cross-channel fallback waits out T_wait and claims a Redis CAS.", P,
 "C: That covers slow push acks and single-vendor brownouts.", P,
 "C: Rejected: falling back to email or SMS the instant a push HTTP call times out."], cap="C4 component zoom: pre-send guard, provider pacer, and receipt-gated fallback engine")

S(tech(**ST.tech("disp")), ST.say("disp"))

push("What if push is down for an entire country and 25 million messages try to fall back to SMS at two cents each? How do you keep fallback from burning $500,000 in thirty minutes?")
S(dia("Challenge 4 of 6 · one level deeper", "SMS is 2 % of volume and 97 % of the bill: gate SMS fallback by priority and budget", "cost",
      chip=chips("2 % SMS = $12 M/mo", "no bulk → SMS fallback"), cap="Monthly notification bill by channel, and why SMS fallback is banned for non-critical traffic"), [
 "C: Look at the cost chart from our estimates. At baseline, push and in-app cost zero, email is three hundred and ninety thousand dollars a month, and just two percent SMS volume costs twelve million dollars a month.",
 "C: Look at the fifth pair of bars on the right: if a push outage triggers naive fallback to SMS across all lanes, the monthly bill jumps from twelve point four million to nearly twenty-seven million dollars. So we enforce two hard rules in the fallback engine: first, bulk and high-priority notifications may only fall back to in-app or email—never to SMS; only critical templates explicitly flagged allow_sms_fallback, like two-factor codes or fraud alerts, can step up to SMS. Second, every tenant has a daily SMS dollar circuit breaker in Redis that halts non-essential SMS before it can overspend."])

say_slide([
 "<b>Separate permanent 410s from ambiguous timeouts</b>: fall back at once on <code>410</code>; wait for receipt timer on timeout",
 "<b>Atomic Redis CAS before fallback</b>: if a late push receipt arrived, abort the fallback send",
 "<b>Protect the $12 M/month SMS line</b>: dual-vendor circuit breakers + SMS fallback allowed only for <code>critical</code>"], [
 "[+]", "V: If asked, I'd say: we never fall back to a second channel immediately on an HTTP timeout, because a timeout is ambiguous and the push often arrives a few seconds later.",
 "[+]", "V: Instead, deterministic four-ten errors fall back at once, while timeouts wait a short receipt window and must win an atomic compare-and-swap in Redis against late delivery receipts from our webhook receiver.",
 "[+]", "V: And because two percent SMS volume is ninety-seven percent of our twelve-point-four-million-dollar monthly bill, only critical security templates are allowed to fall back to SMS, guarded by per-tenant daily dollar circuit breakers.",
 "[pause: 1.0]",
 "N: That fix creates the next question: the webhook receiver is now feeding us four-ten token errors, email bounces, and device changes. How do we keep stale tokens, bounce cliffs, and shared phones from breaking delivery and privacy?"])

# ───────── Challenge 5 · stale tokens, 6 % bounce rate, and shared devices ─────────
challenge(5, T, "Dead tokens, a 6 % bounce rate, and a shared phone", "Over six months, 30 % of device tokens go dead, one team's campaign hits a 6 % email bounce rate and gets your domain threatened with a block, and a user who logged out on a shared phone still sees the previous user's push banner. How do you fix channel hygiene?",
          ["N: Challenge five is about long-term channel health and privacy: dead tokens, sender reputation across twenty teams, and shared-device leaks."])

S(trace("Challenge 5 of 6 · the trace", "Three ways fire-and-forget delivery rots a platform", [
  ("Month 6", "150 M stale tokens in DB → " + B("30 % of push capacity wasted on 410s")),
  ("Tue 11:00", "Growth emails stale list on <code>mail.app.com</code> → " + B("6.2 % bounce rate")),
  ("Tue 11:45", "Provider throttles domain → " + B("password reset emails land in spam")),
  ("Any day", "Alice logs out on family iPad; Bob logs in → " + B("Alice's DM pops up on Bob's screen"))],
  hedge=("The lesson", "Tokens, sender reputation, and device ownership mutate constantly outside our send path.")), [
 "C: Three operational decays hit every notification platform.", P,
 "C: Within six months, a hundred and fifty million dead tokens waste thirty percent of push capacity on four-ten responses.", P,
 "C: One bad marketing list hits a six point two percent bounce rate on a shared domain,", P,
 "C: causing providers to throttle password reset emails too.", P,
 "C: And when Alice logs out on a shared iPad and Bob logs in, Alice's DM preview pops up on Bob's screen.", P,
 "C: Channel state mutates outside our send path, so we must close the loop."])

zoom("Challenge 5 of 6 · the break", "No feedback loop from provider errors and auth events back to user profiles", "rep-break", strip(("case", "Naive answer", "“Store a list of tokens per user and send to all of them; share one SES account across all teams.”"),
                  ("case", "Break", "Dead tokens accumulate forever, one team's bounces poison password resets, and a device token stays bound to a logged-out user.")), [
 "C: Inside the channel dispatchers, look at the token and bounce hygiene component.", P,
 "C: It is marked.", P,
 "C: The naive design treats device tokens as an append-only list on the user row and sends all email from one domain and IP pool.", P,
 f"C: Without closed-loop hygiene, dead tokens pile up, one noisy campaign ruins critical email deliverability, and a logged-out device leaks private alerts, breaking {ps('S2')} and {ps('L1')}."], q=True, red=True, cap="C4 component zoom: token and bounce hygiene")

mech_slide(5, 5, "Closed-loop hygiene, IP isolation, and atomic rebind", pid("S2") + " and " + pid("L1"),
           "Revoke tokens on 410, globally suppress hard bounces, isolate critical vs bulk email onto separate subdomains and IP pools, and atomically rebind device_id on login/logout.",
           "30 % dead-token waste, marketing bounces blocking resets, and shared-device push leaks.",
           "Webhook ingestion, dedicated IP pools per class, and an auth logout hook.", [
 "C: Mechanism five: closed-loop hygiene, IP isolation, and atomic device rebind.", P, f"C: It protects {ps('S2')} and {ps('L1')}.", P,
 "C: Revoke tokens on four-ten, globally suppress hard bounces, separate critical and bulk email onto distinct subdomains and IP pools, and map each device token to at most one active user.", P,
 "C: It rules out dead-token waste, domain poisoning, and shared-device leaks.", P,
 "C: It costs webhook ingestion, dedicated IP warming, and a logout unbind hook."], part="Mechanism")

zoom("Challenge 5 of 6 · the fix, one level down", "Bounce suppression, isolated domains, and single-owner tokens", "rep-fix", strip(("fixb", "Mechanism", "<code>410</code> → delete token. Hard bounce → global <code>suppressed=true</code> + auto-halt campaign at &gt; 3 % bounce. Separate <code>auth.mail.app.com</code> from <code>news.mail.app.com</code>."),
                  ("whyb", "Covers, and does not", "Keeps dead tokens &lt; 1 % and protects 2FA/reset deliverability across all 20 teams.")) + rejl(*ST.rej(5)), [
 "C: On the dispatcher zoom, two components carry this fix.", P,
 "C: Token and bounce hygiene,", P, "C: and the ledger writer.", P,
 "C: Four-ten revokes the token immediately, hard bounces suppress the address globally, any campaign crossing three percent bounces auto-halts before the five percent cliff, and critical auth email runs on its own subdomain and IP pool.", P,
 "C: That keeps dead tokens under one percent and protects password resets.", P,
 "C: Rejected: sharing one email domain and IP pool across marketing and password resets."], cap="C4 component zoom: automated token revocation, bounce circuit breaker, and isolated IP pools")

S(tech(**ST.tech("hook")), ST.say("hook"))

push("Walk me through the shared iPad case one level deeper: what if Alice's phone goes offline in airplane mode before her logout call reaches your server?")
S(plain("Challenge 5 of 6 · one level deeper", "Defense in depth on shared devices: atomic token rebind plus ID-only wake payloads", cards(
  ("grn", "1 · Single active owner in DB", "Key the token table by <code>device_installation_id</code>: Bob's login executes an atomic rebind (unbind Alice → bind Bob) even if Alice's logout was lost."),
  ("grn", "2 · ID-only push wake payload", "For sensitive notifications, the APNs/FCM payload carries only <code>notif_id</code>, never private text; the app's Notification Service Extension fetches the text with the current user's auth token."),
  ("amb", "3 · Local OS tray wipe on logout", "The mobile SDK clears all delivered notifications from the OS notification centre the instant logout is tapped locally."), cols=3)), [
 P, "C: We use three layers of defense for shared devices so even an offline logout cannot leak private text. First, in our database, a device_installation_id can belong to at most one active user_id at a time: the moment Bob logs in on that iPad, his login atomically unbinds Alice from that token and binds Bob, even if Alice's earlier logout call was lost.", P,
 "C: Second, for any private or sensitive notification, the raw APNs or FCM push payload never contains the cleartext message body—it carries only the notification ID. When the push wakes the app's background Notification Service Extension, the extension fetches the body over HTTPS using the device's currently active session token. If Alice is no longer logged in, the extension drops the banner silently.", P,
 "C: Third, when a user taps logout, the local mobile SDK immediately clears our app's existing banners from the iOS or Android notification tray."])

say_slide([
 "<b>Closed-loop webhook hygiene</b>: <code>410</code> revokes the token; a hard bounce globally suppresses the address",
 "<b>Reputation bulkhead</b>: separate subdomains and dedicated IP pools for <code>critical</code> vs <code>bulk</code>, plus a 3 % bounce kill switch",
 "<b>Shared-device privacy</b>: atomic token rebind on login + ID-only push wake payload verified by the app extension"], [
 "[+]", "V: If asked, I'd say: we close the feedback loop through our webhook receiver—revoking device tokens on four-ten responses, globally suppressing hard-bounced addresses across all twenty teams, and auto-halting any campaign whose bounce rate crosses three percent.",
 "[+]", "V: We isolate critical transactional email on its own subdomain and dedicated IP pool so a marketing campaign can never poison password reset deliverability.",
 "[+]", "V: And to prevent shared-device leaks, each device token maps to at most one active user ID with atomic rebind on login, and sensitive pushes carry only an ID that the app extension resolves with the active session token.",
 "[pause: 1.0]",
 "N: That fix creates the final question: every component is in place. How would you know when notifications stop arriving on real phones while every server and queue looks healthy?"])

# ───────── Challenge 6 · green queues, silent phones in Germany ─────────
challenge(6, T, "Green queues, silent phones: how do you know it is broken?", "Every Kafka queue has zero lag, every provider returns HTTP 200, and your dashboards are green—yet password reset SMS messages in Germany haven't arrived on a single phone for forty minutes. What happened, and how would you know first?",
          ["N: Challenge six is observability—and at the manager bar, how you govern twenty tenant teams without burning out platform on-call."])

S(trace("Challenge 6 of 6 · the trace", "HTTP 201 from an aggregator only means 'queued'", [
  ("16:00", "German carrier route at Vendor A (Twilio) stalls on prefix <code>+49</code>"),
  ("16:00 → 16:40", "SMS adapter gets <code>HTTP 201</code> in 45 ms on 100 % of calls; lag = 0"),
  ("16:00 → 16:40", B("Async carrier delivery receipts (DLR) for +49 drop from 98 % to 4 %")),
  ("16:40", B("German users cannot log in while every infra dashboard stays green"))],
  hedge=("The blind spot", "Provider HTTP 2xx measures our hop to the vendor, not delivery to the phone.")), [
 "C: Trace why every server dashboard stayed green while German users couldn't log in.", P,
 "C: At four p.m., a German carrier route inside Twilio stalls on prefix plus-forty-nine.", P,
 "C: Our SMS adapters keep getting HTTP two-oh-one in forty-five milliseconds with zero queue lag.", P,
 "C: What dropped was asynchronous carrier delivery receipts for plus-forty-nine—falling from ninety-eight percent to four percent.", P,
 "C: German users cannot log in while every server dashboard stays green.", P,
 "C: Provider HTTP two hundreds only prove the vendor queued your request."])

stage("Challenge 6 of 6 · the C4 delta", "A canary prober audits carrier receipt rates and synthetic loopbacks", "v4", [
 "C: That brings us to version four, our final container view.", P,
 "C: We add the canary prober: it fires synthetic notifications every minute through the API to real loopback endpoints across channels and regions, and it computes rolling receipt-completion SLIs per channel, vendor, and country prefix from the ledger."],
 vtag="V4", cap="V4: the canary prober measures end-to-end delivery receipts and synthetic loopbacks")

S(plain("Challenge 6 of 6 · the fix, one level down", "Receipt SLIs by prefix, synthetic canaries, and conservation", cards(
  ("grn", "Receipt SLI per prefix", "Track <code>receipts / accepted</code> over 2 min by (channel, vendor, prefix). When <code>+49</code> drops &lt; 80 %, fail over Twilio → Sinch."),
  ("grn", "Synthetic canaries", "Every 60 s, send critical canaries to virtual SIMs, test devices, and seed inboxes; page if arrival &gt; 3 s."),
  ("grn", "Intent conservation", "Every minute: <code>accepted == delivered + suppressed + deferred + halted + failed + in_flight</code>."), cols=3) +
  strip(("whyb", "User support audit", "<code>GET /v1/audit/{user_id}</code> shows every intent, the policy rule applied, or the carrier receipt timestamp."), cols="one")), [
 "C: Three signals catch a silent blackhole within two minutes.", P,
 "C: First, two-minute receipt completion sliced by channel, vendor, and country prefix: when plus-forty-nine drops below eighty percent on Twilio, the breaker shifts German SMS to Sinch automatically.", P,
 "C: Second, synthetic loopback canaries every sixty seconds to virtual SIMs, headless devices, and seed inboxes.", P,
 "C: Third, per-minute intent conservation across all six states.", P,
 "C: And one user audit endpoint explains every suppressed, deferred, or delivered message."])

S(plain("Challenge 6 of 6 · reading the signals", "Symptoms in pairs: what each combination diagnoses", table(["Symptom", "Paired with", "Diagnosis and automatic action"], [
  ["Provider HTTP 2xx at 100 %", "Receipt rate &lt; 80 % on one country prefix", "downstream carrier blackhole → shift that prefix to backup SMS vendor"],
  ["Push delivered receipts normal", "In-app open / extension render rate drops", "bad payload key in one app version → roll back template or app schema"],
  ["<code>notif.bulk</code> lag growing for 20 min", "<code>notif.critical</code> p99 steady at 1.4 s", "healthy priority isolation during a big campaign → do not page"],
  ["Suppressed count spikes 10×", "One tenant's <code>Idempotency-Key</code> hit rate 90 %", "caller retry loop storm → dedup gate is working; notify the tenant team"],
  ["Email bounce rate &gt; 3 % on one campaign", "Critical auth email bounce rate &lt; 0.2 %", "bad marketing audience list → auto-halt that campaign; auth IP pool is safe"]], "bt xs mx")), [
 "C: Here is how we read symptoms in pairs so on-call diagnoses the root cause in seconds.", P,
 "C: Provider HTTP two hundreds at a hundred percent paired with receipt completion below eighty percent on one country prefix: a downstream carrier blackhole. Shift that prefix to the backup SMS vendor.", P,
 "C: Push delivery receipts normal paired with extension render beacons dropping on one app build: a malformed payload field for that client version.", P,
 "C: Bulk queue lag growing for twenty minutes while critical p99 sits flat at one point four seconds: that is healthy priority isolation during a campaign, not an incident.", P,
 "C: Suppressed count spiking ten times paired with ninety percent idempotency-key hits from one service: a caller retry storm that our dedup gate is absorbing cleanly.", P,
 "C: And email bounce rate crossing three percent on one campaign while auth email bounces stay below point two percent: a bad marketing list. The hygiene breaker halts that campaign automatically while our isolated auth IP pool stays untouched."])

push("Twenty product teams depend on this platform. At the Engineering Manager bar: what is your quota model, and how do you keep your on-call engineers from getting paged every time a tenant team breaks their template or runs out of budget?")
S(plain("Challenge 6 of 6 · one level deeper", "20-team contract: schema checks, quotas, and routed pages", cards(
  ("grn", "Sync 422 schema check", "Missing variables or bad templates fail with <code>422</code> on the caller's thread—never inside an async worker at 2 a.m."),
  ("amb", "3-D tenant quota", "Each team has contracted quotas: critical QPS, daily bulk volume, and monthly SMS dollars with chargeback."),
  ("red", "Split page routing", "Tenant faults (422, 429, &gt; 3 % bounce halt) page the tenant; platform on-call pages only on platform SLIs."), cols=3)), [
 P, "C: At the manager bar, three boundaries keep twenty teams healthy. First, synchronous four-twenty-two schema checks reject bad payloads on the caller's thread.", P,
 "C: Second, every tenant has a three-dimensional Redis quota: critical QPS, daily bulk volume, and monthly SMS dollars with chargeback.", P,
 "C: Third, tenant quota or bounce alerts page the owning tenant, while platform on-call pages only on platform SLIs."])

say_slide([
 "<b>Provider HTTP 200 is not an SLI</b>: measure receipt completion by (channel, vendor, country prefix) and auto-failover",
 "<b>Synthetic loopback canaries every 60 s</b> + per-minute intent conservation across all six states",
 "<b>20-team governance contract</b>: synchronous <code>422</code> validation, SMS dollar quotas, and tenant faults page the tenant"], [
 "[+]", "V: If asked, I'd say: provider HTTP two hundred only means the vendor queued our request, so our real SLI is two-minute receipt completion sliced by channel, vendor, and country prefix, which automatically shifts a blackholed country prefix from Twilio to Sinch.",
 "[+]", "V: We pair that with synthetic loopback canaries every sixty seconds to real virtual SIMs, test devices, and seed inboxes, plus a per-minute conservation check across every intent state.",
 "[+]", "V: And across our twenty tenant teams, synchronous four-twenty-two schema validation, per-tenant SMS dollar quotas, and split alerting ensure tenant mistakes page the tenant while platform on-call only pages on platform SLIs.",
 "[pause: 1.0]"])
