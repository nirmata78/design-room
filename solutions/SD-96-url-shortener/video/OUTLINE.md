# SD-96 · URL shortener — reference-solution outline (six-chapter, C4-first format)

Format: derivation-first · Target level: staff (manager layer as one recap row) · Target length: ~100 min · Words: ~12,000
Worked example: `solutions/SD-39-ride-matching/video/OUTLINE.md`. Format: `.claude/skills/reference-solution/GUIDELINES.md` (§3.3–§3.5, §4.2).

Generic content only: no company, product or vendor figures. Every number is arithmetic from the scale line and carries a label.

**What moved in the 2026-12-02 re-cut.** The old cut (19 chapters, 1:45:45) had a theory chapter, a 5.1 technology tour, a drill
interlude, a bridge and a build-cost chapter, and spent its first two challenges on code generation. Now: the code is derived in
3.1 from the create journey, and V1 makes the obvious correct choice (a random seven-character code, the primary key decides). The
counter ranges and the keyed permutation arrive in the challenge whose number forces them (a region goes dark, challenge 5). The
crux is the viral link (challenge 1), with two runner-ups deep-dived. Eight challenges became six; the build cost is one recap row.

## Thesis and hook

- **Thesis** (key-line voice): *A URL shortener is a read path with a write path attached: codes unique without a lock per create
  and not enumerable, a redirect that is one memory read, and nothing else (counting, takedowns, the edge) standing between the
  click and the answer.*
- **Hook** (one picture, `tension`): a hash, a table and a cache: everyone has drawn it. The grade is on the three places where it
  is not simple: two servers must never hand out one code; one viral link turns a read-heavy system into one hot key; and the
  things beside the redirect (click counts, phishing takedowns) fight the caches that make it fast.

## Scale line (GUIDELINES §3.1)

Volume per month: **100 M new links**, **10 B redirects** · Total over the retention period: links kept for ever, planned for **10
years = 12 B links** · Peak and its cause: **40,000 clicks/s on one code** when a link goes viral; creates peak at **400/s** (bulk
API, 10× the average) · Three regions, worldwide. The note line: *size the redirect for one key, not for the average*.

## 1 · Prompt, clarifying Q&A and C4 context

- **Before you watch** (§3.7): *Assumed*: C4, SQL primary keys and transactions, a cache-aside read, Kafka basics, a CDN.
  *Explained here*: **short codes in base 62 and the code space**, and **an HTTP redirect and who may cache it** (two primer
  slides at the end of chapter 1, plus a vocabulary table); theory chapter `theory/13-short-codes-and-redirects.md` (new).
- **What this question grades**: Requirements · Correctness (codes) · Hot path · Trade-offs (301/302) · Operations (takedown,
  probes), weak against strong.
- **Clarifying questions** (6): (1) how many links and clicks → the scale line; (2) how long a link lives → for ever, optional
  expiry → 12 B links over the plan; (3) custom aliases → yes, paying users, first come first served → a race the store must
  decide; (4) analytics → clicks per link per day per country, within minutes; "not billed today" → lossy is allowed, said aloud;
  (5) abuse → phishing dead everywhere within five minutes → every copy of an answer is a liability; (6) who calls and where →
  browsers worldwide, an API for bulk creates, three regions → regional reads.
- **FR1 Create** (idempotent; optional alias and expiry) · **FR2 Redirect** (302, or 404 / 410) · **FR3 Count** (per day and
  country, minutes late) · **FR4 Withdraw** (owner delete, trust-and-safety block).
- **NFRs** (initial targets): redirect p99 < 20 ms at the server, 99.99 %; create p99 < 200 ms, 99.9 %; takedown everywhere ≤ 5
  min; counts minutes late, a stated loss.
- **Properties**: safety `S1-one-code-one-url`, `S2-not-enumerable`, `S3-dead-in-5-min`; liveness `L1-create-never-waits`,
  `L2-redirect-in-20ms`, `L3-every-click-counted`.
