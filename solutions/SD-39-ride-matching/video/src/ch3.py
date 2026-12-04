from dsl import *
P = "[+]"

# ───────────────────────── 3 · API contracts and the data model, derived (GUIDELINES §3.4, §3.5) ─────────────────────────
chapter(3, "API and data model", 2, "Journeys → contracts → entities → columns, one step at a time", [
 "C: Chapter three. I won't write a finished API and five finished tables. I'll walk each requirement as a journey, let the endpoint fall out of it, and add each field only when something needs it. Then the entities, their names, and the columns, one group at a time."])

# ═════════ 3.1 · journeys → API ═════════
subchapter("3.1", "Journeys → API", ["N: Three point one: one journey per functional requirement. Watch what is known at each step; that is what decides the contract."])

# ── FR2 · the rider requests a ride (the core one, first) ──
stage("3.1 · journey for FR2", "The rider taps Request: what is known, and what must happen", "j-request", [
 "C: FR2 first, the core one. The rider taps Request.", P,
 "C: What does the phone know at that moment? Who the rider is, from the auth token. Where they are, from GPS or a pin. Nothing else that any requirement needs.", P,
 "C: It sends a request: the pickup, plus a key that makes a retry safe.", P,
 "C: The API must persist the intent before anything else, so a crash doesn't lose the request: trip r-seventy-seven, state matching.", P,
 "C: And it answers at once. Matching takes seconds; I don't want a mobile HTTP call held open that long.", P,
 "C: Seconds later, the offer goes to the chosen driver.", P,
 "C: And the rider learns the result by push: matched, which driver, and the ETA."],
 cap="Journey FR2: the rider's request, from what the phone knows to the pushed match")

api_build("3.1 · API for FR2", "POST /v1/rides, one field at a time", "POST /v1/rides", [
  ("POST /v1/rides\nAuthorization: Bearer <rider token>", ("FR2",)),
  ("Idempotency-Key: 7c1e-4b9a-…", ("S2",)),
  ('{"pickup": {"lat": 40.7484,\n            "lng": -73.9857}}', ("FR2",)),
  ("HTTP/1.1 202 Accepted", ("L1",)),
  ('{"ride_id": "r-77", "state": "matching",', ("FR2",)),
  (' "events_url": "/v1/rides/r-77/events"}', ("FR4",))], [
 "C: Now the endpoint falls out of the journey, field by field.", P,
 "C: POST v1 rides: it creates a ride. The identity comes from the Authorization header, never from the body, so a client can't request a ride as someone else.", P,
 f"C: An Idempotency-Key header, minted when the rider taps. Mobile networks retry, and a retried tap must not create a second trip. That's {ps('S2')}. It will become a unique key in the trip table.", P,
 "C: The body: only the pickup. FR2 needs a place to search from, and nothing else.", P,
 f"C: The answer is two-oh-two Accepted, not two-hundred. {ps('L1')} means matching takes seconds, so we commit the intent and acknowledge, rather than hold the request open.", P,
 "C: The response says which ride and that it is matching.", P,
 "C: And an events URL, for FR4: where the rider will hear about the match and watch the car. Why a stream, and not polling? That's the next slide."])

S(plain("3.1 · why a stream for FR4", "315,000 riders waiting: poll them, or push to them?", table(["Number", "Arithmetic", "What it means"], [
  ["Riders waiting for a car", "1,050 trips/s at peak × ~300 s to pickup", "<b>≈ 315 k</b> open rides at any moment"],
  ["Polling every 2 s", "315 k ÷ 2 s", "<b>≈ 160 k requests/s</b>, each a store read"],
  ("pick", ["<b>One push stream each</b>", "<b>the API forwards each 4 s driver report</b>", "<b>≈ 0 store reads</b>; one open connection per rider"])], "bt sm") +
  line("Server-sent events: one-way, over plain HTTPS, resumable with <code>Last-Event-ID</code>.", "")), [
 "C: Why a stream? Count the riders who are waiting.", P,
 "C: Riders waiting for a car: about a thousand and fifty trips a second at peak, each waiting about five minutes for pickup. Roughly three hundred and fifteen thousand open rides at any moment. That's illustrative.", P,
 "C: If each polls every two seconds, that's a hundred and sixty thousand requests a second, each one reading the store.", P,
 "C: One push stream each costs one open connection and almost no store reads: the API just forwards each driver report.", P,
 "C: So: server-sent events. One-way, over plain HTTPS, and resumable after a dropped connection."])

