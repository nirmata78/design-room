# SD-47 · Ticket / seat booking under contention — reference-solution outline (six-chapter, C4-first format)

Target level: staff (manager layer as one follow-up) · Format: GUIDELINES 2026-11-28 · Target 45–58 min · Word budget 6,000–7,200 ·
6 challenges. The slides and narration are `src/*.py`; the C4 views are `../workspace.dsl` + `../views.json`; the technologies
`../stack.json`. Every number below is illustrative or derived from the scale line.

## Thesis and hook

- **Thesis** (key line): *This is not a booking system, it is a rejection system: fifty thousand seats cannot be shared with a
  million people, so the design converts a stampede into a stream at the edge, and gives every seat one place where its state lives
  and one atomic way to change it.*
- **Hook** (figure `hook`): 1,000,000 fans at the door → 10,000 shoppers inside → 20,000 orders for 50,000 seats (2 % win, 98 %
  must be told no early and cheaply).

## Scale line

Volume per month: **50,000 events** (100 M seats sold, **40 M orders a month** at 2.5 seats per order) · Retention: **7 years of
orders and tickets** (~420 GB a year kept for audit, chargebacks and tax; holds expire after 5 minutes) · Peak: **one flagship
stadium on-sale: 50,000 seats and 1,000,000 fans arriving within 60 seconds** (20:1 contention on 50,000 rows; 20,000 winning
orders = 2 % of fans).

## 1 · Prompt, clarifying Q&A and C4 context

- **Graded**: requirements (what "fair" means and who decides, specific seats vs best available, checkout time, payment behaviour,
  map freshness) · correctness (one conditional claim, a third held state, dual-path expiry, fenced freeze before payment) ·
  trade-offs (options matrix for seat reservation; fairness lottery vs strict FIFO; staleness vs primary load) · depth (Little's
  law admission rate, AIMD controller, CDN-collapsed polling, fencing tokens, webhook + status-query reconciler) · operations (age
  of oldest expired hold, seats frozen in `PAYMENT_PENDING`, conservation check, synthetic fan, pre-event 2× load test).
- **Clarifying** (6): overselling (never acceptable: zero double-sold seats) · seat selection (specific seats picked from a venue
  map) · checkout window (~3 minutes for a human to type card details; hold is data with a 5-minute TTL, not a database lock) ·
  fairness (first-come expected, or a pre-sale lobby lottery + FIFO after T0 if argued as a product rule) · payment provider
  (external PSP, 2–10 seconds, can time out ambiguously) · seat map freshness (within ~2 seconds; stale clicks fail fast with a
  fresh map).
- **FR1** join the sale (lobby before T0, queue position and admission pass after) · **FR2** browse the venue layout and seat
  availability map · **FR3** hold specific seats atomically for 5 minutes · **FR4** pay and issue tickets once · **FR5** release
  seats on expiry or failure, and let the promoter add inventory mid-sale.
- **NFRs** (initial targets): **0 oversell** (hard invariant) · **≤ 300 ms** hold request p99 · **≤ 2 s** seat map staleness ·
  **≤ 30 s** oldest expired hold unreleased · **1 M / 60 s** opening arrivals absorbed without degrading admitted checkouts.
- **Properties**: `S1-no-double-sale` · `S2-money-matches-seats` · `L1-no-seat-in-limbo` · `L2-honest-fan-view` ·
  `L3-survive-the-opening`.
- **Out of scope**: event search and discovery, dynamic pricing algorithms, secondary resale marketplace, refunds UI, mobile app
  rendering, ML fraud models.
- **C4 context**: fan → system (HTTPS) · promoter → system (HTTPS) · system ↔ payment provider (HTTPS call + webhook) ·
  downstream & waitlist ← seat and order events (Kafka).
- **The core**: a waiting room that turns a stampede into a stream; a three-state seat claimed in one conditional update with a
  fencing token; dual-path expiry (lazy in the claim predicate + background sweeper); and a payment path that freezes before calling
  and treats silence as `UNKNOWN`.

