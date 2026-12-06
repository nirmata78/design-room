# SD-102 · Reactive multi-platform object sync engine — reference-solution video

Six-chapter, C4-first, challenge-driven, **derivation-first** format (GUIDELINES 2026-12-01, issue #18): estimates as causal
chains, the sync protocol derived journey by journey and field by field, a staged physical model, and the crux's two closest
runner-ups deep-dived before the pick. The design starts as one C4 container view (V1) and evolves to V3 through five
interviewer challenges; every C4 picture comes from `../workspace.dsl` + `../views.json`, every technology choice from
`../stack.json`, and the written design is generated from the same sources as the video.

Generic by design: no product or vendor sync engine is named; the numbers are this solution's own and illustrative.

**Length:** 96:15 (rendered 2026-12-05, 1080p, 14 chapters, 202 MB) · 161 slides, 644 frames · ≈ 11,400 spoken words
(candidate 87 %), inside 60–120. Words per chapter: 1 · 1,640 · 2 · 1,230 · 3 · 1,670 · 4 · 5,870 · 5 · 210 · 6 · 760.
**Files (local, gitignored):** `object-sync-engine-reference.mp4`, `.srt` (upload to YouTube), `.vtt`.
**Written design:** [`../SD-102_Object_Sync_Engine_Reference_Design.md`](../SD-102_Object_Sync_Engine_Reference_Design.md) (generated).
**Publish kit:** `publish/`. **Recap sheet:** `../sheet.json` → `ref_solution.py sheet SD-102`.
**Theory:** [`theory/14-local-first-sync.md`](../../../theory/14-local-first-sync.md) (new with this solution).

## Chapters

| Time | Chapter |
|---|---|
| 0:00 | 1 Prompt, questions and context (with the local-first primer: overlay, ordered feed and cursor) |
| 13:26 | 2 Estimates |
| 23:24 | 3 API and data model |
| 23:47 | 3.1 Journeys → API |
| 32:44 | 3.2 Entities and names |
| 34:33 | 3.3 The physical model |
| 37:18 | 4 Design, driven by challenges (V1) |
| 41:20 | 4.1 Removed, but still on the laptop (crux; runner-ups R1 lease on local data, R2 resync every affected session) |
| 56:20 | 4.2 10,000 tasks, 5,000 screens → V2 |
| 1:05:23 | 4.3 Five days offline, fifty edits |
| 1:15:37 | 4.4 Deploy at 10 a.m. → V3 |
| 1:23:05 | 4.5 How would you know a client is wrong? |
| 1:27:40 | 5 When you don't need all this |
| 1:29:25 | 6 Recap |

## Challenges

1. Removed, but still on the laptop (correctness, crux): access as data in the same ordered feed; reach recomputed per held
   object through any home; one eviction per lost scope with a keep list, on a lane ahead of data; push: offline since
   Monday → scope version in `hello`, purge before render, a key with a lifetime as the honest offline limit.
2. 10,000 tasks, 5,000 screens (fan-out): V2 adds the invalidator; after-images, 50 ms coalescing, in-memory match by
   project, field patches, one frame per session; push: an access change during the burst → access lane, per-workspace
   budgets, a shed order.
3. Five days offline, fifty edits (conflicts): named mutators run once per (client, mutation ID) in the server's order;
   the client rebases; rejections shown; push: six tabs → one leader tab (Web Locks, BroadcastChannel).
4. Deploy at 10 a.m. (operations): V3 splits brokers from stateless loaders behind an object cache; resume by cursor;
   30-minute jittered drain; push: old app versions → schema N and N−2, reset past that, pending queue kept.
5. How would you know a client is wrong? (observability): divergence audits by subscription hash, revocation canaries,
   lag on devices, rebase health; check the checker.

## Rebuild

```bash
python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-102        # gates, ~4 s, no TTS
python3 .claude/skills/reference-solution/scripts/ref_solution.py batch SD-102         # Phase 2: MP4 + .srt/.vtt + publish kit
```

## QA done (2026-12-05, authoring)

- `author` ok: outline, diagrams (27 C4 views, 60 SVGs), deck (162 slides, 0 failures, 0 redraw warnings, 15 density
  warnings on technology cards, estimates and tables, kept), Markdown generated and linted, sheet, social-check, meta-check.
- Looked at: the master container view, comp-sync, comp-client, the alternate, the physical ERD, one sequence, both sides of
  the recap sheet.
- Render ok, automated QA ok with no warnings (H.264 + AAC 1920×1080, 14 chapters, captions, layout gate).
- Looked at: the thumbnail, the social card GIF (one frame), 17 frames cut from the MP4 (reveals complete).
- Audio: `check_audio.py` on three 90 s excerpts (0:30, 41:40, 56:40): match 89–94 %; the differences read as
  transcriber noise (disk/disc, spoken letters), so no pronunciation entry was added. Not listened to by a person.

## Canon check

See `OUTLINE.md` § Canon check: local store and optimistic writes, partial sync by query, a change feed from the database
log with sequence numbers, invalidation instead of re-query, minimal deltas, dedup across overlapping subscriptions,
client-allocated IDs, revocation as eviction, LWW vs server mutators and rebase, multi-tab coordination, reconnect storms
and schema skew are covered; data residency, new object types, exports, end-to-end encryption and the team split are follow-ups.
