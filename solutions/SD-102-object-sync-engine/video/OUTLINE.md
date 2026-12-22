# SD-102 · Reactive multi-platform object sync engine (local-first state sync) — reference-solution outline (six-chapter, C4-first format)

Format: derivation-first · Spec 3.1 · Target level: staff (EM layer as one recap row, one follow-up and the SLOs of challenge 3) ·
Target length: 90–100 min (60–120 typical) · Words: ~11,600 · a mature V1 and 3 challenges. Slides and narration: `src/*.py`; C4: `../workspace.dsl` +
`../views.json`; technologies: `../stack.json`. Source of the brief: the T1 cue sheet `questions/C-storage-data-consistency.md`
(SD-102). Generic and company-agnostic: no product of any vendor is named as the design; numbers are illustrative.

## Thesis and hook

- **Thesis** (key line): *Sync rows, not screens. Every client holds a permission-filtered, query-shaped replica; the server
  owns the order, the client owns the latency, and losing access is a write that must reach the device.*
- **Hook** (figure `tension`): one task, three devices at 10:02: the editor's laptop shows the change at once (0 ms), a
  colleague's phone 0.4 s later, and the laptop of a member removed from the project a second earlier must **lose** the task.

## Scale line (GUIDELINES §3.1)

Volume per month: **40 B object writes** (≈ 15 k/s average) from **10 M daily members** · Total: **30 B objects** across all
workspaces (≈ 30 TB at 1 KB); the largest workspace holds **5 M objects and 20 k members** · Peak and its cause: **50 k
writes/s and 2 M open sessions on Monday at 9 a.m.** (two regions' mornings overlap and automations fire on the hour), with
**5,000 members of one workspace online** while an automation can touch **10,000 tasks at once**.

## 1 · Prompt, clarifying Q&A and C4 context

- **Before you watch**: assumed — C4, SQL transactions, Kafka topics and consumers, WebSockets, back-of-the-envelope · explained
  here — **local-first sync: an optimistic overlay over server state, and a cursor into an ordered change feed** (three primer
  slides at the end of chapter 1); `theory/14-local-first-sync.md`, plus `theory/06-messaging-and-streams.md` (change capture).
- **Graded** (weak · strong): requirements (what fits on a phone, how fresh, what revocation means) · correctness (eviction,
  no lost edit, one order) · trade-offs (partial vs full sync, conflict policy, fan-out by key vs by query) · depth (held versions,
  cursors, the partition key, rebase, scope evictions) · operations (deploys without storms, lag, divergence audits, revocation canaries).
- **Clarifying** (5): workspace sizes and the phone (largest 5 M objects; a member works in ~20 projects → partial sync) ·
  freshness (500 ms p95 for others, own edits instant → push, local first) · offline (hours to days, up to 30 → durable queue,
  cursor, reset) · access removed (gone within 1 s online, before anything renders on reconnect → the crux) · who else writes
  (automations of 10,000 tasks; other teams add object types → declarative projections and named mutators as the contract).
- **FR1** read locally · **FR2** edit optimistically · **FR3** live updates · **FR4** offline and catch-up · **FR5** search
  beyond the local copy.
- **NFRs** (initial targets): remote edit visible p95 500 ms · local read and own edit within one frame (16 ms) · 2 M sessions,
  50 k writes/s · revocation ≤ 1 s online, before render on reconnect · offline up to 30 days · a sync outage never blocks
  local reads.
- **Properties**: `S1-revoked-means-gone` · `S2-no-lost-edit` · `L1-live-in-500ms` · `L2-instant-local`.
- **IN / OUT**: in — client store and mutation queue, subscriptions, the change feed and fan-out, deltas, revocation,
  offline, deploys. Out — rich-text co-editing inside a description (SD-19), attachment bytes (SD-18), notifications, defining
  the permission model (memberships are data we sync), reporting (SD-101).
- **C4 context (L1)**: member → system `[WebSocket]` · admin → system `[WebSocket]` · automations → system `[HTTPS]` · member
  → search service `[HTTPS]` · system → search service `[Events]` (async, the change feed).
- **Background primer** (3 slides, `Background · local-first sync n of 3`): the overlay (`primer-overlay`), the ordered feed and
  a cursor (`primer-cursor`), vocabulary with *where used*. Sources named aloud: the Ink & Switch essay "Local-first software"
  (2019) and the PostgreSQL documentation on logical decoding.
- **The core is three things**: a query-shaped replica per client with an overlay of pending edits; one ordered change feed
  per workspace that everything follows by cursor; and access as data in that same feed.

## 2 · Back-of-the-envelope — two deciding numbers, then one line each (GUIDELINES §3.3, spec 3.1)

Two numbers decide the shape; each is **derived** (`derive()`: givens with their source, numbered equations in LaTeX) and then
stated as a causal chain (`estimate(..., deciding=True)`). Both are the line against chapter 5's simpler design.

| Ref | Number | Givens | Equations | Threshold | Naive design and how it breaks | Forces | Used in |
|---|---|---|---|---|---|---|---|
| E-store | 5 GB vs 40 MB; N* ≈ 50 k | N_ws = 5 M, s ≈ 1 KB, N_m = 20 × 2,000, B = 10 Mbit/s | S_ws = N_ws·s ≈ 5 GB · t_ws = 8S_ws/B ≈ 67 min · S_m = 40 MB · N* = t*B/(8s) = 5 × 10⁴ | a phone app's store ~200 MB, first screen < 1 min | replicate the workspace: 25 × the budget, an hour | partial sync by declarative projections; search on the server | V1, ch5 |
| E-sessions | 40 servers; 400 k decisions/s; 4 GB held versions each | C = 2 M, λ_w = 50 k/s, h ≈ 8, H ≈ 5,000 | n = C/50 k = 40 · λ_d = λ_w·h = 4 × 10⁵/s · ÷ 10 k queries/s = 40 shards · M = C·H·16 B = 160 GB | 50 k sockets per server; 10 k projection queries/s per shard | one server that re-queries a view on every change | servers that own the log by workspace; after-images matched in memory against held versions | V1, C2, ch5 |

The brief (`brief()`), one line each: E-revoke 4,950 evictions not 9.9 M (R2, C1) · E-conflict ~12 → ~1.6 collisions
(contention; V1) · E-budget 500 − 100 CDC − 50 window − 20 match − 150 socket − 30 apply = 150 spare (V1, R1) · E-parts 50 MB/s →
≥ 50 partitions, 256 with headroom (V1) · E-reconnect 250 M rows a restart (C2).

Budget bar: CDC 100 · coalesce window 50 · match 20 · socket 150 · apply 30 · spare 150 (of 500 ms).

## 3 · API contracts and the data model, derived (GUIDELINES §3.4, §3.5)

### 3.1 Journeys → API (one journey per core FR)

| Journey (FR) | Actor steps (what is known at each) | Endpoint and why | Fields, each with its tag | Cut aloud |
|---|---|---|---|---|
| FR1 open a view (`j-open`) | the app knows the member (token), the view and its rows already on disk; the server knows the member's scope | one `WS /v1/sync` socket per client: 500 ms push needs a held connection; `subscribe` names a projection | Authorization (FR1, S1) · sub, query, args (FR1) · rows: seq (L1), put (FR1, S2) | SQL, table names, a page size |
| FR2 edit (`j-edit`) | the app knows the change and the member; the server knows the current row | `push` on the same socket: the order of a client's mutations matters | client, mutation id (S2) · name, args (FR2) · ack last_mutation (S2) | the whole row, a client timestamp |
| FR3 live (`j-live`) | a colleague's commit; the server knows who has it open | `delta` frames on the socket | sub, seq (FR3, L1) · patch id, v (S2) · set (FR3) | the full result |
| FR4 reconnect (`j-reconnect`) | the phone knows its cursor and its unacked mutations | `hello` first on every socket | client, cursor (FR4, S2) · then the pending mutations again (S2) | a list of object versions |
| FR5 search (`j-search`) | the member's text; only the server holds the whole workspace | `GET /v1/search` over HTTPS | q, ws (FR5) · hits ids + titles in scope (FR5, S1) | the rows themselves |

| Field | Needed by | Introduced in |
|---|---|---|
| Authorization, sub, query, args, put | FR1, S1 | 3.1 |
| seq | L1, FR4 | 3.1 |
| client, mutation id, name, args, last_mutation | FR2, S2 | 3.1 |
| put (id, v, data) · patch (id, base, v, set) · del (id, v) | FR3, S2 | 3.1 |
| catching_up | L1 | 3.1 |
| cursor | FR4 | 3.1 |
| q, hits | FR5, S1 | 3.1 |
| evict (scope, keep), hello scope_v | S1 | challenge 1, NEW |
| rejected (id, reason) | S2 | V1 |
| hello schema; reconnect after_ms | FR4, L1 | challenge 2, NEW |
| audit (sub, hash, seq) | S2 | challenge 3, NEW |

Closing slides: the table of all interfaces; put/patch/del decided per session; one delta frame with all three ops; the
protocol formally (`spec()`): AsyncAPI 3.0 operations, client frames, server frames; `wire()` pairs subscribe → rows and push →
ack; OpenAPI 3.1 for `GET /v1/search`.

### 3.2 Entities and names

Conceptual (Chen, `erd-concept`): TASK, PROJECT, MEMBER · TASK **HOMED IN** PROJECT (N:M) · MEMBER **BELONGS TO** PROJECT
(N:M). Protected cardinality: **a task reaches a member through any of its homes**; lose every path and it must leave the
device (S1).
Naming (`3.2 · naming and boundaries`): "object" is three things — the server row (PostgreSQL, the truth), the change (the feed,
ordered), the client copy (local, a version and maybe an overlay); and "subscription", not "query result": the server keeps
which objects each session holds, not the answer.

### 3.3 Physical model, column group by column group

Stages (`ERD(stages=…)`): `3a 3b 3c 3d C1 C2`

| Step | Slide / figure | Adds | Because |
|---|---|---|---|
| 3a | `erd-3a` | workspace (ws_id, seq) · task (ws_id, task_id) · title, status, assignee_id · version | one order per workspace; client-allocated IDs; version = the commit's seq |
| 3b | `erd-3b` | task_home (ws_id, project_id, task_id) · project (ws_id, project_id, visibility) · member (ws_id, project_id, user_id) | N:M homes; who may see a project |
| 3c | `erd-3c` | local_row · local_meta (ws_id, cursor_seq) · pending_mutation (mutation_id, name, args) | FR1 on disk; FR4 cursor; FR2 queue |
| 3d | `erd-3d` | session_object (held versions, broker memory) · client_state (client_id, last_mut) · task.deleted_at | deltas from memory (E-sessions); apply once; tombstones for 30-day catch-up |
| C1 | `erd-c1` | session_object.homes · member_scope (ws_id, user_id, scope_v) · local_meta.scope_v | reach per held object; purge on reconnect |
| C2 | `erd-c2` | local_meta.schema_v | old binaries |

Lifecycle of a copy (`States(stages=("3","V1","C1","C2"))`): 3 — Absent → Synced (put) → Pending (local edit) → Synced (ack) ·
Synced → Absent (del) (`state-copy-3`) · V1 — Pending → Pending (delta: rebased), Pending → Synced (rejected: rolled back)
(`state-copy-v1`) · C1 — Synced → Evicted → Absent (`state-copy-c1`) · C2 — Synced → Resetting → Synced (`state-copy-c2`) · the
recap shows it final (`state-copy`, `reveal="none"`).

## 4 · The design, driven by challenges

**V1** (`v1`), mature: client SDK (local store, durable mutation queue, rebaser) ↔ 40 sync servers (Go, WebSocket; each
owns ~6 partitions; edge routes by hash(ws_id)) → work graph DB (PostgreSQL, sharded by workspace) → change log (Debezium, one
connector per shard, one topic `ws.changes`, key ws_id, 256 partitions, 3 days) → the owning sync server reads its partitions,
coalesces each object over 50 ms, matches after-images against held versions in memory, one frame per session; automations →
sync server; client → search service (the search indexer is the topic's other consumer group). Flow `flow-v1`.

V1 in three parts:
1. Containers: `v1`, `flow-v1`; tech cards client SDK, change log; **topology slide** from `ST.topology("log")` (topic,
   producer, key, partitions, retention, consumers; why the key; why 256) and the rejected keys (task_id, project_id, a topic
   per table).
2. How a change reaches a screen: `comp-sync-v1`, `seq-fanout`, coalesce pseudocode, route pseudocode, `fanout-fix`,
   `seq-subscribe` (snapshot then tail), "what a server keeps" (nothing for a disconnected device), tech card sync server.
3. How an edit survives offline: `comp-client`, conflict policy (5 options), mechanism rebase, `seq-rebase-client`, client
   pseudocode, `seq-rebase-server`, server mutator pseudocode, who wins case by case, `state-copy-v1`, tech card work graph DB.

### Challenges

| # | Challenge | Case (sequence) | Break | Options → runner-ups → mechanism | Fix (view) | ERD / API delta | Version | Push → second fix |
|:-:|---|---|---|---|---|---|---|---|
| 1 | Removed, but still on the laptop (**crux**) | `seq-c1-leak` | `revoke-break` | matrix (5) → R1 lease, R2 resync → M1 access as data, evicted by scope | `seq-evict`, `revoke-fix`; `state-copy-c1` | `erd-c1` / `evict`, hello scope_v | V1 | offline since Monday → `seq-purge`, `purge-fix`: purge before render; a key with a lifetime |
| 2 | Deploy at 10 a.m. | `seq-c2-deploy` | `v1-break` | M2 brokers apart from loaders; partitions handed over; drain with cursors | `v2`, `seq-drain`; tech: loader, cache | `erd-c2` / `reconnect after_ms`; `state-copy-c2` | **V2** | phones three versions old → `mig-fix`: schema N and N−2, reset keeps the queue |
| 3 | How would you know a client is wrong? | trace (days: no exchange) | — | divergence audits on held versions, revocation canaries, lag SLOs | `audit-fix`, four checks | — / `audit` | zoom | the audit itself wrong → inside canaries, silence pages |

### Runner-ups (GUIDELINES §4.2: the crux, and any contested pick; ≤ 2 per challenge, ≤ 4 in all)

| Id | Challenge | Rival | Whiteboard view | How it works (`how_seq`) | Where it breaks (`breaks_seq`) | Number | The pick keeps / adds |
|---|---|---|---|---|---|---|---|
| R1 | 1 | A lease on local data | `ru-lease` (containers, V1's hide, runner_up client + sync) | `seq-ru1-how`: rows carry an expiry; the client re-validates its ids every 15 min | `seq-ru1-breaks`: a 15-min leak window; at 1 s, 2 M × 5 k = 10 B checks/s | E-budget | keeps: the client deletes what it may no longer hold · adds: the server tells it, at once, by scope |
| R2 | 1 | Resync every affected session | `ru-resync` (containers, V1's hide, runner_up sync + db) | `seq-ru2-how`: any access change → reset + re-hydrate the member's sessions | `seq-ru2-breaks`: p7 private → 4,950 × 40 MB ≈ 200 GB; a multi-homed task flickers | E-revoke | keeps: correctness by recomputation · adds: only the difference, one tombstone per scope |

## 5 · When you don't need all this

Pull with a version and a poke (`alt`, ALTERNATE): one sync server; the whole workspace in the client store; the client pulls
"changes since version v" when poked; last write wins per object; access change → reset. Gives up: partial sync, fan-out by key,
cheap revocation, deploys without storms, field-level merges. Crossover (E-store, E-reconnect): below ~50 k objects a workspace
(~50 MB) and ~50 k sessions (one server); we are at 5 M and 2 M.

## 6 · Recap

Badges: client "overlay + rebase", sync "coalesce, reach, evict", loader "stateless, drains apart", log "key ws_id, 256
partitions". recap-sync, recap-client. The whole physical ERD once (`erd-physical`); the copy's lifecycle final (`state-copy`).
Stack. Mistakes (6). Follow-ups: data residency, a new object type from another team, a 50 k-task export, end-to-end
encryption, the three-team split (EM). Close.

## C4 plan (`workspace.dsl` + `views.json`)

| View key | From | Overlays | Used on |
|---|---|---|---|
| c4-context | exported | steps | ch1 |
| containers | exported master | — | — |
| v1, flow-v1, v1-break, v2 | containers | hide / new / flow / breaks | ch4 |
| ru-lease, ru-resync | containers | V1's hide + runner_up | ch4.1 |
| comp-sync, comp-sync-v1 | exported / hide loader | grouped steps | ch4.1 |
| fanout-fix, revoke-break, revoke-fix, purge-fix, audit-fix | comp-sync | keep + breaks / fix | V1, ch4.1, 4.3 |
| comp-client | exported | grouped steps | V1 |
| mig-fix | comp-client | keep + fix | ch4.2 |
| recap, recap-sync, recap-client | containers / comp-* | badges | ch6 |
| alt | exported | alternate | ch5 |

## Canon check

| Point the standard treatments make | Covered where / dismissed why |
|---|---|
| Local store, optimistic writes, offline queue | primer, 3.1 FR2/FR4, comp-client, V1 |
| Partial sync by query vs full replica | E-store, 3.1 subscribe, V1, chapter 5 (full replica as the alternate) |
| Change feed from the database log with sequence numbers; partition key | primer, V1 topology slide, tech card change log |
| Fan-out from after-images, not by re-query; minimal deltas | E-sessions, V1 (coalesce, route, put/patch/del) |
| Dedup of objects across overlapping subscriptions | 3.2 naming (subscription keeps held objects), session_object, challenge 1 (reach) |
| Client-allocated IDs | 3.3 step 3a |
| Permission revocation as eviction | challenge 1 (crux, R1, R2) |
| Conflict resolution: LWW vs server mutators, rebase | E-conflict, V1 (client and server rebase) |
| Multi-tab coordination | V1 comp-client (leader tab, tab bus) |
| Schema migrations across old mobile binaries | challenge 2 push |
| Rolling deploys without reconnect storms | E-reconnect, challenge 2 |
| Noisy neighbours, backpressure, shedding | V1 coalesce (per-workspace budget, catching_up) |
| CRDTs for everything | V1 conflict options, dismissed for invariants; rich text is SD-19 |
| SLOs, divergence detection | challenge 3 |
| Team split (platform, SDK, feature teams) | follow-up, recap row |

## Budget

| Chapter | Minutes | Words | Logical slides |
|---|---|---|---|
| 1 · Prompt + context (incl. primer) | 15 | 1,770 | 21 |
| 2 · Estimates (2 derived + brief) | 7 | 830 | 7 |
| 3 · API + data (3.1 · 3.2 · 3.3, incl. formal spec) | 20 | 2,420 | 30 |
| 4 · Mature V1 + 3 challenges (incl. runner-ups) | 47 | 5,580 | 84 |
| 5 · Alternate | 2 | 220 | 3 |
| 6 · Recap | 7 | 790 | 10 |
