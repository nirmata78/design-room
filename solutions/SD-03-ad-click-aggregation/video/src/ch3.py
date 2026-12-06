from dsl import *
P = "[+]"

# ───────────────────────── 3 · API contracts and the data model, derived (GUIDELINES §3.4, §3.5) ─────────────────────────
chapter(3, "API and data model", 2, "Journeys → contracts → entities → columns, one step at a time", [
 "C: Chapter three. I won't write a finished API and finished tables. I'll walk each requirement as a journey, let the endpoint fall out of it, and add each field only when something needs it. Then the entities, their names, and the columns, a few at a time."])

# ═════════ 3.1 · journeys → API ═════════
subchapter("3.1", "Journeys → API", ["N: Three point one: one journey per functional requirement. Watch what is known at each step; that decides the contract."])

# ── FR1 · record ──
stage("3.1 · journey for FR1", "An impression, from the phone to an acknowledgement", "j-record", [
 "C: FR1 first, because everything else is derived from it. An impression happens on a phone.", P,
 "C: What does the SDK know at that moment? The ID it mints right then, a UUID version seven, time-ordered. The type, the ad, for a click the impression it came from, and its own clock.", P,
 "C: It sends a batch of up to five hundred. Thirty million events a second as single requests would be thirty million TLS round trips; batches make it sixty thousand.", P,
 "C: The collector knows more: the server time, and its own ID. And it looks the campaign up from the ad. The client never says who pays.", P,
 "C: It appends the batch to the log, keyed by event ID, waiting for every in-sync replica.", P,
 "C: The log acknowledges: two zones have it.", P,
 f"C: Only then does the SDK get a two-oh-two. That's {ps('S1')}'s first half: never lost.", P,
 "C: And if no answer comes, the SDK sends the same batch again, with the same IDs. That's the second half's problem, and challenge two."],
 cap="Journey FR1: the SDK mints the ID; the collector answers only after the log has the batch")

api_build("3.1 · API for FR1", "POST /v1/events, one field at a time", "POST /v1/events", [
  ("POST /v1/events\nAuthorization: SDK-Key ak_…", ("FR1",)),
  ('{"events": [{', ("FR1",)),
  ('  "event_id": "0190f3c2-7d1e-7a4b-…",', ("S1",)),
  ('  "type": "click",', ("FR3",)),
  ('  "impression_id": "0190f3c1-0b9a-…",', ("S1",)),
  ('  "ad_id": 77, "device_hash": "9f2c…",', ("FR2",)),
  ('  "client_ts": "2026-11-22T14:05:07Z"}]}', ("S2",)),
  ('202 Accepted  {"accepted": 500}', ("FR1",))], [
 "C: The endpoint falls out of the journey, field by field.", P,
 "C: A POST of a batch, authenticated by the app's SDK key.", P,
 "C: A list of events.", P,
 f"C: The event ID, minted by the SDK when the event happens, not when it's sent. So a retry carries the same ID. That one field is what makes {ps('S1')} possible at all.", P,
 "C: The type: impression or click. Only clicks are billed, so FR3 needs it.", P,
 "C: For a click, the impression it came from. Two clicks on one impression are two events but one billable click. Count-once again, at the business level.", P,
 "C: The ad, which every count is grouped by. And a hashed device ID, only for the approximate unique reach on the dashboard. Hashed, never raw.", P,
 f"C: And the client's time, kept exactly as the client said it. The pipeline decides later how much to trust it. That's for {ps('S2')}: the right hour.", P,
 "C: The answer: two-oh-two, accepted, and only after the log has acknowledged. Asynchronous, because counting happens later; but durable, because the acknowledgement is a promise."])

S(plain("3.1 · the field audit", "What is not in the request, and why I say it out loud", cards(
  ("red", "campaign_id, advertiser", "Looked up from the ad by the collector. A client must never say who pays."),
  ("red", "price", "From the rate card, at billing time, versioned. A price from a phone is a price an attacker sets."),
  ("red", "server_ts", "Stamped by the collector. A client cannot know when we received it."),
  ("red", "a raw device ID", "Reach needs uniqueness, not identity: a hash is enough, and it keeps us out of privacy trouble."), cols=2)), [
 "C: And the fields I leave out, said aloud, because an interviewer will ask.", P,
 "C: The campaign and the advertiser. The collector looks them up from the ad. A client must never say who pays.", P,
 "C: The price. It comes from the rate card at billing time, versioned. A price that comes from a phone is a price an attacker sets.", P,
 "C: The server time. The collector stamps it; the client can't know it.", P,
 "C: And a raw device ID. Reach needs uniqueness, not identity. A hash is enough.",
 "N: A field with no requirement behind it is a question the interviewer gets to ask you. Cut it first."])

