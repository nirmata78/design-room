# SD-39 · Nearby drivers & ride matching — reference-solution video

**Re-cut 2026-12-01 in the derivation-first format** (issue #18, the pilot): the same six chapters and C4 views, but every
number is told as a causal chain (calculation → threshold → the naive design and how it breaks → what it forces → where it is
used), the API is derived from one journey per requirement field by field, the data model goes entities → names → columns with
every later column arriving in the challenge that needs it, and challenge 1 deep-dives its two closest runner-ups (a Redis lock
per driver; stateless pods with a SQL compare-and-set) before the pick. The 2026-11-30 cut (64:18) is in git history.

**Length:** 90:00 · 162 logical slides, 609 frames · about 10,100 spoken words (candidate 84 %) · 1080p, sidecar captions.
The extra ~30 minutes are derivation: chapter 2 grew from 422 to ~1,280 words (seven causal chains, the contention estimate and
the derived 2 s window), chapter 3 from 469 to ~1,510 (four journeys, four contracts built field by field, the field audit, the
conceptual model, the naming slide, the physical model in steps), and challenge 1 gained the two runner-ups plus the ERD and API
deltas.
**Files (local, gitignored):** `ride-matching-reference.mp4`, `.srt` (upload to YouTube), `.vtt`.
**Written design:** [`../SD-39_Ride_Matching_Reference_Design.md`](../SD-39_Ride_Matching_Reference_Design.md) (generated).
**Recap sheet:** `../sheet.json` → `ref_solution.py sheet SD-39` (PDF local; previews in `publish/recap-sheet*.png`).
**Publish kit:** `publish/`.

## Chapters

| Time | Chapter | Words | Logical slides |
|---|---|---|---|
| 0:00 | 1 Prompt, questions and context | 1,005 | 17 |
| 9:00 | 2 Estimates (seven causal chains, the budget bar, the summary) | 1,281 | 10 |
| 19:17 | 3 API and data model | 1,508 | 20 |
| 19:40 | 3.1 Journeys → API | | |
| 28:03 | 3.2 Entities and names | | |
| 29:49 | 3.3 The physical model | | |
| 32:02 | 4 Design, driven by challenges (V1) | 5,418 | 102 |
| 35:24 | 4.1 Challenge 1: Two riders, one driver (runner-ups R1, R2) → V2 | | |
| 49:52 | 4.2 Challenge 2: The driver who vanishes | | |
| 58:23 | 4.3 Challenge 3: Boundaries and hot cells | | |
| 64:36 | 4.4 Challenge 4: A location shard dies | | |
| 70:50 | 4.5 Challenge 5: Nearest is not closest → V3 | | |
| 76:42 | 4.6 Challenge 6: “No drivers” next to idle drivers → V4 | | |
| 81:02 | 5 When you don't need all this | 178 | 4 |
| 82:44 | 6 Recap (with the whole physical model once) | 730 | 9 |

## Challenges

1. Two riders, one driver (correctness, the crux): V2 adds one matcher per city under an etcd lease; the claim is one fenced
   conditional `UPDATE` (available, version, epoch); options A–F, then runner-ups **R1** (a Redis lock per driver: a failover
   forgets the lock, two stores have no atomic write, no fencing token) and **R2** (stateless pods + SQL compare-and-set: correct,
   but ~15 collisions per hot cell per tick and retries that eat the 1.8 s spare), then the pick as R2 + one writer per city +
   the epoch; ERD delta `version` + `city_lease`, API delta `driver_version`; push: a PostgreSQL fail-over on New Year's Eve → synchronous standby, claims pause, never double-assign.
2. The driver who vanishes (failure recovery): matcher component view; 15 s offer expiry, 30 s lease renewed by stream reports,
   idempotent accept; ERD delta `offer` + `lease_until`, API delta `offer_id` + `expires_at`, the lifecycle with its timers;
   push: the phone returns after 40 s → the row version wins.
3. Boundaries and hot cells (overload): location-index component view; H3 k-rings 1 → 3 to 20 candidates, resolution-9 split over
   300 drivers; ERD delta `cell9`; push: a stadium exit → pickup-zone queue and a surge signal.
4. A location shard dies (failure recovery): soft state — refill from the next 4 s of reports, monotonic `seq`, 12 s expiry; ERD delta and API delta `seq`; push:
   4 s of "no drivers" on New Year's Eve → hold one tick, warm standby for the top cities.
5. Nearest is not closest (correctness and cost): V3 calls Routing / ETA; shortlist by distance, one ETA matrix per tick, 2 s
   min-cost batch; push: routing down → 300 ms timeout, cached cell pairs, detour factor.
6. "No drivers" next to idle drivers (observability): V4 adds probe riders; idle-next-to-no, per-pod conservation, the `S1` audit,
   symptom pairs; push: the probe passes while riders fail → rotate probes across pods.

## Rebuild

```bash
python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-39   # phase 1 gates, ~3 s, no TTS
python3 .claude/skills/reference-solution/scripts/ref_solution.py batch SD-39    # phase 2: MP4 + .srt/.vtt + publish kit + QA
```

## QA done (2026-12-01, authoring)

- `ref_solution.py author SD-39`: outline (with the derivation-first sections), diagrams (c4-diagrams gate, ERD gate), deck,
  Markdown lint, sheet and meta-check all `ok`; the derivation gates pass (7 estimates, every `used_in` resolves, the contention
  and budget estimates present, every API field tagged, no column before its stage, runner-ups before the mechanism).
- Layout gate: 163 slides, **0 failures**, no redraw warning, 12 density warnings (technology cards ~100 words, the options and
  symptom-pair tables, the stack and follow-ups tables; kept, the tables are the content).
- Looked at as 1080p frames: an estimate, `POST /v1/rides` built field by field, the API delta of challenge 1, runner-up R1's
  view and its breaking trace, the physical model's second step; the recap sheet front and back as PNGs.
- Rendered 2026-12-01 with `ref_solution.py batch SD-39` in 7 min 52 s (390 new TTS sentences, 609 frames, 145 of 163 segments
  encoded): H.264 + AAC, 1920 × 1080, 15 chapters, 90.0 min, 197 MB; automated caption and stream QA passed with no warnings
  (90 min is inside the new 60–120 range).
- Frames sampled from the MP4 at 14:30, 22:40, 31:00, 38:30 and 41:30 (an estimate, the stream-vs-polling slide, the second
  physical-model step, runner-up R1's view, R1's breaking trace): read cleanly.
- Not yet done: the pronunciation check on 20 excerpts, watching it end to end, and the issue's reproduction test (a
  `practice SD-39` round with help `light`, at least three days after watching).

## Canon check

See `OUTLINE.md` § Canon check: geospatial cells as 1-D keys (geohash, quadtree, cube-quads, H3 compared), cell size and adaptive
density, boundary handling with k-rings, ephemeral locations kept out of durable storage, sharding by city, two-phase match with an
atomic claim, offer state machine with timeouts and leases, batch against greedy matching, road ETA against straight line, and the
next ride before drop-off are covered; surge pricing and cross-city matching are dismissed aloud.
