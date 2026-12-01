# SD-08 · News feed / home timeline — reference-solution outline (six-chapter, C4-first format)

Target level: staff (manager layer as one follow-up) · Format: GUIDELINES 2026-11-28 · Target 45–58 min · Word budget 6,000–7,200 ·
6 challenges. The slides and narration are `src/*.py`; the C4 views are `../workspace.dsl` + `../views.json`; the technologies
`../stack.json`. Every number below is illustrative or derived from the scale line.

## Thesis and hook

- **Thesis** (key line): *A home feed is a materialised view that is cheap to read for almost everyone and impossible to precompute
  for a few: push post IDs into bounded timelines for active followers of ordinary accounts, pull celebrities at read time, derive
  the line between them from arithmetic, and keep every correctness rule — deletes, blocks, audience — on the read path.*
- **Hook** (figure `hook`): the follower distribution spans six orders of magnitude — median ~200 followers, top 1 % ~10,000, and
  celebrities over 110 million; one post copied per follower is either 200 writes or 110 million writes.

## Scale line (GUIDELINES §3.1)

Volume per month: **1.5 B posts published** (50 M a day from 500 M DAU, 1 B total users) and **75 B feed opens** (2.5 B a day,
5 opens per active user, avg 200 followees per user) · Retention: **posts kept forever** (~18 B posts a year, ~1 KB metadata each),
**active timelines bounded to 500 post IDs per viewer** (30-day active window) · Peak and its cause: **3 × in the evening**
(90,000 feed opens/s, 1,700 posts/s), **one celebrity with 110 M followers posting**, and **New Year's Eve at 10 × post rate**
(6,000 posts/s for ten minutes).

## 1 · Prompt, clarifying Q&A and C4 context

- **What this question grades** (weak · strong):
  - **Requirements**: "Show friends' posts sorted by time" · Asks the follower distribution and finds the 110 M tail; asks "twice or never: which is worse?"; puts numbers on freshness and latency
  - **Correctness**: Copies of post bodies treated as truth; deletes chased across timelines · IDs only in timelines, hydrated from an isolated post cache; visibility filtered on read; idempotent inserts and a stable cursor
  - **Trade-offs**: Picks pure push or pure pull and defends it · A hybrid with a threshold derived from both sides of the arithmetic, hysteresis, and active-only fan-out
  - **Depth**: Stops at "add a Redis cache" · Crossing the threshold without a backfill; rebuild stampede control with singleflight and a token bucket; ranking under a hard deadline with a counted fallback
  - **Operations**: Uptime and CPU dashboards of the feed API · End-to-end post-to-visible freshness SLI from synthetic accounts per tier; quality metrics and the RAM bill lever
- **Clarifying questions** (6) and the interviewer's answers:
  1. *Users and read-to-write ratio?* — 1 B total users, 500 M daily active opening the app 5 times a day; feed opens are ~50–100 × post writes → optimise the read path, pay on the write path, and precompute only for active users.
  2. *How many accounts does a user follow, and what is the tail?* — Average ~200 followees; on the other side, celebrities have over 100 M followers → pure pull does 200 reads per open, pure push does 100 M+ writes on one post; forces a hybrid.
  3. *Latency and ordering?* — p99 under 200 ms for the first 50 items, ranked by an existing scoring service (treat the model as a black box), paginated after → ranking is an external dependency with a strict millisecond budget and a fallback.
  4. *How fresh must a post be?* — Within 5 seconds (p95) for close follows; up to a minute is tolerable generally → rules out synchronous fan-out in the post request; motivates priority lanes for close ties.
  5. *What content, and what must remove/delete mean?* — Text and image references (video out of scope); deleted posts, blocked accounts, or audience changes must vanish from every feed within 5 seconds → timelines cannot store unrevocable post bodies; filtering must run on read.
  6. *Which is worse: seeing a post twice, or missing a close friend's post?* — A duplicate on screen is a visible bug; missing a close friend's post is worse → idempotent sorted-set inserts, cursor pagination over a session snapshot, and read-time pull for close ties.
- **Functional requirements**:
  - **FR1 · Publish**: Publish a post (text and media IDs) idempotently, visible to the author's followers.
  - **FR2 · Read**: Read the ranked home feed — first 50 posts within 200 ms, then paginated with a stable cursor.
  - **FR3 · Follow**: Follow and unfollow accounts with immediate effect on the feed.
  - **FR4 · Remove**: Delete a post, block/mute an account, or restrict audience — hidden from every feed within 5 seconds.
