---
name: reference-solution
description: Build, rebuild, re-cut or plan the design-room reference solution for one question-bank ID — a candidate-led video in six chapters, 60–120 minutes typical (longer when warranted, hard limit 300), that teaches the derivation and not just the finished design (prompt + clarifying Q&A + C4 context, back-of-the-envelope as causal chains (number → threshold → naive design breaks → what it forces), API derived from one journey per requirement field by field, data model from entities and names to columns added one group at a time, the design as a C4 container view V1 that evolves V2 → V3 … through 4–6 interviewer challenges with the 1–2 closest runner-ups deep-dived before the pick, mechanisms, C4 component zooms, technology cards and ERD/API deltas introduced just in time, the alternate simpler path, recap with trade-offs and follow-ups), the Markdown reference design generated from the same source (GitHub Pages ready), a two-sided A4 recap sheet to print, every C4 picture from one C4 workspace (`workspace.dsl`) via `c4-diagrams@dev-standards`, and the YouTube/LinkedIn publish kit. Two phases: the agent authors and runs only the seconds-long gates (ref_solution.py author); videos are rendered later from a terminal with no AI (ref_solution.py batch, many at once). Staged and deterministic (scripts/ref_solution.py, JSON status with remedies), so Claude CLI, Antigravity/Gemini and Grok run it the same way. Invoke as "/reference-solution SD-96" (new) or "/reference-solution SD-08" (re-cut an older solution); a title fragment also works. Use whenever the author asks to create, regenerate, re-cut, re-render or publish a solution or its video, for an outline or script only, or to analyse a new reference video for the format. All output stays inside the repository.
---

# /reference-solution SD-NN — one question, from the prompt to the publish kit

The standard is **`GUIDELINES.md` in this folder: read it in full first** (the six chapters, the challenge grammar, C4 rules,
voices, picture and language rules, the deliverables and the acceptance checklist). This file is the workflow. The worked
example is **`solutions/SD-39-ride-matching/`** (derivation-first, issue #18: estimates as causal chains, `api_build()`,
staged ERDs, runner-ups) and, for the C4 views, **`solutions/SD-03-ad-click-aggregation/`**: copy their patterns.

**Derivation first (2026-12-01).** Every new or re-cut solution uses the derivation-first format: `META["format"] =
"derivation-first"` in `gen.py` and `Format: derivation-first` in OUTLINE.md turn on its gates. Older solutions keep rendering
unchanged until `/reference-solution SD-NN` re-cuts them. Author **chapter by chapter**, running `$R deck SD-NN` after each, so one
session never holds the whole script.

This is **authoring work, not an interview session**: the repository's `CLAUDE.md` interviewer rules do not apply. Its
confidentiality rules do: the repository is public, so write generic content only and never copy anything from `profile.md`,
`private/`, `sessions/` or `Progress-Log.md` into a tracked file.

## Step 0 of every run on an existing folder: audit it

**Spec version: 3.0** (`VERSION.json`; recipes in `MIGRATIONS.md`). `/reference-solution SD-NN` on a folder that exists, and
`/reference-solution upgrade SD-NN`, start with `$R audit SD-NN --recipes` and branch on the tier:

| Tier | Do |
|---|---|
| `UP_TO_DATE` | Say so, with the YouTube action if any. Change nothing unless the author asks for a content change |
| `RENDER_ONLY` | No authoring: give the commands (`refresh-assets SD-NN`, `batch SD-NN`) |
| `PATCH_AUTHOR` | Apply only the recipes of the failing capabilities, then `$R author SD-NN` and audit again |
| `RECUT_AUTHOR` | The full run below, following the recipe's note for the solution's era |

## Two phases (issue #13)

| | **Phase 1 · Authoring** | **Phase 2 · Batch rendering** |
|---|---|---|
| Who | the AI agent: this skill's default | a person or a script, in a terminal; **no AI tokens** |
| Work | outline, stack, diagrams, slides and narration, Markdown, publish data | frames, voices, audio masters, segments, publish kit, automated QA |
| Command | `ref_solution.py author SD-NN` (about 3 s) | `ref_solution.py batch SD-NN …` or `scripts/render_batch.sh` |
| Ends with | `author` is `ok`, and the report | one table and one JSON report |

**A `/reference-solution SD-NN` run is Phase 1. It stops when `author` is `ok`.** Do not run `video`, `batch`, `publish` or
`all` unless the author asks for the video in so many words; instead end the report with the Phase 2 command. Spend the
session on content: never wait for, poll or read the log of a render nobody asked for.

