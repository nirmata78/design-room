# SD-77 · Card authorisation & issuer processing — reference-solution outline (six-chapter, C4-first format)

Format: derivation-first (GUIDELINES 2026-12-01) · Target level: staff (manager layer as challenge pushes and one follow-up) ·
Target 85–105 min (60–120 typical, hard limit 300) · ~10,000–12,000 words · 6 challenges, 2 runner-ups on the crux. The slides
and narration are `src/*.py`; the C4 views are `../workspace.dsl` + `../views.json`; the technologies `../stack.json`. Every
number is illustrative. Generic content only: no issuer, processor or network is named; card networks and ISO 8583 appear only
as public standards. Not legal, compliance or scheme-rule advice. Re-cut of the 2026-11-20 ten-chapter version (git keeps it).

## Thesis and hook

- **Thesis** (key line): *Card authorisation is a promise made inside someone else's deadline. Answer in milliseconds with a hold,
  not a debit; make every network message take effect once, in any order; spend the deadline on the signals that matter, with a
  written answer for when one is late; and let the ledger absorb the decisions we did not make.*
- **Hook** (figure `hook`): one $60 dinner: approved in 90 ms at 20:14, the tip arrives as $72 three days later, and if we had
  been down, the network would have answered for us.

## Scale line (GUIDELINES §3.1)

Volume: **8 M debit cards** on **6 M accounts**, **20 M authorisation messages a day** (600 M a month), average ticket **$45** ·
Retention: holds live **7–30 days**; every decision kept **7 years** · Peak: **1,500/s** in the evening, **4,000/s** on the
busiest shopping day; one fleet account with **2,000 cards** buys fuel at 07:00.

## 1 · Prompt, clarifying Q&A and C4 context

- **Before you watch** (GUIDELINES §3.7): assumed: C4, SQL transactions and unique constraints, a partitioned log (Kafka), an
  in-memory key-value store, envelope arithmetic · explained here: the card authorisation lifecycle (authorisation, hold,
  clearing, settlement, stand-in), three primer slides at the end of chapter 1; deeper in
  `theory/17-card-authorisation-lifecycle.md`.
- **What this question grades** (weak · strong): Requirements: "approve if the balance is enough" · the deadline and who sets it,
  the message types, clearing. Correctness: debit at authorisation · holds, available = posted − holds, one effect per network
  reference in any order. Trade-offs: "call the fraud service" · a budget per step and a fail table with an exposure cap.
  Depth: "add a cache" · stand-in advices that overdraw by construction; inline burst counters. Operations: CPU and errors ·
  approval rate by merchant type, stand-in count, a runbook for "declines doubled".
- **Clarifying questions** (6): scale (8 M cards; 1,500/s evening, 4,000/s busiest day) · deadline (the network times out after
  ~2 s and stands in; our own target is ours: p99 300 ms) · messages (authorisation, incremental, reversal, advice; clearing by
  daily file) · fraud (8 basis points of volume; labels arrive 30–90 days later; analysts change rules several times a day) ·
  money (posted balance in our core ledger; clearing can differ; some holds never clear) · card data (the processor's vault
  holds full numbers; we receive a token: keep it that way).
- **FR1** Authorise (and incremental authorise) inside the deadline; an approval places a hold · **FR2** Reverse and advise:
  reversals release holds, stand-in advices are recorded · **FR3** Clear: match each clearing record to its hold, post the real
  amount, expire holds that never clear · **FR4** Change rules: analysts publish fraud rules as versioned data, without a deploy.
- **NFRs** (initial targets): p99 ≤ 300 ms at our edge · 99.99 % available (every minute down is stand-in for every card) ·
  one effect per network message · decisions reproducible for 7 years · clearing posted by 09:00 · a rule live in 5 minutes.
- **Properties**: safety `S1-our-approvals-stay-funded`, `S2-one-effect-per-message`, `S3-every-decision-replayable`; liveness
  `L1-answer-inside-deadline`, `L2-every-hold-ends`.
- **IN**: the decision, holds, reversals and advices, rules and model scoring, online features, the fail policy, clearing match
  and posting, decision events. **OUT**: card issuing and manufacturing, the network and the processor, disputes and
  chargebacks, statements, model training, credit products, the 3-D Secure challenge (its result arrives as an input).
- **C4 context (L1)**: card network → issuer authorisation `[ISO 8583]` (requests, reversals, advices; synchronous); the
  network's clearing files `[SFTP]` (batch); analysts → platform `[HTTPS]`; platform → core ledger `[gRPC]`.
