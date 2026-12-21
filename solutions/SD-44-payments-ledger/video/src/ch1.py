"""Chapter 1 · Prompt, clarifying Q&A, C4 context and the double-entry primer (SD-44)."""
from dsl import (S, chapter, title_slide, qs, key, plain, dia, stage, table, cards, line, pid, ps)

title_slide(
    "SD-44 · Staff reference solution",
    "Payment processing & double-entry ledger",
    ["9 B / month", "10,000 / s peak", "5,000 / s hot", "p99 ≤ 2 s · 7 yr"],
    "A system design round, derived step by step · Staff L6/L7",
    ["N: Payment processing and the double-entry ledger. A Staff-level reference solution, derived step by step from the prompt to the recap.",
     "[pause: 1.2]"])

chapter(
    1, "Prompt, clarifying Q&A and C4 context", 0,
    "What must never happen, who sits outside our boundary, and how double-entry bookkeeping works",
    ["N: Chapter one: the prompt, clarifying questions, the system context, and a short primer on double-entry bookkeeping before we touch any numbers."])

# Before you watch (GUIDELINES §3.7)
S(plain(
    "Chapter 1 · prerequisites", "Before you watch",
    cards(
        ("blu", "Assumed",
         "C4 diagrams (context, containers, components), SQL ACID transactions and unique constraints, "
         "write-ahead logs and Kafka basics, HTTP retries, and back-of-the-envelope arithmetic."),
        ("grn", "Explained here",
         "Double-entry bookkeeping and the payment lifecycle (authorise, capture, void, settle, refund, chargeback, "
         "zero-sum postings, minor units) — three primer slides at the end of chapter 1, and in "
         "<code>theory/18-double-entry-ledgers-and-payments.md</code>."))),
  ["C: Before we dive in, two quick notes on scope.",
   "[+]",
   "C: Assumed: you already know C4 diagrams, SQL ACID transactions and unique constraints, write-ahead logs and Kafka basics, HTTP retries, and rough envelope math. We will not re-teach those.",
   "[+]",
   "C: Explained here: double-entry bookkeeping and the payment lifecycle across time. Every estimate and table we build leans on them, so I will teach them in three short primer slides at the end of chapter one. The deeper written companion is chapter eighteen of the theory guide."])

# Prompt
qs("Interviewer · prompt",
   "“Design the system that takes a payment and records it — the ledger the company's money is accounted for in.”",
   ["I: Design the system that takes a payment and records it — the ledger the company's money is accounted for in.",
    "[pause: 2.0]"])

# Hook
S(dia("Chapter 1 · why this is harder than it looks",
      "The truth arrives over months; the answer is due in two seconds", "hook"),
  ["C: On the happy path, taking a payment looks like three boxes and a database. That is not what this question is about.",
   "C: Follow one fifty-dollar payment across three moments. At two in the afternoon, the customer clicks pay. An answer is due in two seconds, and the bank call times out. Did the bank charge the card or not? You cannot tell from the caller.",
   "C: Five seconds later, the mobile app retries three times concurrently. You must never charge the customer twice.",
   "C: Fourteen days later, a chargeback arrives. History cannot be edited, so the ledger must absorb it with a new offsetting entry. The whole design lives in those three gaps."],
  steps=False)

# What this question grades
S(plain(
    "Coach · rubric", "What this question grades",
    table(["Axis", "Weak signal", "Strong signal"], [
        ["Requirements", "“Charge and save it”", "Ranked invariants; how banks fail"],
        ["Correctness", "Mutable balance, floats, retries", "Double-entry, minor units, insert-first keys"],
        ["Trade-offs", "“2PC with the bank”", "Why 2PC fails; explicit UNKNOWN state"],
        ["Depth", "“Retry with backoff”", "Timeout walk, outbox, merchant shard key"],
        ["Operations", "HTTP 5xx and CPU", "UNKNOWN age, WAL lag, zero-sum, breaks"],
    ], "bt xs") +
    '<div class="grade"><b class="t">The rule</b>Never claim exactly-once across a network boundary — pair idempotency, pending states, and reconciliation.</div>'),
  ["N: Five axes, one at a time.",
   "[+]",
   "N: Requirements. Weak candidates say charge the card and save it. Strong candidates rank what must never happen and ask how external banks time out and diverge.",
   "[+]",
   "N: Correctness. Weak answers update a mutable balance column with floating-point numbers. Strong answers build an immutable double-entry journal in integer minor units with insert-first idempotency keys.",
   "[+]",
   "N: Trade-offs. Weak answers ask for a distributed transaction with the bank. Strong answers explain why two-phase commit does not cross company boundaries and design an explicit UNKNOWN state.",
   "[+]",
   "N: Depth. Weak answers stop at retry with backoff. Strong answers walk the timeout, the concurrent retry race, the WAL outbox, and why the partition key is the merchant.",
   "[+]",
   "N: Operations. Weak answers watch HTTP errors and CPU. Strong answers watch UNKNOWN age, replication slot lag, the zero-sum invariant, and owned reconciliation breaks.",
   "[+]",
   "C: My rule for the whole round: never claim exactly-once across a network boundary. Build idempotent effects, a state for not knowing yet, and reconciliation that proves our books agree."])