- **IN / OUT**: in: create, redirect, aliases, expiry, counts, takedown, bulk API with a rate limit. Out on purpose: the malware
  classifier (a service we call), accounts and billing, QR codes, editing a link's target (said aloud: it is a takedown plus a create).
- **C4 context (L1)**: people clicking `[HTTPS]` and following the `Location` to destination sites `[HTTPS]`; owners and trust and
  safety `[HTTPS]`; the URL classifier `[HTTPS]`; the data warehouse `[Batch]` (daily click export, async).
- **Background primer** (2 figures + 1 table): `codespace` (62 characters, 62⁶ against 62⁷, how full the space gets) ·
  `redirect-wire` (GET → 302 + `Location` + `Cache-Control`; who may keep the answer: browser, edge, server) · vocabulary.
- **The core is three things**: a code generator that never collides and never counts out loud; a redirect that is one memory
  read; a side path for counting and withdrawal that never sits in front of the redirect.

## 2 · Back-of-the-envelope — the causal chain (GUIDELINES §3.3)

| Ref | Number | From | Arithmetic | Threshold (labelled) | Naive design and how it breaks | Forces | Used in |
|---|---|---|---|---|---|---|---|
| E-codes | 12 B links, 7 characters | 100 M/month, 10 years | 10⁸ × 120 = 1.2 × 10¹⁰; 62⁶ = 5.7 × 10¹⁰, 62⁷ = 3.5 × 10¹² | a random draw collides with probability = how full the space is | six characters (or a hash cut to six): 21 % full at year ten, one create in five collides | seven characters: 0.34 % full, 290× headroom | ch3, C5 |
| E-collide (contention) | 1.4 retries/s | 400 creates/s peak | 400 × 0.34 % = 1.4/s; a second retry 10⁻⁵ | one insert ~5 ms against a 200 ms p99: not crossed | check-then-insert: both see nothing, both insert; an alias owned twice | the primary key decides: `INSERT … ON CONFLICT DO NOTHING`, retry a random code, 409 an alias | ch3, C5 |
| E-reads | 4,000 redirects/s | 10 B/month | 10¹⁰ ÷ 2.6 × 10⁶ s ≈ 3,900/s; 100 : 1 against creates | one PostgreSQL primary: 10–50 k PK reads/s from memory, not from disk (illustrative) | every redirect reads the store: the 6 TB table is on disk, p99 misses 20 ms, and the store is the redirect's availability | cache-aside in V1: the store sees ~1 % misses, ~40/s | V1, C1 |
| E-memory | 6 TB; 100 GB hot | 12 B links | 1.2 × 10¹⁰ × 500 B = 6 TB (18 TB with replicas); ~200 M links clicked a month × 500 B = 100 GB | a cache node ~25–60 GB usable; a database box comfortable to ~1–2 TB | cache the whole table (6 TB of RAM) or put 6 TB on one primary | a shared cache of ~100 GB (6 shards); the store sharded by code, 16 shards | V1, ch5 |
| E-hot | 40,000/s on one key | the viral peak | one key = one cache shard: 40 % of a ~100 k ops/s shard (illustrative); a 200 ms cold moment = 8,000 identical misses | one shard; one store row | "it's cached": one copy on one node; a restart sends the spike to one row | copies on every redirect server (40 × 1,000/s from memory) and one miss per server (single flight) | C1, R1, R2 |
| E-clicks | 4,000 counts/s; 40,000 on one row | 10 B/month, the viral peak | 0.8 MB/s of events, 70 GB/day; one row: ~1 ms a commit → ≤ 1,000 updates/s | one hot row: ~1,000 serial commits/s (illustrative) | `UPDATE … clicks = clicks + 1` per click: 40× over, the redirect queues on a row lock | record after the answer: a log, then a per-minute count | C3 |
| E-budget (budget) | 8 of 20 ms | the NFR | 0.5 parse + 2 shared cache + 5 store miss + 0.5 respond = 8 ms; 12 spare | redirect p99 < 20 ms | a synchronous click write (1–900 ms), a cross-region read (70–150 ms) or a safety check per click (~50 ms) | one miss allowed; nothing synchronous after the lookup; every read regional | C1, C3, C5 |

