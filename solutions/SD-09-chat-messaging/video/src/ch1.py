from dsl import *
P = "[+]"

# ───────────────────────── 0 · title slide ─────────────────────────
title_slide(
    "SD-09 · Staff L6/L7 Reference Solution",
    "Chat & Messaging: 1:1 and Groups",
    ["1 B users", "100 M WebSockets", "1 M msg/s peak", "Groups ≤ 1,000", "p99 < 500 ms"],
    "Start from the mailbox, not the socket — durable sequenced log + per-device cursors.",
    ["V: Design a chat and messaging system for a billion users, one-to-one and groups, with delivery and read receipts and offline sync. "
     "This is the Staff-level reference solution, derived step by step from the prompt to the final architecture."],
)

# ───────────────────────── 1 · prompt, clarifying Q&A and C4 context ─────────────────────────
chapter(1, "Prompt, questions and context", 0, "Scope, scale, properties, C4 context, and the mailbox-cursor model", [
 "C: Chapter one. Before drawing a single box, I will lock the scale, ask five clarifying questions, state the safety and liveness properties, draw the system context, and introduce the mailbox-cursor model the whole design rests on."])

S(plain("Before you watch", "What this video assumes, and what it derives from scratch", cards(
  ("blue", "Assumed", "C4 diagrams, WebSockets versus HTTP, Kafka partitioned logs, Raft leader election, wide-column stores like ScyllaDB or Cassandra, and Redis TTL keys."),
  ("green", "Explained here", "<b>Mailbox-first cursor sync</b> at the end of chapter 1 (see <code>theory/09-real-time-and-connections.md</code>), and <b>partitioned Raft sequencing with dedup-before-numbering</b> in challenge 1 (<code>theory/06</code> and <code>07</code>)."),
  cols=2)), [
 "C: A quick note on prerequisites before we start.", P,
 "C: Assumed: you know C4 diagrams, how WebSockets differ from HTTP, Kafka partitioned logs, basic Raft leader election, wide-column stores like ScyllaDB, and Redis TTL keys.", P,
 "C: Explained here: mailbox-first cursor sync at the end of this chapter, and partitioned Raft sequencing with dedup-before-numbering in challenge one. Both are linked in the theory chapters."])

qs("The prompt", "Design a messaging system — one-to-one and group chats, for a billion users, with delivery and read receipts and support for clients that go offline.", [
 "I: Design a messaging system — one-to-one and group chats, for a billion users, with delivery and read receipts and support for clients that go offline."])

S(dia("Why this is harder than it looks", "Three numbers that break a socket-first design", "fig-hook",
      cap="Hook: 100 M sockets, 1 M msg/s, and the 100 M/s group receipt trap"), [
 "C: Before asking a question, look at why chat breaks naive designs. One hundred million open WebSockets mean two terabytes of socket memory and half a million dropped users whenever one gateway dies. "
 "One million messages a second means twenty-one petabytes over five years, with zero loss after sent. "
 "And in a thousand-member group, naive read receipts explode to a hundred million frames a second — one hundred times the entire platform's message rate. "
 "The whole design is about starting from the mailbox, not the socket."])

S(plain("What this question grades", "Five axes that separate a weak chat answer from a Staff answer", table(["Axis", "Weak signal", "Strong Staff signal"], [
  ["Requirements", "1:1 sockets only; skips groups & devices", "100 M sockets, 5 devices, 1,000-member groups"],
  ["Correctness", "Push first, write async; client clocks", "Store-before-ACK; server <code>seq</code>; <code>client_msg_id</code>"],
  ["Trade-offs", "1,000 inbox copies; broadcast receipts", "Shared log + inbox index + aggregated receipts"],
  ["Depth", "Names Kafka/Redis without failure paths", "Raft failover, lost ACK, reconnect storm, versioning"],
  ["Operations", "HTTP 5xx and gateway CPU only", "Synthetic E2E probes + hot/cold tiering"]], "bt xs") +
  line("Rule all round: <b>never acknowledge a send before it is durably sequenced</b>.", "")), [
 "N: Five axes the panel grades on this question, one at a time.", P,
 "N: Requirements. Weak: treats it as a 1:1 WebSocket demo. Strong: locks a hundred million sockets, five devices per user, thousand-member groups, and indefinite history.", P,
 "N: Correctness. Weak: pushes to the socket first and orders by client timestamps. Strong: durable store before ACK, server-assigned sequence numbers, and idempotent client message IDs.", P,
 "N: Trade-offs. Weak: copies messages into a thousand inboxes and broadcasts every read receipt. Strong: shared conversation log, inbox change index, and aggregated receipts.", P,
 "N: Depth. Weak: drops product names. Strong: walks Raft failover, lost-ACK dedup, reconnect storms, and slow-updating clients.", P,
 "N: Operations. Weak: watches CPU and 5xx only. Strong: synthetic probe devices measuring end-to-end latency and zero loss.", P,
 "C: The one rule I keep all round: never acknowledge a send before it is durably sequenced."])

