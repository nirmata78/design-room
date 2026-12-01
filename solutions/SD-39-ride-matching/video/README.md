# SD-39 · Nearby drivers & ride matching — reference-solution video

**Re-cut 2026-11-30 in the 2026-11-28 format** (issue #5): six chapters, the design as one C4 container view that evolves
V1 → V4 through six interviewer challenges, every C4 picture from `../workspace.dsl` + `../views.json`, the technologies from
`../stack.json`, and the written design generated from the same sources as the video. The older ten-chapter compact cut
(2026-11-22, 60:47) is in git history.

**Length:** 64:18 · 126 logical slides, 422 frames · about 6,900 spoken words (candidate 80 %) · 1080p, sidecar captions. Over the 40–60 min target by four minutes (the soft upper end; GUIDELINES §3); kept, nothing worth cutting.
**Files (local, gitignored):** `ride-matching-reference.mp4`, `.srt` (upload to YouTube), `.vtt`.
**Written design:** [`../SD-39_Ride_Matching_Reference_Design.md`](../SD-39_Ride_Matching_Reference_Design.md) (generated).
**Recap sheet:** `../sheet.json` → `ref_solution.py sheet SD-39` (PDF local; previews in `publish/recap-sheet*.png`).
**Publish kit:** `publish/`.

## Chapters

| Time | Chapter |
|---|---|
| 0:00 | 1 Prompt, questions and context |
| 9:00 | 2 Estimates |
| 12:30 | 3 API and data model |
| 16:46 | 4 Design, driven by challenges (V1) |
| 20:08 | 4.1 Challenge 1: Two riders, one driver → V2 |
| 27:24 | 4.2 Challenge 2: The driver who vanishes |
| 33:58 | 4.3 Challenge 3: Boundaries and hot cells |
| 39:56 | 4.4 Challenge 4: A location shard dies |
| 45:34 | 4.5 Challenge 5: Nearest is not closest → V3 |
| 51:25 | 4.6 Challenge 6: “No drivers” next to idle drivers → V4 |
| 55:46 | 5 When you don't need all this |
| 57:28 | 6 Recap |

## Challenges

1. Two riders, one driver (correctness, the crux): V2 adds one matcher per city under an etcd lease; the claim is one fenced
   conditional `UPDATE` (available, version, epoch); options A–E; push: a PostgreSQL fail-over on New Year's Eve → synchronous standby, claims pause, never double-assign.
2. The driver who vanishes (failure recovery): matcher component view; 15 s offer expiry, 30 s lease renewed by stream reports,
   idempotent accept; push: the phone returns after 40 s → the row version wins.
3. Boundaries and hot cells (overload): location-index component view; H3 k-rings 1 → 3 to 20 candidates, resolution-9 split over
   300 drivers; push: a stadium exit → pickup-zone queue and a surge signal.
4. A location shard dies (failure recovery): soft state — refill from the next 4 s of reports, monotonic `seq`, 12 s expiry; push:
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

## QA done (2026-11-30, authoring)

- `ref_solution.py author SD-39`: outline, diagrams (c4-diagrams gate, ERD gate), deck, Markdown lint, sheet and meta-check all `ok`.
- Layout gate: 127 slides, **0 failures**, no redraw warning, 12 density warnings (technology cards ~100 words, the options and
  symptom-pair tables, the stack and follow-ups tables; kept, the tables are the content).
- Recap sheet front and back looked at as PNGs.
- Rendered 2026-11-30 with `ref_solution.py batch SD-39` in 9 min 17 s (526 new TTS sentences): H.264 + AAC, 1920 × 1080, 12 chapters,
  149 MB; automated caption and stream QA passed, one warning (64.3 min, outside 40–60).
- Not yet done: eight sampled frames, the pronunciation check on 20 excerpts, watching it end to end.

## Canon check

See `OUTLINE.md` § Canon check: geospatial cells as 1-D keys (geohash, quadtree, cube-quads, H3 compared), cell size and adaptive
density, boundary handling with k-rings, ephemeral locations kept out of durable storage, sharding by city, two-phase match with an
atomic claim, offer state machine with timeouts and leases, batch against greedy matching, road ETA against straight line, and the
next ride before drop-off are covered; surge pricing and cross-city matching are dismissed aloud.
