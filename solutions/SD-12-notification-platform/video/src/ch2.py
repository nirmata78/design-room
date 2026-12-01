from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope ─────────────────────────
chapter(2, "Estimates", 1, "Each number from the scale line, and the constraint it forces", [
 "C: Now the back-of-the-envelope math. Every number starts from our scale line and ends in a design constraint: what it rules out, and what it forces. All figures and unit prices are illustrative."])

S(plain("Estimates · traffic and governance state", "116,000 checks a second force governance into memory", table(["Number", "From", "Arithmetic", "Forces"], [
  ["Notification rate", "30 B/mo, 10× peak", "1 B ÷ 86,400 s ≈ <b>11,600/s</b> avg (2,300/s trans); × 10 = <b>116,000/s</b>", "async durable queues; isolated priority lanes"],
  ["Governance checks", "the peak", "116,000/s × (dedup + prefs + quiet + cap) = <b>116,000 evals/s</b>", "sub-ms in-memory check; no SQL join per send"],
  ["Preference profiles", "500 M users", "500 M × ~1 KB (3 tokens, prefs, tz, quiet hours) = <b>500 GB</b>", "sharded Redis cache + durable store by user_id"],
  ["Dedup &amp; cap state", "1 B/day volume", "1 B × 64 B × 3 days = <b>192 GB</b> dedup + <b>16 GB</b> 24h counters", "atomic Lua SET NX EX 72h &amp; counter on {user_id}"]])), [
 "C: Traffic and governance state first.", P,
 "C: One billion notifications a day divided by eighty-six thousand four hundred seconds is eleven thousand six hundred a second on average—about twenty-three hundred transactional and ninety-three hundred bulk. At the ten-times campaign peak, we hit a hundred and sixteen thousand notifications a second. That rules out synchronous sending and forces durable queues split by priority lane.", P,
 "C: Every one of those hundred and sixteen thousand intents a second must check deduplication, channel consent, quiet hours, and the user's daily frequency cap. At a hundred and sixteen thousand evaluations a second, we cannot run a relational join per message; governance state must live in memory.", P,
 "C: How big is that state? Five hundred million users times about one kilobyte for three device tokens, channel bitmasks, timezone, and quiet hours is five hundred gigabytes in total. That easily fits across a sharded Redis cluster backed by durable storage partitioned by user ID.", P,
 "C: And for deduplication and rate limiting: one billion messages a day times sixty-four bytes per user-and-key over a three-day window is a hundred and ninety-two gigabytes, plus sixteen gigabytes for rolling twenty-four-hour user counters. A single atomic Lua script on the user's Redis shard checks both in under a millisecond."])

S(plain("Estimates · storage, provider pools and the SMS bill", "Two percent of the volume is ninety-seven percent of the money", table(["Number", "From", "Arithmetic", "Forces"], [
  ["Delivery ledger", "1 B/day, 90 days", "1 B × 500 B = 500 GB/day → <b>45 TB</b> over 90 days", "Cassandra by (user_id, day) with 90-day TTL"],
  ["Provider egress", "peak + channel mix", "116,000/s → <b>75,000/s</b> push, <b>15,000/s</b> email, <b>2,300/s</b> SMS", "warm HTTP/2 pools, per-vendor token buckets, failover"],
  ["Daily &amp; monthly bill", "1 B/day + mix", "650 M push ($0) + 130 M email ($13k/d) + 20 M SMS × $0.02 ($400k/d) ≈ <b>$12.4 M/mo</b>", "SMS is 97 % of the bill: strict tenant dollar quotas"]])), [
 "C: Next, storage, provider connections, and the dollar bill.", P,
 "C: The delivery ledger records every notification and its channel attempts: one billion rows a day at five hundred bytes each is five hundred gigabytes a day, or forty-five terabytes over ninety days. Because queries are always 'show this user's inbox' or 'audit what we sent this user today', we partition Cassandra by user ID and day bucket with a ninety-day TTL.", P,
 "C: At peak, our channel mix translates to seventy-five thousand mobile pushes a second, fifteen thousand emails a second, and twenty-three hundred SMS messages a second. External providers enforce strict per-connection and per-account rate limits, so we need warm HTTP/2 connection pools, per-provider token buckets, and secondary vendor failover.", P,
 "C: Now look at the money. Six hundred and fifty million pushes and two hundred million in-app alerts a day cost zero per message. A hundred and thirty million emails at ten cents per thousand is thirteen thousand dollars a day. Twenty million SMS messages at two cents each is four hundred thousand dollars a day—twelve million dollars a month out of a twelve point four million dollar total bill. Two percent of the volume is ninety-seven percent of the money. That single number forces strict SMS quotas and forbids casual fallback from push to SMS."])

S(dia("Estimates · the critical latency budget", "Three seconds at p99, from intake to the user's phone", "budget", chip=chips("initial target", "worst case"),
      cap="Critical transactional notification latency budget against the 3.0 s p99 target"), [
 "C: Finally, the latency budget for a critical transactional notification like a two-factor login code, against our three-second p99 target.",
 "C: One hundred and twenty milliseconds at the API to authenticate the tenant, validate the template schema, and persist the intent. One hundred and eighty milliseconds in the governance engine to run the Redis Lua check and render the template. Two hundred milliseconds waiting in the dedicated critical Kafka lane. Nine hundred milliseconds for the dispatcher's warm pool and the provider round-trip. And eight hundred milliseconds for the mobile OS or carrier wake and receipt. That totals two point two seconds out of three, leaving eight hundred milliseconds of spare budget for one local retry or a circuit-breaker switch to our backup vendor."])
