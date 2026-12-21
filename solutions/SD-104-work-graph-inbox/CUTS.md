# SD-104 · What this cut leaves out, and how to add it back

SD-104 was authored as a **short cut, 40–50 minutes** (≈ 5,900 spoken words, 112 slides), against the skill's usual 60–120.
The aim was a version you can watch in one sitting before a 30–40 minute "design a feature" round. Everything below was cut
on purpose. Each item says what it would add and where it goes, so the solution can be expanded later with
`/reference-solution SD-104` without re-deriving the design.

## What was cut, and why

| # | Cut | Where it would sit | Why cut | Cost of the cut |
|---|---|---|---|---|
| 1 | **Background primer on folding** (one slide, `primer-fold` is still in `video/diagrams.py`) | end of chapter 1 | The same idea is shown as a sequence in challenge 1; the primer said it twice | Folding is first named in estimate 2, before it is drawn. GUIDELINES §3.7 prefers a primer before first use |
| 2 | **Separate NFR slide** | chapter 1 | The numbers (3 s, 1 s, 2 s) are on the properties slide | One fewer place to read the NFRs at a glance |
| 3 | **5th and 6th clarifying questions** (retention, regions) | chapter 1 | Retention is on the scale line; regions moved to a follow-up | "Global scale" is one follow-up line, not a design point |
| 4 | **Two more estimates** (held items 1.35 M; storage 4.5 TB) as full causal chains | chapter 2 | Kept as summary-table rows only | Retraction (C3) and storage choice rest on a one-line number |
| 5 | **Second runner-up for the crux**: a delayed job per event (debounce timer) | challenge 1 | One options-matrix row is enough to dismiss it | No sequence showing 8 timers per burst and cancellation churn |
| 6 | **Options matrix and runner-up for challenge 2** (client-side presence; device-local counts) | challenge 2 | Rejected line only | The "why not let the phone decide" argument is one sentence |
| 7 | **Tech cards on screen** for change log, fold state, push dispatcher, presence, inbox API | challenges 1–2 | Only inbox store and activity pipeline are shown; the rest appear in the recap stack table | Lane design and presence TTL are argued in one table row each |
| 8 | **Push + second fix in challenge 4** (check the checker: canary silence pages, event-type registry as a release gate) | challenge 4 | Time | Observability ends on the symptom table |
| 9 | **A digest / quiet-hours challenge** (local-time digests, 3 a.m. rule, the morning burst) | would be challenge 5 | Covered by the ranking table and a follow-up | No derivation of digest load spreading across time zones |
| 10 | **Delivery receipts and vendor failover** | SD-12 | Out of scope on purpose (said aloud) | — |
| 11 | **EM layer as its own challenge** (20 producer teams, event-type registry, shadow ranking, kill switch per type) | would be challenge 6 | Kept as two follow-ups and the sheet's `ops.org` / `ops.rollout` | The manager-bar answer is a recap line, not a walked-through rollout |
| 12 | **Shorter narration everywhere**: mechanism slides now give the one-line idea and leave the detail to the sequence and the "one level down" slide; the estimate summary only reads its two new rows | throughout | Removed duplicated explanations | Some mechanisms are said once instead of twice |

## Expansion plan (to the full 60–75 min version)

In order of value for a work-management "design a feature" round:

1. **Challenge 5 · "A rule reassigns 10,000 tasks at 9:00, and the digest goes out at 3 a.m."** (cut 9 + the push already in
   challenge 1): lanes as their own fix with the push-dispatcher card, digest per local morning, quiet hours, the load spread
   across time zones. New view: a zoom of the push dispatcher (add a component view `comp-push` to `workspace.dsl`: lane
   consumers, presence check, send-order, silent-push collapser).
2. **EM challenge · "Twenty product teams now send events"** (cut 11): event-type registry (class, template, default setting)
   reviewed in CI, shadow ranking compared on pushes per user per day, kill switch per type, who is paged for what.
3. **Runner-up R2 · a delayed job per event** (cut 5): `ru-timer` on a board view with a "Job queue" box drawn in; how/breaks
   sequences; `number_ref` E-fold (8 timers per burst, 15 k a second).
4. **Restore the primer** (cut 1) and the NFR slide (cut 2): `stage("Background · folding 1 of 1", …, "primer-fold", …)`
   before `key("The core", …)` in `ch1.py`.
5. **Estimates 6–7 as causal chains** (cut 4): `E-held` (1.35 M held → re-check at send, used in C3) and `E-storage`
   (4.5 TB → wide-column by user, TTL, used in V1).
6. **Tech cards back on screen** (cut 7): `S(tech(**ST.tech("log")), ST.say("log"))` in V1, `fold` in challenge 1, `push`
   and `presence` in challenge 2; the data is already in `stack.json`.
7. **Challenge 4 push** (cut 8): "What if the canary itself stops?" → silence pages; a new client channel ships only once the
   canary reads it.

Rebuild after any change: `python3 .claude/skills/reference-solution/scripts/ref_solution.py up SD-104`.
