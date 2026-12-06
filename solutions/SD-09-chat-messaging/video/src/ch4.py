from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 5   # challenges

# ───────────────────────── 4 · C4 evolution through interviewer challenges ─────────────────────────
chapter(4, "Design, driven by challenges", 3, "V1 is the C4 container view; five challenges evolve and zoom it", [
 "C: Chapter four: the design. Version one is our simplest working C4 container view: store-before-deliver with a dedicated WebSocket gateway and ScyllaDB, already justified by chapter two. From there, the interviewer breaks V1 five times, and every mechanism, component zoom, schema delta, and technology card enters at the exact moment a challenge demands it."])

stage("C4 level 2 · containers", "V1: dedicated gateway, message service, ScyllaDB, and Redis sessions", "v1", [
 "C: Version one, in the order a message travels.", P,
 "C: The sender device, holding a persistent WebSocket.", P,
 "C: The chat gateway: logic-free Go hosts holding half a million sockets each behind layer-4 load balancers.", P,
 "C: The message service: appends the message before acknowledging the sender.", P,
 "C: The message store in ScyllaDB, partitioned by conversation ID and clustered by sequence.", P,
 "C: The session registry in Redis Cluster, mapping user and device IDs to their gateway with a sixty-second TTL.", P,
 "C: Recipient devices — up to five per user — receiving live pushes or catching up via SYNC.", P,
 "C: And the external push platform, waking offline devices over HTTPS. Simple, store-before-deliver — and ready to break."],
 vtag="V1", cap="V1: C4 container view — store-before-deliver MVP for 1:1 chat")

stage("Flow · FR1 and FR2 on V1", "The happy path on V1: five numbered arrows", "flow-v1", [
 "C: Walk the happy path on V1 once, numbered.", P,
 "C: One: Alice's phone sends SEND over its open WebSocket to the chat gateway.", P,
 "C: Two: the gateway forwards the frame over gRPC to the message service.", P,
 "C: Three: the message service writes the message durably to ScyllaDB and returns ACK to Alice.", P,
 "C: Four: in V1, the message service looks up Bob's active devices in the Redis session registry,", P,
 "C: Five: and pushes the live MSG frame through the gateway to Bob's phone — or calls Push if Bob is offline."],
 cap="V1 happy path: SEND -> store -> ACK -> session lookup -> live MSG push")

S(tech(**ST.tech("gw")), ST.say("gw"))
S(tech(**ST.tech("store")), ST.say("store"))

# ───────── Challenge 1 · Ordering, concurrent sends, and the lost ACK (CRUX) ─────────
challenge(1, T, "Ordering, races, and the lost ACK",
          "Two people in a group send at the exact same instant, and a third phone dies right before receiving its ACK. Who decides the order, and why don't we lose or duplicate a message?",
          ["N: Challenge one is the crux. Ordering and idempotency under failure separate a Staff answer from a whiteboard sketch."],
          crux=True, race=True)

stage("Challenge 1 of 5 · the trace", "Two stateless pods race on MAX(seq)+1, and a lost ACK duplicates on retry", "seq-c1-race", [
 "C: Trace what V1 does when two messages arrive five milliseconds apart.", P,
 "C: Alice sends 'Hi' to pod A at eighteen-hundred point one hundred.", P,
 "C: Five milliseconds later, Bob sends 'Yo' to pod B.", P,
 "C: Pod A queries MAX sequence in ScyllaDB and reads forty-one.", P,
 "C: Pod B runs the same query before pod A writes and also reads forty-one.", P,
 "C: Pod A writes sequence forty-two, 'Hi'.", P,
 "C: Pod B writes sequence forty-two, 'Yo' — silently overwriting Alice's message.", P,
 f"C: Worse, if Alice's phone loses its ACK in a tunnel and retries without dedup, it mints sequence forty-three as a duplicate. Chapter two showed eighty-six percent of hot-group windows have racing writers — V1 violates {ps('S1')}, {ps('S2')}, and {ps('S3')}."],
 q=True, red=True, cap="Challenge 1 trace: stateless pods overwrite seq=42; lost ACK creates duplicate seq=43")

stage("Challenge 1 of 5 · the break", "Stateless message pods have no single authority per conversation", "v1-break", [
 "C: Here is V1 with the break marked.", P,
 "C: Stateless message service pods race on the same conversation,", P,
 f"C: and ScyllaDB's last-write-wins overwrites colliding sequence numbers. We need one ordering authority per conversation."],
 cap="V1 break: uncoordinated writers collide on (conv_id, seq) in ScyllaDB")

S(plain("Challenge 1 of 5 · the options", "Four ways to assign per-conversation order, before earning our pick", table(["Approach", "Keeps " + pid("S3") + "?", "Fails when"], [
  ["A · Client timestamps", "<b>no</b>", "Clock skew & user-set clocks reorder history permanently"],
  ["B · Stateless Snowflake IDs", "<b>no (gaps/skew)</b>", "Runner-up R1: next — cursor SYNC skips late smaller IDs"],
  ["C · Redis <code>INCR</code> per conversation", "<b>not on failover</b>", "Runner-up R2: async failover reuses <code>seq</code>"],
  ["D · Multi-Raft sequencer + dedup", "<b>yes</b>", "To be earned: after R1 and R2"]], "bt xs mx")), [
 "C: Four serious options. I will rule out the obvious one in one sentence and deep-dive the two closest rivals interviewers always propose.", P,
 f"C: Option A, client timestamps: phones drift by seconds and users can change clocks. That breaks {ps('S3')} immediately.", P,
 "C: Option B, stateless Snowflake IDs: horizontally scalable and popular, so it gets runner-up R1.", P,
 "C: Option C, a Redis INCR counter per conversation: fast single-writer integer sequence, so it gets runner-up R2.", P,
 "C: Option D, a partitioned multi-Raft sequencer per conversation with dedup before numbering. Let me earn it against R1 and R2 first."])

