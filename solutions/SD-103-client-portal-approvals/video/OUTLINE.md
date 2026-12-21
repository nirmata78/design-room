# SD-103 · External client portal with deliverable approvals — reference-solution outline (six-chapter, C4-first format)

Format: derivation-first · Target level: staff (EM layer as one recap row, one follow-up and challenge 6) · Target length:
75–90 min (60–120 typical) · Words: ~10,000 · 6 challenges. Slides and narration: `src/*.py`; C4: `../workspace.dsl` +
`../views.json`; technologies: `../stack.json`. Source of the brief: the T2 cue sheet `questions/C-storage-data-consistency.md`
(SD-103). Generic and company-agnostic: no product of any vendor is named as the design; numbers are illustrative.
Worked example: `solutions/SD-39-ride-matching/video/OUTLINE.md`. Format: `.claude/skills/reference-solution/GUIDELINES.md` (§3.3–§3.5, §4.2).

## Thesis and hook

- **Thesis** (key line): *The client sees a projection, never a copy; an approval is a receipt for one exact version, never
  a flag on a task.*
- **Hook** (figure `tension`): one task, two screens at 10:02. The agency writes an internal comment, "client is slow to pay,
  push the date", and uploads v3 of the logo. The client's portal must show nothing new about the comment (not even a moved
  timestamp), and the client, still looking at v2, must not be able to approve v3 by accident, or v2 as if it were current.

## Scale line (GUIDELINES §3.1)

Volume per month: **600 M agency changes** (≈ 230/s average), about **30% on shared tasks** (180 M); **3 M approvals**;
**20 M file uploads** at 8 MB (160 TB) · Total over the retention period: approvals kept **7 years** = 3 M × 84 ≈ **250 M
ledger rows**; files ≈ 1.9 PB a year · Peak and its cause: **Monday 9 a.m. in each region, 5 × average** (≈ 1,150 changes/s,
350/s on shared tasks), with **100 k client sessions open** (5% of 2 M guests), when agencies publish weekly updates. The
largest agency: **3,000 clients, 60 k shared tasks**.

## 1 · Prompt, clarifying Q&A and C4 context

- **Before you watch**: assumed — C4, SQL transactions, Kafka topics and consumers, WebSockets, object storage, back-of-the-
  envelope · explained here — **projection vs copy, and a version-bound receipt** (two primer slides at the end of chapter 1);
  `theory/14-local-first-sync.md` (change feeds), `theory/06-messaging-and-streams.md` (change capture).
- **Graded** (weak · strong): requirements (what may a client never see, what an approval means) · correctness (no leak on any
  channel, no wrong-version approval, revocation) · trade-offs (projection vs copy, per-endpoint checks vs one choke point,
  lock vs compare-and-set) · depth (project-then-hash, epochs, pre-signed URLs) · operations (canaries, contract tests, audit).
