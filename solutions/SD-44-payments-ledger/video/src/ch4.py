"""Chapter 4 · The design, driven by six interviewer challenges (SD-44)."""
import pathlib
import stack as _stack
from dsl import (S, chapter, stage, zoom, plain, table, cards, strip, rejl, tech, mech_slide,
                 challenge, push, runner_up, say_slide, api_build, pseudo, pid, ps)

ST = _stack.load(pathlib.Path(__file__).resolve().parents[2])

chapter(
    4, "The design, driven by challenges", 3,
    "V1 on the happy path, then six interviewer challenges that force V2 through V5",
    ["N: Chapter four: we start with the simplest correct container view on the happy path, and every new box, component, table, and technology enters only because an interviewer challenge forces it."])

# ── V1: happy-path baseline ──
stage("Chapter 4 · V1 baseline", "Version 1: the simplest design that works on the happy path", "v1",
      ["C: Version one — five boxes in request order. Already right on the core ledger rules from chapter one: immutable double-entry postings partitioned by merchant ID, integer minor units, no mutable balance column.",
       "[+]",
       "C: On the left, the Merchant app calls us over HTTPS.",
       "[+]",
       "C: Payment service, written in Go, handles checkout, refunds, state transitions, and balanced journal postings.",
       "[+]",
       "C: Ledger database is PostgreSQL sixteen, sixty-four logical partitions by merchant ID across roughly ten physical primaries with synchronous standbys — forced by estimate one's forty thousand entries a second.",
       "[+]",
       "C: Processor adapter, also in Go, isolates each external card processor behind one canonical port.",
       "[+]",
       "C: And on the right, external Card processors. No Kafka, no inquiry worker, no reconciliation yet — each will earn its place."],
      vtag="V1", cap="V1 container view: Merchant app, Payment service, Ledger database, Processor adapter, Card processors")

stage("Chapter 4 · V1 happy path", "One successful $50 capture, numbered end to end", "flow-v1",
      ["C: Walk the happy path once, numbered arrow by arrow.",
       "[+]",
       "C: One: Merchant app sends POST slash v1 slash payments with minor amount five thousand and card token.",
       "[+]",
       "C: Two: Payment service persists the payment row in CREATED state on the merchant's PostgreSQL shard.",
       "[+]",
       "C: Three: Payment service invokes Processor adapter over gRPC.",
       "[+]",
       "C: Four: Processor adapter calls the Card processor over HTTPS, gets captured, and Payment service commits CAPTURED plus the three zero-sum journal legs on that same merchant shard."],
      cap="V1 happy path flow: numbered steps 1 through 4")

# V1 tech cards
S(tech(**ST.tech("runtime")), ST.say("runtime"), cls="theory")
S(tech(**ST.tech("payments-db")), ST.say("payments-db"), cls="theory")

# ══════════════════════════════════════════════════════════════════════════════════════════════
# CHALLENGE 1 (CRUX, RACE): The bank timed out
# ══════════════════════════════════════════════════════════════════════════════════════════════
challenge(
    1, 6, "The bank timed out — now what?",
    "You call the bank. It times out. You do not know whether the customer was charged. Walk me through the next ten minutes and the next ten days.",
    ["N: Challenge one of six — the crux of the entire question. Watch how the candidate rejects two tempting rivals before earning the real mechanism."],
    crux=True, race=True)

stage("Challenge 1 · the failing case", "A 1,500 ms TCP timeout turns a blind retry into a double charge", "seq-c1-timeout",
      ["C: Let me trace one concrete fifty-dollar payment, P-4401, to show why a timeout is never a decline.",
       "[+]",
       "C: At fourteen hundred hours, the merchant sends P-4401 for fifty dollars.",
       "[+]",
       "C: Twenty-five milliseconds later, Payment service calls the card processor to capture fifty dollars.",
       "[+]",
       "C: Inside the bank, the capture actually succeeds — fifty dollars is charged — but the acknowledgement packet drops on the network.",
       "[+]",
       "C: At one point five seconds, our socket hits a TCP read timeout. From our side, we cannot tell whether the request never arrived, is still running, or succeeded.",
       "[+]",
       "C: The naive rule treats a timeout as a decline and retries.",
       "[+]",
       "C: Seventy-five milliseconds later, our service sends a fresh capture with no stable reference.",
       "[+]",
       "C: Three hundred milliseconds later, the processor captures fifty dollars a second time.",
       "[+]",
       "C: Result: one hundred dollars charged for a fifty-dollar order. Estimate three warned us: at ten timeouts a second, this breaks " + ps("S1") + " continuously."],
      q=True, red=True, cap="Challenge 1 failing trace: TCP timeout after silent bank capture leads to double charge")

zoom("Challenge 1 · where V1 breaks", "Payment service and adapter have no state for not knowing", "v1-break",
     cards(
         ("red", "Naive answer", "Treat a processor timeout as a failed call and retry with exponential backoff."),
         ("amb", "Why V1 breaks", "A timeout is an ambiguous outcome — retrying without a durable attempt reference double-charges, while assuming success loses money.")),
     ["[+]",
      "C: On V1, Payment service breaks because its state machine jumps straight from Created to Captured or Declined — it has no state for not knowing.",
      "[+]",
      "C: Processor adapter breaks because it lumps network timeouts together with terminal declines.",
      "[+]",
      "C: The naive answer is retry with backoff.",
      "[+]",
      "C: That violates " + ps("S1") + " whenever the bank processed the first call before the connection dropped."],
     q=True, red=True, cap="V1 breaks at Payment service and Processor adapter on ambiguous bank timeouts")

# Options matrix (before runner-ups and mechanism!)
S(plain(
    "Challenge 1 · options", "Five ways to answer an ambiguous bank timeout",
    table(["Option", "How it works", "Verdict"], [
        ["A · Distributed 2PC", "XA commit across DB and bank", "Impossible across company boundary"],
        ["B · Blind retry", "Retry timeout with backoff", "Fails " + pid("S1") + " on silent capture"],
        ["C · Failover (R1)", "Route timeout to Backup processor B", "Closest rival — deep dive next"],
        ["D · Redis lock (R2)", "Lock payment ID, retry in-request", "Closest rival — deep dive next"],
        ("pick", ["<b>E · Attempt + UNKNOWN + inquiry</b>", "Write attempt first; async inquiry", "<b>To be earned</b>"]),
    ], "bt xs mx")),
  ["C: Five options exist on the whiteboard. Let me rule out the two obvious losers and deep-dive the two closest runner-ups before earning option E.",
   "[+]",
   "C: Option A, distributed two-phase commit across our database and the bank — impossible across company boundaries. No card processor joins your XA transaction.",
   "[+]",
   "C: Option B, blind retry with backoff — fails " + ps("S1") + " immediately, as we just proved.",
   "[+]",
   "C: Option C, immediate failover to a backup processor — a rival interviewers often test. Let us draw it on the whiteboard.",
   "[+]",
   "C: Option D, holding a Redis lock and retrying inside the request — another plausible rival. We will deep-dive it too.",
   "[+]",
   "C: Option E, a durable attempt row plus UNKNOWN state plus an async inquiry job — to be earned once we see where C and D break."])

# Runner-up R1
runner_up(1, ST.runner(1, "R1"), dict(
    view=["C: Runner-up R1: fail over to a backup processor when primary processor A times out.",
          "[+]", "C: Start from our exact V1 whiteboard.",
          "[+]", "C: Draw a Backup processor on the right edge, wired to Processor adapter.",
          "[+]", "C: Highlight Backup processor as runner-up R1.",
          "[+]", "C: And Processor adapter, which now triggers failover on timeout."],
    how=["C: How R1 works on paper.",
         "[+]", "C: Payment service sends P-4401 for fifty dollars to Processor adapter.",
         "[+]", "C: Adapter calls primary Processor A.",
         "[+]", "C: Processor A times out after one thousand milliseconds.",
         "[+]", "C: Adapter immediately fails the exact same payment over to Backup processor B.",
         "[+]", "C: Processor B approves in four hundred milliseconds.",
         "[+]", "C: Fast answer inside two seconds — provided Processor A truly never saw the request."],
    breaks=["C: Here is where R1 breaks under real networks.",
            "[+]", "C: At fourteen hundred hours, adapter sends P-4401 to Processor A.",
            "[+]", "C: Processor A captures the fifty dollars, but its gateway stalls before replying.",
            "[+]", "C: At one second, our adapter times out.",
            "[+]", "C: Adapter fails P-4401 over to Processor B — a completely separate acquirer that has never heard of Processor A's call.",
            "[+]", "C: Four hundred milliseconds later, Processor B captures fifty dollars as well.",
            "[+]", "C: Both processors settle fifty dollars the next morning. Customer charged twice.",
            "[+]", "C: Tie it back to estimate three: ten timeouts a second times fifty percent silent captures equals five double charges every single second."],
    keeps=["C: What our pick keeps from R1, and what it adds.",
           "[+]", "C: We keep multiple processor adapters behind one canonical port so we can route new traffic around an unhealthy provider.",
           "[+]", "C: What we add is the iron rule: never fail over an ambiguous attempt. Only fail over a new payment or a definite pre-send error; ambiguous calls park in UNKNOWN."]))