runner_up(1, ST.runner(1, "R1"), dict(
  view=[
 "C: Runner-up R1, drawn on the same V1 whiteboard.", P,
 "C: Every box stays where it was.", P,
 "C: Stateless message pods mint 64-bit Snowflake IDs locally,", P,
 "C: and write directly to ScyllaDB keyed by conversation ID and Snowflake ID. Zero coordination."],
  how=[
 "C: How Snowflake works.", P,
 "C: Alice sends 'Hi' to pod A.", P,
 "C: Pod A mints Snowflake ID nine-hundred-thousand-one-hundred from its local clock.", P,
 "C: It writes row nine-hundred-thousand-one-hundred to ScyllaDB,", P,
 "C: and returns ACK to Alice.", P,
 "C: Meanwhile pod B, whose clock is five milliseconds behind, writes Bob's message at nine-hundred-thousand-ninety-five."],
  breaks=[
 "C: Where Snowflake breaks our cursor sync.", P,
 "C: Pod A writes ID nine-hundred-thousand-one-hundred at point one hundred.", P,
 "C: Carol's laptop runs SYNC, reads nine-hundred-thousand-one-hundred, and advances its cursor to nine-hundred-thousand-one-hundred.", P,
 "C: Eight milliseconds later, pod B's write lands with ID nine-hundred-thousand-ninety-five — smaller than Carol's cursor because of clock skew.", P,
 "C: Carol's next SYNC asks for IDs greater than nine-hundred-thousand-one-hundred and gets zero rows.", P,
 f"C: Bob's message is permanently invisible to Carol, breaking {ps('L2')}.", P,
 "C: And with eighty-six percent colliding windows in a hot group from chapter two, clock skew silently drops messages under load."],
  keeps=[
 "C: What our pick keeps from R1, and what it adds.", P,
 "C: We keep horizontally partitioned writes across conversations with no global bottleneck.", P,
 "C: We add a single per-conversation authority issuing contiguous integer sequence numbers — forty-one, forty-two, forty-three — so cursor sync never skips a late write and can detect any gap instantly."]))

runner_up(1, ST.runner(1, "R2"), dict(
  view=[
 "C: Runner-up R2, drawn on the whiteboard.", P,
 "C: Start from V1.", P,
 "C: Draw in one new container: a Redis sequencer holding an integer counter per conversation.", P,
 "C: The message service calls Redis INCR before every ScyllaDB write,", P,
 "C: giving every conversation a contiguous integer counter in RAM."],
  how=[
 "C: How Redis INCR works.", P,
 "C: Alice sends message m-ninety-one.", P,
 "C: The message service calls INCR on seq colon c-seven-hundred.", P,
 "C: Redis returns forty-two in under a millisecond.", P,
 "C: The message service writes conversation c-seven-hundred, sequence forty-two to ScyllaDB,", P,
 "C: and returns ACK forty-two to Alice. Fast and clean on a sunny day."],
  breaks=[
 "C: Where Redis INCR breaks.", P,
 "C: The Redis primary increments the counter to forty-two and acknowledges before replicating asynchronously.", P,
 "C: Message service writes sequence forty-two, 'Hi', and ACKs Alice.", P,
 "C: Seconds later the Redis primary crashes; the replica is promoted with its counter still at forty-one.", P,
 "C: Bob sends 'Yo'. The promoted replica returns INCR forty-two a second time.", P,
 "C: ScyllaDB overwrites Alice's acknowledged message at sequence forty-two with Bob's message.", P,
 f"C: That breaks both {ps('S1')} and {ps('S3')} — and with eighty-six percent hot-group contention, every failover window loses acknowledged messages."],
  keeps=[
 "C: What our pick keeps from R2, and what it adds.", P,
 "C: We keep one single-writer integer counter per conversation in memory.", P,
 "C: We add Raft quorum replication and put the client message ID dedup map inside the same Raft state machine, so leader failover never reuses a sequence number or drops a dedup entry."]))

mech_slide(1, T, "Per-conversation Multi-Raft sequencer + dedup",
           pid("S1") + ", " + pid("S2") + ", " + pid("S3"),
           "Route <code>conv_id</code> to its Raft leader: check <code>dedup_window[client_msg_id]</code>, commit <code>last_seq + 1</code>, write ScyllaDB quorum, then ACK.",
           "Concurrent overwrites, Snowflake clock-skew cursor gaps, and Redis failover sequence reuse.",
           "~10–15 ms local-region Raft RTT (inside 90 ms budget); ~1–2 s leader election on crash.", [
 "C: Now the mechanism is earned.", P,
 f"C: It protects {ps('S1')}, {ps('S2')}, and {ps('S3')}.", P,
 "C: How it works: hash conversation ID to one Multi-Raft shard leader. Before assigning any sequence number, check the replicated dedup map for client message ID. If new, commit last-seq plus one and the dedup entry together in Raft, append durably to ScyllaDB at LOCAL_QUORUM, and return ACK.", P,
 "C: It rules out concurrent overwrites, Snowflake clock-skew gaps, and Redis async-failover sequence reuse.", P,
 "C: The cost: ten to fifteen milliseconds of local-region Raft quorum latency — easily inside our ninety-millisecond write budget — and a one-to-two-second failover pause if a shard leader crashes."])

stage("Challenge 1 of 5 · the protocol", "Dedup-before-numbering inside the Multi-Raft shard leader", "seq-c1-fix", [
 "C: Walk the protocol step by step.", P,
 "C: Alice sends conversation c-seven-hundred with client message ID m-ninety-one.", P,
 "C: The Raft leader checks its replicated dedup window for m-ninety-one. It is a miss, so it proposes sequence forty-two.", P,
 "C: AppendEntries replicates term seven, sequence forty-two, and m-ninety-one to the followers.", P,
 "C: Two of three nodes commit.", P,
 "C: The leader writes sequence forty-two to ScyllaDB at LOCAL_QUORUM,", P,
 "C: and returns ACK forty-two to Alice. If that ACK is lost and Alice retries m-ninety-one, the dedup map hits and returns forty-two without minting forty-three."],
 cap="Challenge 1 protocol: check dedup -> Raft quorum -> ScyllaDB append -> ACK")

