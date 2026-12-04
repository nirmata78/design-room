# SD-26 · Feature flags & config delivery — reference-solution video

**Re-cut 2026-12-02 in the derivation-first format** (issue #18; SD-39 is the pilot). Every number is told as a causal chain
(calculation → threshold → the naive design and how it breaks → what it forces → where it is used), the API is derived from one
journey per requirement field by field, and the data model goes entities → names → columns, with every later column arriving in
the challenge that needs it. Chapter 1 opens with **"Before you watch"** and ends with a three-slide primer (a flag as an
ordered ruleset; server-sent events on the wire; the vocabulary), whose depth lives in
[`theory/12-feature-flags-and-config-delivery.md`](../../../theory/12-feature-flags-and-config-delivery.md).

**What moved.** The deterministic hash (`murmur3(salt + key) mod 10,000`) was challenge 1 of the 2026-11-28 cut. It is the
obvious algorithm, so it is now derived in 3.1 from the sticky-variants property and V1 already has it. The kill switch is
challenge 1, the crux, and deep-dives two runner-ups drawn on the V1 whiteboard: **R1** an ETag poll every 5 s (cheap while idle,
5–8 s for a kill and a 3 GB herd per change) and **R2** a watch per instance on a consensus store (fast and ordered, but 10,000
watchers on the coordination store; compaction → mass re-lists). Five challenges remain. Every trace is a sequence diagram. The
2026-11-28 cut (74:17) is in git history.

**Length:** pending render (≈ 102 min estimated) · 157 logical slides, 653 frames · 12,157 spoken words (candidate 89 %) · 1080p,
sidecar captions. The extra ~28 minutes are derivation: chapter 2 grew from ~410 to 1,390 words (seven causal chains, the
version-counter contention estimate, the derived kill budget), chapter 3 from ~430 to 2,194 (four journeys, five contracts built
field by field, the hash derived, the conceptual model, the naming slide, the physical model in steps), and challenge 1 gained
the two runner-ups and the stream contract.
**Files (local, gitignored):** `feature-flags-reference.mp4`, `.srt` (upload this one to YouTube), `.vtt`.
**Written design:** [`../SD-26_Feature_Flags_Reference_Design.md`](../SD-26_Feature_Flags_Reference_Design.md) (generated). **Publish kit:** `publish/`.

## Chapters

Times exist after Phase 2.

| Chapter | Words | Logical slides |
|---|---|---|
| 1 Prompt, questions and context (with "Before you watch" and the flags/SSE primer) | 1,446 | 20 |
| 2 Estimates (seven causal chains, the budget bar, the summary) | 1,390 | 10 |
| 3 API and data model (3.1 journeys → API · 3.2 entities and names · 3.3 the physical model) | 2,194 | 24 |
| 4 Design, driven by challenges (V1, five challenges) | 6,208 | 90 |
| 5 When you don't need all this | 192 | 4 |
| 6 Recap (with the whole physical model once) | 727 | 9 |

## Challenges

1. **Turn it off, now** (the crux, liveness): options A–F, runner-ups R1 (ETag poll) and R2 (consensus-store watch), then a
   versioned delta stream through a relay tier (V2); the SDK's component view whole; apply n after n − 1, swap an immutable
   ruleset; API: the new `GET /v1/stream` contract (`Last-Event-ID`, `patch`, `skip`); the relay's two reads; push: a relay
   deploy → reconnect jitter ≤ 2 s, a compacted batch for ≤ 50 behind, a snapshot beyond.
2. **The flag system is down, and you deploy** (failure recovery): static stability, start-up in a fixed order (stream 200 ms,
   snapshot, disk, defaults); V3 adds the snapshot store; ERD delta `snapshot` + `ruleset.loaded_from`; API: `GET snapshot` with
   a signature; push: a new region with no disk → replicas, defaults = old behaviour, maximum age.
3. **A hundred million phones** (overload): client rulesets per app and schema version at the edge, silent push on a kill (V4);
   ERD delta `client_ruleset` + `flag.client_safe`; API: `GET client ruleset` replaces `POST /v1/evaluate`; push: a two-year-old
   app → schema versions, an SLO per client class.
4. **The change was the outage** (the curveball, the manager bar): guarded, staged rollouts (V5, monitoring; the flag service's
   component view whole); ERD delta `flag.risk`, `change_log.approved_by`, `rollout`; API delta: `PUT` → `202` with a plan;
   push: 3 a.m. → kills pre-approved, break-glass, audited.
5. **Stale for forty minutes, and green** (observability): delivery measured at the receiver (heartbeat-flag SLI, version skew,
   fallback rate, symptom pairs); push: 5,000 flags nobody deletes → `flag.expires_at`, evidence from counters, game-day kills.

## Rebuild

```bash
python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-26   # phase 1 gates, ~3 s, no TTS
python3 .claude/skills/reference-solution/scripts/ref_solution.py batch SD-26    # phase 2: MP4 + .srt/.vtt + publish kit + QA
```

## QA done (2026-12-02, authoring)

- `ref_solution.py author SD-26`: outline (derivation-first sections), diagrams (c4-diagrams gate, ERD gate), deck, Markdown
  lint, sheet and meta-check: see the run report; the derivation gates pass (7 estimates with resolving `used_in`, the
  contention and budget estimates, every API field tagged, no column before its stage, runner-ups before the mechanism).
- Layout gate: 158 slides, **0 failures**, 15 density warnings (the seven estimates, the options and interface tables,
  technology cards; kept, the text is the content).
- Looked at as 1080p frames: the SSE primer, an estimate, the first physical-model step, the conceptual model, runner-up R2's
  view and its breaking sequence; the recap sheet front.
- Phase 2 (render, frame sampling, pronunciation check, thumbnail) is pending.

## Canon check

See `OUTLINE.md` § Canon check. Covered:
- local evaluation;
- streaming push with a polling fallback, and a propagation SLO per client class;
- the client always starts;
- deterministic percentage hashing (derived in 3.1);
- kill switches with a faster, pre-approved path;
- audit and approvals;
- flag lifecycle and debt;
- canarying the ruleset itself;
- mobile privacy and caching;
- old clients against new rule types.

Dismissed aloud: experiment statistics and secrets. The flag system's own dependencies are a recap follow-up.