# Runner-up R2
runner_up(1, ST.runner(1, "R2"), dict(
    view=["C: Runner-up R2: keep one attempt reference, lock the payment in Redis, and retry synchronously inside the checkout request.",
          "[+]", "C: Start again from V1 on the whiteboard.",
          "[+]", "C: Draw a Redis Lock store directly above Payment service.",
          "[+]", "C: Payment service acquires a short lease per payment ID.",
          "[+]", "C: Lock store holds that lease while Payment service loops."],
    how=["C: How R2 works when the bank hiccups briefly.",
         "[+]", "C: Merchant sends P-4401 for fifty dollars.",
         "[+]", "C: Payment service runs SET lock colon P-4401 NX PX two thousand milliseconds.",
         "[+]", "C: Redis grants the lease.",
         "[+]", "C: Payment service sends attempt A-101 to the processor and hits a fifteen-hundred-millisecond timeout.",
         "[+]", "C: Still holding the HTTP request open, it retries or inquires with the same reference A-101.",
         "[+]", "C: If the bank replies quickly, it releases the lock and returns 201 Created."],
    breaks=["C: Here is where R2 breaks against our latency budget.",
            "[+]", "C: Merchant opens the request with a two-second checkout timeout.",
            "[+]", "C: Payment service grabs the two-second Redis lease.",
            "[+]", "C: Attempt A-101 times out at fifteen hundred milliseconds.",
            "[+]", "C: The in-request retry hangs for another fifteen hundred milliseconds — now we are at three seconds total.",
            "[+]", "C: At two seconds, the merchant client times out and fires retry number two.",
            "[+]", "C: At that exact same two-second mark, the Redis lease expires while pod one is still in flight.",
            "[+]", "C: Worker threads pile up and two pods act on P-4401 simultaneously.",
            "[+]", "C: Estimate four kills R2: a fifteen-hundred-millisecond bank call plus an in-request retry blows straight past the two-second budget."],
    keeps=["C: What our pick keeps from R2, and what it adds.",
           "[+]", "C: We keep one stable attempt reference per external charge so every inquiry asks about that exact attempt.",
           "[+]", "C: We add a durable payment_attempt row in PostgreSQL written before the wire call, an explicit UNKNOWN state, and an asynchronous Inquiry job outside the two-second request."]))

# Mechanism M1
mech_slide(
    1, 6, "Durable attempt + UNKNOWN + inquiry",
    protects=f"{pid('S1')} and {pid('L2')}",
    how="Commit <code>payment_attempt(attempt_ref)</code> <b>before</b> calling the bank; map timeouts to <code>UNKNOWN</code> + <code>202</code>; async Inquiry resolves or reverses.",
    rules="Double charges from blind timeout retries or cross-processor failover; hung checkout threads.",
    costs="One extra ~15 ms pre-call commit, <code>202 UNKNOWN</code> merchant contract, and an inquiry worker.",
    say=["C: Now the pick's mechanism is earned: durable attempt reference, explicit UNKNOWN state, and asynchronous inquiry.",
         "[+]", f"C: It protects {ps('S1')} and {ps('L2')}.",
         "[+]", "C: How it works: commit a payment_attempt row carrying our own attempt_ref before touching the network. Map processor codes into three classes — terminal decline, retryable before send, or ambiguous UNKNOWN. On ambiguous timeout, conditionally update to UNKNOWN, return 202 inside two seconds, and let Inquiry job resolve by attempt_ref.",
         "[+]", "C: It rules out double charges from blind retries, cross-processor failover, and exhausted checkout worker pools.",
         "[+]", "C: What it costs: one extra fifteen-millisecond commit before the bank call, a 202 contract merchants must handle, and running the inquiry worker."],
    live=False)

# Open comp-pay whole once
stage("Challenge 1 · inside Payment service", "Six components inside Payment service", "comp-pay",
      ["C: This is the first time a challenge enters Payment service, so let me draw its full C4 component view once. Every later zoom of Payment service will dim this exact picture.",
       "[+]",
       "C: Top row: Merchant app hits API and validator, which checks minor units and sets the two-second context deadline, then hands key and request hash to Idempotency gate backed by Ledger database.",
       "[+]",
       "C: Middle row: State machine enforces conditional transitions and hands confirmed postings to Journal and outbox, which writes balanced entries and outbox rows in one SQL commit.",
       "[+]",
       "C: Bottom row: Processor client mints attempt_ref and checks Circuit breaker before calling Processor adapter over gRPC."],
      cap="C4 Component view of Payment service")

zoom("Challenge 1 · fix inside Payment service", "State machine, Processor client, and Circuit breaker own UNKNOWN", "pay-c1-fix",
     cards(
         ("grn", "One level down", "Write <code>payment_attempt(A-101, ATTEMPTING)</code> before calling gRPC; on ambiguous timeout, <code>UPDATE ... WHERE state='ATTEMPTING'</code> sets <code>UNKNOWN</code> + <code>next_inquire_at</code>."),
         ("blu", "Covers &amp; limit", "<b>Covers:</b> TCP timeouts, 502/504s, pod crashes mid-call. <b>Limit:</b> if the bank never answers inquiry for 24 h, daily settlement reconciliation (challenge 5) is the final backstop.")) +
     rejl(*ST.rej(1)),
     ["[+]", "C: State machine gains the explicit UNKNOWN state and optimistic version check.",
      "[+]", "C: Processor client persists our attempt_ref before sending and passes the remaining context deadline.",
      "[+]", "C: Circuit breaker opens on sustained timeouts — stopping only new payments, never existing inquiries.",
      "[+]", "C: One level down: we commit the attempt row in ATTEMPTING state before the wire call, and on an ambiguous error we transition it to UNKNOWN with a next_inquire_at timestamp.",
      "[+]", "C: That covers dropped packets, gateway 504s, and pod crashes mid-call; its honest limit is a bank that refuses to answer status inquiries, where chapter four challenge five's settlement file becomes the final backstop.",
      "[+]", "C: Rejected: treating a processor timeout as a decline — the bank may have captured the first call."],
     cap="Component zoom: State machine, Processor client, and Circuit breaker fixed for UNKNOWN outcomes")

stage("Challenge 1 · V2 container delta", "Version 2 adds Inquiry job to resolve UNKNOWN outcomes", "v2",
      ["C: On the container view, V2 adds one container — none of V1's boxes move.",
       "[+]",
       "C: Inquiry job, a Go worker, polls due UNKNOWN attempts from Ledger database, queries status by attempt_ref through Processor adapter — or issues a reversal if the merchant cancelled — and commits the final state."],
      vtag="V2", cap="V2 container view: adds Inquiry job connected to Ledger database and Processor adapter")

stage("Challenge 1 · protocol sequence", "The next ten minutes: from timeout to confirmed capture", "seq-c1-fix",
      ["C: Walk the exact protocol sequence over the next ten minutes.",
       "[+]", "C: Merchant posts P-4401 for fifty dollars.",
       "[+]", "C: Transaction one commits payment_attempt A-101 in state ATTEMPTING before any network call.",
       "[+]", "C: Payment service calls the processor with our attempt_ref A-101.",
       "[+]", "C: The socket times out at fifteen hundred milliseconds — mapped to the ambiguous error class.",
       "[+]", "C: Transaction two runs a conditional UPDATE moving A-101 from ATTEMPTING to UNKNOWN.",
       "[+]", "C: Payment service returns 202 Accepted with status UNKNOWN, well inside the two-second budget.",
       "[+]", "C: Fifteen seconds later, Inquiry job polls due UNKNOWN attempts and picks up A-101.",
       "[+]", "C: Inquiry job calls GET status for attempt_ref A-101.",
       "[+]", "C: The processor confirms CAPTURED with reference PR-771.",
       "[+]", "C: Transaction three conditionally moves P-4401 to CAPTURED and appends the three balanced journal entries plus the outbox event — zero double charges."],
      cap="Challenge 1 fix sequence: TXN 1 pre-call attempt, TXN 2 UNKNOWN + 202, Inquiry job TXN 3 resolution")

S(plain(
    "Challenge 1 · pseudocode", "Write the attempt before the wire call; never blindly retry",
    pseudo(
        "ref = new_uuid()\n"
        "db.exec('INSERT payment_attempt(ref, ATTEMPTING)')\n"
        "res, err = adapter.capture(ctx, ref, amt)\n"
        "if err.class == AMBIGUOUS:\n"
        "  db.exec('UPDATE payment_attempt SET state=UNKNOWN'\n"
        "          ' WHERE ref=$1 AND state=ATTEMPTING', ref)\n"
        "  return 202, {status: 'UNKNOWN', attempt_ref: ref}\n"
        "if err.class == TERMINAL:\n"
        "  db.exec('UPDATE payment SET state=DECLINED')\n"
        "  return 402, {status: 'DECLINED'}\n"
        "commit_captured_and_journal(payment_id, ref, amt)",
        hl=(2, 4, 5, 7))),
  ["C: Eleven lines of pseudocode capture the whole mechanism.",
   "C: Line two is the pivot: insert payment_attempt with our ref in ATTEMPTING state before touching the network. Even if the pod crashes right after line three, Inquiry job sees the stuck ATTEMPTING row and asks the bank.",
   "C: Lines four through seven: only ambiguous errors enter UNKNOWN and return 202 with our attempt_ref. Terminal declines never trigger inquiry, and confirmed captures commit the balanced journal atomically."],
  steps=False)

