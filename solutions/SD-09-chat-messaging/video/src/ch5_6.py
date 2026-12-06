from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])

# ───────────────────────── 5 · when you don't need all this ─────────────────────────
chapter(5, "When you don't need all this", 4, "The simpler design, what it gives up, and the crossover number", [
 "C: Chapter five: when you don't need all this. Before the recap, here is the simpler design I would ship at ten to a hundred times smaller scale, and the exact crossover numbers from chapter two."])

zoom("Alternate path", "One Go chat service and one PostgreSQL primary", "alt",
     strip(("fixb", "How it works", "A few Go pods terminate WebSockets behind an ALB and write straight to PostgreSQL. A transaction increments <code>conv_seq</code>, inserts <code>messages</code> with a unique <code>(conv_id, client_msg_id)</code> index, and uses <code>LISTEN/NOTIFY</code> or Redis pub/sub for cross-pod push."),
           ("case", "What it gives up", "Dedicated 500 k-socket gateway tier (deploys drop sockets), petabyte wide-column sharding, Kafka replayable event log, and partitioned Raft sequencers.")), [
 "C: The alternate path: no ScyllaDB cluster, no Kafka, no multi-Raft sequencer, no separate receipt service.", P,
 "C: One Go chat service,", P,
 "C: and one PostgreSQL primary.", P,
 "C: One SQL transaction increments the conversation sequence, inserts the message with a unique constraint on client message ID, and notifies peer pods for live push.", P,
 "C: What it gives up: deploys disconnect active WebSockets, storage stops at a few terabytes on one primary, and there is no replayable Kafka log for independent consumers."],
 cap="Alternate design: one Go chat service + PostgreSQL primary")

key("Alternate · the crossover", [
 "<b>Write ceiling:</b> ~<b>20–50 k msg/s</b> saturates one PostgreSQL primary (estimate 2: we are at 1 M/s)",
 "<b>Socket ceiling:</b> ~<b>500 k concurrent sockets</b> makes co-located deploys cause reconnect storms (estimate 1: we are at 100 M)",
 "<b>Below ~5,000 msg/s and ~50,000 concurrent sockets</b>, ship PostgreSQL + Go and migrate when you approach the line"], [
 P, "C: From chapter two, two numbers draw the crossover line: twenty to fifty thousand durable indexed writes a second saturates one PostgreSQL primary,",
 P, "C: and half a million concurrent sockets makes co-located WebSocket deploys trigger reconnect storms.",
 P, "V: Below roughly five thousand messages a second and fifty thousand concurrent connections, I would ship one Go service on PostgreSQL, and name the exact metric that triggers splitting out gateways, ScyllaDB, and Kafka."],
 heading="When the single-database design wins")

# ───────────────────────── 6 · recap ─────────────────────────
chapter(6, "Recap", 5, "The final C4 views, the full ERD, the stack, mistakes, and follow-ups", [
 "C: Chapter six: the recap. The final container view with every mechanism badged, both component views we opened, the full physical ERD once, the stack against its rivals, common mistakes, and follow-ups."])

stage("Recap · the final container view", "V4 with every mechanism placed on the container that owns it", "recap", [
 "C: Version four, the final container view, with its mechanisms one at a time.", P,
 "C: Chat gateway: five hundred thousand WebSockets per host, client jittered reconnects, TLS 1.3 resumption, and graceful drain.", P,
 "C: Message service: partitioned multi-Raft sequencer with client message ID dedup before numbering.", P,
 "C: Message store: ScyllaDB shared conversation log keyed by conversation ID and sequence, tiered hot-to-cold.", P,
 "C: Event log: Kafka partitioned by conversation ID, decoupling ACK from fan-out and replay.", P,
 "C: Delivery workers: batched Redis lookups, coalesced gateway pushes, and offline Push fallback.", P,
 "C: Session registry: Redis Cluster soft state with sixty-second heartbeat TTLs.", P,
 "C: Receipt and sync service: cumulative cursors, aggregated counts above fifty members, and admission-controlled SYNC.", P,
 "C: And probe devices: synthetic end-to-end chats verifying latency, zero loss, and cursor convergence."],
 vtag="V4", cap="Final C4 container view (V4) with mechanism badges")

stage("Recap · inside the Message service", "Every component inside the Message service, badged", "recap-msg", [
 "C: Inside the message service container.", P,
 "C: Shard router hashes conversation ID to its Raft group leader.", P,
 "C: Dedup table checks client message ID before any sequence number is minted.", P,
 "C: Conversation sequencer commits last-seq plus one across the Raft quorum.", P,
 "C: Store writer appends durably to ScyllaDB at LOCAL_QUORUM.", P,
 "C: Event outbox publishes the ordered event to Kafka."],
 cap="C4 component recap: inside the Message service")

