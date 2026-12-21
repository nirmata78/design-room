# SD-104 · Work-graph inbox & activity notifications — reference-solution video

Six-chapter, C4-first, challenge-driven, **derivation-first** format, as a deliberate **short cut (40–50 min)**: five
causal-chain estimates, three journeys → API field by field, a staged physical model, and the crux's closest runner-up
deep-dived before the pick. The design starts as one C4 container view (V1) and evolves to V3 through four interviewer
challenges; every C4 picture comes from `../workspace.dsl` + `../views.json`, every technology choice from `../stack.json`,
and the written design is generated from the same sources as the video. **What was cut and how to expand it:
[`../CUTS.md`](../CUTS.md).** The complement of SD-12 (the delivery platform): this one is the inbox as a product.

Generic by design: no product or vendor is named as the system being designed; the numbers are this solution's own and illustrative.

**Length:** 50:30 (rendered 2026-12-21) · 112 slides, 429 frames · ≈ 5,860 spoken words (≈ 49 min estimated).
Words per chapter: 1 · 840 · 2 · 610 · 3 · 750 · 4 · 2,980 · 5 · 150 · 6 · 520.
**Files (local, gitignored):** `work-graph-inbox-reference.mp4`, `.srt`, `.vtt`.
**Written design:** [`../SD-104_Work_Graph_Inbox_Reference_Design.md`](../SD-104_Work_Graph_Inbox_Reference_Design.md) (generated).
**Publish kit:** `publish/`. **Recap sheet:** `../sheet.json` → `ref_solution.py sheet SD-104`.
**Cue sheet:** `questions/B-social-feed-content.md` (SD-104).

## Chapters

0:00 · 7:01 · 12:06 (3.1 12:20 · 3.2 16:13 · 3.3 17:20) · 18:49 (C1 21:15 · C2 29:28 · C3 35:40 · C4 41:37) · 44:24 · 45:40

1. Prompt, questions and context (scale line, 4 clarifying questions, 4 properties)
2. Estimates (five causal chains: 15 k items/s, 8 → 1, 150 races/s, 35 k badge reads/s, the 3 s mention budget)
3. API and data model (three journeys → the change-log event, GET inbox, POST read; entities; the physical model in three steps)
4. Design, driven by challenges (V1 → V3)
5. When you don't need all this (one table and a delayed job; crossover ≈ 1 k items/s, 2 k badge reads/s)
6. Recap

## Challenges

1. Eight edits, eight buzzes (crux, race): re-key by recipient, one writer per user, one open story per (user, task) for
   90 s with urgent bypass; runner-up R1 fold on read; push: a 10,000-task rule and a mention (fold per run, lanes) → V2.
2. Reading on the laptop, the phone buzzes: ranking into urgent / normal / digest; the push decided at send time
   (presence, still unread); unread count and sequence synced, silent push; push: an offline phone reconciles by sequence → V3.
3. Removed, then buzzed: access re-checked at send, fail closed; removal as an item on the user's partition retracts open,
   held and delivered stories; push: minimal lock-screen previews and the honest limit.
4. All green, and mentions are late: conservation of outcomes, a canary mention, pushes per user per day, badge drift.

## Rebuild

```bash
python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-104   # gates, no TTS
python3 .claude/skills/reference-solution/scripts/ref_solution.py up SD-104       # queue the render
```

## QA done

`author` ok: outline, diagrams (17 C4 views, 41 SVGs), deck (113 frames-pages checked, 0 layout failures, 6 density
warnings), markdown, sheet, social-check (2 edge-label graze warnings), meta-check. Reveal report: 0 mismatches. Render QA: H.264 + AAC 1080p, 13 chapters, captions; one warning, 50.5 min is below the skill's 60–120 range, which is intended for this short cut.

## Canon check

See `OUTLINE.md` → *Canon check*: async generation, recipients minus the actor, idempotent events, coalescing, lanes,
preferences and quiet hours, multi-device read sync, permission re-check at send, observability beyond queue health are
covered; delivery receipts and vendor failover are dismissed aloud as SD-12's scope.
