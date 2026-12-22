# Migrations — how an older solution reaches the current spec

The machine registry is `VERSION.json`; the detectors are in `kit/audit.py`; the recipes are below, one `### <ID>` per
capability. `tests/test_version_sync.py` fails when the three drift. One solution: `ref_solution.py up SD-NN` does what its tier
needs. To read the gaps without changing anything: `python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN --recipes`.

| Tier | Meaning | Who |
|---|---|---|
| `RECUT_AUTHOR` | a capability that needs new structure is missing | AI agent, then `up` |
| `PATCH_AUTHOR` | a surgical, local gap | AI agent, then `up` |
| `RENDER_ONLY` | sources are current; an output or the video is stale | `up` alone: no AI tokens |
| `UP_TO_DATE` | nothing to do | — |

## Changelog

- **spec 1.0** (2026-11-22..25): ten chapters, a per-solution `src/dsl.py`, hand-placed `c4svg` (PlantUML in SD-59). Before it (`0.x`): mock-round videos from the `system-design-video` skill.
- **spec 2.0** (2026-11-28, issue #5): six chapters, C4-first, challenge-driven, one `workspace.dsl`.
- **spec 2.1** (2026-11-29, issue #17): two-sided A4 recap sheet; component views badged in the recap.
- **spec 3.0** (2026-12-01..05, issue #18): derivation first, prerequisite primers, sheet v2 recall and ops, animated social card.
- **engine 2.2** (2026-12-05, issue #21): build receipts, fleet audit, gap-driven upgrades, YouTube lifecycle.
- **spec 3.1 · engine 2.3** (2026-12-21, SD-102 review): one or two deciding numbers derived with numbered LaTeX equations (`derive()`) and the rest in one table (`brief()`); the contract stated formally (`spec()`: OpenAPI / AsyncAPI / protobuf) with request/response pairs (`wire()`); a lifecycle that grows is one staged `States(stages=…)`, shown as deltas and final in the recap; a mature V1 and 3–4 challenges; every log or queue with its topology (`ST.topology()`). Kit: `strip()` accepts the colour names `red`/`grn`/`blu`/`amb` as aliases and refuses an unknown kind (an unknown kind rendered unstyled: SD-102's slide 83); `statesvg` stages, NEW marking and self-loops; the sheet holds 3 challenges.

## Skill Evolution Protocol

When feedback changes the standard, one commit does all of it:

1. `GUIDELINES.md` (and `SKILL.md` if the workflow changes): state the rule.
2. Decide what it invalidates. Kit rendering change only → nothing to register: the subsystem hashes mark the outputs stale (`RENDER_ONLY`). A change the hashes cannot see → bump `engine_version`.
3. A rule solutions must newly satisfy → add a capability to `VERSION.json` (`since_spec`, `tier` patch or recut, `affects`, `files_touched`, `summary`) and bump `spec_version`; update the version named in `SKILL.md` and `GUIDELINES.md`.
4. Add its detector to `kit/audit.py` (`@detector("<ID>")`) and its `### <ID>` recipe here.
5. Add a failing fixture to `tests/test_audit.py`; run `pdf-kit/.venv/bin/python -m pytest .claude/skills/reference-solution/tests`.
6. `python3 .claude/skills/reference-solution/scripts/ref_solution.py audit --all --table`: check the new classification, then propagate: `refresh-assets --stale`, `batch --stale-render`, `scripts/upgrade_fleet.sh`.

## Capability Recipes

### C01_SIX_CHAPTER_WORKSPACE

**When it fails.** `workspace.dsl`, `views.json`, `stack.json`, the outline or `video/src/gen.py` is missing, or per-solution `src/dsl.py`, `src/stack.py` or `video/diagrams/` remain.

**Files to read.** `SKILL.md`, `GUIDELINES.md`, GUIDELINES §3 and §7.4, SD-03 (`workspace.dsl`, `views.json`, `video/src/`), the cue sheet.

**Procedure.** Re-cut the solution (SKILL.md steps 0–7).

*`6ch-c4` → `derivation-first` re-cut:* keep the core model in `workspace.dsl` and the base data of `sheet.json`, `social.json` and `publish/meta.json`; rewrite `video/OUTLINE.md`, `video/src/ch1.py`–`ch4.py`, stage `video/diagrams.py` and add the runner-up views to `views.json`.
*`10ch-legacy` / `mock-legacy` re-cut:* do not start from the old script. Write a new outline, `workspace.dsl`, `views.json`, `stack.json` and `video/src/` on the kit's `dsl.py` (SKILL.md step 0, "Re-cut"), map the old material into challenges, and delete `video/src/dsl.py`, the local `stack.py`, `video/diagrams/` and PlantUML. Git keeps the old version.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-NN && python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN --recipes`

### C02_DERIVATION_SPEC_OPT_IN

**When it fails.** The outline or `gen.py` does not declare the derivation-first format.

**Files to read.** GUIDELINES §3.3–§3.7, `templates/outline.template.md`, SD-101 (`video/OUTLINE.md`, `video/src/gen.py`).

**Procedure.** Add `Format: derivation-first` and the sections Causal chain, 3.1 Journeys, 3.2 Entities, 3.3 Physical, Runner-ups to the outline; set `spec_version="3.0"` in `dsl.META.update(...)` (it implies `format="derivation-first"`). Turning it on enables the derivation gates, so C03–C08 are done in the same pass.

*`6ch-c4` → `derivation-first` re-cut:* keep the core model in `workspace.dsl` and the base data of `sheet.json`, `social.json` and `publish/meta.json`; rewrite `video/OUTLINE.md`, `video/src/ch1.py`–`ch4.py`, stage `video/diagrams.py` and add the runner-up views to `views.json`.
*`10ch-legacy` / `mock-legacy` re-cut:* do not start from the old script. Write a new outline, `workspace.dsl`, `views.json`, `stack.json` and `video/src/` on the kit's `dsl.py` (SKILL.md step 0, "Re-cut"), map the old material into challenges, and delete `video/src/dsl.py`, the local `stack.py`, `video/diagrams/` and PlantUML. Git keeps the old version.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-NN && python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN --recipes`

### C03_CAUSAL_ESTIMATES

**When it fails.** Spec 3.0: fewer than 5 or more than 7 `estimate()` calls; spec 3.1 (a `brief()` exists): more than 3. Either way: no budget estimate (an `estimate` or a `brief` row with `kind="budget"`), or a race without a contention estimate.

**Files to read.** GUIDELINES §3.3, `kit/dsl.py` `estimate()`, SD-101 `video/src/ch2.py`.

**Procedure.** Rewrite chapter 2: each major number as calculation → threshold → naive design breaks → what it forces, with `used_in` naming later anchors and `ref=` where a runner-up cites it; one `kind="budget"`; `kind="contention"` when a challenge has `race=True`. Recompute every number.

*`6ch-c4` → `derivation-first` re-cut:* keep the core model in `workspace.dsl` and the base data of `sheet.json`, `social.json` and `publish/meta.json`; rewrite `video/OUTLINE.md`, `video/src/ch1.py`–`ch4.py`, stage `video/diagrams.py` and add the runner-up views to `views.json`.
*`10ch-legacy` / `mock-legacy` re-cut:* do not start from the old script. Write a new outline, `workspace.dsl`, `views.json`, `stack.json` and `video/src/` on the kit's `dsl.py` (SKILL.md step 0, "Re-cut"), map the old material into challenges, and delete `video/src/dsl.py`, the local `stack.py`, `video/diagrams/` and PlantUML. Git keeps the old version.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-NN && python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN --recipes`

### C04_JOURNEY_API_BUILD

**When it fails.** Contracts are dumped instead of derived (`frs()` or `api_build()` missing).

**Files to read.** GUIDELINES §3.4, SD-101 `video/src/ch3.py` and `diagrams.py`.

**Procedure.** Declare `dsl.frs(...)`; draw one journey sequence per core FR; derive each contract with `api_build()`, every field tagged; add API deltas (`delta=True`) in the challenges that change them.

*`6ch-c4` → `derivation-first` re-cut:* keep the core model in `workspace.dsl` and the base data of `sheet.json`, `social.json` and `publish/meta.json`; rewrite `video/OUTLINE.md`, `video/src/ch1.py`–`ch4.py`, stage `video/diagrams.py` and add the runner-up views to `views.json`.
*`10ch-legacy` / `mock-legacy` re-cut:* do not start from the old script. Write a new outline, `workspace.dsl`, `views.json`, `stack.json` and `video/src/` on the kit's `dsl.py` (SKILL.md step 0, "Re-cut"), map the old material into challenges, and delete `video/src/dsl.py`, the local `stack.py`, `video/diagrams/` and PlantUML. Git keeps the old version.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-NN && python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN --recipes`

### C05_CONCEPTUAL_AND_STAGED_ERD

**When it fails.** No conceptual `erdsvg.Chen` model or no staged `erdsvg.ERD(stages=…)`.

**Files to read.** GUIDELINES §3.5, `kit/erdsvg.py`, SD-101 `video/diagrams.py`.

**Procedure.** Draw the conceptual model, then one physical ERD with `stages=("3a", "3b", "C1", …)` and `since=` per column, saved once per slide; no column appears before the problem that needs it.

*`6ch-c4` → `derivation-first` re-cut:* keep the core model in `workspace.dsl` and the base data of `sheet.json`, `social.json` and `publish/meta.json`; rewrite `video/OUTLINE.md`, `video/src/ch1.py`–`ch4.py`, stage `video/diagrams.py` and add the runner-up views to `views.json`.
*`10ch-legacy` / `mock-legacy` re-cut:* do not start from the old script. Write a new outline, `workspace.dsl`, `views.json`, `stack.json` and `video/src/` on the kit's `dsl.py` (SKILL.md step 0, "Re-cut"), map the old material into challenges, and delete `video/src/dsl.py`, the local `stack.py`, `video/diagrams/` and PlantUML. Git keeps the old version.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-NN && python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN --recipes`

### C06_CRUX_RUNNER_UPS

**When it fails.** No `crux=True` challenge, or its runner-ups are not deep-dived.

**Files to read.** GUIDELINES §4.2, `kit/stack.py` `runner()`, SD-39 `stack.json`, `views.json`, `video/src/ch4.py`.

**Procedure.** Mark the crux challenge; add 1–2 `runner_ups` to its `stack.json` entry (`view`, `how_seq`, `breaks_seq`, `number_ref`, …), each view derived `from` the broken view with `runner_up` boxes; call `runner_up()` before `mech_slide()`.

*`6ch-c4` → `derivation-first` re-cut:* keep the core model in `workspace.dsl` and the base data of `sheet.json`, `social.json` and `publish/meta.json`; rewrite `video/OUTLINE.md`, `video/src/ch1.py`–`ch4.py`, stage `video/diagrams.py` and add the runner-up views to `views.json`.
*`10ch-legacy` / `mock-legacy` re-cut:* do not start from the old script. Write a new outline, `workspace.dsl`, `views.json`, `stack.json` and `video/src/` on the kit's `dsl.py` (SKILL.md step 0, "Re-cut"), map the old material into challenges, and delete `video/src/dsl.py`, the local `stack.py`, `video/diagrams/` and PlantUML. Git keeps the old version.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-NN && python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN --recipes`

### C07_SEQUENCES_FOR_EXCHANGES

**When it fails.** No `seqsvg` sequence, or a `trace()` table without `why_table`.

**Files to read.** GUIDELINES §7.2, `kit/seqsvg.py`.

**Procedure.** Draw each multi-participant exchange as a sequence in `diagrams.py` and show it with `stage()`; keep `trace()` only where nothing is exchanged, with `why_table="…"` saying so.

*`6ch-c4` → `derivation-first` re-cut:* keep the core model in `workspace.dsl` and the base data of `sheet.json`, `social.json` and `publish/meta.json`; rewrite `video/OUTLINE.md`, `video/src/ch1.py`–`ch4.py`, stage `video/diagrams.py` and add the runner-up views to `views.json`.
*`10ch-legacy` / `mock-legacy` re-cut:* do not start from the old script. Write a new outline, `workspace.dsl`, `views.json`, `stack.json` and `video/src/` on the kit's `dsl.py` (SKILL.md step 0, "Re-cut"), map the old material into challenges, and delete `video/src/dsl.py`, the local `stack.py`, `video/diagrams/` and PlantUML. Git keeps the old version.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-NN && python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN --recipes`

### C08_BEFORE_YOU_WATCH_PRIMER

**When it fails.** Chapter 1 has no "Before you watch" slide.

**Files to read.** GUIDELINES §3.7, SD-101 `video/src/ch1.py`.

**Procedure.** Add the slide (Assumed vs Explained here) to chapter 1, and a `Background ·` primer before the first use of each domain concept the design leans on.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-NN && python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN --recipes`

### C09_RECAP_COMPONENT_BADGES

**When it fails.** A component view opened in chapter 4 does not return in the recap with badges.

**Files to read.** GUIDELINES §3 (chapter 6), `views.json`, `video/src/ch5_6.py`.

**Procedure.** For each component view named in the finding add `recap-<comp>`: `{"from": "<comp view>", "slot": "stage", "badges": {…}}`, and a `stage("Recap · inside the <container>", …)` with one `[+]` per badge.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-NN && python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN --recipes`

### C10_SHEET_CORE

**When it fails.** `sheet.json` is missing or fails the core gate.

**Files to read.** GUIDELINES §11.1, `kit/sheet.py`, SD-101 `sheet.json`.

**Procedure.** Write or fix the front and back sections from the existing design (no new figures); run the sheet stage and look at both PNGs.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py sheet SD-NN && python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN`

### C11_SHEET_V2_RECALL_OPS

**When it fails.** `sheet.json` lacks `ask`, `traps`, `crux` or `back.ops`.

**Files to read.** GUIDELINES §11.1, SD-101 `sheet.json`, the solution's Reference Design.

**Procedure.** Add `ask` (3), `traps` (2), `crux` (`{"estimates": [n], "challenges": [n]}`) and `back.ops` (`sli`, `cost`, `rollout`, `org`), all taken from the design. Only the sheet changes: the video receipt stays valid.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py sheet SD-NN && python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN`

### C12_SOCIAL_CARD_SPEC

**When it fails.** `social.json` is missing, incomplete, or names legs and elements the design does not have.

**Files to read.** GUIDELINES §11.2, `schemas/social-card.schema.json`, SD-101 `social.json`.

**Procedure.** Write it from `sheet.json` and the design; legs and crux edges follow relationships of the recap view.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py social-check SD-NN && python3 .claude/skills/reference-solution/scripts/ref_solution.py social SD-NN`

### C13_PUBLISH_META_CLEAN

**When it fails.** `publish/meta.json` is missing, over a platform limit, has unused pronunciation keys, or keeps the retired `linkedin.document`.

**Files to read.** `video/publish/meta.json`, `video/src/gen.py` (`META["say"]`), `kit/meta_check.py`.

**Procedure.** Delete the `linkedin.document` object; remove or fix `say` keys no spoken line contains; fix the fields the finding names. Removing `linkedin.document` alone does not touch the video; editing `say` changes the narration hash.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py meta-check SD-NN && python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN`

### C14_SHARED_INDEX_SYNC

**When it fails.** `Question-Bank.md`, `solutions/README.md` or `solutions/VIDEOS.md` does not link the generated design, or still links a retired standalone `solutions/SD-NN-*.md`.

**Files to read.** The three index files.

**Procedure.** Link `SD-NN-<slug>/SD-NN_<Title>_Reference_Design.md` and remove the standalone link. In a parallel (`--isolated`) run, leave this to the coordinator, which runs `sync-indexes` and fixes the reported links once.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py sync-indexes SD-NN --dry-run && python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN`

### C15_DECIDING_NUMBERS

**When it fails.** Chapter 2 has no `derive()` (or more than two), no `estimate(..., deciding=True)`, or no `brief()` table.

**Files to read.** GUIDELINES §3.3 (spec 3.1), `kit/dsl.py` `derive()`, `estimate()`, `brief()`, SD-102 `video/src/ch2.py`.

**Procedure.** Pick the one or two numbers that decide the shape (usually the line against chapter 5's simpler design). For
each: `derive(kicker, title, givens=[(tex, value, source)…], steps=[(tex, gloss)…], say, ref)` with 2–5 numbered equations in
LaTeX, then `estimate(..., ref=<same>, deciding=True)` with a short four-beat narration. Fold every other estimate into one
`brief()` row (`number`, `calc`, `decides`, `used_in`, `ref`, `kind`), keeping `kind="budget"` and `kind="contention"`. Update
`sheet.json` estimates and chapter 5's crossover to name the deciding numbers. Chapter 2 gets shorter: say the brief, do not
derive it.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-NN && python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN --recipes`

### C16_FORMAL_API_SPEC

**When it fails.** Chapter 3.1 has no `spec()` slide, or no `wire()` request/response pair.

**Files to read.** GUIDELINES §3.4 step 6, `kit/dsl.py` `spec()` and `wire()`, SD-102 `video/src/ch3.py` (AsyncAPI 3.0 + OpenAPI 3.1).

**Procedure.** After the interfaces table, add the contract in its standard notation (OpenAPI 3.1 for HTTP, AsyncAPI 3.0 for a
socket or event protocol, protobuf for gRPC), split at 12 × 56; one `wire()` pair per core operation; when a response carries
several kinds of change, a table of which one is sent, decided from what.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-NN && python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN --recipes`

### C17_LIFECYCLE_EVOLVES

**When it fails.** Chapter 3 says its state machine is not final but no `States(..., stages=…)` exists, or a staged machine never appears whole in chapter 6.

**Files to read.** GUIDELINES §3.5 item 5, `kit/statesvg.py` (`stages`, `since`, `save(upto, reveal)`), SD-102 `video/diagrams.py` (`state-copy*`).

**Procedure.** Declare the lifecycle once with `stages=("3", "V1", "C1", …)` and `since=` on each later state and transition;
save `upto="3"` for chapter 3, `upto=<stage>, reveal="new"` right after the mechanism that adds each stage, and `reveal="none"`
for a recap slide. `deck` runs `lint_lifecycles`, which names any stage no slide shows.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-NN && python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN --recipes`

### C18_MATURE_V1_THREE_CHALLENGES

**When it fails.** Chapter 4 has fewer than 3 or more than 4 `challenge()` calls, or their totals disagree.

**Files to read.** GUIDELINES §3 (chapter 4 row) and §5 (spec 3.1), SD-102 `video/src/ch4.py`, `views.json`, `stack.json`.

**Procedure.** Move into V1 every mechanism the happy path needs at the stated scale (fan-out, conflict handling and rebase,
coalescing, the log's key), each explained one level down in V1 (component view, sequence, pseudocode, technology card).
Keep 3–4 challenges that are failures of a sound design: the crux first, operations next, observability last. Renumber
`stack.json` `challenges`, `sheet.json` challenges, the versions in `views.json` (drop views no slide uses), `social.json` legs,
`publish/meta.json` and `video/README.md`.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-NN && python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN --recipes`

### C19_LOG_TOPOLOGY

**When it fails.** A log or queue container in `stack.json` has no `topology`, or no slide shows `ST.topology(id)`.

**Files to read.** GUIDELINES §4.4, `kit/stack.py` `topology()`, SD-102 `stack.json` (`log`) and `video/src/ch4.py` ("the change log, configured").

**Procedure.** Add `topology` to the entry: `topics` (name, producer, key, partitions, retention, consumers and how each reads:
a group, or partitions assigned by ownership), `key_why`, `partitions_why` (from a chapter-2 number), `keys_rejected`. Show it on
a slide when the log first appears (`ST.topology(id)` returns header and rows), followed by the rejected keys.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-NN && python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN --recipes`

### R01_PHASE1_ARTIFACTS_FRESH

**When it fails.** SVGs, the Reference Design or the recap PNGs are missing or older than their sources or the kit. No authoring needed.

**Files to read.** None.

**Procedure.** Run `python3 .claude/skills/reference-solution/scripts/ref_solution.py refresh-assets SD-NN` (or `--stale`) and review the diff.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN`

### R02_SOCIAL_GIF_FRESH

**When it fails.** `social-card.gif` is missing, too large or stale. No authoring needed.

**Files to read.** None.

**Procedure.** Run `python3 .claude/skills/reference-solution/scripts/ref_solution.py refresh-assets SD-NN --include-social` and look at the GIF.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN`

### R03_VIDEO_RENDER_FRESH

**When it fails.** No render receipt for the current narration, slides and video kit. No authoring needed.

**Files to read.** None.

**Procedure.** Run `python3 .claude/skills/reference-solution/scripts/ref_solution.py up SD-NN` (a fleet: `batch --stale-render`). For an MP4 already rendered from these sources, `python3 .claude/skills/reference-solution/scripts/ref_solution.py stamp-build SD-NN` seeds the receipt without encoding.

**Verification.** `python3 .claude/skills/reference-solution/scripts/ref_solution.py audit SD-NN`