- **Clarifying** (6): who the client is (external, no paid seat, email magic link or their SSO → a separate guest principal) ·
  what they may see (overview, shared tasks, timeline, files; never internal comments, custom fields beyond the shared ones,
  search, inbox, other clients, the AI assistant → deny by default, the crux) · what an approval is (evidence for a contract,
  7 years, of one version → append-only ledger, version hash) · freshness (5 s for the client; the agency app is already
  real-time → push from the change feed) · removal (a contact who leaves must lose access within 5 s → epochs) · region (the
  agency's residency region, files included → regional stores).
- **FR1** share part of a project to a client portal · **FR2** the client follows it live · **FR3** comment, client-visible or
  internal · **FR4** request and record an approval of a deliverable version · **FR5** files: upload and download.
- **NFRs** (initial targets): zero internal data on any client channel (fields, comments, people, timing) · portal page p95
  1 s · a shared change visible to the client ≤ 5 s · removal effective ≤ 5 s · approvals durable, immutable, exportable for
  7 years · 99.9% portal availability · data in the agency's region.
- **Properties**: `S1-no-internal-leak` · `S2-approval-binds-version` · `S3-revoked-means-gone` · `L1-client-sees-in-5s`.
- **IN / OUT**: in — sharing, the projection, the portal API and live feed, comments, approvals, files, revocation,
  notifications to clients. Out — the agency's internal app and its sync (SD-102), billing and seats, rich-text co-editing
  (SD-19), reporting (SD-101), defining the permission model inside the agency (SD-27).
- **C4 context (L1)**: agency member → system `[HTTPS]` · client guest → system `[HTTPS]` · system → email service `[SMTP]` ·
  client guest → client SSO `[OIDC]` (optional) · system → malware scanner `[HTTPS]`.
- **Background primer** (2 slides, `Background · projection and receipt n of 2`): a projection (`primer-projection`: one row,
  two views, an allow-list between) and a receipt (`primer-receipt`: actor, decision, time, the content hash; superseded,
  never edited). Sources named aloud: the OWASP API Security Top 10 (2023: broken object property level authorization) and
  the eIDAS idea of an advanced signature bound to the signed data.
- **The core is three things**: one canonical object with a deny-by-default projection at one choke point; approvals as an
  append-only ledger bound to a content hash; and access for guests as a versioned epoch that every session checks.

## 2 · Back-of-the-envelope — the causal chain (GUIDELINES §3.3)

| Ref | Number | From (scale line) | Arithmetic | Threshold (labelled) | Naive design and how it breaks | Forces | Used in |
|---|---|---|---|---|---|---|---|
| E-leak | 1.7 M comments, 780 k values | largest agency | 60 k shared tasks × 40 comments × 70% internal ≈ 1.7 M · 60 k × (15 fields − 2 shared) = 780 k internal field values | `S1-no-internal-leak`: zero, on every channel | guests added to the internal project, tabs hidden in the UI: every one of them one API call away | a server-side projection, deny by default; a separate guest principal | V1, C1, R2 |
| E-copy | 350 writes/s, 60 k rewrites | volume, peak | 180 M ÷ 2.6 M s ≈ 70/s, × 5 = 350/s into a second store · one field unshared on 60 k tasks = 60 k rewrites · 0.01% failed dual writes (illustrative) ≈ 18 k drifted objects a month | `S1`: a drifted copy is either stale or a leak | a separate portal database fed by copying | project on read from the one canonical object | R1, C1 |
| E-silence | 245 frames/s of pure signal | peak | 350/s on shared tasks × 70% internal-only edits = 245/s · × 3 open client sessions a portal ≈ 735 frames/s that carry only "something changed" | `S1` includes metadata: a moved `updated_at` tells the client the agency is busy on their task | diff the canonical row and push; stamp `updated_at` on every write | project, then hash; a projected `updated_at` | C5 |
| E-race | ≈ 5,000 a day | volume | 3 M approvals × 2.5 versions ≈ 7.5 M versions a month · 2% land while the client reviews the previous one ≈ 150 k a month ≈ 5,000 a day | `S2-approval-binds-version`: zero wrong-version approvals | `approved = true` on the task, or "approve latest" | approval by compare-and-set on the version hash; versions immutable; append-only ledger | C2, R3 |
| E-revoke | ~1,000 guest-hours a day | volume | 2 M guests × 3% a month leave ≈ 60 k ≈ 2,000 a day · a 1-hour session token leaves ≈ 30 min on average ≈ 1,000 guest-hours a day | `S3-revoked-means-gone`: 5 s | a token TTL as the revocation | a guest epoch per membership, pushed on a priority lane and checked on every frame and request | C3 |
| E-files | ≈ 2.5 Gbit/s up, 7.5 down | volume, peak | 160 TB ÷ 2.6 M s ≈ 62 MB/s × 5 ≈ 310 MB/s ≈ 2.5 Gbit/s up; downloads 3 × ≈ 7.5 Gbit/s | an API node passes ~1 Gbit/s of useful bytes (illustrative) | stream files through the API: ~10 nodes doing nothing but copying bytes, scanning inline | pre-signed URLs to a regional bucket; quarantine until scanned | C4 |
| E-budget | 5 s, stage by stage | NFR | 5,000 − 50 commit − 500 change capture − 300 projector − 50 broker − 200 socket − 100 render = 3,800 spare | `L1-client-sees-in-5s` | poll every 5 s: 100 k sessions = 20 k requests/s, the wait alone averages 2.5 s | push on an open socket; the spare buys a 2 s coalescing window | V1, C4 |

Budget bar: commit 50 · change capture 500 · projector 300 · broker 50 · socket 200 · render 100 · spare 3,800 (of 5,000 ms).
Summary table: the seven rows plus the ledger (250 M rows × 300 B ≈ 75 GB over 7 years: small; immutability is the hard part,
not size).

## 3 · API contracts and the data model, derived (GUIDELINES §3.4, §3.5)

### 3.1 Journeys → API (one journey per core FR)

| Journey (FR) | Actor steps (what is known at each) | Endpoint and why | Fields, each with its tag | Cut aloud |
|---|---|---|---|---|
| FR1 share (`j-share`) | the agency member knows the project, the client and which fields to show | `PUT /v1/portals/{portal}/shares/{project}`: one call states the whole policy, so it is reviewable | portal, project (FR1) · fields allow-list (FR1, S1) · tasks: all or tagged (FR1) | per-task copy calls |
| FR2 follow (`j-follow`) | the guest knows their portal; the server knows their memberships | `GET /v1/portal/{portal}/tasks` (HTTPS, guest token) and a `WS /v1/portal/feed` | Authorization guest (S1, S3) · tasks: id, title, status, due, shared fields (FR2) · cursor (L1) | internal ids of people, custom-field ids |
| FR3 comment (`j-comment`) | the author knows the text and whether the client should see it | `POST /v1/tasks/{task}/comments` | body (FR3) · visibility internal / client, default internal for agency authors (S1) · client_mutation_id (FR3) | a "hide" flag set later |
| FR4 approve (`j-approve`) | the client sees version v2 and its hash; the server knows the current version | `POST /v1/deliverables/{d}/decisions` | decision approved / changes_requested (FR4) · version_hash (S2) · note (FR4) · idempotency key (S2) | "approve latest" |
| FR5 file (`j-file`) | the uploader knows the file; the server knows the bucket and the region | `POST /v1/files` returns a pre-signed URL; the bytes go straight to the bucket | name, size, sha256 (FR5, S2) · upload_url, expires (FR5) | bytes in the API body |

| Field | Needed by | Introduced in |
|---|---|---|
| portal, project, fields, tasks | FR1, S1 | 3.1 |
| guest token, tasks (projected), cursor | FR2, S1, L1 | 3.1 |
| body, visibility, client_mutation_id | FR3, S1 | 3.1 |
| decision, version_hash, note, idempotency key | FR4, S2 | 3.1 |
| name, size, sha256, upload_url, expires | FR5 | 3.1 |
| projection schema version (`proj_v`) | S1 | challenge 1, NEW |
| 409 superseded (current_hash) | S2 | challenge 2, NEW |
| guest epoch (`epoch`), `revoked` frame | S3 | challenge 3, NEW |
| file state (quarantined, clean, blocked) | FR5, S1 | challenge 4, NEW |
| projected `changed_at`, batched frames | S1, L1 | challenge 5, NEW |
| canary id in audit export | S1 | challenge 6, NEW |

Closing slide: the table of all interfaces.

### 3.2 Entities and names

Conceptual (Chen, `erd-concept`): AGENCY, CLIENT, PORTAL, TASK, DELIVERABLE, GUEST · CLIENT **HAS** PORTAL (1:N) · PORTAL
**SHOWS** TASK (N:M) · GUEST **MEMBER OF** PORTAL (N:M) · DELIVERABLE **HAS VERSIONS** (1:N) · GUEST **DECIDES ON** VERSION
(N:M, the ledger). Protected cardinality: **a decision points at exactly one version**, never at the deliverable.
Naming (`3.2 · naming and boundaries`): "the task" is two things — the canonical row (the agency's truth) and the projected
task (what one portal may see); and "approval" is an event in a ledger, not a state on the task.

### 3.3 Physical model, column group by column group

Stages (`ERD(stages=…)`): `3a 3b 3c C1 C2 C3 C4`

| Step | Slide / figure | Adds | Because |
|---|---|---|---|
| 3a | `erd-3a` | portal (portal_id, agency_id, client_id) · portal_share (portal_id, project_id, fields) · guest_member (portal_id, user_id) | FR1, FR2; sharded by agency |
| 3b | `erd-3b` | comment (comment_id, task_id, body, visibility) | FR3: visibility set at write, default internal |
| 3c | `erd-3c` | deliverable (deliverable_id, task_id) · deliverable_version (version_id, sha256, created_at) · decision (decision_id, version_id, actor_id, decision, at) | FR4, FR5; versions immutable; decisions append-only |
| C1 | `erd-c1` | portal_share.proj_v | the projection schema is versioned and reviewed |
| C2 | `erd-c2` | deliverable.current_version_id · decision.idempotency_key | compare-and-set; retries apply once |
| C3 | `erd-c3` | guest_member.epoch · guest_member.revoked_at | revocation by epoch |
| C4 | `erd-c4` | file (file_id, state, region, sha256) | quarantine until scanned |

Lifecycle (`state-version-v1`): a deliverable version — Draft → In review → Approved · In review → Changes requested.
Superseded (challenge 2) and Quarantined (challenge 5) arrive when they are needed.

## 4 · The design, driven by challenges

**V1** (`v1`): agency app (React) and portal web (React) → portal gateway (guest auth, Envoy) → work graph API (Java) →
work graph DB (MySQL, sharded by agency) · files through the API into object storage · notifier sends email. The portal
polls every 5 s. Flow `flow-v1`. Tech cards: portal API.

### Challenges

| # | Challenge | Case (sequence) | Break | Options → runner-ups → mechanism | Fix (view) | ERD / API delta | Version | Push → second fix |
|:-:|---|---|---|---|---|---|---|---|
| 1 | "An internal comment reached the client" (**crux**) | `seq-c1-leak` | `v1-break` | matrix (4) → R1 a portal copy database, R2 guests in the internal project with per-endpoint checks → M1 one projection service, deny by default, every output channel through it | `v2`, `seq-project`; tech: portal API, projector | `erd-c1` / `proj_v` | **V2** | the email notification quotes the comment → `seq-notify`: notifications rendered from the projection per recipient |
| 2 | Approved the old version (**race**) | `seq-c2-race` | `ledger-break` (comp-portal, shown whole first as `comp-portal-v2`) | matrix (3) → R3 lock the deliverable during review → M2 compare-and-set on the version hash; append-only ledger | `seq-cas`, `ledger-fix`, `state-version`; tech: ledger | `erd-c2` / `409 superseded` | zoom | approve on a phone offline → fail closed; the hash covers the files and the shared fields of the deliverable |
| 3 | The contact left the client on Friday | `seq-c3-revoke` | `revoke-break` | M3 guest epoch, pushed on a priority lane, checked on every request and frame | `seq-epoch`, `revoke-fix` | `erd-c3` / `epoch`, `revoked` | zoom | a forwarded magic link → `link-fix`: single use, bound to the email, step-up before an approval |
| 4 | 160 TB a month of files | `seq-c4-files` | `v2-break` | M4 pre-signed URLs to a regional bucket; quarantine until scanned; clients upload, never delete | `v3`, `seq-presign`, `sign-fix`; tech: file store, scanner | `erd-c4` / file state | **V3** | malware found a day later → block the version, expire its URLs, notify both sides |
| 5 | Monday 9 a.m., and the timestamps move | `seq-c5-storm` | `v3-break` | M5 change capture → projector: project, then hash, then push; coalesce per portal | `v4`, `seq-feed`; tech: change log, broker | — / projected `changed_at`, batched frames | **V4** | 10 k tasks moved by one automation → per-portal coalescing window, one batched frame |
| 6 | How would you know you leaked? | trace (a canary's day) | — | canaries on every channel, projection contract tests, ledger verification, revocation latency SLO | `audit-fix` | — / canary id | zoom | the canary itself filtered as a special case → canaries are ordinary data, run by a different team |

### Runner-ups (GUIDELINES §4.2: the crux, and any contested pick; ≤ 2 per challenge, ≤ 4 in all)

| Id | Challenge | Rival | Whiteboard view | How it works (`how_seq`) | Where it breaks (`breaks_seq`) | Number | The pick keeps / adds |
|---|---|---|---|---|---|---|---|
| R1 | 1 | A portal copy database | `ru-copy` (containers, V1's hide, runner_up gateway + db) | `seq-ru1-how`: on each shared write, copy the allowed fields into a portal store | `seq-ru1-breaks`: 350 writes/s of dual writes; unsharing a field rewrites 60 k rows; drift is a leak | E-copy | keeps: clients read only allowed data · adds: one truth, the allow-list applied on read |
| R2 | 1 | Guests in the internal project, checks per endpoint | `ru-guest` (containers, V1's hide, runner_up api) | `seq-ru2-how`: a guest role; each endpoint checks it | `seq-ru2-breaks`: 1.7 M internal comments behind one missed check; new endpoints default open | E-leak | keeps: the existing permission model · adds: deny by default at one choke point |
| R3 | 2 | Lock the deliverable during review | `ru-lock` (comp-portal, runner_up appr) | `seq-ru3-how`: review locks uploads until the client decides | `seq-ru3-breaks`: the agency blocked for days; 5,000 a day of conflicting uploads become blocked work | E-race | keeps: no approval of an unseen version · adds: the agency keeps working; the decision names its version |

## 5 · When you don't need all this

A status report and an e-signature (`alt`, ALTERNATE): the agency exports a weekly PDF of the shared tasks and sends
deliverables for signature in a signing tool. Gives up: live view, comments in context, one source of truth, approvals
linked to tasks. Crossover (E-leak, E-race): fine below ~20 clients per agency and a weekly rhythm; we are at 3,000 clients
and 5,000 version races a day.

## 6 · Recap

Badges: gateway "guest principal", projector "M1 deny by default · M5 project, then hash", db "M2 append-only ledger",
broker "M3 epoch on every frame", files "M4 pre-signed, quarantined". recap-portal. The whole physical ERD once (`erd-physical`). Stack.
Mistakes (6). Follow-ups: the AI assistant drafts the client update; a client who is also an agency; residency moves; legal
hold and export; the core-versus-portal team split (EM). Close.

## C4 plan (`workspace.dsl` + `views.json`)

| View key | From | Overlays | Used on |
|---|---|---|---|
| c4-context | exported | steps | ch1 |
| containers | exported master | — | — |
| v1, flow-v1, v1-break, v2, v2-break, v3, v3-break, v4 | containers | hide / new / flow / breaks | ch4 |
| sign-fix | comp-portal | keep + fix | ch4.4 |
| ru-copy, ru-guest | containers | V1's hide + runner_up | ch4.1 |
| comp-portal, comp-portal-v2 | exported / hide audit, signer | grouped steps | ch4.2 |
| ledger-break, ledger-fix, revoke-break, revoke-fix, link-fix, audit-fix | comp-portal | keep + breaks / fix | ch4.2–4.6 |
| ru-lock | comp-portal | runner_up | ch4.2 |
| recap, recap-portal | containers / comp-portal | badges | ch6 |
| alt | exported | alternate | ch5 |

## Canon check

| Point the standard treatments make | Covered where / dismissed why |
|---|---|
| Separate guest identity; no paid seat | clarifying, gateway tech card |
| Field-level authorization (OWASP API3:2023) | primer, E-leak, challenge 1 |
| Projection vs replica | E-copy, R1 |
| Every output channel: email, search, export, AI | challenge 1 push, follow-ups |
| Optimistic concurrency, compare-and-set | E-race, challenge 2 |
| Append-only audit ledger, immutable versions | 3.3 step 3c, challenge 2 |
| Revocation latency, session invalidation | E-revoke, challenge 3 |
| Magic links: single use, bound, step-up | challenge 3 push |
| Change capture feeding a live feed | challenge 4 |
| Metadata and timing leaks | E-silence, challenge 4 |
| Pre-signed URLs, malware scanning, residency | E-files, challenge 5 |
| Canaries and contract tests for leakage | challenge 6 |
| Team split | follow-up, recap row |

## Budget

| Chapter | Minutes | Words | Logical slides |
|---|---|---|---|
| 1 · Prompt + context (incl. primer) | 8 | 1,000 | 15 |
| 2 · Estimates | 11 | 1,300 | 10 |
| 3 · API + data (3.1 · 3.2 · 3.3) | 15 | 1,800 | 19 |
| 4 · Design + challenges (incl. runner-ups) | 42 | 5,000 | 72 |
| 5 · Alternate | 2 | 220 | 3 |
| 6 · Recap | 5 | 600 | 9 |
