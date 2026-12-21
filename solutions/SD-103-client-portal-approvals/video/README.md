# SD-103 · External client portal with deliverable approvals — reference-solution video

Six-chapter, C4-first, challenge-driven, **derivation-first** format (GUIDELINES 2026-12-01): estimates as causal chains,
the portal API derived journey by journey and field by field, a staged physical model, and the crux's two closest
runner-ups deep-dived before the pick. The design starts as one C4 container view (V1) and evolves to V4 through six
interviewer challenges; every C4 picture comes from `../workspace.dsl` + `../views.json`, every technology choice from
`../stack.json`, and the written design is generated from the same sources as the video.

Generic by design: no product or vendor is named as the system being designed; the numbers are this solution's own and illustrative.

**Length:** 95:39 (rendered 2026-12-16, 1080p, 15 chapters) · 170 slides, 659 frames · ≈ 11,300 spoken words (≈ 95 min estimated).
Words per chapter: 1 · 1,490 · 2 · 1,120 · 3 · 1,440 · 4 · 6,330 · 5 · 190 · 6 · 690.
**Files (local, gitignored):** `client-portal-approvals-reference.mp4`, `.srt`, `.vtt`.
**Written design:** [`../SD-103_Client_Portal_Approvals_Reference_Design.md`](../SD-103_Client_Portal_Approvals_Reference_Design.md) (generated).
**Publish kit:** `publish/`. **Recap sheet:** `../sheet.json` → `ref_solution.py sheet SD-103`.
**Cue sheet:** `questions/C-storage-data-consistency.md` (SD-103).

## Chapters

| 0:00 | 1 Prompt · 12:31 2 Estimates · 21:29 3 API and data model (21:52 journeys, 29:28 entities, 31:23 physical) · 33:54 4 Design (V1) |
|---|---|
| 36:50 · 49:43 · 1:01:01 · 1:07:37 · 1:15:30 · 1:23:32 | Challenges 1–6 |
| 1:27:52 · 1:29:28 | 5 Alternate · 6 Recap |


1. Prompt, questions and context (primer: a projection and a receipt)
2. Estimates (seven causal chains; the crux: 1.7 M internal comments one call away)
3. API and data model (five journeys → API; entities and names; the physical model in three steps)
4. Design, driven by challenges (V1 → V4)
5. When you don't need all this (a weekly PDF and an e-signature tool; crossover ≈ 20 clients per agency)
6. Recap

## Challenges

1. An internal comment reached the client (crux): a guest principal accepted only by the portal API, one deny-by-default
   projector for every client channel; runner-ups R1 portal copy database, R2 guest checks per endpoint; push: the
   follower email → V2.
2. Approved the old version (race): compare-and-set on the version hash into an insert-only ledger, 409 superseded;
   runner-up R3 lock during review; push: offline approval fails closed.
3. The contact left on Friday: a guest epoch checked per request and pushed on a priority lane; push: a forwarded
   magic link (single use, bound, step-up for decisions).
4. 160 TB a month of files: pre-signed URLs, quarantine, scanner release; push: a re-flagged file → V3.
5. Monday 9 a.m., and the timestamps move: change capture → project → hash → push, 2 s coalescing; push: a 10,000-task
   automation → V4.
6. How would you know you leaked? Canary tokens on every channel, projection contract tests, ledger chain verification,
   revocation canaries; push: check the checker.

## Rebuild

```bash
python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-103   # gates, no TTS
python3 .claude/skills/reference-solution/scripts/ref_solution.py up SD-103       # queue the render
```

## QA done

`author` ok: outline, diagrams (25 C4 views, 63 SVGs), deck (171 slides, 0 layout failures, 12 density warnings),
markdown, sheet (smallest diagram label 5.11 pt), social-check, meta-check. Reveal report: 0 mismatches.
Rendered-video QA: the render worker's checks passed (H.264/AAC 1080p, 15 chapters, captions); thumbnail and sampled frames inspected.

## Canon check

Generic agency/client scenario; every figure derives from the scale line in chapter 1 and is labelled illustrative.
