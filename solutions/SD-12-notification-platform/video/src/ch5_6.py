from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])

# ───────────────────────── 5 · when you don't need all this ─────────────────────────
chapter(5, "When you don't need all this", 4, "The simpler design, and the number where it stops being enough", [
 "C: Chapter five: before we recap, let's name the much simpler architecture that works at ten to a hundred times lower scale, and the exact number from chapter two where you outgrow it."])

zoom("Alternate path", "One Go service and one PostgreSQL primary using SKIP LOCKED", "alt", strip(("fixb", "How it works", "A single Go notification worker stores templates, preferences, a unique index on <code>(user_id, idempotency_key)</code>, and a priority-ordered outbox table in one PostgreSQL primary. Workers poll <code>ORDER BY priority, send_at FOR UPDATE SKIP LOCKED</code> and call APNs, FCM, SES and Twilio."),
                  ("case", "What it gives up", "Sub-millisecond in-memory governance at 116,000/s; physical queue isolation across 20 teams; 45 TB of 90-day ledger retention; sub-second pub/sub kill switches.")), [
 "C: Here is the alternate design: no Kafka cluster, no Cassandra ring, no separate policy gate or Redis Lua pipeline.", P,
 "C: One notification worker service in Go, marked alternate, backed by a single PostgreSQL primary.", P,
 "C: Product teams POST intents to it. One PostgreSQL transaction enforces a unique constraint on user ID and idempotency key, checks the user's preference and quiet-hour row, and inserts the job into a queue table with a send_at timestamp and a priority integer. Worker threads dequeue batches with ORDER BY priority, send_at FOR UPDATE SKIP LOCKED and call the providers directly.", P,
 "C: What it gives up, precisely: row-level lock contention caps throughput when a big campaign runs, a ninety-day ledger outgrows one disk, and there is no physical bulkhead between twenty product teams."], cap="The alternate: one Go service and one PostgreSQL primary with SKIP LOCKED")

key("Alternate · the crossover", [
 "<b>PostgreSQL <code>SKIP LOCKED</code> + sync dedup/prefs</b>: comfortable up to <code>~1,000 notifications/s</code> (~85 M/day)",
 "<b>Below ~1,000/s and 3–5 internal callers</b>, ship the single-Postgres design",
 "<b>We peak at 116,000/s across 20 teams</b>: over a hundred times past the crossover"], [
 "[+]",
 "C: Where is the crossover number? A well-tuned PostgreSQL primary doing synchronous unique-key dedup, preference lookups, and SKIP LOCKED dequeueing comfortably handles about a thousand notifications a second—roughly eighty-five million a day.",
 "[+]",
 "V: Below about a thousand notifications a second and a handful of internal services, I would ship the single-Postgres worker,", "[+]",
 "V: and state the crossover number upfront. At a hundred and sixteen thousand a second across twenty product teams and a forty-five-terabyte ledger, we are more than a hundred times past that line.", "[pause: 0.8]"], heading="When the simpler design wins")

# ───────────────────────── 6 · recap ─────────────────────────
chapter(6, "Recap", 5, "The final design, the component views, the trade-offs, and what comes next", [
 "C: Chapter six: the recap. Let's put every mechanism badge onto our final container view and the two component views we opened, review the technology trade-offs, call out the common mistakes, and answer the follow-up questions."])

stage("Recap · the final container view", "Version four: where each mechanism lives", "recap", [
 "C: Here is version four, our final container diagram—the exact same layout as version one, with four containers added as challenges forced them.", P,
 "C: The notification API: compile-time schema validation and fast two-oh-two intake.", P,
 "C: The policy gate: central deduplication, consent, local quiet hours, and per-user frequency caps.", P,
 "C: The ledger store: Cassandra partitioned by user and day for the forty-five-terabyte ledger and inbox, plus PostgreSQL for templates and campaigns.", P,
 "C: The state cache: Redis Cluster hash-tagged by user ID for seventy-two-hour dedup locks, rolling counters, and campaign kill flags.", P,
 "C: The priority queues: three physically isolated Kafka lanes plus fifteen-minute wake buckets.", P,
 "C: The channel dispatchers: warm HTTP/2 pools, per-vendor token buckets, circuit breakers, and compare-and-swap fallback.", P,
 "C: The webhook ingest service: delivery receipts, hard-bounce suppression, token revocation, and sub-second STOP opt-outs.", P,
 "C: And the canary prober: country-prefix receipt SLIs, synthetic loopbacks, and intent conservation."], vtag="V4", cap="The final C4 container view with all eight mechanism badges")

stage("Recap · inside the policy gate", "Every component a challenge touched inside the governance engine", "recap-gov", [
 "C: One level down, inside the policy gate.", P,
 "C: The idempotency gate claims a seventy-two-hour SET NX lock on the user's shard.", P,
 "C: The consent and preference gate enforces channel opt-ins and legal STOP flags.", P,
 "C: The quiet-hour clock defers non-critical messages into the user's eight a.m. local wake window.", P,
 "C: The frequency capper enforces the rolling twenty-four-hour per-user marketing limit.", P,
 "C: The template renderer fills localised templates and reads the locked priority class.", P,
 "C: And the lane and kill router directs traffic into the three physical priority lanes while halting cancelled campaigns."],
 cap="C4 component recap of the policy gate, with each component's mechanism badge")