# ── FR2 · live ──
stage("3.1 · journey for FR2", "An advertiser opens the dashboard", "j-live", [
 "C: FR2. An advertiser opens a dashboard.", P,
 "C: What's known: the campaign, the time range, and the step, a minute.", P,
 "C: The page asks the reporting API.", P,
 "C: The API reads the minute rows, the latest version of each.", P,
 "C: Sixty rows come back, the newest from a few seconds ago.", P,
 "C: The page gets the rows, an as-of time, and a flag: provisional.", P,
 "C: And it asks again every ten seconds. Ten-second freshness doesn't need a push channel: thousands of dashboards polling every ten seconds is a few hundred reads a second, which the store doesn't notice."],
 cap="Journey FR2: a synchronous read of minute rows, labelled provisional")

api_build("3.1 · API for FR2", "GET …/live: one read, labelled for what it is", "GET /v1/campaigns/{id}/live", [
  ("GET /v1/campaigns/42/live?from=…&step=1m", ("FR2",)),
  ('200 OK\n{"rows": [["20:14", 1318, 9, 4500],', ("FR2",)),
  ('  …], "reach_approx": 412000,', ("FR2",)),
  (' "as_of": "2026-11-22T20:14:06Z",', ("L2",)),
  (' "provisional": true}', ("FR2", "pacing"))], [
 "C: The contract for the dashboard.", P,
 "C: A GET, synchronous: the ten-second target fits inside one request.", P,
 "C: Rows by minute: impressions, clicks, and spend in micros.", P,
 "C: Reach, approximate, and the field name says so.", P,
 f"C: As-of: the time of the newest data behind this answer. It's how a page can say how fresh it is: {ps('L2')}.", P,
 "C: And provisional: true. The dashboard says what it is. Budget pacing reads this same endpoint, and must know it's acting on a preview."])

# ── FR3 · bill ──
stage("3.1 · journey for FR3", "Invoicing pulls October's final hours", "j-bill", [
 "C: FR3. Invoicing pulls final hours.", P,
 "C: What's known: the advertiser and the month. It runs once a day.", P,
 "C: It asks the reporting API.", P,
 "C: The API reads the billing tables, the latest version of each hour.", P,
 "C: Hour, version, cost, and the ID of the manifest that produced it.", P,
 "C: Marked final, in integers. Money is never a float.", P,
 "C: And if an hour is re-billed later, invoicing learns about it as an adjustment. That's FR4."],
 cap="Journey FR3: a daily pull of final hours, each with its version and manifest")

api_build("3.1 · API for FR3", "GET /v1/billing/hours: final, versioned, traceable", "GET /v1/billing/hours", [
  ("GET /v1/billing/hours\n    ?advertiser=7&month=2026-10", ("FR3", "invoicing")),
  ('200 OK\n{"hours": [{"campaign_id": 42,\n  "ad_id": 77,', ("FR3",)),
  ('  "hour": "2026-10-04T13:00Z", "version": 1,', ("FR3", "S2")),
  ('  "clicks": 81204,\n  "cost_micros": 40602000000,', ("FR3",)),
  ('  "manifest_id": "m-5e1…", "final": true}]}', ("S3",))], [
 "C: The contract for invoicing.", P,
 "C: A GET per advertiser and month.", P,
 "C: Per campaign and ad.", P,
 f"C: The hour, and its version. The hour is the event hour, never the arrival hour: {ps('S2')}.", P,
 "C: Clicks, and the cost in integer micros.", P,
 f"C: And the manifest ID: the record of exactly what this number was computed from. When an advertiser disputes a line, that ID is how we answer. {ps('S3')}."])

# ── FR4 · correct ──
stage("3.1 · journey for FR4", "Fraud invalidates clicks after the invoice", "j-correct", [
 "C: FR4. The fraud system finds a botnet.", P,
 "C: It knows three point one million click IDs, and each one's hour.", P,
 "C: It appends invalidations to a topic. Not an HTTP call: it may send millions, at any time, and nothing should wait.", P,
 "C: Append only. Nothing is deleted, ever.", P,
 "C: The billing job consumes them and queues those hours for a re-run.", P,
 "C: The bill changes as a new version, never an edit. Challenge five."],
 cap="Journey FR4: invalidations are events on an append-only topic")

api_build("3.1 · contract for FR4", "fraud.invalidations: an event, not a call", "topic fraud.invalidations", [
  ("topic fraud.invalidations  (key = event_id)", ("FR4",)),
  ('{"event_id": "0190f3c2-…",', ("FR4",)),
  (' "hour": "2026-10-04T13:00Z",', ("FR4",)),
  (' "reason": "botnet-17", "rule_version": 12}', ("S3",))], [
 "C: The contract for corrections is not an endpoint.", P,
 "C: It's a message on a topic, keyed by event ID.", P,
 "C: Which event.", P,
 "C: Its hour, so the billing job knows which hour to re-run without looking the event up.", P,
 f"C: And why: a reason and the version of the fraud rule that flagged it. A re-run's manifest records which invalidations it used: {ps('S3')}."],
 lang="json", label="event")