stage("Challenge 1 · updated lifecycle", "State machine gains UNKNOWN (and Disputed arrives in C5)", "state-payment",
      ["C: Our state machine now reflects reality — explicit edges for ambiguous outcomes.",
       "[+]", "C: Start at Created with the attempt row written.",
       "[+2]", "C: An ambiguous timeout transitions Created into Unknown — highlighted amber.",
       "[+3]", "C: Normal auth moves Created to Authorized, and a positive inquiry resolves Unknown to Authorized.",
       "[+2]", "C: A negative inquiry or terminal error resolves Unknown to Declined — only now is it safe for the merchant to start a fresh intent.",
       "[+3]", "C: Capture moves Authorized to Captured, and an inquiry or daily settlement file can resolve Unknown straight to Captured.",
       "[+2]", "C: Refunds append offsetting entries to Refunded.",
       "[+2]", "C: And late chargebacks — which we will wire up in challenge five — move Captured to Disputed without editing history."],
      cap="Full payment state machine adding Unknown and Disputed")

stage("Challenge 1 · ERD delta", "Schema delta: payment.version and payment_attempt", "erd-c1",
      ["C: Here is the exact schema delta challenge one demands — earlier tables stay where they were, new items arrive in yellow.",
       "[+]", "C: On payment, we add an integer version column for optimistic conditional transitions.",
       "[+]", "C: And we add the payment_attempt table keyed by attempt_ref — storing payment_id, processor, state, and next_inquire_at so Inquiry job can sweep due unknowns efficiently."],
      cap="ERD delta C1: payment.version and payment_attempt table")

api_build(
    "Challenge 1 · API delta", "Wire delta: 202 Accepted, attempt_ref, and status polling",
    "POST /v1/payments",
    [("POST /v1/payments HTTP/1.1", ("FR1",), "old"),
     ("Idempotency-Key: K-9", ("S1",), "old"),
     ("202 Accepted", ("L1",)),
     ('{"payment_id": "P-4401",', ("FR1",), "old"),
     (' "attempt_ref": "A-101",', ("recon",)),
     (' "state_detail": "UNKNOWN"}', ("L2",)),
     ("GET /v1/payments/P-4401", ("L2",))],
    delta=True,
    say=["C: On the wire, the checkout endpoint gains an explicit non-terminal contract.",
         "[+]", f"C: 202 Accepted — answering inside two seconds to honour {ps('L1')} when the bank hangs.",
         "[+]", "C: attempt_ref A-101 — giving support and reconciliation the exact external reference.",
         "[+]", f"C: state_detail UNKNOWN — telling the merchant not to ship yet and not to open a new charge.",
         "[+]", f"C: And GET slash v1 slash payments slash P-4401 so merchants can poll alongside webhooks until {ps('L2')} completes."])

S(tech(**ST.tech("adapter")), ST.say("adapter"), cls="theory")

push("Processor A is down for twenty minutes — inquiry calls time out too, and your circuit breaker opens. What happens over the next ten days?")

S(plain(
    "Challenge 1 · second fix", "Circuit breaker for new traffic; 24 h inquiry backoff; settlement backstop",
    cards(
        ("grn", "1 · Breaker routes NEW payments only",
         "When Processor A's breaker opens, <b>new</b> checkout intents route to Processor B. Existing <code>UNKNOWN</code> attempts on A are <b>never</b> failed over."),
        ("blu", "2 · Inquiry backoff (10 min → 24 h)",
         "Inquiry job backs off exponentially (15 s, 1 m, 5 m, 1 h) with a separate inquiry quota so recovery does not storm Processor A when it returns."),
        ("amb", "3 · Day 1–10 settlement backstop",
         "Any attempt still <code>UNKNOWN</code> past 24 h is resolved automatically by Processor A's daily settlement file (challenge 5): present → captured; absent after T+3 → expired/reversed."),
        cols=3)),
  ["C: That separates the next ten minutes from the next ten days.",
   "[+]", "C: First, the circuit breaker isolates new traffic only. New payments route to Processor B, while existing UNKNOWN attempts stay pinned to Processor A so we never double-charge.",
   "[+]", "C: Second, over the next ten minutes to twenty-four hours, Inquiry job polls with exponential backoff and a capped inquiry budget, resolving ninety-nine percent of unknowns within fifteen minutes once A recovers.",
   "[+]", "C: Third, over the next ten days, if Processor A lost status history entirely, its daily settlement file in challenge five is the final arbiter: if A-101 appears in the file, we post the capture; if absent past settlement window, we expire or reverse."])

say_slide(
    ["Commit <code>payment_attempt(attempt_ref)</code> <b>before</b> calling the bank",
     "Map ambiguous timeouts to <code>UNKNOWN</code> + <code>202</code>; <b>never</b> fail over an unknown",
     "Resolve asynchronously by inquiry, with daily settlement as the final backstop"],
    ["[+]", "V: If asked, I'd say: commit a durable attempt row with our own reference before calling the bank.",
     "[+]", "V: Map ambiguous timeouts to an explicit UNKNOWN state, return 202 inside two seconds, and never fail over an ambiguous attempt to a second processor.",
     "[+]", "V: Resolve unknowns asynchronously with an inquiry job, backed by daily settlement reconciliation.",
     "N: That fix creates the next question: when a client receives a timeout or a 202, its mobile app retries — often three times concurrently."])

# ══════════════════════════════════════════════════════════════════════════════════════════════
# CHALLENGE 2: Three retries at once
# ══════════════════════════════════════════════════════════════════════════════════════════════
challenge(
    2, 6, "Three retries at once — and a fourth with a different amount",
    "The client retries the same payment three times concurrently with the same idempotency key — and once with a different amount. What happens?",
    ["N: Challenge two of six: concurrent retries and idempotency-key misuse."])

stage("Challenge 2 · the failing case", "Check-then-insert lets two concurrent retries both charge the card", "seq-c2-retries",
      ["C: Trace two concurrent retries of key K-9 arriving two milliseconds apart across two stateless pods.",
       "[+]", "C: Pod one receives POST K-9 for fifty dollars.",
       "[+]", "C: Two milliseconds later, pod two receives the retry of K-9 for fifty dollars.",
       "[+]", "C: Pod one runs SELECT on the idempotency table and sees zero rows.",
       "[+]", "C: Before pod one writes anything, pod two runs the same SELECT and also sees zero rows.",
       "[+]", "C: Pod one calls the processor to capture fifty dollars.",
       "[+]", "C: Pod two calls the processor with a second attempt for fifty dollars.",
       "[+]", "C: Both captures succeed — customer charged one hundred dollars. Estimate two told us fifteen concurrent collisions happen every second at peak.",
       "[+]", "C: Worse, if a buggy client later reuses key K-9 for a seventy-five-dollar order and we only check the key name, we silently return the fifty-dollar receipt instead of rejecting the bug."],
      q=True, red=True, cap="Challenge 2 failing trace: SELECT-then-INSERT race and silent payload mismatch")

zoom("Challenge 2 · where Payment service breaks", "Idempotency gate fails if it checks before inserting", "pay-c2-break",
     cards(
         ("red", "Naive answer", "Run <code>SELECT</code> by key; if missing, call the processor and then <code>INSERT</code> the result."),
         ("amb", "Why it breaks", "A check-then-act race across stateless pods allows duplicate captures, and ignoring the request body hides client key-reuse bugs.")),
     ["[+]", "C: Inside Payment service, Idempotency gate breaks if it reads before writing.",
      "[+]", "C: The naive answer checks whether K-9 exists, calls the processor, and saves the result afterwards.",
      "[+]", "C: Under estimate two's fifteen concurrent collisions a second, two pods both pass the check and violate " + ps("S1") + "."],
     q=True, red=True, cap="Component zoom: Idempotency gate breaks under check-then-insert")

mech_slide(
    2, 6, "Insert-first unique idempotency key + request hash",
    protects=pid("S1"),
    how="Insert <code>(merchant_id, idem_key, req_hash, IN_PROGRESS)</code> <b>first</b>; PK conflict routes to <code>409</code>, stored replay, or <code>422</code>.",
    rules="Concurrent duplicate captures across pods and silent corruption on key reuse with a new payload.",
    costs="~600 GB for 7-day key retention (estimate 5) and an explicit 409 / 7-day TTL contract.",
    say=["C: Mechanism two: insert-first unique idempotency key with a SHA-256 request fingerprint.",
         "[+]", f"C: It protects {ps('S1')}.",
         "[+]", "C: How it works: insert the key row with the request hash and IN_PROGRESS state inside the merchant's shard first, letting PostgreSQL's primary key constraint pick exactly one winner. Every loser inspects the stored row and returns 409 if in progress, the stored response if completed, or 422 if the request hash differs.",
         "[+]", "C: It rules out concurrent duplicate charges and silent payload mismatches.",
         "[+]", "C: It costs roughly six hundred gigabytes for seven days of keys across our shards, plus a documented 409 and TTL contract."],
    live=False)

