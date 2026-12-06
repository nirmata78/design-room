from dsl import *
P = "[+]"

# ───────────────────────── 3 · API contracts and the data model, derived (§3.4, §3.5) ─────────────────────────
chapter(3, "API and data model", 2, "Journeys → wire frames → entities → physical columns, one group at a time", [
 "C: Chapter three. Instead of dumping a finished API and seven tables, I will walk each core requirement as a journey, derive each wire frame field by field, cut unneeded fields aloud, and then build the data model from conceptual entities to physical column groups."])

# ═════════ 3.1 · Journeys → API ═════════
subchapter("3.1", "Journeys → API", ["N: Three point one: one journey per core functional requirement. Notice what is known at each hop; that decides every field."])

stage("3.1 · journey for FR1 (Send)", "Alice sends a message: what the phone knows and when the ✓ appears", "seq-j1-send", [
 "C: FR1 first: sending a message.", P,
 "C: Alice's phone knows the conversation ID, a locally minted client message ID, and the text body. It sends a SEND frame over its already-open WebSocket.", P,
 "C: The chat gateway authenticates the session and forwards the frame over gRPC to the message service.", P,
 "C: The message service assigns sequence forty-two and appends the row durably to ScyllaDB with LOCAL_QUORUM.", P,
 "C: ScyllaDB confirms the durable write.", P,
 "C: Only now does the message service return ACK with sequence forty-two and the server timestamp.", P,
 "C: The gateway delivers ACK to Alice's phone, and the UI turns from pending to a single check mark. Never before durable storage."],
 cap="Journey FR1: durable store-before-ACK over an existing WebSocket")

api_build("3.1 · API for FR1 (SEND / ACK)", "WebSocket SEND and ACK frames, one field at a time", "WS SEND / ACK", [
  ('→ SEND { "conv_id": "c-700",', ("FR1",)),
  ('         "client_msg_id": "m-91",', ("S2",)),
  ('         "body": "Dinner at 7?" }', ("FR1",)),
  ('← ACK  { "client_msg_id": "m-91",', ("S2",)),
  ('         "seq": 42, "status": "sent",', ("S3", "S1")),
  ('         "server_ts": 1733432400120 }', ("FR5",))], [
 "C: Why WebSocket frames instead of an HTTP POST? We already keep a hundred million persistent sockets open for delivery, so reusing the socket avoids one million HTTP setups a second.", P,
 "C: Conv ID identifies the 1:1 or group conversation for FR1. Notice there is no sender ID in the payload: the gateway attaches it from the authenticated session.", P,
 f"C: Client message ID is minted by the phone before sending, for {ps('S2')}, so retries on flaky mobile networks never create duplicates.", P,
 "C: Body is the UTF-8 text payload for FR1.", P,
 f"C: In the ACK, we echo client message ID so the phone matches the pending bubble to its durable record ({ps('S2')}).", P,
 f"C: Seq forty-two is the server-assigned order ({ps('S3')}), and status sent means {ps('S1')} holds.", P,
 "C: Server timestamp supports FR5 display and history bucketing — never ordering."], label="json", lang="pseudo")

stage("3.1 · journey for FR2 & FR3 (Deliver & Sync)", "Online push and offline cursor sync share the exact same log", "seq-j2-deliver-sync", [
 "C: FR2 and FR3 together: online delivery and offline catch-up.", P,
 "C: When Bob's phone is online, the gateway pushes a MSG frame with sequence forty-two directly down his WebSocket.", P,
 "C: The phone persists it locally and replies with a cumulative DELIVERED receipt up to sequence forty-two.", P,
 "C: Meanwhile, Bob's laptop was asleep for two hours at cursor forty-one.", P,
 "C: When the laptop reconnects, it sends SYNC with its device ID and its map of conversation cursors.", P,
 "C: The server reads messages in c-seven-hundred where sequence is greater than forty-one,", P,
 "C: and streams forty-two, forty-three, and forty-four in order, followed by LIVE. Both devices converge."],
 cap="Journey FR2 & FR3: live MSG push vs cursor-based SYNC catch-up")