Budget bar (`budget`): parse 0.5 · shared cache 2 · store miss 5 · respond 0.5 = 8 of 20 ms; the spare is for a GC pause and a slow
shard, never for a write. Summary table: number · arithmetic · decision.

## 3 · API contracts and the data model, derived

### 3.1 Journeys → API (one journey per core FR)

| Journey (FR) | Actor steps (what is known) | Endpoint and why | Fields, tagged | Cut aloud |
|---|---|---|---|---|
| FR1 `j-create` | owner has a long URL and maybe an alias; the service must pick a code | `POST /v1/links`, sync `201`: a create is 400/s at peak and the owner waits for the code | `Idempotency-Key` FR1 · `url` FR1 · `alias` FR1, S1 · `expiresAt` FR2 · → `code`, `shortUrl` FR1 · `409` S1 | title and tags, a code-length parameter, the owner in the body (the token says it), a QR code |
| FR2 `j-redirect` | a browser knows only the code | `GET /{code}`, sync `302`: the redirect is the product | `302` FR2, FR3 · `Location` FR2 · `404 · 410` FR4 | a body page, a click ID in the URL, a cookie |
| FR3 `j-count` | owner knows a link and a range | `GET /v1/links/{code}/stats` | range FR3 · `by=day,country` FR3 · rows FR3; C3 delta `asOf` L3 | per-click rows, referrers |
| FR4 `j-withdraw` | owner or trust and safety knows a code and a reason | `DELETE /v1/links/{code}` · `POST /v1/takedowns` | `code`, `reason` FR4; C4 delta `202` + `deadline` S3 | — |

