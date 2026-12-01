# SD-39 · Nearby / ride matching (geo) — reference-solution outline (six-chapter, C4-first format)

Target level: staff (manager layer as one follow-up) · Format: GUIDELINES 2026-11-28 · Target 45–58 min · Word budget 6,000–7,200 ·
6 challenges. The slides and narration are `src/*.py`; the C4 views are `../workspace.dsl` + `../views.json`; the technologies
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
- **The core is three things**: a lossy, overwrite-only in-memory cell index per city; one matcher per city making fenced conditional claims in a regional transactional store; and time-bounded leases on every offer and accepted trip.

## 2 · Back-of-the-envelope

| Number | From (scale line) | Arithmetic | Label | The constraint it forces (rules out · requires) |
|---|---|---|---|---|
| Location writes | 5 M drivers ÷ 4 s | 5,000,000 ÷ 4 s = **1.25 M writes/s**; × 100 B = 125 MB/s | given / illustrative | rules out durable row updates on the hot path; requires in-memory overwrite-only storage |
| If written durably | location writes | 1.25 M/s × 86,400 s ≈ **1.1 × 10¹¹ rows/day** ≈ 11 TB/day | illustrative | rules out a relational or quorum database for live positions; batch history off the hot path |
| Live index memory | 5 M drivers | 5,000,000 × 200 B ≈ **1 GB** across all cities | illustrative | fits in memory easily; shard by city for fault isolation, not memory capacity |
| Gateway pods | 5 M drivers | 5,000,000 streams ÷ 50,000 streams/pod = **100 pods** | initial target | persistent bidirectional gRPC streams; driver → pod routing table for offers |
| Ride requests | 900 M trips/month, 3 × peak | (30 M ÷ 86,400 s ≈ 350/s) × 2 attempts × 3 peak = **2,100 req/s** | illustrative | claims are 600 × fewer than location writes; a regional PostgreSQL handles the claims |
| One city on NYE | peak (10 % city × 10) | 210 req/s × 10 = **2,100 req/s** in one city for 10 min | illustrative | one single-leader matcher per city (4,200 req per 2 s tick) still fits on one node |
| Downtown density | 3,000 drivers in 2 km | 3,000 ÷ 17 H3 res-8 cells (0.74 km²) ≈ **180/cell**; busiest > 300 | illustrative | rules out scanning a single coarse cell; split cells > 300 drivers to H3 res 9 (0.1 km²) |
| Suburb density | quiet hour | ~0.5 drivers per res-8 cell; k = 2 ring = **19 cells** (~14 km²) | illustrative | expand k-rings (k = 1, 2, 3) until 20 candidates are found |
| ETA pairs | 2,100 req/s | 2,100/s × 20 candidates = **42,000 pairs/s** (vs 6.3 M without shortlist) | illustrative | rules out all-pairs routing; shortlist 20 by haversine, batch per tick, cache by cell pair |

Budget bar (`budget.svg`, 5 s p95 request-to-offer): 2.0 s batch window + 0.7 s k-ring index, ETA matrix, min-cost solve and conditional claim + 0.5 s gRPC offer push = **3.2 s of 5.0 s** (1.8 s spare for slow ETA fallback or claim retry).

## 3 · API contracts and the data model

| Endpoint / event | Serves | Idempotency key · status codes | What the response says |
|---|---|---|---|
| `POST /v1/rides` | FR2 | `Idempotency-Key` (client request UUID) · `202 Accepted` (`200` on retry) | `ride_id`, `state: "matching"`, poll/stream URL |
| `gRPC StreamDriver(LocationReport ↔ DriverEvent)` | FR1, FR3 | monotonic `seq` per driver; `Accept(offer_id, driver_version)` | locations every 4 s up; `Offer(offer_id, expires_at)` and `TripAssigned` down |
| `GET /v1/rides/{id}/events` (SSE / stream) | FR2, FR4 | resume by `Last-Event-ID` · `200 OK` | `matched` (driver, vehicle, ETA) then smoothed car coordinates every 4 s |
| `ride.events` & `location.batches` (Kafka) | lifecycle | keyed by `trip_id` / `city_id` | `trip.started`, `trip.reassigned`, and 1 s batches of location breadcrumbs |

Physical tables (`erd-physical.svg`):
- `driver_state` (regional PostgreSQL, focus table: `driver_id PK`, `city_id IX`, `state: available | offered | on_trip`, `trip_id`, `version`, `lease_until`) — claims are one conditional `UPDATE` here.
- `trip` (regional PostgreSQL: `trip_id PK`, `rider_id IX`, `client_key UQ`, `city_id`, `driver_id`, `state`, `pickup_lat_lng`).
- `offer` (regional PostgreSQL: `offer_id PK`, `trip_id FK`, `driver_id FK`, `expires_at`, `outcome: pending | accepted | expired | declined`).
- `city_lease` (regional PostgreSQL mirror of etcd leader lease: `city_id PK`, `epoch`, `leader_id`, `expires_at`) — fences deposed matchers.
- `city_index_memory` (in-memory Go maps per city shard: `driver_id → cell, lat, lng, seq, seen_at` and `h3_cell → set(driver_id)`).

