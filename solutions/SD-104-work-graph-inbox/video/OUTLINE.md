# SD-104 · Work-graph inbox & activity notifications — reference-solution outline (six-chapter, C4-first format)

Format: derivation-first · Target level: staff (EM layer as recap follow-ups and challenge 4) · Target length: **40–50 min**
(a deliberate short cut, below the 60–120 typical; see `../CUTS.md`) · Words: ~5,900 · 4 challenges. Slides and narration:
`src/*.py`; C4: `../workspace.dsl` + `../views.json`; technologies: `../stack.json`. Source of the brief: the T2 cue sheet
`questions/B-social-feed-content.md` (SD-104). Generic and company-agnostic; numbers are illustrative.

## Thesis and hook

- **Thesis**: *The inbox is the record, written by one writer per user; push is a hint it can take back.*
- **Hook** (figure `tension`): task t-41 at 9:00. Bob edits it 8 times in 90 s (Ana must get 1 story, ≤ 1 push); Ana
  reads on the laptop (no buzz on the phone, every badge drops); Dan is removed while a story waits (never reaches him).

## Scale line (GUIDELINES §3.1)

Volume per month: **26 B task writes** (10 M daily members, 10 k/s average) · Total over the retention period: **90 days**
of inbox, ≈ 11 B stories after folding (4.5 TB) · Peak and its cause: **Monday 9 a.m. in each region, 5 × = 50 k writes/s**;
bursts: 8 edits in 90 s, one rule touching 10,000 tasks.

## 1 · Prompt, clarifying Q&A and C4 context

- **Before you watch**: assumed — C4, Kafka partitions and consumer groups, CDC, Redis, wide-column, mobile push · explained
  here — folding, where it is used (estimate 2, challenge 1). **The primer slide was cut** (CUTS.md).
- **Graded**: requirements · correctness · trade-offs · platforms · operations.
- **Clarifying** (4): who hears (assignee, collaborators, followers, mentions; never the actor) · how fast (mention 3 s
  push, inbox 1 s; rest later or daily email) · what never (twice, own action, after access lost, buzz for read) ·
  platforms (web, desktop, iOS, Android at once → read state on the server).
- **FR1** Notify · **FR2** Inbox (list, read, archive, unread count) · **FR3** Push (urgent / normal / digest) ·
  **FR4** Settings (mutes, quiet hours).
- **Properties**: `S1-never-twice`, `S2-no-access-no-notice`, `L1-mention-in-3s`, `L2-read-everywhere` (the NFR numbers are
  on the properties slide; the separate NFR slide was cut).
- **IN / OUT**: in — recipients, folding, ranking, inbox, push decisions, retraction · out — vendors and receipts (SD-12),
  rules engine, chat.
- **C4 context**: member (HTTPS + WebSocket), APNs/FCM (async), email (digest).
- **The core is three things**: recipients from the work graph; one story per person and task by one writer per user; push
  decided at send time.

## 2 · Back-of-the-envelope — the causal chain (GUIDELINES §3.3)

| Ref | Number | From | Arithmetic | Threshold | Naive design and how it breaks | Forces | Used in |
|---|---|---|---|---|---|---|---|
| E-fanout | 15 k items/s | peak | 50 k × 10% × 3 | 50 ms write, 500 ms vendor | notify in the write | async from the change log | V1, C1 |
| E-fold | 8 → 1, 7 k stories/s | peak + bursts | 15 k × (0.4 + 0.6 ÷ 8) | S1: one story per burst | a row and a push per event | fold per (user, task), 90 s | C1, R1 |
| E-race | 150 races/s | peak | 3 items/s per lead, 2 × 5 ms → 3%; 15 k × 1% | 0 lost updates | workers keyed by task | re-key by recipient | C1 |
| E-badge | 35 k reads/s | members | 10 M × 60 / day × 5 | 3,000 rows × 35 k = 100 M rows/s | count on read; device counts | counter + seq per user | R1, C2 |
| E-budget | 1,300 ms spare | NFR | 3,000 − 300 − 200 − 100 − 200 − 900 | L1: 3 s p99 | one 90 s window for all | urgent pushes at once | C1, C2 |

Summary rows only: 1.35 M held (15 k/s × 90 s → re-check at send, C3) · 4.5 TB (11 B × 400 B → wide-column by user, TTL).

## 3 · API contracts and the data model, derived (GUIDELINES §3.4, §3.5)

### 3.1 Journeys → API

| Journey | Endpoint | Fields (tag) | Cut aloud |
|---|---|---|---|
| FR1 Bob comments | `EVT task.commented` on the change log | event_id (S1), task + actor (FR1, S1), type + mentions (FR1, FR3), project + at (S2) | comment text, recipient list |
| FR2 open the inbox | `GET /v1/inbox` | stories (FR2), unread + seq (L2), cursor | — |
| FR2 read on the laptop | `POST …/{id}:read` | client_seq (L2) → unread + seq | — |