zoom("Challenge 2 · fix inside Payment service", "Idempotency gate inserts first; PostgreSQL picks one winner", "pay-c2-fix",
     cards(
         ("grn", "One level down", "Composite PK <code>(merchant_id, idem_key)</code> + <code>request_hash</code> commits in the same shard transaction as the initial <code>payment</code> row."),
         ("blu", "Covers &amp; limit", "<b>Covers:</b> concurrent retries, out-of-order replays, mutated payloads. <b>Limit:</b> keys expire after 7 days (estimate 5).")) +
     rejl(*ST.rej(2)),
     ["[+]", "C: Idempotency gate becomes an atomic insert-first gate backed by Ledger database's unique constraint.",
      "[+]", "C: One level down: the key row and the initial payment row commit together on the merchant shard so there is never an orphaned key without a payment.",
      "[+]", "C: That covers concurrent retries and payload mismatches cleanly, with a seven-day retention bound from estimate five.",
      "[+]", "C: Rejected: check-then-insert — two concurrent requests both pass the read."],
     cap="Component zoom: Idempotency gate fixed with insert-first unique constraint")

stage("Challenge 2 · protocol sequence", "One winner proceeds; retries get 409, stored replay, or 422", "seq-c2-fix",
      ["C: Walk all three retry outcomes step by step.",
       "[+]", "C: Pod one gets POST K-9 for fifty dollars, request hash H50.",
       "[+]", "C: Pod two gets the concurrent retry of K-9, also hash H50.",
       "[+]", "C: Pod one executes INSERT ON CONFLICT DO NOTHING and wins one row — IN_PROGRESS.",
       "[+]", "C: Pod two executes the same INSERT and hits the unique conflict.",
       "[+]", "C: Pod two reads the existing row: hash matches and state is IN_PROGRESS, so it replies 409 Conflict with Retry-After one second — never calling the bank.",
       "[+]", "C: Meanwhile, pod one finishes the capture and updates K-9 to COMPLETED with the exact stored JSON response.",
       "[+]", "C: When the client retries K-9 with fifty dollars, pod two sees COMPLETED and matching hash H50.",
       "[+]", "C: Pod two replays the exact stored 201 response with an Idempotency-Replayed header.",
       "[+]", "C: Finally, when a buggy client sends K-9 with seventy-five dollars, hash H75 does not match H50.",
       "[+]", "C: Pod two rejects it loudly with 422 Unprocessable Entity."],
      cap="Challenge 2 fix sequence: unique insert picks one winner; losers get 409, stored 201, or 422")

S(plain(
    "Challenge 2 · pseudocode", "One SQL unique insert decides concurrency — no external lock",
    pseudo(
        "h = sha256(canonical_body(req))\n"
        "ok = db.exec('INSERT INTO idempotency_key VALUES '\n"
        "  '($1,$2,$3,IN_PROGRESS) ON CONFLICT DO NOTHING',\n"
        "  merchant_id, key, h)\n"
        "if not ok:\n"
        "  row = db.get(merchant_id, key)\n"
        "  if row.hash != h: return 422, 'KEY_REUSE_MISMATCH'\n"
        "  if row.state == IN_PROGRESS: return 409\n"
        "  return row.status_code, row.response_body",
        hl=(2, 3, 7, 8, 9))),
  ["C: Nine lines of pseudocode, zero distributed locks.",
   "C: Lines two and three: the database's unique constraint serialises concurrent retries atomically inside the merchant's shard.",
   "C: Lines seven through nine: hash mismatch gets 422, in-progress gets 409 with Retry-After, and completed replays the exact stored status and body."],
  steps=False)

stage("Challenge 2 · ERD delta", "Schema delta: idempotency_key table with 7-day expiry", "erd-c2",
      ["C: Challenge two adds one table on the merchant shard.",
       "[+]", "C: idempotency_key, composite primary key merchant_id and idem_key, holding request_hash, state, response_body, and expires_at set seven days out so a background partition drop bounds storage at six hundred gigabytes."],
      cap="ERD delta C2: idempotency_key table")

api_build(
    "Challenge 2 · API delta", "Wire delta: 409 in-progress, 422 mismatch, and replay header",
    "POST /v1/payments",
    [("Idempotency-Key: K-9", ("S1",), "old"),
     ("409 Conflict", ("S1",)),
     ("Retry-After: 1", ("L1",)),
     ("422 Unprocessable Entity", ("S1",)),
     ("Idempotency-Replayed: true", ("S1",))],
    delta=True,
    say=["C: Three explicit HTTP contract additions make client retries predictable.",
         "[+]", f"C: 409 Conflict when an identical request is currently executing — never executing twice, protecting {ps('S1')}.",
         "[+]", f"C: Retry-After one second so well-behaved clients back off cleanly for {ps('L1')}.",
         "[+]", "C: 422 Unprocessable Entity when the same key arrives with a different amount or currency.",
         "[+]", "C: And Idempotency-Replayed true on cached responses so merchants can log replays cleanly."])

push("The pod crashes right after inserting IN_PROGRESS, before calling the bank — or a client retries on day eight after the key expired. What happens?")

S(plain(
    "Challenge 2 · second fix", "Stuck IN_PROGRESS recovery and the 7-day expiry contract",
    cards(
        ("grn", "1 · Stuck IN_PROGRESS lease recovery",
         "Every <code>IN_PROGRESS</code> row carries an <code>updated_at</code> heartbeat. Past 30 s, recovery checks <code>payment_attempt</code>: "
         "no attempt written → mark failed safely; attempt written → hand off to Inquiry job (challenge 1)."),
        ("amb", "2 · Day-8 retry past 7-day TTL",
         "Documented API contract: idempotency keys guarantee dedup for 7 days (estimate 5). Past 7 days, clients must check <code>GET /payments?order_id=</code> first, "
         "and optional <code>(merchant_id, order_id)</code> uniqueness catches late duplicates for 90 days."),
        cols=2)),
  ["C: Two real edge cases, both with crisp answers.",
   "[+]", "C: First, if a pod dies while holding IN_PROGRESS, a thirty-second lease lets Inquiry recovery inspect payment_attempt. If no attempt row was ever written, it is safe to mark the key failed so the next retry runs cleanly. If an attempt row exists, recovery hands off to challenge one's inquiry path.",
   "[+]", "C: Second, on day eight after the seven-day TTL expires, the documented contract tells clients to check payment status by order ID before retrying — and an optional ninety-day unique index on merchant_id plus order_id catches accidental late replays."])

say_slide(
    ["Insert <code>(merchant_id, idem_key, request_hash)</code> <b>first</b>; let the PK decide",
     "Return <code>409</code> while in progress, stored response when done, <code>422</code> on hash mismatch",
     "Recover stuck rows via <code>payment_attempt</code>; document the 7-day TTL contract"],
    ["[+]", "V: If asked, I'd say: insert the idempotency key and request hash first inside the merchant shard and let the primary key decide.",
     "[+]", "V: Return 409 while in progress, replay the stored response once complete, and reject payload mismatches with 422.",
     "[+]", "V: Recover crashed in-progress rows through the attempt table, and document the seven-day expiry window.",
     "N: That fix creates the next question: now the payment is committed once — how do we notify the merchant without losing the event on a crash?"])

# ══════════════════════════════════════════════════════════════════════════════════════════════
# CHALLENGE 3: Crash between ledger and event
# ══════════════════════════════════════════════════════════════════════════════════════════════
challenge(
    3, 6, "A crash between the ledger and the event",
    "Your service crashes right between committing the ledger entry and publishing the webhook event to Kafka. What is the state?",
    ["N: Challenge three of six: the dual-write trap between the database and the event broker."])

stage("Challenge 3 · the failing case", "A crash 1 ms after COMMIT silently loses the payment.captured event", "seq-c3-crash",
      ["C: Trace the dual-write failure.",
       "[+]", "C: Payment service commits CAPTURED and the three balanced journal entries in PostgreSQL.",
       "[+]", "C: One millisecond later, before kafka dot produce runs, the pod is OOM-killed or preempted.",
       "[+]", "C: Kafka never receives payment.captured.",
       "[+]", "C: The merchant never receives a webhook, cancels the order, and the customer was charged fifty dollars for nothing — violating " + ps("S3") + "."],
      q=True, red=True, cap="Challenge 3 failing trace: dual write loses webhook event on pod crash")

zoom("Challenge 3 · where Payment service breaks", "Journal & outbox cannot atomically write both PostgreSQL and Kafka", "pay-c3-break",
     cards(
         ("red", "Naive answer", "Commit PostgreSQL, then call <code>kafka.produce()</code> — or produce first and commit second."),
         ("amb", "Why it breaks", "Commit-then-produce loses events on crash; produce-then-commit emits phantom events when PostgreSQL rolls back.")),
     ["[+]", "C: Inside Payment service, Journal and outbox breaks if it talks to two systems without one atomic commit.",
      "[+]", "C: Naive answer: commit SQL, then call Kafka produce — or reverse the order.",
      "[+]", "C: Either order breaks " + ps("S3") + ": crash in between and you either lose a real payment event or publish a phantom one."],
     q=True, red=True, cap="Component zoom: dual-write break at Journal & outbox")

mech_slide(
    3, 6, "Transactional outbox + WAL CDC (Debezium → Kafka)",
    protects=f"{pid('S3')} and {pid('L1')}",
    how="Insert <code>outbox_event</code> in the <b>same SQL commit</b> as the journal. Debezium tails WAL to Kafka in commit order; Webhook sender signs and delivers.",
    rules="Lost events on pod crashes, phantom events on rollback, and webhook latency on checkout.",
    costs="Operating Debezium and capping PostgreSQL replication slot WAL retention.",
    say=["C: Mechanism three: the transactional outbox tailed from the write-ahead log by Debezium into Kafka.",
         "[+]", f"C: It protects {ps('S3')} and keeps webhook delivery off checkout for {ps('L1')}.",
         "[+]", "C: How it works: write the outbox_event row inside the exact same PostgreSQL commit as the journal entries. Debezium reads the WAL through a logical replication slot and streams events to Kafka in commit order; Webhook sender delivers them asynchronously with HMAC signatures.",
         "[+]", "C: It rules out lost events on crash, phantom events on rollback, and slow merchant endpoints stalling checkout.",
         "[+]", "C: What it costs: operating Debezium and guarding the database's replication slot against runaway WAL retention."],
    live=False)