Lifecycle (`state-trip.svg`): `Matching` → `Offered` (15 s timer; decline/expiry returns to `Matching` and releases driver) → `Accepted` (30 s heartbeat lease) → `Arriving` (30 s heartbeat lease; lapse returns trip to `Matching`) → `On trip` (pickup, handed to trip lifecycle), plus `Cancelled / No drivers` exit.

## 4 · The design, driven by challenges

**V1** (`v1`): Rider → Ride API (`[HTTPS]`), Driver → Driver gateway (`[gRPC]`). The estimates already decided that 1.25 M location writes/s go to an in-memory **Location index** (`geo`, H3 cells per city) rather than PostgreSQL, while durable trips and driver state live in the regional **Trip store** (`trips`, PostgreSQL), and the gateway batches location history to the **Location log** (`log`, Kafka) for **Trip lifecycle** (`life`). In V1, the Ride API queries the Location index directly for the nearest driver, writes the trip to the Trip store, and asks the Driver gateway to push the offer.
Happy-path flow (`flow-v1`): 1 Driver streams location to gateway → 2 Gateway updates in-memory cell index → 3 Rider POSTs ride request to Ride API → 4 Ride API queries nearby drivers from index → 5 Ride API writes trip and assignment in Trip store → 6 Ride API pushes offer through Driver gateway.
Technology cards shown with V1: `api` (Ride API), `geo` (Location index).

| # | Challenge | Break | Mechanism | Fix (view) | Rejected | Version | Push → second fix |
|:-:|---|---|---|---|---|---|---|
| 1 | Two riders, one driver (crux) | `v1-break` (`api`, `trips`) | M1 single city matcher + fenced conditional claim; options A–E; `seq-claim` | `v2` (adds `match`); SQL `UPDATE`; tech: `match`, `trips` | Redis `SETNX` as the claim | **V2** | PostgreSQL primary fails over on NYE → synchronous standby; claims pause 10–30 s, never double-assign |
| 2 | The driver who vanishes | `comp-match`, `vanish-break` (`offer`) | M2 time-bounded offer & heartbeat leases + idempotent accept; `seq-vanish` | `vanish-fix` (`offer`); lease table; tech: `gw` | A long fixed offer timeout | zoom | Phone returns after 40 s saying "on my way" → store `version` wins; app told `trip_reassigned` |
| 3 | Boundaries and hot cells | `comp-geo`, `cell-break` (`query`) | M3 hexagonal k-rings + adaptive res-9 split; `kring` figure; cell systems table | `cell-fix` (`split`, `query`); k-ring pseudocode | Geohash prefixes alone | zoom | Stadium exit: 20,000 riders, 400 drivers → pickup-zone FIFO queue, surge signal, honest wait |
| 4 | A location shard dies | `shard-break` (`dtab`) | M4 soft state: refill from 4 s reports, monotonic `seq`, 12 s expiry | `shard-fix` (`ing`, `exp`); replication table; ingest pseudocode; tech: `log` | Replicating the index synchronously | zoom | 4 s of "no drivers" on NYE → hold city batch one extra tick; async warm standby for top cities |
| 5 | Nearest is not closest | `eta-break` (`cand`, `assign`) | M5 distance shortlist, road ETA matrix, windowed min-cost batch matching | `v3` (adds `eta`) + `eta-fix` (`batch`, `rank`, `assign`); greedy vs batch table; tick pseudocode | Straight-line distance | **V3** | Routing service down for 10 min → 300 ms timeout falls back to `haversine × detour`, marked |
| 6 | "No drivers" next to idle drivers | trace | synthetic probe trips + gateway-vs-index passive cross-check + `driver_state` audit | `v4` (adds `probe`); cards; symptom pairs; SLIs | Request success rate | **V4** | Probe passes while riders fail → passive per-pod stale share + per-cell idle-next-to-no check |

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

## Budget

| Chapter | Minutes | Words | Logical slides |
|---|---|---|---|
| 1 · Prompt + context | 6–8 | ~1,000 | 18 |
| 2 · Estimates | 4–5 | ~550 | 5 |
| 3 · API + data | 4–5 | ~520 | 5 |
| 4 · Design + challenges | 28–34 | ~4,100 | 58 |
| 5 · Alternate | 2–3 | ~220 | 3 |
| 6 · Recap | 4–5 | ~600 | 8 |