stage("C4 level 3 · inside Message service", "Opening the Message service container for the first time", "comp-msg", [
 "C: Because this fix lives inside the message service, let's open its C4 component view once.", P,
 "C: Chat gateway sends frames into the shard router, which hashes conversation ID to the owning Raft shard.", P,
 "C: Inside the shard sit the replicated dedup table and the Multi-Raft conversation sequencer.", P,
 "C: Committed sequence numbers flow to the store writer, which appends to ScyllaDB at LOCAL_QUORUM.", P,
 "C: And the event outbox publishes durable rows to Kafka, which we will activate in challenge two."],
 cap="C4 level-3 component view: inside Message service (comp-msg)")

zoom("Challenge 1 of 5 · the fix", "Dedup table, Multi-Raft sequencer, and LOCAL_QUORUM writer", "zoom-msg-fix",
     strip(("fixb", "One level down", "Each Raft group owns ~10 k conversations in memory. Committing <code>(client_msg_id -> seq)</code> and <code>last_seq</code> in one Raft log entry makes dedup atomic across leader crashes."),
           ("case", "Covers / does not", "Covers concurrent sends, lost ACKs, and leader crashes. Does not cover a 1,000-member synchronous fan-out blocking ACK (challenge 2).")) +
     rejl(*ST.rej(1)), [
 "C: Highlighting the three components in play.", P,
 "C: Dedup table checks client message ID first.", P,
 "C: Conversation sequencer commits the monotonic integer across the Raft quorum.", P,
 "C: Store writer persists the row to ScyllaDB before ACK returns.", P,
 "C: One level down: each Raft group owns roughly ten thousand conversations in RAM, committing the dedup entry and last sequence in a single Raft log record.", P,
 "C: This covers races, lost ACKs, and leader crashes, but does not yet solve thousand-member group fan-out.", P,
 "C: Rejected: Cassandra lightweight transactions per message — four Paxos round trips per write burn our ninety-millisecond write budget under hot-group contention."],
 cap="Challenge 1 fix: dedup + Multi-Raft sequencer + LOCAL_QUORUM writer inside Message service")

S(plain("Challenge 1 of 5 · pseudocode", "append_message(): dedup before numbering, commit before ACK",
        code("\n".join([
            "def append_message(conv_id, msg_id, sender, body):",
            "  shard = route_to_raft_leader(conv_id)",
            "  if seq := shard.dedup_lookup(conv_id, msg_id):",
            "    return ACK(seq, deduped=True, term=shard.term)",
            "  seq = shard.raft_propose_next(conv_id, msg_id)",
            "  scylla.write_quorum(conv_id, seq, msg_id, body)",
            "  outbox.enqueue(conv_id, seq, sender, body)",
            "  return ACK(seq, deduped=False, term=shard.term)",
        ]), lang="pseudo", hl={3, 5, 6}, reveal=True)), [
 "C: Here is the exact logic as eight lines of pseudocode, key lines highlighted.", P,
 "C: Function append message takes conversation ID, client message ID, sender, and body.", P,
 "C: Line two routes to the Raft leader owning this conversation.", P,
 "C: Line three is the rule that prevents duplicates: look up client message ID before incrementing anything.", P,
 "C: If already seen, line four returns the original sequence number immediately with deduped true.", P,
 "C: Line five commits last-seq plus one and the dedup mapping together in Raft.", P,
 "C: Line six appends durably to ScyllaDB at LOCAL_QUORUM.", P,
 "C: Line seven enqueues the durable row to the outbox.", P,
 "C: Line eight returns ACK only after both Raft and ScyllaDB have committed."])

stage("Challenge 1 of 5 · ERD delta", "Adding client_msg_id and the Raft conv_sequencer state", "erd-c1", [
 "C: What challenge one adds to the physical model.", P,
 "C: On messages, we add client message ID so durable history records the idempotency key.", P,
 "C: And we add the Raft conv sequencer table in memory — conversation ID, last sequence, Raft term, and the bounded dedup window map."],
 cap="ERD delta C1: messages.client_msg_id + conv_sequencer (Raft state)")

api_build("Challenge 1 of 5 · API delta", "ACK adds idempotency and Raft term metadata", "WS SEND / ACK", [
  ('← ACK  { "client_msg_id": "m-91",', (), "old"),
  ('         "seq": 42, "status": "sent",', (), "old"),
  ('         "deduped": true,', ("S2",)),
  ('         "raft_term": 7 }', ("S3",))], [
 "C: On the wire, ACK keeps its existing fields and adds two diagnostic fields.", P,
 f"C: Deduped true tells the client and telemetry that a retry safely matched an existing write ({ps('S2')}).", P,
 f"C: And raft term seven identifies the leader epoch that issued sequence forty-two ({ps('S3')})."],
 delta=True, label="json", lang="pseudo")

S(tech(**ST.tech("msg")), ST.say("msg"))

push("What if the Raft leader dies right after committing sequence 42 to the quorum, before the ACK reaches Alice's phone?")

S(plain("Challenge 1 of 5 · leader crash before ACK", "The retry hits the new leader's replicated dedup map and returns seq 42", cards(
  ("blue", "1 · Quorum already has (m-91 -> 42)", "Because <code>dedup_window</code> is part of the Raft state machine, the elected follower already holds <code>m-91 -> 42</code>."),
  ("green", "2 · Client retries same client_msg_id", "Alice's phone never got ACK, so after 2 s it retries <code>SEND</code> with <code>m-91</code>; the new leader sees the hit, ensures ScyllaDB has row 42, and returns <code>ACK(42)</code>."),
  ("amber", "3 · Bounded dedup window", "Keep the in-memory dedup map for 24 hours (~100 B/entry); older retries are rejected or checked against recent ScyllaDB partitions."),
  cols=3)), [
 "C: That is the exact reason the dedup map lives inside the Raft state machine.", P,
 "C: First: because the commit succeeded on a majority, the newly elected Raft leader already holds m-ninety-one mapped to forty-two.", P,
 "C: Second: Alice's phone times out, retries with the exact same client message ID m-ninety-one, hits the dedup entry on the new leader, confirms row forty-two is in ScyllaDB, and receives ACK forty-two — zero loss, zero duplicate.", P,
 "C: Third: we bound memory by keeping the in-memory dedup window for twenty-four hours, which covers any realistic mobile retry loop."])

