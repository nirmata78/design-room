# SD-12 · Notification & push platform — reference-solution video

Six-chapter, C4-first, challenge-driven, **derivation-first** format (spec 3.0): estimates as causal chains, the API derived
journey by journey and field by field, a staged physical model, and the crux's two closest runner-ups deep-dived before the
pick. The design starts as one C4 container view (V1) and evolves to V4 through six interviewer challenges; every C4 picture
comes from `../workspace.dsl` + `../views.json`, every technology choice from `../stack.json`, and the written design is
generated from the same sources as the video.

**Length:** 1:31:56 (rendered 2026-12-05) · 171 logical slides, 696 frames · ≈ 10,600 spoken words (candidate 85 %),
inside 60–120.
**Files (local, gitignored):** `notification-platform-reference.mp4`, `.srt` (upload to YouTube), `.vtt`.
**Written design:** [`../SD-12_Notification_Platform_Reference_Design.md`](../SD-12_Notification_Platform_Reference_Design.md) (generated).
**Publish data:** `publish/meta.json`. **Recap sheet:** `../sheet.json` → `ref_solution.py sheet SD-12`.

## Chapters

| Chapter | Slides | Words |
|---|---:|---:|
| 1 Prompt, questions and context (with the push-delivery primer) | 21 | 1,447 |
| 2 Estimates | 10 | 1,096 |
| 3 API and data model (3.1 journeys → API, 3.2 entities and names, 3.3 physical) | 24 | 1,385 |
| 4 Design, driven by challenges (V1 → V4) | 103 | 5,856 |
| 5 When you don't need all this | 4 | 201 |
| 6 Recap | 9 | 596 |

### Chapter times

- 0:00 1 Prompt, questions and context
- 12:25 2 Estimates
- 21:08 3 API and data model
- 21:30 3.1 Journeys → API
- 28:52 3.2 Entities and names
- 31:24 3.3 The physical model
- 33:15 4 Design, driven by challenges
- 36:48 4.1 Challenge 1: Five retries and a 3 a.m. spam storm
- 53:49 4.2 Challenge 2: A 400 million blast and a password reset
- 59:21 4.3 Challenge 3: The typo, 80 million in
- 1:05:36 4.4 Challenge 4: The push that failed, and arrived
- 1:14:48 4.5 Challenge 5: Dead tokens, a 6 % bounce rate, a shared tablet
- 1:19:53 4.6 Challenge 6: Green dashboards, silent phones
- 1:24:15 5 When you don't need all this
- 1:26:01 6 Recap

## Challenges

1. Five retries and a 3 a.m. spam storm (the crux): runner-ups R1 (a transaction in sharded PostgreSQL) and R2 (one stream
   consumer per user partition), then V2: a central policy gate, one atomic script per user for claim, consent, quiet hours
   and cap, plus a sweeper for stranded rows; push: the cache fails over and loses the key.
2. A 400 million blast and a password reset: three physical lanes with the class locked to the template; push: one team floods
   the critical lane.
3. The typo, 80 million in: chunked release and a halted set checked just before the vendor call; push: what can be taken back,
   channel by channel.
4. The push that failed, and arrived: V3 adds webhook ingest; a timeout is unknown, so same IDs, push expiry, receipt or app
   ack, then compare-and-set; push: a country-wide push outage and the SMS bill.
5. Dead tokens, a 6 % bounce rate, a shared tablet: revoke, suppress, halt at 3 %, separate sending pools, ID-only payloads;
   push: logout while offline.
6. Green dashboards, silent phones: V4 adds the canary prober; receipts by route, canaries, intent conservation; push: the
   contract with twenty teams.

## Rebuild

```bash
python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-12     # gates, a few seconds, no TTS
python3 .claude/skills/reference-solution/scripts/ref_solution.py up SD-12         # queue the render and publish kit
```

## QA done (2026-12-05, authoring)

- c4-diagrams: 26 C4 views and the kit figures (61 SVGs); every label ≥ 18 px at 1080p.
- Layout gate: 172 slides, 0 failures, 0 redraw warnings; 11 density warnings (graded table, technology cards, fix strips,
  the three signals) kept.
- Every slide screenshotted and looked at; fixed a struck-through label in the push primer, a cut-off lifecycle label and
  initial dot, a Cassandra box in the PostgreSQL alternate, and a stale queue figure.
- Markdown generated and linted; recap sheet front and back rendered and read; social card rendered, three phases looked at.
- Render: H.264 + AAC at 1920×1080, 15 chapters, `.srt` and `.vtt`; six frames and the thumbnail looked at; audio check on six
  60-second excerpts (Whisper confidence −0.16 to −0.28, four suspect words, none needing a respelling).
- Not uploaded.

## Canon check

See `OUTLINE.md` § Canon check: intake and delivery separated, central deduplication, consent, quiet hours and caps, template
registry with a locked class, physical priority lanes, chunked campaign expansion and an in-flight halt, honesty about recall,
vendor pacing and failover, receipt-gated fallback, SMS cost, token hygiene, bounce bulkheads, shared-device privacy and
receipt-level indicators. Audience queries, chat (SD-09) and presence (SD-13) are dismissed aloud. The push-delivery claims are
attributed to Apple's APNs and Google's Firebase Cloud Messaging documentation; they were written from model knowledge and
not re-checked against the live pages in this run.
