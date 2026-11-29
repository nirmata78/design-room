# SD-26 · Feature flags & config delivery — reference-solution outline (six-chapter, C4-first format)

Target level: staff (manager layer in challenge 5 and the recap) · Target length: 50–60 min · Word budget: 6,800–7,400 · 6 challenges.
New on 2026-11-28 (no older solution existed). The slides and narration are `src/*.py`; the C4 views are `../workspace.dsl` +
`../views.json`; the technologies `../stack.json`.

## Thesis and hook

- **Thesis** (key line): *A flag system is a production-change system whose failure mode is a company-wide outage. Evaluate
  in process, deliver on a path that cannot break the caller, and treat every change like a deploy, with a kill switch
  faster than all of it.*
- **Hook** (figure `tension`): three requirements that pull against each other — fast (a ruleset in memory, ~1 µs) ·
  unbreakable (an outage never stops a service starting) · urgent (a kill on servers in ≤ 5 s). Caches give the first two;
  the third must beat every cache.

## Scale line (GUIDELINES §3.1)

Volume per month: **5,000 flags, 12,000 changes a month** (400 a day) · Fleet: **10,000 service instances in 3 regions;
100 M mobile installs, 30 M daily active** · Retention: changes and approvals **7 years**, ruleset versions 90 days · Peak and
its cause: **200 M flag checks a second** in process at the daily peak; **50,000 phone fetches a second** when a marketing
push lands (10 % of 30 M opening in one minute).

## 1 · Prompt, clarifying Q&A and C4 context

- **Graded**: structure (local evaluation) · availability (starts with the flag system down) · correctness (sticky
  variants) · delivery (push, versioned, a stated kill worst case) · operations (audit, staged rollouts, flag debt).
- **Clarifying** (5): network call per check (no) · propagation (servers < 10 s, phones minutes) · targeting (attributes,
  segments, percentages) · who changes (engineers and PMs, hundreds a day) · flags and typed config (both).
- **FR1** evaluate · **FR2** deliver · **FR3** change (edit, approve, ramp, schedule, kill) · **FR4** audit and explain.
- **NFRs** (initial targets): ~1 µs per check with no network · kill on 99 % of servers ≤ 5 s · any change ≤ 10 s on
  servers, ≤ 5 min on phones in use · 0 starts blocked · every change audited, risky ones approved.
- **Properties**: `S1-evaluate-locally` · `S2-always-starts` · `S3-sticky-variants` · `L1-kill-in-5s` · `L2-converge-in-10s`.
- **IN**: SDKs, delivery to servers and phones, the change workflow, audit and observability. **OUT**: experiment
  statistics (said aloud), secrets, code deploys, the analytics pipeline.
- **C4 context**: product services → system (SDK, in process) · engineers and PMs → system (HTTPS) · mobile apps → system
  (HTTPS) · system → push service (APNs / FCM) · system → monitoring (HTTPS).

## 2 · Back-of-the-envelope

| Number | From | Arithmetic | Label | Constraint it forces |
|---|---|---|---|---|
| Checks | peak | 10,000 × 20,000/s = 200 M/s; ~10 per request | illustrative | no call per check: in process |
| Per instance | peak | 20,000/s × ~1 µs = 2 % of a core | illustrative | immutable, lock-free ruleset |
| Ruleset | flags | 5,000 × 1 KB = 5 MB; ~300 per service ≈ 300 KB | illustrative | ship per service |
| Full poll 30 s / 5 s | instances | 10,000 × 300 KB ÷ 30 s = 100 MB/s (30 s worst); ÷ 5 s = 600 MB/s = 4.8 Gbps = 51.8 TB/day | arithmetic | feasible, but ships unchanged bytes |
| ETag poll 5 s | instances, changes | 2,000 req/s of 304; worst case 5–8 s; a widely used change: up to 3 GB of misses in one window | illustrative | misses the kill budget; a herd per change |
| A delta | changes | 1 KB × 10,000 = 10 MB a change; × 400 = 4 GB a day | illustrative | versioned deltas, pushed |
| Streams | instances | 10,000 ÷ 3 ≈ 3,300 a region | arithmetic | a relay tier holds them |
| Phones | daily active | 30 M × 10 ÷ 86,400 ≈ 3,500/s; campaign 3 M in 60 s = 50,000/s | illustrative | one cacheable object per app and version |
| Client ruleset | flags | ~200 flags ≈ 100 KB, 18 KB compressed | illustrative | 304s from the edge |
| Audit | changes | 12,000 × 2 KB = 24 MB a month; ~2 GB in 7 years | arithmetic | relational, same transaction |
| Buckets | installs | 100 M ÷ 10,000 = 10,000 users a bucket | arithmetic | 0.01 % steps |

