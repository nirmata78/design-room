# SD-101 · Universal reporting: permission-aware dashboards — reference-solution video

Six-chapter, C4-first, challenge-driven, **derivation-first** format (GUIDELINES 2026-12-01, issue #18): estimates as causal
chains, the API derived journey by journey and field by field, a staged physical model, and the crux's two closest runner-ups
deep-dived before the pick. The design starts as one C4 container view (V1) and
evolves to V4 through six interviewer challenges; every C4 picture comes from `../workspace.dsl` + `../views.json`, every
technology choice from `../stack.json`, and the written design is generated from the same sources as the video.

Built from an author-supplied blueprint (an Asana-style "universal reporting" round), used as suggestions only: the numbers
are this solution's own, illustrative, and company-specific team names and offices are generalised.

**Length:** pending render (re-cut 2026-12-04; the previous 68:46 render is stale) · 169 logical slides, 655 frames ·
≈ 11,760 spoken words (candidate 86 %), estimated ≈ 99 min, inside 60–120. The extra time over the 2026-11-28 cut is
derivation: the primer, seven causal-chain estimates, five journeys with field-by-field contracts, and runner-ups R1 and R2.
**Files (local, gitignored):** `universal-reporting-reference.mp4`, `.srt` (upload to YouTube), `.vtt`.
**Written design:** [`../SD-101_Universal_Reporting_Reference_Design.md`](../SD-101_Universal_Reporting_Reference_Design.md) (generated).
**Publish kit:** `publish/`. **Recap sheet:** `../sheet.json` → `ref_solution.py sheet SD-101`.

## Chapters

Times pending render.

1 Prompt, questions and context (with the change-capture primer) · 2 Estimates · 3 API and data model (3.1 journeys → API,
3.2 entities and names, 3.3 physical) · 4 Design, driven by challenges (V1) · 4.1 Same dashboard, two VPs (crux; runner-ups R1
visible-ID list, R2 row-level security) · 4.2 Monday, 9 a.m. → V2 · 4.3 One task, three projects · 4.4 I moved it; the chart
didn't → V3 · 4.5 Ask it in English → V4 · 4.6 How would you know it leaked? · 5 When you don't need all this · 6 Recap

## Challenges

1. Same dashboard, two VPs (correctness, crux): the viewer's scope compiled into the WHERE clause (org-visible, teams,
   private projects, own tasks: ~3 KB); push: access removed while open → versioned scope, fingerprint in every key.
2. Monday, 9 a.m. (overload): V2 adds a result cache keyed by org + spec + scope fingerprint + epoch; options A–D;
   single-flight; cost guard, per-org caps, separate pools; push: epoch churn → per-project epochs, 15 s org buckets, labelled.
3. One task, three projects (correctness): a task stored once, homes as memberships, distinct counts; the drill-down is the
   same predicate; push: "open on 1 October?" → validity intervals, not 3.7 T rows of snapshots.
4. I moved it; the chart didn't (freshness): V3 adds the live hub; epochs pushed, clients refetch with `min_epoch`
   (read-your-writes); push: a herd of 3,000 refetches → coalesce, jitter, single-flight.
5. Ask it in English (the curveball): V4 adds the chart assistant; the model emits a validated spec, never SQL, and runs
   through the same engine; push: prompt injection in a task name → no authority to lose.
6. How would you know it leaked? (observability): leak canaries inside and outside, shadow re-checks against the permission
   service, invariant tests in CI, change-capture lag and cross-store counts.

## Rebuild

```bash
python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-101        # gates, ~3 s, no TTS
python3 .claude/skills/reference-solution/scripts/ref_solution.py batch SD-101         # Phase 2: MP4 + .srt/.vtt + publish kit
```

## QA done (2026-12-04, authoring)

- c4-diagrams: 25 C4 views (context, master, alternate, two component views, derived versions, zooms, recap); every label ≥ 18 px.
- Layout gate: 124 slides, 0 failures, 0 redraw warnings; density warnings on the technology cards and the follow-ups table (kept).
- Markdown generated and linted; recap sheet front and back rendered and read.
- Re-cut 2026-12-04 (derivation-first): `author` ok — outline, diagrams (27 C4 views, 59 SVGs), deck (170 slides, 0 failures,
  14 density warnings on tech cards and tables), Markdown, sheet, social-check, meta-check, all clean. Social card rendered and
  three phases looked at; recap sheet front looked at.
- Phase 2 pending: the 2026-12-04 render of the previous cut (68:46) is stale; re-render, then frame sampling and a pronunciation pass.

## Canon check

See `OUTLINE.md` § Canon check: OLTP/analytics split via CDC, permission-aware aggregation and cache keys, multi-tenant cost
isolation, the declarative spec as a platform, multi-homing, drill-down consistency, custom fields by ID, history as
intervals, reactivity vs herds, NL → spec, leak SLOs are covered; data residency, mobile offline and exports are follow-ups.