api_build("3.1 · API for FR2 & FR3 (MSG / SYNC)", "Live MSG push and cursor-delta SYNC frame", "WS MSG / SYNC", [
  ('← MSG  { "conv_id": "c-700", "seq": 42,', ("FR2", "S3")),
  ('         "sender_id": "u-alice",\n         "body": "Dinner at 7?",', ("FR2",)),
  ('         "server_ts": 1733432400120 }', ("FR5",)),
  ('→ SYNC { "device_id": "d-2",', ("FR3",)),
  ('         "cursors": { "c-700": 41 } }', ("FR3", "L2")),
  ('← MSG… (seq 42..44) then ← LIVE', ("FR3", "L2"))], [
 "C: Now the MSG and SYNC contracts, field by field.", P,
 f"C: MSG carries conversation ID and sequence forty-two so every device places it in the exact same order ({ps('S3')}).", P,
 "C: Sender ID and body render the bubble for FR2.", P,
 "C: Server timestamp renders the display time for FR5.", P,
 "C: On reconnect, SYNC carries device ID so the server tracks up to five devices independently for FR3.", P,
 f"C: Cursors carries the last sequence number this device persisted per conversation — the delta that satisfies {ps('L2')} without replaying full history.", P,
 "C: The server streams every missed MSG in order and ends with LIVE to switch back to real-time push."], label="json", lang="pseudo")

stage("3.1 · journey for FR4 & FR5 (Receipts & History)", "Cumulative receipts over WS; cold history over cacheable REST", "seq-j3-receipt-hist", [
 "C: FR4 and FR5: receipts and cold history.", P,
 "C: When Bob opens the chat, his phone sends a single READ receipt with up-to-sequence forty-four — covering forty-two, forty-three, and forty-four in one frame.", P,
 "C: The gateway routes it to the receipt and sync service, off the message write path.", P,
 "C: The service advances Bob's read cursor in ScyllaDB and notifies Alice in 1:1 chats.", P,
 "C: When Bob scrolls up past his local cache,", P,
 "C: the app calls REST GET on conversations messages with before-sequence forty-one and limit fifty,", P,
 "C: and gets back a page of fifty older messages plus the next cursor. Cold history stays off the live WebSocket lane."],
 cap="Journey FR4 & FR5: cumulative WS RECEIPT vs REST history pagination")

api_build("3.1 · API for FR4 & FR5 (RECEIPT & REST)", "Cumulative RECEIPT frame and paginated REST history", "WS RECEIPT + REST GET", [
  ('→ RECEIPT { "conv_id": "c-700",\n            "type": "read",', ("FR4",)),
  ('            "up_to_seq": 44 }', ("FR4",)),
  ('GET /v1/conversations/{id}/messages', ("FR5",)),
  ('    ?before_seq=41&limit=50', ("FR5",)),
  ('HTTP/1.1 200 OK', ("FR5",)),
  ('{ "items": [ … ],\n  "next_before_seq": 1 }', ("FR5",))], [
 "C: Receipts and history split cleanly across WebSocket and REST.", P,
 "C: RECEIPT names the conversation and whether it is delivered or read for FR4.", P,
 "C: Up-to-sequence is a single cumulative watermark: one frame acknowledges a hundred messages.", P,
 "C: Cold history uses REST GET on the conversation's messages resource for FR5 — stateless, cacheable, and isolated from live WebSocket traffic.", P,
 "C: Keyset pagination via before-sequence and limit maps straight to a sequential ScyllaDB range scan, avoiding offset scans.", P,
 "C: HTTP two-hundred OK returns immediately,", P,
 "C: with the page of messages and the next cursor token."], label="http", lang="pseudo")

