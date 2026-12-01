# SD-12 · Notification & push platform — reference-solution outline (six-chapter, C4-first format)

Target level: staff (manager layer as one challenge push + one follow-up) · Format: GUIDELINES 2026-11-28 · Target 45–58 min · Word budget 6,000–7,200 ·
6 challenges. The slides and narration are `src/*.py`; the C4 views are `../workspace.dsl` + `../views.json`; the technologies
`../stack.json`. Every number below is illustrative (prices are list-like round numbers, not any vendor's quote).

## Thesis and hook

- **Thesis** (key line): *Governance is the product, not the HTTP call to the provider. Accepting an intent and delivering a
  message are two different jobs: a central governance gate enforces deduplication, consent, quiet hours and per-user frequency
  caps once for twenty product teams, while priority lanes and provider adapters keep password resets fast during a marketing
  blast, price SMS as the dominant bill, and halt a bad campaign in flight.*
- **Hook** (figure `hook`): twenty product teams fire **1 B notifications a day** at **500 M users** across **four channels**
  whose unit price spans three orders of magnitude (`$0` push/in-app to `$0.02` SMS). The HTTP call to the vendor is twenty lines
  of code; the platform's job is deciding whether, when, and on which channel we are allowed to make it.

## Scale line

Volume per month: **30 B notifications sent** (`1 B a day` across **500 M users**: `200 M transactional`, `800 M marketing and
engagement`; channel mix `65 % mobile push`, `20 % in-app`, `13 % email`, `2 % SMS`) · Retention: **90 days of delivery ledger
and audit history** (`90 B rows`, `~45 TB`), plus **500 M user preference and device-token profiles** kept forever (`~500 GB`) ·
Peak: **10 × during a marketing campaign** (`116,000 notifications/s` when a 400 M-user campaign drains over ~1 hour alongside
`7,000/s` peak transactional traffic).

## 1 · Prompt, clarifying Q&A and C4 context

- **Graded**: requirements (platform governance vs raw delivery; priority classes; legal consent and quiet hours) · correctness
  (no duplicate sends across team retry loops or channel fallbacks; a halted campaign stops) · trade-offs (priority isolation vs
  worker utilization; fallback latency vs duplicate risk and SMS cost) · depth (atomic dedup locks, quiet-hour deferral buckets,
  pre-send cancel barriers, provider circuit breakers, collapse-key replacement) · operations and cost (SMS is 2 % of volume and
  97 % of the bill; provider HTTP 200 vs actual delivery receipt; twenty-tenant quota and on-call boundary).
- **Clarifying** (5): callers and workloads (20 product teams; both 1:1 transactional alerts and 400 M-user marketing blasts) ·
  channels (mobile push via APNs/FCM, email via SES/SendGrid, SMS via Twilio/Sinch, and our own in-app inbox) · latency by class
  (transactional in seconds; marketing in minutes to hours) · governance rules (never send the same notification twice; user
  channel preferences, local quiet hours, and legal opt-out for email/SMS) · stopping a bad campaign (a kill switch to halt an
  in-flight campaign within seconds, plus an honest statement of what cannot be recalled).
- **FR1** submit single intents and scheduled campaigns with template, variables, priority, and idempotency key (`202 Accepted`) ·
  **FR2** govern and render (dedup, consent, quiet hours, per-user and per-tenant caps, localised templates) · **FR3** deliver
  across push, email, SMS, and in-app with policy-driven fallback · **FR4** halt an in-flight campaign within 5 seconds (kill
  switch) · **FR5** serve the user's in-app inbox and preference/token updates.
- **NFRs** (initial targets): `116,000/s` peak throughput (`11,600/s` average) · `≤ 3 s p99` for critical transactional, `< 5 min`
  for high priority, hours for bulk · `99.99 %` intent intake availability · `≤ 5 s` kill-switch propagation to all dispatchers ·
  `0` duplicate deliveries for the same `(user_id, idempotency_key)` within a 72-hour window.
- **Properties**: `S1-no-duplicate-send` · `S2-no-unconsented-or-spam-send` · `S3-halted-campaign-stops` · `L1-critical-in-3s` ·
  `L2-accepted-intent-resolves`.
- **Out of scope**: authoring marketing segmentation queries (data warehouse / CDP owns audience lists), rendering the mobile OS
  push tray itself, rich two-way chat threads (SD-09), spam scoring of inbound user content.
- **C4 context**: product teams → platform (`HTTPS`, intents and campaign controls) · user → platform (`HTTPS`, in-app inbox and
  preferences) · platform → channel providers (`HTTPS`, APNs, FCM, SES, Twilio, plus inbound receipt/bounce webhooks).
- **The core**: an intent intake separated from delivery; a central governance gate backed by in-memory state; isolated priority
  lanes and rate-paced provider adapters with closed-loop receipts.

## 2 · Back-of-the-envelope

| Number | From | Arithmetic | Constraint it forces |
|---|---|---|---|
| Notification rate | volume, peak | 1 B ÷ 86,400 s ≈ **11,600/s** avg (2,300/s trans, 9,300/s bulk); × 10 = **116,000/s** | durable async queues; priority lanes so bulk never blocks critical |
| Governance checks | peak | 116,000/s × (dedup + prefs + quiet + cap) = **116,000 evaluations/s** | sub-ms in-memory state evaluation; no relational join per message |
| Preference profiles | 500 M users | 500 M × 1 KB (3 tokens, prefs, tz, quiet hours) = **500 GB** | fits entirely in a sharded Redis Cluster + durable store by `user_id` |
| Dedup & cap state | volume | 1 B/day × 64 B × 3 days = **192 GB** dedup + **16 GB** rolling 24h counters | atomic `SET NX EX` and rolling counters in Redis sharded by `user_id` |
| Delivery ledger | volume, retention | 1 B/day × 500 B = 500 GB/day → **45 TB** over 90 days | wide-column store partitioned by `(user_id, day)` with 90-day TTL |
| Provider egress | peak, mix | 116,000/s → **75,000/s** push, **15,000/s** email, **2,300/s** SMS | persistent HTTP/2 pools, per-vendor token buckets, multi-vendor failover |
| Monthly channel bill | volume, mix | 650 M push ($0) + 130 M email ($13k/d) + 20 M SMS × $0.02 ($400k/d) ≈ **$12.4 M/mo** | SMS is 2 % of volume and 97 % of the bill: strict SMS quotas & fallback rules |
| Critical latency budget | NFR (3 s) | 0.12 s intake + 0.18 s gov + 0.20 s queue + 0.90 s provider + 0.80 s receipt = **2.2 s of 3.0 s** | 0.8 s spare for one local retry; critical lane must never wait behind bulk |

## 3 · API and data model

`POST /v1/notifications` (FR1; `Idempotency-Key` required; template ID, recipient, variables; `202 Accepted` with `notif_id`,
retry → `200`, bad schema → `422`) · `POST /v1/campaigns` (FR1; audience ref, template, schedule; `202`) ·
`POST /v1/campaigns/{id}:cancel` (FR4; `200` with `halted_at`, sent/halted counters) ·
`GET /v1/users/{id}/inbox` & `PATCH /v1/users/{id}/preferences` (FR5) ·
`POST /v1/webhooks/{provider}` (FR3; signed receipts, bounces, `STOP` opt-outs).
Tables (`erd-physical`): `user_preference` (prefs, timezone, quiet hours, tokens, sharded by `user_id`) · `notification_ledger`
(the core table: `user_id`, `notif_id`, `idempotency_key`, `campaign_id`, `priority`, `state`, `channel_attempts`) ·
`campaign_ template` (`campaign` and `template` registry with locked priority class) · `redis_state` (72h dedup keys, 24h user
frequency counters, active campaign halt set).
Lifecycle (`state-notif`): `Accepted` → `Governed` → `Dispatched` → `Delivered` (final), with side transitions to `Suppressed`
(dedup/opt-out/cap), `Deferred` (quiet hours → loops back to `Governed` at wake window), `Halted` (kill switch), and `Failed`
(after retries/fallback exhausted).

## 4 · The design, driven by challenges

**V1** (`v1`): product teams → Notification API (`api`) → Notification store (`store`) and Priority queues (`bus`) → Channel
dispatchers (`disp`) → Channel providers (`prov`); user → Notification API (`api`) for inbox and preferences. Intent intake is
already decoupled from delivery. Flow `flow-v1`. Tech cards: Notification API (`api`), Notification store (`store`).

| # | Challenge | Break | Mechanism | Fix (view) | Rejected | Version | Push → second fix |
|:-:|---|---|---|---|---|---|---|
| 1 | Five retries and a 3 a.m. spam storm | `v1-break` (`api`, `store`) | M1 central governance gate: atomic dedup, consent, quiet hours, per-user cap; options A–D; `seq-governance` | `v2`, `comp-gov`, `gov-fix`; tech: `gov`, `cache` | leaving dedup and caps to caller teams | **V2** | user replies STOP mid-campaign → webhook write-through + pub/sub cache flip in <1 s |
| 2 | 400 M marketing blast vs a password reset | `lane-break` (`comp-gov`, `bus`) | M2 strict priority lanes (`critical`, `high`, `bulk`) with isolated worker pools | `lane-fix`; tech: `bus` | one FIFO queue with a priority field | zoom | rogue tenant marks 50k/s as `critical` → priority locked to template ID + per-tenant token bucket |
| 3 | Campaign has a typo, 80 M already sent | `kill-break` (`comp-gov`) | M3 two-stage kill switch: halt expander + pre-send cancel barrier at dispatcher; `seq-killswitch` | `kill-fix` + pseudocode | deleting pending rows in Kafka | zoom | "can you recall the 80 M?" → honest matrix: email/SMS no, in-app tombstone, push `collapse-id` overwrite |
| 4 | Push times out, fallback duplicates & burns SMS | `comp-disp`, `fb-break` | M4 receipt-gated fallback with CAS lease, provider token buckets & circuit breakers; `seq-fallback` | `v3`, `fb-fix`; tech: `disp` | immediate fallback on HTTP timeout | **V3** | push outage triggers $500k SMS storm → figure `cost`, SMS fallback restricted to `critical` + daily dollar breaker |
| 5 | Dead tokens, 6 % bounce rate, shared device | `rep-break` (`comp-disp`) | M5 closed-loop webhook hygiene: token revocation, global suppression list, isolated IP pools | `rep-fix`; tech: `hook` | fire-and-forget sends | zoom | user logs out on a shared phone → atomic token rebind on login/logout + ID-only lock-screen payload |
| 6 | Green queues, silent phones in Germany | trace | receipt-completion SLI by carrier, synthetic loopback canaries, intent conservation | `v4`; cards; symptom pairs; tech: `prober` | alerting on provider HTTP 200 and queue lag | **V4** | 20 teams paging platform on-call → compile-time schema validation + tenant alerts vs platform SLIs |

## 5 · When you don't need all this

One Notification worker service (`alt`, ALTERNATE) backed by one PostgreSQL primary (`SKIP LOCKED` outbox queue, preference rows,
and a unique index on `(user_id, idempotency_key)`) calling APNs, FCM, SES, and Twilio directly. Gives up: sub-millisecond
in-memory governance at 116,000/s, physical topic isolation across 20 teams, and multi-vendor carrier failover. **Crossover**:
PostgreSQL `SKIP LOCKED` + synchronous preference/dedup transactions comfortably handle `~1,000 notifications/s` (`~85 M/day`);
we peak at `116,000/s`, over `100 ×` past it. Below ~1,000 notifications a second, ship this.

## 6 · Recap

`recap` badges: `api` `validated intents` · `gov` `dedup + prefs + quiet` · `store` `sharded ledger` · `cache` `72h dedup + halts` ·
`bus` `3 priority lanes` · `disp` `breakers + CAS fallback` · `hook` `bounces + STOP` · `prober` `carrier SLI + canaries`.
`recap-gov`, `recap-disp`. Stack table from `stack.json`; six mistakes; five follow-ups (digest batching for noisy apps, multi-region
active-active delivery without double-send, rich templates & A/B testing, WhatsApp/carrier OTT channels, twenty-team quota and
chargeback model at the manager bar).

## C4 plan

| View key | From | Overlays | Used on |
|---|---|---|---|
| c4-context | exported | steps | ch1 |
| containers | exported (master, grid 3 × 5) | — | Markdown only |
| v1 · flow-v1 · v1-break | containers | hide gov, cache, hook, prober · flow · breaks api, store | ch4 |
| v2 | containers | new gov, cache; hide hook, prober, api->bus | ch4.1 |
| comp-gov | exported (grid 3 × 4, 3 grouped steps) | — | ch4.1, shown whole before the first zoom |
| gov-fix · lane-break · lane-fix · kill-break · kill-fix | comp-gov | keep + breaks / fix | ch4.1, 4.2, 4.3 |
| comp-disp | exported (grid 3 × 4, 3 grouped steps) | — | ch4.4, shown whole before the first zoom |
| fb-break · fb-fix · rep-break · rep-fix | comp-disp | keep + breaks / fix | ch4.4, 4.5 |
| v3 | containers | new hook; hide prober, api->bus | ch4.4 |
| v4 | containers | new prober; hide api->bus | ch4.6 |
| recap · recap-gov · recap-disp | containers / components | badges | ch6 |
| alt | exported | alternate mono | ch5 |

## Canon check

| Canonical point | Covered at, or dismissed because |
|---|---|
| Intent / delivery layer split with durable queuing | V1, ch 4; the thesis |
| Central deduplication by `(user_id, idempotency_key)` with a stated window | ch 2 (192 GB, 72 h); challenge 1 (`comp-gov`, `seq-governance`) |
| Preference, legal consent (email/SMS), and local quiet hours enforced centrally | challenge 1 (`pref`, `quiet`) and challenge 1 push (`STOP` webhook) |
| Per-user frequency capping so twenty teams cannot spam one user | challenge 1 (`cap`, rolling 24 h counter) |
| Priority classes (`critical`, `high`, `bulk`) so a 400 M blast never delays a password reset | challenge 2 (`lane-break`, `lane-fix`, template-locked priority) |
| Kill switch to halt an in-flight campaign + honest limits by channel | challenge 3 (`seq-killswitch`, pre-send barrier, recall matrix) |
| Channel fallback (`push → email → SMS`) and the duplicate-on-timeout trap | challenge 4 (`comp-disp`, `seq-fallback`, CAS lease) |
| Provider rate limits, retries with jitter, circuit breakers, multi-vendor failover | challenge 4 (`pace`, `adapt`) and challenge 6 |
| Pricing SMS as the dominant cost line and gating it | ch 2 ($12 M/month = 97 % of bill); challenge 4 push (`cost.svg`) |
| Templating and localisation with compile-time variable validation | challenge 1 (`tmpl`) and challenge 6 push (`422` validation) |
| Device token lifecycle, bounce suppression, shared-device logout privacy | challenge 5 (`rep-fix`, token rebind) |
| End-to-end delivery receipt SLIs vs provider HTTP 200 | challenge 6 (`v4`, `prober`, symptom pairs) |
| Marketing audience SQL segmentation / CDP | dismissed aloud in ch 1 scope: upstream CDP produces the audience file/stream |
| Two-way chat threads and presence | dismissed aloud in ch 1 scope: SD-09 and SD-13 |

## Budget (target; measured by gen.py after the deck stage)

| Chapter | Minutes | Words |
|---|---|---|
| 1 · Prompt + context | 7–8 | ~1,050 |
| 2 · Estimates | 4–5 | ~520 |
| 3 · API + data | 4–5 | ~520 |
| 4 · Design + challenges | 30–33 | ~4,100 |
| 5 · Alternate | 2 | ~210 |
| 6 · Recap | 4–5 | ~620 |
