# SD-11 · Photo & video sharing (Instagram-like) — reference-solution video

New 2026-11-29 in the six-chapter, C4-first format (GUIDELINES 2026-11-28): the design as one C4 container view that evolves
through six interviewer challenges, every C4 picture from `../workspace.dsl` + `../views.json`, and the written design generated
from the same sources as the video.

**Length:** pending render · 117 logical slides, 413 frames · 7,283 spoken words (candidate 81 %; estimated ≈ 61 min) · 1080p,
sidecar captions.
**Files (local, gitignored, after Phase 2):** `photo-sharing-reference.mp4`, `.srt` (upload to YouTube), `.vtt`.
**Written design:** [`../SD-11_Photo_Sharing_Reference_Design.md`](../SD-11_Photo_Sharing_Reference_Design.md) (generated).
**Recap sheet:** `../SD-11_Photo_video_sharing_Instagram_like_Recap_Sheet.pdf` (local) · previews `publish/recap-sheet.png`,
`publish/recap-sheet-back.png`. **Publish data:** `publish/meta.json` (the rest of the kit is written by Phase 2).

## Chapters

Times are pending render.

| Chapter | Words |
|---|---|
| 1 Prompt, questions and context | 1,048 |
| 2 Estimates | 453 |
| 3 API and data model | 497 |
| 4 Design, driven by challenges (V1 → V4) | 4,448 |
| 5 When you don't need all this | 189 |
| 6 Recap | 648 |

## Challenges

1. Thirty photos on a slow phone (egress, liveness): sizes made off a log and published on ready; V2 adds media events, image
   workers and the downstream consumers; options A–E; push: "they open it at once" → the local copy and `seq-publish`.
2. A train, a tunnel, three retries (correctness, the crux): an idempotent resumable upload session (unique on owner and client
   key, conditional finalize); push: a crash between commit and publish → the outbox, redo-safe keys, a lifecycle rule for orphans.
3. Four hours behind on New Year's Eve (overload, recovery): a fast lane with only what publishing needs, AVIF in a bulk lane,
   scale on the oldest job's age; V3 adds the image origin that resizes on a miss; push: a decompression bomb → header check,
   retry topic, dead letter, failed state.
4. The storage bill in year three (cost): originals cold at 30 days ($12.8 M → $4.1 M a month by year five, illustrative), AVIF
   for the big sizes; push: AVIF for 110 B old photos → lazily at the origin.
5. Deleted, but still on the CDN (privacy safety): tombstone + outbox, purge by surrogate key on both CDNs, 410 at the origin,
   token rotation for private; push: a missed purge → a prober and a 7-day edge ceiling; the honest limit of browser caches.
6. Grey squares, green dashboards (observability): V4 adds the image prober; device beacons as the SLI, canaries per format,
   conservation from finalize to publish; symptom pairs; push: canaries that pass while users fail.

## Rebuild

```bash
python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-11     # phase 1 gates, ~3 s, no TTS
python3 .claude/skills/reference-solution/scripts/ref_solution.py batch SD-11      # phase 2: MP4 + .srt/.vtt + publish kit
```

## QA done (2026-11-29, Phase 1)

- `ref_solution.py author SD-11`: ok (outline, diagrams, deck, Markdown, sheet, meta-check).
- c4-diagrams: 23 C4 views and 8 kit figures (31 SVGs); every label ≥ 18 px at 1080p. Master, `comp-api`, `comp-origin` and V1
  looked at as PNGs.
- Layout gate: 118 slides, **0 failures**, no redraw warning; 12 density warnings (the seven technology cards at 119–138
  words, the graded table, the options matrix, two fix-card slides and the follow-ups: kept, the tables are the content).
- Recap sheet front and back looked at; diagrams ≥ 5.27 pt as printed.
- Phase 2 (not run): the MP4, captions, chapter times, frame sampling, pronunciation pass, thumbnail.

## Canon check

See `OUTLINE.md` § Canon check: blob/metadata split, pre-signed direct upload, async derivatives off a queue, what the user
sees before the sizes exist, CDN cache keys and a hit-ratio target, the storage number driving a decision, lifecycle tiering,
idempotent upload, sharded metadata with an ID scheme, precompute against on-demand, a transcode backlog and the biggest cost
line are covered; EXIF location stripping is on the workers card; the news feed (SD-08) and moderation models are dismissed
aloud; video is a follow-up.