## 2 · Back-of-the-envelope

| Number | From | Arithmetic | Constraint it forces |
|---|---|---|---|
| Winners | peak | 50,000 seats ÷ 2.5 per order = **20,000 orders**; 20,000 ÷ 1,000,000 = **2 %** | 98 % leave without a ticket; reject at the edge, never at the DB |
| Unqueued writes | peak | 1,000,000 × 2 clicks ÷ 60 s = **33,300 writes/s** on 50,000 rows | row locks empty a 200-connection pool in ms; requires a waiting room |
| Lobby joins | peak | 1 M ÷ 60 s = 16.7 k/s (×3 = **50,000/s** at T0); 30-min lobby: 1 M ÷ 1,800 s = **556/s** | joins must be in-memory; a 30-minute lobby flattens T0 |
| Queue polling | peak | 1,000,000 ÷ 10 s = **100,000 polls/s**; 1 s CDN TTL across ~200 POPs → **~200/s** | poll response must carry no user ID so the CDN collapses it |
| Admission rate R | peak | Little's law: 10,000 shoppers ÷ 5 min = **2,000/min ≈ 33/s** | R is sized by shop capacity; sell-out takes ~14 min (28.6 k admissions at 70 % conversion) |
| Seat-map reads | admission | 10,000 shoppers ÷ 2 s = **5,000 reads/s**; 50,000 bits ÷ 8 = **6.25 KB** | 31 MB/s raw, **1.5 MB/s** with HTTP 304; serve a versioned bitmap off the DB |
| Hold writes | admission | 33/s × 1.5 attempts = **50 holds/s**; 10× burst = **500/s** | fits on one PostgreSQL primary per event with room to spare |
| Payments in flight | admission | 20,000 orders ÷ 900 s ≈ **25/s** × 10 s PSP tail = **250 in flight** | async 202 checkout; never hold a DB transaction across the PSP call |
| Annual storage | volume, retention | 600 k events × 2 k seats × 120 B + 480 M orders × 600 B ≈ **420 GB/year** | ~3 TB over 7 years: partition by `event_id` for isolation, not disk |
| Hold budget | NFR | 20 + 10 + 40 + 15 + 15 = **100 ms of 300 ms** (200 ms spare) | when hold p99 eats the 200 ms spare, the controller cuts R |

## 3 · API and data model

`POST /v1/events/{id}/queue` (FR1; returns signed `queue_token` and `server_time`) · `GET /v1/events/{id}/queue/state` (FR1;
CDN-cached 1 s: `{admitted_up_to, rate_per_min, sold_out, layout_version}`, identical bytes for all fans) ·
`POST /v1/events/{id}/admit` (FR1; exchanges `queue_token` when `pos <= admitted_up_to` for a 10-minute signed `admission_token`
JWT) · `GET /v1/events/{id}/layout/v{n}` and `GET /v1/events/{id}/availability?v={offset}` (FR2; immutable layout on CDN, 6.25 KB
bitmap or `304 Not Modified`) · `POST /v1/events/{id}/holds` (FR3; `Idempotency-Key`, returns `201 {hold_id, fencing_token,
expires_at}` or `409 Conflict` with fresh bitmap) · `POST /v1/orders` (FR4; `Idempotency-Key`, `hold_id`, `fencing_token`, returns
`202 Accepted {order_id, state: "AUTHORIZING"}`) · `POST /v1/psp/webhooks` (FR4; HMAC-signed, deduplicated by `psp_event_id`) ·
`POST /v1/events/{id}/inventory` (FR5; promoter adds seats and bumps layout version).
Tables (`erd-physical`): `event_seat` (`focus`: `(event_id, seat_id)` PK, `state`, `hold_id`, `fencing_token`, `expires_at`,
`order_id`) · `hold` (`hold_id` PK, `event_id`, `user_id`, `client_key` UQ, `seat_ids`, `fencing_token`, `expires_at`) · `outbox`
(`id` PK, `event_id`, `hold_id` FK, `type`, `payload`) · `orders` (`order_id` PK, `hold_id` UQ FK, `fencing_token`, `state`,
`psp_key` UQ, `amount_cents`) · `ticket` (`ticket_id` PK, `order_id` FK, `event_id` UQ, `seat_id` UQ).
Lifecycle of a seat (`state-seat`): `Available` → `Held` (5 min TTL) → `Payment pending` (frozen +10 min) → `Sold`, with
transitions back to `Available` on expiry or decline, and `Unknown` during PSP timeout reconciliation.

