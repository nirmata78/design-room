"""Chapter 3 · API contracts and the data model, derived step by step (SD-44)."""
from dsl import S, chapter, subchapter, stage, dia, plain, table, cards, api_build, pid, ps

chapter(
    3, "API contracts and the data model", 2,
    "Deriving every endpoint from a user journey, and every table column by column",
    ["N: Chapter three: we derive every API field from one journey per requirement, then go from conceptual entities to names and boundaries, then build the physical schema one column group at a time."])

# ── 3.1 Journeys -> API ──
subchapter("3.1", "Journeys to API contracts",
           ["N: Section three-point-one: one journey per core functional requirement, deriving every field on the wire."])

stage("Chapter 3.1 · FR1 Pay", "Journey 1: customer checkout from merchant to processor", "j-pay",
      ["C: Start with FR1, Pay. Walk what each actor knows at each step.",
       "[+]",
       "C: At checkout, the merchant app knows the order, fifty dollars in US minor units, the card token from the edge vault, and a fresh client-generated idempotency key K-9.",
       "[+]",
       "C: It sends POST slash v1 slash payments synchronously over HTTPS, because the customer is waiting inside our two-second checkout budget.",
       "[+]",
       "C: Payment service persists payment P-4401 in CREATED state inside the merchant's shard.",
       "[+]",
       "C: It calls the card processor to authorise and capture fifty dollars, passing our own attempt reference A-101.",
       "[+]",
       "C: The processor returns captured with its reference PR-771.",
       "[+]",
       "C: In one ACID transaction on the merchant's shard, we transition P-4401 to CAPTURED and insert three zero-sum journal entries.",
       "[+]",
       "C: And return 201 Created with payment ID P-4401 and status CAPTURED."],
      cap="FR1 journey: synchronous checkout with minor units, card token, and balanced journal commit")

api_build(
    "Chapter 3.1 · FR1 Pay contract", "POST /v1/payments — derived field by field",
    "POST /v1/payments",
    [("POST /v1/payments HTTP/1.1", ("FR1",)),
     ("Idempotency-Key: K-9", ("S1",)),
     ('{"merchant_id": 42,', ("FR1",)),
     (' "amount_minor": 5000, "currency": "USD",', ("S2",)),
     (' "payment_token": "tok_8a1f",', ("FR1",)),
     (' "capture_mode": "AUTO"}', ("FR1",)),
     ("201 Created", ("L1",)),
     ('{"payment_id": "P-4401",', ("FR1",)),
     (' "status": "CAPTURED",', ("L1",)),
     (' "created_at": "2026-12-12T14:00:01Z"}', ("audit",))],
    say=["C: Now derive the contract of POST slash v1 slash payments line by line. Every field needs a requirement or property — otherwise we cut it.",
         "[+]",
         "C: POST slash v1 slash payments, synchronous HTTPS because checkout expects an answer within two seconds.",
         "[+]",
         f"C: Idempotency-Key header K-9 — required by {ps('S1')} so client retries map to one intent.",
         "[+]",
         "C: merchant_id — required by FR1 and also our shard routing key.",
         "[+]",
         f"C: amount_minor as integer five thousand plus explicit ISO currency USD — required by {ps('S2')} so floating-point rounding never enters the books.",
         "[+]",
         "C: payment_token — the opaque vault token so raw card numbers never touch our core.",
         "[+]",
         "C: capture_mode — AUTO for immediate capture or MANUAL for two-step authorise then capture.",
         "[+]",
         f"C: Response: 201 Created inside the two-second deadline of {ps('L1')}.",
         "[+]",
         "C: payment_id P-4401 — the durable handle for refunds, queries, and webhooks.",
         "[+]",
         "C: status CAPTURED — tells the merchant it is safe to fulfil the order.",
         "[+]",
         "C: created_at — server timestamp for seven-year audit."])

stage("Chapter 3.1 · FR2 Adjust", "Journey 2: partial refund without mutating history", "j-adjust",
      ["C: Second journey: FR2, Adjust — a twenty-dollar partial refund on that fifty-dollar capture.",
       "[+]",
       "C: The merchant knows the original payment P-4401, the partial refund of two thousand cents, and a new idempotency key K-12.",
       "[+]",
       "C: It calls POST slash v1 slash payments slash P-4401 slash refunds.",
       "[+]",
       "C: Inside the merchant's shard, we verify captured five thousand minus already refunded zero is at least two thousand — enforcing the refund cap synchronously.",
       "[+]",
       "C: We issue the twenty-dollar refund against processor reference PR-771.",
       "[+]",
       "C: The processor confirms refunded.",
       "[+]",
       "C: We append a brand-new balanced journal transaction reversing twenty dollars — never editing the original capture.",
       "[+]",
       "C: And return 201 Created with refund ID R-91 and remaining refundable amount three thousand cents."],
      cap="FR2 journey: partial refund verified against remaining captured balance and appended as a new balanced txn")