stage("Recap · inside the Delivery workers", "Every component inside the Delivery workers, badged", "recap-dlv", [
 "C: And inside the delivery workers container.", P,
 "C: Log consumer reads conversation-partitioned Kafka batches.", P,
 "C: Member cache resolves group rosters up to a thousand members.", P,
 "C: Session locator pipelines Redis HGETALL calls for online devices.", P,
 "C: Gateway pusher sends coalesced gRPC MSG batches per gateway host.", P,
 "C: Push dispatcher wakes offline devices through the external push platform."],
 cap="C4 component recap: inside the Delivery workers")

stage("Recap · the physical data model", "The whole physical ERD, once, as the challenges left it", "erd-physical", [
 "C: The complete physical model, once. Chapter three built conversations, messages, device cursors, and the Redis session registry. Challenge one added client message ID and the Raft sequencer state. Challenge two added inbox index plus edit and delete timestamps. Challenge three added group read counts. Every single table and column arrived only when a problem forced it."],
 cap="Final physical ERD: ScyllaDB durable tables + Raft sequencer state + Redis session registry")

S(plain("Recap · the stack against its rivals", "Every container choice, what we rejected, and why",
        table(["Container", "Choice", "Rejected", "The deciding reason"], ST.summary(), "bt xs mx")),
  ST.summary_say() + [
 "N: Naming a technology is never the Staff signal. Naming the failure mode or arithmetic that rules out its closest rival is."])

S(plain("Recap · the mistakes that cost most", "Five traps interviewers watch for in chat & messaging", table(["Common mistake", "What to do instead"], [
  ["Push to WebSocket first, write to DB async", "Store durably with server <code>seq</code> before returning <code>ACK</code> (" + pid("S1") + ")"],
  ["Order messages by client timestamps or Snowflake", "Single per-conversation Raft sequencer issuing contiguous <code>seq</code> (" + pid("S3") + ")"],
  ["Copy group messages into 1,000 member inboxes", "Shared conversation log (1 write) + lightweight <code>inbox_index</code>"],
  ["Broadcast per-reader read receipts in large groups", "Cumulative <code>up_to_seq</code> cursors + aggregate counts above 50 members"],
  ["Conflate online presence with the message path", "Keep presence in a separate lossy service (SD-13), never on the send path"]], "bt sm")), [
 "N: Five mistakes that sink otherwise strong candidates.", P,
 "N: Pushing to the socket before writing to disk. Always store durably before returning ACK.", P,
 "N: Ordering by client clocks or unsynchronized Snowflake IDs. Use a single per-conversation sequencer.", P,
 "N: Copying group messages into a thousand inboxes. Use a shared conversation log and an inbox change index.", P,
 "N: Broadcasting per-reader receipts in large groups. Aggregate above fifty members and use cumulative cursors.", P,
 "N: And conflating online presence with durable messaging. Keep presence out of the message path."])

followups([
  ("End-to-end encryption (E2E)", "Search moves on-device; groups use Signal Sender Keys per device"),
  ("Multi-region active-active", "Home each chat in one region + async repl; bounded failover reorder window"),
  ("1 M-subscriber broadcast channels", "Hierarchical fan-out tree + deliberate sampling (see SD-10)"),
  ("Media attachments", "Presigned object-store URLs + CDN; only metadata pointers in message log"),
  ("Manager / EM layer", "MVP: 1:1 → groups → receipts; 4 teams; levers: GW RAM & 21.6 PB tiering")], [
 "C: Five follow-ups interviewers commonly ask next.", P,
 "C: End-to-end encryption: the server can no longer read message bodies, so search moves on-device, and groups switch to Sender Keys to avoid encrypting a message a thousand times per send.", P,
 "C: Multi-region active-active: home each conversation in one primary region with async replication, and state the bounded failover reordering trade-off honestly.", P,
 "C: One-million-subscriber broadcast channels: that is a different archetype — hierarchical fan-out with sampling, covered in SD-10.", P,
 "C: Media attachments: upload binaries directly to object storage via presigned URLs and a CDN, keeping only pointers in the message log.", P,
 "C: And at the Engineering Manager layer: sequence the rollout from 1:1 store-then-deliver to shared-log groups and receipt aggregation; split ownership across Connection Tier, Messaging Core, Sync and Clients, and Search; and manage the two biggest bills — gateway RAM and tiering twenty-one petabytes of history."])

key("Close", [
 "<b>Start from the mailbox, not the socket</b>",
 "Durable per-conversation Raft sequence + <code>client_msg_id</code> dedup before <code>ACK</code>",
 "Per-device cursors unify online push, offline <code>SYNC</code>, 5 devices, and 1,000-member groups"], [
 P, "V: Start from the mailbox, not the socket.",
 P, "V: Append every message durably with a server-assigned sequence number and client message ID dedup before acknowledging the sender.",
 P, "V: Let every device catch up by cursor — so online push, offline sync, five devices, and thousand-member groups all run on one clean, resilient path.",
 "C: Thanks for watching. The written reference design, generated from this exact script, is linked below."],
 heading="The one takeaway to carry into the room")