Budget bar (`budget`): commit + notify 0.5 s + relay fan-out 1.0 s + apply 0.5 s = 2 s of a 5 s kill budget; a 30 s poll is 6× over.

## 3 · API contracts and the data model

`flag(key, user, default)` (FR1) · SSE `GET /v1/stream`, `Last-Event-ID` = environment version (FR2) · `PUT
/v1/flags/{key}/envs/{env}` with `If-Match` → `202` proposal (FR3) · `POST /v1/flags/{key}/kill` → `200`, live (FR3) ·
`GET /v1/snapshots/{env}/{service}/latest` (FR2) · `GET /v1/explain` (FR4). Tables (`erd-physical`): flag · flag_version ·
change (feed and audit) · snapshot (blob) · ruleset (SDK memory) · client ruleset (CDN). Lifecycle (`state-flag`): proposed →
rolling out → fully on → cleanup due → archived; rolling out or fully on → reverted.

## 4 · The design, driven by challenges

**V1** (`v1`): product services → SDK (in process) → polls the flag service every 30 s → flag store; engineers → flag
service; mobile apps → flag service ("evaluate for me"). Flow `flow-v1`. Tech cards: SDK, flag store.

| # | Challenge | Break | Mechanism | Fix (view) | Rejected | Version | Push → second fix |
|:-:|---|---|---|---|---|---|---|
| 1 | New checkout, refresh, old checkout | `comp-sdk` whole, `sticky-break` | M1 deterministic bucketing; options (4); `bucketing` | `sticky-fix`, pseudocode | random per check | zoom | roll back 20→10 %, logged out then in → which users leave; the bucketing key |
| 2 | Turn it off, now (crux) | `v1-break` | M2 versioned delta stream; options (5); `seq-kill` | `v2`, `flow-v2`, `stream-fix`; tech: relay | poll every 5 s | **V2** | relay deploy drops 3,300 streams; a missed event → jitter, `Last-Event-ID`; ≤ 50 behind a latest-per-flag batch, further a snapshot (`seq-resume`); skip events keep per-service streams contiguous |
| 3 | The flag system is down, and you deploy | `down-break` | M3 static stability; `seq-boot` | `v3`, `boot-fix`; tech: snapshot store | block start-up | **V3** | new region, no disk, its blob store down; a kill during the outage → replicas, defaults = old behaviour, max age |
| 4 | A hundred million phones | `mob-break` | M4 client rulesets on the device; `seq-mobile` | `v4`, fix strips; tech: edge cache | server ruleset to phones | **V4** | a two-year-old app version and a new operator → schema versions; SLO per client class |
| 5 | The change was the outage (curveball, EM bar) | `roll-break` | M5 guarded, staged rollout | `v5`, `comp-admin` whole, `guard-fix`, pseudocode | approval on every change | **V5** | 3 a.m., an approver asleep → `kill-fix`: kills pre-approved, break-glass, audited |
| 6 | Stale for forty minutes, and green | `stale-break` | measure at the receiver | `obs-fix`, signals, symptom pairs | sender-only health | zoom | 5,000 flags nobody deletes → expiry at birth, evidence from counters, game-day kills |

