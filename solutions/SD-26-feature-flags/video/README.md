# SD-26 · Feature flags & config delivery — reference-solution video

**New on 2026-11-28, in the six-chapter, C4-first format** (issue #5; the SD-03 pilot's patterns), and the first solution built
end to end on the faster render (issue #7). The design is one C4 container view that evolves through six interviewer
challenges. Every C4 picture comes from `../workspace.dsl` + `../views.json`, and the written design is generated from the same
sources as the video.

**Length:** 74:17 · a title screen and 131 numbered slides, 459 frames · about 8,730 spoken words (candidate about 85 %) · 1080p,
sidecar captions. This is 13 minutes over the 40–60 minute target, which is a soft limit; the hard limit is 90. The PR #10
review (2026-11-29) added about 11 minutes: SQL and the wire protocol, the bucketing math, the delta events and the
two-tier reconnect. No slide was cut to save time.
**Files (local, gitignored):** `feature-flags-reference.mp4`, `.srt` (upload this one to YouTube), `.vtt`.
**Written design:** [`../SD-26_Feature_Flags_Reference_Design.md`](../SD-26_Feature_Flags_Reference_Design.md) (generated). **Publish kit:** `publish/`.

## Chapters

| Time | Chapter |
|---|---|
| 0:00 | 1 Prompt, questions and context |
| 7:55 | 2 Estimates |
| 12:25 | 3 API and data model |
| 18:29 | 4 Design, driven by challenges (V1) |
| 21:25 | 4.1 Challenge 1: New checkout, refresh, old checkout |
| 31:19 | 4.2 Challenge 2: Turn it off, now → V2 |
| 42:57 | 4.3 Challenge 3: The flag system is down, and you deploy → V3 |
| 49:05 | 4.4 Challenge 4: A hundred million phones → V4 |
| 55:47 | 4.5 Challenge 5: The change was the outage → V5 |
| 1:01:55 | 4.6 Challenge 6: Stale for forty minutes, and green |
| 1:06:59 | 5 When you don't need all this |
| 1:08:35 | 6 Recap |

## Challenges

1. **New checkout, refresh, old checkout** (correctness): deterministic bucketing, `hash(salt + key) mod 10,000`; four options compared, then the math (murmur3, 10,000 basis-point buckets, a salt per flag) and where the rollout number lives (data, not code). The SDK's component view is shown whole here. Push: rolling back 20 → 10 %, and a user who logs in mid-session.
2. **Turn it off, now** (the crux): a versioned delta stream through a relay tier, which is V2; the kill as a sequence; the delta events, why 814 waits for 813, and skip events for flags a service does not use. Push: a relay deploy drops 3,300 streams, so the SDK reconnects with jitter and resumes by `Last-Event-ID`: up to 50 versions behind gets one latest-per-flag batch, further behind goes to the snapshot.
3. **The flag system is down, and you deploy** (failure recovery): static stability, with start-up in a fixed order (stream for 200 ms, snapshot, disk, defaults). V3 adds the snapshot store. Push: a new region with no disk, so snapshots are replicated, defaults are the old behaviour, and the ruleset has a maximum age.
4. **A hundred million phones** (scale): client rulesets evaluated on the device, one CDN object per app and schema version, and a silent push on a kill. This is V4. Push: a two-year-old app version meets a new rule operator, so rulesets get schema versions; the SLO is stated per client class.
5. **The change was the outage** (the curveball, the manager bar): guarded, staged rollouts. V5 connects monitoring, and the flag service's component view is shown whole. Push: 3 a.m., with the approver asleep, so kills are pre-approved and every other change can break glass, audited.
6. **Stale for forty minutes, and green** (observability): delivery measured at the receiver with a heartbeat-flag propagation SLI, version skew and the fallback rate, read as symptom pairs. Push: 5,000 flags nobody deletes, so every flag gets an expiry at birth, the counters supply the evidence, and kills get game-day flips.

## Rebuild

```bash
python3 .claude/skills/reference-solution/scripts/ref_solution.py all SD-26 --no-video   # diagrams → deck (gate) → Markdown
python3 .claude/skills/reference-solution/scripts/ref_solution.py video SD-26 --verbose  # MP4 + .srt/.vtt, then clean; log in logs/
python3 .claude/skills/reference-solution/scripts/ref_solution.py publish SD-26
```

Render times on an M2 Max with the issue #7 pipeline (first cut, 2026-11-28, 62 minutes):
- First render with a cold TTS cache: **7:15**. That breaks down into 4:48 synthesizing 613 sentences in a pool of 6 workers, 13 s for frames on 4 pages, and 2:12 for the build, which includes 1:58 of parallel segment encoding.
- Re-voicing 8 respelled sentences: **1:26**. That is 14 s of re-encoding; the audio master takes the rest.

## QA done (2026-11-29, after the PR #10 review)

- c4-structurizr: 25 C4 views pass the gate; its tests pass (31).
- Layout gate: 130 slides, **0 failures**, including the new `reveal_shift` check (nothing on screen moves by more than 1 px
  between reveal steps; with the old row hiding it reports 26 failures on this deck). 8 density warnings: five technology
  cards and the delivery, bucketing-math and delivery-options tables. SD-03 and SD-25 also pass the new gate with 0 failures.
- ffprobe: H.264 + AAC, 1920 × 1080, 12 chapters, the first at 0:00, no subtitle stream, 73:01.
- Captions: SRT and VTT with at most 2 lines of 42 characters.
- Twelve frames sampled across the length, including a half-revealed table and a crossfade, read as one contact sheet.
- Whisper check (`check_audio.py`) on 24 excerpts of 30 s (before the last one-word respelling): confidence −0.14 to −0.46.
  "resync" was respelled and re-voiced; the other differences are function words and near-homophones.
- Markdown: generated, and the `md_github.py` lint passes.
- Nobody has watched it end to end.

## Canon check

See `OUTLINE.md` § Canon check. Covered:
- local evaluation;
- streaming push with a polling fallback, and a propagation SLO per client class;
- the client always starts;
- deterministic percentage hashing;
- kill switches with a faster, pre-approved path;
- audit and approvals;
- flag lifecycle and debt;
- canarying the ruleset itself;
- mobile privacy and caching;
- old clients against new rule types.

Dismissed aloud: experiment statistics and secrets. The flag system's own dependencies are a recap follow-up.