S(plain("3.1 · the field audit", "What is not in v1, and why I say it out loud", cards(
  ("red", "dropoff", "No requirement here uses it: fares and pricing are out of scope."),
  ("red", "product (vehicle class)", "Out of scope. If it came back, chapter 1 would need an FR: &ldquo;the class filters eligible drivers&rdquo;."),
  ("red", "vehicle, plate", "Driver profile data, owned by onboarding: read from there, not carried by matching."),
  ("red", "heading, speed", "Nothing ranks by them: ranking is by road ETA (challenge 5)."), cols=2)), [
 "C: And the fields I'm leaving out, said aloud, because an interviewer will ask.", P,
 "C: Drop-off: no requirement in scope uses it. Fares and pricing are out.", P,
 "C: Product, or vehicle class: out of scope. If the interviewer wants it, I'd first add a requirement in chapter one, for example that the class filters eligible drivers, and only then the field.", P,
 "C: The vehicle and plate shown to the rider: that's driver profile data, owned by onboarding. We read it from there.", P,
 "C: Heading and speed in the driver's report: nothing ranks by them, because we'll rank by road ETA.",
 "N: A field with no requirement behind it is a question the interviewer gets to ask you. Cut it first."])

# ── FR1 · the driver reports a location ──
stage("3.1 · journey for FR1", "Every 4 seconds, five million phones report a position", "j-report", [
 "C: FR1: the driver's report.", P,
 "C: Every four seconds the phone has a GPS fix: latitude, longitude and the time it was taken.", P,
 "C: It sends it on a stream that is already open, so the identity is known from the stream's authentication.", P,
 "C: The gateway overwrites that driver's position and cell.", P,
 "C: And there is no reply: the next report replaces this one anyway."],
 cap="Journey FR1: a report every 4 s on an open stream; nothing is acknowledged")

api_build("3.1 · API for FR1", "One open stream per driver, not a POST per fix", "StreamDriver reports", [
  ("rpc StreamDriver(stream Up)\n    returns (stream Down);", ("FR1", "FR3")),
  ("message LocationReport {", ("FR1",)),
  ("  double lat = 1;\n  double lng = 2;", ("FR1",)),
  ("  int64 ts_ms = 3;\n}", ("L3",))], [
 "C: The endpoint, and why it's a stream.", P,
 "C: One point two five million reports a second as separate HTTPS POSTs would mean a request, headers and an auth check every time. One long-lived gRPC stream per driver authenticates once, and the same stream carries offers down, which FR3 will need.", P,
 "C: The message: a location report.", P,
 "C: Latitude and longitude, for FR1.", P,
 f"C: And the time the fix was taken, because {ps('L3')} says no position older than twelve seconds may be used for a match. No driver ID in the message: it comes from the stream's authentication, so a phone can't report for someone else. No heading, no speed: nothing needs them.",
 "N: There is no sequence number yet. It arrives in challenge four, when the problem that needs it does."], label="protobuf", lang="pseudo")

# ── FR3 · the driver accepts or declines ──
stage("3.1 · journey for FR3", "An offer goes down the same stream; the answer comes up", "j-accept", [
 "C: FR3: the driver accepts or declines.", P,
 "C: The API decides to offer ride r-seventy-seven to driver d-forty-two,", P,
 "C: and the gateway sends it down the driver's open stream: the ride, the pickup, and the ETA.", P,
 "C: The driver decides.", P,
 "C: Accept comes back up the same stream,", P,
 "C: the gateway forwards it,", P,
 "C: and the trip becomes accepted by d-forty-two. Exactly once, even if the phone retries."],
 cap="Journey FR3: offer down the driver's stream, accept or decline back up")