S(plain("3.1 · the field audit", "Three fields cut aloud before writing a line of code", cards(
  ("red", "client_ts (on SEND)", "Client clocks skew and users change them. Ordering by client time breaks " + pid("S3") + "."),
  ("red", "recipient_ids[] (on SEND)", "The server owns group membership; trusting a client list leaks messages or desyncs stale rosters."),
  ("red", "per_msg_receipt_list (on MSG)", "Embedding 1,000 reader IDs on every message frame explodes payload size by 1,000× in groups."),
  cols=3)), [
 "C: Three fields I explicitly cut aloud, because interviewers test for them.", P,
 f"C: First, client timestamp on SEND: phones have skewed clocks and users can change them. Ordering by client time breaks {ps('S3')}.", P,
 "C: Second, a recipient IDs array on SEND: the server owns group membership. Trusting a client roster leaks messages or misses newly added members.", P,
 "C: Third, an inline list of readers on MSG: in a thousand-member group, that explodes frame size a thousandfold."])

S(plain("3.1 · all interfaces", "The complete v1 surface across live WebSocket frames and REST", table(["Interface", "Transport", "Purpose", "Serves"], [
  ["<code>SEND</code> / <code>ACK</code>", "WS", "Durable sequenced append; idempotent", "FR1 · " + pid("S1") + " · " + pid("S2")],
  ["<code>MSG</code>", "WS", "Live push of sequenced message", "FR2 · " + pid("L1")],
  ["<code>SYNC</code> / <code>LIVE</code>", "WS", "Cursor-delta catch-up on reconnect", "FR3 · " + pid("L2")],
  ["<code>RECEIPT</code>", "WS", "Cumulative delivered/read watermark", "FR4"],
  ["<code>GET /v1/…/messages</code>", "REST", "Keyset cold history (<code>before_seq</code>)", "FR5"],
  ["<code>GET /v1/search?q=…</code>", "REST", "Async per-user message search", "FR5"]], "bt xs")), [
 "C: Here is the complete interface table at the end of section three point one.", P,
 "C: SEND and ACK handle durable, idempotent writes for FR1.", P,
 "C: MSG pushes live messages to online devices for FR2.", P,
 "C: SYNC and LIVE catch up missed messages by cursor for FR3.", P,
 "C: RECEIPT advances cumulative delivered and read watermarks for FR4.", P,
 "C: REST GET messages paginates cold history for FR5.", P,
 "C: And REST GET search queries the async per-user search index for FR5."])

# ═════════ 3.2 · Entities and names ═════════
subchapter("3.2", "Entities and names", ["N: Three point two: the conceptual entities, their cardinalities, and why three non-obvious boundaries earn their own names."])

stage("3.2 · conceptual model (Chen)", "Five entities: one ordered conversation log, one cursor per device", "erd-concept", [
 "C: The conceptual model, identity only.", P,
 "C: User, identified by user ID.", P,
 "C: Conversation, identified by conversation ID — uniform for 1:1 and groups.", P,
 "C: Many-to-many membership, capped at one thousand users per group.", P,
 "C: Message, the hinge entity, identified by sequence number inside its conversation.", P,
 f"C: One conversation appends many messages in a strict total order — that cardinality is {ps('S3')}.", P,
 "C: Device, owned one-to-many by a user, up to five devices.", P,
 "C: Ownership ties each phone or laptop to its user.", P,
 "C: Cursor, tracking delivered and read sequence numbers.", P,
 "C: Each device tracks one cursor per active conversation,", P,
 "C: linking that device's progress to the shared conversation log.", P,
 f"C: Every conversation appends messages in one strict sequence order — {ps('S3')}."],
 cap="Conceptual Chen ERD: Conversation 1:N Message (ordered) + per-Device Cursor")

