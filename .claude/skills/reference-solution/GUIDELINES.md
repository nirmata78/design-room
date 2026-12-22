# Reference solution — expectations and guidelines

The standard for every design-room **reference solution**: one question from the bank, worked from the prompt to the recap the way a
candidate would present it in a real round, as **one narrated video and one generated Markdown design**. Decided with the author on
2026-11-12 and revised several times since; **rewritten 2026-11-28 (issue #5)** into the **six-chapter, C4-first, challenge-driven
format**: the design starts as a C4 container view (V1) and evolves only because an interviewer challenges it; theory, component
views and technology choices appear at the moment a challenge needs them, never in a separate lecture. The pilot is
`solutions/SD-03-ad-click-aggregation/`. The workflow is `SKILL.md` in this folder.

**Revised 2026-12-01 (issue #18): derivation first.** A solution used to present a finished design and then critique it: the
viewer saw the right endpoint, the right tables and the right pick, but not the reasoning that reproduces them cold, under
interview pressure. The principle is now **deep comprehension and live reproducibility over brevity**: every number is a
causal chain (§3.3), every contract is derived from a journey field by field (§3.4), the data model goes entities → names →
columns, each column arriving with the problem that needs it (§3.5), and the 1–2 closest runner-ups are deep-dived before the
pick (§4.2). One mental step per slide (§7.2). Videos of **60–120 minutes** are normal; the pilot is
`solutions/SD-39-ride-matching/`. A solution opts in with `META["format"] = "derivation-first"` in `gen.py` and
`Format: derivation-first` in its OUTLINE; older solutions keep rendering as they are and are reworked on demand.

What changed on 2026-11-28, and why: the old ten-chapter shape walked the same architecture three or four times (a theory chapter
before any design, V1 → V3 and then a C4 container walk of the same boxes, a 5.1 technology tour of the same boxes again, then the
challenges). A real round never does that. The old pipeline also used three diagram generators (PlantUML, hand-placed `c4svg`,
`basesvg`), kept a hand-written booklet beside the video sources, and left PDFs, frames and HTML behind. All of that is gone.

**Spec version: 3.1.** `VERSION.json` lists the capabilities a current solution has, `ref_solution.py audit` checks them and
`MIGRATIONS.md` says how to close each gap. A new rule here is registered there in the same commit (Skill Evolution Protocol).
`dsl.META["spec_version"] = "3.1"` turns on the current gates; a solution that declares "3.0" keeps the older ones until it is re-cut.

## 1 · What it is for

The viewer is preparing for a system-design round and wants to know **what the interviewer expects to hear**, and what comes after
the first answer, when the interviewer goes one level down on a box. A reference solution must:

1. **Follow the shape interviewers recognise**: scope → numbers → API and data → a simple design → break it → fix it → recap.
2. **Cover the canon** for the question: the points every well-known treatment makes. Missing one reads as a gap.
3. **Go past the canon** on failure and implementation: which property each mechanism protects, what it costs, and which concrete
   technology carries it, against which named alternative, and why.
4. **Look like a candidate thinking at a whiteboard**: nothing appears before it is spoken about.

Content, clarity and learning come before length. Never rush a diagram, and never cut a derivation step, to save minutes.

## 2 · The references, and what each one contributes

| Reference | What it is | Take from it | Do not take |
|---|---|---|---|
| 01 Batch inference walkthrough (66 min) | One evolving canvas, 3 baseline versions, 7 challenges | The challenge grammar, the carried baseline, V1 → V2 → V3, worked cases with numbers, the "if asked, I'd say" closer, symptom-pair diagnosis | One unbroken voice, no captions, sponsor blocks |
| 02 URL shortener walkthrough (39 min) | Framework-driven, one flow per requirement | The stage ribbon, IN/OUT scope pair, requirement → API → entity tags, numbered-arrow flows, colour by role | Asserted technology, no failure or cost |
| 03 URL shortener book chapter (older) | The four-step written canon | The clarifying dialogue, the estimate chain, the two-option comparison table, the wrap-up list | Its depth: it stops before failure and operations. Check its arithmetic |
| Distributed-lock dossier (the author's own) | A single-problem theory dossier | Safety and liveness, the options matrix with a pick, "what is graded", common mistakes | Dossier length; this is a video |
| Building-blocks course (`theory/video/src/`, the author's own) | 17 parts of mechanisms with "one level down" panels | The grounding for every technology card: cite the part and section | Its length; cite, don't repeat |

## 3 · The shape: six chapters, fixed order

Length is **flexible: 60–120 minutes typical**, longer when the problem's complexity needs more explanation; **hard limit 300
minutes**. Typically ~8,000–15,000 spoken words, no word cap below the hard limit. Derivation clarity wins over length: never cut
a derivation step to save minutes, and choose challenges for coverage, not to save time. A video past 120 minutes says in its
README which derivations needed the time. Each logical slide is shown as several reveal frames. The minutes below are guidance,
not caps.

| # | Chapter | Min | What must be on screen |
|:-:|---|:-:|---|
| 1 | **Prompt, clarifying Q&A and C4 context** | 6–8 | Cold-open hook; the *what this question grades* table (weak against strong signal); the thesis; **the scale line** (§3.1); 4–6 clarifying questions asked aloud and answered by the interviewer; numbered FRs; quantified NFRs; the **properties** (safety and liveness, each with a slug, §4.3); IN/OUT scope; the **C4 system context (L1)** with synchronous `[HTTPS]` and asynchronous `[Event]`/`[Batch]` boundaries drawn distinctly; the **background primer** when the design leans on a domain concept (§3.7); "the core is N things" |
| 2 | **Back-of-the-envelope** | 6–10 | **Spec 3.1: one or two deciding numbers, derived** (§3.3): givens with their source, numbered LaTeX equations (`derive()`), then the causal chain (`estimate(..., deciding=True)`) → the threshold → the naive design and how it breaks → what it forces and where it is used later; **every other number one line** in one table (`brief()`), with the **contention estimate** when the crux is a race and the **derived latency budget** among its rows. *(Spec 3.0: 5–7 causal chains and a summary table.)* |
| 3 | **API contracts and the data model** | 20–28 | **3.1 Journeys → API** (§3.4): one journey per core FR as a sequence, then its contract built field by field (`api_build()`), every field tagged with what needs it, unneeded fields cut aloud, a closing table of all interfaces; **3.2 Entities and names** (§3.5): the conceptual Chen ERD, then a slide per non-obvious name or boundary; **3.3 Physical**: the same physical ERD built column group by column group (`erdsvg` stages); the lifecycle as a state machine with only what the FRs need, **staged** when later stages add states (§3.5); **spec 3.1: the protocol written formally** after its derivation: OpenAPI / AsyncAPI / protobuf (`spec()`), request and response pairs (`wire()`) |
| 4 | **The design, driven by challenges** | 40–65 | **V1 is the C4 container view** (L2, `c4-diagrams`), **mature**: it already carries everything chapter 2's deciding numbers force and every mechanism the FRs need on the happy path (fan-out, conflict handling, the log's topology), each explained one level down in V1, not spent on a challenge; technologies on the boxes; its happy path walked once as a numbered flow; then **3–4 interviewer challenges** (§5; spec 3.0: 4–6), each a sub-chapter 4.1 … 4.6 that breaks the design and fixes it with a C4 delta (V2, V3, V4 …) or a C4 component zoom (L3), introducing the mechanism, the technology card, and the **ERD and API deltas** the mechanism needs **at that moment**; the crux challenge deep-dives its 1–2 closest **runner-ups** before the pick (§4.2) |
| 5 | **When you don't need all this** | 3–5 | The simpler design at 10–100× lower scale, marked ALTERNATE (§3.2); what it gives up; **the crossover number** from chapter 2 |
| 6 | **Recap, trade-offs and follow-ups** | 5–7 | The final container view with mechanism badges; **then each component view a challenge opened, with a badge on every component a fix touched** (`recap-<comp>` in `views.json`); the whole physical ERD, once; the stack against its rivals (from `stack.json`); the common mistakes; the follow-up questions an interviewer asks next (`followups()`); the thesis again |

**What no longer exists**, on purpose: a theory chapter before the design; a C4 container walk after V3; a 5.1 technology tour; a
drill interlude; a bridge chapter with a challenge map; a build-cost chapter. Their content moves into chapter 4 at the moment a
challenge motivates it, or into the recap. A question that would have been a follow-up becomes a challenge or a recap row.

### 3.1 · The scale line

The first numbers the viewer hears, said once in chapter 1 and shown on one slide: the volume per month, the total over the
retention period, and the peak with its cause (SD-03: 25 T impressions and 250 B clicks a month, 6 months kept, 30 M events a second
in the evening with one ad at 2 M/s). **Every later number is arithmetic that starts from one of these**, and the narration says
which one. A number in chapter 2 or a challenge that does not trace back to the scale line is a defect.
Show the rule, never announce it: the estimate tables carry a *From* column; the scale slide's note line states the design
consequence ("size for the peak, not the average: 3 M/s, and one key at 100 k/s"), not a promise about the rest of the video.

### 3.2 · The alternate path: "when you don't need all this"

One short chapter shows the simpler design that is correct at a smaller scale (SD-03: one ClickHouse cluster as buffer, truth and
dashboard). It shows the simpler design as its own C4 view marked ALTERNATE (`alternate:` in `views.json`); **what it gives up**,
named precisely; and **the number at which the full design becomes necessary**, from chapter 2. Said as a judgment, not an apology:
"below N, I would ship this."

### 3.3 · The causal chain: estimates are forcing functions

Every **major** number (the write rate, the read or request rate, the memory footprint, the latency budget, the contention or
conflict rate, and fan-out where it applies) is told in **four beats**, one `estimate()` slide each, one beat per `[+]`:

1. **Calculation**: the arithmetic from the scale line.
2. **Threshold**: the capacity it is compared with, named and labelled ("one relational primary: ~10–50 k small durable indexed
   writes/s, illustrative").
3. **The naive design breaks**: the obvious design, and the specific way it fails at this number.
4. **Forces**: the design constraint, and **where it shows up later** (`used_in`: a version, a challenge, a runner-up, chapter 5).

A number that **does not** cross its threshold says so and gives the consequence ("1 GB fits on one box: shard by city for blast
radius, not capacity"). That is a decision too. Two estimates are mandatory: a **contention estimate** (collisions per key per
window) whenever the crux is a race, and a **derived latency budget**: each stage of the bar justified by subtraction from the
NFR, so the viewer hears why the window is 2 s and not 4 s. At most 7 major numbers; the rest go in the closing summary table
(which keeps the compact `number · arithmetic · decision` form the recap sheet uses).

**Spec 3.1 (2026-12-21): one or two deciding numbers, derived; the rest in one line.** In a real round there is time to
compute one or two numbers carefully, and choosing them is the skill. Pick the **one or two that decide the shape of the design**
— usually the ones that draw the line against chapter 5's simpler design (SD-102: objects per workspace against a device, and
peak sessions against one server). Each gets a **derivation** slide, `derive(kicker, title, givens, steps, say, ref)`: a givens
table (symbol in LaTeX, value, where it comes from: the scale line, a clarifying answer, or *illustrative*), then 2–5 **numbered
equations** in LaTeX (`r"S = N\,s = 5\times10^{6}\times1\,\mathrm{KB}"`, rendered to MathML), each with a short gloss; the last
is the result and is highlighted. Then the same `ref` as a four-beat `estimate(..., deciding=True)`. Every other number is one
row of `brief(kicker, title, rows, say)`: the number, its arithmetic in one line, what it decides, where it is used (`kind=
"contention"` / `"budget"` rows satisfy those two mandatory estimates). Say the brief, do not derive it. Gates: 1–2 deciding
numbers, each with an earlier `derive()` of the same `ref`; at most one non-deciding full `estimate()`; a `brief()` table.

The gate: `estimate()` refuses an empty beat; `gen.py` refuses a `used_in` id that no later slide defines (`challenge()` defines
`C<n>`, a version's `vtag` defines `V<n>`, `chapter()` defines `ch<n>`, `runner_up()` defines its id, `anchor()` anything else).

### 3.4 · Contracts are derived, not dumped

Chapter 3.1 runs **one journey per core FR**:

1. **The journey**: actor → system as a short sequence (`seqsvg`, one message per step), saying at each step **what is known**
   (on the phone, at the API, in the store) and what must happen next.
2. **The endpoint emerges**: method, path and sync or async, justified by an NFR or a number ("5 s p95 → 202 and a stream, not a
   held request"; "1.25 M reports/s → one long-lived stream, not a POST per fix").
3. **Fields arrive one at a time** (or in small cohesive groups) with `api_build()`, each **tagged with the FR, property or
   downstream consumer that needs it**. A field with no tag is cut, **said aloud** ("drop-off: no requirement here needs it").
4. **The response**, field by field, the same way.
5. **API deltas in challenges**: a field a challenge's mechanism introduces (a version, a sequence number, an offer ID) is added
   there with `api_build(..., delta=True)`: the known lines shown at once, the new ones revealed and marked NEW.

6. **Spec 3.1: then the contract formally**, the way one team hands it to another: `spec(kicker, title, src, say, notation)`
   in the standard notation for the transport — **OpenAPI 3.1** for HTTP, **AsyncAPI 3.0** for a socket or event protocol
   (channels, operations with `action: send|receive` and `reply`, message payloads), **protobuf** for gRPC — split across
   slides at 12 lines × 56 characters, references abbreviated and said so in `notation`. Then at least one
   **request/response pair** on the wire (`wire()`) per core operation. When a response has several kinds of change (put,
   patch, delete, evict …), a table says **which one the server sends, decided from what** (the version a client holds, whether
   the object still matches), and a patch names the **base** it applies to. A viewer who missed the field-by-field build must be
   able to read the protocol from these slides alone.

The gate: an untagged revealed field fails `gen.py`; so does a tag that is not a declared FR (`dsl.frs()`), property
(`dsl.props()`) or consumer (`dsl.consumers()`); so does a field introduced twice for the same endpoint. The table of all
interfaces stays as the closing slide of 3.1.

### 3.5 · Entities → names → physical, column by column

1. **3.2 Conceptual**: the entities the journeys talk about, identity only, then the relationships with cardinality, one per
   step (`erdsvg.Chen`, **required**). Say which cardinality is the protected property.
2. **Naming and boundaries**: one slide per non-obvious split or name, answering *why is this its own entity and why is it called
   that*: hot vs cold, mutable vs static, contended vs not, owned by whom, in which store.
3. **3.3 Physical, incremental**: one physical ERD declared once with **stages** (`ERD(..., stages=("3a", "3b", "C1", …))`) and
   built over several slides. Each step adds **one column or one cohesive group (≤ 3 columns)**, tied to a use case, state
   transition, idempotency rule or failure mode. `save(upto=…, order=[…])` reveals tables and columns in the order narrated;
   a later slide uses `reveal="new"`: what came before is drawn at once, the new columns are tinted Yellow (NEW).
4. **ERD versions follow the challenges**, like C4 versions: a column or table a challenge's mechanism needs is declared with
   **stage `C<n>`** (the column's fourth element, or `entity(..., since="C<n>")`) and first appears in that challenge as an ERD
   delta. Chapter 3 shows only what chapters 1–3 justify. The recap shows the whole model once (`reveal="none"`).

5. **The lifecycle grows with the design, and the recap shows it final.** A chapter-3 state machine that later stages extend
   is **one** `statesvg.States(..., stages=("3", "V1", "C1", …), name=…)`; each state and transition carries `since=`. Chapter 3
   saves `upto="3"`; each version or challenge that adds a state or transition shows it as a delta right after its mechanism
   (`save(upto=…, reveal="new")`: the old machine at once, the new parts marked NEW in yellow and amber); the recap (chapter 6)
   shows the whole machine once (`reveal="none"`). Never say "this is not final" and leave it there (SD-102's slide 52).

The gate: a delta that adds nothing fails the diagrams stage; a figure whose stage is later than the slide's chapter fails
`gen.py` (a column before its problem); a column introduced by two figures fails; in a staged model a merged pseudo-column
(`"version, lease"`) fails unless `allow_merged=True`. Deltas are written with `full: false`, so they are never redraws.

### 3.6 · Challenges reach the mechanism, one level down

A challenge is not answered by naming a component. The fix must say, at the level an interviewer drills to: **what exactly is
written or appended** (the record, the key and the condition of the write), **which failure it covers and which it does not**,
**why this tool and not the one under it**, and **when the simpler option is acceptable**. Status codes and protocol edges count as
mechanisms too. The component the fix lives in is shown in a C4 component zoom (L3) of its container.

### 3.7 · Prerequisites are stated, and a leaned-on concept is taught before first use

The first content slide of chapter 1 is **"Before you watch"**: two cards, *Assumed* (what the video does not explain: C4,
SQL transactions, a lease, Kafka basics …) and *Explained here* (the one or two domain concepts the design leans on, and where).
A concept is **leaned on** when a chapter-2 number, the data model or V1 uses it (H3 cells in ride matching, a token bucket in a
rate limiter, a CRDT in collaborative editing). Such a concept gets a **background primer at the end of chapter 1**, before any
number uses it: 2–4 slides kicked `Background · <concept> n of N`, pictures before text, its vocabulary as one table with
*where it is used* in this video, and public sources named aloud (an engineering blog, the project's documentation). The
challenge that later relies on it says "the … from chapter one" rather than re-defining it. The same concept gets a chapter in
`theory/` if none covers it, and the *Explained here* card links it. A primer is not a technology tour: only what the design
uses, never a product's feature list.

## 4 · Mechanisms, components and technologies: just in time

### 4.1 · A mechanism appears inside the challenge that needs it

`mech_slide(n, total, name, protects, how, rules_out, costs, say)`: four blocks, *property it protects → how it works → the failure it
rules out → what it costs*. Mechanism first, product name second. If the mechanism is best seen at protocol level, the sequence
follows **on its own slide** (`stage()` or `dia()`; a sequence inside the half-width infographic is too small for 1080p). Choose the
picture type per mechanism: a sequence for protocols and races, a state machine for lifecycles, a C4 zoom for placement, an ERD for
keys and invariants.

### 4.2 · Options belong to the challenge that forces the choice; the closest rivals are deep-dived

The serious approaches (3–6) are compared where the choice is made, usually the first challenge, as a matrix for breadth.
**The beat order is fixed: options matrix → runner-up deep dives → the pick's mechanism**, so the pick is earned, not asserted
(the matrix row of the pick says "to be earned" until then). For the **crux challenge**, and for any challenge whose pick an
interviewer would contest, the **1–2 closest runner-ups** each get `runner_up()`, four slides:

1. **The whiteboard view.** The runner-up is drawn **on the diagram the viewer already has**, as in a whiteboard session with
   one picture that is drawn on and erased: a view derived (`"from"`) from the view the challenge broke (V1's base with V1's
   `"hide"`), so every box and arrow stays where it was, and only the runner-up's boxes change colour (`"runner_up": [aliases]`:
   dashed yellow, pill RUNNER-UP). A box the design does not have (R1's lock store) is "drawn in": put it in a **board view**, a
   copy of the master container view in `workspace.dsl` with that box in a free grid cell **inside the system boundary's
   extent** (a cell in an outer column pulls external systems inside the boundary), so no box moves; an arrow may re-route, and
   derive the runner-up from the board. The next runner-up "erases" it by deriving from the master again. Steps: V1's boxes as
   one group, then each drawn-in box. The diagrams stage refuses a runner-up view with its own layout (no `"from"`).
2. **How it works**: a **sequence diagram** (`seqsvg`, `how_seq`), one message per step: what is written, where, with what
   condition.
3. **Where and why it breaks**: a **sequence diagram** (`breaks_seq`) of the failing case with concrete IDs, ending on a note that
   ties it to a **chapter-2 number** (`number_ref`, an estimate's `ref`) or a stated property. A rival that is *correct* says so,
   and breaks on a number instead.
4. **What the pick keeps from it, and what it adds.** Often the pick is the runner-up plus one or two named fixes.

"Closest" means one of: it keeps the protected property but loses on a number; it is the one an interviewer will name; it is the
alternate path at a lower scale. Rivals that fail on one obvious axis stay one matrix row. Caps: ≤ 2 runner-ups per challenge,
≤ 4 per solution. Data: `stack.json` → `challenges.<n>` = `{"rejected": [tool, why], "runner_ups": [{id, name, view, how_seq,
breaks_seq, breaks_at, number_ref, winner_keeps, winner_adds}]}` (the older `[tool, why]` shape and `how`/`breaks` rows still work
outside derivation-first). The gate (derivation-first):
the crux challenge (`challenge(..., crux=True)`) has ≥ 1 runner-up, shown before its `mech_slide()`, with a rendered view and a
resolvable `number_ref`, and both its how and breaks as sequences. `option_slide()` remains for an option worth one infographic without a deep dive.

### 4.3 · Properties carry descriptive slugs

`props(S1="count-once", …)` once in `gen.py`; `pid("S1")` on slides prints `[S1-count-once]`; `ps("S1")` in narration says "S-one,
count once"; the Markdown prints `` `[S1-count-once]` ``. A bare `S1`/`L2` on a slide or in speech fails `gen.py` (`lint_props`) and
`md_github.py`. Slugs: 2–4 lower-case words that state the property. Write "layer-4", not "L4".

### 4.4 · Technology cards, from one file

Each in-scope container's choice is a technology card (`tech(**ST.tech(id))`, narration `ST.say(id)`) shown **when that container
is built or challenged**: *how it is built* one level down, the pick with its deciding reason, and **at least two named rejected
alternatives, each with the property or failure that rules it out**; cite the building-blocks course part. The recap repeats the
stack as one table (`ST.summary()`). **`stack.json` is the only place a technology choice is written** (the kit's `stack.py` reads
it); the container technology lines on the C4 boxes live in `workspace.dsl`. A choice changed in one place only is a defect.

**A log or queue is shown with its topology** (spec 3.1): the topics, the producer, **the partition key and why** (the order
the design needs, and what breaks with the rejected keys), the partition count derived from a number, the retention and what
it is for, and **every consumer and how it reads** (a consumer group, or partitions assigned by ownership). Write it as
`topology` in the container's `stack.json` entry (`topics`, `key_why`, `partitions_why`, `keys_rejected`); `ST.topology(id)`
returns the table. "Partitioned by X" on a card with no slide saying who reads which partition is a defect: the viewer will ask
who consumes what, and whether every reader sees every event.

Rules: a product is named only after its mechanism has been explained; prefer the boring, operable choice and say so; the rejected
alternative is the one an interviewer will actually name.

## 5 · The challenge grammar

Each challenge is a sub-chapter (`challenge(n, total, title, question)`) of 3–6 minutes:

| Beat | Speaker | Slide | Content |
|---|---|---|---|
| 1 Question | Interviewer | `qs`, opened by `challenge()` | A concrete failure, scale bottleneck, race, hot key, crash or replay, late data, or observability gap, against the current design |
| 2 Case | Candidate | a **sequence diagram** shown with `stage()`, one message per reveal (§7.2); a figure when the case is pure geometry | Concrete IDs, times and numbers that break the naive answer |
| 3 Break | Candidate | the **C4 container view** marked BREAKS (`breaks:`), or a **C4 component zoom** of the container involved (`keep:` + `breaks:` on the full component view, the rest dimmed), drawn with `zoom()`: the picture full frame, then the naive answer and the break as cards on their own slide | Where it breaks, one level down |
| 4 Mechanism | Candidate | `mech_slide()`, then its sequence on its own slide if it has one | The property protected, how it works, what it rules out, what it costs |
| 5 Fix | Candidate | (after the runner-ups of §4.2, when the challenge has them) the **C4 delta**: the next version with NEW boxes (`new:`), or the zoom with FIX marks (`fix:`, via `zoom()`); the version tag (`vtag="V2"`) when the container view changes | One named mechanism on one named technology, **one level down (§3.6)**, its coverage and limit as strips, and **one Rejected line** (`rejl(*ST.rej(n))`; the deep-dived runner-ups already showed *why* in full). Pseudocode when the steps are the mechanism (§7.7); the **ERD delta** and **API delta** the mechanism needs (§3.4, §3.5); the technology card if this is where the container first matters |
| 6 Push | Interviewer | `push("…")` | "What if the fix fails?": restart, replay, 10× load, a quiet partition, the checker itself wrong |
| 7 Second fix | Candidate | a zoom, a sequence or cards | The next mechanism, or an honest limit and what it costs |
| 8 "If asked, I'd say" | Key-line voice | `say_slide([...])`: three short takeaways on screen, one per `[+]` | The 2–4 sentence answer for the real round, spoken in full (never printed as a paragraph); then the coach's one-line bridge: "that fix creates the next question" |

Choosing the challenges: ordered so each fix creates the next question; **the crux first**, then failure recovery or operations;
**the last is always "how would you know it is broken?"**; the crux gets the most depth. **Spec 3.1: three or four challenges on
a mature V1.** A mechanism the happy path needs at the stated scale (fan-out, conflict handling and rebase, coalescing, the
log's key) belongs in V1, explained there one level down, not saved for a challenge: a challenge is a *failure* of a sound
design (a revocation race, a deploy, a silent wrong screen), not a missing basic. *(Spec 3.0: four to six.)*

**Every term is defined on first use** (spec 3.1). Jargon a viewer cannot look up from the slide (*after-image*, *coalesce*,
*fingerprint*, *held versions*, *fan-out*, *rebase*) is defined in the primer vocabulary or on the slide where it first appears,
with its synonyms ("held versions, also called the session's fingerprint"), and a mechanism that is named (*coalesce*) is shown
as code or a sequence once. **The final views must match the narration**: an arrow the narration says was removed is not on the
recap view, a component the narration retires is not in the workspace, and a reader of the recap can say for each container
what it reads and what it writes.

**Versions follow the challenges.** V1 is the first container view. Each challenge whose fix adds a container carries the design
forward as the next version (V2, V3 …), drawn as a delta on the same master layout (boxes never move: `views.json` cuts versions
from one exported view and locks the viewBox). A challenge answered inside one container changes no version; it zooms into that
container's component view instead: the **first** time a challenge enters a container, show its whole component view on a `stage()`
slide (revealed in a few grouped steps), then every zoom of that container is the same picture with the boxes in play marked and
the rest dimmed. The recap shows the last version.

**Ad-hoc box sketches are not used.** Every architecture picture is a view of `workspace.dsl`, runner-ups included.

## 6 · Voices

| Voice | Share | Role |
|---|---|---|
| Candidate (`C`) | about 80–85 % | Drives the whole walkthrough |
| Interviewer (`I`) | under 10 % | Answers clarifying questions; opens each challenge; pushes one level deeper. Neutral, never praises |
| Key line (`V`) | under 8 % | The thesis, the properties, each "if asked, I'd say", the close. Slower |
| Coach (`N`) | under 7 % | "What is graded here", challenge intros and bridges, the mistakes. Never explains the design |

Write narration with written forms (`API`, `202`, `ClickHouse`); the pronunciation map (`META["say"]`, `theory/video/say.py`)
respells them for the voice, captions keep the written form, and the Markdown reverses any respelling (`say_to_prose()`).

## 7 · Picture

### 7.1 Style: clean, light, Google colours and Google Fonts

Full tokens: **`DESIGN-TOKENS.md`**. Every slide is a white card in a thin frame (a #202124 band with a yellow and a grey wedge);
chapter and challenge cards use the four-colour frame with diagonal corner stripes and a large centred title (§7.1 of the tokens:
learned from two author decks, recoloured to Google). Generous margins, one idea per slide. **Plus Jakarta Sans** for titles and
statements, **Inter** for prose, tables, captions and diagram labels, **Roboto Mono** only for code and wire formats. Tables are
booktabs; cards are hairline boxes with a coloured left rule. **Colour means role**: Google Blue for what is in scope and "in focus", Green
**only** for a fix, Yellow for NEW, cache and cost, Red **only** for failure, grey for external systems. In a C4 diagram the role
of a box is its **shape** (person, cylinder, log, bucket, `>_`, component icon), not its colour. The
kit's `video.css` + `google-theme.css` and `c4-diagrams` (`c4draw.py` in `nirmata78/dev-standards`) implement all of this; do not restyle per
question (a view may only set its `box` size and `grid`). The SD-03 diagrams are the approved look (2026-11-28);
`c4-diagrams/tests/test_golden_sd03.py` fails if the renderer drifts from them.

### 7.2 Progressive disclosure: nothing appears before it is spoken about

- Tables reveal one row at a time; traces one event at a time; cards, tiles, strips and lines are each a step.
- **C4 views** reveal in request order (`steps` in `views.json` for a first drawing); a **version** shows carried boxes at once and
  reveals each NEW box with its arrows; a **flow** reveals one numbered arrow per sentence; a **break/fix zoom** reveals each
  BREAKS/FIX pill; the **recap** reveals one mechanism badge at a time. Sequences add one message per step; ERDs one table, **or one
  column group** (`"table.column"` in `order`), per step; ERD deltas reveal only the stage's new columns; state machines one state
  or transition per step; `api_build()` one field group per step; `code(..., reveal=True)` one line per step.
- **An exchange is a sequence diagram, never a table of rows.** Whenever a slide walks steps between participants (pods, stores,
  phones, services) with times, it is drawn with `seqsvg` (participants across, one message or note per reveal, timestamps in
  the labels, the failure in red, the closing number as a note) and shown with `stage()`. A `trace()` timeline table is left only
  for what has no messages (pure geometry is a figure; one actor's wall clock), and under derivation-first it needs
  `trace(..., why_table="…")` or the build fails.
- **One mental step per slide** (issue #18): a slide introduces one number, one field group, one column group, one entity
  boundary or one mechanism step. Progressive slides are **deltas**, never a re-narration of what is already on screen.
- Narration places the steps with `[+]`, `[+N]`, `[+*]`; `gen.py` refuses a slide that leaves anything unrevealed
  (`REVEAL_REPORT=1 python3 gen.py` lists every mismatch at once). A slide with more than ~12 steps is two slides.
- Statement slides (thesis, "if asked", chapter cards, interviewer questions) are shown whole.

### 7.3 Captions are files, never pixels

No caption band and nothing burned in. The build writes `NAME.srt` (cues ≤ 2 lines of ≤ 42 characters, the speaker named on a
change) and `NAME.vtt` (`<v Name>` voice spans) beside the MP4; the MP4 has no subtitle stream. Upload the `.srt` to YouTube.

### 7.4 C4 diagrams: one workspace, every view derived (c4-diagrams)

Every architecture picture comes from **`<solution>/workspace.dsl`** rendered by **`c4-diagrams@dev-standards`** with
**`<solution>/views.json`**:

| Need | `views.json` |
|---|---|
| the context (L1) | the exported `systemContext` view, `"slot": "stage"`, a cross-shaped `grid` (the system in the middle), `steps` in narration order |
| the master container view | the exported `container` view containing every container that ever appears, with a `grid` designed so V1 sits in the middle and later versions fill the edges |
| a component view (L3) | the exported `component` view, `"slot": "stage"`, a `grid` of ≤ 4 columns × 3 rows (or 5 × 4 with one-line descriptions), grouped `steps`: shown whole the first time a challenge enters the container |
| V1, V2 … | `"from": "containers"` + `"hide": [...]` for boxes not built yet + `"new": [...]` for this version's boxes — the viewBox is locked to the master, so **boxes never move** |
| a numbered flow | `"from"` + `"flow": ["a->b", …]` |
| a break or fix on the container view | `"breaks": [...]`, `"fix": [...]`, `"focus": [...]` |
| a component zoom | `"from": "comp-x"` + `"keep": [2–4 components]` + `"breaks"`/`"fix"`: the rest of the component view dims, nothing moves (no `crop`) |
| mechanism badges | `"badges": {"alias": "M1 · Dedup"}` |
| the alternate path | its own exported view + `"alternate": [...]` |
| a runner-up (§4.2) | **on the whiteboard**: `"from"` the master (or a board view = master + the runner-up's own boxes in free cells) with V1's `"hide"`, + `"runner_up": [...]`: drawn like ALTERNATE, labelled RUNNER-UP (the diagrams stage translates it for `c4-diagrams`, and refuses a runner-up with its own layout) |

Rules (`c4-diagrams`, 2026-11-28 — c4model.com look, Google palette): `!identifiers hierarchical` and
`!impliedRelationships false`; arrows in **C4 "uses" direction** (from the reader to what it reads); every relationship has a
**technology** (`a -> b "Reads hour H" "Kafka"`, drawn as `[Kafka]`); shapes by tag (`Database`, `Queue`, `Bucket`, `App`, `External`);
a box description is one short line (≈ 20–28 characters) and a technology one or two words, because the `[Container: …]` line and
the description are 18–19 px on the frame; every exported view has a `grid` in `views.json` (externals outside the block of
containers or components in scope; neighbours that talk adjacent); the master container view ≤ 11 elements in ≤ 3 rows × 5 columns.
Non-C4 pictures (sequences, ERDs, state machines, budget bars, figures) come from `video/diagrams.py` with the kit's `seqsvg`,
`erdsvg`, `statesvg` and `figsvg`. **No PlantUML anywhere.**

**ERDs** (`erdsvg.ERD`, gated in the diagrams stage since 2026-11-29): place a lower row with `y=d.below("a", "b")`, never a
guessed number (tables at least 32 px apart); anchor a relation at the columns it joins (`src="l:@tier_id", dst="r:@tier_id"`,
`via="elbow"`), never at a fraction of the box; no relation line crosses a table; captions wrap inside their table; call
`d.legend()` so the header colours (durable · the table the design hinges on · in memory · log or external) are named on the
picture. The gate names the table and the fix.

### 7.5 Fit and readability at 1080p (measured, not eyeballed)

- **Minimum text on the frame**: 22 px for slide text, **18 px for diagram labels**. Two gates measure it: `c4-diagrams`'s at
  render time (per view and slot: `stage` 1800 × 860, `full` 1704 × 780) and `check_layout.py` on the whole deck before any frame.
- **Caps per slide**: about 95 words on screen, 7 table rows, 12 reveal steps, a figure plus at most two strips and the Rejected line.
- The layout gate **fails the build** on overflow, overlapping text, a label wider than its box, small text or long code; dense
  slides and full redraws of one canonical picture are warnings to act on. Fix the slide or the view; never lower a limit to pass.
- A C4 view goes on a **`stage()`** slide (diagram only, the same kicker-over-title header as every slide in a compact size;
  `stage()` refuses a kicker or title that would wrap). A zoom with
  explanation uses **`zoom()`**: the picture on a stage slide, then its cards (naive answer, break, mechanism, coverage, Rejected)
  at reading size on the next slide, the narration split where the figure's steps end. Never put a C4 view above a strip of cards:
  it lands under 14 px. Sequences go on `stage()` when they are tall.
- Tables reveal row by row. An unrevealed row is invisible but **keeps its space**, so nothing moves: column widths and row
  heights are those of the full table from the first step, and the bottom rule sits under the last visible row (no empty ruled
  rows); before the first row it sits under the header. The gate measures every element and text run and fails
  (`reveal_shift`) when anything already on screen moves by more than 1 px between steps.
- The video opens on **`title_slide()`** (slide 0, spoken inside chapter 1): badge, title, scale chips, one subtitle, on the
  four-colour frame. The thumbnail is the same card. A deck that does not call it gets one built from `META` (problem ID,
  topic, level, optional `META["scale"]` chips), so no video can start without a title screen; write your own for the scale
  chips and the spoken line. Keep thumbnail chips and subtitle to one line each: look at the PNG.
- Statement slides (the core thesis, "if asked", the crossover, the close) show a heading and short takeaways
  (`key([...], heading=…)`, `say_slide([...])`), not a transcript of what the voice says.

### 7.6 Devices

Question titles on challenge slides; chip strips under titles that carry numbers; the stage ribbon on chapter cards; traceability
tags on API slides; the budget as one bar; the symptom-pair table in the observability challenge.

### 7.7 Code on slides

**Pseudocode by default** (`pseudo()`); a real language only when its idiom is the lesson; wire formats as they are on the wire.
At most **56 characters a line and 12 lines**; the lines the narration is about marked (`hl=`). Google tokens only; no red or green.

## 8 · Language

- **Precision statements.** Name the guarantee exactly ("at-least-once delivery plus dedup on an ID minted at the source").
- **Label every number**: illustrative, initial target, or measured.
- **Mechanism before brand, then the brand**, against the rejected alternatives.
- **Bridges are spoken**: "that fix creates the next question".
- Write for the ear: short sentences, one idea each. Walk every diagram element by element, in reveal order.

## 9 · One source: the video and the Markdown design

`video/src/*.py` is the only authored text. `gen.py` writes three things from it: the deck and the narration script (build
intermediates, deleted after the video) and **`SD-NN_<Title>_Reference_Design.md`** (tracked) via `dsl.write_reference_markdown()`:

- GitHub Pages front matter (`layout: reference-solution`, `title`, `description`, `question_id`, `level`, `tags`) — no LaTeX or
  Pandoc keys;
- every chapter and sub-chapter as a heading; every slide as a section with its visual — tables, code blocks, `$$` formulas and
  figures embedded straight from `video/svg/` (no copies) — and the narration beneath it: the candidate as prose, the interviewer as
  quotes, "If asked, I'd say" as `> [!TIP]`, the coach as `> [!IMPORTANT]`;
- an **Implementation Lab & Reproducible Workspace** section linking `workspace.dsl`, `views.json`, `stack.json` and `video/src/`.

Nothing in the Markdown is edited by hand; `md_github.py` lints it (figures exist, no bare property codes, no Pandoc keys).

## 10 · The canon check

Before the outline is final, list the points the standard treatments of this question make. Each is either **covered**, with the
slide where, or **dismissed aloud**, with the reason. The list goes in the video's README, not on screen.

## 11 · The deliverables, and nothing else

```
solutions/SD-NN-<slug>/
├── SD-NN_<Title>_Reference_Design.md   generated, tracked
├── stack.json                          tracked: technologies, rejected rivals, challenge rejections
├── workspace.dsl                       tracked: the one C4 workspace (c4-diagrams)
├── sheet.json                          tracked: the one-page recap sheet's data (§11.1)
├── SD-NN_<Title>_Recap_Sheet.pdf       generated, local only (gitignored): the landscape A4 page to print
├── social.json                         tracked: the animated social card's data (§11.2)
├── views.json                          tracked: every derived view
└── video/
    ├── OUTLINE.md  README.md            tracked
    ├── build-video.sh                   tracked: calls scripts/ref_solution.py
    ├── diagrams.py                      tracked: sequences, ERDs, state machines, figures
    ├── svg/                             tracked: every SVG with its .steps.json and .meta.json (shared by video and Markdown)
    ├── src/                             tracked: gen.py and the chapter files
    ├── publish/                         tracked: meta.json, youtube.md, youtube-title.txt, youtube-description.txt, deck.json, thumbnail.png, linkedin.md, recap-sheet.png (the sheet's preview), social-card.gif (§11.2)
    └── <slug>-reference.mp4 · .srt · .vtt   local only (gitignored)
```

No PDF, no booklet sources, no `diagrams/` copies of the video's SVGs, no slides HTML, frames, scripts or layout reports after the
build (`ref_solution.py clean`; `--keep-intermediates` keeps them for debugging), no `.v*-retrofit-*` snapshots (git keeps history).

### 11.1 · The recap sheet: one A4 sheet per question, printed on both sides

A landscape A4 sheet, front and back, printed in colour on both sides and re-read before an interview (`kit/sheet.py`, stage
`sheet`, part of `author`). Numbered in reading order, row by row. **Front:** the final design (the recap container view, badges
included, unnumbered hero) **· 1 Scale · 2 Functional requirements** (with what is out on purpose) **· 3 Non-functional
requirements · 4 Estimates** (number, arithmetic, what it forces) **· 5 API** (call, what it returns, the FR it serves) **· 6 How V1
became Vn** (V1 in one line, then one row per challenge: the push, what breaks, the fix with its mechanism in bold, the version)
**· 7 Ask first & traps** (`ask`: 3 clarifying questions with their answers; `traps`: 2 mistakes and what to do instead).
**Back:** **8 Inside the most important container** (its badged `recap-<comp>` view) **· 9 Key contracts** (2–4 wire formats,
events, scripts or decision orders, verbatim; `# / -- //` comments print muted, `**invariants**` print bold) **· 10 Data model**
(the ERD) **· 11 The stack and the rival each beat** (from `stack.json`) **· 12 Ops, SLIs, cost & org** (`back.ops`: `sli` the two
signals that catch a silent failure, `cost` the top bill and its levers, `rollout` the canary and the kill, `org` the team seams
and their contract).

Colour is semantic and duplex-safe: light tints with one crisp accent and dark ink, no solid blocks. **Red means the crux** and
nothing else: the rows named by `crux` (`{"estimates": [n], "challenges": [n]}`, 1-based), the ERD's hinge table, the traps.
C4 relationships are coloured by what they do (read blue, write amber, async or control dashed purple) from their labels;
`flows` (`{"<from>-<to>": "read" | "write" | "async"}`) corrects one, and the stage's JSON lists every classification to check.
The video's SVGs stay in the locked grey look: the sheet recolours its own copies. **The containers wear their version**: V1,
the minimum that works, stays white with a dark grey frame; everything a challenge added is ocean blue, lighter to darker for each later version,
with a `V2`/`V3` chip on its corner, and the key above the picture names V1 · MVP and each later version. The versions come from
`views.json` (`v1` … `vn` derived from the master view: a container belongs to the first version that shows it), so nothing is
written by hand; an external system or person added later wears the same blue, those there from the start keep their look.
The version cells of "How V1 became Vn" carry the same colour, so the table and the picture read together. The ramp is sky/ocean blue,
kept apart from the royal blue of the read arrows; amber and purple are the other flows, red is the crux. The header carries the track and level
(`--level`, default `EM · Staff L6/L7`), the archetype pill and the side (`FRONT · 1/2`). Each side picks its own split (hero row
against the bottom row; the back's diagram column against its text column) to fit the text and print the diagrams largest.

The data is `sheet.json`: short forms of chapters 1–4 in the solution's own words and numbers, never new claims. The gate refuses
a missing field, a section with too many rows, a malformed recall field, a section that overflows its box, a side that runs past
its page, text under 6.5 pt or diagram labels under 5 pt as printed; a sheet without `ask`, `traps`, `crux` or `back.ops` renders
without those parts and warns. Worked examples: `solutions/SD-08-news-feed/sheet.json`, `solutions/SD-26-feature-flags/sheet.json`.

### 11.2 · The social card: one animated page that advertises the solution

A single 1080 × 1350 (4:5) page for LinkedIn, X and the GitHub README (`kit/social_card.py`, stage `social`; `social-check`, the
HTML and the gate without media, is part of `author`). Top to bottom: **the header** (the `SD-NN · DOMAIN` pill in the
archetype's colour, the title, a one-line thesis, the `design-room` mark) **· the KPI ribbon** (4–5: volume, peak, p99,
availability or durability, the extreme outlier) **· the hero**: the final container view drawn again by c4-diagrams on the
card's own canvas, without descriptions or badges, so its labels stay ≥ 12 px on a phone (the video's SVGs are untouched),
relationships coloured read cyan, write amber, async dashed violet, every edge label on a plate with a halo **· four cards**:
core APIs (method pills), deciding math (`number → decision`, the crux row), core data model (the hinge store in coral),
trade-offs (`✓` the choice, `✗` the rival, the number) with one ops guardrail **· the footer** with the repository.

**Only the packets move.** Text and boxes are static; one loop (10–12 s, default 11) runs the write path (amber packets along
`paths.write.legs`), the read path (cyan, `paths.read.legs`) and the crux spotlight (a coral glow on `crux.elements`, `crux.edges`
and the `crux.math` row), which eases back to the frame at t = 0, so the loop is seamless. `window.__seek(p)` sets every style
from p alone; frames are screenshotted one by one and piped to ffmpeg, never screen-recorded. **The only output is
`video/publish/social-card.gif`** (900 × 1125, 15 fps, two-pass `palettegen`/`paletteuse`, under 8 MB, tracked so the README
and posts can use it); the page and the video it is cut from live in a temporary folder. Flags: `--theme dark|light` (dark by
default: it stands out on LinkedIn's white feed), `--aspect 4:5|16:9`, `--duration 10–12`. When the master grid makes two edge
labels collide on the card's smaller canvas, `social.json` may carry its own `grid` for the hero (SD-12, SD-47).

The data is `social.json` (schema: `schemas/social-card.schema.json`), copied from `sheet.json`, `stack.json` and the reference
design: no new figure. A leg is `"a->b"` in the direction the data moves; the view's arrow may point either way (an event a
consumer reads). The gate refuses a missing field, a leg or crux key that is not in the view, a card or the phase pill that does
not fit, text under 12 px, overlapping edge labels and a loop whose last frame differs from its first; an edge label grazing a
box is a warning. Worked example: `solutions/SD-08-news-feed/social.json`.

## 12 · Acceptance checklist

A reference solution is not done until every line holds.

- [ ] Six chapters in order; the ribbon shows the current one on every chapter card; 60–120 minutes typical (longer only for derivation, hard limit 300), with words and slides per chapter reported against the outline budget
- [ ] "Before you watch" (assumed vs explained here) opens chapter 1; a leaned-on domain concept has its background primer before first use and a `theory/` chapter (§3.7)
- [ ] "What this question grades" near the start; the scale line opens chapter 1 and every number traces back to it
- [ ] Properties stated as safety and liveness with slugs; every mechanism names the property it protects
- [ ] C4 context (L1) in chapter 1 with sync and async boundaries drawn distinctly
- [ ] Chapter 2 (spec 3.1): 1–2 deciding numbers, each derived (`derive()`: givens with sources, numbered LaTeX equations) then a causal chain with `used_in` resolving to later slides; every other number one row of `brief()`, including the contention estimate when the crux is a race and the derived latency budget *(spec 3.0: 5–7 causal chains and a summary table)*
- [ ] Chapter 3.1: one journey per core FR; each contract built field by field with `api_build()`, every field tagged; unneeded fields cut aloud; the interfaces table; (spec 3.1) the contract written formally (`spec()`: OpenAPI / AsyncAPI / protobuf) with request/response pairs (`wire()`), and the rule for choosing between kinds of change
- [ ] Chapter 3.2–3.3: the conceptual Chen ERD and a naming slide for each non-obvious entity; the physical model built column group by column group; no column before the problem that needs it (`since`); the lifecycle as a state machine with only what the FRs need, staged when it grows, each stage shown as a delta and the final machine in the recap
- [ ] V1 is the C4 container view with technologies; its happy path is one numbered flow
- [ ] A mature V1 (every mechanism the happy path needs, one level down) and 3–4 challenges (spec 3.1; 4–6 at spec 3.0), every beat of §5; each fix one level down with a Rejected line and its ERD/API deltas; the last is observability; each ends with "if asked, I'd say"
- [ ] Every log or queue shown with its topology (topics, key and why, partitions, retention, consumers and how they read); every jargon term defined on first use; the recap views match the narration (no retired box, no removed arrow)
- [ ] The crux challenge: options matrix → 1–2 runner-ups (drawn on the V1 whiteboard marked RUNNER-UP, how it works and where it breaks as sequence diagrams tied to a chapter-2 number, what the pick keeps) → the pick's mechanism
- [ ] Versions V2, V3 … are deltas of one master layout (0 px shift); each container a challenge enters is shown as its whole component view once, and its zooms dim that same picture; no ad-hoc sketches, no PlantUML
- [ ] Mechanisms, options and technology cards appear inside the challenge that needs them; no separate theory chapter or technology tour (the §3.7 primer teaches only a leaned-on concept)
- [ ] The alternate path is shown, marked ALTERNATE, with what it gives up and the crossover number
- [ ] The recap shows the final view with mechanism badges, every component view the design opened (badged), the whole physical ERD once, the stack table from `stack.json`, the mistakes and the follow-ups
- [ ] The ERD passes the diagrams-stage gate (rows by `below()`, relations on their columns, a legend)
- [ ] `sheet.json` (front and back) is written and `ref_solution.py sheet` exits ok; the printed sheet reads as the whole design
- [ ] `social.json` is written and `ref_solution.py social-check` exits ok; after `social`, frames of the GIF from the write, read and crux phases are looked at
- [ ] `ref_solution.py diagrams` exits ok (`c4-diagrams` gate, no unknown alias); `deck` reports **0 failures** and no redraw warning
- [ ] `ref_solution.py markdown` exits ok; the Markdown is generated, not edited, and renders on GitHub
- [ ] `ref_solution.py author` exits ok (this adds `meta-check`: the publish data and the pronunciation keys)
- [ ] Every table, trace and diagram is revealed step by step in request order; every step-by-step exchange is a sequence diagram, not a table
- [ ] `.srt` and `.vtt` beside the MP4; no subtitle stream; cues ≤ 2 × 42 characters
- [ ] Nothing in §11's "no" list is left in the solution folder after the build
- [ ] Third-party material: nothing copied; ideas and structure only, in our own words and drawings