api_build(
    "Chapter 3.1 · FR2 Adjust contract", "POST /v1/payments/{id}/refunds — field by field",
    "POST /v1/payments/{id}/refunds",
    [("POST /v1/payments/P-4401/refunds", ("FR2",)),
     ("Idempotency-Key: K-12", ("S1",)),
     ('{"amount_minor": 2000,', ("S2",)),
     (' "reason": "ITEM_RETURNED"}', ("audit",)),
     ("201 Created", ("FR2",)),
     ('{"refund_id": "R-91",', ("FR2",)),
     (' "txn_id": "T-9002",', ("ledger",)),
     (' "remaining_minor": 3000}', ("S2",))],
    say=["C: Derive the refund contract the same way.",
         "[+]",
         "C: POST under the original payment ID — a refund is a child action, never a PATCH on the capture.",
         "[+]",
         f"C: Its own Idempotency-Key K-12 — a retried refund must never refund twice, protecting {ps('S1')}.",
         "[+]",
         f"C: amount_minor two thousand — integer cents for {ps('S2')}, supporting both partial and full refunds.",
         "[+]",
         "C: reason code — required by audit and dispute evidence.",
         "[+]",
         "C: Response: 201 Created.",
         "[+]",
         "C: refund_id R-91 for tracking.",
         "[+]",
         "C: txn_id T-9002 — pointing straight to the new offsetting journal transaction in the ledger.",
         "[+]",
         "C: And remaining_minor three thousand — proving how much of the original fifty dollars can still be refunded."])

stage("Chapter 3.1 · FR3 Notify", "Journey 3: asynchronous merchant webhook off the 2 s path", "j-notify",
      ["C: Third journey: FR3, Notify. Why is this asynchronous instead of a synchronous call during checkout? Estimate four answered that: our hot path has ninety milliseconds; waiting on a merchant's server would blow past two seconds.",
       "[+]",
       "C: When Payment service commits the capture, it inserts outbox row E-501 in the same database transaction.",
       "[+]",
       "C: Change data capture tails the write-ahead log and publishes E-501 into Kafka in commit order.",
       "[+]",
       "C: Webhook sender consumes E-501 independently.",
       "[+]",
       "C: It posts the signed webhook carrying event ID E-501 to the merchant's endpoint.",
       "[+]",
       "C: The merchant verifies the signature, deduplicates on E-501, and replies 200 OK.",
       "[+]",
       "C: Checkout never waited a single millisecond on merchant availability."],
      cap="FR3 journey: outbox-backed async webhook delivery keeping checkout inside 2 s")

stage("Chapter 3.1 · FR4 Reconcile", "Journey 4: nightly settlement file vs ledger expectations", "j-recon",
      ["C: Fourth journey: FR4, Reconcile — why a nightly batch instead of real-time webhooks? Because processors settle net cash in daily batch files, and webhooks are never a financial source of truth.",
       "[+]",
       "C: At two in the morning, Reconciliation fetches each processor's settlement file over SFTP.",
       "[+]",
       "C: Two hundred ninety million lines — fifty-eight gigabytes — are stored raw and immutable.",
       "[+]",
       "C: Reconciliation exports our expected settled captures from the ledger, keyed by attempt reference.",
       "[+]",
       "C: Spark outer-joins both sides on attempt reference in roughly five minutes.",
       "[+]",
       "C: Matches stamp settled_at; every gap becomes a typed break row in the break queue.",
       "[+]",
       "C: Finance ops triages breaks by type and owner and posts audited reversing entries when needed."],
      cap="FR4 journey: daily SFTP file joined by attempt_ref against ledger expectations")