say_slide([
 "One Multi-Raft shard leader per <code>conv_id</code> issues contiguous integer <code>seq</code> — no client clocks, no Snowflake cursor gaps.",
 "Check replicated <code>client_msg_id</code> dedup <b>before</b> numbering so lost ACKs and leader crashes never duplicate.",
 "Durable <code>LOCAL_QUORUM</code> ScyllaDB append before returning <code>ACK</code> guarantees " + pid("S1") + "."], [
 P, "V: If asked, I'd say: one Multi-Raft shard leader per conversation issues contiguous integer sequence numbers, eliminating client clocks and Snowflake cursor gaps.",
 P, "V: Checking a replicated client message ID dedup map before numbering ensures lost ACKs and leader crashes never create duplicates.",
 P, f"V: And appending to ScyllaDB at local quorum before returning ACK guarantees {ps('S1')}.",
 "N: That fix creates the next question: every conversation is cleanly ordered — until a thousand-member group sends a hundred messages a second."])

# ───────── Challenge 2 · Group fan-out, offline catch-up, and Edit/Delete (V1 -> V2) ─────────
challenge(2, T, "Group fan-out, offline sync, and Edit/Delete",
          "A 1,000-member group sends 100 messages a second, half the members are offline, and Product just added Edit and Delete for Everyone. Does V1 hold?",
          ["N: Challenge two tests whether your data model treats groups as one shared log or a thousand copies."])

stage("Challenge 2 of 5 · the trace", "Synchronous 1,000-way fan-out stalls ACK, and inbox copies melt storage", "seq-c2-fanout", [
 "C: Trace V1 on a thousand-member group.", P,
 "C: Alice sends one message to group g-nine-hundred.", P,
 "C: If we fan out copies into a thousand member inboxes, one active group at a hundred messages a second burns a hundred thousand database writes a second.", P,
 "C: And if the message service synchronously pushes to a thousand gateways before returning ACK,", P,
 "C: Alice's ACK stalls past two seconds — blowing our five-hundred-millisecond target — and a single retroactive Edit has to chase a thousand rows."],
 q=True, red=True, cap="Challenge 2 trace: 1,000 inbox copies + sync fan-out stall ACK and break Edit/Delete")

stage("Challenge 2 of 5 · the break", "Message service cannot block ACK on 1,000-way gateway fan-out", "v1-break-c2", [
 "C: Here is V1 with the break marked.", P,
 "C: Message service is coupled directly to gateway fan-out and push notifications.", P,
 f"C: A slow gateway or a thousand-member group breaks {ps('L1')} and blocks live sends."],
 cap="V1 break: synchronous delivery inside Message service stalls ACK on large groups")

mech_slide(2, T, "Shared conversation log + Kafka + inbox index",
           pid("S1") + ", " + pid("L1") + ", " + pid("L2"),
           "Write <b>once</b> to <code>messages(conv_id, seq)</code>, ACK Alice, publish to Kafka by <code>conv_id</code>. Workers fan out async; Edit/Delete appends one mutation event + updates one row.",
           "1,000× inbox write amplification, slow recipients blocking ACK, and 1,000-row Edit/Delete.",
           "~60 ms Kafka + Redis hop (already budgeted) and a small per-user <code>inbox_index</code>.", [
 "C: The mechanism for challenge two.", P,
 f"C: It protects {ps('S1')}, {ps('L1')}, and {ps('L2')}.", P,
 "C: Write the message once to the shared conversation log, return ACK immediately, and publish the event to Kafka partitioned by conversation ID. Stateless delivery workers fan out asynchronously. Retroactive edit and delete simply append a sequenced mutation event and update that one row.", P,
 "C: It eliminates thousandfold write amplification and decouples sender ACK from slow gateways.", P,
 "C: The cost is sixty milliseconds for Kafka plus Redis lookup — already inside our three-hundred-millisecond budget — plus a tiny per-user inbox index."])

stage("Challenge 2 of 5 · V2", "V2 adds Kafka (conv_id) and stateless Delivery workers", "v2", [
 "C: Version two on the same master layout — no existing box moves.", P,
 "C: New: the Kafka event log, partitioned by conversation ID so per-conversation order holds for every downstream consumer.", P,
 "C: New: stateless delivery workers reading Kafka, looking up online sessions in Redis, pushing coalesced gRPC batches to gateways, and waking offline devices via Push."],
 vtag="V2", cap="V2: adds Kafka event log and stateless Delivery workers to decouple ACK from fan-out")

stage("C4 level 3 · inside Delivery workers", "Opening the Delivery workers container for the first time", "comp-dlv", [
 "C: Let's open the delivery workers container once.", P,
 "C: Log consumer pulls ordered batches from Kafka conversation partitions.", P,
 "C: Member cache resolves the group roster up to a thousand members; session locator pipelines Redis HGETALL calls to find which devices are online.", P,
 "C: Gateway pusher coalesces messages per gateway host into one gRPC call.", P,
 "C: Push dispatcher wakes offline devices through the external push platform."],
 cap="C4 level-3 component view: inside Delivery workers (comp-dlv)")

zoom("Challenge 2 of 5 · the fix", "Coalesced gateway pushes for online devices; Push wake-up for offline", "zoom-dlv-fix",
     strip(("fixb", "One level down", "If 200 members of a 1,000-person group share gateway #17, the pusher sends <b>1 coalesced gRPC frame</b> with the payload + 200 socket IDs instead of 200 RPCs."),
           ("case", "Covers / does not", "Covers 1,000-member fan-out, offline push, and single-row Edit/Delete. Does not stop 1,000 members from firing 1 M read receipts (challenge 3).")) +
     rejl(*ST.rej(2)), [
 "C: Highlighting the fan-out path inside delivery workers.", P,
 "C: Gateway pusher coalesces recipients by gateway host — one gRPC frame for two hundred sockets on the same host.", P,
 "C: Push dispatcher routes offline devices to APNs and FCM without touching the send path.", P,
 "C: One level down, coalescing cuts internal gRPC traffic by up to two orders of magnitude in big groups.", P,
 "C: This solves message fan-out and retroactive edit/delete, but leaves the million-receipt trap open for challenge three.", P,
 "C: Rejected: per-member inbox copies — a thousandfold write amplification that breaks both storage cost and retroactive edits."],
 cap="Challenge 2 fix: coalesced gateway push + async offline Push inside Delivery workers")