key("The core thesis", [
 "<b>Start from the mailbox, not the socket</b>",
 "Append every message durably to its conversation log with a server-assigned <code>seq</code> before returning <code>ACK</code>",
 "Every device catches up by <b>cursor</b> — the WebSocket push only delivers early"], [
 P, "V: Start from the mailbox, not the socket.",
 P, "V: Append every message durably to its conversation log with a server-assigned sequence number before acknowledging the sender.",
 P, "V: Every device then catches up by cursor. The WebSocket push only delivers early — so online, offline, and multi-device become the exact same code path."],
 heading="The one-sentence design thesis")

S(plain("The scale line", "Three anchor numbers we size the whole system from", cards(
  ("blue", "Volume per month", "<b>1 B</b> monthly active users (500 M daily), <b>100 M</b> concurrently connected devices (up to 5 per user), <b>600 B</b> messages/month (~20 B/day, ~230 k msg/s avg)."),
  ("amber", "Total over retention", "Indefinite history, sized for <b>5 years</b>: <b>~36 T</b> messages, ~7.2 PB raw, <b>~21.6 PB</b> at 3× replication (hot recent months on NVMe, older tiered)."),
  ("red", "Peak and its cause", "<b>1 M msg/s</b> peak (~4.3× average, evening rush / New Year's Eve), <b>100 M</b> open WebSockets, and <b>1,000-member groups</b> bursting to <b>100 msg/s</b> with 1,000 readers."),
  cols=3) +
  line("Size for the peak and the hottest group: <b>1 M msg/s</b>, <b>100 M sockets</b>, and <b>1,000 readers per message</b>.", "")), [
 "C: The scale first.", P,
 "C: Volume per month: one billion monthly active users, five hundred million daily, one hundred million concurrently connected devices at up to five per user, and six hundred billion messages a month — about twenty billion a day, or two hundred and thirty thousand a second on average.", P,
 "C: Total over retention: history is kept indefinitely, so I size for five years: thirty-six trillion messages, seven point two petabytes raw, or about twenty-one point six petabytes at three-way replication.", P,
 "C: Peak and its cause: one million messages a second during evening rush or New Year's Eve, one hundred million open WebSockets, and thousand-member groups bursting to a hundred messages a second with a thousand readers per message.", P,
 "C: So I size for the peak and the hottest group: one million messages a second, a hundred million sockets, and a thousand readers per message."])

qs("Clarifying question · 1 of 5", "How many concurrent connections and devices per user?", [
 "C: First clarifying question: how many concurrent connections and how many devices per user?",
 "I: One billion users, one hundred million concurrently connected, up to five devices per user — and all five must converge.",
 "C: That locks a dedicated WebSocket gateway tier and per-device cursors."])

qs("Clarifying question · 2 of 5", "What is the peak message rate and maximum group size?", [
 "C: Second: what is the peak message rate and the maximum group size?",
 "I: One million messages a second at peak, and groups up to one thousand members.",
 "C: A thousand-member group rules out copying messages into a thousand inboxes and forces us to check receipt fan-out."])

qs("Clarifying question · 3 of 5", "Worse to lose an acknowledged message or show a duplicate?", [
 "C: Third: which is worse — losing a message after the sender sees a check mark, or showing a duplicate?",
 "I: Both are unacceptable. Never lose an acknowledged message, never show one twice, and every participant must see the same order.",
 "C: That locks durable store-before-ACK, server-assigned sequence numbers, and idempotent client message IDs."])

qs("Clarifying question · 4 of 5", "Which receipts, and how long is history retained?", [
 "C: Fourth: which receipts do we need, and how long do we keep history?",
 "I: Sent, delivered, and read receipts. Full history kept indefinitely and searchable by the user.",
 "C: That calls for a separate receipt lane, tiered wide-column storage, and an async search index."])

qs("Clarifying question · 5 of 5", "Are media attachments or end-to-end encryption in scope?", [
 "C: Fifth: are media attachments or end-to-end encryption in scope?",
 "I: Text only — media is out. Assume not end-to-end encrypted, but tell me at the end what encryption would change.",
 "C: Understood: server-side search stays in scope, and I will cover the end-to-end encryption delta in follow-ups."])

