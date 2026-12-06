# SD-102 · Reactive multi-platform object sync engine (local-first state sync) — reference-solution outline (six-chapter, C4-first format)

Format: derivation-first · Target level: staff (EM layer as one recap row, one follow-up and the SLOs of challenge 5) · Target
length: 80–95 min (60–120 typical) · Words: ~10,500 · 5 challenges. Slides and narration: `src/*.py`; C4: `../workspace.dsl` +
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
  no lost edit, one order) · trade-offs (partial vs full sync, conflict policy, fan-out by key vs by query) · depth (fingerprints,
  cursors, rebase, scope tombstones) · operations (deploys without storms, lag, divergence audits, revocation canaries).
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
- **IN / OUT**: in — client store and mutation queue, subscriptions, the change feed and invalidation, deltas, revocation,
  offline, deploys. Out — rich-text co-editing inside a description (SD-19), attachment bytes (SD-18), notifications, defining
  the permission model (memberships are data we sync), reporting (SD-101).
- **C4 context (L1)**: member → system `[WebSocket]` · admin → system `[WebSocket]` · automations → system `[HTTPS]` · member
  → search service `[HTTPS]` · system → search service `[Events]` (async, the change feed).
- **Background primer** (3 slides, `Background · local-first sync n of 3`): the overlay (`primer-overlay`), the ordered feed and
  a cursor (`primer-cursor`), vocabulary with *where used*. Sources named aloud: the Ink & Switch essay "Local-first software"
  (2019) and the PostgreSQL documentation on logical decoding.
- **The core is three things**: a query-shaped replica per client with an overlay of pending edits; one ordered change feed
  per workspace that everything follows by cursor; and access as data in that same feed.

## 2 · Back-of-the-envelope — the causal chain (GUIDELINES §3.3)

| Ref | Number | From (scale line) | Arithmetic | Threshold (labelled) | Naive design and how it breaks | Forces | Used in |
|---|---|---|---|---|---|---|---|
| E-store | 5 GB vs 40 MB | total | 5 M × 1 KB = 5 GB; 5 GB at 10 Mbit/s ≈ 67 min · working set 20 projects × 2,000 = 40 k × 1 KB = 40 MB ≈ 32 s | a phone app's store budget ~200 MB (illustrative) | sync the whole workspace: 25 × the budget, an hour to first open | partial sync by declarative projections; search server-side | V1, ch5 |
| E-fanout | 400 k deltas/s | peak | 50 k writes/s × ~8 open sessions per changed object | one PostgreSQL shard ≈ 10 k projection queries/s (illustrative) | re-run each affected subscription: 400 k queries/s; one hot workspace: 10,000 × 5,000 = 50 M re-runs on one shard | invalidate by key; the change's after-image is the data; diff in memory | C2 |
| E-delta | 2 MB vs 100 B | peak | a board 2,000 × 1 KB = 2 MB; a patch ≈ 100 B (20,000 ×) · fingerprints 2 M × 5 k × 16 B = 160 GB = 40 × 4 GB | a phone at 10 Mbit/s: 2 MB = 1.6 s per change | resend the query result: 400 k × 2 MB = 800 GB/s, 1.6 s a change on a phone | per-session fingerprints on the broker; send changed fields, entered, left | V1, C4 |
| E-revoke | 4,950 vs 9.9 M | peak | p7 made private: 4,950 of 5,000 sessions lose it × ~2,000 tasks = 9.9 M tombstones ≈ 400 MB · resync 4,950 × 40 MB ≈ 200 GB | `S1-revoked-means-gone`: 1 s online | per-object tombstones, or a full resync of every affected session (R2) | one scope tombstone per session, on a priority lane; reach re-checked per held object | R2, C1, C2 |
| E-reconnect | 40 brokers; 250 M rows a restart | peak | 2 M ÷ 50 k sockets = 40 · a monolith restart: 50 k × 5 k rows = 250 M rows in ~30 s ≈ 8 M rows/s | the DB fleet's spare ≈ 1 M rows/s (illustrative) | sync servers that hold sockets and run queries, rolled one at a time: each step a stampede | brokers apart from loaders; resumable cursors; jittered drain: 2 M over 30 min ≈ 1,100/s | C4 |
| E-conflict | ~12 objects, ~1–2 fields | volume | 5 days offline, 50 queued edits; 5 %/day of a working set changes → 25 % → ~12 edits on changed objects; 15 fields, ~2 touched → 12 × 2/15 ≈ 1.6 | `S2-no-lost-edit` | last-write-wins on the whole object: ~12 edits lost silently | field-level by server order; named mutators re-run on current state (rebase); rejections surfaced | C3 |
| E-budget | 500 ms, stage by stage | NFR | 500 − 100 CDC − 80 invalidator (50 ms window) − 20 broker − 150 socket to phone − 30 apply = 120 ms spare | `L1-live-in-500ms` | poll every 2 s: the wait alone averages 1 s | push on the open socket; no DB read on the path; window ≤ 50 ms | V1, R1, C1, C2 |

