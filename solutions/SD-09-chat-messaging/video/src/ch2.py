from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope: causal chains (§3.3) ─────────────────────────
chapter(2, "Estimates", 1, "Seven numbers, each one a causal chain ending in a design decision", [
 "C: Chapter two: back-of-the-envelope. I will not dump arithmetic. For each of seven numbers I start from chapter one's scale line, name the threshold it hits, show how the naive design breaks, and state what it forces. All figures are illustrative."])

estimate("Estimates · 1 of 7 · concurrent connections", "100 M WebSockets = ~2 TB RAM and ~200–300 gateway hosts",
  "100 M concurrent sockets × ~20 KB kernel & TLS state ≈ <b>2 TB RAM</b>; 100 M ÷ 500 k/host = <b>200 hosts</b> (~300 w/ zone headroom)",
  "One tuned Linux host holds ~<b>500 k open TLS WebSockets</b> (epoll, ports, RAM, <i>illustrative</i>)",
  "Co-locating WebSockets on stateless app pods: every business-logic deploy drops 500 k users and RAM pins stateless CPU scaling",
  "A <b>dedicated, logic-free WebSocket gateway tier</b> behind layer-4 NLBs, with graceful connection drain",
  ["V1", "C4", "ch5"], [
 "C: First: how big is the connection tier?", P,
 "C: From the scale line: one hundred million concurrently connected devices. At about twenty kilobytes of kernel socket buffer and TLS state per connection, that is two terabytes of RAM worldwide. At half a million sockets per tuned Linux host, that is two hundred hosts — roughly three hundred with cross-zone headroom.", P,
 "C: The threshold is about five hundred thousand open TLS WebSockets per host, illustrative. We are two hundred times past one box.", P,
 "C: The naive design co-locates WebSockets on stateless application pods. Every business-logic deploy drops half a million connections at once, and socket memory pins how you scale CPU.", P,
 "C: So this forces a dedicated, logic-free WebSocket gateway tier behind layer-4 load balancers, with graceful drain on deploys.", P,
 "C: You will see this number in V1, in challenge four when a gateway dies, and in chapter five as one half of the crossover."],
 ref="est-gw")

estimate("Estimates · 2 of 7 · write throughput & 5-year storage", "1 M writes/s peak · ~21.6 PB over 5 years (3× replicated)",
  "600 B msg/mo × ~200 B = <b>120 TB/mo raw</b> = 1.44 PB/yr raw × 3 = <b>4.32 PB/yr repl</b> ≈ <b>21.6 PB / 5 yr</b>; peak <b>1 M writes/s</b>",
  "One relational primary: ~<b>10–50 k durable indexed writes/s</b> and ~10–20 TB practical NVMe <i>(illustrative)</i> — <b>20–100× over</b>",
  "A single PostgreSQL table saturates 20× below peak writes, fills NVMe in days, and stalls on B-tree random page splits",
  "<b>Partitioned wide-column store (ScyllaDB)</b> keyed by <code>(conv_id, bucket, seq)</code> with LSM appends + hot/cold tiering",
  ["V1", "C2", "ch5"], [
 "C: Second: write rate and five-year storage.", P,
 "C: From the scale line: six hundred billion messages a month at two hundred bytes each for text and metadata is one hundred and twenty terabytes a month raw. That is one point four four petabytes a year raw, four point three two petabytes a year at three-way replication, or about twenty-one point six petabytes over five years. At peak, one million durable appends a second.", P,
 "C: Compare that with one relational primary: roughly ten to fifty thousand small durable indexed writes a second and ten to twenty terabytes of practical NVMe. We are twenty to a hundred times over on writes and a thousand times over on storage.", P,
 "C: The naive design — one PostgreSQL messages table — melts at fifty thousand writes a second and fills its disks in days.", P,
 "C: This forces a horizontally partitioned wide-column store like ScyllaDB, keyed by conversation ID and time bucket, clustered by sequence number, with LSM-tree sequential appends and hot-to-cold tiering.", P,
 "C: You will see this in V1, in challenge two for shared logs, and in chapter five as the storage crossover."],
 ref="est-storage")

