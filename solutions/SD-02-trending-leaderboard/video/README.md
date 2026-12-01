# SD-02 · Trending now / Top-K leaderboard — reference-solution video

New 2026-12-01 in the six-chapter, C4-first format (GUIDELINES 2026-11-28): the design as one C4 container view that evolves
V1 → V4 through six interviewer challenges, every C4 picture from `../workspace.dsl` + `../views.json`, the technologies from
`../stack.json`, and the written design generated from the same sources as the video.

**Length:** pending render · 124 logical slides, 421 frames · 7,921 spoken words (candidate 79 %; estimated ≈ 67 min) · 1080p,
sidecar captions.
**Files (local, gitignored, after Phase 2):** `trending-leaderboard-reference.mp4`, `.srt` (upload to YouTube), `.vtt`.
**Written design:** [`../SD-02_Trending_Leaderboard_Reference_Design.md`](../SD-02_Trending_Leaderboard_Reference_Design.md) (generated).
**Recap sheet:** `../SD-02_Trending_now_Top_K_leaderboard_Recap_Sheet.pdf` (local) · previews `publish/recap-sheet.png`,
`publish/recap-sheet-back.png`. **Publish data:** `publish/meta.json` (the rest of the kit is written by Phase 2).

## Chapters

Times are pending render.

| Chapter | Words |
|---|---|
| 1 Prompt, questions and context | 1,340 |
| 2 Estimates | 428 |
| 3 API and data model | 415 |
| 4 Design, driven by challenges (V1 → V4) | 4,764 |
| 5 When you don't need all this | 206 |
| 6 Recap | 768 |

## Challenges

1. How counts expire as the window slides + mobile retries (correctness): 60 × 10-s circular ring buffer per title + 2-min
   RocksDB UUIDv7 dedup; push: 20-min late offline event or skewed clock → ±60-s server clamp and > 600-s drop so modulo 60
   never wraps.
2. 32 aggregator tasks with partial counts + a 20,000/s finale (correctness & hot key): 1-s local combiner on event-ID log,
   then shuffle deltas by title so counts sum completely before Top-K; push: raw count vs breakout velocity → V2 adds ClickHouse
   7-day baselines with a damped z-score.
3. Catalog expands from 100k shows to 50M UGC clips (the memory crux): options A–D; 60 × 10-s Count-Min Sketches (4 × 32,768 =
   30 MB/region) with cell-by-cell subtraction + Top-1,000 exact ring promotion; push: collision inflation → noise floor math,
   exact rings above rank 1,000, conservative update.
4. Top 10 across 200 metro regions + national Top 10 (the regional merge trap): dual-key combiner emit treating `NATIONAL` as
   virtual region 201 (+30.3 MB); push: hot metros & spoofed regions → shard by `(region, title_id)` and collector Geo-IP.
5. 1,000,000 reads/s at 9 p.m. + emergency rights takedowns (overload & safety): V3 adds Edge CDN (2-s max-age + SWR) in front
   of 1-s single-flight API pod polling of 201 immutable Top-25 blobs (400 KB RAM), filtering unplayable titles on read; push:
   simultaneous API rollout or Redis failover → static stability (`stale-if-error=60`, last-known-good RAM map).
6. How would you know it has silently gone stale? (observability): V4 adds the Freshness prober; public CDN `as_of` age SLI,
   pulsed synthetic `__canary__` show verifying both addition and +600-s subtraction, 1-min ClickHouse shadow recount, and
   symptom pairs; push: CDN/client staleness → probe public CDN URL + client `carousel_as_of` beacons.

## Rebuild

```bash
python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-02     # phase 1 gates, ~3 s, no TTS
python3 .claude/skills/reference-solution/scripts/ref_solution.py batch SD-02      # phase 2: MP4 + .srt/.vtt + publish kit
```

## QA done (2026-12-01, Phase 1)

- `ref_solution.py author SD-02`: ok (outline, diagrams, deck, Markdown, sheet, meta-check).
- c4-diagrams: 25 C4 views and 6 kit figures (31 SVGs); every label ≥ 18 px at 1080p.
- Layout gate: 125 slides, **0 failures**, no redraw warning; 14 density warnings (technology cards, graded table, options
  matrix, symptom pairs, stack and follow-ups tables).
- Recap sheet front and back generated cleanly (`sheet.py` gate ok).
- Phase 2 (pending terminal batch): MP4, sidecar captions, chapter timestamps, frame sampling, audio QA, thumbnail.

## Canon check

See `OUTLINE.md` § Canon check: read/write asymmetry, durable stream before aggregation, bucketed sliding-window ring expiry,
summing partial counts before Top-K, local hot-key combiner, size-K min-heap, exact rings vs windowed Count-Min Sketch + heavy
hitters, bounded over-count (`S3`), raw volume vs baseline velocity lift, regional + national Top-10 without merging truncated
lists, soft/hard TTLs without stampedes, and active staleness/expiry probing (`as_of` + pulsed canary) are all covered;
personalized feeds and video streaming CDN are dismissed aloud.