Budget bar: CDC 100 · invalidator 80 · broker 20 · socket 150 · apply 30 · spare 120 (of 500 ms).
Summary table: the seven rows plus catch-up vs reset (5 days × 5 % × 40 k = 10 k patches ≈ 1 MB vs a 40 MB reset; the log keeps
7 days ≈ 9 B entries ≈ 1 TB).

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
| patch (id, v, set) | FR3, S2 | 3.1 |
| cursor | FR4 | 3.1 |
| q, hits | FR5, S1 | 3.1 |
| evict (scope, keep), hello scope_v | S1 | challenge 1, NEW |
| catching_up | L1 | challenge 2, NEW |
| rejected (id, reason) | S2 | challenge 3, NEW |
| hello schema; reconnect after_ms | FR4, L1 | challenge 4, NEW |
| audit (sub, hash, seq) | S2 | challenge 5, NEW |

Closing slide: the table of all interfaces.

### 3.2 Entities and names

Conceptual (Chen, `erd-concept`): TASK, PROJECT, MEMBER · TASK **HOMED IN** PROJECT (N:M) · MEMBER **BELONGS TO** PROJECT
(N:M). Protected cardinality: **a task reaches a member through any of its homes**; lose every path and it must leave the
device (S1).
Naming (`3.2 · naming and boundaries`): "object" is three things — the server row (PostgreSQL, the truth), the change (the feed,
ordered), the client copy (local, a version and maybe an overlay); and "subscription", not "query result": the server keeps
which objects each session holds, not the answer.

### 3.3 Physical model, column group by column group

Stages (`ERD(stages=…)`): `3a 3b 3c C1 C3 C4`

| Step | Slide / figure | Adds | Because |
|---|---|---|---|
| 3a | `erd-3a` | workspace (ws_id, seq) · task (ws_id, task_id) · title, status, assignee_id · version | one order per workspace; client-allocated IDs for offline creates; FR2 fields; version = the commit's seq |
| 3b | `erd-3b` | task_home (ws_id, project_id, task_id) · project (project_id, visibility) · member (project_id, user_id) | N:M homes; who may see a project |
| 3c | `erd-3c` | local_row (object_id, version, data) · local_meta (ws_id, cursor_seq) · session_object (session_id, object_id, version) | FR1 on disk; FR4 cursor; deltas only (E-delta) |
| C1 | `erd-c1` | session_object.homes · local_meta.scope_v | reach re-checked per held object; purge on reconnect |
| C3 | `erd-c3` | pending_mutation (mutation_id, name, args) · client_state (client_id, last_mutation) | rebase; apply once |
| C4 | `erd-c4` | local_meta.schema_v | old binaries |

Lifecycle (`state-object-v1`): the client copy of an object — Absent → Synced (put) → Pending (local edit) → Synced (ack) ·
Synced → Absent (delete). Evicted and the mutation's own lifecycle (`state-mutation`) arrive in challenges 1 and 3.

## 4 · The design, driven by challenges

**V1** (`v1`): client SDK (IndexedDB · SQLite) ↔ sync server (Go, WebSocket) → work graph DB (PostgreSQL, sharded by workspace)
→ change log (logical decoding into Kafka, partitioned by workspace) → sync server re-runs the affected subscriptions, diffs
against per-session fingerprints and pushes deltas; automations → sync server; client → search service. Flow `flow-v1`. Tech
cards: client SDK, change log.

### Challenges

