# SD-77 · Card authorisation & issuer processing — reference-solution video

Six-chapter, C4-first, challenge-driven, **derivation-first** format (spec 3.0): estimates as causal chains, the API derived
journey by journey and field by field, a staged physical model, and the crux's two closest runner-ups deep-dived before the
pick. The design starts as one C4 container view (V1) and evolves to V3 through six interviewer challenges; every C4 picture
comes from `../workspace.dsl` + `../views.json`, every technology choice from `../stack.json`, and the written design is
generated from the same sources as the video. Re-cut 2026-12-10 from the older ten-chapter format.

**Length:** 1:34:34 (rendered 2026-12-10) · 172 logical slides, 712 frames · ≈ 11,000 spoken words (candidate 86 %),
inside 60–120.
**Files (local, gitignored):** `card-authorisation-reference.mp4`, `.srt` (upload to YouTube), `.vtt`.
**Written design:** [`../SD-77_Card_Authorisation_Reference_Design.md`](../SD-77_Card_Authorisation_Reference_Design.md) (generated).
**Background:** [`theory/17-card-authorisation-lifecycle.md`](../../../theory/17-card-authorisation-lifecycle.md).
**Publish data:** `publish/meta.json`. **Recap sheet:** `../sheet.json` → `ref_solution.py sheet SD-77`.

## Chapters

| Chapter | Slides | Words |
|---|---:|---:|
| 1 Prompt, questions and context (with the card-lifecycle primer) | 22 | 1,582 |
| 2 Estimates | 10 | 1,127 |
| 3 API and data model (3.1 journeys → API, 3.2 entities and names, 3.3 physical) | 23 | 1,433 |
| 4 Design, driven by challenges (V1 → V3) | 104 | 6,029 |
| 5 When you don't need all this | 4 | 231 |
| 6 Recap | 9 | 634 |

### Chapter times

- 0:00 1 Prompt, questions and context
- 13:22 2 Estimates
- 22:17 3 API and data model
- 22:38 3.1 Journeys → API
- 30:31 3.2 Entities and names
- 32:58 3.3 The physical model
- 34:38 4 Design, driven by challenges
- 37:57 4.1 Challenge 1: Two swipes, a retry and a reversal first
- 52:23 4.2 Challenge 2: The tip
- 1:00:38 4.3 Challenge 3: The model at 1.8 seconds
- 1:07:08 4.4 Challenge 4: Four swipes in nine seconds
- 1:14:46 4.5 Challenge 5: Down for twenty minutes
- 1:20:44 4.6 Challenge 6: Declines doubled
- 1:26:40 5 When you don't need all this
- 1:28:32 6 Recap

## Challenges

1. Two swipes, a retry and a reversal first (the crux): runner-ups R1 (a Redis lock per account, broken by a pause that
   outlives the lease inside the 300 ms budget) and R2 (one writer per account behind a Kafka partition, broken by a
   rebalance that hands 30,000 answers to stand-in), then one conditional transaction per network reference in the account's
   partition, with tombstones for early reversals; push: the primary fails over between commit and answer.
2. The tip: holds with a lifetime, exact then bounded fuzzy matching, the cleared amount posted as the hold ends, expiry by
   merchant category; push: a clearing record with no hold.
3. The model at 1.8 seconds: a budget per step, a 60 ms cut-off, a fail table by amount × merchant risk under a signed
   exposure cap; push: the cap runs out.
4. Four swipes in nine seconds: V2 adds the feature store, the decision log (outbox) and stream jobs; burst counters counted
   inline in one round trip; push: the counter store comes back empty.
5. Down for twenty minutes: advices are facts, recorded without the balance check; over limit is an account state; files load
   once by checksum; expiry waits for the day's file; push: a file six hours late with 3 % duplicates.
6. Declines doubled: V3 puts decision SLIs in the stream jobs and staged rule versions in the rule service; push: what shadow
   mode cannot measure.

## Rebuild

```bash
python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-77     # gates, a few seconds, no TTS
python3 .claude/skills/reference-solution/scripts/ref_solution.py up SD-77         # queue the render and publish kit
```

## QA done (2026-12-10, authoring)

- c4-diagrams: 27 C4 views and the kit figures (61 SVGs); every label ≥ 18 px at 1080p; master, context, component and
  runner-up PNGs looked at.
- Layout gate: 173 slides, 0 failures, 0 redraw warnings; 12 density warnings (graded table, estimate summary, technology
  cards, fix strips) kept.
- Slides screenshotted and looked at; fixed a colliding self-loop in the hold lifecycle, crowded budget-bar labels, a wrapped
  lifecycle title and overflowing technology cards and mechanism slides.
- Markdown generated and linted; recap sheet front and back rendered and read; social card rendered, three phases looked at.
- Render: H.264 + AAC at 1920×1080, 15 chapters, `.srt` and `.vtt`; five frames and the thumbnail looked at; audio check on six
  60-second excerpts (Whisper confidence −0.17 to −0.29, six suspect words: “auth” heard as “authorization” twice, “backtest”
  as “back this”, the rest Whisper normalisation; none re-voiced).
- Not uploaded.

## Canon check

See `OUTLINE.md` § Canon check: authorisation vs clearing and settlement, holds and available = posted − holds, the network
deadline and stand-in, idempotency on network references and out-of-order reversals, per-account serialisation, fraud scoring
inside a budget with a fail policy per risk class, velocity features inline and from the stream, rules as versioned data with
backtest → shadow → slice → enforce, shadow mode's blind spot, clearing match with a fuzzy fallback, a late and duplicated
clearing file, hold expiry, and a runbook for "declines doubled". Card data scope and 3-D Secure are dismissed aloud. The card
lifecycle claims follow the public ISO 8583 standard and the card networks' public issuer documentation; they were written
from model knowledge and not re-checked against live pages in this run. No issuer, processor or network is named.
