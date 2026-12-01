# SD-12 · Notification & push platform — reference-solution video

New 2026-12-01 in the six-chapter, C4-first format (GUIDELINES 2026-11-28): the design as one C4 container view that evolves
V1 → V4 through six interviewer challenges, every C4 picture from `../workspace.dsl` + `../views.json`, the technologies from
`../stack.json`, and the written design generated from the same sources as the video.

**Length:** pending render · 118 logical slides, 419 frames · 9,276 spoken words (candidate 79 %; estimated ≈ 78 min) · 1080p,
sidecar captions.
**Files (local, gitignored, after Phase 2):** `notification-platform-reference.mp4`, `.srt` (upload to YouTube), `.vtt`.
**Written design:** [`../SD-12_Notification_Platform_Reference_Design.md`](../SD-12_Notification_Platform_Reference_Design.md) (generated).
**Recap sheet:** `../SD-12_Notification_push_platform_Recap_Sheet.pdf` (local) · previews `publish/recap-sheet.png`,
`publish/recap-sheet-back.png`. **Publish data:** `publish/meta.json` (the rest of the kit is written by Phase 2).

## Chapters

Times are pending render.

| Chapter | Words |
|---|---|
| 1 Prompt, questions and context | 1,469 |
| 2 Estimates | 568 |
| 3 API and data model | 550 |
| 4 Design, driven by challenges (V1 → V4) | 5,516 |
| 5 When you don't need all this | 238 |
| 6 Recap | 935 |

## Challenges

1. Five retries and a 3 a.m. spam storm (correctness & governance, the crux): V2 adds the central Policy Gate and Redis State
   Cache; one atomic Lua script on `{user_id}` enforces 72h dedup, consent, local quiet-hour deferral into 15-min wake buckets,
   and a 24h cap; options A–D; push: in-flight SMS `STOP` → write-through to Redis + re-check on 08:00 wake (`seq-governance`).
2. 400 M marketing blast vs a password reset (head-of-line isolation): three physical Kafka priority lanes (`critical`, `high`,
   `bulk`) with dedicated dispatcher pools and priority locked to `template_id`; push: one runaway tenant flooding `critical` →
   per-tenant Redis token buckets and quarantine lane.
3. The campaign has a typo and 80 M have gone out (in-flight control): chunked audience expansion + Redis pub/sub halt set
   checked at a pre-send guard right before the provider socket (`seq-killswitch`, pseudocode); push: what about the 80 M
   already sent? → retract in-app, overwrite unread push via `collapse-id`, never promise email/SMS recall.
4. Push times out, you fall back, and the push actually arrived (correctness & cost): V3 adds Webhook Ingest; permanent `410`
   vs ambiguous timeout, 15-s receipt timer + Redis CAS before fallback (`seq-fallback`), dual-vendor circuit breakers; push:
   country-wide push outage → ban non-critical SMS fallback and enforce daily tenant SMS dollar breakers (`cost`).
5. Dead tokens, a 6 % bounce rate, and a shared phone (hygiene & privacy): `410` token revocation, global hard-bounce
   suppression + 3 % campaign auto-halt, separate `auth` vs `news` subdomains and IP pools; push: offline logout on shared iPad
   → atomic `device_installation_id` rebind on login + ID-only push wake payload fetched by the app extension.
6. Green queues, silent phones in Germany (observability & EM governance): V4 adds the Canary Prober; 2-min receipt-completion
   SLI by `(channel, vendor, country prefix)` with auto-failover, 60-s synthetic SIM/device/inbox canaries, intent conservation,
   symptom pairs; push: 20-team org contract → sync `422` validation, 3-D quotas with SMS chargeback, tenant faults page tenant.

## Rebuild

```bash
python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-12     # phase 1 gates, ~3 s, no TTS
python3 .claude/skills/reference-solution/scripts/ref_solution.py batch SD-12      # phase 2: MP4 + .srt/.vtt + publish kit
```

## QA done (2026-12-01, Phase 1)

- `ref_solution.py author SD-12`: ok (outline, diagrams, deck, Markdown, sheet, meta-check).
- c4-diagrams: 23 C4 views and 8 kit figures (31 SVGs); every label ≥ 18 px at 1080p.
- Layout gate: 119 slides, **0 failures**, no redraw warning; 16 density warnings (technology cards, graded table, options,
  channel recall matrix, symptom pairs, stack and mistakes tables).
- Recap sheet front and back generated cleanly (`sheet.py` gate ok).
- Phase 2 (pending terminal batch): MP4, sidecar captions, chapter timestamps, frame sampling, audio QA, thumbnail.

## Canon check

See `OUTLINE.md` § Canon check: intake/delivery decoupling, central dedup + consent + local quiet hours + rolling caps, template
registry with locked priority, physical priority lanes, chunked campaign expansion + in-flight kill switch, channel recall
honesty (`collapse-id` vs SMTP/SMS), provider rate pacing + dual-vendor circuit breakers, receipt-gated CAS fallback, SMS cost
dominance, `410` token hygiene + bounce bulkheads + shared-device privacy, and carrier receipt SLIs + synthetic canaries are
all covered; warehouse audience SQL, chat threads (SD-09) and live presence (SD-13) are dismissed aloud.