# Thesis
key("Core thesis",
    ["At-least-once delivery, one effect per customer intent",
     "An explicit state for not knowing yet, resolved by inquiry",
     "An append-only double-entry journal, reconciled daily against the bank"],
    ["[+]",
     "V: Exactly-once does not exist across a network boundary. So the design is at-least-once delivery with one effect per customer intent,",
     "[+]",
     "V: an explicit state for not knowing yet resolved by inquiry,",
     "[+]",
     "V: and a reconciliation that finds what the rest missed, all on an append-only double-entry journal."],
    heading="The whole design in three lines")

# Scale line
S(plain(
    "Chapter 1 · scale line", "The numbers we size for",
    cards(
        ("blu", "Volume per month", "<b>9 billion</b> payments / month (~290 M / day, ~3,300 / s average), across <b>50 currencies</b>."),
        ("grn", "Retention total", "<b>7 years</b> of immutable audit history: ~2.9 trillion journal entries (~4 entries per payment)."),
        ("red", "Peak &amp; hot key", "<b>10,000 payments / s</b> on a sale-day evening; one large marketplace merchant at <b>5,000 writes / s</b>."),
        cols=3) +
    line("Design consequence: size for the 10,000 / s peak and the single merchant taking 5,000 writes / s, never the average.", "note")),
  ["C: Let me anchor the scale first.",
   "[+]",
   "C: Monthly volume is nine billion payments a month — roughly two hundred ninety million a day, or three thousand three hundred a second on average, across fifty currencies.",
   "[+]",
   "C: Retention is seven years of immutable audit records. At roughly four journal entries per payment lifecycle, that is nearly three trillion entries.",
   "[+]",
   "C: Peak traffic hits ten thousand payments a second on a sale-day evening, and one large marketplace merchant alone generates five thousand writes a second.",
   "[+]",
   "C: So I will size storage for seven years, throughput for the ten-thousand-per-second peak, and concurrency for one hot merchant at five thousand writes a second."])

# Clarifying Q&A (6 questions in 2 clean slides of 3 Q&As each)
S(plain(
    "Chapter 1 · clarifying questions (1 of 2)", "Scale, deadline, and who moves the money",
    table(["Candidate asks", "Interviewer answers", "What it moves"], [
        ["Volume, currencies, and FX?", "9 B / mo, 10 k / s peak, 5 k / s hot merchant, 50 currencies; same currency per payment.", "Merchant sharding; minor units + currency tag, no FX engine."],
        ["Latency budget & bank behaviour?", "Authorisation answer within 2 s p99. Processors take 0.5–1.5 s, time out, and go down.", "Tight ≤ 90 ms internal budget; async webhooks; UNKNOWN state."],
        ["Gateway or direct processors?", "Your call — justify it with numbers.", "Direct adapters at 9 B / mo (~$10 M / mo break-even); gateway in ch 5."],
    ], "bt sm")),
  ["C: Before sketching boxes, let me ask six clarifying questions. First three: volume, deadline, and integration boundary.",
   "[+]",
   "C: What is the peak rate, currency count, and do we convert between currencies?",
   "I: Ten thousand payments a second at peak, one merchant at five thousand a second, fifty currencies, same currency per payment.",
   "C: Good — so every amount carries an explicit currency code in minor units, and FX conversion stays out of scope.",
   "[+]",
   "C: What is the latency target, and how reliable are the external banks and card networks?",
   "I: Authorisation decision within two seconds. External processors time out, return ambiguous results, and occasionally go down for hours.",
   "C: That forces a strict internal budget under ninety milliseconds, asynchronous webhooks, and an explicit state for unknown outcomes.",
   "[+]",
   "C: Are we integrating through a hosted payment gateway or directly with processors and acquirers?",
   "I: Your call. Justify it with numbers.",
   "C: I will run the break-even math in chapter two — roughly ten million dollars a month. At nine billion payments a month, we integrate directly behind a canonical port, with a gateway as just another adapter."])