| # | Challenge | Case (sequence) | Break | Options → runner-ups → mechanism | Fix (view) | ERD / API delta | Version | Push → second fix |
|:-:|---|---|---|---|---|---|---|---|
| 1 | Removed, but still on the laptop (**crux**, a race with later updates) | `seq-c1-leak` | `revoke-break` (comp-sync, shown whole first as `comp-sync-v1`) | matrix (5) → R1 lease on local data, R2 resync on every access change → M1 access as data in the same feed; reach re-checked; scope tombstones | `seq-evict`, `revoke-fix`; tech: sync server | `erd-c1` / `evict`, `scope_v` | zoom | offline 5 days → `seq-purge`, `purge-fix`: purge before render; key lease |
| 2 | 10,000 tasks, 5,000 screens | `seq-c2-storm` | `v1-break` | matrix (4) → M2 invalidate by key, after-images, coalesce | `v2`, `seq-fanout`, `fanout-fix`; tech: invalidator | — / `catching_up` | **V2** | the admin makes p7 private at the same moment → `seq-lanes`, `lanes-fix`: priority lane, per-workspace budgets, shed order |
| 3 | Five days offline, fifty edits | `seq-c3-offline` | `rebase-break` (comp-client, shown whole first) | matrix (5) → M3 named mutators, field-level order, rebase | `seq-rebase`, `rebase-fix`, pseudocode, `state-mutation`; tech: work graph DB | `erd-c3` / `rejected` | zoom | six tabs → `tabs-fix`: one leader tab, a tab bus |
| 4 | Deploy at 10 a.m. | `seq-c4-deploy` | `v2-break` | M4 brokers apart from loaders; drain with cursors | `v3`, `seq-drain`; tech: loader, cache | — / `reconnect after_ms` | **V3** | phones three versions old → `mig-fix`: schema negotiation, N−2, reset; `erd-c4` / `schema` |
| 5 | How would you know a client is wrong? | trace (days of one client: no exchange) | — | divergence audits, revocation canaries, lag SLOs | `audit-fix`, symptom pairs | — / `audit` | zoom | the audit itself wrong → inside canaries, silence pages |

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

Badges: client "M3 overlay + rebase", sync "M1 reach, tombstones", inval "M2 by key, lanes", loader "M4 stateless, drains
apart", log "one order per workspace". recap-sync, recap-client. The whole physical ERD once (`erd-physical`). Stack. Mistakes
(6). Follow-ups: data residency, a new object type from another team, a 50 k-task export, end-to-end encryption, the three-team
split (EM). Close.

## C4 plan (`workspace.dsl` + `views.json`)

| View key | From | Overlays | Used on |
|---|---|---|---|
| c4-context | exported | steps | ch1 |
| containers | exported master | — | — |
| v1, flow-v1, v1-break, v2, v2-break, v3 | containers | hide / new / flow / breaks | ch4 |
| ru-lease, ru-resync | containers | V1's hide + runner_up | ch4.1 |
| comp-sync, comp-sync-v1 | exported / hide loader | grouped steps | ch4.1 |
| revoke-break, revoke-fix, purge-fix, fanout-fix, lanes-fix, audit-fix | comp-sync | keep + breaks / fix | ch4.1, 4.2, 4.5 |
| comp-client | exported | grouped steps | ch4.3 |
| rebase-break, rebase-fix, tabs-fix, mig-fix | comp-client | keep + breaks / fix | ch4.3, 4.4 |
| recap, recap-sync, recap-client | containers / comp-* | badges | ch6 |
| alt | exported | alternate | ch5 |

## Canon check

| Point the standard treatments make | Covered where / dismissed why |
|---|---|
| Local store, optimistic writes, offline queue | primer, 3.1 FR2/FR4, comp-client, challenge 3 |
| Partial sync by query vs full replica | E-store, 3.1 subscribe, V1, chapter 5 (full replica as the alternate) |
| Change feed from the database log with sequence numbers | primer, V1, tech card change log |
| Fan-out by invalidation, not by re-query; minimal deltas | E-fanout, E-delta, challenge 2 |
| Dedup of objects across overlapping subscriptions | 3.2 naming (subscription keeps held objects), session_object, challenge 1 (reach) |
| Client-allocated IDs | 3.3 step 3a |
| Permission revocation as eviction | challenge 1 (crux, R1, R2), challenge 2 push |
| Conflict resolution: LWW vs server mutators, rebase | E-conflict, challenge 3 |
| Multi-tab coordination | challenge 3 push |
| Schema migrations across old mobile binaries | challenge 4 push |
| Rolling deploys without reconnect storms | E-reconnect, challenge 4 |
| Noisy neighbours, backpressure, shedding | challenge 2 push |
| CRDTs for everything | challenge 3 options, dismissed for invariants; rich text is SD-19 |
| SLOs, divergence detection | challenge 5 |
| Team split (platform, SDK, feature teams) | follow-up, recap row |

## Budget

| Chapter | Minutes | Words | Logical slides |
|---|---|---|---|
| 1 · Prompt + context (incl. primer) | 10 | 1,200 | 17 |
| 2 · Estimates | 11 | 1,300 | 10 |
| 3 · API + data (3.1 · 3.2 · 3.3) | 17 | 2,000 | 21 |
| 4 · Design + challenges (incl. runner-ups) | 45 | 5,300 | 80 |
| 5 · Alternate | 2 | 220 | 3 |
| 6 · Recap | 5 | 600 | 9 |
