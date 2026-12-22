# SD-102 · Reactive multi-platform object sync engine — reference-solution video

Six-chapter, C4-first, challenge-driven, **derivation-first** format at **spec 3.1** (2026-12-21): two deciding numbers
derived step by step with numbered LaTeX equations and the rest in one table; the sync protocol derived journey by journey and
field by field, then written formally (AsyncAPI 3.0, OpenAPI 3.1, request/response pairs); a staged physical model and a staged
lifecycle shown final in the recap; a mature V1 (one Kafka topic keyed by workspace, coalescing, held versions, client and server
rebase) and three interviewer challenges, the crux with its two closest runner-ups deep-dived before the pick. Every C4 picture
comes from `../workspace.dsl` + `../views.json`, every technology choice from `../stack.json`, and the written design is
generated from the same sources as the video.

Generic by design: no product or vendor sync engine is named; the numbers are this solution's own and illustrative.

**Length:** 97:13 (rendered 2026-12-22, 1080p, 12 chapters, 193 MB) · 150 slides, 652 frames · ≈ 11,600 spoken words,
inside 60–120 (the previous five-challenge cut was 96:15: the time saved by two fewer challenges went into the rebase, the formal
API and the feed reader). Words per chapter: 1 · 1,770 · 2 · 830 · 3 · 2,420 · 4 · 5,580 · 5 · 220 · 6 · 790.
**Files (local, gitignored):** `object-sync-engine-reference.mp4`, `.srt` (upload to YouTube), `.vtt`.
**Written design:** [`../SD-102_Object_Sync_Engine_Reference_Design.md`](../SD-102_Object_Sync_Engine_Reference_Design.md) (generated).
**Publish kit:** `publish/`. **Recap sheet:** `../sheet.json` → `ref_solution.py sheet SD-102`.
**Theory:** [`theory/14-local-first-sync.md`](../../../theory/14-local-first-sync.md) (new with this solution).

## Chapters

| Time | Chapter |
|---|---|
| 0:00 | 1 Prompt, questions and context |
| 14:14 | 2 Estimates |
| 20:56 | 3 API and data model |
| 21:19 | 3.1 Journeys → API |
| 35:59 | 3.2 Entities and names |
| 37:48 | 3.3 The physical model |
| 41:16 | 4 Design, driven by challenges |
| 1:01:34 | 4.1 Challenge 1: Removed, but still on the laptop |
| 1:16:08 | 4.2 Challenge 2: Deploy at 10 a.m. |
| 1:24:30 | 4.3 Challenge 3: How would you know a client is wrong? |
| 1:28:21 | 5 When you don't need all this |
| 1:30:09 | 6 Recap |

## V1 and the challenges

V1 already carries what chapter 2's two numbers force: partial sync by projection; 40 sync servers that each own ~6 of the
256 partitions of `ws.changes` (Debezium, key `ws_id`) and are routed to by workspace; the feed reader coalesces each object over
50 ms and the delta builder matches after-images against held versions in memory (put, patch with base, del; one frame per
session); nothing is buffered for an offline device (catch-up reads rows by version, tombstones kept 30 days); named mutators in
the server's order, with the client rebase and the server re-check explained step by step.

1. Removed, but still on the laptop (correctness, crux): access as data in the same partition, never coalesced; reach
   recomputed per held object through any home; one eviction per lost scope with a keep list, ahead of data; a scope version
   per member; push: offline since Monday → scope version in `hello`, purge before render, a key with a lifetime.
2. Deploy at 10 a.m. (operations): V2 splits brokers from stateless loaders behind an object cache; partitions
   handed over, both servers reading until the old one is empty; resume by cursor; 30-minute jittered drain; push: old app versions → schema N and N−2, reset keeps the queue.
3. How would you know a client is wrong? (observability): divergence audits against held versions, revocation canaries,
   lag on devices, rebase health; check the checker.

## Rebuild

```bash
python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-102        # gates, ~4 s, no TTS
python3 .claude/skills/reference-solution/scripts/ref_solution.py batch SD-102         # Phase 2: MP4 + .srt/.vtt + publish kit
```

## QA done (2026-12-21, review re-cut)

- `author` ok: outline, diagrams (22 C4 views, 58 SVGs), deck (151 slides, 0 failures; 16 density warnings on technology
  cards, the derivation slides (MathML counts as words) and tables, kept), Markdown generated and linted, sheet,
  social-check, meta-check.
- Looked at: the master container view, the physical ERD, the final lifecycle and its V1 delta, both derivation slides, the
  brief, the AsyncAPI and topology slides, the strip that was unstyled on old slide 83, the recap sheet front.
- Render ok (97:13, H.264 + AAC 1920×1080, 12 chapters, captions, layout gate), automated QA ok. Looked at the thumbnail and
  frames cut at 20:00, 45:00 and 71:40.

## Canon check

See `OUTLINE.md` § Canon check: local store and optimistic writes, partial sync by query, a change feed from the database
log with sequence numbers and its partition key, fan-out from after-images instead of re-query, minimal deltas, dedup across overlapping subscriptions,
client-allocated IDs, revocation as eviction, LWW vs server mutators and rebase, multi-tab coordination, reconnect storms
and schema skew are covered; data residency, new object types, exports, end-to-end encryption and the team split are follow-ups.
