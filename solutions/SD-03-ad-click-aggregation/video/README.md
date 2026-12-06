# SD-03 · Ad click aggregation — reference-solution video

**Derivation-first re-cut (spec 3.0, 2026-12-05).** Six chapters. Every number is a causal chain, the API comes from one
journey per requirement, and the data model is built a column group at a time. The design is one C4 container view, V1 → V2 → V3,
driven by six interviewer challenges. This cut adds:

- two background primers: batch and stream jobs with Lambda and Kappa; event, server and processing time with watermarks;
- one-level-down sub-designs of the Kafka log (why 1,024 partitions, why key by event ID, acks=all, why `min.insync.replicas` = 2,
  a zone loss mid-write, Kafka against Pub/Sub and Kinesis) and of the Iceberg lake (layers, a commit as a pointer swap,
  pinned snapshots);
- the Flink pipeline from three angles (components, the parallel job graph with its two shuffles, checkpoints), plus Flink batch
  mode for the billing run;
- four deep-dived runner-ups: Lambda, Kappa, Redis `SET NX` and Kafka exactly-once.

Every C4 picture comes from `../workspace.dsl` + `../views.json`. The written design is generated from the same sources.

**Length:** 2:13:09 · 200 logical slides, 862 frames · 15,084 spoken words · 1080p, sidecar captions. Above the 60–120 min
typical range on purpose: the brief asked for the Kafka, Iceberg, Flink, Lambda/Kappa and watermark deep dives (hard limit 300).
**Files (local, gitignored):** `ad-click-aggregation-reference.mp4`, `.srt` (upload to YouTube), `.vtt`.
**Written design:** [`../SD-03_Ad_Click_Aggregation_Reference_Design.md`](../SD-03_Ad_Click_Aggregation_Reference_Design.md) (generated).
**Theory:** [`theory/15-stream-processing-time.md`](../../../theory/15-stream-processing-time.md). **Publish kit:** `publish/`.

## Chapters

| Time | Chapter |
|---|---|
| 0:00 | 1 Prompt, questions and context |
| 19:00 | 2 Estimates |
| 29:24 | 3 API and data model |
| 29:46 | 3.1 Journeys → API |
| 37:42 | 3.2 Entities and names |
| 39:33 | 3.3 The physical model |
| 41:45 | 4 Design, driven by challenges |
| 59:35 | 4.1 Challenge 1: An hour is too late |
| 1:20:15 | 4.2 Challenge 2: The same click, three times |
| 1:34:12 | 4.3 Challenge 3: Yesterday's events at 6 a.m. |
| 1:46:38 | 4.4 Challenge 4: One ad at 2 million a second |
| 1:52:33 | 4.5 Challenge 5: Fraud after the invoice |
| 2:00:33 | 4.6 Challenge 6: “Your numbers are 3 % high” |
| 2:05:15 | 5 When you don't need all this |
| 2:06:49 | 6 Recap |

## Challenges

1. **An hour is too late** (freshness). Options A–E. R1 Lambda breaks when its two codebases drift on the dedup rule
   ($375 M/month at stake). R2 Kappa breaks on 69 TB of 48-hour state, on late events after a window closes and on
   reproducibility. The pick is one aggregation, run twice. V2 adds the live aggregator and the live store. The Flink sub-design
   follows: components, job graph, checkpoint barriers, and batch mode with one billing run as a sequence.
2. **The same click, three times** (the crux). R3 Redis `SET NX` loses a click on a restore, because Redis sits outside the
   checkpoint. R4 Kafka exactly-once cannot see a phone's retry through another collector. The pick is an event ID minted at the
   source plus checkpointed keyed state. The push, a four-hour replay, is answered by replacing rows by key and version.
3. **Yesterday's events at 6 a.m.** (time). The three clocks; the clamp rule (−72 h … +5 min against server time); the watermark
   as the minimum over inputs of latest − 2 min; idle inputs; three horizons (2 min, 1 h, 48 h). The push covers a quiet
   partition and a bad SDK clock.
4. **One ad at 2 million a second** (overload). Combine per subtask, merge 512 partials, shard rows summed on read.
5. **Fraud after the invoice** (correctness). V3 adds the fraud system's invalidations. Versions and adjustment lines; nothing
   billed is edited.
6. **“Your numbers are 3 % high”** (observability). A reconciler in the billing job: conservation per hop, live against final,
   canaries.

## Rebuild

```bash
python3 .claude/skills/reference-solution/scripts/ref_solution.py up SD-03          # audit, gates, queue the render
python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-03      # the authoring gate only (~4 s)
```

## QA done (2026-12-05)

- `author SD-03`: ok. Outline (derivation-first sections), diagrams (33 C4 views, 85 SVGs), deck, Markdown, recap sheet, social
  card data and publish data all pass.
- Layout gate: 201 slides, **0 failures**, 0 redraw warnings, 17 density warnings (estimate slides, technology cards and
  vocabulary tables, 96–135 words; kept, the tables are the content).
- Reveal markers: every unit of every slide is placed (`REVEAL_REPORT=1`).
- Figures checked as rendered PNGs: the primers, log partitions, Iceberg layers, the Flink job graph, the clamp, horizons, the
  budget bar and the staged ERD.
- Recap sheet: front and back checked as PNGs.
- Render (2026-12-05, detached worker, x264): H.264 + AAC, 1920 × 1080, 133.1 min, 15 chapters, no subtitle stream;
  `.srt`/`.vtt` checked by the worker. QA warning: 133.1 min is outside the 60–120 target (intended, see Length).
- Thumbnail and six frames sampled across the length (primer B mid-reveal, the min-ISR table, mechanism 1, runner-up R3's
  break sequence, mechanism 3, the billing-job recap): no clipping, no empty rows.
- Whisper (`check_audio.py`, 6 × 60 s excerpts): confidence −0.21 to −0.26; only homophones (“Marz”/“mars”) and the
  intended “dee-dupe”. Not watched end to end by a person.

## Canon check

See `OUTLINE.md` § Canon check. Covered: the durable log (with its partition, key and ISR arithmetic), idempotency keys minted at
the source, event time with clamping and watermarks, Lambda against Kappa (both deep-dived), exactly-once unpacked (engine state,
Kafka EOS, the edge), hot keys and two-stage aggregation, Iceberg snapshots for reproducible billing, reconciliation, and
retroactive invalidation as versions. HyperLogLog and repartitioning are recap follow-ups. Fraud detection, ad serving and budget
pacing are dismissed aloud.