stage("Challenge 2 of 5 · ERD delta", "Adding inbox_index for fast SYNC, plus edited_at and deleted_at", "erd-c2", [
 "C: What challenge two adds to ScyllaDB.", P,
 "C: Inbox index maps user ID to recently updated conversations ordered by updated-at descending, so SYNC only fetches chats that actually changed.", P,
 "C: On messages, edited-at and deleted-at support retroactive edit and delete on the single canonical row."],
 cap="ERD delta C2: inbox_index + messages.edited_at, messages.deleted_at")

api_build("Challenge 2 of 5 · API delta", "Versioned MSG frame supports send, edit, and delete for slow-updating clients", "WS MSG / SYNC", [
  ('← MSG  { "conv_id": "c-700", "seq": 42,', (), "old"),
  ('         "body": "Dinner at 8?",', (), "old"),
  ('         "v": 2, "op": "edit",', ("FR1", "L2")),
  ('         "target_seq": 41 }', ("FR1", "L2"))], [
 "C: On the wire, edit and delete are sequenced mutation events on the same MSG frame.", P,
 "C: Protocol version v two and op — send, edit, or delete — let billion-user mobile fleets upgrade safely: old clients ignore unknown ops harmlessly instead of crashing.", P,
 "C: Target sequence points to the original message forty-one being edited or tombstoned."],
 delta=True, label="json", lang="pseudo")

S(tech(**ST.tech("log")), ST.say("log"))
S(tech(**ST.tech("dlv")), ST.say("dlv"))

push("A user turns their phone on after a month offline with 400 active conversations. Walk me through their SYNC.")

S(plain("Challenge 2 of 5 · coming back after a month offline", "Inbox index + newest-first paged catch-up keeps the UI instant", cards(
  ("blue", "1 · Ask inbox_index what changed", "Query <code>inbox_index</code> where <code>updated_at &gt; last_sync_at</code>: returns only the conversations with new activity, ordered newest first."),
  ("green", "2 · Stream latest 20 per active chat", "Stream the newest 20 messages of the top conversations first so the inbox list renders in under 500 ms."),
  ("amber", "3 · Lazy-load older pages via REST", "When the user opens an older chat and scrolls up, REST <code>GET ?before_seq=…</code> backfills on demand; per-device burst caps protect ScyllaDB."),
  cols=3)), [
 "C: Three steps keep a month-offline reconnect fast without melting ScyllaDB.", P,
 "C: First, query inbox index for conversations updated since the device's last sync timestamp, newest first.", P,
 "C: Second, stream only the latest twenty messages per top active conversation so the user's inbox renders immediately.", P,
 "C: Third, lazy-load deeper history over REST GET when the user actually scrolls up, with a per-device burst cap."])

say_slide([
 "<b>One write</b> to the shared conversation log + Kafka <code>conv_id</code> partition decouples ACK from 1,000-way fan-out.",
 "Retroactive Edit/Delete is one sequenced mutation event + one row update, versioned for slow-updating phones.",
 "Month-offline catch-up reads <code>inbox_index</code> newest-first and lazy-paginates older history via REST."], [
 P, "V: If asked, I'd say: one write to the shared conversation log plus Kafka keyed by conversation ID decouples sender ACK from thousand-way fan-out.",
 P, "V: Retroactive edit and delete become one sequenced mutation event and one row update, versioned cleanly for slow-updating clients.",
 P, "V: And month-offline sync queries the inbox index newest first and lazy-loads older pages over REST.",
 "N: That fix creates the next question: messages are one write per group — so why did the gateways just hit a hundred million frames a second?"])

# ───────── Challenge 3 · The million-receipt trap (V2 -> V3) ─────────
challenge(3, T, "The million-receipt trap",
          "In that 1,000-member group, everyone opens the chat within ten seconds. Why did your gateways just hit 100 million frames a second?",
          ["N: Challenge three catches the scale trap most candidates forget to calculate: O(N squared) read receipts."])

stage("Challenge 3 of 5 · the trace", "1,000 readers x 999 recipients = ~1 M receipt frames per message", "seq-c3-receipts", [
 "C: Trace what V2 does when everyone opens a busy group.", P,
 "C: One thousand members open group g-nine-hundred within ten seconds.", P,
 "C: Every device sends a READ frame for sequence forty-two.", P,
 "C: Delivery workers fan out each read receipt to the other nine hundred and ninety-nine members.", P,
 "C: That is nine hundred and ninety-nine thousand receipt frames for a single message.", P,
 "C: At a hundred messages a second, one group generates a hundred million frames a second — starving real chat messages on the exact same gateway queues."],
 q=True, red=True, cap="Challenge 3 trace: 1,000 x 999 read receipts starve live chat on gateways")

stage("Challenge 3 of 5 · the break", "Mixing O(N²) receipts into the live delivery lane starves messages", "v2-break-c3", [
 "C: Here is V2 with the break marked.", P,
 "C: Delivery workers and gateways saturate on receipt fan-out,", P,
 f"C: pushing live message delivery well past {ps('L1')}."],
 cap="V2 break: per-reader group receipts saturate Delivery workers and Chat gateways")

mech_slide(3, T, "Cumulative cursors + isolated lane + aggregation > 50",
           pid("L1") + ", FR4",
           "Receipts carry one cumulative <code>up_to_seq</code> on a dedicated service. Forward for groups ≤ 50; above 50, increment <code>group_read_counts</code> and serve 'Read by 412' on demand.",
           "100 M/s group receipt broadcasts starving live chat on the gateway queues.",
           "Large groups show aggregated counts on tap instead of live per-reader ticks on every bubble.", [
 "C: The mechanism for challenge three.", P,
 f"C: It protects {ps('L1')} while satisfying FR4.", P,
 "C: First, receipts are cumulative up-to-sequence cursors on a dedicated low-priority service. Second, for 1:1 and small groups up to fifty members, we forward cursor updates normally. Above fifty members, we stop broadcasting: we increment a group read counter and return 'Read by 412' on demand when a user taps Message Info.", P,
 "C: That collapses a hundred million receipt frames a second to zero live fan-out.", P,
 "C: The honest product trade-off: large groups show an aggregated count on tap rather than live per-reader ticks on every bubble."])