zoom("Challenge 3 · fix inside Payment service", "Journal & outbox writes balanced entries + outbox row atomically", "pay-c3-fix",
     cards(
         ("grn", "One level down", "One PostgreSQL <code>COMMIT</code> writes payment state + journal_txn + journal_entry rows + <code>outbox_event</code>. Zero broker calls on the request path."),
         ("blu", "Covers &amp; limit", "<b>Covers:</b> pod crashes, network blips, rollbacks. <b>Limit:</b> delivery is <b>at-least-once</b> — merchants must deduplicate on <code>event_id</code>.")) +
     rejl(*ST.rej(3)),
     ["[+]", "C: Journal and outbox writes the outbox row inside the exact same SQL transaction.",
      "[+]", "C: One level down: zero Kafka calls happen on the request thread — commit either persists both ledger and event, or neither.",
      "[+]", "C: Delivery is at-least-once, so every consumer deduplicates on event_id.",
      "[+]", "C: Rejected: publishing to Kafka right after COMMIT — a crash between the two loses the event forever."],
     cap="Component zoom: Journal & outbox fixed with atomic outbox insert")

stage("Challenge 3 · V3 container delta", "Version 3 adds Event log (Debezium + Kafka) and Webhook sender", "v3",
      ["C: Version three adds two containers onto our locked whiteboard.",
       "[+]", "C: Event log — Debezium tailing PostgreSQL's WAL into Kafka, partitioned by merchant_id in commit order.",
       "[+]", "C: And Webhook sender — Go workers consuming Kafka, signing payloads with HMAC-SHA256, and retrying merchant endpoints with exponential backoff and a dead-letter queue."],
      vtag="V3", cap="V3 container view: adds Event log and Webhook sender")

stage("Challenge 3 · protocol sequence", "Crash-proof event delivery from WAL commit to signed webhook", "seq-c3-fix",
      ["C: Walk the crash-proof sequence.",
       "[+]", "C: Payment service commits CAPTURED, the journal entries, and outbox_event E-501 in one transaction.",
       "[+]", "C: Even if the pod crashes one millisecond later, E-501 is already durable in the WAL.",
       "[+]", "C: Debezium reads the replication slot and publishes E-501 to Kafka in commit order.",
       "[+]", "C: Webhook sender consumes E-501.",
       "[+]", "C: It posts the signed JSON payload carrying E-501 and an HMAC timestamp header to the merchant.",
       "[+]", "C: The merchant verifies the signature, deduplicates by E-501, and replies 200 OK."],
      cap="Challenge 3 fix sequence: atomic outbox commit, WAL CDC, Kafka, signed webhook")

stage("Challenge 3 · ERD delta", "Schema delta: outbox_event table in the same shard", "erd-c3",
      ["C: One table joins the merchant shard.",
       "[+]", "C: outbox_event, keyed by event_id, carrying merchant_id, payment_id, event_type, and JSON payload. Because Debezium reads the WAL directly, rows can be pruned or dropped by daily partition without touching indexes."],
      cap="ERD delta C3: outbox_event table")

api_build(
    "Challenge 3 · API delta", "Wire delta: signed webhook headers and event_id dedup contract",
    "POST <merchant_webhook>",
    [("POST https://shop.example/webhooks", ("FR3",)),
     ("X-Webhook-Signature: t=1702,v1=9f8a", ("webhooks",)),
     ('{"event_id": "E-501",', ("S3",)),
     (' "event_type": "payment.captured",', ("FR3",)),
     (' "payment_id": "P-4401",', ("FR3",)),
     (' "attempt": 1}', ("webhooks",))],
    delta=True,
    say=["C: Here is the outbound webhook contract.",
         "[+]", "C: Asynchronous POST to the merchant's registered HTTPS endpoint.",
         "[+]", "C: X-Webhook-Signature carries a Unix timestamp and HMAC-SHA256 digest so merchants block spoofing and replay attacks.",
         "[+]", f"C: event_id E-501 — the unique dedup key required by {ps('S3')} under at-least-once delivery.",
         "[+]", "C: event_type payment.captured.",
         "[+]", "C: payment_id P-4401.",
         "[+]", "C: And attempt count for merchant diagnostics."])

S(tech(**ST.tech("outbox-log")), ST.say("outbox-log"), cls="theory")

push("Debezium stalls for four hours on a bad schema change — your PostgreSQL replication slot retains 200 GB of WAL and threatens to fill disk. Now what?")

S(plain(
    "Challenge 3 · second fix", "Protect the primary disk first; fall back to outbox polling",
    cards(
        ("red", "1 · Hard WAL cap on the slot",
         "Set <code>max_slot_wal_keep_size</code> (e.g. 50 GB) + page on-call at 10 GB lag so a stalled Debezium connector can <b>never</b> fill the primary disk and take down payments."),
        ("grn", "2 · Drop slot + indexed polling fallback",
         "If the cap trips, PostgreSQL invalidates the slot safely; a standby poller sweeps unpublished <code>outbox_event</code> rows by timestamp until Debezium is re-snapshotted."),
        ("blu", "3 · Consumers absorb duplicates",
         "Switching between CDC and fallback polling can re-emit a boundary window — Webhook sender and Balance projector already dedup by <code>event_id</code>."),
        cols=3)),
  ["C: That is the number-one operational failure mode of WAL CDC — an interviewer who asks it has run Debezium in production.",
   "[+]", "C: First, protect the database disk unconditionally: set PostgreSQL's max_slot_wal_keep_size to a hard cap like fifty gigabytes and page on-call at ten gigabytes of lag.",
   "[+]", "C: Second, if the slot ever invalidates, a dormant outbox poller sweeps recent outbox_event rows by created_at while we fix and recreate the Debezium slot.",
   "[+]", "C: Third, because both Webhook sender and downstream consumers deduplicate on event_id, any overlap during cutover is completely harmless."])

say_slide(
    ["Commit <code>outbox_event</code> in the <b>same transaction</b> as the journal entries",
     "Tail PostgreSQL WAL via Debezium into Kafka — zero extra DB load, commit order",
     "Cap <code>max_slot_wal_keep_size</code> so a stalled relay never fills primary disk"],
    ["[+]", "V: If asked, I'd say: write the outbox row inside the payment's database transaction so ledger and event commit atomically.",
     "[+]", "V: Tail the write-ahead log with Debezium into Kafka in commit order, and deliver signed webhooks asynchronously with event_id dedup.",
     "[+]", "V: And always cap max_slot_wal_keep_size so a stalled connector can never take down the payment database.",
     "N: That fix creates the next question: one marketplace merchant hits a flash sale at five thousand payments a second — and asks for a million one-time accounts."])

# ══════════════════════════════════════════════════════════════════════════════════════════════
# CHALLENGE 4: The hot merchant & a million one-time accounts
# ══════════════════════════════════════════════════════════════════════════════════════════════
challenge(
    4, 6, "The hot merchant, and a million one-time accounts",
    "One marketplace merchant hits 5,000 captures a second during a flash sale — and also creates a million one-time escrow accounts. Does your ledger hold?",
    ["N: Challenge four of six: hot-account lock contention, the partition-key proof, and the TigerBeetle upgrade path."])

stage("Challenge 4 · the failing case", "5,000 captures/s slam into a 670/s row-lock ceiling", "seq-c4-hot",
      ["C: Trace what happens if anyone kept a synchronously updated balance column on the merchant account.",
       "[+]", "C: A flash sale opens: five thousand captures a second pour in for Merchant M-1.",
       "[+]", "C: Each capture runs UPDATE account SET balance equals balance plus ninety-seven hundred WHERE id equals M-1.",
       "[+]", "C: Because PostgreSQL serialises updates to the same row, each transaction holds the row lock across WAL flush — roughly one point five milliseconds, capping throughput at about six hundred seventy updates a second.",
       "[+]", "C: Four thousand three hundred thirty requests a second pile up in the lock queue, blowing straight past our two-second checkout deadline.",
       "[+]", "C: Estimate two proved it: five thousand a second is seven-and-a-half times one row lock's ceiling."],
      q=True, red=True, cap="Challenge 4 failing trace: hot merchant serialised on one balance row lock")

zoom("Challenge 4 · where V3 breaks", "A synchronous balance update turns Ledger database into a bottleneck", "v3-break",
     cards(
         ("red", "Naive answer", "Update <code>account.balance</code> synchronously inside every capture transaction — or shard by <code>account_id</code>."),
         ("amb", "Why it breaks", "Row locks cap one hot merchant at ~670/s, and sharding by <code>account_id</code> turns every 3-account capture into a distributed 2PC.")),
     ["[+]", "C: Ledger database is marked BREAKS if captures touch a shared mutable balance row.",
      "[+]", "C: The naive answer either locks one balance row or tries to shard by account ID.",
      "[+]", "C: Locking fails at six hundred seventy a second; sharding by account forces cross-shard distributed transactions on every capture."],
     q=True, red=True, cap="V3 container zoom: Ledger database breaks under hot-merchant balance updates")

