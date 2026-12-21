"""Chapters 5 and 6 · When you don't need all this, and the Recap (SD-44)."""
import pathlib
import stack as _stack
from dsl import S, chapter, stage, key, plain, table, cards, followups, pid

ST = _stack.load(pathlib.Path(__file__).resolve().parents[2])

# ══════════════════════════════════════════════════════════════════════════════════════════════
# CHAPTER 5: When you don't need all this (ALTERNATE)
# ══════════════════════════════════════════════════════════════════════════════════════════════
chapter(
    5, "When you don't need all this", 4,
    "The simpler architecture at 100× lower scale — what it gives up, and the crossover number",
    ["N: Chapter five: Staff judgment is knowing what not to build. Here is the simpler architecture we would ship below our scale, and the exact crossover number from chapter two."])

stage("Chapter 5 · alternate path", "Hosted gateway + one PostgreSQL primary + polled outbox", "alt",
      ["C: Below ten million dollars a month and a few hundred payments a second, do not build sixty-four shards, Kafka, Debezium, Spark, and direct processor PCI rails.",
       "[+]", "C: Ship one Go Payments app talking to a hosted Payment gateway — giving you tokenisation, card methods, and dispute tooling in days — with a simple polled outbox using SELECT FOR UPDATE SKIP LOCKED.",
       "[+]", "C: Back it with one PostgreSQL primary plus a synchronous standby — keeping the exact same immutable double-entry journal, minor units, and insert-first idempotency table from day one, because those are our one-way doors."],
      cap="Alternate container view: hosted payment gateway, single PostgreSQL primary, polled outbox")

S(plain(
    "Chapter 5 · what it gives up", "Trade-offs of the simpler gateway path",
    cards(
        ("amb", "1 · Gateway margin (~0.7 %)", "Blended ~2.9 % + $0.30 pricing versus ~1.8–2.4 % direct interchange-plus — worth paying until ~$10 M/month."),
        ("amb", "2 · Single-primary write ceiling", "One PostgreSQL primary caps at ~1,200 commits/s (~300 payments/s) and a single hot merchant still needs append-only entries."),
        ("amb", "3 · Polling lag &amp; gateway outage", "Polled outbox adds ~100–500 ms webhook lag; if the single gateway goes down, checkout goes down with it."),
        ("grn", "What you NEVER give up", "Even behind a gateway, keep your own double-entry journal, idempotency keys, UNKNOWN handling, and daily reconciliation."),
        cols=2)),
  ["C: Be exact about what this simpler path gives up — and what it keeps.",
   "[+]", "C: First, roughly zero point seven percent of card volume in gateway margin above direct interchange-plus.",
   "[+]", "C: Second, a single-primary ceiling of around twelve hundred commits a second — roughly three hundred payments a second.",
   "[+]", "C: Third, a few hundred milliseconds of webhook polling lag and reliance on one gateway's uptime.",
   "[+]", "C: And notice what you never give up: even behind a gateway, the double-entry journal, insert-first idempotency keys, UNKNOWN inquiry, and daily reconciliation stay ours from day one."])

key("Chapter 5 · crossover",
    ["Gateway → direct processors: <b>~$10 M / month</b> card volume (estimate 7)",
     "Single primary → 64 merchant shards: <b>~300 payments / s</b> (estimate 1)",
     "Polled outbox → Debezium + Kafka: <b>~1,000 events / s</b>"],
    ["[+]", "C: Three crisp crossover numbers straight from chapter two. Move from a gateway to direct processor adapters past roughly ten million dollars a month in card volume.",
     "[+]", "C: Move from one PostgreSQL primary to merchant-keyed shards past roughly three hundred payments a second.",
     "[+]", "C: And move from a SKIP LOCKED polling relay to Debezium and Kafka past roughly a thousand events a second.",
     "V: Below three hundred payments a second and ten million dollars a month, I would ship the gateway and one PostgreSQL primary — and tell the business the exact volume where we switch."],
    heading="Below 300/s and $10 M/month, ship the simpler design")

# ══════════════════════════════════════════════════════════════════════════════════════════════
# CHAPTER 6: Recap, trade-offs and follow-ups
# ══════════════════════════════════════════════════════════════════════════════════════════════
chapter(
    6, "Recap, trade-offs and follow-ups", 5,
    "The finished architecture with mechanism badges, component zooms, full ERD, stack, and next questions",
    ["N: Chapter six: the complete system on one canvas, every component zoom badged, the full data model, the stack against its rivals, common mistakes, and what an interviewer asks next."])

stage("Chapter 6 · final design", "V5 with every mechanism badge in place", "recap",
      ["C: The final architecture from V1 to V5, every container carrying the mechanism a challenge forced.",
       "[+]", "C: Payment service: insert-first idempotency keys and explicit state machine with UNKNOWN.",
       "[+]", "C: Processor adapter: direct rails behind one port with three strict error classes.",
       "[+]", "C: Ledger database: sixty-four merchant-keyed PostgreSQL shards enforcing zero-sum postings at commit.",
       "[+]", "C: Inquiry job: asynchronous UNKNOWN resolution by attempt_ref with exponential backoff.",
       "[+]", "C: Event log: Debezium WAL change data capture into Kafka in commit order.",
       "[+]", "C: Webhook sender: HMAC-signed, retried merchant delivery with event_id dedup.",
       "[+]", "C: Balance projector: asynchronous read balances off the hot capture path.",
       "[+]", "C: Reconciliation: nightly Spark outer join by attempt_ref feeding an owned break queue."],
      cap="Recap C4 container view: V5 with mechanism badges on all eight containers")

