# System design: building blocks and concepts, a narrated course

Twenty-four parts, about 11 hours, at Staff depth: 242 concepts and 22 building blocks, each explained
far enough to survive three "why?" in a row. Every part is one source file with slides and narration
together. `course.py` compiles it, renders the slides, voices it with Kokoro, and builds a 1080p MP4
in the Google theme with chapters, and caption files (`.srt`, `.vtt`) beside it to upload with it.

The videos are not committed. They are built into `theory/video/out/` (gitignored) inside the repository
and stay there; never `~/Movies`, Google Drive or anywhere else.

## The parts

| Part | Title | Length | Chapters | Concepts |
|---|---|---|---|---|
| 1 | Estimation that changes the design | 38:36 | 15 | 11 |
| 2 | Consistency, time and failure | 48:15 | 19 | 15 |
| 3 | Consensus | 27:11 | 14 | 8 |
| 4 | Coordination services | 28:14 | 11 | 6 |
| 5 | Replication | 41:10 | 18 | 14 |
| 6 | Partitioning and placement | 32:58 | 15 | 11 |
| 7 | Storage engines and blob storage | 42:45 | 19 | 15 |
| 8 | Transactions and concurrency control | 33:16 | 14 | 10 |
| 9 | Caching | 33:42 | 15 | 11 |
| 10 | Logs, queues, streams and sketches | 45:17 | 21 | 17 |
| 11 | Networking, the edge and API contracts | 42:28 | 20 | 16 |
| 12 | Rate limiting and overload control | 27:03 | 13 | 9 |
| 13 | Reliability patterns | 36:41 | 18 | 14 |
| 14 | Observability and time-series storage | 26:51 | 15 | 11 |
| 15 | Scheduling and control planes | 25:39 | 13 | 9 |
| 16 | Security, operating and evolving systems, the manager layer | 41:51 | 22 | 18 |
| 17 | The building blocks | 18:32 | 11 | 22 |
| 18 | Geospatial indexing | 10:21 | 6 | 5 |
| 19 | Feeds and fan-out | 11:17 | 7 | 6 |
| 20 | Feature flags and config delivery | 10:51 | 7 | 8 |
| 21 | Short codes and redirects | 8:39 | 6 | 7 |
| 22 | Local-first sync | 9:53 | 7 | 6 |
| 23 | Stream processing and time | 8:29 | 6 | 6 |
| 24 | Columnar storage and table formats | 9:13 | 5 | 9 |
| | **Full course** (`SD-Full-Course.mp4`, 317 chapters) | **10:59:22** | | **264** |

Parts 18 to 24 follow `theory/` chapters 10 to 16.

`INDEX.md` lists every concept with its part, section and timestamp. Task videos cite those rows
instead of teaching a concept again.

## Files

| Path | What it is |
|---|---|
| `src/chNN.txt` | The source of part NN: slides (`= type flags \| kicker \| title`), concept markers (`@ ID`), narration (`N:` narrator, `V:` the line to say, `I:` interviewer, `C:` candidate) |
| `concepts.tsv` | The concept register: `id · name · tier · part · form`. Drives `coverage` and `INDEX.md` |
| `diagrams/pNN.md` | Figure specifications, one section per figure |
| `diagrams_pNN.py`, `dg.py` | The figures as code (shared helpers in `dg.py`) → `svg/pN-*.svg`. Part 17 reuses figures from earlier parts |
| `course.py` | The builder (commands below) |
| `build_cached.py`, `say.py`, `render_check.py` | Voice cache, spoken-only respellings, frame render with an overflow check |
| `sd.css`, `deck.css`, `video.css` | Slide styles |
| `google.css` | The look since 2026-12-05, over the files above: the `/reference-solution` frame-and-card slides, four-colour title and section cards, fonts from `pdf-kit/google-theme.css`; `dg.py` recolours the figures to match. Series built with `--root` keep the older look unless `series.json` says `"theme": "google"` |
| `claims/pNN.md` | The arithmetic ledger of each part: every derived number with its expression, recomputed by `claims_check.py` |
| `claims_dump.py` | Prints the slides of a part that carry numbers, as input for a ledger |
| `companion/SD-Building-Blocks-Companion.md` | The written companion, extracted from the sources by `course.py companion`; `build-sd-booklet.sh` turns it into a PDF (the PDF is gitignored) |
| `tests/` | `test_course.py`, the sample part `sample.txt` and its golden output |
| `INDEX.md` | Generated: concept → part → section → timestamp |

## Source format

One file per part, `src/chNN.txt`. Lines are read top to bottom.

