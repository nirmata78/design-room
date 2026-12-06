# SD-12 · Notification & push platform — reference-solution outline (six-chapter, C4-first format)

Format: derivation-first (GUIDELINES 2026-12-01) · Target level: staff (manager layer as one challenge push + one follow-up) ·
Target 95–115 min (60–120 typical, hard limit 300) · ~11,000–13,000 words · 6 challenges, 2 runner-ups on the crux. The slides
and narration are `src/*.py`; the C4 views are `../workspace.dsl` + `../views.json`; the technologies `../stack.json`. Every
number below is illustrative (prices are round list-like figures, not any vendor's quote).

## Thesis and hook

- **Thesis** (key line): *Governance is the product, not the HTTP call to the provider. Accept an intent and deliver a message
  as two different jobs: one central gate enforces deduplication, consent, quiet hours and per-user caps for every team, while
  priority lanes, a kill switch and real receipts keep delivery fast, stoppable and affordable.*
- **Hook** (figure `hook`): twenty teams fire 1 B notifications a day at 500 M users over four channels whose unit price runs
  from nothing to two cents.

## Scale line (GUIDELINES §3.1)

Volume: **1 B notifications a day** (30 B a month) from **20 product teams** to **500 M users**: 200 M transactional, 800 M
marketing and engagement; 65 % push, 20 % in-app, 13 % email, 2 % SMS · Retention: **90 days** of ledger and audit history ·
Peak: **10 × during a marketing campaign**: 116,000/s while a 400 M-user campaign drains, beside 7,000/s of transactional.

## 1 · Prompt, clarifying Q&A and C4 context

- **Before you watch** (GUIDELINES §3.7): assumed: C4, SQL transactions and a unique constraint, a partitioned log (Kafka), a
  key-value cache with expiry, envelope arithmetic · explained here: how a push or SMS actually reaches a phone, in three
  primer slides at the end of chapter 1; deeper in `theory/09-real-time-and-connections.md`.
- **What this question grades** (weak · strong): Requirements: "send a push" · asks what must never happen to a user.
  Estimates: only a request rate · the campaign drain time and the SMS bill. Correctness: "check if sent, then send" · one
  atomic claim, and an honest statement of what stays at-least-once. Depth: "add a priority field" · physical lanes, a pre-send
  barrier, receipt-gated fallback. Operations: provider 200s and queue lag · receipts per country, canaries, conservation.
- **Clarifying questions** (5): who calls us and with what (20 teams; 1:1 alerts and 400 M campaigns) · which channels and who
  delivers (push, email, SMS via providers; in-app is ours) · how fast, by class (transactional seconds, marketing minutes to
  hours) · what a user must never experience (the same notification twice; a message they opted out of; a buzz at 3 a.m.) · what
  happens when a campaign is wrong (stop it in seconds, and say what cannot be recalled).
- **FR1** Submit an intent or a campaign with a retry-safe key · **FR2** Govern: preferences, consent, quiet hours, caps,
  rendering · **FR3** Deliver over push, email, SMS and in-app, with fallback · **FR4** Halt an in-flight campaign · **FR5**
  Serve the in-app inbox.
- **NFRs** (initial targets): 116,000/s peak · critical alert on the device ≤ 3 s p99 · no new sends 5 s after a halt · 99.99 %
  intake availability · one notification per (tenant, user, key) within 72 h.
- **Properties**: safety `S1-one-key-one-notification`, `S2-respect-consent-and-caps`, `S3-halted-campaign-stops`; liveness
  `L1-critical-in-3s`, `L2-every-intent-resolves`.
- **IN**: intake, governance, rendering, priority, campaign expansion and halt, provider adapters, fallback, token hygiene,
  inbox, receipts and observability. **OUT**: audience segmentation SQL (warehouse), the OS notification tray, two-way chat
  (SD-09), presence (SD-13).
- **C4 context (L1)**: product teams → platform `[HTTPS]` (intents, campaigns, halts); user → platform `[HTTPS]` (inbox,
  preferences, app acks); platform → channel providers `[HTTPS]`; providers call back asynchronously (receipts, bounces, STOP).
- **Background primer** (3 slides): the delivery chain (the app registers, we hold a device token, the vendor's 2xx means
  accepted, not delivered; APNs gives no delivery receipt) · the token's life (reinstall, uninstall, logout) · vocabulary table
  (device token, collapse ID, expiry, vendor receipt, app ack) with where each is used. Sources: Apple's APNs documentation;
  Firebase Cloud Messaging documentation.
- **The core is three things**: intake separated from delivery; one central gate on atomic per-user state; isolated priority
  lanes with a stop barrier and receipts that close the loop.

## 2 · Back-of-the-envelope — the causal chain (GUIDELINES §3.3)

| Ref | Number | From (scale line) | Arithmetic | Threshold (labelled) | Naive design and how it breaks | Forces | Used in |
|---|---|---|---|---|---|---|---|
| E-rate | 116,000/s; 58,000 calls in flight | volume, peak | 1 B ÷ 86,400 ≈ 11,600/s; × 10; × 0.5 s vendor call | an API pod holds ~1,000 concurrent requests (illustrative) | call the vendor in the request: a 5 s brownout = 580,000 held calls, callers time out and retry | accept durably, 202, send from a queue | V1, C4 |
| E-blast | 60 minutes | peak, campaign | 400 M ÷ 110,000/s ≈ 3,600 s | the 3 s critical target | one FIFO queue: a reset code waits an hour | physically separate lanes and consumers | R2, C2 |
| E-gov | ~350,000 state ops/s | peak | 116,000 × (key claim + cap counter + preference read) | one relational primary ~10–50 k small durable writes/s; one in-memory shard ~100 k simple ops/s (illustrative) | a SQL transaction per intent: 5–23 primaries for state that dies in 72 h | per-user state in memory, one atomic script | C1, R1, V2 |
| E-contention | ~1 M racing pairs a day | volume | 1 B × 1 % retried × 10 % inside the 200 ms window | `S1-one-key-one-notification` allows 0 | read-then-write: both copies pass, ~1 M double sends a day | an atomic set-if-absent claim | C1 |
| E-ledger | 45 TB | volume, retention | 1 B × 500 B × 90 days (× 3 replicas = 135 TB) | one relational primary: a few TB comfortably | one table: vacuum and index bloat on 90 B rows | partitions by (user, day) with expiry | V1, ch5 |
| E-sms | $12 M a month | mix | 20 M SMS × $0.02 = $400 k/day; email $13 k/day | an SMS budget of ~$450 k/day (initial target) | fall back to SMS on any push failure: a 30-min push outage = 13.5 M SMS = $270 k | SMS fallback only for critical templates, per-tenant money caps | C4 |
| E-budget | 3 s, spent | NFR | 3 − 0.9 vendor − 0.8 vendor-to-device = 1.3 s: 0.2 intake and gate + 0.2 queue + 0.9 spare | `L1-critical-in-3s` | any shared backlog eats the whole second | critical queue wait ≤ 0.2 s; channel fallback sits outside the 3 s | C2, C4 |

Budget bar (`budget.svg`): 0.2 intake + gate · 0.2 critical queue · 0.9 vendor call · 0.8 vendor to device · 0.9 spare = 3 s.
Summary table adds the state size: 192 GB of 72-hour keys + 16 GB of counters + ~200 GB of hot profiles ≈ 400 GB.

## 3 · API contracts and the data model, derived (GUIDELINES §3.4, §3.5)

### 3.1 Journeys → API

| Journey (FR) | Actor steps (what is known at each) | Endpoint and why | Fields, each with its tag | Cut aloud |
|---|---|---|---|---|
| FR1 submit | team knows the user, the template, the variables, its own retry key | `POST /v1/notifications`, 202 (E-rate) | auth FR1 · Idempotency-Key S1 · user_id FR1 · template_id FR1 · vars FR2 · notif_id audit · state L2 | body text, channel, priority |
| FR1 campaign | marketing knows an audience file and a time | `POST /v1/campaigns`, 202 | audience_ref FR1 · template_id FR1 · send_at FR1 · campaign_id FR4 | inline user list |
| FR2 preferences | the user's app knows choices, zone, quiet hours, device token | `PATCH …/preferences`, `PUT …/devices/{id}` | channels S2 · tz S2 · quiet S2 · token FR3 · platform FR3 | per-team preferences |
| FR3 deliver | the platform knows who, what to render, which notification | a `DispatchJob` on the queue (internal) | notif_id L2 · user_id FR3 · template_id FR3 · vars FR3 | rendered body, device tokens |
| FR4 halt | a PM knows the campaign ID | `POST /v1/campaigns/{id}:cancel`, 200 | campaign_id FR4 · state S3 | delete |
| FR5 inbox | the app knows the user and the last item seen | `GET /v1/users/{id}/inbox` | cursor FR5 · items FR5 · read_at FR5 | unread badge counter |

| Field | Needed by (FR / property / consumer) | Introduced in |
|---|---|---|
| `Idempotency-Key` | S1 | 3.1 |
| `200` + same `notif_id` on retry, `deliver_after` | S1, S2 | challenge 1, NEW |
| `priority` on the job, `429 Retry-After` | L1 | challenge 2, NEW |
| `campaign_id` on the job, `sent` / `halted` on cancel | S3 | challenge 3, NEW |
| `attempt`, webhook endpoint, app ack | S1, L2 | challenge 4, NEW |
| logout unbind | S2 | challenge 5, NEW |

Closing slide: the table of all interfaces.

### 3.2 Entities and names

Conceptual (Chen): TENANT submits NOTIFICATION; USER receives NOTIFICATION; TEMPLATE renders NOTIFICATION; CAMPAIGN groups
NOTIFICATION; USER owns DEVICE. Protected cardinality: one (tenant, user, key) → at most one notification.
Naming and boundaries: notification vs message (intent that resolves, not bytes) · template vs campaign (content and class vs
one run of it) · preference vs device token (changed by the user vs by the operating system).

### 3.3 Physical model, column group by column group

Stages (`ERD(stages=…)`): `3a 3b C1 C2 C3 C4 C5 C6`.

| Step | Slide / figure | Adds | Because |
|---|---|---|---|
| 3a | `erd-3a` | notification: identity · tenant, key · template, vars · state | FR1 journey |
| 3b | `erd-3b` | preference, device_token, template, campaign, campaign_id | FR2, FR3, FR4 |
| C1 | `erd-c1` | redis_state: dedup key, cap counter, pref copy; deliver_after | atomic claim, quiet hours |
| C2 | `erd-c2` | template.priority_class; tenant bucket | lanes, quotas |
| C3 | `erd-c3` | campaign.sent_count, halted_at; halted set | kill switch |
| C4 | `erd-c4` | delivery_attempt | fallback and receipts |
| C5 | `erd-c5` | preference.suppressed; device_token.revoked_at | hygiene |
| C6 | `erd-c6` | receipt_rollup | receipt SLI |

Lifecycle (state machine), FRs only: Accepted → Sent → Delivered; Accepted → Suppressed or Halted; Sent → Failed. Deferred
arrives in challenge 1, the waiting-for-receipt state in challenge 4.

## 4 · The design, driven by challenges

**V1**: teams → Notification API → Ledger store and Priority queue → Channel dispatchers → Channel providers; user → API. The
obvious correct choice made at once: accept durably and send asynchronously. Flow `flow-v1`. Tech cards: `api`, `store`.

### Challenges

#### Challenge 1 · Five retries and a 3 a.m. spam storm   (crux, race)
Case `seq-c1-race` · break `v1-break` · options (SDKs; check at the dispatcher; sharded SQL = R1; per-user stream processor =
R2; central gate + atomic script) · runner-ups R1, R2 · mechanism: central gate, one Lua script on the `{user_id}` shard (S1, S2)
· fix `v2` (V2), `comp-gov`, `gov-fix`, pseudocode, `seq-governance` · ERD C1 · API C1 · tech `gov`, `cache` · push: the cache
primary fails over and loses the key → deterministic notif_id, conditional attempt insert before SMS and email, honest
at-least-once limit.

#### Challenge 2 · A 400 M blast and a password reset
Case `seq-c2-blast` · break `lane-break` · mechanism: physical lanes, priority locked to the template (L1) · fix `lane-fix` (zoom
only) · ERD C2 · API C2 · tech `bus` · push: one team floods the critical lane → per-tenant token buckets, quarantine.

#### Challenge 3 · The campaign has a typo and 80 M have gone out
Case `seq-c3-cancel` · break `kill-break` · mechanism: halt the expander + pre-send barrier (S3) · `seq-killswitch`, pseudocode ·
fix `kill-fix` (zoom only) · ERD C3 · API C3 · push: the 80 M already sent, channel by channel.

#### Challenge 4 · Push times out, you fall back, and the push arrives
Case `seq-c4-dup` · `comp-disp`, break `fb-break` · mechanism: permanent vs ambiguous, push expiry shorter than the wait, receipt
then compare-and-set (S1, L2) · `v3` (V3, webhook ingest), `seq-fallback`, `fb-fix`, lifecycle `state-notif` · ERD C4 · API C4 ·
tech `disp`, `hook` · push: push down for a country → SMS only for critical, money caps (`cost`).

#### Challenge 5 · Dead tokens, a 6 % bounce rate, a shared phone
Case `seq-c5-rot` · break `rep-break` · mechanism: closed-loop hygiene, reputation bulkheads, one owner per installation (S2, L1) ·
fix `rep-fix` (zoom only) · ERD C5 · API C5 · push: logout lost in airplane mode.

#### Challenge 6 · How would you know it is broken?
Case `seq-c6-silent` · `v4` (V4, canary prober) · receipt SLI by (channel, vendor, prefix), canaries, conservation; symptom
pairs · ERD C6 · push: twenty teams, quota model and on-call surface.

### Runner-ups (GUIDELINES §4.2)

| Id | Challenge | Rival | Whiteboard view | How it works | Where it breaks | Number | The pick keeps / adds |
|---|---|---|---|---|---|---|---|
| R1 | 1 | A transaction in sharded PostgreSQL | `ru-sql` | `seq-ru1-how` | `seq-ru1-breaks` | E-gov | keeps the unique claim; adds memory speed and expiry |
| R2 | 1 | One stream consumer per user partition with local state | `ru-stream` | `seq-ru2-how` | `seq-ru2-breaks` | E-blast | keeps one serial owner per user; adds state shared by every lane |

## 5 · When you don't need all this

One Go service on one PostgreSQL primary with `SKIP LOCKED` (`alt`, ALTERNATE) · gives up physical lanes, sub-millisecond
governance, 90-day history at scale, a second vendor · crossover ~1,000 notifications/s (~5,000 durable writes/s).

## 6 · Recap

`recap`, `recap-gov`, `recap-disp`, `erd-physical`, stack table, six mistakes, five follow-ups (digests; multi-region; template
experiments; a fifth channel; the twenty-team operating model), the close.

## C4 plan (`workspace.dsl` + `views.json`)

| View key | From | Overlays | Used on |
|---|---|---|---|
| c4-context | exported | steps | ch1 |
| containers | exported (master) | — | — |
| v1, flow-v1, v1-break, v2, v3, v4 | containers | hide / new / flow / breaks | ch4 |
| ru-sql | board (master with the policy database in the gate's cell) | runner_up | ch4.1 |
| ru-stream | containers | runner_up | ch4.1 |
| comp-gov, comp-disp | exported | grouped steps | ch4.1, ch4.4 |
| gov-fix, lane-*, kill-*, fb-*, rep-* | components | keep + breaks / fix | zooms |
| recap, recap-gov, recap-disp | master / components | badges | ch6 |
| alt | exported | alternate | ch5 |

## Canon check

| Point the standard treatments make | Covered where / dismissed why |
|---|---|
| Intent and delivery split with a durable queue | E-rate, V1 |
| Deduplication with a stated window | E-contention, challenge 1 |
| Preferences, consent, quiet hours, per-user caps centrally | challenge 1 |
| Priority classes so marketing cannot delay a reset | E-blast, challenge 2 |
| Kill switch and what cannot be recalled | challenge 3 |
| Fallback and its duplicate trap | challenge 4 |
| Provider limits, retries with jitter, circuit breakers | challenge 4 |
| Templates and localisation | 3.2, challenge 1, challenge 6 push |
| SMS as the dominant cost | E-sms, challenge 4 push |
| Token lifecycle, bounces, shared devices | primer, challenge 5 |
| Receipts and observability beyond provider 200s | primer, challenge 6 |
| Tenant contract and quotas | challenge 2 push, challenge 6 push |
| Audience segmentation | dismissed aloud: upstream warehouse |
| Chat and presence | dismissed aloud: SD-09, SD-13 |

## Budget

| Chapter | Minutes | Words | Logical slides |
|---|---|---|---|
| 1 · Prompt + context | 8–10 | ~1,500 | ~19 |
| 2 · Estimates | 11–13 | ~1,500 | ~10 |
| 3 · API + data | 20–24 | ~2,300 | ~25 |
| 4 · Design + challenges (incl. runner-ups) | 50–60 | ~6,800 | ~75 |
| 5 · Alternate | 2–3 | ~300 | ~3 |
| 6 · Recap | 6–7 | ~900 | ~9 |
