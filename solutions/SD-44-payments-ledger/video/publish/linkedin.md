# LinkedIn kit: Payment System & Double-Entry Ledger Design: Staff Reference (UNKNOWN, Outbox, Recon)

Post from a computer, after the YouTube video is public. The link is still pending: rerun with --youtube-url.

**Post** (1538/3000; hook 103 characters, before the "see more" fold): `pbcopy < linkedin-post.txt`

```text
“Retry with backoff” is the answer that double-charges a customer. The grade is on what you do instead.

I've published a 117-minute Staff-level reference solution for payment processing and a double-entry ledger (SD-44), derived step by step across 164 slides as one C4 architecture evolves V1 → V5.

The idea that unlocks it: exactly-once does not exist across a bank boundary — build one effect per intent, an explicit UNKNOWN state resolved by inquiry, and daily reconciliation on an immutable double-entry journal.

What it goes into:
→ The bank timed out: why failing over to a backup processor or holding a Redis lock both break — and how durable attempts + UNKNOWN + inquiry work
→ Three concurrent retries: insert-first composite primary keys with request hashing (409 / replay / 422)
→ Crash between SQL and Kafka: Debezium WAL CDC outbox + max_slot_wal_keep_size guardrails
→ 5,000/s hot merchant & 1 M one-time accounts: merchant sharding, append-only entries, async balance projection, TigerBeetle upgrade
→ 999,998 vs 1,000,000: Spark reconciliation by attempt_ref and fixing a 40k double-post without UPDATE

Best on a second pass: pause after each question and answer it first.

▶ [YouTube link: rerun publish_kit.py with --youtube-url]

It's a scripted walkthrough with synthetic voices, built with Claude Code from design-room, my open-source system design interview simulator.

Where is your break-even volume for switching from a hosted payment gateway to direct processors?

#SystemDesign #Fintech #DistributedSystems
```

**First comment** (277/1250):

```text
Written reference design, stage by stage: https://github.com/nirmata78/design-room/blob/main/solutions/SD-44-payments-ledger/SD-44_Payments_Ledger_Reference_Design.md

Run this round yourself, with an AI interviewer that won't help you: https://github.com/nirmata78/design-room
```

**Media.** The full video is too long to upload natively (about 15 minutes at most, from a computer), so it goes by link, and its preview shows the thumbnail.