- **NFRs** with numbers (initial targets):
  - **200 ms** p99 read latency for the first page at **90,000 opens/s** peak
  - **≤ 5 s** p95 post-to-visible freshness for active followers (and ≤ 5 s for a delete or block to take effect)
  - **99.95 %** read availability (degrades to chronological/close-tie order rather than failing)
  - **Never lose an acknowledged post** (posts store is the durable source of truth; every timeline is derived and rebuildable)
- **Properties**:
  - Safety: `S1-hidden-stays-hidden` (a viewer never sees deleted, blocked, or out-of-audience content past 5 s) · `S2-never-lose-a-post` (an acknowledged post is durable in the source of truth even if every cache is lost) · `S3-no-duplicate-posts` (a post never appears twice in the same feed session)
  - Liveness: `L1-fresh-in-5s` (a new post reaches active followers' feeds within 5 s p95) · `L2-open-in-200ms` (every feed open returns within 200 ms p99, degraded if needed) · `L3-rebuilt-on-open` (a lost or expired timeline is rebuilt on the reader's next open without overloading the store)
- **IN / OUT of scope**:
  - IN: post creation and outbox, hybrid fan-out, timeline and celebrity caches, post hydration cache, read-time visibility filter, cursor pagination, ranking integration under a deadline, shard-loss rebuild, freshness observability.
  - OUT on purpose: training the ranking ML model, media upload/CDN (SD-11), push notifications (SD-12), social graph storage internals (SD-14), ad auction insertion, like/comment count aggregation (a separate counter service).
- **C4 context (L1)**:
  - `Author` → `News feed` (`[HTTPS]`, publishes/deletes posts)
  - `Reader` → `News feed` (`[HTTPS]`, reads paginated home feed)
  - `News feed` → `Social graph` (`[gRPC]`, reads followers, followees, blocks, counts)
  - `News feed` → `Ranking service` (`[gRPC, 80 ms]`, scores candidate post IDs under a hard deadline)
- **The core is four things**: a durable source of truth for posts and author indexes; a per-reader bounded ID view built by hybrid push and pull; a read path that filters, ranks under a deadline, and hydrates inside 200 ms; and a rate-limited rebuild path when a view is lost.

## 2 · Back-of-the-envelope

| Number | From (scale line) | Arithmetic | Label | The constraint it forces (rules out · requires) |
|---|---|---|---|---|
| Feed opens | 75 B/month, 3 × peak | 2.5 B ÷ 86,400 s ≈ **29,000/s** avg; × 3 ≈ **90,000/s** peak | derived | rules out database joins on read; requires serving from memory |
| Pure pull reads | 90,000/s × 200 followees | 90,000 × 200 = **18 M author-index reads/s** at peak | derived | rules out pure pull at 500 M DAU; requires precomputing timelines |
| Post writes & fan-out | 1.5 B/month (50 M/day) | 50 M ÷ 86,400 ≈ **580/s** avg (1,700/s peak); × 200 ≈ **120,000 inserts/s** | derived | writes are small at the source; push fan-out is affordable for ordinary authors |
| Active-only fan-out | 120,000 inserts/s | ~50 % of followers active in 30 days → **60,000 inserts/s** | illustrative | skip inactive followers; rebuild returning users by pull on open |
| One celebrity post | 110 M followers | 1.1 × 10⁸ ÷ 120,000 inserts/s ≈ **900 s (15 min)** of the entire fleet | derived | kills pure push; requires pulling celebrities above a threshold |
| Hybrid threshold | 5 s freshness, 200 ms read | Write: 10⁴–10⁵ followers ≈ 0.08–0.8 s; Read: 20 celebs × 0.5 ms = **10 ms** | derived | push below ~10 k, mid tier 10 k–100 k (1-day active), pull above 100 k |
| Timeline RAM (IDs vs bodies) | 500 M DAU × 500 entries | IDs: 500 M × 500 × 16 B = **4 TB** (12 TB × 3); bodies (1 KB) = **250 TB** | derived | rules out storing post bodies in timelines (60 × RAM); store 16-byte IDs only |
| Hydration reads | 90,000 opens/s × 50 posts | 90,000 × 50 = **4.5 M post reads/s** at peak; hot 48 h set ≈ **100 GB** | derived | rules out hydrating from PostgreSQL; requires an isolated Memcached post cache |
| Shard-loss rebuild wave | 5 M users/shard (100 shards) | 20 % open in 10 min → 1,700/s × 200 = **340,000 author-index reads/s** | illustrative | requires per-user coalescing, a global rebuild rate limit, and a degraded feed |
| Post storage | 1.5 B/month × 1 KB | 1.5 TB/month → **18 TB/year** of durable post rows and author indexes | derived | shard PostgreSQL by time-ordered `post_id`; partition Cassandra `author_index` by `author_id` |

