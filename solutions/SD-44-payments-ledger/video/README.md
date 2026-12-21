# SD-44 · Payment processing & double-entry ledger: reference-solution video

Staff bar (L6/L7) + EM operational layer in challenge 6, **derivation-first format** (Spec 3.0, 2026-12-01). **Length 1:56:51 (116.9 min)**, 6 chapters plus 3 chapter-3 sub-chapters and 6 challenge sub-chapters (**15 chapters**), **164 numbered slides** in **668 reveal frames**, **12,201 spoken words** (candidate 86.1 %, interviewer 3.2 %, key line 4.5 %, coach 6.2 %). Re-cut 2026-12-12 from the earlier 2026-11-22 ten-chapter version (git keeps history). Scripted walkthrough with synthetic voices; numbers are illustrative, not any company's figures; not legal, accounting or compliance advice. **The technical content has not been reviewed by a person, and the video has not been watched end to end.**

Output: `payments-ledger-reference.mp4` (255 MB, 1920 × 1080, H.264 + AAC, no subtitle stream) with `payments-ledger-reference.srt` and `.vtt` beside it (local only).
Written companion (generated from `src/*.py`): `../SD-44_Payments_Ledger_Reference_Design.md`.
Recap sheet: `publish/recap-sheet.png` + `publish/recap-sheet-back.png` (PDF local only).
Social card: `publish/social-card.gif` (900 × 1125, 2.43 MB).
Publish kit: `publish/`. Plan: `OUTLINE.md`.

## Chapters

| Time | Chapter |
|---|---|
| 0:00 | 1 · Prompt, clarifying Q&A and C4 context (incl. double-entry primer) |
| 16:37 | 2 · Back-of-the-envelope — the causal chain |
| 28:03 | 3 · API contracts and the data model |
| 28:20 | 3.1 · Journeys to API contracts |
| 37:16 | 3.2 · Entities, relationships and boundaries |
| 39:34 | 3.3 · Physical data model and lifecycle |
| 42:44 | 4 · The design, driven by challenges |
| 46:46 | 4.1 · Challenge 1: The bank timed out — now what? (crux, R1 & R2) |
| 1:06:23 | 4.2 · Challenge 2: Three retries at once — and a fourth with a different amount |
| 1:14:52 | 4.3 · Challenge 3: A crash between the ledger and the event |
| 1:23:19 | 4.4 · Challenge 4: The hot merchant, and a million one-time accounts |
| 1:29:49 | 4.5 · Challenge 5: 999,998 against 1,000,000 |
| 1:39:42 | 4.6 · Challenge 6: How would you know it is broken before finance does? |
| 1:47:04 | 5 · When you don't need all this |
| 1:49:42 | 6 · Recap, trade-offs and follow-ups |

## The six challenges

| # | Challenge | The fix, one level down | Rejected | Version |
|---|---|---|---|---|
| 1 | The bank timed out — now what? *(crux)* | Durable `payment_attempt(attempt_ref)` before wire call + `UNKNOWN` + `202` + async Inquiry job; runner-ups R1 (failover to backup processor) & R2 (Redis lock + sync retry) deep-dived | Treating a processor timeout as a decline | V2 |
| 2 | Three retries at once — and a fourth with a different amount | Insert-first composite PK `(merchant_id, idem_key)` + SHA-256 `req_hash` → `409` / stored replay / `422`; stuck `IN_PROGRESS` recovery + 7-day TTL | Check-then-insert (`SELECT` then `INSERT`) | zoom |
| 3 | A crash between the ledger and the event | `outbox_event` committed in the payment txn; Debezium WAL CDC → Kafka in commit order; HMAC-signed webhooks; `max_slot_wal_keep_size` guardrail | Publishing to Kafka right after `COMMIT` | V3 |
| 4 | The hot merchant, and a million one-time accounts | Append-only `journal_entry` inserts + async Balance projector (`as_of_entry`); `merchant_id` partition key (1 M accounts = ~100 MB rows); sub-accounts / TigerBeetle upgrade | Updating a single `merchant.balance` row per capture | V4 |
| 5 | 999,998 against 1,000,000 | Raw SFTP archived; Spark outer join by `attempt_ref` (~5 min for 290 M rows); 4 owned break types; immutable reversing entries for 40k double-post curveball | Comparing daily totals or matching on amount + time | V5 |
| 6 | How would you know it is broken before finance does? | Business-invariant SLIs (`UNKNOWN` p99 age, WAL slot lag, break rate/age, zero-sum = 0), $0.01 synthetic probe, 6 symptom pairs, 3 a.m. runbook, 3 team seams, 2 one-way doors | Alerting only on HTTP 5xx and p99 latency | zoom |

## Canon check

See `OUTLINE.md`. Covered: double-entry immutable journal and minor units, insert-first idempotency keys (`409`/`422`/TTL), auth/capture/void/refund/chargeback state machine, `UNKNOWN` timeout + inquiry + reversal (no 2PC across banks), transactional outbox + Debezium WAL CDC + HMAC webhooks, merchant sharding + 1 M one-time accounts + TigerBeetle upgrade, Spark reconciliation by `attempt_ref` + 40k double-post curveball, gateway vs direct break-even (~$10 M/mo), Go vs Java virtual threads/WebFlux/Python/Rust, EM bar (SLIs, runbook, 3 teams, one-way doors). Dismissed aloud: raw card PAN storage / PCI vault, fraud ML scoring, FX conversion, KYC, payout rails.

## Rebuild

```bash
python3 .claude/skills/reference-solution/scripts/ref_solution.py up SD-44
# or:
solutions/SD-44-payments-ledger/video/build-video.sh            # diagrams → deck → markdown → video → publish → clean
solutions/SD-44-payments-ledger/video/build-video.sh --no-video # stop after the Markdown
```

Slides, script, and `SD-44_Payments_Ledger_Reference_Design.md` are all generated from `video/src/*.py`. C4 views come from `workspace.dsl` + `views.json`; technologies come from `stack.json`.

## QA done

- Diagrams gate: **ok** (29 C4 views, 63 SVGs, 0 unknown aliases, 0 ERD gate issues).
- Layout gate: **ok** (165 slides, **0 failures**, 15 `dense` warnings on tech/estimate/table slides, 0 `redraw` warnings).
- Markdown lint: **ok** (21,117 words, all SVG figures present, zero bare property codes).
- Recap sheet: **ok** (front + back PNGs inspected, `diagram_min_pt: 5.05`, 0 errors, 0 warnings).
- Social card: **ok** (900 × 1125 GIF, 2.43 MB, `min_px: 12.1`, 0 errors, 0 warnings; write, read, and crux frames inspected).
- Meta check: **ok** (0 errors, 0 warnings, all 22 `META["say"]` keys used).
- Video & captions QA: **ok** (H.264 + AAC, 1920 × 1080, 1:56:51 / 116.9 min, 15 chapters, no subtitle stream, `.srt` and `.vtt` beside MP4; thumbnail and sampled MP4 frames inspected).
- Audio intelligibility (`check_audio.py`, faster-whisper `base.en`, 6 × 40 s excerpts): mean log-prob −0.18 to −0.31; 4 minor Whisper artifacts (`retries`, `invariants`, `wal`, `owned`); zero technology/domain mispronunciations.