mech_slide(
    4, 6, "Append-only journal + async balance projector",
    protects=f"{pid('S2')} and {pid('L1')}",
    how="Captures only <b>INSERT</b> immutable <code>journal_entry</code> rows (zero row locks). Balance projector folds Kafka deltas into <code>account_balance</code> with an <code>as_of_entry</code> watermark.",
    rules="Row-lock serialisation on hot merchants (~670/s) and cross-shard 2PC on 3-account captures.",
    costs="Projected balances lag ~100–500 ms (labelled by watermark; sync checks handled in push).",
    say=["C: Mechanism four: append-only journal inserts on the capture path plus an asynchronous balance projector, all on merchant-keyed shards.",
         "[+]", f"C: It protects {ps('S2')} and keeps checkout inside two seconds for {ps('L1')}.",
         "[+]", "C: How it works: captures only INSERT new rows into journal_entry — zero row-lock contention on Merchant M-1. Balance projector consumes Kafka events in batches and updates account_balance with an as_of_entry_id watermark.",
         "[+]", "C: It rules out hot-row lock collapse and cross-shard distributed commits.",
         "[+]", "C: What it costs: projected dashboard balances lag by a few hundred milliseconds, clearly labelled by as_of_entry_id."],
    live=False)

stage("Challenge 4 · V4 container delta", "Version 4 adds Balance projector consuming Kafka journal events", "v4",
      ["C: Version four adds one container to our whiteboard.",
       "[+]", "C: Balance projector, a Go consumer group reading journal events from Event log and writing batched deltas to account_balance in Ledger database — completely off the checkout hot path."],
      vtag="V4", cap="V4 container view: adds Balance projector")

# Partition key comparison + 1M one-time accounts
S(plain(
    "Challenge 4 · partition key &amp; 1 M accounts", "Why merchant_id wins — and why 1 M accounts are trivial",
    table(["Partition key", "3-account capture", "Balance read", "Hot merchant (5 k/s)"], [
        ["<code>account_id</code>", "Cross-shard 2PC every time", "1 shard", "Still 1 hot shard"],
        ["<code>payment_id</code>", "1 shard", "Scatter-gather all shards", "Spread, but balance = full scan"],
        ["<code>time</code>", "1 shard (newest)", "Scatter-gather all shards", "All 10 k/s hit 1 newest shard"],
        ("pick", ["<b><code>merchant_id</code></b>", "<b>1 shard (ACID)</b>", "<b>1 shard</b>", "<b>Append-only inserts; 1 M accounts = ~100 MB rows</b>"]),
    ], "bt sm mx") +
    rejl(*ST.rej(4))),
  ["C: Let me prove the partition key and answer the million one-time accounts question directly.",
   "[+]", "C: Partition by account ID? Every three-account capture crosses shards and forces slow distributed commits.",
   "[+]", "C: Partition by payment ID? Captures stay local, but reading one merchant's balance scatters across all sixty-four shards.",
   "[+]", "C: Partition by time? Every single write in the company slams the newest shard.",
   "[+]", "C: Partition by merchant ID: every three-account capture and every merchant balance read stay inside one shard. And what about a million one-time escrow accounts? An account is just a row, not a partition — a million rows at one hundred bytes is roughly a hundred megabytes, changing nothing in the layout.",
   "[+]", "C: Rejected: updating one balance row per payment — it serialises the hot merchant on one lock."])

stage("Challenge 4 · ERD delta", "Schema delta: account_balance read projection with watermark", "erd-c4",
      ["C: Challenge four adds the read-optimised balance table.",
       "[+]", "C: account_balance — keyed by account_id with merchant_id, available_minor, and as_of_entry_id. It is never the source of truth: if corrupted or dropped, we rebuild it deterministically from journal_entry."],
      cap="ERD delta C4: account_balance projection table")

push("What if a hot merchant needs synchronous spend checks at 5,000/s — or our total ledger write volume outgrows PostgreSQL primaries?")

S(plain(
    "Challenge 4 · second fix", "Sharded sub-accounts for sync checks; TigerBeetle for the ledger core",
    cards(
        ("blu", "1 · Sharded sub-accounts (sync checks)",
         "Split one hot merchant's payable into <b>N sub-accounts</b> (e.g. 16 buckets). Each capture appends to bucket <code>hash(payment_id) % 16</code>; "
         "payouts sweep sub-accounts into the master account — multiplying lock capacity 16&times;."),
        ("grn", "2 · TigerBeetle as the ledger-core upgrade",
         "Purpose-built double-entry DB (Zig, 128-byte accounts/transfers, strict serialisability, batched on a single leader): fastest at raw debits/credits "
         "past PostgreSQL primaries — while keeping PostgreSQL for state machine, idempotency keys, and outbox."),
        cols=2)),
  ["C: Two clean scale-out levers when we push past even append-only PostgreSQL.",
   "[+]", "C: First, if a hot account genuinely needs synchronous balance checks — like an instant-spend marketplace wallet — shard it into sixteen logical sub-accounts hashed by payment ID, and sweep them periodically into the master payout account.",
   "[+]", "C: Second, when raw double-entry throughput outgrows PostgreSQL primaries altogether, TigerBeetle is the natural ledger-core upgrade: purpose-built in Zig with fixed one-hundred-twenty-eight-byte transfers and strict serialisability — while PostgreSQL remains beside it for the payment state machine, idempotency keys, and outbox."])

say_slide(
    ["Append immutable <code>journal_entry</code> rows on capture; project <code>account_balance</code> asynchronously",
     "Partition by <code>merchant_id</code> — an account is a ~100 B row, so 1 M accounts change nothing",
     "Scale further with sharded sub-accounts, or upgrade the ledger core to TigerBeetle"],
    ["[+]", "V: If asked, I'd say: keep captures strictly append-only in journal_entry and project account_balance asynchronously from Kafka so a hot merchant never hits a row lock.",
     "[+]", "V: Partition by merchant ID so three-account captures stay single-shard; a million one-time accounts are just a hundred megabytes of rows.",
     "[+]", "V: And past PostgreSQL, scale synchronous spend checks with sub-accounts or move the raw posting core to TigerBeetle.",
     "N: That fix creates the next question: your internal ledger balances to the penny — what when the bank's daily settlement file disagrees with your books?"])

# ══════════════════════════════════════════════════════════════════════════════════════════════
# CHALLENGE 5: 999,998 against 1,000,000
# ══════════════════════════════════════════════════════════════════════════════════════════════
challenge(
    5, 6, "999,998 against 1,000,000",
    "The bank's daily settlement statement says 999,998 dollars and your ledger says 1,000,000. What now?",
    ["N: Challenge five of six: reconciliation as a permanent, designed system component — plus the double-posting incident curveball."])

stage("Challenge 5 · the failing case", "Totals hide offsetting errors and cannot pinpoint 2 missing rows", "seq-c5-mismatch",
      ["C: Trace why comparing daily totals fails immediately.",
       "[+]", "C: At two in the morning, the processor's settlement file totals nine hundred ninety-nine thousand nine hundred ninety-eight dollars across two hundred ninety million lines.",
       "[+]", "C: Our ledger totals one million dollars.",
       "[+]", "C: A daily total check tells you two dollars are missing — with zero clue which rows out of two hundred ninety million diverged.",
       "[+]", "C: Worse, if one hundred dollars is missing and a separate hundred-dollar payment was duplicated, the daily totals match at zero difference while two customers are silently harmed.",
       "[+]", "C: And spreadsheets collapse completely when late chargebacks arrive ninety days later."],
      q=True, red=True, cap="Challenge 5 failing trace: daily total check hides offsetting errors")

stage("Challenge 5 · inside Reconciliation", "Five components inside Reconciliation", "comp-rec",
      ["C: First time entering Reconciliation, so here is its full C4 component view once.",
       "[+]", "C: Left side: File loader pulls raw settlement files from Card processors over SFTP and verifies checksums; Expectations reads our captured attempt rows from Ledger database.",
       "[+]", "C: Right side: Ref matcher outer-joins both streams by attempt_ref in Spark; every gap flows into Break queue, where Finance ops triages by type and SLA.",
       "[+]", "C: Bottom: Adjuster posts Finance-approved immutable reversing or adjusting transactions back into Ledger database."],
      cap="C4 Component view of Reconciliation")

zoom("Challenge 5 · where naive reconciliation breaks", "Matching on totals or amount+time cannot isolate breaks", "rec-c5-break",
     cards(
         ("red", "Naive answer", "Compare daily sum totals in a spreadsheet — or match rows by amount and timestamp."),
         ("amb", "Why it breaks", "Totals hide offsetting bugs; matching on amount and time collides on identical $9.99 subscriptions and breaks on fee differences.")),
     ["[+]", "C: Ref matcher breaks if it compares totals or joins on amount and time.",
      "[+]", "C: Naive answer: daily totals or amount-plus-timestamp matching.",
      "[+]", "C: Neither can isolate the exact broken payment out of estimate six's two hundred ninety million daily lines."],
     q=True, red=True, cap="Component zoom: Ref matcher breaks without attempt_ref")