Budget bar (`budget`): **200 ms p99 read latency** — timeline + celebrity fetch **10 ms** (`data`), graph blocks + visibility filter **10 ms** (`service`), ranking service **80 ms hard deadline** (`queue`), post cache multi-get hydration **20 ms** (`data`), serialization + network **20 ms** (`edge`) = **140 ms used, 60 ms spare** for GC/tail jitter.

## 3 · API contracts and the data model

| Endpoint / event | Serves | Idempotency key · status codes | What the response says |
|---|---|---|---|
| `POST /v1/posts` | FR1 | `Idempotency-Key` header · `201 Created` (retry → `200 OK`) | `{post_id, created_at}` (64-bit time-sortable ID; commits post, author index, and outbox) |
| `GET /v1/feed?limit=50&cursor=` | FR2 | — · `200 OK` | `{items[50], next_cursor, fallback}` (cursor encodes `(score, post_id)` of last item; `fallback` flags ranking/rebuild degradation) |
| `POST /v1/follows/{id}` · `DELETE` | FR3 | idempotent edge write · `200 OK` | updates social graph; no timeline backfill (covered by read merge or next post) |
| `DELETE /v1/posts/{id}` · `POST /v1/blocks/{id}` | FR4 | — · `200 OK` | sets `status = deleted` + outbox invalidation event; hidden on read within 5 s |
| `Rank(viewer_id, candidate_ids[], deadline_ms=80)` | FR2 | internal gRPC · deadline 80 ms | `{scores[]}` for ~200 candidate IDs; timeout triggers local recency + close-tie fallback |

Physical tables (`erd-physical`), in build order:
1. `post` (sharded PostgreSQL, PK `post_id` 64-bit time-ordered, `author_id`, `text`, `media_refs`, `audience`, `status`, `created_at`) — the durable source of truth.
2. ` outbox` (sharded PostgreSQL, same shard as `post`, `event_id` PK, `post_id` FK, `author_id`, `event_type`, `created_at`) — committed in one transaction with `post`.
3. `author_index` (Cassandra wide-column, PK `(author_id, created_at DESC, post_id)`, `status`) — one partition per author, newest first, serving celebrity pull, shard-loss rebuild, and 48-hour catch-up.
4. `timeline_cache` (Redis Cluster in memory, key `tl:{viewer_id}` sorted set of ≤ 500 `(post_id, author_id, ts)` and `celeb:{author_id}` sorted set of ≤ 100 post IDs, plus `sess:{viewer_id}` ranked snapshot).
5. `post_cache` (Memcached in memory, key `post:{post_id}` hydrated post body + status, 5-min TTL, plus `removed:recent` tombstone set).

Lifecycle (`state-post`): `Published` → `FannedOut` (ordinary/mid pushed to active timelines, or celebrity appended to `celeb:{author}`) → `Restricted` (audience narrowed, filtered on read) → `Deleted` (tombstone in `post` + `post_cache` invalidated, filtered on read within 5 s) → `Purged` (lazy background removal of stale IDs from timelines and storage).

## 4 · The design, driven by challenges

**V1** (`v1`, the C4 container view): `Author` → `Post service` (Go) → `Posts store` (sharded PostgreSQL for posts + Cassandra for `author_index`). `Reader` → `Feed service` (Go) → asks `Social graph` for the reader's 200 followees and block set, reads recent post IDs from `Posts store` (`author_index`), sends the top 200 candidate IDs to `Ranking service`, and hydrates the top 50 posts from `Posts store`. Simple, stateless, and already separates the write and read paths while passing IDs (not bodies) to ranking.
Happy-path flow on V1 (`flow-v1`): 1 `POST /v1/posts` · 2 write `post` + `author_index` · 3 `GET /v1/feed` · 4 fetch followees & blocks from `Social graph` · 5 read recent post IDs from `Posts store` · 6 score top 200 at `Ranking service` and return 50.
Technology cards shown with V1 (from `stack.json`): `post` (Post service), `postsdb` (Posts store).

### Challenges