Interfaces table adds `PUT /v1/devices/{id}` (FR3) and `PATCH /v1/settings` (FR4).

### 3.2 Entities and names

Chen: USER follows TASK (N:M); USER receives STORY (1:N); STORY about TASK (N:1); USER owns DEVICE (1:N). The protected
cardinality: at most one open story per (user, task). Naming: event (per task, hours) vs story (per person, 90 days) vs
inbox state (one row).

### 3.3 Physical model, column group by column group

Stages `3a 3b 3c C1 C2 C3`: 3a follower (existing) + story key, task, summary · 3b read_at + inbox_state · 3c device ·
C1 event_count, window_end · C2 class, push_state, device.badge_seq · C3 project_id, retracted_at. Lifecycle: unread → read
→ archived (ch3); open and retracted added in C3.

## 4 · The design, driven by challenges

**V1**: work graph API + DB (as today) → change log (Kafka, CDC) → activity pipeline (one story per event) → inbox store
(Cassandra by user) + push dispatcher → APNs/FCM; inbox API. Flow numbered once. Tech card: inbox store.

### Challenges

1. **Eight edits, eight buzzes** (crux, race): trace → v1-break → options (per event · fold on read R1 · delayed job ·
   fold on write) → runner-up R1 → mechanism (re-key by recipient, one open story per (user, task), urgent bypass) → V2
   fold state → sequence → one level down → tech card pipeline → ERD C1 → API delta (count, actors) → push: 10,000-task
   rule + a mention (fold per run, lanes) → if asked.
2. **Reading on the laptop, the phone buzzes**: trace → v2-break → ranking table → mechanism (decide at send; read state as
   data) → V3 presence → sequence → one level down → ERD C2 → live feed contract → push: offline phone (reconcile by seq,
   collapse key, stale ignored) → if asked.
3. **Removed, then buzzed**: trace → component view (first entry) → guard break zoom → mechanism (re-check at send, retract
   on removal) → sequence → guard fix zoom → lifecycle → ERD C3 → push: already on the lock screen (minimal preview, honest
   limit) → if asked.
4. **All green, and mentions are late** (observability): week trace → auditor zoom → four checks → symptom pairs → if asked.

### Runner-ups

| Id | Challenge | Rival | View | how_seq | breaks_seq | Number | Keeps / adds |
|---|---|---|---|---|---|---|---|
| R1 | 1 | fold on read | ru-read | seq-ru1-how | seq-ru1-breaks | E-badge | simple writes / fold at write time |

## 5 · When you don't need all this

Notification rows in the task DB, grouped on read, a delayed push job (ALTERNATE). Gives up folded pushes, cheap badges,
per-user order. Crossover ≈ 1 k items/s and 2 k badge reads/s (we have 15 k and 35 k).

## 6 · Recap

Badges on the final view and on the pipeline's component view, the whole ERD, the stack table, five mistakes, five
follow-ups (global cells, more channels, AI summary, team split, event-type registry), the close.

## C4 plan (`workspace.dsl` + `views.json`)

| View key | From | Overlays | Used on |
|---|---|---|---|
| c4-context | exported | steps | ch1 |
| containers | exported (master) | — | — |
| v1, flow-v1, v1-break, ru-read | containers | hide / flow / breaks / runner_up | ch4, C1 |
| v2, v2-break, v3 | containers | new / breaks | C1, C2 |
| comp-pipeline, comp-pipeline-c3 | exported / derived | steps | C3 |
| guard-break, guard-fix, audit-fix | comp-pipeline | keep + breaks / fix | C3, C4 |
| recap, recap-pipeline | containers, comp-pipeline | badges | ch6 |
| alt | exported | alternate | ch5 |

## Canon check

| Point the standard treatments make | Covered where |
|---|---|
| Async generation, never in the write | E-fanout, V1 |
| Recipient resolution, never the actor | FR1 journey |
| Dedup / idempotency on replay | event_id in the FR1 event (S1) |
| Batching / coalescing | C1 (fold per user, task; per run) |
| Priority lanes | C1 push, push dispatcher card (recap table) |
| Preferences, quiet hours, time zones | FR4, C2 ranking table |
| Multi-device read sync, badge | C2 |
| Permission re-check at send | C3 |
| Delivery receipts, vendor failover | dismissed: SD-12's scope (said in scope slide) |
| Observability beyond queue health | C4 |

## Budget

| Chapter | Minutes | Words | Logical slides |
|---|---|---|---|
| 1 · Prompt + context | ~7 | ~840 | 12 |
| 2 · Estimates | ~5 | ~610 | 8 |
| 3 · API + data | ~6 | ~750 | 17 |
| 4 · Design + challenges (incl. runner-up) | ~25 | ~2,980 | 58 |
| 5 · Alternate | ~1.5 | ~150 | 3 |
| 6 · Recap | ~4.5 | ~520 | 8 |