S(plain("Functional requirements", "Five functional requirements that drive the API and data model",
  table(["FR", "Requirement"], [
    ["<b>FR1 · Send</b>", "Send text to 1:1 or group chat (≤ 1,000 members); durable sent ACK (✓)"],
    ["<b>FR2 · Deliver</b>", "Push real time to online recipients (≤ 5 devices); wake offline via Push"],
    ["<b>FR3 · Sync</b>", "Catch up missed messages in order after offline periods or reconnects"],
    ["<b>FR4 · Receipts</b>", "Track and surface delivered (✓✓) and read (✓✓ blue / count) status"],
    ["<b>FR5 · History</b>", "Paginate older conversation history and search a user's messages"]], "bt sm")), [
 "C: Let me write the five functional requirements down cleanly.", P,
 "C: FR1, Send: send text to a one-to-one or group conversation up to a thousand members and return a durable sent ACK.", P,
 "C: FR2, Deliver: push in real time to online recipients across up to five devices, and wake offline devices via push notifications.", P,
 "C: FR3, Sync: catch up missed messages in exact order after offline periods or reconnects.", P,
 "C: FR4, Receipts: track and show delivered and read status.", P,
 "C: FR5, History: paginate older history and search a user's messages."])

S(plain("Non-functional targets", "Five quantified initial targets that bound the architecture",
  table(["NFR", "Initial target"], [
    ["<b>Online delivery latency</b>", "<b>p99 < 500 ms</b> end-to-end (SEND to online recipient MSG)"],
    ["<b>Send availability</b>", "<b>99.99%</b> (≤ 52 min/year downtime)"],
    ["<b>Durability</b>", "Zero loss after sender receives ACK (✓)"],
    ["<b>Ordering</b>", "Strict per-conversation total order, identical on every device"],
    ["<b>Retention</b>", "Indefinite history (sized for 5 years, ~21.6 PB replicated)"]], "bt sm")), [
 "C: And the five non-functional initial targets.", P,
 "C: Online delivery under five hundred milliseconds at p99.", P,
 "C: Ninety-nine point nine nine percent send availability.", P,
 "C: Zero message loss once the sender receives ACK.", P,
 "C: Strict per-conversation total order on every device.", P,
 "C: And indefinite history retention, sized for five years."])

S(plain("System properties", "Three safety properties and two liveness properties every mechanism will cite", table(["Property", "Invariant"], [
  [pid("S1"), "Once the sender receives <code>ACK</code> (✓), the message is durably replicated and never lost."],
  [pid("S2"), "Retrying <code>SEND</code> with the same <code>client_msg_id</code> never creates a second <code>seq</code>."],
  [pid("S3"), "Every participant and every device sees the exact same <code>seq</code> order."],
  [pid("L1"), "Online recipients receive a sent message within 500 ms p99."],
  [pid("L2"), "Any device reconnecting after seconds or a month catches up every missed message by cursor."]], "bt sm")), [
 "C: I name five formal properties so every mechanism later cites the exact invariant it protects.", P,
 f"V: {ps('S1')}: once the sender receives an ACK, the message is durably replicated and never lost.", P,
 f"V: {ps('S2')}: retrying a send with the same client message ID never creates a second message or a second sequence number.", P,
 f"V: {ps('S3')}: every participant and every device sees the exact same sequence order in a conversation.", P,
 f"C: On liveness: {ps('L1')}: online recipients see the message within five hundred milliseconds at p99.", P,
 f"C: And {ps('L2')}: any device reconnecting after seconds or a month catches up every missed message by cursor."])

S(plain("Scope", "What is inside the boundary, and what we leave out on purpose", cards(
  ("blue", "In scope", "1:1 and group text chat (≤ 1,000 members); up to 5 devices/user; sent, delivered and read receipts; offline cursor sync; indefinite history & search; retroactive edit/delete."),
  ("grey", "Out of scope (on purpose)", "Media/attachments (presigned URLs + CDN), voice/video calls, end-to-end encryption (covered as delta in Ch 6), spam/moderation, Push platform internals (SD-12), online presence (SD-13)."),
  cols=2) +
  line("Explicitly separating <b>online presence (SD-13)</b> keeps noisy typing/online heartbeats out of the durable message path.", "")), [
 "C: Scope boundary.", P,
 "C: In scope: one-to-one and group text chat up to a thousand members, five devices per user, sent, delivered and read receipts, offline cursor sync, indefinite history and search, and retroactive edit and delete.", P,
 "C: Out of scope on purpose: media attachments, voice and video calls, end-to-end encryption which I will revisit as a delta, spam moderation, the push platform internals, and online presence.", P,
 "C: Naming presence as out of scope is deliberate: presence is ephemeral and lossy, whereas messaging is durable and ordered. Conflating them is a classic trap."])