| # | Challenge | Break | Mechanism | Fix (view) | Rejected | Version | Push → second fix |
|:-:|---|---|---|---|---|---|---|
| 1 | Ninety thousand opens a second, and the 110 M-follower post | `v1-break` (`postsdb`, `feed`: 18 M reads/s; pure push = 110 M writes) | M1 Hybrid fan-out: push bounded IDs to active followers below the line, pull celebrities at read time; options A–E; `seq-celebrity` | `v2` (adds `events`, `fanout`, `timelines`); tech: `events`, `timelines` |Push to every follower for every author | **V2** | New Year's Eve 10 × burst of ordinary posts → two Kafka lanes (close-tie fast lane vs general lane), keyed by author |
| 2 | Where is the line, and who crosses it overnight? | `comp-fanout` whole, then `tier-break` (`tier`, `act`) | M2 Two-sided arithmetic threshold with three tiers, hysteresis, and active-only filtering; `seq-tier` | `tier-fix`, worker pseudocode; tech: `fanout` | One fixed follower-count threshold | zoom | Power reader (300 celebrities = 150 ms) & 48-hour chronological catch-up → precompute power reader's celebrity merge; 48 h catch-up queries `author_index` (source of truth), not Redis timelines |
| 3 | Delete, block, and 4.5 million post reads a second | `del-break` (`timelines`, `postsdb`: chasing copies races fan-out; 4.5 M reads/s on DB) | M3 IDs in the view, hydration through an isolated post cache, and visibility filtering on the read path; `seq-delete` | `v3` (adds `pcache`); tech: `pcache` | Deleting from every follower's timeline | **V3** | Lost invalidation event & viral hot post key → 5-min TTL backstop + 1-hour `recently_removed` set + tiny in-process L1 cache on `feed` |
| 4 | Twice, or never: worker crashes and a shifting scroll | `comp-feed` whole, then `dup-break` (`merge`, `page`) | M4 Idempotent sorted-set inserts keyed by `post_id` and cursor pagination over a session snapshot; `seq-dedupe` | `dup-fix`, cursor pseudocode; tech: `feed` | Exactly-once delivery from the broker alone | zoom | Ranking reorders between page 1 and page 2, or fan-out lags for a close friend → session snapshot (~200 ranked IDs cached for scroll session) + read-time pull for top close ties |
| 5 | A timeline shard is lost, and the ranker takes 300 ms | `resil-break` (`reb`, `rcli` on `comp-feed`: 340 k rebuild reads/s + 300 ms ranker) | M5 Protected rebuild by pull (singleflight + token bucket + degraded feed) and a hard 80 ms ranking deadline with fallback; `seq-rebuild` | `resil-fix`, read-path pseudocode; tech: `graph-ranking` | Replicating every timeline synchronously / waiting for ranking | zoom | Whole regional timeline cluster lost, or ranking wants 120 ms / runs at 30 % fallback unnoticed → cross-region timeline replica or degraded feed warmed by activity; pre-rank on prefetch; fallback rate is ranking's SLI with auto-rollback |
| 6 | How would you know the feed silently got worse? | trace (30 % of mid-tier authors misrouted to pull; all servers 200 OK) | M6 Synthetic authors & followers per tier measuring `post-to-visible` freshness SLI, quality SLIs, and symptom-pair diagnosis | `obs-fix` (`probe`, `rcli`, `reb` on `comp-feed`), cards, symptom pairs | Dashboards of CPU and error rate | zoom | Timeline RAM bill doubled while DAU grew 10 % → cost observability (RAM/DAU, inactive insert share, entries/timeline) and pulling the 30-day active or 500→300 bound lever |

## 5 · When you don't need all this

The simpler design (`alt`, marked ALTERNATE on `app`): one stateless `Feed server` (Go), one `Posts store` (PostgreSQL with a read replica and an `(author_id, created_at DESC)` index), and one `Post cache` (Redis caching hydrated posts and a 60-second per-reader merged feed result). No Kafka log, no fan-out workers, no precomputed per-viewer timelines, no celebrity tiering.
What it gives up: up to 60 seconds of staleness on a cache hit, and a 200-way index merge on every cache miss.
The crossover number from chapter 2: **~1,000 feed opens a second at peak (about 5 M DAU)**. With an 80 % 60-second result-cache hit rate, 200 misses/s × 200 followees = 40,000 index reads/s, which one PostgreSQL read-replica cluster serves comfortably. At our 90,000 opens/s peak (18 M reads/s on misses), it melts — 90 × past the crossover.

## 6 · Recap

Final view badges (`recap`): `post` `outbox + idempotency` · `postsdb` `sharded + author index` · `events` `two lanes, by author` · `fanout` `3 tiers + active only` · `timelines` `500 IDs + celeb lists` · `pcache` `multi-get + tombstones` · `feed` `filter + 80 ms deadline`.
Component recap views:
- `recap-fanout`: `cons` `commits offset last` · `tier` `10k / 100k hysteresis` · `pager` `1,000 per page` · `act` `30d push · 1d mid` · `pipe` `idempotent ZADD` · `cwrite` `recent-100 list`.
- `recap-feed`: `merge` `timeline + celebs` · `filt` `blocks + tombstones` · `rcli` `80 ms deadline` · `page` `cursor + snapshot` · `hydr` `50-ID multi-get` · `reb` `singleflight + limit` · `probe` `freshness per tier`.
The stack table from `stack.json`; six common mistakes; five follow-up questions (48-hour catch-up as the default tab · comment and like counters at read time · multi-region active-active feed serving · privacy/Close-Friends lists · week-one migration and three team seams at the manager layer).