S(plain(
    "Chapter 1 · clarifying questions (2 of 2)", "Consistency, adjustments, and retries",
    table(["Candidate asks", "Interviewer answers", "What it moves"], [
        ["Ledger consistency & audit?", "The ledger must always balance — no exceptions. Every balance explainable for 7 years.", "Immutable zero-sum double-entry journal; hot + cold archive."],
        ["Refunds and chargebacks?", "Yes: full refunds, partial refunds, and chargebacks arriving days or months later.", "Offsetting new journal entries, never UPDATE; refund-cap check."],
        ["Client retries & priorities?", "Clients retry freely with a key. Priority: zero double charges > balanced books > 2 s answer.", "Insert-first idempotency keys; never blindly retry ambiguous calls."],
    ], "bt sm")),
  ["C: Next three questions: consistency, late adjustments, and priorities.",
   "[+]",
   "C: What are our consistency and auditability rules for the ledger?",
   "I: The ledger must always balance, with no exceptions. Every balance must be explainable from immutable records for seven years.",
   "C: That locks in an append-only double-entry journal enforced at commit, backed by a seven-year archive.",
   "[+]",
   "C: Do we handle refunds, partial refunds, and chargebacks arriving weeks or months later?",
   "I: Yes, all three.",
   "C: Then adjustments are always new balanced transactions linked to the original payment, never edits to history.",
   "[+]",
   "C: How do clients retry, and what must never happen in priority order?",
   "I: Clients retry freely and can send an idempotency key. Priority: zero double charges first, balanced books second, two-second response third.",
   "C: Clear. If a processor call is ambiguous, we park it as UNKNOWN rather than risking a double charge."])

# FRs
S(plain(
    "Chapter 1 · functional requirements", "Five jobs the system must do",
    table(["ID", "Requirement", "What success means"], [
        ["<b>FR1</b>", "<b>Pay</b>", "Authorise and capture (or void) a payment; a retry returns the stored result"],
        ["<b>FR2</b>", "<b>Adjust</b>", "Full or partial refunds and late chargebacks as new balanced entries, never edits"],
        ["<b>FR3</b>", "<b>Notify</b>", "Deliver payment state changes to merchants reliably via signed webhooks"],
        ["<b>FR4</b>", "<b>Reconcile</b>", "Match daily processor settlement files against expected postings; surface owned breaks"],
        ["<b>FR5</b>", "<b>Explain</b>", "Query any account's balance and immutable entry history across 7 years"],
    ], "bt sm")),
  ["C: That distils into five functional requirements.",
   "[+]",
   "C: FR1, Pay: authorise and capture — or void — a customer payment, returning the exact stored result on client retry.",
   "[+]",
   "C: FR2, Adjust: handle full refunds, partial refunds, and chargebacks arriving up to ninety days later as new balanced entries.",
   "[+]",
   "C: FR3, Notify: deliver payment state transitions to merchants reliably over signed webhooks.",
   "[+]",
   "C: FR4, Reconcile: compare daily processor settlement files against our expected postings and turn every mismatch into an owned break.",
   "[+]",
   "C: FR5, Explain: let merchants and auditors read an account's balance and trace it back through immutable journal entries for seven years."])

# NFRs
S(plain(
    "Chapter 1 · non-functional requirements", "Quantified targets (initial targets)",
    table(["Dimension", "Target", "Why it matters"], [
        ["Correctness", "<b>0 double charges</b>; zero-sum at commit", "Money conservation and customer trust"],
        ["Latency", "<b>≤ 2 s p99</b> synchronous decision (or explicit <code>UNKNOWN</code>)", "Checkout UX before client timeouts trigger retries"],
        ["Resolution", "<b>99 %</b> of <code>UNKNOWN</code> outcomes resolved in <b>≤ 15 min</b>", "Merchants know whether to ship the order"],
        ["Availability", "<b>99.99 %</b> on the payment intake path", "52 minutes a year downtime budget"],
        ["Audit &amp; recon", "<b>7 years</b> immutable; breaks owned in <b>≤ 1 business day</b>", "Regulatory compliance and daily financial close"],
    ], "bt sm")),
  ["C: Five quantified non-functional targets, all initial targets.",
   "[+]",
   "C: Zero double charges per customer intent, and every committed journal transaction sums to zero with no exceptions.",
   "[+]",
   "C: Two seconds at p99 for a synchronous decision — or an explicit UNKNOWN answer when the bank hangs.",
   "[+]",
   "C: Ninety-nine percent of UNKNOWN outcomes resolved automatically within fifteen minutes so merchants can ship.",
   "[+]",
   "C: Four nines availability on the payment intake path — under an hour of downtime a year.",
   "[+]",
   "C: Seven years of immutable auditability, and every reconciliation break owned within one business day."])