estimate("Estimates · 3 of 7 · ordering contention", "86% of 20 ms windows in a hot group have racing writers",
  "1,000-member group bursting at <b>100 msg/s</b> × 20 ms write RTT = <b>2 sends in flight</b>; P(collision) = 1 − e⁻² ≈ <b>86%</b>",
  pid("S3") + " allows <b>zero</b> divergent orders or overwritten <code>seq</code> numbers",
  "Stateless writers running <code>MAX(seq)+1</code> or trusting client clocks overwrite each other's <code>seq</code> or reorder history",
  "<b>One per-conversation Raft sequencer leader</b> assigning contiguous <code>seq</code> + <code>client_msg_id</code> dedup before numbering",
  ["C1", "R1", "R2"], [
 "C: Third, the contention number — because ordering in a hot group is a race.", P,
 "C: From the scale line: a thousand-member group bursting to a hundred messages a second. With a twenty-millisecond write round-trip, there are an average of two concurrent sends in flight at once. By Poisson arrivals, the probability of at least one overlapping write in a twenty-millisecond window is one minus e to the minus two: about eighty-six percent.", P,
 f"C: The threshold is not a machine limit, it's {ps('S3')}: zero divergent orders and zero overwritten sequence numbers.", P,
 "C: The naive design — stateless message pods reading MAX sequence plus one, or trusting client timestamps — collides in eighty-six percent of active windows, overwriting messages or breaking cursor sync.", P,
 "C: This forces a single per-conversation Raft sequencer leader that checks the client message ID dedup map before assigning the next contiguous sequence number.", P,
 "C: That is challenge one, and it is the exact number that breaks runner-ups R1 and R2."],
 ref="est-contention", kind="contention")

estimate("Estimates · 4 of 7 · group fan-out amplification", "100 k inbox writes/s from ONE bursty 1,000-member group",
  "100 msg/s × <b>1,000 members</b> = <b>100 k inbox writes/s</b> for one group (10% group traffic × 100 avg members = <b>10×</b> total DB load)",
  "Amplifying writes 10×–1,000× breaks storage cost (~21.6 PB → > 200 PB) and turns every Edit into 1,000 updates",
  "Per-member inbox copies: every group message writes 1,000 rows, and retroactive Edit/Delete must chase 1,000 copies",
  "<b>Shared conversation log (1 write)</b> + lightweight per-user <code>inbox_index</code> + async Kafka delivery workers",
  ["C2", "V2"], [
 "C: Fourth: group fan-out write amplification.", P,
 "C: Take that same thousand-member group bursting at a hundred messages a second. If you copy each message into every member's inbox table, one single group generates one hundred thousand database writes a second. Even if only ten percent of platform traffic is in groups averaging a hundred members, total storage writes jump tenfold — turning twenty-one petabytes into over two hundred.", P,
 "C: That crosses both our storage cost ceiling and our edit-and-delete requirement.", P,
 "C: The naive design — per-member inbox copies — melts storage and turns a single retroactive edit or delete into a thousand row updates.", P,
 "C: So this forces a shared conversation log: one durable message write per send, a tiny per-user inbox change index for sync, and asynchronous Kafka delivery workers.", P,
 "C: That drives challenge two and version two."],
 ref="est-fanout")

estimate("Estimates · 5 of 7 · the million-receipt trap", "100 M receipt frames/s from ONE 1,000-member group",
  "1,000 readers × 999 recipients ≈ <b>1,000,000 receipt frames/msg</b>; × 100 msg/s = <b>100 M frames/s</b> (<b>100×</b> platform peak!)",
  "Total platform message peak is <b>1 M msg/s</b>: receipts would consume 100× the entire chat fleet's egress",
  "Broadcasting every per-reader receipt on the live message path starves real chat messages on the gateways",
  "<b>Cumulative cursor receipts (<code>up_to_seq</code>)</b>, a separate low-priority receipt service, and <b>aggregation above 50 members</b>",
  ["C3", "V3"], [
 "C: Fifth: the scale trap most candidates miss — read receipts in large groups.", P,
 "C: In a thousand-member group, one message is read by a thousand people. If each read receipt is broadcast to the other nine hundred and ninety-nine members, that is roughly one million receipt deliveries for a single message. At a hundred messages a second, one group triggers one hundred million receipt frames a second — a hundred times the entire platform's message peak.", P,
 "C: That completely blows past our gateway and delivery worker capacity.", P,
 "C: The naive design treats receipts like normal chat messages and fans them out on the same lane, starving real messages.", P,
 "C: This forces three rules: cumulative cursor receipts so one up-to-sequence covers a hundred messages, a dedicated low-priority receipt service, and on-demand aggregation — 'read by 412' — for groups over fifty members.", P,
 "C: That is challenge three and version three."],
 ref="est-receipts")

estimate("Estimates · 6 of 7 · reconnect storm on gateway crash", "1 dead gateway = 100 k TLS handshakes/s & 100 k syncs/s",
  "<b>500 k sockets</b> on 1 host reconnect in 5 s = <b>100 k TLS/s</b> + <b>100 k SYNC reads/s</b> on one region",
  "~<b>20 k TLS handshakes/s</b> per LB tier; ~<b>50 k sync reads/s</b> per shard <i>(illustrative)</i> — <b>2–5× over</b>",
  "Immediate client reconnect + full history replay cascades across surviving gateways and knocks out the region",
  "<b>Client jittered backoff (60 s → ~8.3 k/s)</b>, TLS 1.3 session resumption, cursor-delta <code>SYNC</code>, and admission control",
  ["C4"], [
 "C: Sixth: what happens when one gateway dies?", P,
 "C: From estimate one, each gateway holds five hundred thousand WebSockets. If it crashes and clients reconnect immediately within five seconds, that is one hundred thousand TLS handshakes a second and one hundred thousand sync queries a second hitting the surviving fleet.", P,
 "C: Compared with roughly twenty thousand full TLS handshakes a second per load-balancer tier and fifty thousand sync reads a second, we are two to five times over capacity.", P,
 "C: The naive design — reconnect immediately and replay full chat history — causes a cascading regional outage.", P,
 "C: This forces client-side exponential jittered backoff spread over sixty seconds — dropping the rate to about eight thousand a second — plus TLS 1.3 session resumption, cursor-delta sync, and token-bucket admission control.", P,
 "C: That is challenge four."],
 ref="est-reconnect")