stage("Recap · inside the channel dispatchers", "Every component a challenge touched inside the dispatchers", "recap-disp", [
 "C: And one level down inside the channel dispatchers.", P,
 "C: The pre-send guard checks the local in-process campaign kill set right before the socket.", P,
 "C: The provider pacer enforces per-vendor token buckets and trips dual-vendor circuit breakers.", P,
 "C: The channel adapters keep multiplexed HTTP/2 streams warm to APNs, FCM, SES, and Twilio.", P,
 "C: The fallback engine waits out the receipt timer on ambiguous timeouts and claims fallback with a Redis compare-and-swap.", P,
 "C: Token and bounce hygiene revokes four-ten tokens, globally suppresses hard bounces, and auto-halts high-bounce campaigns.", P,
 "C: And the ledger writer records every attempt for audit and the user's inbox."],
 cap="C4 component recap of the channel dispatchers, with each component's mechanism badge")

S(plain("Recap · the trade-offs", "The stack, against its rivals", table(["Container", "Choice", "Rejected", "The deciding reason"], ST.summary(), "bt xs mx")), ST.summary_say() + [
 "N: Notice that every technology choice is defended by the property that rules out its rival—atomic Lua on one user shard against Memcached, physical Kafka lanes against a single FIFO log, Cassandra partitions against a forty-five-terabyte single Postgres primary."])

S(plain("Recap · the mistakes", "What costs most in this round", table(["Mistake", "Instead"], [
  ["Designing only the provider HTTP workers", "make central governance (dedup, consent, quiet hours, caps) the core product"],
  ["One shared FIFO queue with a priority field", "physically separate critical, high and bulk Kafka topics and worker pools"],
  ["Letting callers pass <code>priority=critical</code>", "lock priority class to the approved template ID + per-tenant token buckets"],
  ["Deleting rows in DB/Kafka to stop a campaign", "broadcast <code>halt:{campaign_id}</code> via Redis pub/sub + pre-send guard at dispatcher"],
  ["Falling back to SMS on a push HTTP timeout", "wait for receipt timer + Redis CAS; ban non-critical push-to-SMS fallback"],
  ["Alerting only on provider HTTP 200 and queue lag", "alert and fail over on 2-min carrier receipt completion + synthetic canaries"]], "bt xs mx")), [
 "N: Six mistakes that cost candidates the most in this round.", P,
 "N: First, spending the whole interview on provider HTTP wrappers. Instead, make central governance the core product.", P,
 "N: Second, one shared FIFO queue with a priority column. Instead, physically separate critical, high, and bulk topics and worker pools.", P,
 "N: Third, letting any caller pass priority equals critical in a header. Instead, lock priority to the approved template ID and enforce per-tenant token buckets.", P,
 "N: Fourth, trying to delete queued campaign rows from Kafka. Instead, broadcast a cancel bit via Redis pub/sub to a pre-send guard right before the provider socket.", P,
 "N: Fifth, falling back to two-cent SMS the moment a push HTTP call times out. Instead, use a receipt timer with a Redis compare-and-swap, and restrict SMS fallback to critical templates.", P,
 "N: Sixth, alerting only on provider HTTP two hundreds. Instead, measure carrier delivery receipts by country prefix and run synthetic loopback canaries."])

followups([
  ("Digest batching ('Alice and 9 others')", "coalescence window in Redis by (user_id, group) before emitting one intent"),
  ("Multi-region active-active delivery", "home user_id shards to a primary region; collapse IDs prevent double display"),
  ("A/B testing templates in a 400 M blast", "expander hashes (user_id, campaign_id) into variants and logs variant_id"),
  ("Adding WhatsApp or RCS as channel 5", "new adapter behind the pacer + consent bit and cost row in fallback policy"),
  ("EM layer: 20 teams without bottlenecks", "self-serve CI template registry, SMS chargeback, tenant faults page tenant")], [
 "C: Five follow-up questions an interviewer often asks next, and where each plugs into our design.", P,
 "C: First, digest batching—turning ten likes into 'Alice and nine others liked your post': add a sliding coalescence window in Redis keyed by user ID and collapse group before the policy gate emits one summarized intent.", P,
 "C: Second, multi-region active-active delivery: home each user ID range to a primary region so the Redis dedup and cap shard is local, and carry deterministic collapse keys so even a cross-region failover overwrites in place on the phone.", P,
 "C: Third, A/B testing templates in a campaign: the chunked expander hashes user ID and campaign ID into variant buckets and records the variant on the ledger row.", P,
 "C: Fourth, adding WhatsApp or RCS: drop in one new channel adapter behind the pacer and add one consent bit and unit price to the policy table—neither intake nor governance changes.", P,
 "C: Fifth, scaling the org across twenty teams: a self-serve template registry with CI schema checks, automated SMS chargeback, and tenant faults routed to the tenant's own on-call."])

key("The close", [
 "<b>Governance is the product</b>: 72h dedup, consent, quiet hours and daily caps in one atomic Redis check",
 "<b>Isolate what cannot wait, halt what should not send</b>: three physical priority lanes and a pre-send cancel barrier",
 "<b>Close the loop with receipts and cost</b>: CAS fallback, SMS dollar guardrails, and carrier-prefix SLIs"], [
 "V: Governance is the product, not the HTTP call to the provider.", P,
 "V: One central policy gate enforces deduplication, consent, local quiet hours, and per-user caps in under a millisecond across all twenty product teams.", P,
 "V: Physically isolated priority lanes keep password resets fast during a four-hundred-million-user blast, and a pre-send cancel barrier halts a bad campaign in seconds.", P,
 "V: And closed-loop delivery receipts govern channel fallback, protect our twelve-million-dollar SMS line, and tell us what actually reached the user's phone.", "[pause: 1.0]",
 "C: Thanks for watching. The complete written reference design, generated from this same script, is linked below."], heading="Notification & push platform: govern once, deliver with certainty")