# Properties (Safety and Liveness with slugs)
S(plain(
    "Chapter 1 · formal properties", "Safety and liveness invariants we will protect",
    cards(
        ("red", f"{pid('S1')} · Safety", "At most one external capture per intent, under retries and timeouts."),
        ("red", f"{pid('S2')} · Safety", "Every committed journal txn sums to zero in minor units, immutable."),
        ("red", f"{pid('S3')} · Safety", "Every committed state change reaches downstream consumers at least once."),
        ("grn", f"{pid('L1')} · Liveness", "Checkout replies inside 2 s p99 with a decision or <code>UNKNOWN</code>."),
        ("grn", f"{pid('L2')} · Liveness", "Every <code>UNKNOWN</code> resolves via inquiry, reversal, or settlement."),
        cols=3)),
  ["C: Every mechanism we build later will name the exact property it protects. Three safety properties and two liveness properties.",
   "[+]",
   f"V: {ps('S1')}: at most one external capture per customer intent, regardless of retries, crashes, or timeouts.",
   "[+]",
   f"V: {ps('S2')}: every committed journal transaction sums to zero in minor units and is never edited or deleted.",
   "[+]",
   f"V: {ps('S3')}: every committed state transition reaches downstream webhooks and projectors at least once.",
   "[+]",
   f"C: {ps('L1')}: every checkout call answers within two seconds — either a final decision or an explicit UNKNOWN.",
   "[+]",
   f"C: {ps('L2')}: every UNKNOWN payment resolves to a final state through inquiry, reversal, or daily settlement reconciliation."])

# IN / OUT scope
S(plain(
    "Chapter 1 · scope", "What is in scope — and what is out on purpose",
    cards(
        ("grn", "In scope",
         "Authorise, capture, void, full/partial refunds, chargebacks, client idempotency, double-entry ledger, "
         "transactional outbox and signed webhooks, automated inquiry job, daily reconciliation, 50 currencies in minor units."),
        ("amb", "Out of scope (on purpose)",
         "Raw card number storage / PCI vault (tokenised at edge), fraud machine-learning scoring, "
         "cross-currency FX conversion, merchant KYC and onboarding, and bank payout disbursement rails.")) +
    line("Worth saying aloud: raw card numbers stay in a separate PCI vault — our ledger only ever sees opaque payment tokens.", "note")),
  ["C: Let me draw a crisp line around scope.",
   "[+]",
   "C: In scope: authorise, capture, void, refunds, chargebacks, idempotency keys, the double-entry ledger, outbox webhooks, the inquiry job, daily reconciliation, and fifty currencies stored in minor units.",
   "[+]",
   "C: Out of scope on purpose: raw card number storage, fraud scoring models, FX conversion, merchant KYC, and bank payout rails.",
   "[+]",
   "C: One out-of-scope boundary worth saying aloud: raw card numbers stay isolated inside a dedicated PCI vault. Our payment service and ledger only ever handle opaque tokens, keeping the entire core out of raw cardholder-data scope."])

# C4 System Context (L1)
stage("Chapter 1 · C4 system context", "Who talks to Payments & ledger, and across which boundaries", "c4-context",
      ["C: Before drawing any box inside our system, here is the C4 system context: every actor and external boundary.",
       "[+]",
       "C: On the left, the Merchant app — calling us synchronously over HTTPS to pay, refund, or query history.",
       "[+]",
       "C: In the middle, Payments and ledger — the system we are designing.",
       "[+]",
       "C: At the bottom, the Merchant webhooks endpoint — an asynchronous event boundary kept strictly off the checkout path.",
       "[+]",
       "C: On the right, external Card processors — synchronous HTTPS for authorise and capture, plus asynchronous daily SFTP settlement files.",
       "[+]",
       "C: At the top, Finance ops — investigating breaks and posting audited adjustments over HTTPS."],
      cap="C4 System Context: synchronous HTTPS vs asynchronous Webhook and SFTP batch boundaries")