# Fields cut aloud
S(plain(
    "Chapter 3.1 · field audit", "Four fields we deliberately cut — aloud",
    cards(
        ("red", "Cut: float <code>amount: 50.00</code>", "Binary floating point drifts (0.1 + 0.2 &ne; 0.3). Integer minor units + ISO currency only."),
        ("red", "Cut: raw card <code>pan</code> / <code>cvv</code>", "Pulls the whole payment core into PCI-DSS cardholder scope. Edge vault tokens only."),
        ("red", "Cut: <code>PATCH /accounts/{id}/balance</code>", "Mutable balances destroy auditability and zero-sum conservation. Balances are derived."),
        ("red", "Cut: <code>settled: true</code> on checkout", "Settlement happens T+1 to T+3 in bank files, never inside the 2 s checkout call."),
        cols=2)),
  ["C: Before closing the API section, four fields I cut out loud so the interviewer hears why they are absent.",
   "[+]",
   "C: No floating-point amounts. Zero point one plus zero point two is not zero point three in binary. Minor integer units plus currency only.",
   "[+]",
   "C: No raw card numbers or security codes on our payment API. The edge vault tokenises them before requests reach us.",
   "[+]",
   "C: No mutable balance PATCH endpoint. Balances are derived from balanced journal postings, never edited.",
   "[+]",
   "C: And no settled flag on the checkout response — settlement happens days later in the bank's file."])

# Closing table of all interfaces
S(plain(
    "Chapter 3.1 · all interfaces", "The complete API surface (FR1 to FR5)",
    table(["Interface", "Style", "Key inputs → outputs", "Serves"], [
        ["<code>POST /v1/payments</code>", "Sync HTTPS", "<code>Idempotency-Key</code>, minor amount, token → <code>payment_id</code>, status", "FR1"],
        ["<code>POST /v1/payments/{id}/refunds</code>", "Sync HTTPS", "<code>Idempotency-Key</code>, minor amount, reason → <code>refund_id</code>, <code>txn_id</code>", "FR2"],
        ["<code>POST &lt;merchant_webhook&gt;</code>", "Async webhook", "<code>event_id</code>, <code>payment_id</code>, HMAC signature → 200 OK", "FR3"],
        ["SFTP file + <code>POST /v1/adjustments</code>", "Batch + HTTPS", "raw lines by <code>attempt_ref</code> → breaks, reversing <code>txn_id</code>", "FR4"],
        ["<code>GET /v1/accounts/{id}/entries</code>", "Sync HTTPS", "<code>account_id</code>, cursor → entries, balance, <code>as_of_entry_id</code>", "FR5"],
    ], "bt sm")),
  ["C: All five interfaces on one slide.",
   "[+]", "C: POST payments for FR1 checkout — later extended with 202 UNKNOWN in challenge one and 409/422 in challenge two.",
   "[+]", "C: POST refunds for FR2 adjustments.",
   "[+]", "C: Outbound signed webhooks for FR3 notifications.",
   "[+]", "C: Daily SFTP batch plus an audited adjustments endpoint for FR4 reconciliation.",
   "[+]", "C: And paginated GET entries for FR5 audit explanations."])

# ── 3.2 Entities and names ──
subchapter("3.2", "Entities, relationships and boundaries",
           ["N: Section three-point-two: which conceptual entities exist, how they relate, and why each boundary earns its name."])

stage("Chapter 3.2 · conceptual model", "Six entities and the two cardinalities that protect money", "erd-concept",
      ["C: Draw the conceptual Chen model first — identity and cardinality only, before any physical columns.",
       "[+]",
       "C: At the centre of intake sits PAYMENT, identified by payment ID — one logical checkout intent.",
       "[+]",
       "C: Every MERCHANT owns one or more ACCOUNTS — clearing, merchant payable, fee revenue.",
       "[+]",
       "C: One PAYMENT makes one or more ATTEMPTS against external processors, each identified by its own attempt reference.",
       "[+]",
       "C: An attempt that succeeds posts zero or one JOURNAL TRANSACTION.",
       "[+]",
       "C: Every JOURNAL TRANSACTION has two or more immutable JOURNAL ENTRIES, and each entry touches one ACCOUNT.",
       "[+]",
       "C: Notice the two protected cardinalities at the bottom: one payment intent results in at most one captured attempt, and every journal transaction's entries sum strictly to zero."],
      cap="Conceptual Chen model: MERCHANT, ACCOUNT, PAYMENT, ATTEMPT, JOURNAL TXN, JOURNAL ENTRY")

