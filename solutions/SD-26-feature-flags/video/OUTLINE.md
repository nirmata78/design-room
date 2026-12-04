# SD-26 · Feature flags & config delivery — reference-solution outline (six-chapter, C4-first format)

Format: derivation-first (issue #18, GUIDELINES 2026-12-01) · Target level: staff (manager layer in challenge 4 and the recap) ·
Target 95–110 min (60–120 typical, hard limit 300) · ~11,500–12,500 words · 5 challenges, 2 runner-ups on the crux.
Re-cut 2026-12-02 from the 2026-11-28 six-chapter cut (in git history). The slides and narration are `src/*.py`; the C4 views are
`../workspace.dsl` + `../views.json`; the technologies `../stack.json`.

**What moved in the re-cut.** The deterministic hash (old challenge 1) is the obvious algorithm, so it is now derived in 3.1 from
`S3-sticky-variants` and V1 already has it (GUIDELINES §3: V1 makes the obvious algorithm choice). The kill switch becomes
challenge 1, the crux, with two runner-ups. Five challenges remain, one each of correctness/liveness, failure, overload, the
change-control curveball and observability.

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
- **Before you watch** (assumed: C4, SQL transactions and row locks, ETag/304, a CDN; explained here: a flag as an ordered
  ruleset, server-sent events) and the **primer** at the end of chapter 1: `ff-anatomy`, `sse-wire`, the vocabulary table
  (sources: the OpenFeature specification; the WHATWG HTML standard on server-sent events); theory chapter 12.
- **C4 context**: product services → system (SDK, in process) · engineers and PMs → system (HTTPS) · mobile apps → system
  (HTTPS) · system → push service (APNs / FCM) · system → monitoring (HTTPS).

## 2 · Back-of-the-envelope — the causal chain (GUIDELINES §3.3)

Seven major numbers, each `estimate()` with four beats and `used_in`; a contention estimate (the version counter) and the derived
kill budget.

| ref | Number | Calculation (from the scale line) | Threshold (illustrative) | Naive design breaks | Forces · used in |
|---|---|---|---|---|---|
| E-checks | 200 M checks/s | 10,000 × 20,000/s | remote call 0.5–1 ms; 20–50 k calls/s a node → 4–10 k nodes | a flag service per check: +5–10 ms, a second fleet, its outage = everyone's | in process, ~1 µs, immutable ruleset · V1, C2 |
| E-poll | 100 MB/s at 30 s; 600 MB/s at 5 s | 5,000 × 1 KB; 300 KB per service; ÷ 30 s / 5 s; real change 4 GB/day | `L1-kill-in-5s` | 30 s misses by 25 s; 5 s ships 13,000× the bytes | versioned deltas, pushed · C1, ch5 |
| E-etag | 2,000 304/s; 5–8 s; 3 GB a change | 10,000 ÷ 5 s; 5 s + jitter + retry; 10,000 × 300 KB | `L1-kill-in-5s` | kill after the slowest poll; a herd per change | poll only as fallback, version = ETag · R1, C1 |
| E-streams | 10,000 streams, 3,300 a region | one per instance; reconnect over 2 s ≈ 1,650/s | 20–50 k idle conns a process: **not crossed** | a watch each on the consensus store: 3 GB of re-lists after compaction | relay tier, resume by version · R2, C1 |
| E-versions (contention) | 0.2 % of changes wait | 0.33 changes/s × 5 ms | one row lock ≈ 200 commits/s: **not crossed** | a DB sequence: out-of-order commits and holes | a counter row per env in the transaction · ch3, C1 |
| E-phones | 50,000 fetches/s | 10 % of 30 M in 60 s; 18 KB gzip | flag service: a few k evaluations/s a node | evaluate at origin: uncachable, p99 → seconds | one cached object per app and schema · C3 |
| E-budget | 2 s of 5 s, 3 s spare | 5 − 0.5 − 1.0 − 0.5 | `L1-kill-in-5s` | a 5 s poll has no spare; 0–5 s reconnect jitter blows it | jitter ≤ 2 s, relays one at a time · C1, C5 |

Then the budget bar (`budget`) and the summary table, with the audit (24 MB/month, ~2 GB in 7 years) and the bucket size (10,000
users a bucket) as small numbers.

## 3 · API contracts and the data model, derived

### 3.1 Journeys → API (one journey per core FR; every field tagged, untagged fields cut aloud)

| FR | Journey (`seqsvg`) | Contract (`api_build`) | Fields and what needs them |
|---|---|---|---|
| FR1 | `j-eval` | `flag()` | key FR1 · user.key FR1, S3 · attributes FR1 · default S2 · → variant S1, FR1 |
| FR1 (S3) | — | options A–D, `bucketing`, the math, pseudocode | the percentage derived: `murmur3(salt + key) mod 10,000 < rollout_bp` |
| FR2 | `j-poll` | `GET /v1/rulesets` | env_version L2, sdk · flags FR1 · v, rules FR1, FR4 · rollout_bp, salt S3 |
| FR3 | `j-change` | `change-kill` | PUT, If-Match, rules FR3 · reason FR4 · 200 version FR3, FR4 · POST kill FR3, L1 · env, incident FR4 |
| FR4 | `j-explain` | `GET /v1/explain` | flag, user, at FR4, S3 · variant, rule, bucket, version, changed_by FR4 |

Cut aloud: e-mail or name, a timeout, an exposure callback, the reason on every call. Closing table: six interfaces, including
V1's `POST /v1/evaluate` for phones.

### 3.2 Entities and names

Chen (`erd-concept`): SERVICE –USES N:M– FLAG –HAS 1:N– VERSION (weak) –MADE BY 1:1– CHANGE; note: one gapless `env_version`
sequence per environment. Naming slide: flag · flag_version · change_log (truth) vs ruleset (derived); `version` (one flag's
edits) vs `env_version` (every change in an environment; delivery speaks only this).

### 3.3 Physical model, column group by column group (`erdsvg` stages `3a 3b C2 C3 C4 C5`, `since=` per column)

| Stage | Adds | Why |
|---|---|---|
| 3a | flag (key, kind, owner, default) · flag_version (key, env, version, rules, rollout_bp, salt, state) | FR1, FR3, the hash |
| 3b | change_log (env, env_version, flag_key, version, actor, reason) · env_head · ruleset (memory) | FR2, FR4, E-versions |
| C2 | snapshot (blob store) · ruleset.loaded_from | static stability |
| C3 | client_ruleset (CDN) · flag.client_safe | phones |
| C4 | flag.risk · change_log.approved_by · rollout (step, region, verdict) | guarded rollout |
| C5 | flag.expires_at | flag debt |

Then the change as SQL (the counter row) and the lifecycle (`state-flag`: off → rolling out → fully on → archived; killed).

## 4 · The design, driven by challenges

**V1** (`v1`): product services → SDK (in process, stable hash) → polls the flag service every 30 s → flag store; engineers →
flag service; mobile apps → flag service ("evaluate for me"). Flow `flow-v1`. Tech cards: SDK, flag store.

### Challenges

| # | Challenge | Trace (sequence) | Break | Mechanism | Fix (view) | ERD Δ · API Δ | Version | Push → second fix |
|:-:|---|---|---|---|---|---|---|---|
| 1 | Turn it off, now (crux) | `seq-c1-kill` | `v1-break` | M1 versioned delta stream; options A–F; R1, R2 | `v2`, `flow-v2`, `comp-sdk` whole, `stream-fix`, `seq-kill`; tech relay | — · new contract `GET /v1/stream` | **V2** | relay deploy: jitter ≤ 2 s, `seq-resume`; ≤ 50 behind a batch, more a snapshot |
| 2 | The flag system is down, and you deploy | `seq-c2-deploy` | `down-break` | M2 static stability | `v3`, `boot-fix`, `seq-boot`; tech snapshot store | `erd-c2` · new contract `GET snapshot` | **V3** | new region, no disk → replicas, defaults = old behaviour, max age |
| 3 | A hundred million phones | `seq-c3-campaign` | `mob-break` | M3 client rulesets on the device | `v4`, fix strips, `seq-mobile`; tech edge cache | `erd-c3` · new contract `GET client ruleset` | **V4** | a two-year-old app → schema versions; SLO per client class |
| 4 | The change was the outage (curveball, EM bar) | `seq-c4-change` | `roll-break` | M4 guarded, staged rollout | `v5`, `comp-admin` whole, `guard-fix`, pseudocode | `erd-c4` · PUT → `202` + plan (delta) | **V5** | 3 a.m. → `kill-fix`: kills pre-approved, break-glass, audited |
| 5 | Stale for forty minutes, and green | `seq-c5-stale` | `stale-break` | measure at the receiver | `obs-fix`, signals, symptom pairs | `erd-c5` · — | zoom | 5,000 flags nobody deletes → expiry at birth, evidence, game-day kills |

### Runner-ups (GUIDELINES §4.2) — Challenge 1, after the matrix and before the mechanism

| id | Name | View (on the V1 whiteboard) | How (`how_seq`) | Breaks (`breaks_seq`) · number | Pick keeps · adds |
|---|---|---|---|---|---|
| R1 | Poll every 5 s with an ETag | `ru-etag`: V1 unchanged, SDK and flag service coloured | `seq-ru1-how` | `seq-ru1-breaks`: kill at 8.1 s; 3 GB herd · `E-etag` | keeps the poll as fallback, version = ETag · adds push |
| R2 | A watch per instance on a consensus store | `ru-watch`: `board` view (master + `kv` watch store in a free cell); the poll arrow erased | `seq-ru2-how` | `seq-ru2-breaks`: compaction → 3,300 re-lists, the leader slows locks · `E-streams` | keeps ordered revisions, watch-from-revision, re-list · adds relays and blob-store snapshots |

Options matrix (challenge 1): A poll 30 s (V1) · B full poll 5 s · C ETag poll (R1) · D a broker consumer per instance · E a
consensus-store watch (R2) · F relays streaming versioned deltas ("to be earned").

## 5 · When you don't need all this

Flags as YAML in a repo, CI publishes a signed ruleset to a bucket, the SDK polls every 30 s with a disk copy (`alt`,
ALTERNATE on the repo). Gives up: a kill in a pipeline run + 30 s, no staged rollout or guard, nothing for phones, PMs need
pull requests. **Crossover** (estimate 2): polling 300 KB every 30 s is 10 MB/s at 1,000 instances; below about 1,000
instances, a few dozen changes a week, no phones and a one-minute kill, ship it.

## 6 · Recap

`recap` badges; the whole physical model once (`erd-physical`); `recap-sdk`, `recap-admin`; the stack table from
`stack.json`; six mistakes; six follow-ups (typed config · experiments · the flag system's own flags · tenants · build or buy ·
week one).

## C4 plan (`workspace.dsl` + `views.json`)

| View key | From | Overlays | Used on |
|---|---|---|---|
| c4-context | exported (cross grid) | steps | ch1 |
| containers | exported (master, grid 3 × 5) | — | Markdown only |
| board | exported (master + `kv` in the free cell between snap and admin) | — | base of `ru-watch` |
| v1 · flow-v1 · v1-break | containers | hide relay, snap, cdn, push, mon | ch4, 4.1 |
| ru-etag | containers | V1's hide · runner_up sdk, admin | 4.1, R1 |
| ru-watch | board | V1's hide + `sdk->admin` · runner_up sdk, kv | 4.1, R2 |
| v2 · flow-v2 · down-break | containers | hide snap, cdn, push, mon, `sdk->admin` · new relay | 4.1, 4.2 |
| v3 · mob-break | containers | hide cdn, push, mon · new snap | 4.2, 4.3 |
| v4 · roll-break | containers | hide mon, `mob->admin` · new cdn, push | 4.3, 4.4 |
| v5 · stale-break · recap | containers | new mon · breaks relay · badges | 4.4, 4.5, ch6 |
| comp-sdk | exported (grid 3 × 5, 5 steps) | — | 4.1, shown whole before the first zoom |
| stream-fix · boot-fix · obs-fix · recap-sdk | comp-sdk | keep + fix · badges | 4.1, 4.2, 4.5, ch6 |
| comp-admin · guard-fix · kill-fix · recap-admin | exported (grid 3 × 5, 4 steps) | keep + fix · badges | 4.4, ch6 |
| alt | exported | alternate repo | ch5 |

## Canon check

| Canonical point | Covered at, or dismissed because |
|---|---|
| Local in-process evaluation, never a call per check | clarifying Q1, estimate 1, V1, recap |
| Streaming push with polling fallback; a propagation SLO | challenge 1 (runner-ups: ETag poll, consensus-store watch); SLO per client class in challenge 3 |
| The client must always start: defaults and last-known-good | challenge 2 |
| Percentage rollouts by deterministic hash | chapter 3.1 (derived from the sticky property), V1 |
| Kill switches distinct from rollout flags, with a faster path | challenge 1 trace and seq; challenge 4 push (pre-approved) |
| Audit trail and approval | chapter 3 (change log, the SQL transaction), challenge 4 |
| Flag lifecycle and debt | chapter 3 state machine; challenge 5 push and `expires_at` |
| Canary the ruleset itself | challenge 4 (ramp, region first, guard) |
| Mobile: no PII on devices, cacheable delivery | challenge 3 (`client_safe`) |
| Old clients and new rule types | challenge 3 push (schema versions) |
| The flag system's own dependencies | recap follow-up |
| Experiment statistics | dismissed aloud in scope; recap follow-up |
| Secrets in the config path | dismissed: a different system with different access control |

## Budget (derivation-first: guidance, not caps)

| Chapter | Minutes | Words (measured) | Logical slides |
|---|---|---|---|
| 1 · Prompt + context (Before you watch, primer) | ~12 | 1,446 | 20 |
| 2 · Estimates (seven causal chains) | ~12 | 1,390 | 10 |
| 3 · API + data (3.1 · 3.2 · 3.3) | ~18 | 2,194 | 24 |
| 4 · Design + 5 challenges | ~52 | 6,208 | 90 |
| 5 · Alternate | ~2 | 192 | 4 |
| 6 · Recap | ~6 | 727 | 9 |
| **Total** | **≈ 102 (estimate; pending render)** | **12,157** | **157** |