# Background primer (3 slides, GUIDELINES §3.7)
stage("Background · Double-entry ledger 1 of 3", "Why a balance column fails, and how double-entry works", "primer-de",
      ["C: Before chapter two's numbers, a three-slide primer on the one domain concept every table and estimate leans on: double-entry bookkeeping and the payment lifecycle.",
       "[+]",
       "C: First, why we never store money as a single mutable balance column with UPDATE accounts SET balance equals balance plus ninety-seven dollars. It destroys audit history, lets a bug invent money silently, and serialises hot merchants on one row lock.",
       "[+]",
       "C: Instead, double-entry bookkeeping — unchanged in principle since Luca Pacioli and used in public ledger architectures from Stripe, TigerBeetle, and Modern Treasury — records every money movement as an immutable balanced posting in integer minor units.",
       "[+]",
       "C: Take one hundred-dollar capture with a three-dollar platform fee. Leg one: debit the processor clearing asset account by plus ten thousand cents — the bank now owes us one hundred dollars.",
       "[+]",
       "C: Leg two: credit the merchant payable liability account by minus nine thousand seven hundred cents — we now owe the merchant ninety-seven dollars.",
       "[+]",
       "C: Leg three: credit our platform fee revenue account by minus three hundred cents.",
       "[+]",
       "C: Add them up: plus ten thousand, minus nine thousand seven hundred, minus three hundred equals zero. Enforced inside one ACID commit. An account's balance is derived by summing its entries, never edited in place."],
      cap="Double-entry posting: one $100 capture with a $3 fee as three balanced immutable entries in integer minor units")

stage("Background · Double-entry ledger 2 of 3", "How one payment unfolds across time", "primer-life",
      ["C: Second, a payment is not one instant — it is a timeline stretching from two seconds to ninety days.",
       "[+]",
       "C: Follow one card payment along the axis.",
       "[+]",
       "C: At time zero, inside two seconds, authorise reserves funds on the customer's card.",
       "[+]",
       "C: Immediately — or hours later on shipment — capture commits the charge and posts those three balanced journal legs.",
       "[+]",
       "C: One to three days later, settlement arrives as a daily processor file and a bank wire of net cash.",
       "[+]",
       "C: Days or up to ninety days later, a customer asks for a partial refund or files a chargeback.",
       "[+]",
       "C: The golden rule: we never UPDATE or DELETE past journal entries. Every refund, chargeback, or error correction appends a new balanced transaction referencing the original."],
      cap="The payment lifecycle across time: authorise, capture, settlement, and late adjustments")

S(plain(
    "Background · Double-entry ledger 3 of 3", "The vocabulary we will use all round",
    table(["Term", "Meaning", "Used in"], [
        ["<b>Minor units</b>", "Smallest integer currency unit (cents, yen); never floats", "API (3.1), ERD (3.3)"],
        ["<b>Journal txn / entry</b>", "Balanced posting of ≥ 2 immutable signed rows summing to 0", "V1, C4"],
        ["<b>Attempt ref</b>", "Our unique ID per external processor call", "C1 inquiry, C5 recon"],
        ["<b>Idempotency key</b>", "Client key binding retries to one stored outcome", "C2 retry race"],
        ["<b>Settlement file</b>", "Processor's daily batch list of settled payments &amp; fees", "C5 recon join"],
        ["<b>Recon break</b>", "Owned mismatch between expected posting and bank file", "C5 breaks, C6 SLIs"],
    ], "bt xs") +
    '<div class="cite">Sources: double-entry standards; Stripe, TigerBeetle &amp; Modern Treasury docs; <code>theory/18-double-entry-ledgers-and-payments.md</code>.</div>'),
  ["C: Here are the six terms from that primer and where each shows up next.",
   "[+]",
   "C: Minor units — integer cents, never floating point — govern every amount in chapter three's API and schema.",
   "[+]",
   "C: Journal transaction and entry — balanced immutable legs summing to zero — anchor version one and challenge four's hot-merchant fix.",
   "[+]",
   "C: Attempt reference — our own identifier per external call — powers challenge one's inquiry job and challenge five's reconciliation join.",
   "[+]",
   "C: Idempotency key — client-supplied — solves challenge two's concurrent retry race.",
   "[+]",
   "C: Settlement file — the processor's daily batch truth — drives challenge five.",
   "[+]",
   "C: And a recon break — an owned, typed mismatch — drives both challenge five and challenge six's operational alarms."])

# Core is N things
key("Chapter 1 · closing",
    ["One effect per intent (idempotency keys + unique constraints)",
     "An explicit state for unknown outcomes (durable attempts + inquiry)",
     "An immutable double-entry journal partitioned by merchant",
     "Daily reconciliation that proves our books match the bank's"],
    ["[+]",
     "V: The core is four things: one effect per customer intent,",
     "[+]",
     "V: an explicit state for unknown bank outcomes,",
     "[+]",
     "V: an append-only double-entry journal partitioned by merchant,",
     "[+]",
     "V: and daily reconciliation that proves our books agree with the outside world.",
     "N: Notice what earned strong signal in chapter one: clear priority order, clean PCI boundaries, formal safety properties, and teaching the double-entry rules before using them in the math."],
    heading="The core is four things")