S(plain(
    "Chapter 3.2 · naming and boundaries", "Why these three boundaries are separate entities",
    cards(
        ("blu", "Payment vs Attempt",
         "<b>Payment</b> is the business intent (one per checkout, keyed by client key). <b>Attempt</b> is one external network call "
         "(1..N per payment, each with our <code>attempt_ref</code> for inquiry and settlement matching)."),
        ("grn", "Journal Entry vs Account Balance",
         "<b>Journal entries</b> are append-only, immutable, hot-path writes. <b>Account balance</b> is a derived, read-optimised projection "
         "updated asynchronously so captures never lock a balance row."),
        ("amb", "Account vs Merchant (the shard key)",
         "An <b>account</b> is a cheap row (~100 B), not a shard. Partitioning by <b><code>merchant_id</code></b> keeps every 3-account capture "
         "inside one shard and lets a merchant create 1 M one-time escrow accounts (~100 MB) without touching sharding."),
        cols=3)),
  ["C: Three naming boundaries are worth pausing on because getting them wrong breaks the whole system.",
   "[+]",
   "C: First, Payment versus Attempt. A payment is the merchant's intent. An attempt is one external wire call. Splitting them lets a declined card be retried cleanly while giving every single processor call a permanent attempt reference for timeout inquiry and bank reconciliation.",
   "[+]",
   "C: Second, Journal Entry versus Account Balance. Entries are the append-only source of truth on the write path. Balance is a derived read cache, separated so hot captures never fight over a row lock.",
   "[+]",
   "C: Third, Account versus Merchant. An account is just a row, not a partition. Partitioning by merchant ID keeps all three accounts touched by a capture inside one shard — and means a million one-time accounts are just a hundred megabytes of rows."])

# ── 3.3 Physical model, column group by column group ──
subchapter("3.3", "Physical data model and lifecycle",
           ["N: Section three-point-three: the physical schema, built column group by column group — only what chapters one through three justify. Every later column waits for its challenge."])

stage("Chapter 3.3 · physical model (step 1 of 2)", "Core identity and amounts: payment and account", "erd-3a",
      ["C: Build the physical PostgreSQL schema step by step, partitioned by merchant ID.",
       "[+]",
       "C: Start with the payment table — red header because the design hinges on it.",
       "[+]",
       "C: Primary key is payment_id and merchant_id together so every lookup routes straight to one of the sixty-four merchant shards.",
       "[+]",
       "C: Next group: amount_minor as integer cents, three-letter currency code, and state enum. No floats, no version column yet — concurrency columns arrive when challenge one demands them.",
       "[+]",
       "C: Beside it, the account table: account_id, merchant_id, account type — asset, liability, revenue — and currency. Notice there is no mutable balance column on account."],
      cap="Physical ERD stage 3a: payment and account tables partitioned by merchant_id")

stage("Chapter 3.3 · physical model (step 2 of 2)", "Double-entry journal: balanced postings enforced at commit", "erd-3b",
      ["C: Now add the double-entry journal tables justified by FR1, FR2, and FR5.",
       "[+]",
       "C: journal_txn groups one atomic money movement: txn_id, merchant_id, payment_id, kind — capture, refund, chargeback, or reversal — and created_at.",
       "[+]",
       "C: journal_entry holds the immutable legs: entry_id, txn_id, account_id, and signed_minor. A PostgreSQL deferred constraint trigger verifies SUM of signed_minor equals zero at COMMIT, enforcing " + ps("S2") + " inside the database itself. No attempt, idempotency, or outbox tables yet — each arrives in the challenge that forces it."],
      cap="Physical ERD stage 3b: journal_txn and journal_entry enforcing zero-sum at commit")

# Lifecycle state machine (FRs only; UNKNOWN and DISPUTED arrive in C1/C5)
stage("Chapter 3.3 · payment lifecycle (V1)", "Explicit states for FR1 and FR2 — illegal edges rejected", "state-payment-v1",
      ["C: Finally, the explicit payment state machine for the happy path and adjustments. Every transition is enforced by a conditional UPDATE; illegal edges fail loudly.",
       "[+]",
       "C: Every payment starts in Created once the intent is persisted.",
       "[+2]",
       "C: On authorisation approval, it moves to Authorized — funds held on the card.",
       "[+2]",
       "C: Capture moves Authorized to Captured and appends the balanced journal transaction.",
       "[+2]",
       "C: One or more partial or full refunds move Captured toward Refunded by appending offsetting journal transactions while remaining refundable stays non-negative.",
       "[+2]",
       "C: A terminal bank decline moves Created straight to Declined.",
       "[+2]",
       "C: And a void before capture moves Authorized to Voided, releasing the hold with no money moved. Notice UNKNOWN and Disputed are not here yet — they enter when challenges one and five break this happy-path machine."],
      cap="V1 payment state machine: Created, Authorized, Captured, Refunded, Declined, Voided")
