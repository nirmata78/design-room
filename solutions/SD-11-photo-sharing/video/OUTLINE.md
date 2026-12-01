# SD-11 · Photo & video sharing (Instagram-like) — reference-solution outline (six-chapter, C4-first format)

Target level: staff (manager layer as one follow-up) · Format: GUIDELINES 2026-11-28 · Target 45–58 min · Word budget 6,000–7,200 ·
6 challenges. The slides and narration are `src/*.py`; the C4 views are `../workspace.dsl` + `../views.json`; the technologies
`../stack.json`. Every number below is illustrative (prices are list-like round numbers, not any vendor's quote).

## Thesis and hook

- **Thesis** (key line): *Bytes and facts travel separately. The bytes go from the phone to object storage and out through the
  CDN, and never through a server of ours; our services only sign, record and decide. Then the bill, not the traffic, shapes the
  rest.*
- **Hook** (figure `hook`): one photo is 3 MB in, once; about 3.5 MB kept, forever; and ~100 MB out, over a thousand views.

## Scale line

Volume per month: **3 B photos uploaded** (100 M a day, 3 MB average original = **9 PB of originals a month**) and **3 T image
views** (1,000 × the uploads) · Retention: **forever**: ~128 PB a year with the sizes, never deleted unless the user deletes ·
Peak: **3 × in the evening** (3,500 uploads/s, 3.5 M views/s), and **New Year's Eve at 10 ×** uploads for an hour (11,600/s).

## 1 · Prompt, clarifying Q&A and C4 context

- **Graded**: requirements (what "viewable" means, who may see it, how long it is kept) · correctness (a retry is not a second
  photo; delete means unserved) · trade-offs (precompute against on-demand sizes; the CDN's hit ratio against revocability) ·
  depth (signed resumable uploads, an outbox, lanes, tombstones, purge by key) · operations and cost (storage classes, egress, the
  image the user actually saw).
- **Clarifying** (5): scope (upload, store, serve; feed, comments, search are other teams) · how soon viewable (uploader at once,
  followers within seconds) · networks (phones on slow mobile links; uploads drop midway) · privacy and deletion (private accounts;
  a delete stops serving within minutes, bytes gone within 30 days) · videos (photos first; short videos later, same pipeline).
- **FR1** upload (acknowledged once durable; a retry changes nothing) · **FR2** view in the right size, worldwide · **FR3** list a
  user's photos, newest first · **FR4** delete or restrict, unserved within 10 minutes.
- **NFRs** (initial targets): 3,500 uploads/s at peak, 11,600/s for an hour · visible to others ≤ 5 s p99 after finalize ·
  first byte ≤ 200 ms p99 worldwide · 99.99 % views, 99.9 % uploads · 11 nines on acknowledged originals · delete unserved
  ≤ 10 min, bytes purged ≤ 30 days.
- **Properties**: `S1-never-lose-a-photo` · `S2-one-upload-one-photo` · `S3-deleted-stays-hidden` · `L1-visible-in-5s` ·
  `L2-every-view-renders`.
- **Out of scope**: feed ranking and fan-out (SD-08), comments and likes, search, the moderation models themselves, ads.
- **C4 context**: uploader → system (HTTPS) · viewer → system (HTTPS) · downstream services (feed, search) ← photo events (event) ·
  moderation → takedowns (event).
- **The core**: a byte path that never touches our servers; a fact path that is idempotent and transactional; sizes made
  asynchronously and served from the edge.

## 2 · Back-of-the-envelope

| Number | From | Arithmetic | Constraint it forces |
|---|---|---|---|
| Uploads | volume | 100 M ÷ 86,400 s ≈ 1,200/s; × 3 = 3,500/s; NYE 11,600/s | the metadata write rate is small; CPU and bytes are the work |
| Upload bytes | peak | 3,500/s × 3 MB ≈ 10 GB/s (≈ 83 Gbps) | no server of ours in the byte path |
| Open uploads | peak | 3,500/s × 12 s on a mobile link ≈ 42,000 at once | direct, resumable upload to the object store |
| Views | volume | 100 B a day ≈ 1.2 M/s; × 3 = 3.5 M/s | a CDN; no metadata read per view |
| Egress, originals | views | 100 B × 3 MB = 300 PB a day ≈ $45 M a month at $0.005/GB | rules out serving the original |
| Egress, sizes | views | 100 B × ~100 KB = 10 PB a day ≈ 0.9 Tbps, 2.8 Tbps peak; $1.5 M a month | sizes per screen; 95 % hit ratio |
| Bytes kept | volume | 300 TB + 48 TB of sizes ≈ 350 TB a day → 128 PB a year | tiering by age |
| Storage money | bytes kept | 128 PB × $20/TB-month ≈ $2.6 M a month after year 1; $12.8 M by year 5 | originals to a cold class |
| Resize CPU | peak | 3,500/s × (0.6 WebP + 2.0 AVIF) CPU-s ≈ 9,000 cores; 77 % AVIF | AVIF in a lane that may lag |
| Metadata | volume | 100 M rows × 1 KB = 100 GB a day → 36 TB a year | shard by owner; IDs carry the shard |
| Visible budget | NFR | 0.2 + 0.5 + 0.5 + 0.3 + 0.8 + 0.4 + 0.3 + 0.3 = 3.3 s of 5 | the fast lane must not wait behind AVIF |

## 3 · API and data model

`POST /v1/uploads` (FR1; `Idempotency-Key` = the client's upload ID; 201, a retry → 200 with the same body) · `PUT <signed resumable
URL>` (FR1, bytes straight to the object store; 308 resume) · `POST /v1/uploads/{id}:finalize` (FR1; 201 `photo_id`, retry → 200,
409 if the object is missing or wrong) · `GET /v1/users/{id}/photos` (FR3) · `GET img…/p/{photo_id}/{token}/{size}.webp` (FR2, through
the CDN, immutable) · `DELETE /v1/photos/{id}` (FR4, 202). Event `media.events` keyed by photo ID: uploaded · published · deleted.
Tables: upload_session · photo · outbox (all on the owner's shard) · objects (the bucket layout). Lifecycle of a photo: uploading →
processing → ready → deleted → purged, with processing → failed (`state-photo`).

## 4 · The design, driven by challenges

**V1** (`v1`): uploader → photo API (opens a session, finalizes) and → object store (PUTs bytes, signed) · photo API → metadata
store · viewer → photo API (lists) and → CDN → object store. Bytes and facts separate from the first box; serves the original.
Flow `flow-v1`. Tech cards: photo API, object store.

| # | Challenge | Break | Mechanism | Fix (view) | Rejected | Version | Push → second fix |
|:-:|---|---|---|---|---|---|---|
| 1 | Thirty photos on a slow phone | `v1-break` (cdn, blob: originals) | M1 sizes made asynchronously; options A–D | `v2`; tech: queue, workers, CDN | resizing in the request | **V2** | "they open it at once" → publish on ready, `seq-publish` |
| 2 | A train, a tunnel, three retries | `comp-api`, `up-break` | M2 idempotent resumable session; `seq-resume` | `up-fix`; tech: metadata store | content-hash dedup | zoom | crash before publish → `outbox-fix` (outbox, deterministic keys, orphan lifecycle) |
| 3 | Four hours behind on New Year's Eve | `lag-break` (queue, workers) | M3 lanes by what publishing needs; fallback at the origin | `v3`, `comp-origin`, `resize-fix`; tech: origin | autoscale on CPU | **V3** | a decompression bomb → pixel guard, retry topic, failed state |
| 4 | The storage bill in year three | `cost-break` (blob) + figure `cost` | M4 storage classes by age, sizes by value | `cost-fix` | deleting originals | zoom (container) | AVIF for 100 B old photos → lazily, at the origin |
| 5 | Deleted, but still on the CDN | `del-break` | M5 tombstone + purge by key + capability URLs; `seq-delete` | `del-fix` | short TTLs everywhere | zoom | a POP misses the purge, a copied URL → max edge TTL, origin refuses, honest limit |
| 6 | Grey squares, green dashboards | trace | the image the device rendered: RUM + canaries + perceptual hash | `v4`; cards; symptom pairs | server dashboards | **V4** | the canary passes, users fail → canaries per format and device |

## 5 · When you don't need all this

One API server (`alt`, ALTERNATE) that takes the upload, resizes in the request with libvips, writes original and sizes to a bucket,
one PostgreSQL primary, a CDN in front of the bucket. Gives up: a held connection per upload, no resume, a resize failure fails the
post, no lanes. **Crossover**: 50 uploads/s × 12 s = 600 open uploads and 1.2 Gbps, 30 cores of resizing; we peak at 3,500/s,
70 × past it. Below ~50 uploads a second (about 4 M a day), ship this.

## 6 · Recap

`recap` badges: api `sessions + outbox` · blob `classes by age` · meta `sharded by owner` · queue `two lanes` · proc `publish on
ready` · cdn `immutable URLs` · origin `resize on miss · refuse` · prober `canaries + RUM`. `recap-api`, `recap-origin`.
Stack table from `stack.json`; six mistakes; five follow-ups (short videos, a second region and residency, dedup across users, a
moderation takedown, the first week at the manager layer).

## C4 plan

| View key | From | Overlays | Used on |
|---|---|---|---|
| c4-context | exported | steps | ch1 |
| containers | exported (master, grid 3 × 5) | — | Markdown only |
| v1 · flow-v1 · v1-break | containers | hide queue, proc, origin, prober, down · flow · breaks cdn, blob | ch4 |
| v2 | containers | new queue, proc, down | ch4.1 |
| lag-break | containers | breaks queue, proc | ch4.3 |
| v3 | containers | new origin; hide cdn->blob | ch4.3 |
| cost-break · cost-fix | containers | breaks / fix blob, proc | ch4.4 |
| v4 | containers | new prober | ch4.6 |
| comp-api | exported (grid 4 × 4, 4 grouped steps) | — | ch4.2, shown whole before the first zoom |
| up-break · up-fix · outbox-fix | comp-api | keep + breaks / fix | ch4.2 |
| comp-origin | exported (grid 4 × 3, 3 grouped steps) | — | ch4.3, shown whole before the first zoom |
| resize-fix · del-break · del-fix | comp-origin | keep + breaks / fix | ch4.3, 4.5 |
| recap · recap-api · recap-origin | containers / components | badges | ch6 |
| alt | exported | alternate api | ch5 |

## Canon check

| Canonical point | Covered at, or dismissed because |
|---|---|
| Blob / metadata split | V1, ch 4; the hook |
| Pre-signed direct upload; the API never proxies bytes | ch 2 "open uploads" row; V1 flow ("trace the bytes"); photo API card |
| Asynchronous derivatives off a queue | challenge 1 (V2) |
| What the user sees before the sizes exist | challenge 1 push: publish on ready, the uploader's local copy, `state-photo` |
| CDN, cache key per size, a stated hit-ratio target | challenge 1 fix and the CDN card (95 %) |
| The storage number, and a decision it changes | ch 2 (350 TB/day, $12.8 M/month by year 5); challenge 4 |
| Lifecycle tiering of cold originals | challenge 4 |
| Idempotent upload; a retry is not a duplicate | challenge 2 |
| Sharded metadata; ID scheme | ch 2 metadata row; metadata store card |
| Precompute against on-demand sizes | challenge 1 options; challenge 3 fallback; challenge 4 push |
| Transcode queue far behind | challenge 3 |
| The biggest cost line and the first lever | ch 2 egress and storage rows; challenge 4 |
| EXIF location stripped | image workers card |
| News feed and fan-out | dismissed aloud: SD-08, a consumer of `photo.published` |
| Video transcoding | follow-up: the same session, lanes and CDN, with a bitrate ladder |
| Moderation | out of scope as models; its takedown uses the delete path (challenge 5, follow-up) |

## Budget (target; measured by gen.py after the deck stage)

| Chapter | Minutes | Words |
|---|---|---|
| 1 · Prompt + context | 7–8 | ~1,050 |
| 2 · Estimates | 4–5 | ~550 |
| 3 · API + data | 4 | ~480 |
| 4 · Design + challenges | 30–33 | ~3,900 |
| 5 · Alternate | 2 | ~200 |
| 6 · Recap | 4 | ~500 |
