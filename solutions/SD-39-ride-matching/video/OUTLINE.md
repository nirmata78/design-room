# SD-39 · Nearby / ride matching (geo) — reference-solution outline (six-chapter, C4-first format)

Format: derivation-first (issue #18, GUIDELINES 2026-12-01) · Target level: staff (manager layer as one follow-up) ·
Target 90–110 min (60–120 typical, hard limit 300) · ~10,000–12,000 words · 6 challenges, 2 runner-ups on the crux. The slides and narration are `src/*.py`; the C4 views are `../workspace.dsl` + `../views.json`; the technologies
`../stack.json`. Every number below is illustrative.

## Thesis and hook

- **Thesis** (key line): *Keep where drivers are as fast, overwrite-only, lossy memory, and keep who gets which driver as one
  exact, fenced conditional write, owned by one matcher per city.*
- **Hook** (figure `tension`): two problems that look like one — a geospatial write problem (1.25 M location writes/s, stale in
  4 s, lossy is fine) and a distributed-contention problem (two riders, one driver, the same second, must be exact).

## Scale line (GUIDELINES §3.1)

Volume per month: **900 M completed trips** (30 M a day) · Fleet & retention: **5 M active drivers online at peak**, each reporting
a location every **4 s** (ephemeral live state in memory; batched breadcrumb history kept 30 days for analytics) · Peak: **3 × in
the evening rush** (2,100 ride requests/s globally), and **one large city on New Year's Eve at 10 × its peak for ten minutes**
(~2,100 requests/s in a single city, with 3,000 drivers inside a 2 km downtown radius).

## 1 · Prompt, clarifying Q&A and C4 context

- **Before you watch** (GUIDELINES §3.7): assumed: C4, SQL transactions and a conditional `UPDATE`, a lease-backed leader, Kafka basics, envelope arithmetic · explained here: H3, in four primer slides at the end of chapter 1; deeper in `theory/10-geospatial-indexing.md`.
- **What this question grades** (weak · strong):
  - **Requirements**: "find the nearest driver" · asks what must never happen: one driver assigned to two riders.
  - **Estimates**: skips the location write rate · computes 1.25 M writes/s (11 TB/day if durable) and rules out a relational database for live positions.
  - **Correctness**: nearest wins with no claim · two-phase matching: candidate lookup, then a fenced conditional claim and an offer lease state machine.
  - **Depth**: "use a geohash" · cells as 1-D keys, k-ring neighbour expansion, adaptive resolution for hot cells, sequence numbers and 12 s expiry.
  - **Operations**: watches HTTP 200 success rate · synthetic probe trips per city and counting "no drivers" answers next to idle drivers.
- **Clarifying questions** (5):
  1. *What must never happen?* A driver must never be assigned to two riders at once (`S1-one-trip-per-driver`).
  2. *How fast must a match be?* An offer on a driver's phone within 5 seconds of the request (`L1-offer-within-5s`), which leaves room for a 2-second batch window.
  3. *Nearest by straight line or by arrival time?* Straight line is fine to shortlist; road-network ETA is what decides, calling an external routing service.
  4. *Do we ever match across cities?* No — cities are independent, making a city the unit of sharding, leadership and blast radius.
  5. *What is in scope around the match?* Location intake, the nearby index, matching, claims, offers and tracking the car until pickup; pricing, payment, turn-by-turn routing and pooled rides are out.
- **FR1** Report: accept a location from every online driver every 4 s · **FR2** Match: turn a rider's request into an offer to one nearby driver within 5 s · **FR3** Accept: a driver accepts or declines; an accepted offer becomes a trip, exactly once · **FR4** Track: stream the assigned car's approaching position to the rider every few seconds.
- **NFRs** (initial targets): 0 drivers assigned to two trips · ≤ 5 s request-to-offer p95 · ≤ 12 s maximum location age used for a match (2 missed reports + jitter) · 99.95 % matching availability per city · city isolation (one city's outage never affects another).
- **Properties**: `S1-one-trip-per-driver` · `S2-one-trip-per-accept` · `L1-offer-within-5s` · `L2-ghost-drivers-released` · `L3-fresh-positions-only`.
- **IN / OUT of scope**: IN: location streams, in-memory cell index, candidate shortlist, ETA ranking, batched assignment, fenced claims, offer/trip leases, rider car tracking, synthetic probes. OUT: surge pricing models, payments, turn-by-turn routing engine (SD-40), fraud, onboarding, pooled multi-rider capacity.
- **C4 context (L1)**: Rider → Ride matching (`[HTTPS]`) · Driver → Ride matching (`[gRPC]`) · Ride matching → Routing / ETA (`[gRPC]`, synchronous matrix call) · Ride matching → Trip lifecycle (`[Kafka]`, asynchronous trip and breadcrumb events).
- **Background primer: H3** (4 slides; sources: Uber Engineering's H3 post, 2018; h3geo.org): why hexagons (one neighbour distance) · 16 resolutions, aperture 7, res 8 ≈ 0.74 km² and res 9 ≈ 0.1 km² · `latLngToCell` → a 64-bit key in a hash map, `gridDisk` 1/7/19/37 cells · the vocabulary table (cell, resolution, gridDisk, hot-cell split, boundary) with where each is used.
- **The core is three things**: a lossy, overwrite-only in-memory cell index per city; one matcher per city making fenced conditional claims in a regional transactional store; and time-bounded leases on every offer and accepted trip.

## 2 · Back-of-the-envelope — the causal chain (GUIDELINES §3.3)

Every major number in four beats: calculation → threshold (named, labelled) → the naive design and how it breaks → what it
forces, and where it is used later (`used_in`, checked by `gen.py`). Seven numbers (the cap), then one summary table.

| Ref | Number | From | Arithmetic | Threshold (labelled) | Naive design and how it breaks | Forces | Used in |
|---|---|---|---|---|---|---|---|
| E-loc | 1.25 M writes/s | 5 M drivers, 4 s | 5,000,000 ÷ 4 s; × 100 B = 125 MB/s | one relational primary ~10–50 k small durable indexed writes/s (illustrative): 25–125 × over | `drivers(lat, lng)` + spatial index: row + WAL + index entry per report, vacuum falls behind, a 4 s-lagged replica serves dead positions | positions in RAM, overwrite-only, lossy; durable 1 s history batches only | V1, C4, ch5 |
| E-mem | ~1 GB | 5 M drivers | 5 M × 200 B | one server 64–256 GB: **not crossed** | one global index fits, but one crash or deploy blinds every city | shard by city for blast radius, not capacity | V1, C4 |
| E-req | 2,100 req/s | 900 M/month, 3 × peak; NYE city 10 × | 350/s × 2 × 3; one city 210/s × 10 | one PostgreSQL primary ~10–50 k tx/s: **not crossed** | nothing breaks on volume; the danger is two writers on one row | claims as durable conditional writes; 4,200 per tick fit one process per city | C1, V2 |
| E-contention | ~15 pairs / cell / tick | NYE city, 2 s tick | 4,200 per tick × 30 % ÷ 17 cells ≈ 74 per cell vs ~180 drivers; 74 × 73 ÷ 2 ÷ 180 ≈ 15 | `S1-one-trip-per-driver` allows 0 | nearest-available-wins: ~1 in 5 requests loses its first choice | an atomic claim; retries or one writer per city | C1, R2 |
| E-density | 180 vs 0.5 per cell | 3,000 drivers in 2 km; suburb | 3,000 ÷ 17 res-8 cells | the ranker wants ~20 candidates | one fixed cell: 0 at an edge, 300+ downtown | k-rings 1 → 3 to 20; res 9 for cells > 300 | C3 |
| E-eta | 42,000 pairs/s | 2,100 req/s | × 20 shortlisted (6.3 M/s without) | a routing call: a few thousand pairs in 100–300 ms | route every nearby driver: 150 × the work | shortlist 20, one ETA matrix per tick, cell-pair cache | C5 |
| E-budget | 2 s window | NFR 5 s p95 | 5 − 0.5 push − 0.7 lookup/ETA/claim = 3.8 s | `L1-offer-within-5s` | a 4 s window fits once; one slow ETA or lost claim goes past 5 s | window ≤ 2 s, 1.8 s spare for one retry | R2, C5 |

Budget bar (`budget.svg`): 0.5 s push + 0.7 s lookup, ETA, claim + 2 s window = 3.2 s; **1.8 s spare: one retry**.

## 3 · API contracts and the data model, derived

### 3.1 Journeys → API (one journey per core FR; every field tagged, untagged fields cut aloud)

| Journey | Sequence | Endpoint and why | Fields (tag) | Cut aloud |
|---|---|---|---|---|
| FR2 request | `j-request` | `POST /v1/rides` → `202`: matching takes seconds (`L1`) | `Authorization` (FR2, identity not in the body) · `Idempotency-Key` (`S2`) · `pickup` (FR2) · `202 Accepted` (`L1`) · `ride_id`, `state` (FR2) · `events_url` (FR4) | `dropoff`, `product` (pricing and classes OUT), vehicle/plate (onboarding), heading/speed |
| — | — | stream, not polling: 1,050 trips/s × 300 s ≈ 315 k waiting; polling 2 s ≈ 160 k req/s | — | — |
| FR1 report | `j-report` | `StreamDriver` gRPC: 1.25 M/s POSTs would re-auth every 4 s; the same stream carries offers | `lat`, `lng` (FR1) · `ts_ms` (`L3`) | `driver_id` (from stream auth), heading, speed; `seq` arrives in C4 |
| FR3 accept | `j-accept` | the same stream, down and up | `Offer{ride_id, pickup, eta_s}` (FR3) · `Accept{ride_id}` (FR3, `S2`) · `Decline` (FR3) | `driver_version` (C1), `offer_id`, `expires_at` (C2) |
| FR4 track | `j-track` | `GET /v1/rides/{id}/events` as SSE | `Accept: text/event-stream`, `Last-Event-ID` (FR4) · `matched` (FR2) · `car` (FR4) | — |

| Field | Needed by | Introduced in |
|---|---|---|
| `Idempotency-Key` | `S2-one-trip-per-accept` | 3.1 |
| `ts_ms` | `L3-fresh-positions-only` | 3.1 |
| `driver_version` (Offer, Accept) | `S1-one-trip-per-driver` | Challenge 1 (NEW) |
| `offer_id`, `expires_at`; `Accept{offer_id}` | `L2-ghost-drivers-released`, `S2` | Challenge 2 (NEW) |
| `seq` (LocationReport) | `L3-fresh-positions-only` | Challenge 4 (NEW) |

### 3.2 Entities and names

Conceptual (`erd-concept`, Chen): RIDER —REQUESTS (1:N)— TRIP —SERVED BY (N:1)— DRIVER; the note: at most one ACTIVE trip per
driver is the `S1` cardinality. Naming slide: a driver is three things at three temperatures — profile (cold, onboarding, OUT),
state (warm, durable, contended: `driver_state`), position (hot, 1.25 M/s, RAM). Hence `driver_state`, not `driver`.

### 3.3 Physical model, column group by column group (`erdsvg` stages `3a 3b C1 C2 C3 C4`, `since=` per column)

| Step | Slide / figure | Adds | Because |
|---|---|---|---|
| 1 | 3.3 trip (`erd-3a`) | `trip(trip_id PK)` | identity |
| 2 | | `+ rider_id, pickup` | FR2 |
| 3 | | `+ client_key` UK with `rider_id` | the Idempotency-Key |
| 4 | | `+ state` | lifecycle (`state-trip-v1`) |
| 5 | 3.3 driver state (`erd-3b`) | `driver_state(driver_id PK, state)` | the contended row |
| 6 | | `trip.driver_id FK`, `driver_state.trip_id` | the assignment; one active trip |
| 7 | | `driver_state.city_id IX` | clarification 4: cities independent |
| 8 | | `driver_pos` in memory (`driver_id, cell8, lat, lng, seen_at`) | FR1 + the 12 s freshness NFR |
| C1 | `erd-c1` | `driver_state.version`; `city_lease(city_id, epoch, leader_id)` | compare-and-set; fencing a deposed leader |
| C2 | `erd-c2` | `offer(offer_id, trip_id, driver_id, expires_at, outcome)`; `driver_state.lease_until` | several offers per ride; the 15 s and 30 s timers |
| C3 | `erd-c3` | `driver_pos.cell9` | hot-cell split |
| C4 | `erd-c4` | `driver_pos.seq` | out-of-order fixes |
| recap | `erd-physical` | the whole model, once | |

Lifecycle: `state-trip-v1` in 3.3 (matching → offered → accepted → on trip; decline back); the timers (`state-trip`) in Challenge 2.

## 4 · The design, driven by challenges

**V1** (`v1`): Rider → Ride API (`[HTTPS]`), Driver → Driver gateway (`[gRPC]`). The estimates already decided that 1.25 M location writes/s go to an in-memory **Location index** (`geo`, H3 cells per city) rather than PostgreSQL, while durable trips and driver state live in the regional **Trip store** (`trips`, PostgreSQL), and the gateway batches location history to the **Location log** (`log`, Kafka) for **Trip lifecycle** (`life`). In V1, the Ride API queries the Location index directly for the nearest driver, writes the trip to the Trip store, and asks the Driver gateway to push the offer.
Happy-path flow (`flow-v1`): 1 Driver streams location to gateway → 2 Gateway updates in-memory cell index → 3 Rider POSTs ride request to Ride API → 4 Ride API queries nearby drivers from index → 5 Ride API writes trip and assignment in Trip store → 6 Ride API pushes offer through Driver gateway.
Technology cards shown with V1: `api` (Ride API), `geo` (Location index).

| # | Challenge | Break | Mechanism | Fix (view) | Rejected | Version | Push → second fix |
|:-:|---|---|---|---|---|---|---|
| 1 | Two riders, one driver (crux, race) | `v1-break` (`api`, `trips`) | options A–F → **R1, R2** → M1 single city matcher + fenced conditional claim; `seq-claim` | `v2` (adds `match`); SQL `UPDATE`; `erd-c1`; API delta `driver_version`; tech: `match`, `trips` | Redis `SETNX` as the claim | **V2** | PostgreSQL primary fails over on NYE → synchronous standby; claims pause 10–30 s, never double-assign |
| 2 | The driver who vanishes | `comp-match`, `vanish-break` (`offer`) | M2 time-bounded offer & heartbeat leases + idempotent accept; `seq-vanish` | `vanish-fix` (`offer`); lease table; `erd-c2`; API delta `offer_id`, `expires_at`; `state-trip`; tech: `gw` | A long fixed offer timeout | zoom | Phone returns after 40 s saying "on my way" → store `version` wins; app told `trip_reassigned` |
| 3 | Boundaries and hot cells | `comp-geo`, `cell-break` (`query`) | M3 hexagonal k-rings + adaptive res-9 split; `kring` figure; cell systems table | `cell-fix` (`split`, `query`); k-ring pseudocode; `erd-c3` | Geohash prefixes alone | zoom | Stadium exit: 20,000 riders, 400 drivers → pickup-zone FIFO queue, surge signal, honest wait |
| 4 | A location shard dies | `shard-break` (`dtab`) | M4 soft state: refill from 4 s reports, monotonic `seq`, 12 s expiry | `shard-fix` (`ing`, `exp`); replication table; ingest pseudocode; `erd-c4`; API delta `seq`; tech: `log` | Replicating the index synchronously | zoom | 4 s of "no drivers" on NYE → hold city batch one extra tick; async warm standby for top cities |
| 5 | Nearest is not closest | `eta-break` (`cand`, `assign`) | M5 distance shortlist, road ETA matrix, windowed min-cost batch matching | `v3` (adds `eta`) + `eta-fix` (`batch`, `rank`, `assign`); greedy vs batch table; tick pseudocode | Straight-line distance | **V3** | Routing service down for 10 min → 300 ms timeout falls back to `haversine × detour`, marked |
| 6 | "No drivers" next to idle drivers | trace | synthetic probe trips + gateway-vs-index passive cross-check + `driver_state` audit | `v4` (adds `probe`); cards; symptom pairs; SLIs | Request success rate | **V4** | Probe passes while riders fail → passive per-pod stale share + per-cell idle-next-to-no check |

### Runner-ups (GUIDELINES §4.2) — Challenge 1, after the matrix and before the mechanism

| Id | Rival | Whiteboard view (`from` + `runner_up`) | How it works (`how_seq`) | Where it breaks (`breaks_seq`) | Number | The pick keeps / adds |
|---|---|---|---|---|---|---|
| R1 | Redis lock per driver (the one interviewers name) | `ru-redis` from `board` (V1 + the lock store drawn in; `api`, `lock`) · `seq-ru1-how` / `seq-ru1-breaks` | `SET lock:d NX PX 15000` → write trip → push offer | async replication loses the lock on failover → two riders, one driver; two stores, no atomic write (orphan lock); no fencing token after a GC pause | E-contention | keeps the TTL idea (→ `offer.expires_at`); adds the claim in the durable row behind a sync standby |
| R2 | Stateless pods + SQL compare-and-set, no leader (the closest; the Ch. 5 shape) | `ru-cas` from `containers` (V1, lock erased; `api`, `trips`) · `seq-ru2-how` / `seq-ru2-breaks` | the same `UPDATE … WHERE state='available' AND version=$v` from any pod | safety holds; ~15 collisions per hot cell per tick → ~1 in 5 retries, two retries eat the 1.8 s spare; greedy first-come quality (→ C5) | E-contention, E-budget | keeps the CAS exactly; adds one writer per city and the epoch fence |

Options matrix A–F: A all in one SQL DB · B nearest wins (V1) · C Redis lock (R1) · D one global solver · F stateless CAS (R2) · E the pick.

## 5 · When you don't need all this

One regional service and one **PostgreSQL + PostGIS** database (`alt`, ALTERNATE): drivers send location every 15 s into an unlogged/heap PostGIS table with a GiST spatial index, and each ride request finds the nearest available driver and claims them in one query with `SELECT … ORDER BY location <-> $pickup LIMIT 1 FOR UPDATE SKIP LOCKED`. Gives up: durable/heap writes for 4-second soft state, no 2 s batch assignment, no independent city shards. **Crossover**: 20,000 active drivers ÷ 15 s ≈ **1,300 updates/s** (comfortably inside one PostgreSQL primary); our 5 M drivers ÷ 4 s is **1.25 M updates/s**, nearly 1,000 × past it. Below ~20,000 active drivers (one or two mid-sized cities), ship PostGIS with `SKIP LOCKED`.

## 6 · Recap

`recap` badges: `api` `idempotent requests` · `gw` `5M streams + heartbeats` · `geo` `H3 k-rings + soft state` · `match` `city leader + 2s batch` · `trips` `fenced CAS + leases` · `log` `1s breadcrumb batches` · `probe` `synthetic trips + audit`. Component recaps: `recap-match` and `recap-geo`. Stack table from `stack.json`; six common mistakes; five follow-ups (queued next-ride before drop-off, pooled rides with seat capacity, surge pricing seam, multi-region city homing, week-one build order at the manager layer).

## C4 plan (`workspace.dsl` + `views.json`)

| View key | From | Overlays | Used on |
|---|---|---|---|
| c4-context | exported | steps | ch1 |
| containers | exported (master, grid 3 × 5) | — | Markdown only |
| v1 · flow-v1 · v1-break | containers | hide match, eta, probe · flow · breaks api, trips | ch4 |
| v2 | containers | hide eta, probe, api->geo, api->gw; new match | ch4.1 |
| comp-match | exported (grid 3 × 4, 4 grouped steps) | — | ch4.2, shown whole before the first zoom |
| vanish-break · vanish-fix | comp-match | keep + breaks / fix offer | ch4.2 |
| comp-geo | exported (grid 3 × 4, 4 grouped steps) | — | ch4.3, shown whole before the first zoom |
| cell-break · cell-fix | comp-geo | keep + breaks / fix query, split | ch4.3 |
| shard-break · shard-fix | comp-geo | keep + breaks / fix dtab, ing, exp | ch4.4 |
| eta-break · eta-fix | comp-match | keep + breaks / fix cand, batch, rank, assign | ch4.5 |
| v3 | containers | hide probe, api->geo, api->gw; new eta | ch4.5 |
| v4 | containers | hide api->geo, api->gw; new probe | ch4.6 |
| recap · recap-match · recap-geo | containers / components | badges | ch6 |
| alt | exported | alternate postgis | ch5 |

## Canon check

| Point the standard treatments make | Covered where (slide) / dismissed why |
|---|---|
| Geospatial index (geohash, quadtree, S2, H3) turning 2-D proximity into 1-D cell lookups | ch 4.3 mechanism M3, `kring` figure, and cell systems comparison table |
| Cell size trade-off and adaptive density handling | ch 2 density estimates; ch 4.3 hot-cell split (> 300 drivers to H3 res 9) |
| Boundary handling (nearest driver across a cell edge) | ch 4.3 `kring` figure (50 m driver in neighbour cell) and expanding k-ring pseudocode |
| Ephemeral location writes kept out of durable storage, justified by write-rate estimate | ch 1 thesis; ch 2 (1.25 M/s = 11 TB/day vs 1 GB RAM); V1; ch 4.4 soft state |
| Sharding by city / region for isolation and parallelism | ch 1 clarifying Q4 & NFRs; V1 `geo` card; V2 `match` leader per city |
| Two-phase matching: candidate search then atomic driver claim | ch 4.1 mechanism M1, `seq-claim`, fenced conditional SQL `UPDATE` |
| Offer state machine with timeouts, heartbeat leases, and idempotent accept | ch 3 `state-trip`; ch 4.2 mechanism M2, `seq-vanish`, lease table |
| Batch matching vs greedy first-come-first-served | ch 4.5 mechanism M5, greedy vs batch table, min-cost assignment pseudocode |
| Road-network ETA ranking vs straight-line distance | ch 1 Q3; ch 4.5 V3 `Routing / ETA` matrix call with cell-pair cache and detour fallback |
| Queued next-ride for a driver finishing a trip (curveball) | ch 6 follow-up 1 (`finishing` state + drop-off cell + remaining ETA) |
| Surge pricing and supply imbalance | dismissed aloud as pricing's lever (ch 1 scope; ch 4.3 stadium push; ch 6 follow-up 3) |
| Cross-city matching | dismissed aloud in ch 1 Q4: cities are independent |

## Budget (derivation-first: guidance, not caps)

| Chapter | Minutes | Words (gen.py) | Logical slides |
|---|---|---|---|
| 1 · Prompt + context | 6–8 | 1,005 | 17 |
| 2 · Estimates (7 causal chains + bar + summary) | 10–14 | 1,281 | 10 |
| 3 · API + data (3.1 journeys, 3.2 entities, 3.3 physical) | 12–16 | 1,508 | 20 |
| 4 · Design + challenges (incl. R1, R2 and the deltas) | 45–55 | 5,418 | 102 |
| 5 · Alternate | 2–3 | 178 | 4 |
| 6 · Recap | 6–7 | 730 | 9 |
| **Total** | **≈ 85–100 (pending render)** | **10,120** | **162** |