stage("Chapter 6 · inside Payment service", "Recap: six components inside Payment service, badged", "recap-pay",
      ["C: One level down, inside Payment service — every component a challenge touched.",
       "[+]", "C: API and validator: integer minor units and two-second context deadlines.",
       "[+]", "C: Idempotency gate: insert-first composite primary key and SHA-256 request hash.",
       "[+]", "C: State machine: explicit UNKNOWN state and optimistic version checks.",
       "[+]", "C: Processor client: durable attempt_ref committed before every wire call.",
       "[+]", "C: Circuit breaker: stops new payments only, never failing over an unknown.",
       "[+]", "C: Journal and outbox: balanced postings and outbox_event in one SQL commit."],
      cap="Recap component view: Payment service with mechanism badges")

stage("Chapter 6 · inside Reconciliation", "Recap: five components inside Reconciliation, badged", "recap-rec",
      ["C: And inside Reconciliation, the second container we opened.",
       "[+]", "C: File loader: raw SFTP files archived unchanged with checksums.",
       "[+]", "C: Expectations: daily captured attempts net of contracted fees.",
       "[+]", "C: Ref matcher: Spark outer join strictly on attempt_ref.",
       "[+]", "C: Break queue: four typed mismatch classes with owners and one-day SLA.",
       "[+]", "C: Adjuster: audited immutable reversing and adjusting transactions."],
      cap="Recap component view: Reconciliation with mechanism badges")

stage("Chapter 6 · full physical model", "All nine tables, built from chapter 3 through challenge 6", "erd-physical",
      ["C: The complete physical data model once, without redrawing a single box: payment, journal_txn, journal_entry, and account from chapter three; payment_attempt and payment.version from challenge one; idempotency_key from challenge two; outbox_event from challenge three; account_balance from challenge four; recon_break and settled_at from challenge five; and the two SLA timestamps from challenge six."],
      steps=False, cap="Full physical ERD: all nine tables across chapters 3 and 4")

S(plain(
    "Chapter 6 · technology stack", "Every pick, what it beat, and the deciding reason",
    table(["Container", "Pick", "Rejected rivals", "Deciding reason"], ST.summary(), "bt sm")),
  ST.summary_say() +
  ["N: Notice the Staff signal: naming PostgreSQL, Debezium, or Spark never earned a point by itself — proving which property ruled out each rival did."])

S(plain(
    "Chapter 6 · common mistakes", "Six traps that sink payment interviews — and what to do instead",
    table(["Trap", "What breaks", "Do this instead"], [
        ["Mutable <code>balance</code>", "No audit; stalls at ~670/s", "Append-only journal + projector"],
        ["Float money", "Rounding breaks zero-sum", "Integer minor units + currency"],
        ["Blind timeout retry", "Double-charges silent capture", "<code>attempt_ref</code> + <code>UNKNOWN</code> + inquiry"],
        ["Check-then-insert", "Concurrent retries both pass", "Insert-first PK + hash (409/422)"],
        ["2PC with bank", "Banks never join XA", "Local ACID + saga + recon"],
        ["No reconciliation", "External books always drift", "Daily Spark join + owned breaks"],
    ], "bt xs")),
  ["N: Six traps that fail this round, and the fix for each.",
   "[+]", "N: First: a mutable balance column loses auditability and locks hot merchants. Append immutable entries and project balances.",
   "[+]", "N: Second: floating-point money drifts. Use integer minor units with an explicit currency code.",
   "[+]", "N: Third: blindly retrying a processor timeout double-charges customers. Persist an attempt reference, park UNKNOWN, and inquire.",
   "[+]", "N: Fourth: check-then-insert on idempotency keys races under concurrency. Insert first and let the unique constraint decide.",
   "[+]", "N: Fifth: asking for two-phase commit with an external bank. Use local ACID, sagas, and reconciliation.",
   "[+]", "N: Sixth: treating reconciliation as optional. Make line-by-line matching and owned breaks a first-class system."])

followups([
    ("Multi-currency &amp; FX conversion", f"Versioned FX quotes + per-currency bridge legs ({pid('S2')} per currency)"),
    ("Merchant payouts &amp; reserves", "Single-writer payout sweeper + reserve sub-account (ch 4.4)"),
    ("Multi-PSP smart routing", "Thin adapters + health routing without failing over unknowns (SD-45)"),
    ("P2P digital wallet transfers", "Sync overdraft guard via conditional writes or sub-accounts (SD-46)"),
    ("PCI Level 1 vault &amp; tokens", "Dedicated tokenisation enclave isolating raw PANs (ch 1 scope)"),
],
  ["C: Five follow-up questions an interviewer often asks next, and where to start each one.",
   "[+]", "C: Multi-currency FX: version the FX quote and enforce zero-sum per currency across an FX bridge account.",
   "[+]", "C: Merchant payouts and rolling reserves: run a single-writer payout sweeper with a dedicated reserve liability account.",
   "[+]", "C: Multi-PSP smart routing: route new traffic by cost, geography, and health — covered in full in SD-45.",
   "[+]", "C: Peer-to-peer wallet transfers with strict non-negative balances: conditional updates or sharded sub-accounts — covered in SD-46.",
   "[+]", "C: And PCI vaulting with network tokens: keep raw cardholder data isolated in a separate tokenisation boundary."])

key("Core thesis · close",
    ["At-least-once delivery, one effect per customer intent",
     "An explicit state for not knowing yet, resolved by inquiry",
     "An append-only double-entry journal, reconciled daily against the bank"],
    ["[+]", "V: Exactly-once does not exist across a network boundary. Build at-least-once delivery with one effect per intent,",
     "[+]", "V: an explicit state for not knowing yet resolved by inquiry,",
     "[+]", "V: and daily reconciliation that proves your append-only double-entry journal matches the bank.",
     "C: Thanks for watching. The written reference design, generated from this same script, is linked below."],
    heading="One architecture, derived end to end")
