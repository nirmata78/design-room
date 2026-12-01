# SD-08 · News feed / home timeline — reference-solution video

**Re-cut 2026-12-01 in the 2026-11-28 format** (issue #5): six chapters, the design as one C4 container view that evolves
V1 → V3 through six interviewer challenges, every C4 picture from `../workspace.dsl` + `../views.json`, the technologies from
`../stack.json`, and the written design generated from the same sources as the video. The older ten-chapter cut (2026-11-20,
92 min) is in git history.

**Length:** pending render · 122 logical slides, 443 frames · 9,205 spoken words (candidate 78 %; estimated ≈ 77 min) · 1080p,
sidecar captions.
**Files (local, gitignored, after Phase 2):** `news-feed-reference.mp4`, `.srt` (upload to YouTube), `.vtt`.
**Written design:** [`../SD-08_News_Feed_Reference_Design.md`](../SD-08_News_Feed_Reference_Design.md) (generated).
**Recap sheet:** `../SD-08_News_feed_home_timeline_Recap_Sheet.pdf` (local) · previews `publish/recap-sheet.png`,
`publish/recap-sheet-back.png`. **Publish data:** `publish/meta.json` (the rest of the kit is written by Phase 2).

## Chapters

Times are pending render.

| Chapter | Words |
|---|---|
| 1 Prompt, questions and context | 1,508 |
| 2 Estimates | 396 |
| 3 API and data model | 634 |
| 4 Design, driven by challenges (V1 → V3) | 5,474 |
| 5 When you don't need all this | 284 |
| 6 Recap | 909 |

## Challenges

1. 90,000 opens/s and the 110 M-follower celebrity post (the fan-out crux): V2 adds Post Events, Fan-out Workers, and the Redis
   Timeline Cache; options A–E; hybrid push of 16-byte IDs below the line + read-time pull above it (`seq-celebrity`); push:
   New Year's Eve 10× ordinary-post burst → `feed.fast` (close ties) vs `feed.general` lanes.
2. Where is the line, and who crosses it overnight? (calibration & transitions): Fan-out Workers component view; two-sided
   arithmetic gives three tiers (Push < 10k 30d active, Mid 10k–100k 24h active, Pull > 100k with 50k hysteresis demotion) and
   zero backfill (`seq-tier`, pseudocode); push: 300-celebrity power reader + 48-hour chronological catch-up → background
   pre-merge for power readers, Cassandra `author_index` for 48h catch-up.
3. Delete, block, and 4.5 M post reads/s (safety & cache isolation): V3 adds the isolated Memcached Post Cache; timelines hold
   untrusted IDs, visibility filters run on read (`seq-delete`); push: lost invalidation + viral hot post → synchronous 1-hour
   `removed:recent` set + 5-min TTL backstop + 5-s in-process L1 pod cache.
4. Twice, or never: worker crashes and a shifting scroll (idempotency & pagination): Feed Service component view; Redis `ZADD`
   keyed by `post_id` + `(score, post_id)` cursor over a 5-min ranked session snapshot (`seq-dedupe`, pseudocode); push:
   expired session snapshot + fan-out lag on close friends → tuple tie-break + page-1 live pull of top 10 close ties.
5. A timeline shard is lost, and the ranker takes 300 ms (resilience): per-viewer `singleflight` + 500/s global rebuild token
   bucket (excess gets celebrities + top 20 close ties) + 80 ms hard deadline on `Rank` (`seq-rebuild`, pseudocode); push:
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

## QA done (2026-12-01, Phase 1)

- `ref_solution.py author SD-08`: ok (outline, diagrams, deck, Markdown, sheet, meta-check).
- c4-diagrams: 21 C4 views and 9 kit figures (30 SVGs); every label ≥ 18 px at 1080p.
- Layout gate: 123 slides, **0 failures**, no redraw warning; 20 density warnings (technology cards, graded table, options,
  symptom pairs, stack and mistakes tables).
- Recap sheet front and back generated cleanly (`sheet.py` gate ok).
- Phase 2 (pending terminal batch): MP4, sidecar captions, chapter timestamps, frame sampling, audio QA, thumbnail.

## Canon check

See `OUTLINE.md` § Canon check: push vs pull trade-off, celebrity tail arithmetic, calibrated threshold with hysteresis and zero
backfill, active-only fan-out, 16-byte IDs vs 1 KB bodies, isolated post hydration cache, read-time delete/block/audience
filtering, idempotent sorted sets, `(score, post_id)` cursor over a session snapshot, 80 ms ranking deadline with counted
fallback, rate-limited shard-loss rebuild, and synthetic per-tier freshness probes are all covered; ML feature engineering,
media upload/CDN (SD-11), notifications (SD-12) and like counters are dismissed aloud.
