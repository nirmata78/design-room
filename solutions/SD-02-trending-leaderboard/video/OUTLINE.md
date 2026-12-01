# SD-02 · Trending now / Top-K leaderboard — reference-solution outline (six-chapter, C4-first format)

Target level: staff · Format: GUIDELINES 2026-11-28 (issue #5) · Target 45–58 min · Word budget 6,000–7,200 · 6 challenges.
The slides and narration are `src/*.py`; the C4 views are `../workspace.dsl` + `../views.json`; the technologies `../stack.json`.

## Thesis and hook

- **Thesis** (key line): *Reads outnumber writes ten to one and leaderboard updates twenty-five thousand to one, so never sort on read: precompute a sliding window of ten-second sub-buckets on the write path, sum across partitions before taking a top-K heap, bound fifty million keys with a Count-Min Sketch plus a heavy-hitter heap, and serve an immutable snapshot blob whose freshness is proved by a live canary.*
- **Hook**: two ways to be wrong at 9 p.m. — a show ranked #11 on every partition that beats #1 overall if you merge lists instead of counts, and a frozen cache that looks identical to a steady evening (figure `tension`).

## Scale line

Volume per month: **100 B view-start events, 1 T leaderboard reads** (10 : 1 reads to events) · Window & retention: **10-minute sliding window** live (60 × 10-s buckets), **3 days** in the event log, **30 days** of 1-minute regional baselines (≈ 8.6 B rows) · Peak: **100,000 view-starts/s** (6 M/min) and **1,000,000 leaderboard reads/s** at the Sunday 9 p.m. premiere peak, with **one finale at 20,000 starts/s**; catalog grows from **100,000 studio shows** to **50 M user-generated clips** across **200 regions**.

## 1 · Prompt, clarifying Q&A and C4 context

- **Graded**: requirements (what "trending" means, catalog cardinality, staleness budget) · correctness (expire old views smoothly, sum counts before top-K, never merge partial top-10 lists) · trade-offs (exact ring buffers at 100k keys vs Count-Min Sketch + heavy hitters at 50M keys) · depth (ring-buffer subtraction, two-stage hot-key combiner, soft/hard cache TTLs) · operations (detecting a silently frozen leaderboard vs a quiet evening).
- **Clarifying** (5): read vs write volume (100k starts/s vs 1M reads/s at peak) · definition of trending (10-min sliding count, plus velocity lift over a show's baseline) · catalog cardinality (starts at 100k studio titles, expands to 50M user-generated clips) · exactness & duplicates (approximate ranking fine if heavy hitters are exact; players retry on flaky networks; 5-s dwell before firing) · scope of lists (national top 10 + 200 regional top 10s, refreshed every 5 s).
- **FR1** ingest view-start events idempotently · **FR2** 10-minute sliding-window top 10 (raw count and baseline velocity) · **FR3** serve national and 200 regional top-10 lists in < 20 ms · **FR4** scale to 50M clips within bounded memory and instant takedown filtering.
- **NFRs**: 100,000 events/s ingest (ack p99 ≤ 30 ms) · 1,000,000 reads/s (p99 ≤ 20 ms) · freshness p99 ≤ 5 s · cluster window state ≤ 8 GB even at 50M titles × 200 regions · 99.99 % read availability.
- **Properties**: `S1-monotonic-expiry` · `S2-complete-partition-sum` · `S3-bounded-overcount` · `L1-fresh-in-5s` · `L2-read-insulated`.
- **Out of scope**: personalized per-user recommendations, video transcoding and playback CDN, DRM and billing, comment feeds.
- **C4 context**: player apps → system (HTTPS events) · viewer → system (HTTPS reads) · system → catalog service (event stream / gRPC metadata & takedowns).
- **The core**: precompute on the write path into an immutable cached blob; expire via 10-second sub-window buckets; sum counts before truncating to top-K.

## 2 · Back-of-the-envelope

| Number | From | Arithmetic | Constraint it forces |
|---|---|---|---|
| Write rate | monthly volume | 10¹¹ ÷ 2.6 × 10⁶ s ≈ 38.5 k/s; peak **100 k/s** (6 M/min) | durable partitioned log; no DB write per view |
| Bandwidth | peak writes | 100 k/s × 160 B = **16 MB/s**; × 3 replicas = 48 MB/s | 32 Kafka partitions, 6 brokers |
| Log, 3 days | average writes | 6.2 MB/s × 259,200 s × 3 ≈ **4.8 TB** | 3 days on brokers; 10-min replay takes seconds |
| Read asymmetry | monthly reads | 10¹² ÷ 2.6 × 10⁶ s ≈ 385 k/s; peak **1 M/s** vs 40 list writes/s | **25,000 : 1** reads to updates; precompute + cache blob |
| Exact state (100k) | catalog, window | 100 k titles × (60 × 4 B + 60 B key) ≈ **30 MB** national | fits in memory for 100k titles; **6 GB** for 200 regions |
| Exact state (50M) | UGC catalog | 50 M × 200 regions × 300 B = **3 TB** | rules out exact per-key maps; forces Count-Min Sketch |
| Sketch state (50M) | UGC catalog | 4 × 32,768 × 4 B = 512 KB/bucket × 60 = **30 MB/region** | **6 GB** across all 200 regions + top-1,000 exact heap |
| Hot finale | peak writes | 20,000 starts/s on one title | local 1-s combiner before shuffle by title |
| Freshness budget | NFR | 0.5 + 0.2 + 2.0 + 0.3 + 1.0 = **4.0 s** of 5.0 s | 10-s sub-buckets, 2-s sliding emit, 1-s edge cache |

## 3 · API and data model

`POST /v1/views` (FR1; batch of view-start beacons after 5-s dwell, `event_id` UUIDv7 minted by player, `title_id`, `region`, `client_ts`; 202 after log ack) ·
`GET /v1/trending?region=US&limit=10` (FR2, FR3; returns immutable pre-joined snapshot with `as_of`, `window_sec: 600`, `version`, `stale: false`, `items` with count and velocity lift) ·
`POST /v1/catalog/takedowns` (FR4; internal event/webhook marking `playable: false` to filter a title immediately from the cached top-25 blob).
Tables (`erd-physical`): `leaderboard_blob` (Redis, `region` PK, top-25 JSON, `as_of`, `version`) · `window_ring` (Flink keyed state, `(region, title_id)` PK, 60 × uint32 ring buffer + `rolling_sum`) · `cms_bucket` (Flink state, `(region, bucket_idx)` PK, `4 × 32768` uint32 matrix + top-1,000 heap) · `minute_baseline` (ClickHouse, `(region, title_id, minute)` PK, 30-day rolling counts for z-score lift) · `title_meta` (in-memory broadcast table from Catalog service).
Lifecycle of a 10-second sub-window bucket (`state-bucket`): active (accumulating) → sliding (included in 10-min sum, 59 slots) → expiring (subtracted from rolling sum / total sketch) → zeroed (recycled in ring).

## 4 · The design, driven by challenges

**V1** (`v1`): player apps → collector → view event log → window aggregator (Flink) → leaderboard cache (Redis) ← leaderboard API ← viewer (with catalog service feeding metadata). Precomputes on write, serves from cache on read. Flow `flow-v1`. Tech cards: collector (Go), view event log (Kafka).

| # | Challenge | Break | Mechanism | Fix (view) | Rejected | Version | Push → second fix |
|:-:|---|---|---|---|---|---|---|
| 1 | How do views expire at 10 min — and what if a player retries? | `exp-break` (raw event log in RAM or tumbling reset) | M1 60 × 10-s ring buffer + 2-min event-ID dedup; `seq-slide` | `exp-fix`, pseudocode; tech: window aggregator (Flink) | Redis `EXPIRE` per view event | zoom | 20-min offline event or 2031 clock → clamp `client_ts`, drop >10 min late |
| 2 | 32 tasks have partial counts, and one finale takes 20k/s | `part-break` (merging local top-10 lists drops #11 everywhere) | M2 two-stage combine-by-title, then exact sum before top-K heap | `part-fix` | Merging per-partition top-10 lists | **V2** | "Raw count just shows the biggest show" → `v2` adds `hist` (ClickHouse) for 24h baseline velocity lift |
| 3 | Catalog grows from 100k shows to 50M UGC clips | `ugc-break` (3 TB of exact ring buffers OOMs Flink) | M3 windowed Count-Min Sketch (4×32,768 per 10-s bucket) + top-1,000 exact heavy-hitter heap; options A–D | `ugc-fix`, pseudocode | Unbounded hash map / 1% random sampling | zoom | Hash collisions inflating a mid-tier clip → conservative update + exact ring buffer once in top-1,000 |
| 4 | Curveball: Top 10 for 200 regions plus national | `reg-break` (summing 200 regional top-10s drops a show ranked #11 in every region) | M4 dual-key combiner emit (`region` + `NATIONAL` as virtual region 201) before top-K truncation | `reg-fix`; tech: history store (ClickHouse) | Summing regional top-10 lists | zoom | Spoofed region or 60 % traffic in one metro → collector Geo-IP + pre-shuffle combiner |
| 5 | 1M reads/s at 9 p.m. + instant rights takedown | `v3`, `cache-break` (Redis `ZREVRANGE` per read / 5-s TTL stampede) | M5 immutable Top-25 snapshot blob + edge CDN & API in-process cache (`stale-while-revalidate`); `seq-read` | `cache-fix`; tech: leaderboard cache (Redis) & API/CDN | Querying Redis `ZSET` on read / short delete TTL | **V3** | Rights takedown at 9:03 p.m. → filter Top-25 blob against catalog blocklist in < 2 s |
| 6 | "How would you know it has silently gone stale?" | trace (frozen cache looks like a quiet evening; all HTTP 200s) | M6 `as_of` age SLI at the public edge + synthetic `__canary__` show + shadow ClickHouse rank audit | `v4`, `obs-fix`, symptom pairs | Consumer-lag and HTTP-500 alerts alone | **V4** | Prober sees fresh Redis while CDN serves stale → probe through public CDN URL + client beacons |

## 5 · When you don't need all this

One Redis instance + PostgreSQL catalog (`alt`, ALTERNATE): collector runs a Lua script incrementing 10-second bucketed `ZSET`s (`ZINCRBY trending:bucket:{t} 1 title_id` with `EXPIRE 660`) and a background ticker runs `ZUNIONSTORE` over the last 60 buckets every 2 seconds. Gives up: bounded to ~100k titles and single-node write throughput (~50k ops/s), no replayable event log, no 50M-key sketch, no multi-day baseline history. **Crossover**: one Redis primary handles ~50,000 scripted updates/s and ~100,000 active keys comfortably; below **5,000 view-starts/s** and **100,000 titles**, ship the single-Redis `ZUNIONSTORE` design.

## 6 · Recap

`recap` badges: `col` `Geo-IP + clamp` · `log` `32 partitions` · `win` `M1 M2 M3 M4` · `hist` `velocity baseline` · `cache` `M5 · Top-25 blob` · `api` `in-RAM + filter` · `cdn` `2 s SWR` · `probe` `M6 · canary + as_of`.
Component recap views: `recap-win` (inside the window aggregator) and `recap-api` (inside the leaderboard serving tier).
Stack table from `stack.json`; six mistakes; five follow-ups (personalized trending by genre, sliding 24-hour and 7-day windows, botnet view-stuffing detection, cross-continent global leaderboard, real-time push to open home screens via SSE).

## C4 plan (`workspace.dsl` + `views.json`)

| View key | From | Overlays | Used on |
|---|---|---|---|
| c4-context | exported | steps | ch1 |
| containers | exported (master, grid 3 × 5) | — | Markdown only |
| v1 · flow-v1 | containers | hide hist, cdn, probe · flow | ch4 |
| v2 | containers | hide cdn, probe · new hist | ch4.2 |
| v3 · flow-read | containers | hide probe · new cdn · flow | ch4.5 |
| v4 | containers | new probe | ch4.6 |
| comp-win | exported (grid 3 × 4, 4 grouped steps) | — | ch4.1, shown whole before first zoom |
| comp-api | exported (grid 3 × 3, 3 grouped steps) | — | ch4.5, shown whole before first zoom |
| exp-break · exp-fix · part-break · part-fix · ugc-break · ugc-fix · reg-break · reg-fix | comp-win | keep + breaks / fix (rest dimmed), via zoom() | ch4.1–4.4 |
| cache-break · cache-fix · obs-fix | comp-api | keep + breaks / fix (rest dimmed), via zoom() | ch4.5–4.6 |
| recap | containers | badges | ch6 |
| recap-win | comp-win | badges | ch6 |
| recap-api | comp-api | badges | ch6 |
| alt | exported | alternate cache | ch5 |

## Canon check

| Point the standard treatments make | Covered where (slide) / dismissed why |
|---|---|
| Read/write asymmetry → precompute on write, serve from cache | thesis, ch 1, ch 2, V1, challenge 5 |
| Durable partitioned stream before aggregation | V1, ch 4, tech card `log` |
| Sliding window via bucketed sub-windows (ring buffer expiry) | challenge 1 (`exp-fix`, `seq-slide`, pseudocode) |
| Per-partition partial counts must be summed before top-K (never merge top-10 lists) | challenge 2 (`part-break`, `part-fix`) |
| Local combiner for hot keys before shuffle by title | challenge 2 (`part-fix`) |
| Min-heap of size K (not full sort of all titles) | challenge 2 & 3 |
| Exact counting (100k titles) vs Count-Min Sketch + heavy hitters (50M UGC titles) | challenge 3 (options matrix, `ugc-fix`, pseudocode) |
| Count-Min Sketch trade-off: over-counts, never under-counts | challenge 3 (`S3-bounded-overcount`) |
| Raw volume vs velocity / rate-of-change over baseline | ch 1 Q&A, challenge 2 push (`v2`, `hist`) |
| Regional top 10 (200 regions) + national top 10 without the regional-merge trap | challenge 4 (`reg-break`, `reg-fix`) |
| Staleness budget & avoiding TTL-expiry cache stampedes | ch 2 (`budget`), challenge 5 (`cache-fix`, `seq-read`) |
| Detecting a silently frozen leaderboard vs a quiet news day | challenge 6 (`v4`, `obs-fix`, canary + `as_of` SLI) |
| Personalized recommendation feeds & collaborative filtering | dismissed aloud: out of scope (separate ML ranking service) |
| Video streaming CDN and transcoding pipeline | dismissed aloud: out of scope; player emits view-start beacon only |

## Budget

| Chapter | Minutes | Words | Logical slides |
|---|---|---|---|
| 1 · Prompt + context | 5–6 | ~950 | 16 |
| 2 · Estimates | 4–5 | ~500 | 5 |
| 3 · API + data | 4–5 | ~450 | 5 |
| 4 · Design + challenges | 28–34 | ~4,100 | 64 |
| 5 · Alternate | 2–3 | ~220 | 3 |
| 6 · Recap | 4–5 | ~520 | 8 |
| **Total** | **~50–55 min** | **~6,740** | **~101** |