## C4 plan (`workspace.dsl` + `views.json`)

| View key | From | Overlays | Used on |
|---|---|---|---|
| c4-context | exported | steps | ch1 |
| containers | exported (master, grid 3 × 5, 11 elements) | — | Markdown only |
| v1 · flow-v1 · v1-break | containers | hide events, fanout, timelines, pcache · flow · breaks postsdb, feed | ch4, 4.1 |
| v2 | containers | hide pcache · new events, fanout, timelines | ch4.1 |
| del-break · v3 | containers | hide pcache + breaks timelines, postsdb · new pcache | ch4.3 |
| comp-fanout | exported (grid 3 × 4, 3 grouped steps) | — | ch4.2, shown whole before the first zoom |
| tier-break · tier-fix | comp-fanout | keep + breaks / fix | ch4.2 |
| comp-feed | exported (grid 3 × 5, 4 grouped steps) | — | ch4.4, shown whole before the first zoom |
| dup-break · dup-fix · resil-break · resil-fix · obs-fix | comp-feed | keep + breaks / fix | ch4.4, 4.5, 4.6 |
| recap · recap-fanout · recap-feed | containers / components | badges | ch6 |
| alt | exported | alternate app | ch5 |

## Canon check

| Point the standard treatments make | Covered where (slide) / dismissed why |
|---|---|
| Feed publishing and feed retrieval separated as two paths | V1, ch 4 (`flow-v1`, `v2`) |
| Fan-out on write vs fan-out on read, pros and cons | ch 1 hook (`hook`), ch 2 estimates, ch 4.1 options matrix |
| Hybrid fan-out: push for ordinary authors, pull for celebrities | ch 4.1 (`v2`, `seq-celebrity`) |
| Where the celebrity threshold sits, and crossing it without backfill | ch 2 threshold row, ch 4.2 (`comp-fanout`, `tier-fix`, `seq-tier`) |
| Inactive users: don't fan out to accounts inactive > 30 days | ch 2 active-only row, ch 4.2 (`act` component, 30 d push / 1 d mid tier) |
| Timelines store post IDs (4 TB), never post bodies (250 TB) | ch 2 timeline RAM row, ch 3 ERD, ch 4.3 |
| Multi-layer caching: timeline cache, celebrity cache, post cache, graph cache | ch 3 `erd-physical`, ch 4.1–4.3 (`timelines`, `pcache`, `stack.json`) |
| Outbox + partitioned log between post creation and fan-out | ch 3 `erd-physical`, ch 4.1 (`events` tech card) |
| Deletes, blocks, and audience changes enforced on the read path | ch 4.3 (`v3`, `seq-delete`, `filt` and `hydr`) |
| Idempotent fan-out inserts + stable cursor pagination over a session snapshot | ch 4.4 (`comp-feed`, `dup-fix`, `seq-dedupe`) |
| Cache shard loss and rebuild stampede control (singleflight + rate limit + degraded feed) | ch 2 shard-loss row, ch 4.5 (`resil-fix`, `seq-rebuild`) |
| Ranking as a separate stage with a hard 80 ms deadline and fallback | ch 2 budget bar (`budget`), ch 4.5 (`rcli`, `resil-fix`) |
| 48-hour chronological catch-up curveball | ch 4.2 push (queries Cassandra `author_index`, never stretches Redis timelines) and ch 6 follow-up |
| Freshness SLI from synthetic accounts per tier & silent quality degradation | ch 4.6 (`obs-fix`, symptom pairs) |
| Media upload/CDN, notifications, social graph internals, like/comment counters | dismissed aloud in ch 1 scope OUT (SD-11, SD-12, SD-14, and a counter service) |

## Budget

| Chapter | Minutes | Words | Logical slides |
|---|---|---|---|
| 1 · Prompt + context | 7–8 | ~1,100 | 17 |
| 2 · Estimates | 4–5 | ~550 | 5 |
| 3 · API + data | 4–5 | ~520 | 5 |
| 4 · Design + challenges | 30–34 | ~4,100 | 57 |
| 5 · Alternate | 2 | ~220 | 3 |
| 6 · Recap | 4–5 | ~600 | 8 |