- **Background primer** (3 slides): the parties and the two passes (authorisation now, clearing later) · the timeline of one
  purchase (hold → incremental → clearing → settlement; stand-in when we are late) · vocabulary table (authorisation, hold,
  incremental, reversal, advice, clearing record, settlement, network reference, merchant category code) with where each is
  used. Sources: ISO 8583; the card networks' public issuer documentation.
- **The core is three things**: a decision path that always answers in time, a hold ledger where each network message takes
  effect once, and a clearing path that turns promises into posted money and absorbs what we did not decide.

## 2 · Back-of-the-envelope — the causal chain (GUIDELINES §3.3)

| Ref | Number | From (scale line) | Arithmetic | Threshold (labelled) | Naive design and how it breaks | Forces | Used in |
|---|---|---|---|---|---|---|---|
| E-reads | 12,000 state reads/s | peak | 4,000/s × 3 reads (account, card, holds) | core ledger: ~2,000 reads/s, p99 ~1.5 s during its 01:00–03:00 posting batch (illustrative) | read the core ledger per authorisation: night-time stand-in | our own auth store beside the decision | V1, R1 |
| E-holds | 36 M holds, 7 GB; 8,000 writes/s | volume, retention | 12 M approvals/day × ~3 days open × 200 B; 4,000/s × (hold + message) | one PostgreSQL primary: ~10–50 k small durable writes/s, RAM in the hundreds of GB (illustrative) | not crossed: size fits one box | partition by account for blast radius and failover, not capacity | V1, C1 |
| E-race | ~22,000 duplicates a day; 16 % overlap on a fleet account | volume, peak | 20 M × 0.1 % retries + 2,000 early reversals; 2,000 cards ÷ 600 s = 3.3/s × 50 ms | `S1`, `S2` allow 0 | read-then-write and "each message is new": double holds, overdrawn fleet | one conditional write keyed by the network reference | C1 |
| E-budget | 300 ms, spent | NFR | 5 parse + 10 state + 3 counters + 10 rules + ≤ 60 model + 10 reserve + 5 reply ≈ 100; spare 200 | the network's ~2 s, and our 300 ms | wait for every dependency: one slow tail = stand-in | the model is the only step allowed to be slow, and it has a cut-off | C3, R1, R2 |
| E-degrade | $13 k a minute | peak, ticket | 1,500/s × 60 s = 90,000 unscored × $45 × 32 bps | an hourly exposure cap signed by risk and finance, $250 k (initial target) | "fail open" as a slogan: $780 k an hour | a fail table by amount × merchant risk, with a cap | C3 |
| E-standin | 360,000 decisions we did not make | peak, deadline | 20 min × 60 × 300/s at 02:00 | `S1` concerns our approvals only | refuse advices that overdraw: books disagree with the network | record every advice, over-limit as a state | C5, R2 |
| E-clear | 10 M records, 5 GB, ~100,000 fuzzy | volume | 10 M × 500 B; 1 % without a usable reference | posting by 09:00: a 3-hour window | match on amount and time: wrong holds released | exact by reference, then a bounded fuzzy pass, unmatched both ways queued | C2, C5 |

Budget bar (`budget.svg`): 5 parse · 10 state · 3 counters · 10 rules · 60 model cut-off · 10 reserve · 5 reply · 197 spare =
300 ms. Summary table adds the decision archive (20 M × 2 KB = 40 GB/day, 100 TB over 7 years) and fraud losses (20 M × $45 ×
8 bps ≈ $720 k a day), which give chapter 5's crossover.

## 3 · API contracts and the data model, derived (GUIDELINES §3.4, §3.5)

### 3.1 Journeys → API

| Journey (FR) | Actor steps (what is known at each) | Endpoint and why | Fields, each with its tag | Cut aloud |
|---|---|---|---|---|
| FR1 authorise | the processor knows the token, amount, merchant, the network's reference | `Authorise` over the processor link, synchronous: the 2 s deadline | network_ref S2 · token FR1 · amount, currency S1 · mcc, merchant FR1 · entry_mode FR1 · original_ref (incremental) FR1 → decision, reason_code FR1 · auth_code matcher | full card number, cardholder name, balance |
| FR2 reverse, advise | the network knows the original reference and who decided | `Reversal`, `Advice`, acknowledged | network_ref, original_ref S2 · amount FR2 · decided_by FR2 → ack | a decline of an advice |
| FR3 clear | the file has a record ID, the reference, the final amount | `ClearingFile` (batch) → `Post` to the core ledger | record_id S2 · network_ref, auth_code matcher · amount FR3 → posting_id = record_id ledger | the original auth amount |
| FR4 rules | an analyst knows the change and its parent | `POST /v1/rulesets`, `…:promote` | rules FR4 · parent S3 → version S3 | a code deploy |