stage("Challenge 3 of 5 · V3", "V3 adds the isolated Receipt & sync service", "v3", [
 "C: Version three on the same master layout.", P,
 "C: New: the receipt and sync service, taking RECEIPT and SYNC frames directly from the gateway on a separate low-priority lane, writing cursors and group read counts to ScyllaDB without touching the message write or delivery path."],
 vtag="V3", cap="V3: isolates Receipt & sync service from live send and delivery paths")

stage("Challenge 3 of 5 · ERD delta", "Adding group_read_counts for aggregated large-group receipts", "erd-c3", [
 "C: One table added to ScyllaDB for challenge three.", P,
 "C: Group read counts keys by conversation ID and sequence number, storing a counter column updated asynchronously and queried on demand."],
 cap="ERD delta C3: group_read_counts for groups > 50 members")

api_build("Challenge 3 of 5 · API delta", "On-demand REST endpoint for large-group receipt summaries", "GET .../receipts", [
  ('→ RECEIPT { "conv_id": "c-700",\n  "type": "read", "up_to_seq": 44 }', (), "old"),
  ('GET /v1/conversations/{id}\n    /messages/{seq}/receipts', ("FR4",)),
  ('200 OK { "delivered_count": 982,\n         "read_count": 412 }', ("FR4",))], [
 "C: On the wire, the cumulative RECEIPT frame stays unchanged, and we add one on-demand REST endpoint for large groups.", P,
 "C: GET receipts for a conversation and sequence number,", P,
 "C: returns delivered count and read count — zero broadcast fan-out."],
 delta=True, label="http", lang="pseudo")

S(tech(**ST.tech("rcpt")), ST.say("rcpt"))
S(tech(**ST.tech("reg")), ST.say("reg"))

push("If Bob reads a chat on his laptop, how does the unread badge clear on his phone?")

S(plain("Challenge 3 of 5 · multi-device read sync", "User-level read cursor clears badges across the user's other 4 devices", cards(
  ("blue", "1 · Advance user_read_seq", "<code>RECEIPT(read, up_to_seq=44)</code> updates both the laptop's cursor and Bob's user-level <code>read_seq</code> for <code>c-700</code>."),
  ("green", "2 · Lightweight SYNC_READ to 4 devices", "Receipt service looks up Bob's other online devices in Redis (at most 4) and sends a tiny <code>SYNC_READ { conv_id, read_seq: 44 }</code> control frame."),
  ("amber", "3 · Offline phone catches up on SYNC", "If Bob's phone was offline, its next <code>SYNC</code> pulls the latest user <code>read_seq</code> and clears the badge automatically."),
  cols=3)), [
 "C: Great question — that is at most four devices, never a thousand.", P,
 "C: First, the laptop's READ receipt advances Bob's user-level read sequence for that conversation.", P,
 "C: Second, the receipt service looks up Bob's other online devices in Redis — at most four — and sends a tiny SYNC_READ control frame.", P,
 "C: Third, if his phone was offline, its next SYNC pulls the updated read sequence and clears the unread badge automatically."])

say_slide([
 "Receipts are <b>cumulative cursors (<code>up_to_seq</code>)</b> on a dedicated low-priority service, never on the message path.",
 "Above <b>50 members</b>, aggregate into <code>group_read_counts</code> and serve 'Read by 412' on demand — killing the 100 M/s storm.",
 "Cross-device unread clearing fans out only to the user's own ≤ 4 other devices via <code>SYNC_READ</code>."], [
 P, "V: If asked, I'd say: receipts are cumulative up-to-sequence cursors on a dedicated low-priority service, completely isolated from live messages.",
 P, "V: Above fifty members, we stop broadcasting and aggregate into group read counts served on demand, killing the hundred-million-frame storm.",
 P, "V: And unread badges clear across a user's own devices with a tiny SYNC_READ to at most four devices.",
 "N: That fix creates the next question: receipts are bounded — now what happens when one gateway node dies with half a million connections?"])

# ───────── Challenge 4 · A gateway dies with 500,000 connections ─────────
challenge(4, T, "A gateway dies with 500,000 connections",
          "One gateway node crashes with 500,000 active WebSockets. Walk me through the next ten seconds.",
          ["N: Challenge four tests operational realism at 100 M connections: the thundering reconnect herd."])

stage("Challenge 4 of 5 · the trace", "500 k immediate reconnects = 100 k TLS/s + 100 k SYNCs/s", "seq-c4-storm", [
 "C: Trace the naive client when gateway forty-two dies.", P,
 "C: At t equals zero, gateway forty-two crashes and drops half a million TCP connections.", P,
 "C: All half-million clients reconnect immediately within five seconds — a hundred thousand full TLS handshakes a second.", P,
 "C: Surviving gateways pin at one hundred percent CPU on TLS crypto.", P,
 "C: Every reconnected phone immediately fires SYNC — a hundred thousand sync reads a second hitting the receipt and sync service and ScyllaDB.", P,
 "C: Cascading overload knocks out surviving gateways one by one."],
 q=True, red=True, cap="Challenge 4 trace: 500 k simultaneous reconnects overload TLS and SYNC")

stage("Challenge 4 of 5 · the break", "Surviving gateways and Receipt & sync saturate under a 500 k storm", "v3-break-c4", [
 "C: Here is V3 with the break marked.", P,
 "C: Surviving chat gateways choke on full TLS handshakes,", P,
 "C: and the receipt and sync service chokes on simultaneous SYNC queries."],
 cap="V3 break: thundering herd hits surviving Chat gateways and Receipt & sync")