## 5 · When you don't need all this

Flags as YAML in a repo, CI publishes a signed ruleset to a bucket, the SDK polls every 30 s with a disk copy (`alt`,
ALTERNATE on the repo). Gives up: a kill in a pipeline run + 30 s, no staged rollout or guard, nothing for phones, PMs need
pull requests. **Crossover**: polling 300 KB every 30 s is 10 MB/s at 1,000 instances; below about 1,000 instances, a few
dozen changes a week, no phones and a one-minute kill, ship it.

## 6 · Recap

`recap` badges: sdk `local eval · stable hash` · relay `versioned deltas` · fdb `versions · audit` · snap `signed snapshots` ·
admin `guarded rollout` · cdn `client rulesets` · mon `SLOs per variant`. Stack table from `stack.json`; six mistakes; six
follow-ups (typed config · experiments · the flag system's own flags · tenants · build or buy · week one).

## C4 plan (`workspace.dsl` + `views.json`)

| View key | From | Overlays | Used on |
|---|---|---|---|
| c4-context | exported (cross grid) | steps | ch1 |
| containers | exported (master, grid 3 × 5) | — | Markdown only |
| v1 · flow-v1 · v1-break | containers | hide relay, snap, cdn, push, mon | ch4, 4.2 |
| v2 · flow-v2 · down-break | containers | hide snap, cdn, push, mon, `sdk->admin` · new relay | 4.2, 4.3 |
| v3 · mob-break | containers | hide cdn, push, mon · new snap | 4.3, 4.4 |
| v4 · roll-break | containers | hide mon, `mob->admin` · new cdn, push | 4.4, 4.5 |
| v5 · stale-break · recap | containers | new mon · breaks relay · badges | 4.5, 4.6, ch6 |
| comp-sdk | exported (grid 3 × 5, 5 steps) | — | 4.1, shown whole before the first zoom |
| sticky-break · sticky-fix · stream-fix · boot-fix · obs-fix | comp-sdk | keep + breaks / fix | 4.1, 4.2, 4.3, 4.6 |
| comp-admin | exported (grid 3 × 5, 4 steps) | — | 4.5 |
| guard-fix · kill-fix | comp-admin | keep + fix | 4.5 |
| alt | exported | alternate repo | ch5 |

## Canon check

| Canonical point | Covered at, or dismissed because |
|---|---|
| Local in-process evaluation, never a call per check | clarifying Q1, chapter 2, V1, recap |
| Streaming push with polling fallback; a propagation SLO | challenge 2; SLO per client class in challenge 4 |
| The client must always start: defaults and last-known-good | challenge 3 |
| Percentage rollouts by deterministic hash | challenge 1 |
| Kill switches distinct from rollout flags, with a faster path | challenge 2 trace and seq; challenge 5 push (pre-approved) |
| Audit trail and approval | chapter 3 (change log, the SQL transaction), challenge 5 |
| Flag lifecycle and debt | chapter 3 state machine; challenge 6 push |
| Canary the ruleset itself | challenge 5 (ramp, region first, guard) |
| Mobile: no PII on devices, cacheable delivery | challenge 4 |
| Old clients and new rule types | challenge 4 push (schema versions) |
| The flag system's own dependencies | recap follow-up |
| Experiment statistics | dismissed aloud in scope; recap follow-up |
| Secrets in the config path | dismissed: a different system with different access control |

## Budget

| Chapter | Minutes | Words | Logical slides |
|---|---|---|---|
| 1 · Prompt + context | 7–8 | ~910 | 16 |
| 2 · Estimates | 3–4 | ~410 | 5 |
| 3 · API + data | 3–4 | ~430 | 5 |
| 4 · Design + challenges | 38–40 | ~4,900 | ~85 |
| 5 · Alternate | 1–2 | ~190 | 3 |
| 6 · Recap | 4 | ~490 | 7 |
