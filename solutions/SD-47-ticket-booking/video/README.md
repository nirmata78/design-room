# SD-47 · Ticket / seat booking under contention — reference-solution video

**Re-cut 2026-12-01 in the 2026-11-28 format** (issue #5): six chapters, the design as one C4 container view that evolves
V1 → V4 through six interviewer challenges, every C4 picture from `../workspace.dsl` + `../views.json`, the technologies from
`../stack.json`, and the written design generated from the same sources as the video. The older ten-chapter cut (2026-11-21,
104 min) is in git history.

**Length:** pending render · 117 logical slides, 416 frames · 9,200 spoken words (candidate 80 %; estimated ≈ 77 min) · 1080p,
sidecar captions.
**Files (local, gitignored, after Phase 2):** `ticket-reference.mp4`, `.srt` (upload to YouTube), `.vtt`.
**Written design:** [`../SD-47_Ticket_Booking_Reference_Design.md`](../SD-47_Ticket_Booking_Reference_Design.md) (generated).
**Recap sheet:** `../SD-47_Ticket_seat_booking_under_contention_Recap_Sheet.pdf` (local) · previews `publish/recap-sheet.png`,
`publish/recap-sheet-back.png`. **Publish data:** `publish/meta.json` (the rest of the kit is written by Phase 2).

## Chapters

Times are pending render.

| Chapter | Words |
|---|---|
| 1 Prompt, questions and context | 1,226 |
| 2 Estimates | 428 |
| 3 API and data model | 619 |
| 4 Design, driven by challenges (V1 → V4) | 5,776 |
| 5 When you don't need all this | 251 |
| 6 Recap | 900 |

## Challenges

1. Two fans, one seat — and an abandoned hold (the transactional crux): Inventory Service component view; options a–e; sorted
   `FOR UPDATE NOWAIT` + one conditional `UPDATE` with lazy expiry and a monotonic `fencing_token`, paired with a 5-s `SKIP
   LOCKED` sweeper (`seq-claim`, SQL); push: endpoint bug or primary failover → independent `UNIQUE (event_id, seat_id)` on
   `ticket` + synchronous standby.
2. The hold expires while payment is in flight (the payment saga crux): Order Service component view; fenced freeze from `HELD`
   to `PAYMENT_PENDING` (+10 min) before calling the PSP, authorize-then-capture, and an explicit `UNKNOWN` state reconciled by
   webhook + status polling (`seq-payment`, SQL); push: 1-hour PSP outage → 10-min freeze deadline with explicit `void` before
   releasing + checkout circuit breaker.
3. A million fans at the door at 10:00:00 (overload & fairness): V2 adds the Virtual Waiting Room and AIMD Admission Controller;
   Little's law `R ≈ 2,000/min`, 1-s CDN-collapsed `/queue/state`, local Ed25519 JWT check; push: bots at T0 → pre-sale lobby
   lottery (`ZADD NX` random score) + FIFO after T0 + verified-account and per-card 4-ticket caps.
4. Ten thousand shoppers refreshing the seat map (read/write split): V3 adds the Seat Event Log (outbox → Kafka) and Seat-Map
   Cache (1 Hz 6.25 KB bitmap keyed by Kafka offset + HTTP `304`, `seq-seatmap`); push: 60-s stream lag or builder cold start →
   409 inline fresh bitmap, monotonic offset version, 15-ms replica bootstrap.
5. Release 5,000 more seats mid-sale + waitlist (live extensibility): bump `layout_v` in `/queue/state`, clear two-stage
   `sold_out`, run waitlist as a Kafka consumer of `SeatsReleased` creating targeted holds; push: 20-date stadium tour →
   pre-warmed event-scoped cells from the calendar + per-event PSP quota budget.
6. Green dashboards, frozen line (observability): V4 adds the Sale Prober; 10-s conservation check (`tickets == SOLD`), state-age
   SLIs (oldest expired hold, frozen `PAYMENT_PENDING`, `R < 200/min`), 10-s synthetic canary fan, symptom pairs; push: canary
   passes while real cards fail → rolling admitted-to-confirmed conversion SLI + 48-h 2× game-day load test.

## Rebuild

```bash
python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-47     # phase 1 gates, ~3 s, no TTS
python3 .claude/skills/reference-solution/scripts/ref_solution.py batch SD-47      # phase 2: MP4 + .srt/.vtt + publish kit
```

## QA done (2026-12-01, Phase 1)

- `ref_solution.py author SD-47`: ok (outline, diagrams, deck, Markdown, sheet, meta-check).
- c4-diagrams: 21 C4 views and 7 kit figures (28 SVGs); every label ≥ 18 px at 1080p.
- Layout gate: 118 slides, **0 failures**, no redraw warning; 22 density warnings (technology cards, graded table, options,
  symptom pairs, stack and mistakes tables).
- Recap sheet front and back generated cleanly (`sheet.py` gate ok).
- Phase 2 (pending terminal batch): MP4, sidecar captions, chapter timestamps, frame sampling, audio QA, thumbnail.

## Canon check

See `OUTLINE.md` § Canon check: three-state seat model (`AVAILABLE`/`HELD`/`SOLD` + `PAYMENT_PENDING`), atomic conditional claim
with deadlock-free lock ordering, holds as data rather than open DB transactions, dual-path expiry (lazy + `SKIP LOCKED`
sweeper), fencing tokens across hold-to-payment, idempotent async PSP checkout with `UNKNOWN` reconciliation, virtual waiting
room with Little's-law AIMD rate control and CDN-collapsed polling, pre-sale lottery vs T0 bots, immutable venue geometry +
6.25 KB availability bitmask, mid-sale releases + log-driven waitlist, and state-machine conservation probing are all covered;
search, dynamic pricing ML, secondary resale UI and mobile rendering are dismissed aloud.