mech_slide(4, T, "Jittered backoff + TLS 1.3 resumption + delta SYNC",
           pid("L1") + ", " + pid("L2"),
           "Spread reconnects with 0–60 s jitter (~8.3 k/s), reuse TLS 1.3 session tickets, gate cursor-delta <code>SYNC</code> with token buckets, and drain deploys via <code>GOAWAY</code>.",
           "12× lower peak reconnect rate; avoids full TLS handshakes and cascading regional overload.",
           "Average 30 s reconnect wait after an unplanned host crash; zero messages lost.", [
 "C: The mechanism for challenge four.", P,
 f"C: It protects {ps('L1')} and {ps('L2')} across the surviving fleet.", P,
 "C: Four layers working together: client-side exponential jittered backoff over zero to sixty seconds drops the rate twelvefold from a hundred thousand to eight point three thousand a second; TLS 1.3 session tickets skip expensive asymmetric handshakes; cursor-delta SYNC fetches only missed messages behind token-bucket admission control; and planned deploys drain gateways gracefully over minutes.", P,
 "C: That stops a single host crash from cascading across the region.", P,
 "C: The honest trade-off: users on a crashed host wait up to sixty seconds to reconnect, with zero message loss because every message lives in ScyllaDB, not in the gateway."])

stage("Challenge 4 of 5 · the fix", "Jittered reconnect + TLS 1.3 resumption + admission-controlled delta SYNC", "seq-c4-fix", [
 "C: Walk the hardened reconnect flow.", P,
 "C: Clients apply uniform jitter over sixty seconds — spreading half a million sockets to eight point three thousand a second.", P,
 "C: Each reconnect uses TLS 1.3 session resumption — one round trip, minimal CPU.", P,
 "C: SYNC requests pass through token-bucket admission control on the receipt and sync service,", P,
 "C: streaming only changed conversations after the device's cursor, newest twenty first.", P,
 "C: Zero messages lost, and surviving gateways stay under fifty percent CPU."],
 cap="Challenge 4 protocol: 60 s jitter -> TLS 1.3 resumption -> admission-controlled delta SYNC")

zoom("Challenge 4 of 5 · V3 hardened", "Hardening Chat gateway and Receipt & sync against 500 k reconnects", "v3-fix-c4",
     strip(("fixb", "One level down", "Deploys send a <code>GOAWAY</code> frame with a random 0–300 s reconnect window so planned rollouts never spike traffic; unplanned crashes fall back to client 0–60 s jitter."),
           ("case", "Covers / does not", "Covers gateway crashes and planned deploys. Does not tell on-call when Kafka delivery silently lags 10 s (challenge 5).")) +
     rejl(*ST.rej(4)), [
 "C: On V3, both affected containers are hardened with no new boxes needed.", P,
 "C: Chat gateway enforces TLS 1.3 resumption and GOAWAY graceful drain.", P,
 "C: Receipt and sync enforces per-shard token-bucket admission control on SYNC.", P,
 "C: One level down, planned deploys send GOAWAY with a random five-minute window so rollouts are invisible; unplanned crashes use client-side sixty-second jitter.", P,
 "C: This covers connection storms, leaving silent delivery degradation for challenge five.", P,
 "C: Rejected: immediate reconnect with full history replay — a hundred thousand TLS handshakes and syncs a second knock over the surviving fleet."],
 cap="Challenge 4 fix: hardened Chat gateway and Receipt & sync on V3")

push("What if Redis still points to the dead gateway for 30 seconds while a message arrives for Bob?")

S(plain("Challenge 4 of 5 · stale registry on dead gateway", "ECONNREFUSED triggers instant eviction, Push fallback, and SYNC catch-up", cards(
  ("blue", "1 · Delivery worker hits ECONNREFUSED", "The worker tries gRPC push to dead gateway #42, fails fast (50 ms timeout / <code>ECONNREFUSED</code>), and deletes the stale Redis entry."),
  ("green", "2 · Instant fallback to Push platform", "The worker immediately dispatches a wake-up notification via APNs / FCM."),
  ("amber", "3 · Zero loss via cursor SYNC", "Because the message is already durable in ScyllaDB (" + pid("S1") + "), Bob's phone catches it on reconnect via <code>SYNC</code> even if Push is delayed."),
  cols=3)), [
 "C: This is where mailbox-first pays off.", P,
 "C: First, the delivery worker gets ECONNREFUSED or a fifty-millisecond timeout from the dead gateway and immediately deletes the stale Redis mapping.", P,
 "C: Second, it falls back to the push platform to wake Bob's phone.", P,
 f"C: Third, even if Push is delayed, the message is already durable in ScyllaDB under {ps('S1')}. The moment Bob's phone reconnects, SYNC streams it in exact order."])

say_slide([
 "<b>60 s client jitter</b> (100 k/s → ~8.3 k/s) + <b>TLS 1.3 resumption</b> + <b>token-bucket SYNC</b> stop 500 k reconnect storms.",
 "Planned deploys send <code>GOAWAY</code> over 5 minutes; gateways hold zero durable messages.",
 "Stale Redis mappings fail fast on <code>ECONNREFUSED</code>, fall back to Push, and converge via cursor <code>SYNC</code>."], [
 P, "V: If asked, I'd say: sixty-second client jitter drops a half-million reconnect storm twelvefold, paired with TLS 1.3 resumption and token-bucket admission control on SYNC.",
 P, "V: Planned deploys drain over five minutes with GOAWAY, and gateways hold zero durable state.",
 P, "V: Stale Redis entries fail fast, fall back to Push, and converge cleanly by cursor.",
 "N: That fix creates the final question: every failure mode is handled — how would you know when one of them is failing silently?"])

# ───────── Challenge 5 · Observability: How would you know it is broken? (V3 -> V4) ─────────
challenge(5, T, "How would you know it is broken?",
          "Your dashboards are green, CPU is at 30%, and yet users say messages arrive ten seconds late or disappear on their second phone. How would you catch that before Twitter does?",
          ["N: Challenge five is always observability — proving your SLOs end to end instead of staring at green CPU charts."])

stage("Challenge 5 of 5 · the trace", "Green ACK metrics hide a 12-second Kafka delivery consumer lag", "seq-c5-silent", [
 "C: Trace how a silent outage fools naive dashboards.", P,
 "C: Alice sends a message and gets ACK in eighty milliseconds — send availability and HTTP two-hundred charts look ninety-nine point nine nine percent green.", P,
 "C: The message service publishes sequence forty-two to Kafka.", P,
 "C: A bad deploy stalls the delivery worker consumer group by twelve seconds.", P,
 "C: Bob receives the message twelve seconds late — twenty-four times over our five-hundred-millisecond SLO.", P,
 "C: Every server-side 5xx and CPU dashboard stays green while users complain on social media."],
 q=True, red=True, cap="Challenge 5 trace: green ACK metrics mask a 12 s Kafka delivery lag")