The code itself is derived in 3.1 from FR1's journey: options A hash of the URL cut to 7 · **B random 7 characters, the primary key
decides (V1's pick)** · C one global counter · D counter ranges + a keyed permutation ("if a number forces it": challenge 5).
Closing slide: the interfaces table.

### 3.2 Entities and names

Conceptual (Chen, `erd-concept`): OWNER –CREATES 1:N– LINK –RECEIVES 1:N– CLICK; LINK –WITHDRAWN BY 1:0..1– TAKEDOWN. The protected
cardinality: a code names exactly one LINK; a long URL is an attribute, not a key (one URL, many links: why a hash of the URL fails).
Naming (one slide): `link` (truth, by code) · `link_by_owner` (the owner's list, by owner) · `daily_count` (derived) · the cached
copy (a copy with a lifetime) · `code` against an internal number.

### 3.3 Physical model, column group by column group

Stages: `3a 3b C1 C2 C3 C4 C5`

| Step | Figure | Adds | Because |
|---|---|---|---|
| 3a | `erd-3a` | `link(code PK, url)`; `owner_id, created_at`; `expires_at`; `idempotency(key PK, owner_id, code)` | FR2 reads by code; FR1's dashboard and retries; FR2's 410 |
| 3b | `erd-3b` | `link.status`; `link_by_owner`; `daily_count`; `cached_link` (Redis) | FR4; the owner's list on a store sharded by code; FR3 in V1; V1's cache |
| C1 | `erd-c1` | `local_entry` (in process, 60 s, 10 s for a not-found) | the hot key |
| C2 | `erd-c2` | `link.permanent` | 301 as an owner's opt-in |
| C3 | `erd-c3` | `click_event` (log, per second per code and country) | counting off the path |
| C4 | `erd-c4` | `takedown(code, reason, actor, at)` | the audit and the deadline |
| C5 | `erd-c5` | `range_lease(region, next_id)` (etcd) | regional creates without collisions |

SQL slide: the create as `INSERT … ON CONFLICT (code) DO NOTHING RETURNING code` with the idempotency row in the same transaction.
Lifecycle (`state-link`): Active → Expired (410) · Deleted (404) · Blocked (410 with a warning).

## 4 · The design, driven by challenges

**V1**: people clicking → **redirect service** (Go) → **shared cache** (Redis, cache-aside) → **link store** (PostgreSQL, by code);
owners → **create service** (Go) → link store. Two deployables from day one because their NFRs differ (20 ms, 99.99 % against
200 ms, 99.9 %). V1 counts with an `UPDATE` on `daily_count` after the answer (the naive count, broken by E-clicks in challenge 3).
Flow `flow-v1`: create → insert → click → lookup → miss to the store. Tech cards: link store, shared cache.

### Challenges

| # | Challenge | Kind | Case (sequence) | Break | Fix and mechanism | ERD / API delta | Version | Rejected |
|---|---|---|---|---|---|---|---|---|
| 1 | One link, 40,000 clicks a second (**crux**) | overload | `seq-c1-viral`: one shard's p99 0.8 → 9 ms, a restart sends 8,000 misses to one row | `v1-break` (cache, store) | options → R1, R2 → **in-process cache + single flight + negative entries** (`comp-redirect` whole, zoom `hot-fix`, `seq-coalesce`) | `erd-c1` | zoom only | Redis replica reads alone |
| 2 | 301 or 302? | trade-off | `seq-c2-301`: a 301 user never asks again; blocked at 15:00, still sent at 16:00 | `v1-browser` | **302 by default; the edge keeps it 60 s and can be purged; 301 opt-in** (layers table) | `erd-c2`; API delta on `GET /{code}` | V2 (edge) | a CDN without a purge API |
| 3 | Counting without slowing the redirect | overload, billed push | `seq-c3-update`: 40,000 updates/s on one row | `v2-count` | **click events after the answer → log → per-minute counts** (zoom `emit-fix`) | `erd-c3`; API delta `asOf` | V3 (events, stats) | Cassandra counters |
| 4 | Dead everywhere in five minutes | correctness, ops | `seq-c4-copies`: five layers still answer at 15:20 | `v3-copies` | **status + invalidation event + purge + bounded lifetimes** (`flow-takedown`, zoom `listen-fix`, `takedown-budget`) | `erd-c4`; API delta `202` + `deadline` | zoom only | Redis Pub/Sub |
| 5 | A region goes dark | failure | `seq-c5-region`: the code's shard primary is in the lost region | `v3-region` | **regional reads; counter ranges per region + a keyed permutation** (`seq-lease`, `feistel`, `comp-create`, zoom `code-fix`) | `erd-c5` | V4 (allocator) | one global consensus database |
| 6 | How would you know it is broken? | observability | `seq-c6-ttl0`: a TTL of 0, nobody pages until 09:00 | `v4-blind` | **SLIs on the user's path: probes create → follow → block; symptom pairs** (`seq-probe`) | — | V5 (prober) | an outside uptime checker alone |

Pushes and second fixes: C1 a region's servers restart together → warm from the last hour's top codes before readiness; the 60 s
lifetime goes into C4's budget · C2 the edge bill; edge-log counts late → cost per layer; counts from our servers · C3 clicks
become billed → event IDs, a disk buffer, de-duplication · C4 the event is lost; a 301 link → lifetimes are the backstop; a 301
cannot be recalled · C5 created in Asia, clicked in Europe 200 ms later → ask the home region (the code's region bits) once · C6 one
country's DNS sends users wrong → real-user numbers per country against the probes.

### Runner-ups (GUIDELINES §4.2) — challenge 1, after the matrix and before the mechanism

| Id | Rival | Whiteboard view | How (`how_seq`) | Breaks (`breaks_seq`) | Number | The pick keeps / adds |
|---|---|---|---|---|---|---|
| R1 | More copies in the shared cache (replica reads, `code#1…#8`) | `ru-copies` (V1, redirect and cache coloured) | `seq-ru1-how` | `seq-ru1-breaks`: 8 copies × 3 regions to find and delete; still a hop; the detector lags | E-hot | keeps: copies of a hot key; adds: the copies live in the redirect servers' memory, one per server, no hop |
| R2 | Let the edge keep it for an hour | `ru-edge` (V1 with the edge drawn in) | `seq-ru2-how` | `seq-ru2-breaks`: blocked at 15:00, answered until 16:00; clicks never reach us | E-reads | keeps: the edge, in challenge 2; adds: a 60 s lifetime and a purge |

## 5 · When you don't need all this

`alt` (ALTERNATE): one link app + one PostgreSQL with a replica, random codes, an in-process cache. Gives up: the viral peak, regional
creates, counts beyond a table. Crossover: the hot set stops fitting one box's RAM (~100 GB, E-memory) or a link can take more than a
few thousand clicks a second (E-hot). "Below about a million links a month and a thousand redirects a second, I'd ship this."

## 6 · Recap

Badges on `recap` (edge 60 s + purge · redirect in-process + single flight · cache LFU · store PK decides · create ranges +
shuffle · alloc leases · events clicks + invalidations · stats per minute · probe create→follow→block); `recap-redirect`,
`recap-create`; `erd-physical`; the stack table; the mistakes; follow-ups (editing a target, private links, QR, analytics billing,
a custom domain per customer); the close.

## C4 plan (`workspace.dsl` + `views.json`)

| View key | From | Overlays | Used on |
|---|---|---|---|
| c4-context | exported | steps | ch1 |
| containers | exported (master) | — | — |
| v1, flow-v1 | containers | hide, flow | ch4 |
| v1-break, v1-browser, v2-count, v3-copies, v3-region, v4-blind | containers | breaks | C1–C6 |
| ru-copies, ru-edge | containers | runner_up | C1 |
| v2, v3, v4, v5 | containers | new | C2, C3, C5, C6 |
| flow-takedown | containers | flow | C4 |
| comp-redirect, comp-create | exported | grouped steps | C1, C5 |
| hot-fix, emit-fix, listen-fix | comp-redirect | keep + fix | C1, C3, C4 |
| code-fix | comp-create | keep + fix | C5 |
| recap, recap-redirect, recap-create | containers, comp-* | badges | ch6 |
| alt | exported | alternate | ch5 |

## Canon check

| Point the standard treatments make | Covered where / dismissed why |
|---|---|
| Read:write ratio, capacity over the service's life | ch1 Q1–Q2; E-codes, E-reads |
| Code length from capacity over 62 characters | primer `codespace`; E-codes |
| Hash-and-truncate against counter + base 62 | 3.1 options A–D; C5 |
| 301 against 302 tied to analytics and load | C2 |
| A cache in front of the store | V1; C1 |
| Unique IDs across many servers | 3.1 (the PK decides); C5 (ranges, regional slices) |
| The custom-alias race; the constraint as authority | E-collide; 3.3 SQL |
| Analytics off the critical path | C3 |
| A Bloom filter to test whether a code exists | dismissed aloud in 3.1: the insert already answers it; a filter is a second truth to keep in sync |
| Rate limiting the create API | ch1 scope; 3.1 field audit |
| Replication and regions | C5 |
| The viral hot key | C1 (crux) |
| Takedown through every cache layer | C4 |
| Enumerable sequential codes | C5 (keyed permutation) |

## Budget (derivation-first: guidance, not caps)

| Chapter | Minutes | Words | Logical slides |
|---|---|---|---|
| 1 · Prompt + context | 12 | 1,400 | 20 |
| 2 · Estimates | 11 | 1,300 | 10 |
| 3 · API + data (3.1 · 3.2 · 3.3) | 18 | 2,200 | 24 |
| 4 · Design + challenges (incl. runner-ups) | 52 | 6,300 | 95 |
| 5 · Alternate | 2 | 200 | 4 |
| 6 · Recap | 6 | 700 | 9 |