api_build("3.1 · API for FR3", "The offer and the answer", "StreamDriver offers", [
  ("message Offer {\n  string ride_id = 1;", ("FR3",)),
  ("  LatLng pickup = 2;", ("FR3",)),
  ("  int32 eta_s = 3;\n}", ("FR3",)),
  ("message Accept { string ride_id = 1; }", ("FR3", "S2")),
  ("message Decline { string ride_id = 1; }", ("FR3",))], [
 "C: The messages, field by field.", P,
 "C: An offer names the ride.", P,
 "C: The pickup, because the driver needs to know where to go.", P,
 "C: And the ETA, because that's what a driver weighs when deciding.", P,
 f"C: Accept names the ride. Accepting the same ride twice changes nothing: {ps('S2')}.", P,
 "C: Decline names it too, so the ride goes straight back to matching.",
 "N: Two fields are missing on purpose: a version for the claim, and an offer ID with an expiry. Challenges one and two add them, marked new."], label="protobuf", lang="pseudo")

# ── FR4 · the rider watches the car ──
stage("3.1 · journey for FR4", "The rider watches the car approach", "j-track", [
 "C: FR4: tracking.", P,
 "C: The rider app opens the ride's event stream.", P,
 "C: The first event: matched, with the driver and the ETA.", P,
 "C: Then every four seconds the driver's report reaches the API,", P,
 "C: and is forwarded as a car position.", P,
 "C: When the network drops, the app reconnects and resumes after the last event it saw."],
 cap="Journey FR4: one event stream per ride, resumable")

api_build("3.1 · API for FR4", "GET /v1/rides/{id}/events, as server-sent events", "GET events", [
  ("GET /v1/rides/r-77/events\nAccept: text/event-stream", ("FR4",)),
  ("Last-Event-ID: 41", ("FR4",)),
  ('event: matched\ndata: {"driver_id": "d-42", "eta_s": 240}', ("FR2",)),
  ('event: car\ndata: {"lat": 40.7491, "lng": -73.9840}', ("FR4",))], [
 "C: The contract.", P,
 "C: GET the ride's events, as an event stream.", P,
 "C: Last-Event-ID on a reconnect, so the rider resumes instead of starting over.", P,
 "C: A matched event, which completes FR2 for the rider: the driver and the ETA.", P,
 "C: Then car events with the position, every four seconds, for FR4."])

S(plain("3.1 · every interface", "Five contracts, each tagged with what needs it", table(["Interface", "Serves", "The deciding field or choice"], [
  ["<code>POST /v1/rides</code>", "FR2", "<code>Idempotency-Key</code>; <code>202</code> because matching takes seconds"],
  ["<code>StreamDriver</code> up: <code>LocationReport</code>", "FR1", "one stream per driver; identity from its auth; <code>ts_ms</code>"],
  ["<code>StreamDriver</code> down / up: <code>Offer</code>, <code>Accept</code>", "FR3", "the same stream; accept is idempotent on the ride"],
  ["<code>GET /v1/rides/{id}/events</code> (SSE)", "FR2, FR4", "push, not polling: 315 k waiting riders; <code>Last-Event-ID</code>"],
  ["<code>location.batches</code> (Kafka)", "lifecycle", "1 s batches of history, keyed by city, off the hot path"]], "bt xs mx")), [
 "C: All the interfaces on one slide.", P,
 "C: POST rides for FR2, idempotent, answered with two-oh-two.", P,
 "C: The driver stream up, for FR1.", P,
 "C: The same stream down and up, for FR3.", P,
 "C: The rider's event stream, for FR2 and FR4.", P,
 "C: And one-second batches of location history to Kafka, for the trip lifecycle and analytics consumers, never read by matching."])

# ═════════ 3.2 · entities and names ═════════
subchapter("3.2", "Entities and names", ["N: Three point two: which things the journeys talk about, how they relate, and why each is called what it is."])