| Field | Needed by | Introduced in |
|---|---|---|
| `network_ref` as the message key, stored answer on retry | S2 | challenge 1, NEW |
| `incremental` total, `cleared_amount` | FR3, L2 | challenge 2, NEW |
| `deadline_ms` on the score call, `degraded` on the decision | L1 | challenge 3, NEW |
| `features` logged with the decision | S3 | challenge 4, NEW |
| `file_id` + checksum | S2 | challenge 5, NEW |
| `mode`, `slice`, `expires_at` on a rule set | FR4 | challenge 6, NEW |

### 3.2 Entities and names

Conceptual (Chen): ACCOUNT has CARD; ACCOUNT carries HOLD; MESSAGE creates or changes HOLD; DECISION answers MESSAGE;
RULE SET judges DECISION; CLEARING RECORD settles HOLD. Protected cardinality: one network reference → at most one effect.
Naming and boundaries: hold vs posting (a promise in our store vs money in the ledger) · message vs hold (what the network said vs
what it did to money) · decision vs rule set (one answer vs the logic version that produced it).

### 3.3 Physical model, column group by column group

Stages (`ERD(stages=…)`): `3a 3b C1 C2 C3 C4 C5 C6`.

| Step | Adds | Because |
|---|---|---|
| 3a | account: account_id, posted_balance, holds_total · hold: hold_id, account_id, amount, state | FR1: available = posted − holds |
| 3b | card: token, account_id, status · hold.network_ref, auth_code, mcc · decision: decision_id, network_ref, result, ruleset_version · ruleset: version, parent, rules | FR1, FR4, S3 |
| C1 | message: network_ref, type, result · account.version | one effect per message, conditional write |
| C2 | hold.expires_at, cleared_amount · clearing_record | tip, expiry, matching |
| C3 | decision.degraded · exposure: cell, hour, amount | fail table and cap |
| C4 | counter (in memory): card, minute, count · decision.features | burst counters, replay |
| C5 | account.state · message.decided_by · clearing_file: file_id, checksum | advices, late duplicated files |
| C6 | ruleset.mode, slice, expires_at | staged rollout |

Lifecycle (state machine), FRs only: Approved (held) → Cleared; Approved → Reversed; Approved → Expired. Incremental is a
self-loop. Over-limit arrives in challenge 5.

## 4 · The design, driven by challenges