mech_slide(
    5, 6, "Expectation join by attempt_ref + owned breaks",
    protects=f"{pid('S2')} and {pid('L2')}",
    how="Archive raw SFTP files; export expected captures by <code>attempt_ref</code> net of fees; outer-join in Spark (~5 min). Stamps <code>settled_at</code>; gaps become owned <code>recon_break</code> rows.",
    rules="Hidden offsetting errors, unowned drift against banks, and manual SQL edits to history.",
    costs="~5 min/day Spark compute, raw file archive, and a permanent Finance ops break workflow.",
    say=["C: Mechanism five: expectation-based reconciliation by attempt reference with an owned break workflow.",
         "[+]", f"C: It protects {ps('S2')} and closes the loop on {ps('L2')}.",
         "[+]", "C: How it works: archive every raw SFTP file unchanged, generate expected settlement rows keyed by our attempt_ref net of fees, and outer-join in Spark — five minutes for two hundred ninety million lines from estimate six. Matches stamp settled_at; mismatches become typed recon_break rows with an owner and SLA.",
         "[+]", "C: It rules out hidden offsetting errors and ad-hoc database edits.",
         "[+]", "C: What it costs: five minutes of nightly Spark batch, raw file storage, and treating break triage as a permanent monitored workflow — not a sign the code is buggy."],
    live=False)

zoom("Challenge 5 · fix inside Reconciliation", "Expectations, Ref matcher, Break queue, and Adjuster", "rec-c5-fix",
     cards(
         ("grn", "Four break types", "<b>1.</b> Missing at processor · <b>2.</b> Missing in ledger (late UNKNOWN capture) · <b>3.</b> Amount/fee differs · <b>4.</b> Duplicate at processor."),
         ("blu", "Covers &amp; limit", "<b>Covers:</b> silent bank bugs, lost webhooks, late chargebacks, fee drift. <b>Limit:</b> T+1 to T+3 settlement lag means intraday detection still needs challenge 6's live SLIs.")) +
     rejl(*ST.rej(5)),
     ["[+]", "C: Expectations produces every captured attempt we expect to settle, net of contracted fees.",
      "[+]", "C: Ref matcher outer-joins raw file lines against expectations on attempt_ref.",
      "[+]", "C: Break queue classifies every mismatch into one of four types with an owner and one-day SLA.",
      "[+]", "C: Adjuster writes immutable reversing or fee-adjustment journal transactions — never UPDATEs.",
      "[+]", "C: Those four break types cover every possible disagreement between two ledgers: missing at processor, missing in our ledger, amount or fee differs, and duplicate at processor.",
      "[+]", "C: Its honest limit is settlement lag — bank files arrive a day later, so live outages still need challenge six's SLIs.",
      "[+]", "C: Rejected: matching on amount and time alone — two identical subscriptions in the same minute collide."],
     cap="Component zoom: Reconciliation fixed with Expectations, Ref matcher, Break queue, and Adjuster")

stage("Challenge 5 · V5 container delta", "Version 5 adds Reconciliation (Spark) and Finance ops", "v5",
      ["C: Version five completes our architecture whiteboard.",
       "[+]", "C: Reconciliation — Spark batch pulling SFTP files from Card processors and joining against Ledger database expectations.",
       "[+]", "C: And Finance ops — working the break queue and approving audited adjustments over HTTPS."],
      vtag="V5", cap="V5 container view: adds Reconciliation and Finance ops")

stage("Challenge 5 · protocol sequence", "From raw SFTP file to settled_at stamps and immutable adjustments", "seq-c5-fix",
      ["C: Walk the daily reconciliation pipeline.",
       "[+]", "C: Reconciliation downloads the raw SFTP file and stores it unchanged with a checksum.",
       "[+]", "C: It exports expected settled captures from Ledger database keyed by attempt_ref.",
       "[+]", "C: Spark runs the outer join across two hundred ninety million lines in roughly five minutes.",
       "[+]", "C: Matched rows stamp settled_at; mismatches insert typed recon_break rows.",
       "[+]", "C: Finance ops triages open breaks within one business day — grouping systemic fee bugs automatically.",
       "[+]", "C: Any ledger correction goes through POST slash v1 slash adjustments, appending a new balanced reversing transaction."],
      cap="Challenge 5 fix sequence: raw SFTP, expectations, Spark join, breaks, immutable adjustments")

stage("Challenge 5 · ERD delta", "Schema delta: settled_at and the recon_break table", "erd-c5",
      ["C: Challenge five adds settlement tracking and the break queue.",
       "[+]", "C: On payment_attempt, we add settled_at to mark bank-confirmed settlement.",
       "[+]", "C: And we add recon_break — break_id, attempt_ref, break_type, ledger_minor, bank_minor, owner, and status — turning discrepancies into tracked, auditable tickets."],
      cap="ERD delta C5: payment_attempt.settled_at and recon_break table")

api_build(
    "Challenge 5 · API delta", "Wire delta: audited immutable adjustments & chargebacks",
    "POST /v1/adjustments",
    [("POST /v1/adjustments HTTP/1.1", ("FR4",)),
     ("Idempotency-Key: ADJ-771", ("S1",)),
     ('{"original_txn_id": "T-9001",', ("S2",)),
     (' "break_id": "B-304",', ("recon",)),
     (' "reason_code": "CHARGEBACK",', ("FR2",)),
     (' "amount_minor": 5000}', ("audit",))],
    delta=True,
    say=["C: Every finance adjustment or Day-90 chargeback uses one audited endpoint.",
         "[+]", "C: POST slash v1 slash adjustments — internal Finance ops API.",
         "[+]", f"C: Idempotency-Key ADJ-771 so an adjustment itself can never double-post, keeping {ps('S1')}.",
         "[+]", f"C: original_txn_id linking straight back to the immutable capture for {ps('S2')}.",
         "[+]", "C: break_id tying the adjustment to the reconciliation ticket that proved it.",
         "[+]", "C: reason_code — CHARGEBACK, FEE_DIFF, or BUG_REVERSAL.",
         "[+]", "C: And exact minor amount five thousand cents."])

S(tech(**ST.tech("reconciliation")), ST.say("reconciliation"), cls="theory")

push("Curveball: a bad release double-posted 40,000 journal entries last night, and some merchants have already been paid out. What do you do?")

S(plain(
    "Challenge 5 · second fix (curveball)", "Never UPDATE history: halt payouts, reverse, offset",
    cards(
        ("red", "1 · Halt payouts + keep history",
         "Flip the payout kill switch immediately. <b>Never</b> run <code>UPDATE</code> or <code>DELETE</code> on <code>journal_entry</code> — preserve the forensic trail."),
        ("grn", "2 · Deterministic reversing batch",
         "Query the 40,000 duplicate <code>txn_id</code>s from the release window; post 40,000 balanced <code>kind='REVERSAL'</code> txns idempotently."),
        ("blu", "3 · Offset + merchant notice",
         "Reversals turn paid-out accounts negative (receivable), offsetting the next payout — with proactive merchant notice and audit trail."),
        cols=3)),
  ["C: That curveball is why double-entry immutability pays off on your worst night.",
   "[+]", "C: First, hit the payout kill switch immediately to stop further cash outflow, and never touch UPDATE or DELETE on journal_entry — mutating history destroys the audit trail while the incident is live.",
   "[+]", "C: Second, query the exact forty thousand duplicate txn_ids from the bad release window and run an idempotent batch posting forty thousand balanced REVERSAL transactions referencing each original.",
   "[+]", "C: Third, for merchants already paid out, the reversal cleanly creates a negative receivable balance that offsets their next settlement — and engineering plus finance proactively notify affected merchants with the exact transaction audit trail."])

say_slide(
    ["Reconciliation is a <b>permanent component</b> — two external ledgers will always diverge",
     "Join raw SFTP files against expectations by <code>attempt_ref</code> in Spark; own every break",
     "Correct bugs and chargebacks with <b>new reversing entries</b>, never SQL edits"],
    ["[+]", "V: If asked, I'd say: reconciliation is not a bandage for buggy code — it is a permanent component whenever another party keeps its own books.",
     "[+]", "V: Join raw settlement files line by line on attempt_ref in Spark and turn every gap into a typed, owned break.",
     "[+]", "V: And when a bug or chargeback hits, fix it with new immutable reversing transactions and payout offsets — never UPDATE or DELETE.",
     "N: That creates our final challenge: everything is built and reconciled tomorrow — how do you know it is broken at three in the morning before finance calls?"])

# ══════════════════════════════════════════════════════════════════════════════════════════════
# CHALLENGE 6: Observability (always last)
# ══════════════════════════════════════════════════════════════════════════════════════════════
challenge(
    6, 6, "How would you know it is broken before finance does?",
    "HTTP 5xx is zero, CPU is 35 %, and p99 latency is 180 ms — yet money is silently drifting. How do you know at 3 a.m. before finance calls?",
    ["N: Challenge six of six — observability, business-invariant SLIs, and the Engineering Manager operational bar."])