stage("3.2 · conceptual model", "Three entities, two relationships, and one cardinality", "erd-concept", [
 "C: The journeys talk about three things. Identity only, for now.", P,
 "C: A rider, identified by rider ID.", P,
 "C: A trip, with its ID and its pickup.", P,
 "C: A rider requests trips: one rider, many trips over time, and every trip has a rider.", P,
 "C: A driver.", P,
 "C: A trip is served by one driver, and a driver serves many trips over time.", P,
 "C: But read the note: at most one active trip per driver at any moment. That cardinality is the one-trip-per-driver property. The whole design protects one line of this diagram."],
 cap="Conceptual model (Chen): RIDER requests TRIP; TRIP served by DRIVER, one active trip per driver")

S(plain("3.2 · naming and boundaries", "&ldquo;Driver&rdquo; is three things at three temperatures", table(["Part of a driver", "Changes", "Owner and store", "Here?"], [
  ["<b>profile</b>: name, licence, vehicle", "monthly", "onboarding; its own database", "out of scope"],
  ["<b>state</b>: available · offered · on trip", "per trip; <b>contended</b>", "matching; PostgreSQL row", "<b>yes: <code>driver_state</code></b>"],
  ["<b>position</b>: lat, lng, time", "every 4 s; 1.25 M/s", "location index; RAM", "<b>yes: in memory</b>"]], "bt sm") +
  line("So the table is <code>driver_state</code>, not <code>driver</code>: the name says it is operational state, not identity.", "a")), [
 "C: Before any table, a naming question. Driver is really three things, at three temperatures.", P,
 "C: The profile: name, licence, vehicle. Cold, changes monthly, owned by onboarding. Out of our scope.", P,
 "C: The state: available, offered, on a trip. Warm, durable, and contended. This is the row the one-trip-per-driver rule is enforced on.", P,
 "C: The position: hot, one point two five million writes a second, lossy. In memory, not a table.", P,
 "C: So the table is called driver state, not driver. The name tells the next engineer this row is operational state, not identity, and keeps profile columns out of the hottest row we have."])

# ═════════ 3.3 · the physical model, column group by column group ═════════
subchapter("3.3", "The physical model", ["N: Three point three: the same physical model, built a few columns at a time. Each column appears with the reason it exists, and not before."])

stage("3.3 · physical · trip", "trip: each column group tied to a step of a journey", "erd-3a", [
 "C: The trip table, built from the FR2 journey.", P,
 "C: Its identity: trip ID.", P,
 "C: Who asked, and where from: rider ID and pickup. That's FR2.", P,
 "C: The client key, unique together with the rider ID. That's the Idempotency-Key from the POST: a retried tap hits the unique key and returns the same trip.", P,
 "C: And the state: matching, offered, accepted, on trip. The lifecycle is two slides on."],
 cap="Physical model, step 1: trip (identity, the FR2 fields, the idempotency key, the lifecycle state)")

stage("3.3 · physical · driver state", "driver_state, the assignment, and positions in memory", "erd-3b", [
 "C: Now the driver side, built on the same picture: the trip stays where it is.", P,
 "C: The driver state table: driver ID and state. This is the contended row.", P,
 "C: The assignment, on both sides: the trip's driver ID, and the driver's current trip ID. The one-active-trip rule lives in these two columns.", P,
 "C: City ID, indexed, because clarification four made cities independent: every query and every claim is per city.", P,
 "C: And the position, in memory: driver ID, the H3 cell, latitude, longitude, and when it was seen, for the twelve-second freshness rule. Not a table on disk: a map in RAM per city."],
 cap="Physical model, step 2: driver_state, the assignment columns, the city index, and the in-memory position entry")

S(dia("3.3 · the trip's lifecycle", "What the state column can hold, from the FRs alone", "state-trip-v1",
      cap="The trip lifecycle as the requirements define it: matching, offered, accepted, on trip; a decline returns to matching"), [
 "C: The state column's lifecycle, from the requirements alone.", P,
 "C: A request starts in matching.", "[+2]",
 "C: A driver is chosen: offered.", "[+2]",
 "C: The driver accepts.", "[+2]",
 "C: The driver arrives: on trip, handed to the trip lifecycle.", P,
 "C: And a decline goes back to matching.",
 "N: Notice what is not here: no version, no lease, no offer table, no expiry. Each of those answers a failure we haven't met yet. They arrive in the challenge that needs them."])
