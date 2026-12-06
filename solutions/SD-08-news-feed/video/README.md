# SD-08 · News feed / home timeline — reference-solution video

**Re-cut 2026-12-02 in the derivation-first format** (issue #18, after the SD-39 pilot): the same six chapters, challenges and C4
views, but every major number is told as a causal chain (calculation → labelled threshold → the naive design and how it breaks →
what it forces → where it is used), the API is derived from one journey per requirement field by field, the data model goes
entities → names → columns with every later column arriving in the challenge that needs it, and challenge 1 deep-dives its two
closest runner-ups before the pick: **R1 pure push** (every post to every follower) and **R2 cached pull** (a recent-ID list per
author), both drawn on the V1 whiteboard. Chapter 1 opens with **"Before you watch"** and ends with a **three-slide primer** (a
timeline as a sorted set, time-ordered 64-bit IDs, the vocabulary), backed by the new
[`theory/11-feeds-and-fan-out.md`](../../../theory/11-feeds-and-fan-out.md). Every challenge trace is a sequence diagram. The
2026-12-01 cut is in git history.

**Length:** 108:43 (rendered 2026-12-05, 237 MB) · 161 slides, 657 frames · 12,491 spoken words (candidate 83 %) · 1080p,
sidecar captions. The extra ~28 minutes against the 2026-12-01 cut are derivation: chapter 2 grew from 396 to 1,193 words (seven
causal chains and the derived 80 ms ranking budget), chapter 3 from 634 to 1,299 (four journeys, contracts built field by field,
the field audit, the conceptual model, the naming slide, the physical model in steps), challenge 1 gained the two runner-ups, the
options matrix and the ERD and API deltas, and chapter 1 the primer.
**Files (local, gitignored):** `news-feed-reference.mp4`, `.srt` (upload to YouTube), `.vtt`.
**Written design:** [`../SD-08_News_Feed_Reference_Design.md`](../SD-08_News_Feed_Reference_Design.md) (generated).
**Recap sheet:** `../SD-08_News_feed_home_timeline_Recap_Sheet.pdf` (local) · previews `publish/recap-sheet.png`,
`publish/recap-sheet-back.png`. **Publish data:** `publish/meta.json` (the rest of the kit is written by Phase 2).

## Chapters

| Time | Chapter |
|---|---|
| 0:00 | 1 Prompt, questions and context |
| 16:05 | 2 Estimates |
| 25:46 | 3 API and data model |
| 26:09 | 3.1 Journeys → API |
| 33:12 | 3.2 Entities and names |
| 35:07 | 3.3 The physical model |
| 36:57 | 4 Design, driven by challenges |
| 41:06 | 4.1 Challenge 1: Ninety thousand opens, and the 110 M-follower post |
| 57:33 | 4.2 Challenge 2: Where is the line, and who crosses it? |
| 1:06:52 | 4.3 Challenge 3: Delete, block, and 4.5 M post reads/s |
| 1:14:22 | 4.4 Challenge 4: Twice, or never: crashes and scroll shift |
| 1:24:06 | 4.5 Challenge 5: A shard is lost, and ranking takes 300 ms |
| 1:32:28 | 4.6 Challenge 6: How would you know it silently got worse? |
| 1:37:13 | 5 When you don't need all this |
| 1:39:36 | 6 Recap |

| Chapter | Words | Logical slides |
|---|---|---|
| 1 Prompt, questions and context (with "Before you watch" and the timelines primer) | 1,935 | 22 |
| 2 Estimates (seven causal chains, the budget bar, the summary) | 1,193 | 10 |
| 3 API and data model (3.1 journeys → API, 3.2 entities and names, 3.3 the physical model) | 1,299 | 18 |
| 4 Design, driven by challenges (V1 → V3) | 6,816 | 98 |
| 5 When you don't need all this | 284 | 4 |
| 6 Recap (with the whole physical model once) | 964 | 10 |

## Challenges

1. 90,000 opens/s and the 110 M-follower celebrity post (the fan-out crux): options A–F, then runner-ups **R1** (pure push: one
   celebrity post is 900 s of the fleet) and **R2** (cached pull per author: correct, but 18 M key reads/s and a 200-way tail);
   V2 adds Post Events, Fan-out Workers, and the Redis Timeline Cache; ERD delta `outbox` + `timeline_cache`, new contract
   `PostCreated`; hybrid push of 16-byte IDs below the line + read-time pull above it (`seq-celebrity`); push:
   New Year's Eve 10× ordinary-post burst → `feed.fast` (close ties) vs `feed.general` lanes.
2. Where is the line, and who crosses it overnight? (calibration & transitions): Fan-out Workers component view; two-sided
   arithmetic gives three tiers (Push < 10k 30d active, Mid 10k–100k 24h active, Pull > 100k with 50k hysteresis demotion) and
   zero backfill (`seq-tier`, pseudocode); ERD delta `author_tier`, API delta `PostCreated.tier`; push: 300-celebrity power reader + 48-hour chronological catch-up → background
   pre-merge for power readers, Cassandra `author_index` for 48h catch-up.
3. Delete, block, and 4.5 M post reads/s (safety & cache isolation): V3 adds the isolated Memcached Post Cache; timelines hold
   untrusted IDs, visibility filters run on read (`seq-delete`); ERD delta `post_cache` + `removed:recent`; push: lost invalidation + viral hot post → synchronous 1-hour
   `removed:recent` set + 5-min TTL backstop + 5-s in-process L1 pod cache.
4. Twice, or never: worker crashes and a shifting scroll (idempotency & pagination): Feed Service component view; Redis `ZADD`
   keyed by `post_id` + `(score, post_id)` cursor over a 5-min ranked session snapshot (`seq-dedupe`, pseudocode); ERD delta `sess:{viewer_id}`; push:
   expired session snapshot + fan-out lag on close friends → tuple tie-break + page-1 live pull of top 10 close ties.
5. A timeline shard is lost, and the ranker takes 300 ms (resilience): per-viewer `singleflight` + 500/s global rebuild token
   bucket (excess gets celebrities + top 20 close ties) + 80 ms hard deadline on `Rank` (`seq-rebuild`, pseudocode); API delta `"fallback": true`; push:
   whole-region Redis loss, 120 ms ranker ask, unnoticed 30 % fallback → cross-region replica, pre-rank on prefetch, fallback
   rate as ranking's SLI.
6. How would you know the feed silently got worse? (observability & cost): synthetic authors and followers per tier measuring
   `post-to-visible` and `delete-to-hidden`, feed quality SLIs, event conservation, symptom pairs; push: Redis RAM bill doubled
   → active-window, 500→300 cap, and mid-tier threshold levers.

## Rebuild

```bash
python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-08     # phase 1 gates, ~3 s, no TTS
python3 .claude/skills/reference-solution/scripts/ref_solution.py batch SD-08      # phase 2: MP4 + .srt/.vtt + publish kit
```

## QA done (2026-12-02, Phase 1)

- `ref_solution.py author SD-08`: ok (outline with the derivation-first sections, diagrams, deck, Markdown, sheet, meta-check with
  no warnings); the derivation gates pass (7 estimates, every `used_in` resolves, the budget estimate present, every API field
  tagged, no column before its stage, both runner-ups before the mechanism, with how and breaks as sequences).
- c4-diagrams: 24 C4 views (the `board` whiteboard and the two runner-up views added) and 32 kit figures; every label ≥ 18 px.
- Layout gate: 162 slides, **0 failures**, no redraw warning; 22 density warnings (technology cards, the graded table, four
  estimates at 97–100 words, the options, symptom-pair, stack and mistakes tables; kept, the tables are the content).
- Looked at as 1080p frames: both primer figures, `GET /v1/feed` built field by field, the conceptual model, the physical model's
  second step, the challenge-1 data delta, R1's and R2's breaking sequences; R1's and R2's whiteboard views as PNGs (in R2 the
  author-index arrow is erased and the post service's append arrow left to the sequence, because it crossed the existing arrows).
- Recap sheet front and back generated cleanly; its API rows match the new contracts (`PUT` follows and blocks, `204`).
- Render ok (2026-12-05), automated QA ok with no warnings (H.264 + AAC 1920×1080, 15 chapters, captions, layout gate).
- Looked at: the thumbnail and 19 frames cut from the MP4 (empty frames are mid-reveal and fill in; one doubled frame is a
  cross-fade).
- Audio: `check_audio.py` on three 90 s excerpts (0:40, 41:40, 83:20): match 88–92 %; the differences read as homophones or
  transcriber noise (cache/cash, waits/weights), so no pronunciation entry was added. Not listened to by a person.

## Canon check

See `OUTLINE.md` § Canon check: push vs pull trade-off, celebrity tail arithmetic, calibrated threshold with hysteresis and zero
backfill, active-only fan-out, 16-byte IDs vs 1 KB bodies, isolated post hydration cache, read-time delete/block/audience
filtering, idempotent sorted sets, `(score, post_id)` cursor over a session snapshot, 80 ms ranking deadline with counted
fallback, rate-limited shard-loss rebuild, and synthetic per-tier freshness probes are all covered; ML feature engineering,
media upload/CDN (SD-11), notifications (SD-12) and like counters are dismissed aloud.