S(plain("3.1 · all interfaces", "Four contracts, each tagged with its requirement", table(["Interface", "Serves", "Sync?", "Says what it is"], [
  ["<code>POST /v1/events</code>", "FR1", "202 after the log ack", "<code>event_id</code> minted at the source"],
  ["<code>GET /v1/campaigns/{id}/live</code>", "FR2", "synchronous, polled 10 s", "<code>as_of</code>, <code>provisional: true</code>"],
  ["<code>GET /v1/billing/hours</code>", "FR3", "daily pull", "<code>version</code>, <code>manifest_id</code>, <code>final</code>"],
  ["topic <code>fraud.invalidations</code>", "FR4", "async, append only", "<code>reason</code>, <code>rule_version</code>"]], "bt xs mx")), [
 "C: All four contracts together.", P,
 "C: Record: accepted after the log has it, with an ID from the source.", P,
 "C: Live: synchronous, polled, labelled provisional.", P,
 "C: Bill: a daily pull, every hour versioned and traceable.", P,
 "C: Correct: an append-only topic. Every response says which kind of number it is."])

# ═════════ 3.2 · entities and names ═════════
subchapter("3.2", "Entities and names", ["N: Three point two: which things the journeys talk about, how they relate, and why each is called what it is."])

stage("3.2 · conceptual model", "Four entities, three relationships, one protected cardinality", "erd-concept", [
 "C: The journeys talk about four things. Identity only, for now.", P,
 "C: An impression, identified by its event ID.", P,
 "C: A click, identified by its own event ID.", P,
 "C: A click is on an impression. Many clicks can arrive on one impression: a double tap, a retry, a bot.", P,
 "C: An ad, by its ID.", P,
 "C: Every impression is of exactly one ad.", P,
 "C: A campaign.", P,
 "C: Every ad is in one campaign.", P,
 f"C: And the note is the point. Many clicks may arrive on one impression, but it bills at most one. That cardinality is {ps('S1')}, written as data. Everything in chapter four protects that one line."],
 cap="Conceptual model (Chen): CLICK on IMPRESSION (N:1), IMPRESSION of AD, AD in CAMPAIGN; an impression bills at most one click")

S(plain("3.2 · naming and boundaries", "“The count” is three things, in three places", table(["Name", "What it is", "Changes", "Store"], [
  ["<b><code>live_minute</code></b>", "the provisional count of one ad-minute", "replaced by a newer version", "the live store"],
  ["<b><code>billing_hour</code></b>, version n", "the final count of one ad-hour, as billed", "never: a correction is version n + 1", "the billing tables"],
  ["<b><code>adjustment</code></b>", "version n + 1 minus what was invoiced", "appended", "the billing tables"]], "bt sm") +
  line("And “hour” always means the hour the event happened, never the hour it arrived.", "a")), [
 "C: Before any table, a naming question. “The count” is really three things, in three places, and giving them one name is how bills get edited.", P,
 "C: Live minute: the provisional count of one ad for one minute. A newer version replaces it.", P,
 "C: Billing hour, version n: the final count of one ad for one hour, as billed. Never changed. A correction is the next version.", P,
 "C: And an adjustment: the next version minus what was invoiced. Appended.", P,
 "C: One more definition I'd say aloud: hour always means the hour the event happened. Never the hour it arrived. That's primer B, written into the schema."])

# ═════════ 3.3 · the physical model, column group by column group ═════════
subchapter("3.3", "The physical model", ["N: Three point three: one physical model, built a few columns at a time. Each column appears with the reason it exists, and not before."])

stage("3.3 · physical · events", "events: one row per event, from the FR1 journey", "erd-3a", [
 "C: The events table first, straight from the FR1 journey. It lives in the lake.", P,
 "C: Its identity: the event ID, the type, and for clicks the impression ID. Those three are everything count-once needs.", P,
 "C: What it counts by: the ad, and the hashed device for reach.", P,
 "C: And both clocks from the journey: the client's time, as sent, and the server's time, as stamped. Two columns, on purpose: the raw evidence. Which one decides the hour is a rule we'll write in challenge three, and it will add columns then."],
 cap="Physical model, step 1: events (identity, what it counts by, both clocks)")

stage("3.3 · physical · the bill", "billing_hour and its manifest, from the FR3 journey", "erd-3b", [
 "C: Now the bill, from the FR3 journey.", P,
 "C: Billing hour, keyed by campaign, ad and hour.", P,
 "C: And version, in the key. A correction adds a row; no row is updated.", P,
 "C: The totals: impressions, clicks, and cost in integer micros.", P,
 "C: And the manifest it points to: the events snapshot it read, the rate card version, and the digest of the job's container image. Re-run that image on that snapshot and you get this row again. That's reproducible, as a table."],
 cap="Physical model, step 2: billing_hour (key, version, totals) and the manifest of what it read")

S(dia("3.3 · the life of one billing hour", "What the FRs need an hour's state to be", "state-hour-v1",
      cap="The billing hour's lifecycle from the FRs: open, final version 1, and later versions"), [
 "C: The lifecycle the requirements need, and only that.", P,
 "C: An hour starts open: only provisional numbers exist.", "[+2]",
 "C: At the cutoff it becomes final, version one. That's what is invoiced.", "[+2]",
 "C: And a correction makes it version two, then three, as many as needed. Never back to open, never edited.",
 "N: Notice what isn't here yet: no live table, no version on the minute rows, no shard column, no invalidations. Each answers a failure we haven't met. They arrive in the challenge that needs them."])