stage("Challenge 6 · the failing case", "Every infra dashboard stays green while 120,000 payments stall", "seq-c6-silent",
      ["C: Trace how a payment system fails silently while infrastructure looks spotless.",
       "[+]", "C: At two-ten in the morning, a processor introduces a new soft-decline code 912.",
       "[+]", "C: Four percent of payments return code 912.",
       "[+]", "C: Our adapter does not recognise 912, falls into the safe default — UNKNOWN — and parks them for inquiry.",
       "[+]", "C: Payment service returns 202 Accepted cleanly: HTTP 5xx is zero percent, p99 latency is one hundred eighty milliseconds, CPU is thirty-five percent.",
       "[+]", "C: Every infrastructure panel stays green all night.",
       "[+]", "C: At nine-fifteen, Finance ops opens the settlement report and discovers one hundred twenty thousand stuck payments."],
      q=True, red=True, cap="Challenge 6 failing trace: unmapped processor code causes silent UNKNOWN pileup")

zoom("Challenge 6 · where V5 is blind", "Without invariant SLIs, Payment service, Event log, and Recon fail silently", "v5-break",
     cards(
         ("red", "Naive answer", "Alert on HTTP 5xx error rate, p99 latency, and host CPU."),
         ("amb", "Why it breaks", "Stuck UNKNOWNs return 202, a stalled Debezium slot does not raise API 5xx, and a rounding bug stays invisible until T+1 settlement.")),
     ["[+]", "C: Payment service fails silently when approval rates drop or UNKNOWN age climbs.",
      "[+]", "C: Event log fails silently when Debezium's replication slot lags while API calls still commit.",
      "[+]", "C: Reconciliation fails silently if break count or break age spikes without paging owners.",
      "[+]", "C: Naive infrastructure alerts miss all three.",
      "[+]", "C: We need business-invariant SLIs measured directly on money state."],
     q=True, red=True, cap="V5 container zoom: silent failure surfaces in Payment service, Event log, and Reconciliation")

mech_slide(
    6, 6, "Invariant SLIs + symptom pairs + penny probe",
    protects=f"{pid('S2')} and {pid('L2')}",
    how="Alert on approval rate vs last week, <code>UNKNOWN</code> count &amp; p99 age (&gt; 15 m), WAL slot lag, break rate &amp; age, and zero-sum (= 0) — plus a $0.01 synthetic probe.",
    rules="Silent money drift discovered first by Finance ops or angry merchants hours later.",
    costs="Domain metric exporters, a sandboxed canary merchant, and symptom-pair runbooks.",
    say=["C: Mechanism six: business-invariant SLIs, symptom-pair diagnosis, and an end-to-end synthetic penny probe.",
         "[+]", f"C: It protects {ps('S2')} and {ps('L2')} in live operations.",
         "[+]", "C: How it works: measure approval rate by processor against the same hour last week, UNKNOWN count and p99 age past fifteen minutes, Debezium WAL slot lag in bytes, unmatched break rate and age, and a continuous zero-sum invariant check — backed by a one-cent synthetic payment running end to end every minute.",
         "[+]", "C: It rules out silent failures discovered by finance nine hours later.",
         "[+]", "C: What it costs: low-overhead domain metrics, a sandboxed canary account, and symptom-pair runbooks."],
    live=False)

zoom("Challenge 6 · fix across V5", "Domain SLIs wired into Payment service, Event log, and Reconciliation", "v5-fix",
     cards(
         ("grn", "Synthetic $0.01 canary probe", "Runs every 60 s through API → PostgreSQL → sandbox adapter → Debezium → Kafka → Webhook → Balance projector, verifying end-to-end delivery inside 5 s."),
         ("blu", "Zero-sum continuous auditor", "Periodic query per shard verifies <code>SUM(signed_minor) = 0</code> across recent transactions and <code>SUM(entries) == account_balance</code> within watermark; any non-zero triggers P0 halt.")) +
     rejl(*ST.rej(6)),
     ["[+]", "C: Payment service exports approval rate by processor and UNKNOWN p99 resolution age.",
      "[+]", "C: Event log exports replication slot lag in bytes and outbox publish latency.",
      "[+]", "C: Reconciliation exports unmatched break count by type and SLA-breaching break age.",
      "[+]", "C: A one-cent synthetic probe tests the entire live pipeline every sixty seconds.",
      "[+]", "C: And a continuous zero-sum auditor proves the books balance across every shard.",
      "[+]", "C: Rejected: alerting on HTTP error rate alone — finance finds the break before the dashboard does."],
     cap="V5 container zoom: business-invariant SLIs across Payment service, Event log, and Reconciliation")

# Symptom-pair diagnosis table (GUIDELINES §7.6)
S(plain(
    "Challenge 6 · diagnosis", "Six symptom pairs for the 3 a.m. on-call engineer",
    table(["Signal A", "Signal B", "Root cause", "Action"], [
        ["<code>UNKNOWN</code> age &gt; 15 m", "Approvals flat", "New code or Inquiry stalled", "Inspect codes; restart Inquiry"],
        ["<code>UNKNOWN</code> spikes", "Approvals drop", "Processor outage", "Verify breaker routes NEW calls"],
        ["WAL slot lag rises", "DB disk drops", "Debezium stalled", "Enforce WAL cap + poll fallback"],
        ["Breaks &gt; 0.05 %", "1 break type", "Fee or parser drift", "Pause auto-adj; diff SFTP parser"],
        ["Zero-sum &ne; 0", "Any signal", "Trigger bypassed / bug", "<b>P0:</b> halt payouts at once"],
        ["Webhook DLQ up", "Kafka green", "Merchant endpoint down", "Isolate tenant; alert merchant"],
    ], "bt xs")),
  ["C: On-call engineers diagnose from symptom pairs, never one isolated graph.",
   "[+]", "C: UNKNOWN age climbing while approval rate stays flat points straight to an unmapped code or stalled Inquiry job — exactly our three a.m. scenario.",
   "[+]", "C: UNKNOWN count spiking while approval rate drops means an external processor outage — verify the breaker routes new traffic to backup.",
   "[+]", "C: WAL slot lag climbing while primary disk drops means Debezium is stuck — watch the WAL cap and engage polling fallback.",
   "[+]", "C: Reconciliation breaks spiking in one single break type means a fee-table or file-parser change.",
   "[+]", "C: Zero-sum audit non-zero is an immediate P0 — halt payouts at once.",
   "[+]", "C: And Webhook dead-letter queue climbing while Kafka is healthy isolates a broken merchant endpoint without waking the ledger team."])

stage("Challenge 6 · ERD delta", "Schema delta: resolved_at and sla_due_at power age SLIs", "erd-c6",
      ["C: Two final timestamps complete the physical model.",
       "[+]", "C: payment_attempt.resolved_at lets us measure exact p99 UNKNOWN resolution age against our fifteen-minute NFR.",
       "[+]", "C: recon_break.sla_due_at drives one-business-day break aging alerts before finance close."],
      cap="ERD delta C6: payment_attempt.resolved_at and recon_break.sla_due_at")

push("It is 3 a.m. and payments are failing. What is your on-call runbook, how do you split this system across three teams, and what are the one-way doors?")

S(plain(
    "Challenge 6 · EM operational bar", "Runbook, three team seams, and two one-way doors",
    cards(
        ("red", "1 · 3 a.m. incident runbook",
         "<b>Step 1:</b> check processor health &amp; circuit breakers (route NEW calls to backup). <b>Step 2:</b> check shard locks &amp; WAL slot lag. <b>Step 3:</b> never bulk-retry <code>UNKNOWN</code>s blindly — let inquiry reconcile."),
        ("blu", "2 · Three team seams",
         "<b>Payments Core</b> (API, idempotency, adapters, inquiry) · <b>Ledger Platform</b> (journal schema, sharding, outbox, projector) · <b>Reconciliation &amp; Finance Ops</b> (Spark batch, breaks, adjustments). Teams own contracts, never shared tables."),
        ("amb", "3 · Two one-way doors",
         "<b>1. The immutable ledger schema</b> (minor units, double-entry legs, merchant shard key) · <b>2. The external idempotency contract</b> (key headers, 409/422, TTL). Get both right on day one."),
        cols=3)),
  ["C: Answering the Engineering Manager layer cleanly.",
   "[+]", "C: First, the three a.m. runbook: check processor health and breakers first to route new payments to backup; check database locks and WAL slot lag second; and never manually replay UNKNOWN payments without inquiring.",
   "[+]", "C: Second, three clean team seams: Payments Core owns intake, adapters, and inquiry; Ledger Platform owns the double-entry journal, sharding, and outbox; Reconciliation and Finance Ops owns settlement matching and breaks. They integrate over versioned APIs and Kafka events, never direct cross-team table edits.",
   "[+]", "C: Third, the two one-way doors you cannot cheaply change later: the immutable double-entry schema and merchant partition key, and the external idempotency contract with merchants. Everything else — Debezium versus polling, Spark versus Java, PostgreSQL versus TigerBeetle — is a two-way door."])

say_slide(
    ["Watch business invariants: approval rate, <code>UNKNOWN</code> age, WAL lag, break age, zero-sum",
     "Run a $0.01 synthetic probe end to end every minute; diagnose by symptom pairs",
     "Split into 3 contract-owned teams; get ledger schema and idempotency right on day one"],
    ["[+]", "V: If asked, I'd say: watch business invariants — approval rate by processor, UNKNOWN resolution age, WAL slot lag, unmatched break age, and continuous zero-sum.",
     "[+]", "V: Run a one-cent synthetic probe end to end every minute and give on-call symptom-pair runbooks.",
     "[+]", "V: Organise around three contract-owned teams, and treat the ledger schema and idempotency contract as the two one-way doors."])