stage("Challenge 5 of 5 · the break", "Server-side send metrics cannot see lag between Kafka and Delivery", "v3-break-c5", [
 "C: Here is V3 with the blind spot marked.", P,
 "C: Kafka lag builds silently behind the async boundary,", P,
 "C: and stalled delivery workers sit invisible to send-path HTTP and ACK monitors."],
 cap="V3 break: async Kafka + Delivery lag is invisible to send-path monitors")

mech_slide(5, T, "Synthetic probe devices + symptom-pair diagnosis",
           pid("S1") + ", " + pid("S2") + ", " + pid("L1") + ", " + pid("L2"),
           "Synthetic sender/receiver pairs in every region run 1:1 and group chats every second, asserting <code>SEND→MSG</code> p99 < 500 ms, zero loss/dup, and offline <code>SYNC</code>.",
           "Silent Kafka lag, stuck Raft shards, stale registries, and broken multi-device convergence.",
           "< 0.01% synthetic traffic + probe heartbeat and 2-of-3 quorum alerting.", [
 "C: The observability mechanism.", P,
 f"C: It directly verifies {ps('S1')}, {ps('S2')}, {ps('L1')}, and {ps('L2')} in production.", P,
 "C: Synthetic probe device pairs in every region run real 1:1 and group chats every second, measuring true end-to-end SEND-to-MSG p99, asserting contiguous sequence numbers with zero loss and zero duplicates, and periodically disconnecting to test offline SYNC.", P,
 "C: That catches silent Kafka consumer lag, stuck Raft partitions, and broken multi-device convergence in seconds.", P,
 "C: Cost is negligible — under one hundredth of a percent of traffic — guarded by two-of-three quorum alerting."])

stage("Challenge 5 of 5 · V4", "V4 adds synthetic Probe devices talking to real Chat gateways", "v4", [
 "C: Version four — our final architecture.", P,
 "C: New: synthetic probe devices connecting through real chat gateways just like real phones, measuring true end-to-end delivery latency, zero loss, and cursor sync."],
 vtag="V4", cap="V4: adds synthetic Probe devices to measure E2E delivery SLOs")

S(plain("Challenge 5 of 5 · symptom-pair diagnosis", "Four metric pairs that tell on-call which box broke in 30 seconds", table(["Signal A", "Signal B", "Root cause & first action"], [
  ["High <code>ACK</code> p99", "ScyllaDB latency normal", "Raft leader election / hot <code>conv_id</code> shard → inspect Raft term churn"],
  ["Green <code>ACK</code> 99.99%", "Probe <code>SEND→MSG</code> p99 &gt; 500 ms", "Kafka <code>dlv</code> consumer lag or Redis timeout → check lag & rollback"],
  ["Spike in <code>SYNC</code> 503s", "Live <code>SEND</code> rate steady", "Gateway crash / reconnect storm → verify admission control & jitter"],
  ["ScyllaDB disk climbing", "Flat msg/s rate", "Hot-to-cold tiering / compaction stalled → check object-store tiering job"]], "bt xs") +
  rejl(*ST.rej(5))), [
 "C: Four symptom pairs on the on-call dashboard so an engineer isolates the root cause in thirty seconds.", P,
 "C: High ACK latency while ScyllaDB is healthy points straight to Raft leader election or a hot conversation shard.", P,
 "C: Green ACKs paired with rising probe end-to-end latency points to Kafka delivery lag or Redis timeouts.", P,
 "C: A spike in SYNC five-oh-threes while live sends stay flat means a gateway crashed and admission control is shedding the storm.", P,
 "C: And climbing ScyllaDB disk with flat message volume means the hot-to-cold storage tiering job stalled.", P,
 "C: Rejected: alerting on server-side HTTP 5xx and CPU alone — completely blind to async delivery lag."])

S(tech(**ST.tech("probe")), ST.say("probe"))

push("What if the probe service itself has a bug and pages on-call at 3 a.m.?")

S(plain("Challenge 5 of 5 · when the checker itself breaks", "2-of-3 quorum paging + separate probe heartbeat", cards(
  ("blue", "1 · 2-of-3 quorum alert", "Page P1 only when <b>probe E2E breach</b> agrees with at least one internal signal (Kafka consumer lag, gateway drop rate, or ScyllaDB quorum errors)."),
  ("green", "2 · Probe self-heartbeat", "If probes stop reporting altogether, fire a lower-severity 'observability degraded' ticket — never a false P1 outage page."),
  cols=2)), [
 "C: Two guardrails so the checker never cries wolf.", P,
 "C: First, two-of-three quorum paging: a P1 page fires only when probe end-to-end latency agrees with at least one internal signal like Kafka lag or gateway drops.", P,
 "C: Second, a separate probe self-heartbeat: if the probe fleet itself crashes, it opens a lower-severity observability ticket instead of waking everyone for a fake outage."])

say_slide([
 "<b>Synthetic probe devices</b> measure real <code>SEND → MSG</code> p99 (< 500 ms), zero loss/dup, and offline <code>SYNC</code> convergence.",
 "<b>Symptom pairs</b> separate Raft stalls, Kafka delivery lag, reconnect storms, and stalled storage tiering in 30 seconds.",
 "<b>2-of-3 quorum alerting</b> + a probe heartbeat prevent the checker itself from false-paging on-call."], [
 P, "V: If asked, I'd say: synthetic probe devices measure real end-to-end delivery latency, zero loss, and offline sync convergence.",
 P, "V: Symptom pairs isolate Raft stalls, Kafka lag, reconnect storms, and storage tiering in thirty seconds.",
 P, "V: And two-of-three quorum alerting prevents the probe itself from false-paging on-call.",
 "N: That completes V4. Now, before the recap, when do you NOT need any of this?"])