stage("C4 level 1 · system context", "Chat & messaging in its context: persistent WebSockets vs async Push", "c4-context", [
 "C: Before opening any boxes inside the system, here is the C4 system context.", P,
 "C: On the top left, the sender device talks to the system over a persistent WebSocket, sending messages and receiving ACKs.", P,
 "C: In the centre, our chat and messaging system.", P,
 "C: On the bottom left, recipient devices — up to five per user — hold WebSockets for live message pushes, cursor sync, and receipts.", P,
 "C: On the right, the external push platform — APNs and FCM — called asynchronously over HTTPS only to wake offline devices."],
 cap="C4 level-1 system context: persistent WebSockets for live clients; async HTTPS to external Push platform")

# ── Background primer (§3.7): Mailbox-first cursor sync ──
S(dia("Background · mailbox-cursor sync 1 of 2", "One shared conversation log + one cursor per device", "fig-primer-mailbox",
      cap="Primer 1/2: shared sequenced log + per-device cursors unify online, offline, and multi-device"), [
 "C: Before we run numbers, one concept the entire design leans on: mailbox-first cursor sync. "
 "At the top is one shared, append-only conversation log for chat c-seven-hundred: messages forty-one, forty-two, forty-three, forty-four, each with a server-assigned sequence number. "
 "On the bottom left, Bob's phone is online on a WebSocket: it receives sequence forty-four in under five hundred milliseconds and advances its cursor to forty-four. "
 "On the bottom right, Bob's laptop was asleep for two hours at cursor forty-one. When it wakes, it sends SYNC c-seven-hundred forty-one, streams forty-two, forty-three, and forty-four in exact order, and converges to forty-four. "
 "Online push and offline catch-up are the exact same cursor advance. Sources: design-room theory chapter nine, plus Discord and Slack's public messaging architecture posts."])

S(plain("Background · mailbox-cursor sync 2 of 2", "Five terms we will use all round, and where each shows up", table(["Term", "Meaning", "Where used"], [
  ["<code>seq</code>", "Contiguous, monotonic integer assigned by the conversation's server leader", "Ch 3 API/ERD, Ch 4 C1"],
  ["<code>client_msg_id</code>", "UUID minted by the sender's phone before sending; dedup key on retry", "Ch 3.1 SEND, Ch 4 C1"],
  ["<b>Device cursor</b>", "<code>(user, device, conv) -> (delivered_seq, read_seq)</code> progress pointer", "Ch 3.3 ERD, Ch 4 C2 & C3"],
  ["<b>Shared log</b>", "One stored copy of each message per conversation, never copied per member", "Ch 2 fan-out, Ch 4 C2"],
  ["<b>Inbox index</b>", "Per-user list of conversations updated since a timestamp, for fast <code>SYNC</code>", "Ch 3.2 naming, Ch 4 C2"]], "bt sm")), [
 "C: Five terms in one table so we never re-define them later.", P,
 "C: Seq: a contiguous, monotonic integer assigned by the conversation's server leader.", P,
 "C: Client message ID: a UUID minted by the sender's phone so retries never duplicate.", P,
 "C: Device cursor: each device's delivered and read sequence pointer per conversation.", P,
 "C: Shared log: one stored copy of each message per conversation, never copied into a thousand inboxes.", P,
 "C: And inbox index: a lightweight per-user list of which conversations changed, so offline sync doesn't scan every chat."])

key("Chapter 1 · the core is three things", [
 "<b>1 · A sequenced durable conversation log</b> (store-before-ACK, single order per chat)",
 "<b>2 · Per-device cursors</b> (online push, offline sync, and 5 devices on one code path)",
 "<b>3 · A logic-free WebSocket gateway tier</b> (isolated from delivery fan-out and receipts)"], [
 P, "V: The core is three things: a sequenced durable conversation log,",
 P, "V: per-device cursors that unify online push, offline sync, and five devices,",
 P, "V: and a logic-free WebSocket gateway tier isolated from fan-out and receipts.",
 "N: Chapter one graded scoping, formal properties, and framing chat as a mailbox problem instead of a socket problem. Now let's prove every choice with numbers."],
 heading="What we take into Chapter 2")