| Line | Meaning |
|---|---|
| `#! title:` / `#! short:` | Part title; the short form goes in the footer |
| `## n.m Title` | A section: a title card with pauses around it. The next line must be one `N:` sentence saying what the section is about; it is spoken and printed on the card (the builder lints a missing one) |
| `= type flags \| kicker \| title \| …` | A slide. Types: `th` (a line to remember), `cards c2/c3/c4`, `tiles`, `list`, `table` (`sm` for small), `dia` (first body line names an SVG), `panel trap\|key\|watch\|note\|now`, `math`, `code <lang>`, `probe`, `cmd`, `shot`. Flags `new`, `aux`, `r` (red kicker) |
| kicker `… · From the ground up` | A foundation slide (green kicker): the idea in plain words, with an everyday example, before the interview-depth slides |
| `= math` body | Rows `$$ LaTeX $$ :: what it means` (KaTeX → MathML via `tex.js`), at most four, plus `~ lead` lines. Inline `\( … \)` LaTeX works in any slide text |
| `= code <lang>` | Real code only, highlighted by `hl.js` (`sql http python json yaml go proto bash java ts ini`). Lines under ~70 characters, at most ~14. Arithmetic goes on a `math` slide, comparisons in a `table`, flows, budgets and timelines in a `dia` |
| `@ ID` | The concept this slide homes (`concepts.tsv`) |
| `> text` | The slide's bottom line; on a staged slide it fades in about 60% through the narration |
| `+++` | Hide the body lines below it until a `[reveal]` line in the narration |
| `N:` `V:` `I:` `C:` `E:` | Narrator, the line to say (slower), interviewer, candidate, aside. No symbols in speech; under ~100 words a line |
| `[pause: S]` | Silence of S seconds. Pauses between slides, around title cards and after reveals are added by the builder (`PACE`, `PAUSE_AFTER`, `PAUSE_BEFORE` in `course.py`), and `build_cached.py` adds short beats between sentences |

KaTeX and highlight.js live outside the repository: `(cd ~/.cache/sd-course/node && npm install katex@0.16.11 highlight.js@11.10.0)`.

## Commands

```bash
cd theory/video
./course.py compile [NN…]      # lint and counts; writes ~/.cache/sd-course/build/chNN/
./course.py frames  [NN…]      # 1080p frames, overflow check, SD-Part-NN-slides.pdf
./course.py video   [NN…] -j3  # MP4s; only changed narration lines are re-voiced
./course.py coverage           # every concept homed exactly once, in its part
./course.py merge              # SD-Full-Course.mp4, chapters combined
./course.py index              # INDEX.md, with timestamps once the MP4s exist
./course.py companion [NN…]    # companion/SD-Building-Blocks-Companion.md
(cd companion && ./build-sd-booklet.sh SD-Building-Blocks-Companion)   # companion PDF
./claims_check.py [NN…] --write   # recompute every derived number in claims/
python3 -m unittest discover tests  # builder tests (from theory/video)
```

To fix a mispronounced term, add a respelling to `say.py` (never respell in a transcript), rebuild
the parts that speak it, then `merge` and `index` again.

## The reading plan

The course assumes some chapters have been read and does not retell them. Chapter numbers and
titles were checked against the books' online tables of contents on 2026-11-12. DDIA is the first
edition (2017). "Must" means assumed read.

| Source | Must read | Read when the part needs more |
|---|---|---|
| **Site Reliability Engineering** (free at `sre.google/sre-book`) | ch. 3 Embracing Risk · ch. 4 Service Level Objectives · ch. 6 Monitoring Distributed Systems · ch. 19 Load Balancing at the Frontend · ch. 20 Load Balancing in the Datacenter · **ch. 21 Handling Overload** · **ch. 22 Addressing Cascading Failures** · ch. 23 Managing Critical State · ch. 24 Distributed Periodic Scheduling with Cron · ch. 26 Data Integrity | ch. 2 The Production Environment at Google · ch. 17 Testing for Reliability · ch. 25 Data Processing Pipelines · ch. 27 Reliable Product Launches at Scale |
| **The Site Reliability Workbook** (free at `sre.google/workbook`) | ch. 2 Implementing SLOs · ch. 5 Alerting on SLOs · **ch. 12 Introducing Non-Abstract Large System Design** (read it twice) · ch. 16 Canarying Releases | ch. 11 Managing Load · ch. 14 Configuration Design and Best Practices · ch. 17 Identifying and Recovering from Overload |
| **Designing Data-Intensive Applications** (1st ed.) | ch. 5 Replication · ch. 6 Partitioning · ch. 7 Transactions · ch. 8 The Trouble with Distributed Systems · ch. 9 Consistency and Consensus · ch. 11 Stream Processing | ch. 3 Storage and Retrieval · ch. 1 (percentiles, load) · ch. 4 Encoding and Evolution · ch. 12 (end-to-end argument, request IDs) |
| **Software Engineering at Google** (free at `abseil.io/resources/swe-book`) | — | ch. 15 Deprecation · ch. 22 Large-Scale Changes · ch. 14 Larger Testing · ch. 1 (Hyrum's Law) |
| **Papers** | Raft (extended, sections 5 and 8) · "The Chubby Lock Service" · Spanner (sections 3 and 4) · "The Tail at Scale" · "Scaling Memcache at Facebook" (section 3) | Bigtable · Dynamo · GFS and the Colossus posts · Borg · Monarch · "The Dataflow Model" · "Paxos Made Live" · Kleppmann, "How to do distributed locking" |

## How it was checked

- Zero lint and zero overflow on every frame of all 24 parts; coverage 264 of 264 concepts.
- Every derived number recomputed (`claims/`, 363 derived rows, none off); wording notes for the author are
  at the end of some ledgers.
- Each MP4 (2026-12-05 render): 1920×1080, H.264 and AAC, no subtitle stream, `.srt` and `.vtt` beside it, the last cue
  within the video.
- Pronunciation: parts 1 to 17 were checked term by term on 2026-11-12. For parts 18 to 24 only three one-minute
  excerpts per part were transcribed with Whisper.
- Looked at: the new figures of parts 18 to 24 and sample frames and companion pages, not every frame.
  **Nobody has watched the course end to end.**
- Not yet re-checked: the Google Cloud product roles in part 17 against the Architecture Center.
