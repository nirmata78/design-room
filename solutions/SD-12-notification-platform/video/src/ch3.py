from dsl import *
P = "[+]"

# ───────────────────────── 3 · API contracts and the data model ─────────────────────────
chapter(3, "API and data model", 2, "The contract with twenty product teams, and the state behind it", [
 "C: Chapter three: the wire contracts with our twenty calling teams and external providers, followed by the physical data model and the notification lifecycle."])

S(plain("API · submitting an intent and halting a campaign", "Priority belongs to the template, never to a caller header",
  chips("serves FR1 &amp; FR4", "idempotent by caller key") +
  code('POST /v1/notifications  Idempotency-Key: ord-882\n{"user_id": 42, "template_id": "pw_reset_v2",\n "vars": {"code": "839201"}}\n202 {"notif_id": "n-901", "priority": "critical"}\nPOST /v1/campaigns      Idempotency-Key: cmp-55\n{"template_id": "spring_sale", "audience": "s3://…"}\n202 {"campaign_id": "c-55", "priority": "bulk"}\nPOST /v1/campaigns/c-55:cancel  {"reason": "typo"}\n200 {"state": "halted", "sent": 80112040}', "http", hl=(1, 4, 5, 8))), [
 "C: Three write calls for our product teams, serving FR1 and FR4.",
 "C: First, POST v1 notifications passes an Idempotency-Key, user ID, template ID, and variables—never a priority header or raw text. The API reads priority from template pw_reset_v2, validates the schema with four-twenty-two on missing fields, and returns two-oh-two Accepted.",
 "C: Second, POST v1 campaigns schedules a bulk send from a precomputed audience pointer.",
 "C: Third, POST v1 campaigns cancel triggers the FR4 kill switch and returns exact sent versus halted counts."])

S(plain("API · inbox, preferences, webhooks and internal events", "Every user action and provider callback closes the loop", table(["Endpoint or stream", "Serves", "What it carries and enforces"], [
  ["<code>GET /v1/users/{id}/inbox?cursor=</code>", "FR5", "newest in-app items from the user's partition; excludes retracted campaigns"],
  ["<code>PATCH /v1/users/{id}/preferences</code>", "FR2, FR5", "channel opt-in bitmask, IANA timezone, quiet hours, device token bind/unbind"],
  ["<code>POST /v1/webhooks/{provider}</code>", "FR3, FR2", "HMAC-verified receipts, hard bounces, APNs <code>410</code>, SMS <code>STOP</code> opt-outs"],
  ["<code>notif.critical · .high · .bulk</code>", "FR2, FR3", "Kafka lanes keyed by <code>user_id</code>; rendered payload + <code>campaign_id</code>"]], "bt xs mx")), [
 "C: Four more contracts complete the surface.", P,
 "C: GET users inbox, for FR5, reads the user's in-app notifications newest first from their partition, automatically filtering out any campaign retracted by a kill switch.", P,
 "C: PATCH users preferences updates channel consent, local timezone, quiet hours, and device tokens, writing straight through to durable storage and Redis.", P,
 "C: POST webhooks provider ingests HMAC-signed delivery receipts, hard email bounces, APNs four-ten unregistered token callbacks, and legal SMS STOP replies.", P,
 "C: And internally, three Kafka priority lanes—critical, high, and bulk—all keyed by user ID so one user's notifications stay ordered within their priority class."])

S(dia("Data · physical model", "Where preferences, the 45 TB ledger, campaigns and Redis keys live", "erd-physical",
      cap="The physical model: Cassandra by (user_id, day), PostgreSQL for campaign control, and Redis Cluster on {user_id}"), [
 "C: Now the physical data model, built one store at a time.", P,
 "C: First, user_preference, sharded by user ID: the channel consent bitmask, IANA timezone, quiet-hour range, active device tokens, and global suppression flag. It is cached in Redis and written through on every preference change or STOP webhook.", P,
 "C: Second, notification_ledger in Cassandra, the table the design hinges on. It is partitioned by user ID and day bucket, and clustered by time-UUID notification ID so a user's inbox and daily audit history live on one partition and expire cleanly after ninety days. A unique key on idempotency_key prevents duplicate attempts even if the cache misses.", P,
 "C: Third, campaign_control in PostgreSQL: low write volume, relational integrity, holding the template registry with its locked priority class and the campaign's running or halted state.", P,
 "C: Fourth, at the bottom, redis_state hash-tagged by user ID: the seventy-two-hour dedup key, the rolling twenty-four-hour frequency counter, cached consent, and the replicated set of halted campaign IDs updated via pub/sub."])

S(dia("Data · the life of one notification", "Every accepted intent ends in one of five auditable terminal states", "state-notif",
      cap="The lifecycle of a notification intent from 202 Accepted to terminal state"), [
 "C: And here is the state machine for a single notification, because our challenges live on its transitions.", P,
 "C: It starts Accepted when the API validates the schema and returns two-oh-two.", "[+2]",
 "C: Intake hands it to the policy gate, where it becomes Governed: dedup, consent, quiet hours, frequency cap, and template rendering run here.", "[+2]",
 "C: If it passes and the user is in an awake window, it is routed to its priority lane as Dispatched.", "[+2]",
 "C: When the provider accepts it and returns a delivery receipt—or we write it to the in-app inbox—it reaches Delivered.", "[+2]",
 "C: Now the four governance and failure exits. If a non-critical message hits the user's local quiet hours, it transitions to Deferred in a wake-window bucket,", "[+2]",
 "C: and loops back to Governed at eight a.m. local time to re-verify consent and campaign status before sending.", P,
 "C: If the dedup lock already exists, the user opted out, or their daily cap is full, it terminates as Suppressed.", "[+2]",
 "C: If a campaign kill switch fires while the job is queued in Dispatched, the pre-send barrier drops it as Halted.", "[+2]",
 "C: And if every retry and allowed fallback channel fails permanently, it closes as Failed. Every single accepted intent is accounted for."])
