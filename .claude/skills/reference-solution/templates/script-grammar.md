# Script grammar — reference-solution video (six-chapter, C4-first format)

Speakers: `C` candidate (drives), `I` interviewer, `V` key line (slower), `N` coach (grading notes, challenge intros, bridges).
Write written forms (`API`, `202`, `ClickHouse`); the pronunciation map respells them for the voice and the Markdown keeps them.

**Reveal markers.** `[+]` reveals the next unit of the slide (a table row, a trace event, a card, a strip, the next box, arrow, pill
or badge of the figure), `[+N]` the next N, `[+*]` the rest. One to three sentences after each marker, about exactly what it
revealed. Lines before the first marker are spoken over the empty frame. `gen.py` refuses a slide whose markers do not cover its
units; `REVEAL_REPORT=1 python3 gen.py` lists them all.

```
## 1 Prompt, questions and context                    chapter(1, …)
plain before-you-watch  [+] C: Assumed: <what is not explained>.  [+] C: Explained here: <the leaned-on concept, where; the theory chapter>.  (GUIDELINES §3.7)
qs  prompt            I: <the prompt, verbatim>.
dia hook              C: <one hour / one request / one record, three numbers>. The whole design is about <…>.
plain graded          N: Five axes, one at a time.  [+] N: Requirements. Weak: … Strong: …  (×5)  [+] C: <the rule I keep all round>.
key thesis            V: <thesis>.
plain scale           C: The scale first.  [+] C: <volume>.  [+] C: <total>.  [+] C: <peak and cause>.  [+] C: So I size for <the peak and its hottest key>.  (the note line states that
                      design consequence; never a promise about the rest of the video such as "every number starts from these")
qs clar ×4–6          C: <question>?  [+] I: <short, decisive answer>.  C: <what it moves in the design>.
plain FRs · NFRs      one requirement per [+]
plain properties      V: ps("S1"): <…>.  (one per [+]; liveness by C)
plain scope           [+] C: In scope …  [+] C: Out, on purpose …  [+] C: <the one out-of-scope item worth saying aloud>.
stage c4-context      C: Before any boxes inside it, the system in its context.  [+] one actor or system per step, naming HTTPS vs event.
stage background ×2–4  Background · <concept> n of N: pictures first, one idea per [+], public sources named aloud; then one
                      vocabulary table, term · meaning · where it is used.  (only for a concept a number, the data model or V1 leans on)
key core              V: The core is <N> things: <…>.   N: <what was graded in this chapter>.

## 2 Estimates                                         chapter(2, …)
derive ×1–2           C: <which number decides the design, and why this one>.  [+] one given per [+]: symbol, value, source.
                      [+] one numbered equation per [+], read aloud with its gloss; the last is the result.   (ref=…)
estimate ×1–2         (deciding=True, same ref) the four beats, short: the derivation was the slide before.
brief                 C: <every other number, one line each>.  [+] one row per [+]: number, its consequence, where it is used.
                      (spec 3.0 instead: estimate ×5–7 and a summary table)
estimate (3.0) ×5–7   C: <the question this number answers>.  [+] C: <calculation from the scale line>.  [+] C: <the threshold,
                      named and labelled; "not crossed" is allowed>.  [+] C: <the naive design and exactly how it breaks here>.
                      [+] C: <what it forces>.  [+] C: <where you will see it again>.   (ref=…, kind="contention" | "budget")
dia budget            C: <the budget by subtraction from the NFR, and what the spare is for>.
plain summary         one number · arithmetic · decision per [+]   (spec 3.0 only)

## 3 API and data model                                chapter(3, …)
subchapter 3.1        N: one journey per functional requirement.
stage journey (seq)   C: FR<n>: <the actor>.  [+] one message per step, saying what is known there and what must happen next.
api_build             C: <why this method, path, sync or async: an NFR or a number>.  [+] one field group per step, with what
                      needs it (FR, property, consumer).  End on the response.
spec ×2–4             C: <the same contract, the way a team hands it over>.  [+] one line per [+]: OpenAPI 3.1 / AsyncAPI 3.0 /
                      protobuf, 12 × 56 per slide.   wire ×1–3: a request and its response, on the wire.
plain / cards         a number that decides a contract choice (polling vs push); the field audit: one cut field per [+], said aloud
plain table           the interfaces, one per [+]
subchapter 3.2        N: which things, how they relate, why each is called what it is.
stage erd-concept     one entity or relationship per [+]; end on the cardinality that is the protected property
plain naming          one boundary per [+] (hot/cold, mutable/static, contended, owner, store); end on the name it earns
subchapter 3.3        N: the same physical model, a few columns at a time.
stage erd step ×2–3   [+] one column group per step, each with the journey step, transition or rule that needs it
dia state             one state or transition per [+]: only what the FRs need (the timers come with their challenge)

## 4 The design, driven by challenges                  chapter(4, …)
stage v1              C: Version one, in the order a request travels.  [+] one box per step.  End: why it is correct.
stage flow-v1         C: The happy path, numbered, once.  [+] One: …  (one arrow per step)
tech ×1–2             ST.say("<id>")   (cards for V1's containers)

challenge(n, T, "<title>", "<the interviewer's question>", ["N: <one-sentence intro>"], crux=…, race=…)
trace (a sequence)    C: The trace.  [+] one message or note per step, concrete IDs, times and numbers.  Last line: why the naive answer fails.
dia/stage break       [+] C: <view>. <component> is marked.  [+] C: The naive answer: …  [+] C: But …   (pill, then the two strips)
plain options         C: <N> options.  [+] one per row; the rivals that fail on one obvious axis in one sentence; the pick "to be earned"
runner_up ×1–2        view: [+] one box per step in request order, then the RUNNER-UP pills · how: [+] one step per row ·
                      breaks: [+] one failing event per row, then [+] the chapter-2 number · keeps: [+] keeps  [+] adds
mech_slide            C: The mechanism.  [+] C: It protects ps(…).  [+] how  [+] rules out  [+] costs
stage/dia sequence    one message per [+]   (when the mechanism is a protocol)
stage vN | dia fix    C: <delta>.  [+] new box or FIX pill per step.  [+] C: one level down …  [+] covers / does not  [+] C: Rejected: <tool>. <why>.
plain pseudo          C: As pseudocode, key lines marked.  C: Line n: …  C: Why it works: …
stage erd delta       C: <what this mechanism needs in the store>.  [+] one NEW column group or table per step
api_build delta       C: <what changes on the wire>.  [+] one NEW field per step (delta=True; known lines as "old")
tech                  ST.say("<id>")   (the first time this container matters)
push                  I: <what if the fix fails / 10× / replay / the checker is wrong>?
cards | dia           the second fix or the honest limit, one card per [+]
say_slide([3 bullets]) [+] V: If asked, I'd say: <first part>.  [+] V: …  [+] V: …   N: That fix creates the next question: <…>.

## 5 When you don't need all this                     chapter(5, …)
dia alt               [+] C: <what goes away>.  [+] C: <the one cluster / box that does it all>.  [+] how  [+] what it gives up
key crossover         C: <the arithmetic from chapter 2>.   V: Below <N>, I'd ship this, and say when I'd switch.

## 6 Recap                                             chapter(6, …)
stage recap           C: The final design.  [+] one mechanism badge per step.
stage erd-physical    C: the whole physical model, once (reveal="none"), and which challenge added what.
stage recap-<comp> ×n C: One level down, inside <container>.  [+] one component badge per step.  (every component view a
                      challenge opened; ref_solution.py deck refuses a recap without them)
plain stack           ST.summary_say()  + N: naming a product is not the signal …
plain mistakes        N: one mistake and its instead per [+]
followups             C: one follow-up and where to start per [+]
key close ([bullets])  [+] per bullet over V: <the thesis again>.   C: Thanks for watching. The written design, generated from this same script, is linked below.
```