S(plain("3.2 · naming and boundaries", "Why these three entities are split, and why each earns its name", cards(
  ("blue", "DeviceCursor vs Message", "<b>Immutable vs hot mutable.</b> Messages are append-only history (21.6 PB); cursors are small, frequently overwritten pointers per device."),
  ("amber", "InboxIndex vs Conversation", "<b>Per-user 'what changed' vs shared log.</b> A user may belong to 500 chats; <code>inbox_index</code> lists only chats updated since last <code>SYNC</code>."),
  ("green", "SessionRegistry (soft state)", "<b>Ephemeral routing, never truth.</b> Lives in Redis with a 60 s TTL refreshed by 30 s heartbeats; losing it never loses a message."),
  cols=3)), [
 "C: Three non-obvious boundaries that deserve explicit names.", P,
 "C: First, DeviceCursor is separate from Message. Messages are immutable append-only history totaling twenty-one petabytes; cursors are tiny, hot mutable pointers overwritten every time a device receives or reads a message.", P,
 "C: Second, InboxIndex is separate from Conversation. A user can belong to five hundred chats; when they reconnect, the inbox index answers 'which ten conversations changed since Tuesday?' without scanning five hundred logs.", P,
 "C: Third, SessionRegistry is deliberately ephemeral soft state in Redis with a sixty-second TTL. It only optimizes where to push; losing it falls back cleanly to push notifications and cursor sync."])

# ═════════ 3.3 · Physical model, column group by column group ═════════
subchapter("3.3", "Physical model", ["N: Three point three: the physical tables in ScyllaDB and Redis, built one column group at a time. Columns needed by challenges arrive in chapter four."])

stage("3.3 · physical model · step 1 (3a)", "Conversations and the hinge table: messages keyed by (conv_id, seq)", "erd-3a", [
 "C: Step one of the physical model: what FR1 and FR5 require right now.", P,
 "C: Conversations holds conversation ID, type — direct or group — member count, and creation time.", P,
 "C: Messages is the hinge table, partitioned by conversation ID and clustered by sequence number descending so newest messages and cursor scans are sequential SSTable reads.", P,
 "C: Sender ID, text body, and server timestamp complete the baseline row.", P,
 "C: Conversations relates one-to-many to messages on conversation ID. Notice there is no client message ID, no edit timestamp, and no sequencer table yet — those arrive in chapter four when their challenges force them."],
 cap="Physical ERD stage 3a: conversations + messages partitioned by conv_id, clustered by seq DESC")

stage("3.3 · physical model · step 2 (3b)", "Per-device cursors in ScyllaDB + ephemeral session routing in Redis", "erd-3b", [
 "C: Step two: what FR2, FR3, and FR4 require.", P,
 "C: Device cursors is keyed by user ID, device ID, and conversation ID, storing delivered sequence and read sequence. Five devices for one user converge independently.", P,
 "C: Session registry lives in Redis, mapping user ID and device ID to gateway ID with a sixty-second TTL refreshed by gateway heartbeats."],
 cap="Physical ERD stage 3b: device_cursors (durable) + session_registry (Redis 60 s TTL)")

stage("3.3 · message lifecycle", "Four states driven strictly by the functional requirements", "state-lifecycle", [
 "C: Finally, the message lifecycle state machine.", P,
 "C: A message starts Pending locally on the sender's phone with its client message ID.", P,
 "C: Once the server returns a quorum ACK with sequence number,", P,
 "C: it transitions to Sent — single check mark.", P,
 "C: When a recipient's device receives the live MSG or catches up via SYNC,", P,
 "C: it advances to Delivered — double check.", P,
 "C: When the user opens the chat and sends READ up-to-sequence,", P,
 "C: it reaches Read.", P,
 "C: If the ACK is lost before reaching the phone, it enters Retry,", P,
 "C: triggered by the client timeout,", P,
 "C: and retries Pending with the exact same client message ID."],
 cap="Message lifecycle: Pending -> Sent (✓) -> Delivered (✓✓) -> Read (✓✓ blue)")