## 4 · The design, driven by challenges

**V1** (`v1`): fan → CDN & edge gateway → inventory service and order service → booking DB (PostgreSQL 16); order service → payment
provider. Three-state seat rows live in PostgreSQL from V1. Flow `flow-v1`. Tech cards: `db`, `cdn`.

| # | Challenge | Break | Mechanism | Fix (view) | Rejected | Version | Push → second fix |
|:-:|---|---|---|---|---|---|---|
| 1 | Two fans, one seat — and an abandoned hold | `comp-inv`, `claim-break` | M1 conditional claim + lazy expiry + `SKIP LOCKED` sweeper; options a–f; `seq-claim` | `claim-fix`; tech: `inv` | read-then-write or Redis TTL hold | zoom | bug or failover double-sells → `UNIQUE (event_id, seat_id)` on `ticket` + sync standby |
| 2 | Hold expires while payment is in flight | `comp-ord`, `pay-break` | M2 fenced freeze (`PAYMENT_PENDING`), auth-then-capture, `UNKNOWN` reconciler; `seq-payment` | `pay-fix`; tech: `ord` | releasing the hold at expiry | zoom | PSP silent for an hour → 10-min freeze deadline, void before release, refund residue |
| 3 | A million fans at the door at 10:00:00 | `v1-break` (`cdn`, `inv`, `db`) | M3 virtual waiting room, Little's-law AIMD dial, CDN-cached queue state, signed JWT | `v2`; tech: `wait` | autoscaling the DB and API fleet | **V2** | bots win T0 FIFO → pre-sale lobby lottery (`ZADD NX` random score) + layered bot controls |
| 4 | Ten thousand shoppers refreshing the map | `map-break` (`inv`, `db`) | M4 outbox → Kafka → snapshot builder → versioned 6.25 KB bitmap + HTTP 304; `seq-seatmap` | `v3`; tech: `bus`, `map` | querying `event_seat` per shopper | **V3** | stream stalls or builder restarts → 409 returns fresh bitmap; Kafka offset as monotonic version |
| 5 | Release 5,000 seats mid-sale + waitlist | `mid-break` (`comp-inv`) | M5 versioned layout key, `soldOut` clear, log-driven targeted waitlist hold | `mid-fix` | restarting the sale or rewriting claim | zoom | 20-date tour shares Redis & PSP → event-keyed cells from calendar + per-event PSP budget |
| 6 | Green dashboards, frozen line | trace | M6 synthetic fan probe, conservation invariant, oldest-expired & frozen-seat SLIs | `v4`; cards; symptom pairs | alerting on CPU and HTTP 5xx | **V4** | synthetic fan passes while real fans fail → checkout conversion SLI + 2× game-day load test |

## 5 · When you don't need all this

One stateless booking monolith (`alt`, ALTERNATE) behind a CDN with one PostgreSQL primary: serves the 1-second cached map directly
from a memory-cached query and runs the same atomic conditional `UPDATE` and fenced freeze for checkout. Gives up: the waiting room,
the Redis lobby, the Kafka outbox and the bitmap pipeline. **Crossover**: ~500 contended hold writes/s (or ~10,000 concurrent map
pollers), about 100× below the stadium spike. Below ~5,000 fans arriving over a few minutes (a theater or club venue), ship this.

## 6 · Recap