estimate("Estimates · 7 of 7 · latency budget", "500 ms p99 budget: 300 ms allocated, 200 ms spare",
  "60 ms WS in + <b>90 ms Raft seq & ScyllaDB quorum</b> + 60 ms Kafka & Redis + 90 ms WS out = <b>300 ms</b> · <b>200 ms spare</b>",
  pid("L1") + ": <b>500 ms p99</b> end-to-end online delivery target",
  "Synchronous 1,000-way fan-out or cross-region consensus blows past 500 ms before the recipient ever sees the frame",
  "<b>Local-region Raft + ScyllaDB quorum</b> on send, and <b>async Kafka fan-out</b> with pipelined Redis lookups",
  ["V1", "C5"], [
 "C: Seventh: the end-to-end latency budget, derived by subtraction from our five hundred millisecond p99 target.", P,
 "C: Sixty milliseconds from the sender's phone to the chat gateway. Ninety milliseconds for the Raft sequencer and ScyllaDB local quorum append. Sixty milliseconds for Kafka and the batched Redis session lookup. Ninety milliseconds from the recipient's gateway to their phone. Total: three hundred milliseconds, leaving two hundred milliseconds of spare.", P,
 f"C: The threshold is {ps('L1')}: five hundred milliseconds at p99.", P,
 "C: Any design that fans out synchronously to a thousand gateways before ACKing, or waits on cross-region quorum, blows past five hundred milliseconds.", P,
 "C: So we keep the write path strictly local-region and decouple fan-out over Kafka. The two hundred millisecond spare absorbs GC pauses, cross-AZ hops, and mobile jitter.", P,
 "C: We verify this budget end to end with synthetic probe devices in challenge five."],
 ref="est-budget", kind="budget")

S(dia("Estimates · latency budget bar", "300 ms allocated across four hops, 200 ms spare for tail jitter", "fig-budget",
      cap="Online delivery budget: 60 + 90 + 60 + 90 = 300 ms allocated, 200 ms spare"), [
 "C: Here is the five hundred millisecond budget as one bar: sixty milliseconds in, ninety for Raft plus ScyllaDB quorum, sixty for Kafka plus Redis lookup, ninety out to the recipient, and two hundred milliseconds of spare for tail jitter."])

S(plain("Estimates · summary", "Seven numbers, seven forced architectural decisions", table(["Estimate", "Arithmetic", "Decision it forces"], [
  ["<b>~200–300 gateways</b>", "100 M × 20 KB ≈ 2 TB; ÷ 500 k/host", "Dedicated logic-free WS gateway tier + drain"],
  ["<b>1 M/s · ~21.6 PB/5 yr</b>", "600 B/mo × 200 B × 3 repl × 5 yr", "ScyllaDB by <code>(conv_id, seq)</code> + tiering"],
  ["<b>~86% hot collisions</b>", "100 msg/s × 20 ms RTT → 1 − e⁻²", "Per-conv Raft sequencer + dedup-before-seq"],
  ["<b>100 k inbox writes/s</b>", "100 msg/s × 1,000 members (1 group)", "Shared conversation log + inbox change index"],
  ["<b>100 M receipts/s</b>", "1,000 × 999 × 100 msg/s (1 group)", "Cumulative cursors + aggregate > 50 members"],
  ["<b>100 k reconnects/s</b>", "500 k sockets ÷ 5 s on 1 dead GW", "60 s jitter + TLS 1.3 resumption + delta SYNC"],
  ["<b>300 ms / 500 ms p99</b>", "60 + 90 + 60 + 90 ms (200 ms spare)", "Local-region quorum + async Kafka fan-out"]], "bt xs")), [
 "C: All seven numbers in one summary table.", P,
 "C: Two to three hundred gateways force a dedicated connection tier.", P,
 "C: One million writes a second and twenty-one point six petabytes force ScyllaDB with hot-cold tiering.", P,
 "C: Eighty-six percent hot-group collisions force a per-conversation Raft sequencer with dedup.", P,
 "C: One hundred thousand inbox writes a second force a shared conversation log.", P,
 "C: One hundred million group receipt frames force cumulative cursors and aggregation above fifty members.", P,
 "C: One hundred thousand reconnects force jittered backoff and TLS resumption.", P,
 "C: And the three-hundred-millisecond budget forces local-region quorum and async Kafka fan-out."])
