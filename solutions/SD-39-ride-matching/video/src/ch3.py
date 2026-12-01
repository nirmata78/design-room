from dsl import *
P = "[+]"

# ───────────────────────── 3 · API contracts and the data model ─────────────────────────
chapter(3, "API and data model", 2, "What crosses the wire, and what is stored", [
 "C: Chapter three: the wire contracts first, tagged with the requirement each serves, then the physical tables and the lifecycle state machine."])

S(plain("API · request a ride (FR2)", "An idempotent POST answered with 202, followed by an event stream",
  chips("serves FR2", "idempotent on client key", "async match over stream") +
  code('POST /v1/rides          Idempotency-Key: 7c1e-4b9a…\n{"pickup":  {"lat": 40.7484, "lng": -73.9857},\n "dropoff": {"lat": 40.7306, "lng": -73.9866},\n "product": "standard"}\n\n202 Accepted   (retry with same key -> 200, same ID)\n{"ride_id": "r-77", "state": "matching",\n "events_url": "/v1/rides/r-77/events"}', "http", hl=(1, 6, 7))), [
 "C: Requesting a ride serves FR2. POST v1 rides carries an Idempotency-Key minted when the rider taps request, plus pickup, drop-off and product.",
 "C: Matching takes seconds, so we never hold the HTTP call open. We commit the request and return 202 Accepted with ride ID r-seventy-seven. A retry with the same key returns 200 with the same ride ID."])

S(plain("API · the driver stream and offer wire format (FR1, FR3)", "One bidirectional gRPC stream per online driver",
  chips("serves FR1 and FR3", "monotonic seq", "fenced accept") +
  code('// Upward every 4 s (FR1: driver -> gateway -> index)\n{"driver_id": "d-42", "lat": 40.7491, "lng": -73.9840,\n "heading": 180, "seq": 4812, "ts_ms": 1730004000100}\n\n// Downward offer & upward accept on stream (FR3)\n{"offer": {"offer_id": "o-901", "ride_id": "r-77",\n  "pickup": {"lat": 40.7484, "lng": -73.9857},\n  "eta_s": 240, "expires_at": "18:00:15.300Z"}}\n{"accept": {"offer_id": "o-901", "driver_version": 19}}', "json", hl=(2, 6, 9))), [
 "C: On the driver side, one bidirectional gRPC stream serves FR1 and FR3. Every four seconds the phone sends coordinates and a monotonic sequence number, four thousand eight hundred and twelve, so the index can drop out-of-order packets.",
 "C: Down that same stream comes offer o-nine-oh-one with a fifteen-second expiry. To accept, the driver echoes offer ID o-nine-oh-one and driver version nineteen: idempotent on retry, and rejected if expired."])

S(plain("API · streams and event logs", "Every interface tagged with the requirement it serves", table(["Interface", "Serves", "Contract and key"], [
  ["<code>POST /v1/rides</code>", "FR2", "<code>Idempotency-Key</code> → <code>202 Accepted</code> with <code>ride_id</code>"],
  ["<code>gRPC StreamDriver</code> (up: 4 s fix)", "FR1", "<code>driver_id, lat, lng, seq</code> → overwrites in-memory city shard"],
  ["<code>gRPC StreamDriver</code> (down/up: offer)", "FR3", "<code>Offer(offer_id, expires_at)</code> ↔ <code>Accept(offer_id, version)</code>"],
  ["<code>GET /v1/rides/{id}/events</code> (SSE)", "FR2, FR4", "pushes <code>matched</code> event, then smoothed car coordinates every 4 s"],
  ["<code>location.batches</code> (Kafka)", "analytics", "keyed by <code>city_id</code>; 1 s batches of ~2,000 fixes off the hot path"]], "bt xs mx")), [
 "C: All five interfaces together.", P,
 "C: POST v1 rides for FR2, deduplicated by the client key.", P,
 "C: The upward driver stream for FR1, every four seconds.", P,
 "C: The downward offer and upward accept on that stream for FR3.", P,
 "C: The rider's event stream for FR2 and FR4, pushing the match and then forwarding smoothed car coordinates every four seconds with zero database reads.", P,
 "C: And the Kafka location-batches topic, flushing one-second batches off the hot path for analytics."])

S(dia("Data · physical model", "Durable rows for claims; overwrite-only RAM for locations", "erd-physical",
      cap="The physical model: four small tables in regional PostgreSQL, two in-memory maps per city shard, and batched Kafka history"), [
 "C: The physical data model, one store at a time.", P,
 "C: First, in red: driver state in regional PostgreSQL. Driver ID, city ID, state — available, offered or on trip — trip ID, a monotonic version, and lease-until. Claiming a driver is one conditional UPDATE here.", P,
 "C: Second, the trip table, unique on rider ID plus client key so retries never duplicate a trip.", P,
 "C: Third, offer, with its fifteen-second expiry and outcome, making accept idempotent on offer ID.", P,
 "C: Fourth, city lease, mirroring the matcher leader's etcd epoch so the database fences deposed leaders.", P,
 "C: Fifth, in memory per city shard: driver to cell and sequence number, and H3 cell to driver set, with a twelve-second silence TTL. Never written to disk.", P,
 "C: And sixth, the location log in Kafka: one-second batches of two thousand fixes, written off the hot path and never read by matching."])

S(dia("Data · the lifecycle of a ride and its claim", "Every state has a timer or an event that exits it", "state-trip",
      cap="The ride and driver-claim state machine: every non-terminal state has a bounded lease"), [
 "C: Finally, the lifecycle state machine, where every non-terminal state has a timer out.", P,
 "C: A request starts in matching, inside its city's two-second batch.", "[+2]",
 "C: A fenced claim moves it to offered with a fifteen-second timer.", "[+2]",
 "C: Accepting moves it to accepted under a thirty-second lease renewed by four-second stream heartbeats.", "[+2]",
 "C: Arrival at pickup enters on trip and hands off to trip lifecycle.", "[+3]",
 "C: At the bottom, the two recovery loops: an unanswered or declined offer expires after fifteen seconds, frees the driver, and returns to matching.", "[+3]",
 "C: And thirty seconds of silence from an accepted driver lapses the lease, marks the ghost driver unavailable, and puts the rider at the front of the next batch."])