`recap` badges: `cdn` `1 s state · JWT check` · `wait` `lottery · AIMD dial` · `inv` `NOWAIT claim · sweeper` · `db` `fenced rows ·
unique ticket` · `ord` `freeze · reconciler` · `bus` `outbox relay` · `map` `6 KB bitmap · 304` · `probe` `synthetic fan ·
invariants`. `recap-inv`, `recap-ord`. Stack table from `stack.json`; six mistakes; five follow-ups (adjacent seat allocation,
dynamic pricing, fan-to-fan resale, multi-region event homing, manager-layer phased rollout).

## C4 plan

| View key | From | Overlays | Used on |
|---|---|---|---|
| c4-context | exported | steps | ch1 |
| containers | exported (master, grid 3 × 5) | — | Markdown only |
| v1 · flow-v1 · v1-break | containers | hide wait, bus, map, noti, probe · flow · breaks cdn, inv, db | ch4, ch4.3 |
| v2 · map-break | containers | new wait · breaks inv, db | ch4.3, ch4.4 |
| v3 | containers | new bus, map, noti | ch4.4 |
| v4 | containers | new probe | ch4.6 |
| comp-inv | exported (grid 3 × 4, 4 grouped steps) | — | ch4.1, shown whole before the first zoom |
| claim-break · claim-fix · mid-break · mid-fix | comp-inv | keep + breaks / fix | ch4.1, ch4.5 |
| comp-ord | exported (grid 3 × 3, 3 grouped steps) | — | ch4.2, shown whole before the first zoom |
| pay-break · pay-fix | comp-ord | keep + breaks / fix | ch4.2 |
| recap · recap-inv · recap-ord | containers / components | badges | ch6 |
| alt | exported | alternate app | ch5 |

## Canon check

| Canonical point | Covered at, or dismissed because |
|---|---|
| Three-state seat (`AVAILABLE`, `HELD`, `SOLD`) + `PAYMENT_PENDING` | ch 3 `state-seat`, ch 4 V1, challenges 1 & 2 |
| Atomic conditional claim (`UPDATE ... WHERE`), not read-then-write | challenge 1 (`claim-fix`, pseudocode, `seq-claim`) |
| Hold with TTL as data, never a DB transaction held across checkout | ch 1 clarifying Q3, challenge 1 options matrix |
| Dual-path hold expiry: lazy in claim predicate + `SKIP LOCKED` sweeper | challenge 1 (`claim-fix`, `seq-claim`) |
| Payment timeout race: hold expires while payment succeeds | challenge 2 (fenced freeze to `PAYMENT_PENDING`, `UNKNOWN`, reconciler) |
| Virtual waiting room / admission token converting stampede to stream | ch 2 estimates, challenge 3 (`v2`, Little's law, AIMD dial) |
| CDN-cached queue state (`100 k/s` → `~200/s`) | ch 2 estimates, challenge 3 |
| Fairness and bot mitigation: pre-sale lottery over strict T0 FIFO | challenge 3 push |
| Seat map read path separated: immutable layout + versioned 6.25 KB bitmap | ch 2 estimates, challenge 4 (`v3`, `seq-seatmap`) |
| Idempotency keys and fencing tokens across hold, freeze and PSP | ch 3 API & ERD, challenges 1 & 2 |
| Mid-sale inventory release, waitlist consumer, multi-event tour isolation | challenge 5 (`mid-fix`) |
| Pre-event load test, synthetic fan prober, conservation invariant | challenge 6 (`v4`) |
| Distributed lock per seat (Redis `SETNX` / Redlock) | dismissed aloud in challenge 1 options matrix: second system, lease expiry race |
| Multi-master cross-region seat writes | dismissed aloud in challenge 5 & follow-ups: events are single-region homed |

## Budget (target; measured by gen.py after the deck stage)

| Chapter | Minutes | Words |
|---|---|---|
| 1 · Prompt + context | 6–7 | ~1,000 |
| 2 · Estimates | 4–5 | ~550 |
| 3 · API + data | 4–5 | ~550 |
| 4 · Design + challenges | 28–32 | ~3,800 |
| 5 · Alternate | 2–3 | ~250 |
| 6 · Recap | 4 | ~550 |