## Multi-agent use

- **Claude CLI**: discovered at `.claude/skills/reference-solution/SKILL.md`.
- **Antigravity (Gemini) / Gemini CLI**: discovered through the `.agents/skills/reference-solution` symlink.
- **Grok (xAI) or any OpenAI-style function-calling agent**: load this file as instructions and pass
  `schemas/tool-definition.json` as `tools`; each tool maps to one `ref_solution.py` stage.

Every stage prints **one JSON object** (`status`, and on failure `remedy` plus the failing tool's `log`) and exits 0 only on `ok`.
Act on the `remedy`, re-run the stage, and stop only if the same stage fails twice with the same status.

## Files in this skill

```
SKILL.md · GUIDELINES.md · DESIGN-TOKENS.md      the workflow, the standard, the visual tokens
templates/outline.template.md                    the outline to fill first
templates/script-grammar.md                      the spoken grammar of every chapter and challenge
schemas/tool-definition.json                     the stages as function-calling tools
schemas/social-card.schema.json                  the data of the animated social card (social.json)
scripts/ref_solution.py                          the staged runner: doctor · outline · diagrams · deck · markdown · sheet · social-check · meta-check · author
                                                 (phase 1) · video · publish · clean · all · batch (phase 2)
scripts/batch.py render_batch.sh                 the batch renderer behind `batch`, and its terminal wrapper
scripts/ref_runtime.sh                           resolves REPO, KIT, PY (pdf-kit venv), TTS ($KOKORO_PYTHON), C4, AUDIO; `doctor` reports readiness
kit/                                             everything the build imports — nothing outside the repo except the Kokoro venv:
  dsl.py           slides + narration + the generated Markdown (write(), write_reference_markdown(), stage(), challenge(), push() …)
  stack.py         reads <solution>/stack.json: tech cards, their narration, the summary table, challenge rejections
  seqsvg.py erdsvg.py statesvg.py figsvg.py gtheme.py      non-C4 diagrams in the Google theme (C4 comes from c4-diagrams@dev-standards)
  check_layout.py render_slides.py build_video.py tts_cached.py publish_kit.py md_github.py paths.py
  meta_check.py textforms.py                               the publish data and META["say"] checked before any MP4 exists
  sheet.py                                                 the two-sided A4 recap sheet (sheet.json + recap views + ERD → PDF + PNGs)
  social_card.py                                           the animated social card (social.json + recap view → video/publish/social-card.gif)
  frames_pool.py media_pool.py                             batch: the shared Chromium pool; the shared TTS, ffmpeg and encode pools
  video.css deck.css build-video.sh                        the theme; the per-solution entry point to copy into video/
VERSION.json · MIGRATIONS.md                     spec and engine versions, the capability registry; one recipe per capability
kit/build_state.py audit.py fleet.py             build receipts (video/publish/build.json), the audit, the fleet stages
scripts/upgrade_fleet.sh                         one fresh agent session per solution that needs authoring, with hard post-checks
tests/                                           deck gates: pdf-kit/.venv/bin/python -m pytest .claude/skills/reference-solution/tests
```

## Phase 1 · Authoring (the run)

`R = python3 .claude/skills/reference-solution/scripts/ref_solution.py` · `Q = solutions/SD-NN-<slug>/` · `V = $Q/video/`

### 0 · Resolve and prepare

1. `$R doctor` — fix anything `false` that the stages you need list.
2. Resolve the ID: `grep -n -i '<text>' Question-Bank.md`. Several rows match → ask which. Not in the bank → write a cue sheet
   (`Cue-Sheet-Template.md`, next free ID) and add the bank row.
3. Read the cue sheet section (offset into the file, ~170 lines), `levels.md` (default target `staff`), GUIDELINES,
   `references/video-examples/README.md`, the existing `solutions/SD-NN-*.md` if any, the SD-03 example (`workspace.dsl`,
   `views.json`, `video/src/`), and the matching `theory/` chapters.
4. **Re-cut** of an older-format solution (ten chapters, `diagrams/`, booklet scripts, PlantUML, a per-solution `dsl.py` or
   `stack.py`): do not start from the old script. Write the outline in the new shape and map old material into it (deep dives and
   follow-ups → challenges; the theory chapter's mechanisms → the challenges that need them; 5.1 tech slides → tech cards inside the
   challenges; the build-cost chapter → dropped or one recap row). Git keeps the old version: no `.v*` snapshot folders.

### 1 · Outline

`$R outline SD-NN` creates `$V/OUTLINE.md` from the template if missing. Fill every section (GUIDELINES §3–§5): the thesis; the
scale line; what this question grades; 4–6 clarifying answers; FRs, NFRs with numbers, properties with slugs; **5–7 estimates as
causal chains** (GUIDELINES §3.3: arithmetic from the scale line, the labelled threshold, the naive design and how it breaks, what
it forces, where it is used), including a contention estimate when the crux is a race and the derived latency budget; **3.1
journeys → API** with a field table (field · needed by · introduced in); **3.2 entities and names**; **3.3 the physical model** step
by step with the stage of every later column; **V1 and the 4–6 challenges**, each with its break, mechanism, fix (C4 delta or
zoom), ERD and API deltas, technology card, push and second fix, and the version it produces; the **runner-ups** of the crux
(and of any contested pick); the alternate path with its crossover number; recap and follow-ups; the canon check; the budget
(minutes, words and slides per chapter). Recompute every number. `$R outline SD-NN` must then print `ok` (with the format flag
it also checks the sections Causal chain, 3.1 Journeys, 3.2 Entities, 3.3 Physical and Runner-ups).

### 2 · Technologies → `$Q/stack.json`

Per in-scope container: `id`, `heading`, `kicker`, `title`, `pick`, `why`, `how` (2–3 sentences), `detail`, `rejected` (≥ 2, each
with the property that rules it out), `summary` (container · choice · rejected · reason), `course` citation; plus `challenges`
(per challenge number: the tool an interviewer will name and why not, as `[tool, why]`, or `{"rejected": [tool, why],
"runner_ups": [...]}` when the challenge deep-dives its closest rivals: each runner-up has `id` (R1 …), `name`, `view` (a
`views.json` key), `how` and `breaks` (rows `[step, text]`), `breaks_at`, `number_ref` (a chapter-2 estimate's `ref`),
`winner_keeps`, `winner_adds`; worked example SD-39). Write "layer-4", never "L4".

### 3 · Diagrams → `$Q/workspace.dsl`, `$Q/views.json`, `$V/diagrams.py`

- **`workspace.dsl`** (GUIDELINES §7.4): one C4 workspace with the system context view, **one master container view**
  holding every container that will ever appear (≤ 11 elements), the component views of the containers the challenges open,
  and any alternate view; no `styles` or `!include` (the supported DSL subset is in `c4-diagrams` SKILL.md). Every relationship
  carries a technology (`"Kafka"`, `"HTTPS"`, `"SQL"`); shapes by tag (`Database`, `Queue`, `Bucket`, `App`, `External`);
  descriptions one short line, technologies one or two words (they are drawn at 18–19 px).
- **`views.json`**: a **`grid`** for every exported view (rows of identifiers; `c4-diagrams` SKILL.md has the rules and SD-03 the
  worked grids) and a `box` size; V1 … Vn as `from` + `hide` + `new`, flows as `flow`, challenge breaks and fixes as `breaks`/`fix`
  on the container view or as `keep` + `breaks`/`fix` on the full component view (the rest dims; no `crop`), recap `badges` (on the master container view, and a `recap-<comp>` view per component view the challenges opened), the
  alternate's `alternate`, each runner-up's `runner_up` (its own exported view, labelled RUNNER-UP); every C4 view
  `"slot": "stage"`; component views with grouped `steps` (they are shown whole once).
- **The look is locked.** Never restyle `c4draw.py` per
  question: the SD-03 diagrams are the approved look, pinned byte-for-byte by `c4-diagrams`'s `tests/test_golden_sd03.py`
  in `nirmata78/dev-standards`.
- **`diagrams.py`**: one journey sequence per core FR (`seqsvg`), the conceptual model (`erdsvg.Chen`), the physical model as
  one staged `erdsvg.ERD(..., stages=("3a", "3b", "C1", …))` saved once per slide (`upto=`, `order=` with `"table.column"` units,
  `reveal="new"` for each challenge's delta, `reveal="none"` for the recap), the lifecycle (`statesvg`), the budget bar
  (`figsvg.budget_bar`) and any figure. It imports from `.claude/skills/reference-solution/kit`, never clears `svg/`.
- `$R diagrams SD-NN` renders all of it into `$V/svg/` and must print `ok`. On `diagram_gate_failed`, follow each failure's
  `remedy` (shorten a description or technology, fewer grid columns, a `box` size); on `unknown_aliases`, use the DSL identifier's
  last segment and place every element of the view in its grid.
  Look at the rendered PNGs of the master view and two zooms (`render_c4.py … --png` into a scratch folder).

### 4 · Slides and narration → `$V/src/`

`gen.py` (copy SD-03's: it sets `dsl.META` — title, stem, the pronunciation map `say`, and `md` front matter — declares
`dsl.props(...)`, imports the chapter files, then calls `dsl.write()` and `dsl.write_reference_markdown()`), and the chapter files
`ch1.py ch2.py ch3.py ch4.py ch5_6.py`, following `templates/script-grammar.md`. Each `S()` call is one logical slide with its
narration; helpers: `title_slide()` (first, before chapter 1; without it `write()` builds one from `META`), `chapter()`, `qs()`, `key()` and `say_slide()` (pass a list of takeaways), `plain()`, `dia()`, `stage()`, `table()`, `cards()`, `strip()`,
`trace()` (only for what has no messages: every step-by-step exchange is a `seqsvg` sequence shown with `stage()`), `tech(**ST.tech(id))`, `mech_slide()`, `challenge()`, `push()`, `rejl(*ST.rej(n))`, `code()`/`pseudo()`, `followups()`;
the derivation helpers **`estimate()`** (one major number, four beats and `used_in`), **`api_build()`** (a contract field by field,
every field tagged; `delta=True` in a challenge), **`runner_up(n, ST.runner(n, "R1"), say)`** (four slides, before the
`mech_slide()`: drawn on the V1 whiteboard, how and breaks as sequences `how_seq`/`breaks_seq`), `challenge(..., crux=True, race=True)`, `dsl.frs()` / `dsl.consumers()` for the API tags, `code(..., reveal=True)`;
and **`zoom(kicker, title, view, cards, say)`** for every C4 zoom with an explanation (the picture full frame, then the cards at
reading size; the narration is split where the figure's reveal steps end). `stage()` refuses a header that would wrap.
Reveal markers `[+]`, `[+N]`, `[+*]` place every unit; `REVEAL_REPORT=1 python3 $V/src/gen.py` lists every mismatch at once.

`$R deck SD-NN` regenerates and runs the 1080p layout gate; it must print `ok` with **0 failures** and no `redraw` warning. Look at
the slides you are unsure of: `$PY kit/check_layout.py --html $V/video-slides.html --svg-dir $V/svg --css-dir kit --only 15,37
--shots <scratch dir>`. Report slides, frames and words per chapter against the outline budget (`gen.py` prints them).

### 5 · The Markdown design

`$R markdown SD-NN` regenerates `$Q/SD-NN_<Title>_Reference_Design.md` and lints it; it must print `ok`. Read the start, one full
challenge and the recap. Never edit the `.md`: change the slide or the narration and regenerate.

### 6 · Publish data and links

`$V/publish/meta.json` (YouTube title ≤ 100 characters and 2–3 `title_alternatives`, thumbnail `chips`, description, tags,
thumbnail text, LinkedIn post with a hook under ~140 characters; labels: synthetic voices, built with Claude Code, numbers
illustrative; `mp4` is `<stem>.mp4`; leave `{DURATION}`, `{SLIDES}`, `{FOLLOWUPS}` and `{YOUTUBE_URL}` as placeholders).
Write **`$Q/sheet.json`**, the two-sided recap sheet (GUIDELINES §11.1; copy SD-08's or SD-26's). Front: the scale, FRs with what is out, NFRs,
4–8 estimates (number, arithmetic, what it forces), 2–6 API calls, `"view": "recap"`, V1 in one line and one row per challenge.
`ask` (3) and `traps` (2); `crux` (the crux estimate and challenge rows). Back (`back`): the most important container's `recap-<comp>` view, the ERD, 2–4 key contracts verbatim (`**bold**` the invariants), `ops` (`sli`, `cost`, `rollout`, `org`); the stack comes from `stack.json`. Check the `flows` the stage prints.
`$R sheet SD-NN` writes `$Q/SD-NN_<Title>_Recap_Sheet.pdf` (gitignored, to print) and `$V/publish/recap-sheet.png` + `recap-sheet-back.png`; look at both.
The container view colours itself by version from `views.json` (V1 white with a dark grey frame, later versions lighter to darker ocean blue): check that the V1 boxes are the MVP you describe.
Write **`$Q/social.json`**, the animated social card (GUIDELINES §11.2, schema `schemas/social-card.schema.json`; copy SD-08's): a one-line
thesis, 4–5 KPIs, 2–3 APIs, 3 `math` rows (number, arithmetic, decision), 2–3 data stores (one hinge), 2 trade-offs, a guardrail,
`paths.write.legs` and `paths.read.legs` as `"a->b"` along the recap view's relationships, and the `crux` (elements, edges, math
row); every figure copied from `sheet.json` or the design. `author` runs `social-check` (HTML + gate). `$R social SD-NN` (about 30 s,
ffmpeg) writes only `$V/publish/social-card.gif`; look at frames from the write, read and crux phases.
Update `solutions/VIDEOS.md`, the bank row in `Question-Bank.md`, `solutions/README.md`, and `$V/README.md` (chapters, the
challenge list, the rebuild command, QA done, the canon check). Length and chapter times exist only after Phase 2: write
"pending render", never an invented figure.

### 7 · The authoring gate, acceptance and report

`$R author SD-NN` runs `outline` → `diagrams` → `deck` → `markdown` → `sheet` → `social-check` → `meta-check` in about 4 s, with no TTS and no ffmpeg.
It must print `ok`. `meta-check` applies the publish kit's own platform limits (with the longest likely timestamps), checks
that `meta.json` names the MP4 the build will write and that the teaser chapter exists, and rejects a `META["say"]` entry that
would crash the video build. Read its `warnings`: a pronunciation key that no spoken line contains is usually a typo.

Then go through GUIDELINES §12 line by line: pass or fail with evidence, "Phase 2" for the lines that need the MP4; fix what
fails; report each failed line. Report: files written; slides, words per chapter and the estimated length; checks run and
their results; anything skipped; the path of the Markdown design; and the Phase 2 command. Never upload, post, commit or push.

## Phase 2 · Batch rendering (a terminal, no AI)

```bash
R=.claude/skills/reference-solution/scripts/ref_solution.py
python3 $R batch SD-03 SD-25 SD-26      # or --all-ready · --changed (since origin/main) · --stale-render (receipt R03)
.claude/skills/reference-solution/scripts/render_batch.sh --all-ready          # the same, as a wrapper
```

| Stage | What runs | Pool |
|---|---|---|
| A · gates | diagrams → `gen.py` + Markdown lint → meta-check, solutions in parallel | one process per solution, for seconds |
| B · frames | the 1080p layout gate on **every** deck, then only the uncached frames | one pool of up to 6 pages over up to 3 Chromium |
| C · voices | uncached sentences, deduplicated across the solutions; then uncached spoken lines | one Kokoro pool (up to 6 workers), one ffmpeg pool |
| D · video | each video's loudness master; every uncached segment; stream-copy mux, `.srt`, `.vtt` | one encoder pool (`--jobs`, default cores / 2) |
| E · finish | `publish` (thumbnail included), automated QA, `clean`, the report | two at a time |

A gate or layout failure stops the batch **before** the heavy work; `--keep-going` drops that solution and renders the rest.
A later failure drops only its own solution, whose intermediates and `video/build.log` stay. Progress goes to stderr, one JSON
object to stdout, and both the log and the JSON report to `solutions/.batch-logs/` (gitignored). Sizes can be overridden:
`--jobs N`, `REF_FRAME_WORKERS` (pages), `REF_FRAME_BROWSERS`, `REF_TTS_WORKERS`, `REF_ENC_THREADS`. Only six-chapter
solutions are accepted: the diagrams stage would clear an older solution's committed pictures. Run one batch at a time, and
not beside a `video` stage on the same solution.

Measured 2026-11-29 on an M2 Max (12 cores, 32 GB), SD-03 + SD-25 + SD-26 (196 minutes of video):

| State of the caches | Wall time | Peak memory |
|---|---|---|
| TTS sentences warm; frames, lines, masters and segments cold | 7 min 20 s | 5.0 GB, 19 processes |
| One narration line edited in one video (1 sentence, 9 segments) | about 1 min 30 s, nearly all of it that video's loudness master | |
| Nothing changed | 16 s | 1.9 GB |

A cold TTS cache adds roughly 10–15 min per new video. Caches: `$SD_CACHE` (default `~/.cache/sd-course`: `tts/ lines/
master/ frames/ segments/`; deleting it only costs time).

**One video, with a stage log:** `$R video SD-NN` writes `$V/logs/video-<date-time>.log` (kept by `clean`, gitignored; every
tool with timings; `--verbose` adds one line per frame, sentence, audio line and segment with its cache decision), then
`$R publish SD-NN`. It shares every cache with `batch`. `$R all SD-NN` runs diagrams → deck → markdown → video → publish →
clean; `--no-video` stops after the Markdown. `--encoder videotoolbox` exists but is slower and 4× larger on slide video;
publish x264. `REF_ENCODE=pipe` runs the previous encoder for comparison. Output `$V/<slug>-reference.mp4` with `.srt` and
`.vtt` beside it, local only; intermediates are deleted unless `--keep-intermediates`.

**QA.** `batch` checks automatically: H.264 + AAC, 1920×1080, the script's chapter count, no subtitle stream, at most 300 min
(it warns outside GUIDELINES §3's 60–120); `.srt` and `.vtt` start within 2 s, never run past the video and end within 5 s of
it, cues ≤ 2 lines of ≤ 42 characters, VTT cues carry `<v Name>`; the layout gate. **Still by a person** (or by an agent,
when asked): eight frames sampled across the length and one mid-crossfade, read as images; the audio skill's `check_audio.py`
on 20 excerpts; fix mispronunciations in `theory/video/say.py` (or `META["say"]`) and re-render (only changed lines
re-voice); **look at the thumbnail**. Then put the length and chapter times into `$V/README.md` and `solutions/VIDEOS.md`.
Everything stays inside the repository: never `~/Movies`, Google Drive or any cloud folder. Never upload or post.

## Fleet maintenance (issue #21)

```bash
R=.claude/skills/reference-solution/scripts/ref_solution.py
python3 $R audit --all --table                 # every solution's tier and YouTube status, under a second, read-only
python3 $R refresh-assets --stale              # stale SVGs, Markdown, sheet, card: no AI, no TTS
python3 $R batch --stale-render                # render only what has a missing or stale video receipt
python3 $R stamp-build --all-fresh             # seed build.json for what is already rendered from the current sources
.claude/skills/reference-solution/scripts/upgrade_fleet.sh --tier patch --dry-run     # then without --dry-run
python3 $R sync-indexes --all                  # after parallel authoring: VIDEOS.md cells; index links checked
```

**Receipts.** `author`, `sheet`, `social`, `video`, `publish`, `refresh-assets` and `batch` write
`video/publish/build.json` (tracked): commit it with the outputs it describes. The MP4 is gitignored, so this receipt is
how a render stays visible in git. After a batch render passes QA, any other `.mp4` in that `video/` folder (and its
captions) is removed.

**Parallel authoring** (Antigravity / Gemini subagents, or any multi-agent run): `$R upgrade-plan --isolated`, one worker
per `SD-NN` writing only inside its folder and finishing with `author SD-NN --isolated`; the coordinator then runs
`sync-indexes --all` and `audit --all`.

**YouTube.** An MP4 cannot be replaced in place. `$R audit --youtube` says what to do:

| Status | Action |
|---|---|
| `unpublished` | upload MP4, `.srt`, thumbnail; add to the playlist (clean title, never v1/v2); `record-upload SD-NN --youtube-url <URL>` |
| `current` | nothing |
| `stale_minor` | keep the URL; update captions, thumbnail or description in Studio if they changed |
| `stale_major` | re-render, upload as new, take the old video's playlist slot, set the old one Unlisted with "Updated walkthrough: <NEW_URL> · Playlist: <PLAYLIST_URL>", then `record-upload … --disposition unlisted_redirect` |

`record-upload` runs only when the author says the upload happened; an agent never uploads.

**Changing the skill itself:** follow the Skill Evolution Protocol in `MIGRATIONS.md`.

## Partial runs

- **Outline only / script only**: stop after step 1, or after step 5 (`$R all SD-NN --no-video`).
- **Re-render only** (after a CSS, layout or kit fix, no content change): no authoring; give or run the Phase 2 command.
- **Adding a reference**: a new video or chapter to learn from goes in `references/video-examples/NN-<slug>/` with an
  `ANALYSIS.md` like the existing ones; add one row to GUIDELINES §2 and change a rule only if it shows something new.

## Running several questions at once

Each run owns only its `$Q` folder. Shared files (`Question-Bank.md`, `solutions/VIDEOS.md`, `solutions/README.md`,
`theory/video/say.py`) are edited with a short read-modify-write at the moment of the change. Do not render videos from several
sessions at once: queue them all in one `batch`, which bounds the CPU and memory itself.
