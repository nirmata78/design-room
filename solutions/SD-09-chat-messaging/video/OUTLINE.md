# SD-09 · Chat / messaging (1:1 and groups) — reference-solution outline (six-chapter, C4-first format)

Format: derivation-first · Target level: staff (manager layer as one recap row) · Target length: 85 min (60–120 typical, hard limit 300) · Words: ~10,500 (~8,000–15,000 typical)
Worked example: `solutions/SD-39-ride-matching/video/OUTLINE.md`. Format: `.claude/skills/reference-solution/GUIDELINES.md` (§3.3–§3.5, §4.2).

## Thesis and hook

- **Thesis** (one sentence, key-line voice): Start from the mailbox, not the socket: append every message durably to its conversation log with a server-assigned sequence number before acknowledging the sender, and let every device catch up by cursor — the WebSocket push only delivers early.
- **Hook** (why it is harder than it looks, as one picture): One billion users, one hundred million open sockets, and one 1,000-member group sending a hundred messages a second — where read receipts alone can explode to one hundred million frames a second if you treat chat as a socket problem instead of a sequenced mailbox.

## Scale line (GUIDELINES §3.1)

Volume per month: 1 B monthly active users (500 M daily active), **600 B messages/month** (~20 B/day, ~230 k msg/s average), **100 M concurrently connected devices** (up to 5 per user). · Total over the retention period: indefinite history, sized for **5 years** (~36 T messages, ~7.2 PB raw, **~21.6 PB 3× replicated**). · Peak and its cause: **1 M messages/sec peak** (~4.3× average, evening rush / New Year's Eve), **100 M concurrent WebSockets**, and **1,000-member groups** bursting to **100 msg/s** with **1,000 readers per message**.
(every number below names which of these it starts from)

## 1 · Prompt, clarifying Q&A and C4 context

- **Before you watch** (GUIDELINES §3.7):
  - *Assumed:* C4 diagrams, WebSockets vs HTTP, Kafka partitioned logs, Raft leader election, wide-column stores (ScyllaDB/Cassandra), Redis TTL keys.
  - *Explained here:* **Mailbox-first cursor sync** (end of chapter 1, 2 slides; `theory/09-real-time-and-connections.md`), **partitioned Raft sequencing** (challenge 1; `theory/06-messaging-and-streams.md`, `theory/07-correctness-under-failure.md`).
- **What this question grades** (weak · strong):
  - Requirements: Weak: assumes 1:1 sockets only, skips multi-device and group size. Strong: locks 100 M sockets, 5 devices/user, 1,000-member groups, indefinite history, and store-before-deliver.
  - Correctness: Weak: pushes to socket then writes async; orders by client timestamps. Strong: durable append + server-assigned per-conversation `seq` + `client_msg_id` dedup before numbering.
  - Trade-offs: Weak: fans out 1,000 inbox copies and broadcasts every read receipt. Strong: shared conversation log + inbox change index + cumulative cursor receipts aggregated in large groups.
  - Depth: Weak: names Kafka and Redis without explaining Raft failover, dedup window, or reconnect storms. Strong: walks Raft term failover, lost-ACK dedup, jittered backoff + TLS resumption, and schema evolution.
  - Operations: Weak: alerts on HTTP 5xx and CPU only. Strong: synthetic probe devices measuring end-to-end delivery latency and zero-loss/zero-dup invariants, plus hot/cold storage tiering.
- **Clarifying questions** (5):
  1. *Scale & devices?* 1 B users, 100 M concurrently connected, up to 5 devices per user. → Dedicated WebSocket gateway tier + per-device cursors.
  2. *Message rate & group size?* 1 M msg/s peak; groups up to 1,000 members. → Shared conversation log + aggregated receipts for big groups.
  3. *Worse to lose a message or show a duplicate?* Both are banned: zero loss after ✓ sent, zero duplicates, identical order for every participant. → Store-before-ACK, server `seq`, `client_msg_id` idempotency.
  4. *Receipts & history?* Sent, delivered, read receipts; full history kept indefinitely and searchable by user. → Separate receipt lane, tiered wide-column storage, async search index.
  5. *Media & end-to-end encryption?* Text only (media out); assume not E2E, but state what E2E would change. → Server-side search stays in scope; E2E trade-off addressed in follow-ups.
- **FR1–FR5**:
  - `FR1` Send: send a text message to a 1:1 or group conversation (≤ 1,000 members) and receive a durable sent ACK (`✓`).
  - `FR2` Deliver: push messages in real time to online recipients across up to 5 devices; wake offline devices via push notifications.
  - `FR3` Sync: catch up missed messages in order after offline periods or reconnects, converging all devices.
  - `FR4` Receipts: record and surface delivered (`✓✓`) and read (`✓✓` blue / count) status.
  - `FR5` History: paginate older conversation history and search a user's messages.
- **NFRs** (initial targets):
  - Online delivery latency: **p99 < 500 ms** end-to-end (`SEND` → recipient `MSG`).
  - Send availability: **99.99%** (≤ 52 min/year downtime).
  - Durability: **zero message loss** once the sender receives `ACK` (`✓`).
  - Ordering: **strict total order per conversation**, identical on every device.
  - Retention: **indefinite** (sized for 5 years, ~21.6 PB 3× replicated).
- **Properties**:
  - Safety: `S1-no-loss-after-ack` (once `ACK` is sent, the message is durably replicated), `S2-no-duplicate-send` (retrying with the same `client_msg_id` never creates a second `seq`), `S3-per-conv-total-order` (every participant and device sees the same `seq` order).
  - Liveness: `L1-online-under-500ms` (online recipients receive messages within 500 ms p99), `L2-offline-device-converges` (reconnecting devices catch up every missed message by cursor).
- **IN / OUT** of scope:
  - IN: 1:1 and group text messaging (≤ 1,000 members), multi-device (≤ 5), sent/delivered/read receipts, offline cursor sync, indefinite history + user search, edit/delete for everyone.
  - OUT: media/attachments, voice/video calls, end-to-end encryption (discussed as delta in follow-ups), spam/moderation, the push-notification platform internals (SD-12), online presence indicators (SD-13).
- **C4 context (L1)**: `sender` (Sender device) `[WebSocket]` → `chat` (Chat & Messaging) ← `[WebSocket]` `recip` (Recipient devices); `chat` → `[HTTPS]` `push` (Push platform, SD-12). Sync `[WebSocket]` vs async `[HTTPS / Push]` boundaries drawn distinctly.
- **Background primer** (2 slides): **Mailbox-first cursor sync** — picture of one shared sequenced conversation log (`seq 41, 42, 43`) with two device cursors (phone at `43` live, laptop at `41` offline catching up `> 41`); vocabulary table (`seq`, `client_msg_id`, `cursor`, `shared log`, `inbox index`); sources: `theory/09-real-time-and-connections.md`, Discord & Slack engineering blogs.
- **The core is 3 things**: (1) a sequenced durable conversation log, (2) per-device cursors that unify online and offline, (3) a stateless-logic connection gateway tier decoupled from delivery and receipts.

## 2 · Back-of-the-envelope — the causal chain (GUIDELINES §3.3)

| Ref | Number | From (scale line) | Arithmetic | Threshold (labelled) | Naive design and how it breaks | Forces | Used in |
|---|---|---|---|---|---|---|---|
| `est-gw` | ~200–300 gateway hosts (~2 TB RAM) | 100 M concurrent devices | 100 M × 20 KB ≈ 2 TB RAM; 100 M ÷ 500 k sockets/host = 200 hosts (~300 w/ zone headroom) | ~500 k open TLS WebSockets per Linux host (illustrative) | Co-locate WebSockets on app pods → deploys drop 500 k users and RAM pins stateless scaling | Dedicated logic-free WebSocket gateway tier + graceful drain | `V1`, `C4`, `ch5` |
| `est-storage` | 1 M writes/s peak · ~21.6 PB / 5 yr | 600 B msg/mo; 1 M msg/s peak | 600 B × 200 B = 120 TB/mo raw = 1.44 PB/yr raw × 3 = 4.32 PB/yr repl ≈ 21.6 PB / 5 yr | Single relational primary: ~10–50 k durable indexed writes/s, ~10–20 TB NVMe (illustrative) | Single Postgres table saturates 20× below peak writes and fills NVMe in days | Partitioned wide-column store by `(conv_id, seq)` + hot/cold tiering | `V1`, `C2`, `ch5` |
| `est-contention` | ~86% colliding windows in a hot group (contention) | 1,000-member group at 100 msg/s burst | 100 msg/s × 20 ms write RTT = 2 concurrent sends in flight; P(≥ 1 collision in 20 ms) = 1 − e⁻² ≈ 86% | Stateless `MAX(seq)+1` or client clocks break under any concurrent write | Two stateless pods read `seq=41` and overwrite `seq=42`, or clock skew reorders history | Single per-conversation Raft sequencer leader + `client_msg_id` dedup before numbering | `C1`, `R1`, `R2` |
| `est-fanout` | 100 k inbox writes/s on one bursty group | 1,000-member group at 100 msg/s | 100 msg/s × 1,000 member inboxes = 100 k writes/s for ONE group (10× total DB load at 10% group traffic) | Per-member inbox copy model amplifies writes and edits by group size N | Copying messages into 1,000 inboxes melts storage and turns every Edit into 1,000 updates | Shared conversation log (1 write) + lightweight per-user inbox change index | `C2`, `V2` |
| `est-receipts` | ~1 M receipt deliveries per group msg (100 M/s burst) | 1,000-member group at 100 msg/s | 1,000 readers × 999 recipients ≈ 10⁶ deliveries/msg; × 100 msg/s = 100 M frames/s (100× platform peak) | Gateway egress & delivery worker capacity (1 M msg/s total) | Broadcasting per-reader receipts starves real messages on the same sockets | Cumulative cursor receipts (`upToSeq`), separate receipt lane, aggregate > 50 members | `C3`, `V3` |
| `est-reconnect` | 100 k reconnects/s & syncs/s on 1 dead gateway | 500 k sockets/host | 500 k dropped sockets reconnecting in 5 s = 100 k TLS handshakes/s + 100 k `SYNC` reads/s | ~20 k TLS handshakes/s per LB tier; ~50 k sync reads/s (illustrative) | Thundering herd knocks over surviving gateways and the sync store | Client jittered backoff (60 s → ~8.3 k/s), TLS 1.3 resumption, cursor-delta sync, admission control | `C4` |
| `est-budget` | 500 ms p99 online delivery budget (budget) | NFR: p99 < 500 ms | 60 ms WS in + 90 ms seq & quorum write + 60 ms Kafka & registry + 90 ms WS out = 300 ms · **200 ms spare** | 500 ms p99 end-to-end delivery target | Synchronous 1,000-way fan-out or cross-region quorum blows past 500 ms | Async decoupled delivery via Kafka + local-region quorum write | `V1`, `C5` |

Budget bar: 60 ms (Client → GW) + 90 ms (Seq + ScyllaDB quorum) + 60 ms (Kafka + Registry) + 90 ms (GW → Recipient) = 300 ms allocated, 200 ms spare (absorbs GC pauses, cross-AZ hops, mobile jitter).

## 3 · API contracts and the data model, derived (GUIDELINES §3.4, §3.5)

### 3.1 Journeys → API

| Journey (FR) | Actor steps (what is known at each) | Endpoint and why (NFR or number) | Fields, each with its tag | Cut aloud |
|---|---|---|---|---|
| FR1 Send | Phone holds `(conv_id, client_msg_id, body)` → GW → Message svc assigns `seq` + writes → `ACK` | WebSocket `SEND` / `ACK` (100 M persistent sockets open; avoids 1 M/s HTTP setup) | `conv_id` (`FR1`), `client_msg_id` (`S2`), `body` (`FR1`) → `seq` (`S3`), `server_ts` (`FR5`), `status` (`S1`) | `client_ts` (clocks lie, breaks `S3`), `recipient_ids[]` (server owns membership) |
| FR2 Deliver & FR3 Sync | Online: GW pushes `MSG`. Offline: device sends `SYNC {cursors}` → streams `MSG...` → `LIVE` | WebSocket `MSG` + `SYNC` (cursor deltas keep 500 k reconnects cheap) | `conv_id` (`FR2`), `seq` (`S3`), `sender_id` (`FR2`), `body` (`FR2`), `server_ts` (`FR5`); `cursors` (`FR3`, `L2`), `device_id` (`FR3`) | `per_msg_receipt_list` (explodes payload 1,000× in groups) |
| FR4 Receipts & FR5 History | Device sends cumulative `RECEIPT` (`up_to_seq`). Scroll/search uses REST `GET /v1/conversations/{id}/messages` | WS `RECEIPT` (cumulative cursor) + REST `GET` (cold history is cacheable, off live WS lane) | `conv_id` (`FR4`), `type` (`FR4`), `up_to_seq` (`FR4`); `before_seq` (`FR5`), `limit` (`FR5`), `items[]` (`FR5`) | `acked_seq_array[]` (replaced by single cumulative `up_to_seq`) |

| Field | Needed by (FR / property / consumer) | Introduced in |
|---|---|---|
| `conv_id`, `body` | `FR1` | 3.1 |
| `client_msg_id` | `S2-no-duplicate-send` | 3.1 |
| `seq` | `S3-per-conv-total-order` | 3.1 |
| `server_ts` | `FR5` | 3.1 |
| `status` | `S1-no-loss-after-ack` | 3.1 |
| `cursors`, `device_id` | `FR3`, `L2-offline-device-converges` | 3.1 |
| `up_to_seq`, `type` | `FR4` | 3.1 |
| `before_seq`, `limit` | `FR5` | 3.1 |
| `deduped`, `raft_term` | `S2-no-duplicate-send` | Challenge 1 (NEW) |
| `op`, `target_seq`, `v` | `FR1`, `L2-offline-device-converges` | Challenge 2 (NEW) |
| `read_count`, `delivered_count` | `FR4` | Challenge 3 (NEW) |

### 3.2 Entities and names

- Conceptual (Chen): `User`, `Device`, `Conversation`, `Message`, `DeviceCursor`. Relationships: `User 1:N Device` (≤ 5), `User M:N Conversation` (≤ 1,000), `Conversation 1:N Message` (ordered by `seq` — protected cardinality `S3-per-conv-total-order`), `(Device, Conversation) 1:1 DeviceCursor`.
- Naming and boundaries: `DeviceCursor` vs `Message` (hot mutable pointer per device vs immutable append-only log); `InboxIndex` vs `Conversation` (per-user "what changed" index vs shared conversation log); `SessionRegistry` (ephemeral Redis TTL soft state, never source of truth).

### 3.3 Physical model, column group by column group

Stages (`ERD(stages=("3a", "3b", "C1", "C2", "C3"))`):

| Step | Slide / figure | Adds | Because |
|---|---|---|---|
| `3a` | `erd-3a` | `conversations` (`conv_id`, `type`, `member_count`, `created_at`) + `messages` (`conv_id`, `seq`, `sender_id`, `body`, `server_ts`) | FR1 send + FR5 history ordered by `(conv_id, seq)` |
| `3b` | `erd-3b` | `device_cursors` (`user_id`, `device_id`, `conv_id`, `delivered_seq`, `read_seq`) + `session_registry` (`user_id`, `device_id`, `gateway_id`, `ttl_at`) | FR2/FR3 multi-device delivery, cursor sync, online gateway routing |
| `C1` | `erd-c1` | `messages.client_msg_id` + `conv_sequencer` (`conv_id`, `last_seq`, `raft_term`, `dedup_window`) | Challenge 1: Raft sequencing + dedup before numbering (`S2`, `S3`) |
| `C2` | `erd-c2` | `inbox_index` (`user_id`, `updated_at`, `conv_id`, `last_seq`) + `messages.edited_at`, `messages.deleted_at` | Challenge 2: group shared log catch-up + retroactive edit/delete |
| `C3` | `erd-c3` | `group_read_counts` (`conv_id`, `seq`, `read_count`, `updated_at`) | Challenge 3: aggregated read counts for large groups (> 50 members) |

Lifecycle (state machine): `Pending (local)` → `Sent (✓, durably sequenced)` → `Delivered (✓✓, device cursor)` → `Read (✓✓ blue, read cursor)`, with `Failed / Retry` back to `Pending` using the same `client_msg_id`.

## 4 · The design, driven by challenges

**V1** (C4 container view): `sender`, `recip`, `gw` (Chat gateway, Go + epoll), `msg` (Message service, Go + Raft), `store` (Message store, ScyllaDB), `reg` (Session registry, Redis Cluster), `push` (Push platform, SD-12). Simplest store-before-deliver design for 1:1.
Happy-path flow (`flow-v1`): `sender->gw`, `gw->msg`, `msg->store`, `msg->reg`, `msg->gw`, `gw->recip`.
Tech cards with V1: `gw`, `store`.

### Challenges

#### Challenge 1 · Ordering, concurrent sends, and the lost ACK (CRUX, `crux=True, race=True`)
- Question: Two people in a group send at the exact same instant, and a third phone dies right before its ACK. Who decides the order, and why don't we lose or duplicate a message?
- Case: `seq-c1-race` (two stateless pods write `seq=42`, or lost ACK causes retry to mint `seq=43`).
- Break: `v1-break` (`msg` marked BREAKS).
- Options matrix: Client timestamps · Snowflake IDs + stateless writers (R1) · Redis `INCR` sequencer (R2) · Partitioned Raft sequencer + dedup-before-numbering (to be earned).
- Runner-ups: R1 (`ru-r1`, `seq-ru1-how`, `seq-ru1-breaks`, `est-contention`), R2 (`ru-r2` on `board-r2`, `seq-ru2-how`, `seq-ru2-breaks`, `est-contention`).
- Mechanism: Per-conversation Raft sequencer + `client_msg_id` dedup before numbering (`S1`, `S2`, `S3`), `seq-c1-fix`.
- Fix: `comp-msg` shown whole (`router`, `dedup`, `raft`, `writer`, `outbox`), then `zoom-msg-fix` (`dedup`, `raft`, `writer` marked FIX); pseudocode `append_message()`; ERD delta `erd-c1`; API delta (`deduped`, `raft_term`); tech card `msg`; Rejected: Cassandra LWT per message.
- Push: What if the Raft leader dies after quorum commit, before ACK reaches Alice? → Client retries same `client_msg_id`; new leader's replicated dedup table returns the original `seq`.
- Version: zoom only (stays V1).

#### Challenge 2 · Group fan-out, offline catch-up, and retroactive edit/delete (V1 → V2)
- Question: A 1,000-member group sends 100 messages/sec, half are offline, and Product adds Edit and Delete for Everyone. Does V1 hold?
- Case: `seq-c2-fanout` (sync fan-out stalls `ACK` > 500 ms; inbox copies hit 100 k writes/s and 1,000 updates per Edit).
- Break: `v1-break-c2` (`msg` and `gw` marked BREAKS).
- Mechanism: Partitioned Kafka event log (`conv_id`) + shared conversation log + per-user `inbox_index`; Edit/Delete as sequenced mutation events + single-row update (`S1`, `L1`, `L2`).
- Fix: `v2` adds `log` (Kafka) and `dlv` (Delivery workers); `comp-dlv` shown whole (`consumer`, `members`, `locator`, `pusher`, `offline`), then `zoom-dlv-fix`; ERD delta `erd-c2`; API delta (`op`, `target_seq`, `v`); tech cards `log`, `dlv`; Rejected: Per-member inbox copy fan-out.
- Push: Offline for a month with 400 active conversations on `SYNC`? → `inbox_index` lists changed conversations; stream latest 20 messages per chat newest-first; lazy-paginate older pages via REST.
- Version: **V2**.

#### Challenge 3 · The million-receipt trap (V2 → V3)
- Question: In that 1,000-member group, everyone opens the chat within ten seconds. Why did your gateways just hit 100 million frames a second?
- Case: `seq-c3-receipts` (1,000 × 999 = ~1 M receipt frames per message starving real messages).
- Break: `v2-break-c3` (`dlv` and `gw` marked BREAKS).
- Mechanism: Cumulative cursor receipts (`up_to_seq`) + dedicated low-priority receipt/sync service + thresholded aggregation (> 50 members: increment `group_read_counts`, serve on demand).
- Fix: `v3` adds `rcpt` (Receipt & sync service); ERD delta `erd-c3`; API delta (`GET .../receipts`); tech cards `rcpt`, `reg`; Rejected: Broadcast per-reader receipts in all groups.
- Push: User reads on laptop — does their phone's unread badge clear? → `READ` updates user-level `read_seq` and sends a lightweight `SYNC_READ` control event to the user's other 4 devices.
- Version: **V3**.

#### Challenge 4 · A gateway dies with 500,000 connections (zoom + protocol hardening)
- Question: One gateway node crashes with 500,000 active WebSockets. Walk me through the next ten seconds.
- Case: `seq-c4-storm` (500 k sockets reconnect in 5 s → 100 k TLS handshakes/s + 100 k `SYNC` reads/s knock over survivors).
- Break: `v3-break-c4` (`gw` and `rcpt` marked BREAKS).
- Mechanism: Client exponential jittered backoff (60 s → ~8.3 k/s) + TLS 1.3 session resumption + cursor-delta `SYNC` + admission control + graceful drain (`L1`, `L2`).
- Fix: `v3-fix-c4` (`gw` and `rcpt` marked FIX) + `seq-c4-fix`; Rejected: Immediate reconnect loop with full history replay.
- Push: Session registry still points to the dead gateway for 30 s while a message arrives? → Delivery worker gets `ECONNREFUSED`, evicts stale entry, triggers push notification; message is safe in `store`, caught on `SYNC`.
- Version: zoom/hardening (stays V3).

#### Challenge 5 · How would you know it is broken? (Observability, always last, V3 → V4)
- Question: Dashboards are green, CPU is 30%, yet users say messages arrive ten seconds late or disappear on their second phone. How would you catch that?
- Case: `seq-c5-silent` (Kafka delivery lag or stuck Raft partition stalls delivery while `ACK` 200s stay 99.99% green).
- Break: `v3-break-c5` (`log` and `dlv` marked BREAKS).
- Mechanism: Synthetic probe devices (`probe`) running continuous 1:1 and group conversations end-to-end, asserting p99 < 500 ms, zero loss, zero dup, and multi-device cursor convergence + symptom-pair diagnosis table.
- Fix: `v4` adds `probe` (Probe devices) + symptom-pair table (4 pairs); tech card `probe`; Rejected: Server-side HTTP 5xx and CPU alerts alone.
- Push: What if the probe service itself has a bug and pages on-call at 3 a.m.? → 2-of-3 quorum alerting (probe latency + Kafka consumer lag + gateway drop rate) and a separate probe-health heartbeat.
- Version: **V4**.

### Runner-ups (GUIDELINES §4.2)

| Id | Challenge | Rival | Whiteboard view (`from` + `runner_up`) | How it works (`how_seq`) | Where it breaks (`breaks_seq`) | Number (`number_ref`) | The pick keeps / adds |
|---|---|---|---|---|---|---|---|
| `R1` | 1 | Stateless Snowflake IDs | `ru-r1` (`from: containers`, V1 hide) | `seq-ru1-how` | `seq-ru1-breaks` | `est-contention` | Keeps partitioned horizontal writes; adds contiguous per-conversation `seq` with no clock-skew gaps |
| `R2` | 1 | Redis `INCR` sequencer | `ru-r2` (`from: board-r2`, V1 hide) | `seq-ru2-how` | `seq-ru2-breaks` | `est-contention` | Keeps single-authority integer `seq` per conversation; adds Raft quorum durability + dedup-before-numbering across failover |

## 5 · When you don't need all this

Simpler design (`alt`, ALTERNATE): one Go chat service (2–3 pods behind an ALB) + one PostgreSQL primary (`conv_seq` + `messages` + `LISTEN/NOTIFY` or Redis pub/sub).
What it gives up: 500 k-socket dedicated gateway tier, petabyte wide-column sharding, Kafka replayable event log, partitioned Raft sequencers.
Crossover number from chapter 2: **~20–50 k msg/s** (PostgreSQL primary write IOPS ceiling) or **~500 k concurrent sockets** (co-located deploy reconnect storms).

## 6 · Recap

Final view badges (`recap`): `gw` (`M4 · Jitter + drain`), `msg` (`M1 · Raft seq + dedup`), `store` (`M2 · Shared log`), `log` (`M2 · conv_id Kafka`), `dlv` (`M2 · Async fan-out`), `rcpt` (`M3 · Cursor receipts`), `probe` (`M5 · E2E probes`).
Component recaps: `recap-msg` (inside Message service) and `recap-dlv` (inside Delivery workers).
Whole physical ERD (`erd-physical`, `reveal="none"`). Stack table from `stack.json`. Mistakes table (5 mistakes). Follow-ups (E2E encryption, multi-region homing, 1 M broadcast channels, media attachments, EM/cost/team-seams layer). Close with the thesis.

## C4 plan (`workspace.dsl` + `views.json`)

| View key | From | Overlays | Used on |
|---|---|---|---|
| `c4-context` | exported | steps | ch1 |
| `containers` | exported (master, `video: false`) | — | — |
| `board-r2` | exported (master + `rseq`, `video: false`) | — | — |
| `v1`, `flow-v1`, `v1-break`, `v1-break-c2`, `v2`, `v2-break-c3`, `v3`, `v3-break-c4`, `v3-fix-c4`, `v3-break-c5`, `v4` | `containers` | hide / new / flow / breaks / fix | ch4 |
| `ru-r1` | `containers` | V1 hide + `runner_up` (`msg`, `store`) | ch4 (C1 R1) |
| `ru-r2` | `board-r2` | V1 hide + `runner_up` (`rseq`) | ch4 (C1 R2) |
| `comp-msg`, `zoom-msg-fix`, `recap-msg` | exported / `comp-msg` | steps / keep+fix / badges | ch4 (C1), ch6 |
| `comp-dlv`, `zoom-dlv-fix`, `recap-dlv` | exported / `comp-dlv` | steps / keep+fix / badges | ch4 (C2), ch6 |
| `recap` | `containers` | badges | ch6 |
| `alt` | exported | alternate | ch5 |

## Canon check

| Point the standard treatments make | Covered where (slide) / dismissed why |
|---|---|
| Persistent WebSocket gateway + session registry | Ch2 `est-gw`, Ch4 V1 + `gw`/`reg` tech cards |
| Store before deliver (zero loss after ✓) | Ch1 thesis + `S1`, Ch3.1 `SEND`/`ACK`, Ch4 V1 & C1 |
| Server-assigned per-conversation sequence (not client timestamps) | Ch2 `est-contention`, Ch3.1 cut `client_ts`, Ch4 C1 + R1/R2 |
| Idempotent send with `client_msg_id` & lost ACK | Ch3.1 `SEND`, Ch4 C1 dedup-before-numbering + push |
| Per-device cursors & multi-device convergence | Ch1 primer, Ch3.2/3.3 `device_cursors`, Ch4 C2/C3 |
| Group fan-out: shared log vs inbox copies | Ch2 `est-fanout`, Ch4 C2 (V2) |
| Read-receipt storm in 1,000-member groups | Ch2 `est-receipts`, Ch4 C3 (V3) |
| Gateway crash with 500 k sockets (thundering herd) | Ch2 `est-reconnect`, Ch4 C4 |
| Month-offline catch-up (`SYNC` pagination) | Ch4 C2 push |
| Retroactive edit & delete + protocol versioning | Ch4 C2 fix + API/ERD deltas |
| End-to-end encryption trade-off (search, sender keys) | Ch1 clarifying Q5 + Ch6 follow-up |
| Presence conflation trap | Ch1 OUT scope + Ch6 mistakes (points to SD-13) |
| End-to-end delivery SLI & storage tiering cost | Ch4 C5 (`probe`) + Ch6 follow-ups / `sheet.json` ops |

## Budget

Guidance, not caps: never cut a derivation step to save minutes.

| Chapter | Minutes | Words | Logical slides |
|---|---:|---:|---:|
| 1 · Prompt + context | 8 | 1,050 | 12 |
| 2 · Estimates | 13 | 1,650 | 9 |
| 3 · API + data (3.1 · 3.2 · 3.3) | 20 | 2,500 | 15 |
| 4 · Design + challenges (incl. runner-ups) | 40 | 5,000 | 52 |
| 5 · Alternate | 4 | 500 | 3 |
| 6 · Recap | 6 | 750 | 8 |
