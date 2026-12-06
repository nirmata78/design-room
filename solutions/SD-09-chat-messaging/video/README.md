# SD-09 · Chat / messaging (1:1 and groups) — reference-solution video

**Format:** derivation-first (spec 3.0, six chapters, C4-first) · **Target level:** Staff L6/L7 (EM layer as follow-up + recap sheet ops)
**Length:** 92.2 min (5,533 s · 141 logical slides · 558 frames · 9,623 spoken words · 202 MB) · **MP4:** `chat-messaging-reference.mp4` (local only, gitignored)

## Chapters

| Time | Chapter |
|---:|---|
| 0:00 | 1 Prompt, questions and context |
| 13:30 | 2 Estimates |
| 23:58 | 3 API and data model |
| 24:23 | 3.1 Journeys → API |
| 31:53 | 3.2 Entities and names |
| 34:15 | 3.3 Physical model |
| 36:52 | 4 Design, driven by challenges |
| 40:52 | 4.1 Challenge 1: Ordering, races, and the lost ACK (Crux: R1 Snowflake, R2 Redis `INCR`, Multi-Raft + dedup, `comp-msg`) |
| 56:21 | 4.2 Challenge 2: Group fan-out, offline sync, and Edit/Delete (V1 → V2: Kafka + Delivery workers `comp-dlv` + `inbox_index`) |
| 1:04:54 | 4.3 Challenge 3: The million-receipt trap (V2 → V3: cumulative cursors, Receipt & sync svc, aggregation > 50) |
| 1:11:21 | 4.4 Challenge 4: A gateway dies with 500,000 connections (60 s jitter, TLS 1.3 resumption, token-bucket SYNC, `GOAWAY`) |
| 1:16:51 | 4.5 Challenge 5: How would you know it is broken? (V3 → V4: synthetic E2E probes, symptom pairs, 2-of-3 quorum) |
| 1:22:42 | 5 When you don't need all this (`alt`: single Go service + PostgreSQL primary, crossover ~20–50 k msg/s or ~500 k sockets) |
| 1:24:25 | 6 Recap (badged V4, `recap-msg`, `recap-dlv`, full physical ERD, stack, 5 mistakes, 5 follow-ups, close) |

## Rebuild

```bash
python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-09
python3 .claude/skills/reference-solution/scripts/ref_solution.py up SD-09
```

## QA & canon check

- **Authoring gate (`author SD-09`):** PASS (outline, 24 C4 views / 49 SVGs, 142 slides / 0 layout failures, 17,110-word Markdown, 2-sided A4 recap sheet, animated social card, meta-check 0 warnings)
- **Render & audio QA:** PASS (H.264 + AAC, 1920×1080, 14 chapters, 92.2 min, `.srt`/`.vtt` verified, no subtitle stream, sample frames & audio checked)
- **Canon check:** all 13 standard points from `questions/B-social-feed-content.md` covered (see `OUTLINE.md`)
