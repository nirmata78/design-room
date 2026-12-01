from dsl import *
P = "[+]"

# ───────────────────────── 3 · API contracts and the data model ─────────────────────────
chapter(3, "API and data model", 2, "The write beacon, the cached read snapshot, and the ring-buffer schema", [
 "C: Chapter three: wire contracts and the physical data model. Every endpoint is tagged with its functional requirement, and every table is keyed for constant-time updates."])

S(plain("API · ingest view-starts (FR1)", "One batched write endpoint, fired after 5 seconds of playback",
  chips("serves FR1", "UUIDv7 minted on device", "202 after Kafka acks=all") +
  code('POST /v1/views\n{"events": [{\n  "event_id": "01938a4c-7d1e-7a4b-81c2-…",\n  "title_id": "show_4219",\n  "dwell_ms": 5200,\n  "client_ts": "2026-11-29T21:00:03Z"\n}]}\n\n202 Accepted  {"accepted": 1, "region": "US-NY"}', "json", hl=(3, 4, 5, 9))), [
 "C: The write contract for FR1: POST v1 views.",
 "C: Line three: event ID is a UUIDv7 minted by the player once playback passes five seconds, so retries carry the same ID. Line four: title ID names the show. Line five: dwell milliseconds confirms five seconds of real viewing. The collector resolves US-NY from the socket IP and returns 202 Accepted on line nine after Kafka acknowledges."])

S(plain("API · read leaderboard &amp; takedowns (FR2, FR3, FR4)", "An immutable, self-describing snapshot on the read path",
  chips("serves FR2 · FR3 · FR4", "Cache-Control: public, max-age=2, stale-while-revalidate=3") +
  code('GET /v1/trending?region=US-NY&limit=10\n\n200 OK  Cache-Control: public, max-age=2\nX-Leaderboard-As-Of: 2026-11-29T21:00:04Z\n{"region": "US-NY", "window_sec": 600,\n "version": 918442, "stale": false,\n "as_of": "2026-11-29T21:00:04Z",\n "items": [{"rank": 1, "title_id": "show_4219",\n   "title": "Harbor Zero", "views_10m": 184210,\n   "lift_z": 14.2, "poster": "cdn.../4219.webp"}]}', "json", hl=(3, 4, 7, 8))), [
 "C: The read contract for FR2 and FR3: GET v1 trending.",
 "C: Lines three and four set a two-second max-age with stale-while-revalidate and the X-Leaderboard-As-Of header. Lines seven and eight return the watermark timestamp as_of and the pre-joined items with ten-minute views, velocity lift z-score, and poster URL in one round trip."])

S(plain("API · all endpoints at a glance", "Write, read, and emergency catalog takedown", table(["Endpoint / stream", "Serves", "Touches", "Contract &amp; headers"], [
  ["<code>POST /v1/views</code>", "FR1", "Collector → Kafka <code>views.raw</code>", "<code>event_id</code> UUIDv7, <code>dwell_ms ≥ 5000</code>; <code>202</code> on log ack"],
  ["<code>GET /v1/trending?region=&amp;limit=10</code>", "FR2 · FR3", "Edge CDN → API in-RAM blob", "<code>as_of</code>, <code>version</code>, <code>lift_z</code>; <code>max-age=2, stale-if-error=60</code>"],
  ["<code>POST /v1/catalog/takedowns</code> (gRPC)", "FR4", "Catalog → Ranker &amp; API filter", "<code>title_id</code>, <code>playable: false</code>; filtered from Top-25 in &lt; 2 s"]], "bt xs mx")), [
 "C: All three interfaces together.", P,
 "C: POST v1 views appends validated beacons to Kafka.", P,
 "C: GET v1 trending serves the cached snapshot from edge and API RAM.", P,
 "C: And the catalog takedown stream for FR4 pushes playable-false flags to both the ranker and the API's in-memory filter."])

S(dia("Data · physical model", "Six structures across Redis, Flink state and ClickHouse", "erd-physical",
      cap="The physical model: Redis snapshot blobs, Flink ring buffers and sketches, RocksDB dedup, ClickHouse baselines"), [
 "C: The physical data model, table by table.", P,
 "C: First, leaderboard blob in Redis, keyed by region: two hundred and one rows of two kilobytes each, holding the Top twenty-five JSON, version, as-of timestamp, and hidden canary count.", P,
 "C: Second, window ring in Flink state, keyed by region and title ID: the head slot index, sixty uint32 ten-second buckets, and the running rolling sum.", P,
 "C: Third, title meta from the catalog broadcast stream: title name, poster URL and playable flag.", P,
 "C: Fourth, cms bucket in Flink state: sixty slots per region, each a four-by-thirty-two-thousand uint32 Count-Min Sketch matrix bounding fifty million clips in thirty megabytes per region.", P,
 "C: Fifth, baseline in ClickHouse: thirty days of one-minute counts for the top one thousand titles per region, driving the seven-day velocity z-score and shadow audits.", P,
 "C: And sixth, seen event in RocksDB with a two-minute TTL to drop mobile retries."])

S(dia("Data · lifecycle of a 10-second sub-window bucket", "Accumulate for 10 seconds, ride for 590, subtract and recycle", "state-bucket",
      cap="Lifecycle of one slot in the 60-bucket ring buffer or windowed Count-Min Sketch"), [
 "C: Here is the lifecycle of a single ten-second sub-window slot.", P,
 "C: While slot s is active for ten seconds, incoming views add to bucket s and to the running rolling sum.", "[+2]",
 "C: On the ten-second tick, slot s closes and rides inside the ten-minute window for fifty-nine ticks without ever being scanned.", "[+2]",
 "C: On the sixtieth tick, six hundred seconds later, slot s expires: its count or sketch matrix is subtracted from the rolling sum in O-of-one time.", "[+2]",
 "C: The slot is zeroed,", P,
 "C: and wraps back to become the active slot for the next lap."])