**V1**: network → Auth service → Auth store; Auth service → Model scorer and Rule service; analysts → Rule service; Clearing &
posting → network files, Auth store, Core ledger. Already correct on one key: a hold, not a debit (the primer's lesson). Flow
`flow-v1`. Tech cards: `auth`, `store`.

### Challenges

#### Challenge 1 · Two swipes, a retry and a reversal that came first   (crux, race)
Case `seq-c1-race` · break `v1-break` · options (debit the core ledger; read-then-write in our store; a lock per account in Redis
= R1; one writer per account on a Kafka partition = R2; one conditional transaction keyed by the reference) · runner-ups R1, R2 ·
mechanism: the reserve is one conditional write in the account's partition: message key, check, hold, version (S1, S2) ·
`comp-auth` whole, `res-fix`, pseudocode, `seq-reserve`, `seq-early-rev` · ERD C1 · API C1 · push: the partition fails over
mid-write; a retry a day later → synchronous standby, message records kept past the retry window, clearing as the backstop.

#### Challenge 2 · The tip
Case `seq-c2-tip` · `comp-match` whole, break `match-break` · mechanism: holds with a lifetime, the real amount posted at
clearing, exact then fuzzy matching (L2, S2) · `seq-clearing`, `match-fix`, lifecycle `state-hold` · ERD C2 · API C2 · tech
`match` · push: a clearing with no hold, or after expiry → post anyway, the file is the money; review queue.

#### Challenge 3 · The model is at 1.8 s tonight
Case `seq-c3-slow` · break `model-break` · mechanism: budget per step, a cut-off, a fail table with exposure caps (L1) · fix
`model-fix`, the fail table · ERD C3 · API C3 · tech `model` · push: the cap runs out, and who signed it → cells tighten, risk
sets limits, finance signs the cap.

#### Challenge 4 · Four swipes in nine seconds
Case `seq-c4-burst` · break `v2-break` (a stream counter, drawn) · mechanism: two-speed features: inline counters, pattern
aggregates from the stream; values logged with the decision (decision quality, S3) · `v2` (V2: feature store, decision log,
stream jobs), `feat-fix`, code · ERD C4 · API C4 · tech `feat`, `log` · push: the counter store is down → a fail-table row,
rebuilt from the log.

#### Challenge 5 · Down for twenty minutes
Case `seq-c5-standin` · break `advice-break` · mechanism: record what the network decided: advices are facts; over-limit is a
state; idempotent files; expiry waits for the day's file (S2, L2) · `advice-fix`, lifecycle with over-limit · ERD C5 · API C5 ·
push: the file arrives six hours late with 3 % duplicates; reconcile store against ledger.

#### Challenge 6 · Declines doubled in ten minutes
Case `seq-c6-typo` · `v3` (V3: decision SLIs in the stream jobs, alarm to the rule service) · SLIs on decisions; symptom pairs;
rules as versioned data with backtest → shadow → slice → enforce, rollback by re-pointing · ERD C6 · API C6 · tech `rules` ·
push: shadow cannot measure false positives → backtests, "it was me" replies, expiry.

### Runner-ups (GUIDELINES §4.2)

| Id | Challenge | Rival | Whiteboard view | How it works | Where it breaks | Number | The pick keeps / adds |
|---|---|---|---|---|---|---|---|
| R1 | 1 | A lock per account in Redis, then read and write | `ru-lock` (board with Account locks) | `seq-ru1-how` | `seq-ru1-breaks` | E-budget | keeps one owner per account; adds the check inside the write, no lease |
| R2 | 1 | One writer per account: a Kafka partition, a consumer that serialises | `ru-log` | `seq-ru2-how` | `seq-ru2-breaks` | E-standin | keeps serial order per account; adds an answer inside the request |

## 5 · When you don't need all this

Processor-hosted authorisation (`alt`, ALTERNATE): we upload limits and rules; the processor decides; a posting job applies
clearing to the core ledger · gives up our own model, inline features, a fail table we own, rules in minutes · crossover: when
one basis point of fraud is worth more than a team: 1 bp of $45 × 20 M a day ≈ $90 k a day; at ~2 M authorisations a day
(~150/s at peak) 1 bp ≈ $270 k a month, about a team of six.

## 6 · Recap

`recap`, `recap-auth`, `recap-match`, `erd-physical`, stack table, six mistakes, five follow-ups (credit cards and a credit line;
network tokens and wallets; a second processor; disputes and chargebacks; running it as teams), the close.

## C4 plan (`workspace.dsl` + `views.json`)

| View key | From | Overlays | Used on |
|---|---|---|---|
| c4-context | exported | steps | ch1 |
| containers | exported (master) | — | — |
| v1, flow-v1, v1-break, v2-break, v2, v3 | containers | hide / new / flow / breaks / fix | ch4 |
| ru-lock | board (master with Account locks in the feature store's cell) | runner_up | ch4.1 |
| ru-log | containers | runner_up | ch4.1 |
| comp-auth, comp-match | exported | grouped steps | ch4.1, ch4.2 |
| res-fix, model-*, feat-fix, advice-* | comp-auth | keep + breaks / fix | zooms |
| match-* | comp-match | keep + breaks / fix | zooms |
| recap, recap-auth, recap-match | master / components | badges | ch6 |
| alt | exported | alternate | ch5 |

## Canon check

| Point the standard treatments make | Covered where / dismissed why |
|---|---|
| Authorisation vs clearing and settlement; holds | primer, V1, challenge 2 |
| Available balance = posted − holds | 3.3, challenge 2 |
| Network deadline, stand-in, advices | Q&A, E-standin, challenge 5 |
| Idempotency on network identifiers; out-of-order reversals | E-race, challenge 1 |
| Per-cardholder serialisation | challenge 1, runner-ups |
| Fraud scoring inside a budget; fail open or closed per risk class | E-budget, E-degrade, challenge 3 |
| Velocity features: inline bursts, stream aggregates | challenge 4 |
| Rules as versioned data; backtest → shadow → slice → enforce | challenge 6 |
| Shadow mode cannot measure false positives | challenge 6 push |
| Clearing match with fuzzy fallback; unmatched both ways | challenge 2 |
| Curveball: clearing file late and duplicated | challenge 5 push |
| A hold never cleared after 30 days | challenge 2 (expiry by merchant category) |
| Runbook for "declines doubled"; who owns the fail policy | challenge 6, challenge 3 push |
| Card data (PCI) scope | Q&A: tokens only, dismissed aloud |
| 3-D Secure | dismissed: its result arrives as an input field |

## Budget

| Chapter | Minutes | Words | Logical slides |
|---|---|---|---|
| 1 · Prompt + context | 9–11 | ~1,400 | ~20 |
| 2 · Estimates | 9–11 | ~1,200 | ~10 |
| 3 · API + data | 14–18 | ~1,500 | ~24 |
| 4 · Design + challenges (incl. runner-ups) | 45–55 | ~6,000 | ~95 |
| 5 · Alternate | 2–3 | ~250 | ~3 |
| 6 · Recap | 5–6 | ~650 | ~9 |
