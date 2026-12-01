from dsl import *
import stack
P = "[+]"
B = lambda x: f'<span class="bad">{x}</span>'
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 6   # challenges

# ───────────────────────── 4 · C4 evolution through interviewer challenges ─────────────────────────
chapter(4, "Design, driven by challenges", 3, "V1 is the C4 container view; six interviewer challenges evolve it", [
 "C: Chapter four: the design. We start with V1, the simplest C4 container view that satisfies the happy path with three-state seats in PostgreSQL and a separate order service for the slow payment provider. Then the interviewer attacks it six times."])

stage("C4 level 2 · containers", "The simplest happy-path design: three-state seats in PostgreSQL", "v1", [
 "C: Version one, revealed in the order a booking travels.", P,
 "C: The fan, in a browser or mobile app.", P,
 "C: The CDN and edge gateway, serving the static venue layout and routing API calls.", P,
 "C: The inventory service, which owns seat availability and hold creation.", P,
 "C: The booking database in PostgreSQL 16, holding the seat rows, holds, orders and tickets.", P,
 "C: The order service, separated from inventory so slow external payment calls never block seat claims.", P,
 "C: And the external payment provider. Simple, clean, and ready for the first challenge."],
 vtag="V1", cap="V1: the C4 container view before waiting room, event log or prober")

stage("Flow · FR2, FR3 and FR4 on V1", "Walk the happy path once: browse, hold, pay and issue", "flow-v1", [
 "C: Let's walk the happy path on V1 once, numbered one to six.", P,
 "C: One: the fan loads the event page and clicks seats one-oh-one and one-oh-two through the edge gateway.", P,
 "C: Two: the gateway forwards the hold request to the inventory service.", P,
 "C: Three: the inventory service claims the seats in PostgreSQL with a five-minute hold.", P,
 "C: Four: the fan enters card details and posts the order to the order service.", P,
 "C: Five: the order service calls the payment provider to authorize and capture the card.", P,
 "C: Six: on approval, the order service marks the seats sold and writes the ticket rows in PostgreSQL."],
 cap="V1 happy path: hold seats in PostgreSQL, then pay through the order service")

S(tech(**ST.tech("db")), ST.say("db"))
S(tech(**ST.tech("cdn")), ST.say("cdn"))

# ───────── Challenge 1 · two fans, one seat — and an abandoned hold ─────────
challenge(1, T, "Two fans, one seat — and an abandoned hold",
          "Two users click seat 102 in the same millisecond. Walk me through it, mechanically — and then tell me what happens when the winner closes their laptop and your cleanup job is down for ten minutes.",
          ["N: Challenge one tests the transactional core: atomic multi-seat claims, deadlock prevention, and hold expiry when a background job fails."])

S(trace("Challenge 1 of 6 · the trace", "A read-then-write race, a deadlock, and a dead sweeper", [
  ("10:00:01.120", "Fan A and Fan B both SELECT seat 102 → AVAILABLE"),
  ("10:00:01.125", "A writes HELD; 1 ms later B overwrites → " + B("both hold seat 102")),
  ("10:00:02.000", "C locks [101, 102] while D locks [102, 101] → " + B("deadlock")),
  ("10:05:00.000", "Winner closes laptop; sweeper is down → " + B("seat 102 stuck in HELD"))],
  hedge=("Both properties broken", f"Read-then-write breaks {pid('S1')}; sweeper-only expiry breaks {pid('L1')}.")), [
 "C: Here is the trace that breaks a naive implementation.", P,
 "C: At one point one-two-zero seconds, Fan A and Fan B both read seat one-oh-two and both see AVAILABLE.", P,
 "C: Both issue updates; the second overwrites the first, and both fans advance to payment for the same seat.", P,
 "C: A second later, Fan C tries to lock seats one-oh-one then one-oh-two while Fan D locks one-oh-two then one-oh-one: classic AB-BA deadlock.", P,
 "C: And when the winner closes their laptop, the hold expires at ten-oh-five, but if a cron sweeper is the only thing freeing rows and it crashes for ten minutes, seat one-oh-two stays unbuyable during the peak of the sale.", P,
 f"C: That breaks both {ps('S1')} and {ps('L1')}."])

stage("C4 level 3 · the inventory service", "Inside the inventory service: five components", "comp-inv", [
 "C: To fix this properly, we open the C4 component view of the inventory service.", P,
 "C: Hold requests from the gateway enter the claim engine, which talks directly to the booking database.", P,
 "C: Alongside it sits the hold sweeper, scanning for expired holds.", P,
 "C: Below, the order service calls the freeze and sell gate during checkout.", P,
 "C: And on the right, the promoter's layout handler and the outbox relay that publishes committed seat changes."],
 cap="C4 component view: inside the inventory service")

zoom("Challenge 1 of 6 · the break", "Read-then-write claims and sweeper-only expiry", "claim-break",
     strip(("case", "Naive answer", "“SELECT the seat in application code, then UPDATE it; run a cron job every minute to clear expired holds.”"),
           ("case", "Break", "Two readers slip through the gap between SELECT and UPDATE; unsorted multi-seat locks deadlock; a dead cron job freezes inventory.")), [
 "C: On the component zoom, two components are in play.", P,
 "C: The claim engine is marked breaks,", P,
 "C: and so is the hold sweeper.", P,
 "C: The naive answer checks availability in application code before updating, and relies on a background cron job to clear expired holds.", P,
 "C: That leaves a race window between read and write, deadlocks on overlapping seat pairs, and turns a crashed sweeper into frozen inventory."], q=True, red=True, cap="C4 component zoom: claim engine and hold sweeper")

mech_slide(1, 6, "Sorted NOWAIT conditional claim + dual-path expiry", pid("S1") + " and " + pid("L1"),
           "Sort requested seat IDs ascending, lock with FOR UPDATE NOWAIT, and claim in one UPDATE whose WHERE clause accepts AVAILABLE or an expired HELD row while minting a fencing token; pair with a 5 s SKIP LOCKED sweeper.",
           "Read-then-write races, multi-seat deadlocks, connection-pool pileups, and seats stuck when the sweeper lags.",
           "Losers get an immediate 409 Conflict; hot rows contend on the event primary.", [
 "C: Mechanism one.", P,
 f"C: It protects {ps('S1')} and {ps('L1')}.", P,
 "C: Sort the requested seat IDs in ascending order, lock them with FOR UPDATE NOWAIT so contended locks fail in milliseconds instead of queueing, and run one conditional UPDATE whose WHERE clause accepts either AVAILABLE or a HELD row whose expires_at is in the past, while incrementing a fencing token. Pair that lazy check with a five-second SKIP LOCKED sweeper.", P,
 "C: It rules out read-then-write races, AB-BA deadlocks, connection pileups on hot seats, and seats stuck in limbo when the sweeper is down.", P,
 "C: It costs an immediate 409 on a lock collision, which we turn into a fast retry by returning the fresh bitmap."], part="Mechanism")

S(plain("Challenge 1 of 6 · the options", "Five ways to reserve a seat across checkout", table(["Approach", "Atomic?", "No 3m conn?", "Multi-seat?", "Fails when"], [
  ["a · read seat, then write hold", "no", "yes", "no", "two readers see AVAILABLE and double-sell"],
  ["b · DB row lock across checkout", "yes", "<b>no (3 m)</b>", "yes", "200 connections empty in seconds"],
  ["c · Redis lock per seat", "mostly", "yes", "awkward", "lease expires mid-commit; desyncs from DB"],
  ["d · SERIALIZABLE / version col", "yes", "yes", "loop", "high abort storm under 20:1 contention"],
  ("pick", ["<b>e · sorted NOWAIT + conditional UPDATE + lazy TTL</b>", "<b>yes</b>", "<b>yes</b>", "<b>yes</b>", "hot seat losers get fast 409 + bitmap"])], "bt xs mx") +
  line("A hold is data with an expiry and fencing token, never a connection held across a human.", "a")), [
 "C: Five options compared.", P,
 "C: Option A, read then write: double-sells immediately.", P,
 "C: Option B, holding a DB row lock across a three-minute checkout: empties the connection pool in seconds.", P,
 "C: Option C, a Redis distributed lock per seat: adds a second system whose lease can expire right before SQL commits.", P,
 "C: Option D, SERIALIZABLE or optimistic version loops: high abort storms under twenty-to-one contention.", P,
 "C: Option E, our pick: sort seat IDs, lock with FOR UPDATE NOWAIT, and run one conditional UPDATE with lazy and sweeper expiry.", P,
 "V: A hold is persisted data with an expiry and a fencing token, never a database lock held across a human."])

stage("Mechanism 1 · at protocol level", "Fan A claims seats; Fan B fails fast with a fresh bitmap", "seq-claim", [
 "C: Let's trace the race at protocol level.", P,
 "C: Fan A posts a hold for seats one-oh-one and one-oh-two with idempotency key k-a-one.", P,
 "C: The inventory service locks one-oh-one and one-oh-two in ascending order with FOR UPDATE NOWAIT.", P,
 "C: In the same millisecond, Fan B asks for seats one-oh-two and one-oh-three.", P,
 "C: Fan B's NOWAIT lock on seat one-oh-two sees Fan A's lock and aborts immediately without queueing a connection.", P,
 "C: Fan B receives a 409 Conflict in eight milliseconds carrying the fresh six-kilobyte bitmap so their screen updates at once.", P,
 "C: Meanwhile Fan A's conditional UPDATE sets state to HELD and mints fencing token nine-oh-one, accepting the row whether it was AVAILABLE or an expired hold.", P,
 "C: The hold row and outbox event commit together,", P,
 "C: and Fan A gets 201 Created with hold h-seventy-seven and token nine-oh-one."],
 cap="Sorted FOR UPDATE NOWAIT + conditional UPDATE: no deadlock, no queued connections, fast 409 with fresh bitmap")

S(plain("Challenge 1 of 6 · the SQL, one level down", "The claim statement and lazy expiry",
  chips("Read Committed", "all-or-nothing check", "lazy + sweeper expiry") +
  pseudo("SELECT seat_id FROM event_seat\n WHERE event_id = $1 AND seat_id = ANY($2)\n ORDER BY seat_id FOR UPDATE NOWAIT;\nUPDATE event_seat\n   SET state = 'HELD', hold_id = $3,\n       fencing_token = nextval('fence_seq'),\n       expires_at = now() + interval '5 min'\n WHERE event_id = $1 AND seat_id = ANY($2)\n   AND (state = 'AVAILABLE' OR expires_at < now());", hl=(3, 6, 9))), [
 "C: Look at the exact SQL.",
 "C: First, SELECT the requested seats ordered by seat_id FOR UPDATE NOWAIT. Ordering prevents deadlocks; NOWAIT prevents connection pileups.",
 "C: Next, the conditional UPDATE sets state to HELD, assigns the hold ID, increments the monotonic fencing_token sequence, and sets expires_at five minutes out.",
 "C: Look at lines eleven and twelve: the WHERE clause matches if state is AVAILABLE, OR if state is HELD and expires_at is before now. That single disjunct is lazy expiry: an expired seat is claimable the millisecond its clock runs out, even if the sweeper has been dead for ten minutes. If the number of updated rows is less than the requested array length, we roll back and return 409."])

zoom("Challenge 1 of 6 · the fix", "Lazy expiry in the claim predicate + a 5 s sweeper", "claim-fix",
     strip(("fixb", "Mechanism", "Claim engine: sorted <code>FOR UPDATE NOWAIT</code> + conditional <code>UPDATE</code> with lazy expiry and <code>fencing_token</code>. Hold sweeper: every 5 s, <code>LIMIT 500 FOR UPDATE SKIP LOCKED</code>, frees untouched expired rows and writes <code>SeatsReleased</code> to the outbox."),
           ("whyb", "Covers, and does not", "Covers same-millisecond collisions, overlapping pairs, and sweeper outages. Does not stop a hold expiring while payment is in flight: that is Challenge 2.")) + rejl(*ST.rej(1)), [
 "C: Back on the inventory component zoom, two components are now marked fixed.", P,
 "C: The claim engine,", P,
 "C: and the hold sweeper.", P,
 "C: One level down: lazy expiry in the claim engine guarantees correctness without any background job, while the hold sweeper runs every five seconds in batches of five hundred with FOR UPDATE SKIP LOCKED so it never blocks a live buyer, releasing untouched expired seats and writing SeatsReleased to the outbox so the map catches up.", P,
 "C: That covers same-millisecond clicks, multi-seat deadlocks and sweeper downtime. It does not yet cover a hold that expires while the payment provider is charging the card: that is challenge two.", P,
 "C: Rejected: holding seats with a Redis TTL or relying on a sweeper alone. A Redis key can vanish out of sync with PostgreSQL, and sweeper-only expiry leaves seats unbuyable whenever the job lags."], cap="C4 component zoom: claim engine and hold sweeper fixed")

S(tech(**ST.tech("inv")), ST.say("inv"))

push("What if a bug in a new endpoint bypasses your state check and tries to issue a second ticket for seat 102, or the PostgreSQL primary fails over mid-claim?")
S(plain("Challenge 1 of 6 · one level deeper", "An independent database constraint and synchronous replication", cards(
  ("grn", "Belt and braces in the schema", "The <code>ticket</code> table enforces <code>UNIQUE (event_id, seat_id)</code>. Even if broken code skipped the hold state check, PostgreSQL aborts the second ticket insert."),
  ("amb", "Synchronous standby failover", "The event primary replicates synchronously to a standby in another zone (<code>synchronous_commit = on</code>). An acknowledged 201 hold is never lost on failover."),
  ("red", "Honest limit", "A primary failover takes ~5–10 seconds of refused holds while promotion completes — brief unavailability, never a double sale."), cols=3)), [
 P, "C: Two independent guards are far less likely to fail together. The ticket table carries UNIQUE on event_id and seat_id, so even if an application bug skipped the hold state machine, the database rejects a second ticket for seat one-oh-two.", P,
 "C: And for primary failover mid-claim, synchronous replication to a warm standby ensures no committed 201 hold is ever rolled back; an in-flight uncommitted transaction simply aborts and the client retries with its idempotency key.", P,
 "C: The honest limit: promotion pauses writes for five to ten seconds, costing brief errors, never a double sale."])

say_slide([
 "<b>One conditional UPDATE</b> with sorted <code>FOR UPDATE NOWAIT</code> and a fencing token",
 "<b>Dual-path expiry</b>: lazy inside the claim predicate, plus a 5 s <code>SKIP LOCKED</code> sweeper",
 "<b>Independent second guard</b>: <code>UNIQUE (event_id, seat_id)</code> on the ticket table"], [
 "[+]", "V: If asked, I'd say: claiming seats is one conditional update after locking rows in sorted order with FOR UPDATE NOWAIT, minting a fencing token and returning a fresh bitmap on 409.",
 "[+]", "V: Expiry uses two paths: lazy evaluation inside the claim's WHERE clause so correctness never depends on a job, and a five-second SKIP LOCKED sweeper so the map and waitlist catch up.",
 "[+]", "V: And the ticket table enforces a unique constraint on event and seat as an independent second guard.",
 "[pause: 1.0]",
 "N: That fix creates the next question: what happens when the five-minute hold expires while the payment provider is still thinking?"])

# ───────── Challenge 2 · hold expires while payment is in flight ─────────
challenge(2, T, "The hold expires while payment is in flight",
          "Fan A submits payment at 4 minutes 50 seconds. The hold expires at 5:00 while the payment provider is still thinking, Fan C claims seat 101 at 5:01, and at 5:05 the provider answers 'approved' for Fan A. What do you do?",
          ["N: Challenge two is the signature probe of this question. There is no magic network fix; the candidate must prevent the race and own the residual edge case."])

S(trace("Challenge 2 of 6 · the trace", "A slow payment provider meets an expiring hold", [
  ("10:04:50", "Fan A (hold h-77, token 901) clicks Pay; order service calls PSP"),
  ("10:05:00", "h-77 reaches 5:00 TTL while PSP is still processing"),
  ("10:05:01", "Fan C claims seat 101 via lazy expiry: " + B("seat 101 now held by C (token 902)")),
  ("10:05:05", "PSP responds 200 Approved for Fan A: " + B("two fans paid or promised seat 101")),
  ("or timeout", "PSP times out at 10 s; naive code marks order failed: " + B("Fan A was charged for nothing"))],
  hedge=("Why it happens", "The seat remained in HELD during an external network call, and a timeout was treated as a decline.")), [
 "C: Look at the trace.", P,
 "C: At four minutes and fifty seconds into a five-minute hold, Fan A clicks pay and the order service calls the external payment provider.", P,
 "C: At five minutes flat, the hold timestamp expires while the provider is still thinking.", P,
 "C: One second later, Fan C clicks seat one-oh-one; our lazy expiry from challenge one sees an expired HELD row and hands seat one-oh-one to Fan C with fencing token nine-oh-two.", P,
 "C: Four seconds after that, the payment provider returns Approved for Fan A.", P,
 "C: Or worse, the call times out at ten seconds, naive code treats the timeout as a decline, and Fan A's card was actually charged.", P,
 f"C: Both cases violate {ps('S2')} because the seat remained in HELD during an external call."])

stage("C4 level 3 · the order service", "Inside the order service: five components", "comp-ord", [
 "C: Let's open the C4 component view of the order service.", P,
 "C: The checkout saga receives POST /orders from the gateway, calls the inventory service to freeze the hold, and writes the order row in PostgreSQL.", P,
 "C: The PSP client makes outbound authorize, capture and void calls to the payment provider, while the webhook receiver accepts signed callbacks.", P,
 "C: And the payment reconciler polls orders stuck in UNKNOWN, handing resolved approvals to the ticket issuer."],
 cap="C4 component view: inside the order service")

zoom("Challenge 2 of 6 · the break", "Calling the PSP without a freeze, treating timeout as fail", "pay-break",
     strip(("case", "Naive answer", "“Let the hold expire at 5:00; if the payment comes back late, refund it, and if the PSP call times out, return an error.”"),
           ("case", "Break", "Lazy expiry gives the seat to Fan C while Fan A's charge is in flight, and an ambiguous timeout silently charges Fan A without issuing a ticket.")), [
 "C: On the order service zoom, two components break.", P,
 "C: The checkout saga,", P,
 "C: and the PSP client.", P,
 "C: The naive answer leaves the seat in HELD while calling the provider and treats a ten-second timeout as a failed payment.", P,
 "C: That lets lazy expiry resell the seat mid-charge, or charges a customer whose timeout actually succeeded at the bank."], q=True, red=True, cap="C4 component zoom: checkout saga and PSP client")

mech_slide(2, 6, "Fenced freeze, auth-then-capture, UNKNOWN reconciler", pid("S2") + " and " + pid("S1"),
           "Freeze seats from HELD to PAYMENT_PENDING (+10 min) checking fencing_token before PSP; authorize first, capture after selling; reconcile timeouts in UNKNOWN.",
           "Expiry taking a seat mid-payment, double charges, and unfulfilled timeouts.",
           "Silent PSP leaves seats frozen up to 10 min before voiding.", [
 "C: Mechanism two has three interlocking parts.", P,
 f"C: Together they protect {ps('S2')} and {ps('S1')}.", P,
 "C: Before calling the provider, freeze the seats to PAYMENT_PENDING for ten minutes checking the fencing token so neither expiry path can touch them; authorize first and capture after selling; and treat timeouts as UNKNOWN reconciled by webhook and status polling.", P,
 "C: That rules out reselling mid-charge, double-charging, or stranding timed-out buyers.", P,
 "C: It costs holding silent-PSP seats up to ten minutes until voided."], part="Mechanism")

stage("Mechanism 2 · at protocol level", "Fenced freeze first; webhook and reconciler race on timeout", "seq-payment", [
 "C: Follow the sequence step by step.", P,
 "C: Fan A submits POST /orders with hold h-seventy-seven and fencing token nine-oh-one.", P,
 "C: Step one: the order service calls inventory to freeze h-seventy-seven where state is HELD, expires_at is in the future, and fencing_token equals nine-oh-one, moving the rows to PAYMENT_PENDING for ten minutes.", P,
 "C: Step two: the order service returns 202 Accepted immediately so no client connection blocks.", P,
 "C: Step three: in the background, it calls the provider to authorize with deterministic idempotency key o-fifty-five.", P,
 "C: If the provider times out at ten seconds, the order moves to UNKNOWN — never failed — and the seats stay frozen.", P,
 "C: Now two paths race: the reconciler queries the provider by key o-fifty-five with exponential backoff,", P,
 "C: and the provider sends a signed charge.authorized webhook.", P,
 "C: Whichever arrives first atomically transitions the order from UNKNOWN to CONFIRMING.", P,
 "C: The ticket issuer marks the seats SOLD checking fencing token nine-oh-one and inserts the ticket rows in one transaction,", P,
 "C: and only then calls capture to take the money."],
 cap="Fenced freeze + asynchronous authorize + idempotent webhook/reconciler resolution")

S(plain("Challenge 2 of 6 · the fenced freeze, in SQL", "Check fencing_token before PSP and confirm once",
  chips("fencing_token check", "idempotent confirm") +
  pseudo("-- 1. Freeze BEFORE calling PSP\nUPDATE event_seat\n   SET state = 'PAYMENT_PENDING', order_id = $1,\n       expires_at = now() + interval '10 min'\n WHERE hold_id = $2 AND fencing_token = $3\n   AND state = 'HELD' AND expires_at > now();\n-- 2. First definite answer wins\nUPDATE orders SET state = 'CONFIRMING'\n WHERE order_id = $1\n   AND state IN ('AUTHORIZING', 'UNKNOWN');", hl=(2, 5, 8, 10))), [
 "C: Look at the two SQL guards.",
 "C: In step one, before calling the provider, we update event_seat to PAYMENT_PENDING only where hold_id matches, fencing_token equals the token minted at claim time, state is HELD, and expires_at is still in the future. If a slow client arrives a millisecond after 5:00 and Fan C already took the seat with token nine-oh-two, zero rows match and we reject the order before touching the fan's card.",
 "C: In step two, when the synchronous response, the webhook and the reconciler race to finish the order, the conditional transition to CONFIRMING ensures exactly one worker proceeds to sell the seats and issue tickets."])

zoom("Challenge 2 of 6 · the fix", "Freeze before the PSP call; reconcile UNKNOWN", "pay-fix",
     strip(("fixb", "Mechanism", "Checkout saga freezes seats to <code>PAYMENT_PENDING</code> checking <code>fencing_token</code>. Reconciler polls <code>UNKNOWN</code> orders at 2 s, 4 s, 8 s… up to 10 min. Ticket issuer transitions <code>CONFIRMING → CONFIRMED</code> once and captures last."),
           ("whyb", "Covers, and does not", "Covers slow providers, lost responses, and duplicate webhooks. Residual case: a webhook arriving after our 10-minute void deadline gets an automatic refund and waitlist priority.")) + rejl(*ST.rej(2)), [
 "C: On the order service zoom, three components carry the fix.", P,
 "C: The checkout saga,", P,
 "C: the payment reconciler,", P,
 "C: and the ticket issuer.", P,
 "C: Freezing before the provider call blocks both expiry paths from touching the seat. The reconciler and webhook resolve ambiguous timeouts idempotently, and the ticket issuer commits the ticket rows before capturing funds.", P,
 "C: And if the provider approves after our ten-minute deadline and our void call failed, we auto-refund immediately, apologize, and grant top waitlist priority.", P,
 "C: Rejected: releasing the hold at the five-minute mark or treating a timeout as a decline. That is what causes double sales and unfulfilled charges."], cap="C4 component zoom: checkout saga, reconciler and ticket issuer fixed")

S(tech(**ST.tech("ord")), ST.say("ord"))

push("What if the payment provider has an outage and stays silent for an entire hour? Are those seats frozen for an hour?")
S(plain("Challenge 2 of 6 · one level deeper", "A ten-minute freeze deadline, an explicit void, and a product trade-off", cards(
  ("grn", "Void before releasing", "At the 10-minute freeze deadline, the reconciler sends an explicit <code>POST /void</code> for <code>psp_key</code> before returning the seat from <code>PAYMENT_PENDING</code> to <code>AVAILABLE</code>."),
  ("amb", "Circuit-break new checkouts", "If > 20 % of PSP calls enter <code>UNKNOWN</code> over 30 s, the admission controller pauses new admissions and extends active holds so fans inside don't hit a broken PSP."),
  ("red", "Explicit product position", "Holding a seat 10 extra minutes slows the final 2 % of sell-through during a PSP brownout; I state that trade-off to the product owner because it beats double-selling."), cols=3)), [
 P, "C: No seat is frozen for an hour. The freeze has a hard ten-minute deadline. When it expires, the reconciler sends an explicit void request to the provider keyed by psp_key so a late authorization cannot settle, and only then releases the seat to AVAILABLE.", P,
 "C: If more than twenty percent of provider calls enter UNKNOWN over thirty seconds, we trip a circuit breaker: pause new waiting-room admissions and extend active holds so shoppers aren't marched into a broken payment wall.", P,
 "C: I state the product position aloud: I would rather hold a seat ten extra minutes during a payment brownout than sell it twice or charge a fan for nothing."])

say_slide([
 "<b>Freeze to PAYMENT_PENDING</b> with the fencing token before calling the PSP",
 "<b>Authorize first, capture last</b>; timeouts become <code>UNKNOWN</code>, never failed",
 "<b>Webhook + reconciler race idempotently</b>; void after the 10-minute deadline"], [
 "[+]", "V: If asked, I'd say: before calling the payment provider, I freeze the seats from HELD to PAYMENT_PENDING using the hold's fencing token, so neither lazy expiry nor the sweeper can touch them.",
 "[+]", "V: I authorize first and capture only after tickets commit, and I treat a provider timeout as UNKNOWN rather than failed.",
 "[+]", "V: A webhook and a backoff reconciler race idempotently by the payment key, and past a ten-minute deadline we void the charge before releasing the seat.",
 "[pause: 1.0]",
 "N: That fix makes the core transactionally sound. Which creates the third question: what happens when a million fans hit that core at ten o'clock?"])

# ───────── Challenge 3 · a million fans at the door at 10:00:00 ─────────
challenge(3, T, "A million fans at the door at 10:00:00",
          "Your claim and payment paths are airtight. Now 10:00:00 arrives and a million users hit your system in sixty seconds. What breaks?",
          ["N: Challenge three is overload and fairness: turning a stampede into a stream and stopping low-latency bots from winning T0."])

S(trace("Challenge 3 of 6 · the trace", "Thirty-three thousand contended writes a second on fifty thousand rows", [
  ("10:00:00.0", "1,000,000 fans arrive: " + B("33,300 hold attempts/s + 100,000 polls/s")),
  ("10:00:00.2", "hot front-row sections take 10,000 NOWAIT 409s/s; connection pool saturates"),
  ("10:00:00.8", "browsers immediately retry every 409: " + B("retry storm triples request rate")),
  ("10:00:02.0", "admitted buyers who already held seats cannot reach POST /orders: " + B("holds expire unpaid"))],
  hedge=("Why autoscaling fails", "Adding API pods only throws more concurrent connections at the same 50,000 PostgreSQL rows.")), [
 "C: Here is the trace when V1 faces opening minute.", P,
 "C: At ten o'clock flat, one million fans send thirty-three thousand hold attempts a second and a hundred thousand status polls a second.", P,
 "C: Even with NOWAIT, tens of thousands of transactions a second hit the same front-row seats and saturate the database connection pool and CPU.", P,
 "C: Every 409 triggers an immediate human or script retry, tripling the arrival rate.", P,
 "C: Worse, fans who did get a hold cannot get a connection to submit their payment, so their holds expire unpaid and goodput collapses to zero.", P,
 "C: Autoscaling the API tier makes this worse, because fifty thousand rows on one event primary are the bottleneck."])

stage("Challenge 3 of 6 · the break", "V1 lets all one million fans reach the database", "v1-break", [
 "C: Look at V1 with the failure points marked.", P,
 "C: The CDN and gateway pass every request straight through,", P,
 "C: overloading the inventory service,", P,
 f"C: and saturating the booking database. {ps('L3')} is broken in the first second."],
 cap="V1 break: without admission control at the edge, 1 M fans contend directly on 50,000 rows")

mech_slide(3, 6, "Virtual waiting room + AIMD dial + 1 s CDN state", pid("L3") + " and " + pid("L2"),
           "Hold crowd in Redis; advance admission pointer at rate R (~2,000/min) tuned by AIMD on hold p99; cache /queue/state 1 s at CDN and mint 10-min JWT passes.",
           "Unbounded DB contention, 100k origin polls/s, and session lookups.",
           "98 % wait in line; needs Redis cluster and honest ETA banner.", [
 "C: Mechanism three converts the stampede into a stream.", P,
 f"C: It protects {ps('L3')} and {ps('L2')}.", P,
 "C: Fans enter a Redis waiting room while an AIMD controller advances the admission pointer at around two thousand a minute based on hold p99; waiting browsers poll a one-second CDN-cached state object, and admitted fans get a ten-minute signed JWT.", P,
 "C: That rules out DB contention, origin poll floods, and session lookups.", P,
 "C: It costs a waiting line for ninety-eight percent of fans, paired with an honest wait estimate."], part="Mechanism")

stage("Challenge 3 of 6 · the fix", "V2 adds the virtual waiting room and admission controller", "v2", [
 "C: That produces V2 on our C4 container view. Every box from V1 stays in its exact place.", P,
 "C: New at the top center: the waiting room and admission controller in Go and Redis. The CDN serves the one-second cached queue state, the waiting room advances the pointer based on hold p99 from the inventory service, and the edge gateway blocks any hold or order call that lacks a valid ten-minute admission JWT."],
 vtag="V2", cap="V2: virtual waiting room and AIMD admission controller at the edge")

S(plain("Challenge 3 of 6 · the pointer and the lottery", "Random lobby score, FIFO after T0, AIMD pointer",
  chips("0 shuffle cost at T0", "1 s CDN poll", "AIMD rate R") +
  pseudo("-- Pre-T0 lobby (fair lottery)\nscore = crypto_rand_u64()\nZADD lobby:{e} NX score user\n-- At T0: rank in lobby, FIFO behind\nif in_lobby: pos = ZRANK(lobby:{e}, user) + 1\nelse:        pos = lobby_n + INCR(next:{e})\n-- 1 s AIMD tick (Lua)\nif hold_p99 > 200ms or unknown > 500: R *= 0.7\nelse: R = min(R + 100, R_max)\nSET admitted_up_to:{e} = min(cur + R/60, last)", hl=(2, 3, 5, 8, 10))), [
 "C: Look at how the waiting room handles both T0 load and fairness in twelve lines.",
 "C: During the thirty-minute pre-sale lobby before T0, joining draws a cryptographic random 64-bit score on the server and runs ZADD with NX on the event's hash-tagged Redis key, so refreshing never improves your score.",
 "C: At T0, we don't shuffle a million elements: the sorted set is already ordered by the random score! Fans in the lobby get their ZRANK plus one, and late arrivals after T0 get lobby_size plus an atomic INCR counter.",
 "C: Then once a second, the event's AIMD leader checks hold p99 and unknown payment counts, adjusts R, and advances admitted_up_to in one Lua step."])

S(tech(**ST.tech("wait")), ST.say("wait"))

push("What stops a bot farm with fifty thousand headless browsers from joining the pre-sale lobby and winning half the lottery slots?")
S(plain("Challenge 3 of 6 · one level deeper", "Make bots expensive in layers, and frame fairness as a product rule", cards(
  ("grn", "Pre-sale lottery kills speed", "Because everyone in the lobby before T0 gets a uniform random score, a 5 ms data-centre bot has zero latency advantage over a fan on cellular."),
  ("amb", "Sybil defense: identity + card cap", "Lobby entry requires an edge WAF challenge and one verified account + phone per entry (<code>ZADD NX</code>); checkout enforces a 4-ticket cap per account and per payment card hash."),
  ("red", "Flagship verified-fan & audit", "For tour flagships, pre-register fans 48 h ahead; post-sale fraud audits cancel bot orders and feed their seats straight to the waitlist."), cols=3)), [
 P, "C: First, the pre-sale lottery completely eliminates the speed advantage of a five-millisecond data-centre bot at T0, and eliminates the 09:59:59 refresh storm.", P,
 "C: That shifts the bot problem from speed to Sybil volume: creating fifty thousand accounts. We defend in layers: an edge WAF challenge before lobby join, one entry per verified phone-backed account enforced by ZADD NX, and a hard four-ticket limit per account AND per payment card fingerprint at checkout.", P,
 "C: For flagship tours, we add 48-hour advance fan registration, and any order flagged post-sale is voided and released to the waitlist. I surface the lobby lottery to the promoter as an explicit product policy."])

say_slide([
 "<b>Convert a stampede into a stream</b>: 10,000 shoppers inside → R = 2,000/min",
 "<b>1 s CDN-cached queue state</b> collapses 100,000 polls/s to ~200/s",
 "<b>Pre-sale lobby lottery</b> (<code>ZADD NX</code>) + FIFO after T0 + per-card caps"], [
 "[+]", "V: If asked, I'd say: a million fans cannot contend on fifty thousand rows, so a virtual waiting room holds the crowd at the edge and admits two thousand fans a minute from Little's law, dialed up or down by an AIMD controller watching hold p99.",
 "[+]", "V: The queue poll returns one shared state object with no user ID, so a one-second CDN cache collapses a hundred thousand polls a second to two hundred origin requests.",
 "[+]", "V: And to defeat low-latency bots, everyone in the pre-sale lobby before T0 enters a server-side random lottery via ZADD NX, with latecomers queued FIFO behind them and ticket caps enforced per verified account and payment card.",
 "[pause: 1.0]",
 "N: Now ten thousand admitted shoppers are inside the shop at once. That creates the fourth question: what happens when all ten thousand refresh the seat map every two seconds?"])

# ───────── Challenge 4 · ten thousand shoppers refreshing the seat map ─────────
challenge(4, T, "Ten thousand shoppers refreshing the seat map",
          "You let ten thousand shoppers into the shop. Every two seconds each browser refreshes the 50,000-seat map. Is a user allowed to see a seat as available and then fail to get it — and how do you keep five thousand map reads a second off your inventory primary?",
          ["N: Challenge four separates the read path from the write path and turns fifty thousand rows into a six-kilobyte bitset."])

S(trace("Challenge 4 of 6 · the trace", "Five thousand 50k-row scans/s starve the claims", [
  ("10:02:00", "10,000 shoppers refresh every 2 s = " + B("5,000 reads/s")),
  ("10:02:01", "each scans 50,000 rows in event_seat: " + B("250 M row reads/s on primary")),
  ("10:02:03", "buffer/pool contend with claims: " + B("hold p99 jumps 40 ms → 650 ms")),
  ("10:02:04", "AIMD sees hold p99 > 300 ms and cuts R: " + B("queue stalls over a picture"))],
  hedge=("The insight", "The map is a hint; the conditional UPDATE is the authority.")), [
 "C: Look at what happens in V2 if map reads hit PostgreSQL.", P,
 "C: Ten thousand admitted shoppers refreshing every two seconds is five thousand map reads a second.", P,
 "C: Scanning fifty thousand seat rows five thousand times a second is two hundred and fifty million row reads a second on the primary.", P,
 "C: Hold p99 climbs from forty milliseconds to six hundred and fifty milliseconds.", P,
 "C: Our AIMD controller sees hold p99 breach the three-hundred-millisecond budget and cuts the admission rate R — slowing down the entire sale because of a picture.", P,
 "C: Yes, a user is allowed to click a seat that turned taken half a second ago, provided the claim fails in milliseconds and hands back an updated map."])

stage("Challenge 4 of 6 · the break", "V2 reads the seat map from the booking primary", "map-break", [
 "C: On V2, the break sits on two boxes.", P,
 "C: The inventory service,", P,
 "C: and the booking database, which is serving both high-volume map reads and contended transactional claims."],
 cap="V2 break: 5,000 map reads/s compete with 50–500 atomic claims/s on the booking primary")

mech_slide(4, 6, "CDN layout + outbox → 1 Hz 6.25 KB bitmap + 304", pid("L2") + " and " + pid("L3"),
           "Cache static layout 1 yr on CDN; relay outbox via Kafka to a builder writing a 50k-bit (6.25 KB) Redis bitmap at 1 Hz keyed by Kafka offset, returning 304 when unchanged.",
           "Map reads hitting Postgres, 31 MB/s JSON payloads, and extra round trips.",
           "Up to 1–2 s map staleness (masked by inline 409 bitmap); outbox + Kafka.", [
 "C: Mechanism four splits the seat map into an immutable geometry and a six-kilobyte live bitset.", P,
 f"C: It protects {ps('L2')} and {ps('L3')}.", P,
 "C: Static venue geometry lives on the CDN for a year; outbox events feed a snapshot builder writing a fifty-thousand-bit bitmap to Redis once a second keyed by Kafka offset, returning HTTP 304 when unchanged.", P,
 "C: That eliminates PostgreSQL map scans and cuts bandwidth to one point five megabytes a second.", P,
 "C: Up to two seconds of staleness is masked by returning the fresh bitmap inline on any 409."], part="Mechanism")

stage("Mechanism 4 · at protocol level", "Outbox to Kafka offset 815, 6.25 KB bitmap at 1 Hz, and HTTP 304", "seq-seatmap", [
 "C: Here is the read pipeline at protocol level.", P,
 "C: When a claim commits seat one-oh-two in PostgreSQL, it writes a SeatsHeld row to the outbox in the same transaction.", P,
 "C: The outbox relay publishes the event to Kafka at partition offset eight-fifteen.", P,
 "C: The seat-map builder flips bit one-oh-two to zero in memory and writes the six-kilobyte bitmap to Redis under version eight-fifteen.", P,
 "C: A shopper browser polling with version eight-twelve sends GET availability.", P,
 "C: It receives 200 OK with header X-Map-Version eight-fifteen and the six-kilobyte body.", P,
 "C: Two seconds later, the browser polls with v equals eight-fifteen,", P,
 "C: and gets an instant 304 Not Modified with zero body bytes."],
 cap="Transactional outbox → Kafka → 1 Hz 6.25 KB bitmap in Redis, keyed by monotonic Kafka offset")

stage("Challenge 4 of 6 · the fix", "V3 adds the seat event log and the seat-map cache", "v3", [
 "C: That gives us V3 on the master C4 container view.", P,
 "C: New on the middle right: the seat event log in Kafka, fed by the inventory service's outbox relay.", P,
 "C: New above it: the seat-map cache in Go and Redis, consuming seat events and serving versioned six-kilobyte bitmaps through the CDN.", P,
 "C: And on the far right, downstream email and waitlist consumers reading the exact same event log without ever touching PostgreSQL."],
 vtag="V3", cap="V3: outbox + Kafka seat event log + versioned 6.25 KB bitmap cache")

S(tech(**ST.tech("bus")), ST.say("bus"))
S(tech(**ST.tech("map")), ST.say("map"))

push("What if the Kafka stream stalls for sixty seconds during a broker election? Do you oversell, and what happens when the snapshot builder restarts with empty memory?")
S(plain("Challenge 4 of 6 · one level deeper", "Staleness never causes oversell, and the Kafka offset never goes backwards", cards(
  ("grn", "Staleness != oversell", "If the stream lags 60 s, the map looks too green, so more clicks get a fast <code>409 Conflict</code> — and each 409 carries the inventory service's fresher bitmap."),
  ("amb", "Monotonic version = Kafka offset", "The map version is the Kafka partition offset, not an in-memory counter. After a restart, versions never go backwards and browsers never cache-poison."),
  ("red", "Cold-start rebuild in < 50 ms", "On cold start, the builder runs one index scan of <code>event_seat</code> (50,000 rows ≈ 15 ms) on the read replica and resumes from the Kafka offset."), cols=3)), [
 P, "C: If the stream stalls for sixty seconds, correctness is untouched: the PostgreSQL conditional update still decides every claim, and any click on a stale seat gets a 409 carrying a fresher bitmap.", P,
 "C: Because we use the Kafka partition offset as the map version rather than an in-memory counter, a restarted builder never emits a lower version number that would confuse browser caches.", P,
 "C: And on a cold restart, reading fifty thousand rows once from the PostgreSQL standby takes about fifteen milliseconds, after which the builder resumes from the committed Kafka offset."])

say_slide([
 "<b>The map is a hint; the claim is the authority</b> — a stale click gets a fast 409 + fresh bitmap",
 "<b>Immutable layout on CDN</b> + <b>6.25 KB bitmap</b> (1 bit/seat) built at 1 Hz from the outbox",
 "<b>Kafka offset is the map version</b>; unchanged polls return <code>304 Not Modified</code>"], [
 "[+]", "V: If asked, I'd say: yes, a fan may click a seat that was taken a second ago, because the map is a visual hint and the conditional database update is the authority.",
 "[+]", "V: We keep the static venue layout on the CDN for a year and represent availability as one bit per seat — six point two five kilobytes for a fifty-thousand-seat stadium — rebuilt once a second from the transactional outbox via Kafka.",
 "[+]", "V: Using the Kafka offset as the version lets unchanged browsers get a 304 Not Modified, and a stale click fails in milliseconds with the current bitmap attached to the 409.",
 "[pause: 1.0]",
 "N: Which sets up the fifth question: what if the promoter changes the inventory in the middle of the live sale?"])

# ───────── Challenge 5 · promoter releases 5,000 more seats mid-sale + waitlist ─────────
challenge(5, T, "Release 5,000 more seats mid-sale — and a waitlist",
          "Forty-five thousand seats are sold, the sold-out banner is up, and the promoter wants to release five thousand more seats right now, mid-sale — plus a waitlist for when those sell out. What breaks, and what changes?",
          ["N: Challenge five tests whether the architecture has clean extension seams or requires stopping the sale."])

S(trace("Challenge 5 of 6 · the trace", "New seats missing on cached layouts and blocked by sold_out", [
  ("10:14:00", "45k sold, 5k held; controller sets sold_out = true to 970k fans"),
  ("10:14:30", "promoter adds 5,000 seats (IDs 50,000..54,999)"),
  ("10:14:31", "browsers cached /layout 1 yr: " + B("new seats lack coordinates")),
  ("10:14:32", "bitmap fixed at 50k bits & sold_out latched: " + B("nobody can buy them"))],
  hedge=("Rule", "Claim SQL and checkout saga must not be touched or restarted mid-sale.")), [
 "C: Here is the trace if we didn't design for live inventory changes.", P,
 "C: Fourteen minutes in, all fifty thousand seats are sold or held, and the queue state shows sold_out equals true to nine hundred and seventy thousand fans.", P,
 "C: Now the promoter clears stage sightlines and releases five thousand more seats, IDs fifty thousand to fifty-four thousand nine hundred and ninety-nine.", P,
 "C: If the venue layout URL was unversioned and cached for a year, browsers cannot draw the new seats.", P,
 "C: And if the admission pointer halted permanently on sold_out, no fans are admitted to buy them.", P,
 "C: The goal is to absorb both the seat release and a sold-out waitlist without restarting the sale or touching the claim SQL."])

zoom("Challenge 5 of 6 · the break", "An unversioned layout key and a one-way sold-out latch", "mid-break",
     strip(("case", "Naive answer", "“Pause the sale, purge the CDN, alter the schema, and restart the waiting room.”"),
           ("case", "Break", "Stopping a live stadium sale strand-locks 10,000 active carts and loses the waiting room order.")), [
 "C: Inside the inventory service, the layout and release component is in focus.", P,
 "C: It is marked breaks.", P,
 "C: The naive answer pauses the sale, purges the CDN, and restarts the queue.", P,
 "C: Doing that mid-sale stranded ten thousand active carts and wipes out the waiting line."], q=True, red=True, cap="C4 component zoom: layout & release handler")

mech_slide(5, 6, "Versioned layout URL + resumable sold_out + log waitlist", pid("L1") + " and " + pid("L2"),
           "Insert 5,000 seats as AVAILABLE, upload layout/v8, set layout_v=8 and sold_out=false in /queue/state so AIMD resumes; waitlist consumes SeatsReleased for targeted holds.",
           "CDN layout purges, restarting the queue, or rewriting claim SQL.",
           "Nullable target_user_id on hold/seat; two-stage sold-out banner.", [
 "C: Mechanism five uses three seams already in the design.", P,
 f"C: It protects {ps('L1')} and {ps('L2')}.", P,
 "C: Insert the five thousand new seats as AVAILABLE, upload layout v8, bump layout_v in the one-second queue state, and clear sold_out so the AIMD pointer resumes; run the waitlist as a Kafka consumer of SeatsReleased placing targeted holds.", P,
 "C: That avoids pausing the sale, purging CDN layouts, or touching claim SQL.", P,
 "C: It costs one nullable target_user_id column and a two-stage sold-out banner."], part="Mechanism")

zoom("Challenge 5 of 6 · the fix", "Bump layout_v, resume pointer, drive waitlist from log", "mid-fix",
     strip(("fixb", "Mechanism", "Inserts 5,000 rows, emits <code>InventoryAdded</code>, bumps <code>layout_v=8</code>, grows bitmap to 55k bits, clears <code>sold_out</code>. Waitlist consumes <code>SeatsReleased</code>."),
           ("whyb", "Covers, and does not", "Covers mid-sale drops and post-sellout waitlists with 0 downtime. Tour isolation comes next.")) + rejl(*ST.rej(5)), [
 "C: On the inventory component zoom, two components carry the fix.", P,
 "C: Layout and release,", P,
 "C: and the outbox relay.", P,
 "C: Inserting the five thousand rows and emitting InventoryAdded expands the bitmap from fifty thousand bits to fifty-five thousand bits, bumps layout_v to eight, and clears sold_out so the waiting room pointer resumes smoothly. When the event later sells out and an unknown payment voids, the waitlist consumer on Kafka receives SeatsReleased and places a ten-minute targeted hold for the next fan.", P,
 "C: That absorbs mid-sale releases and waitlists with zero downtime. It does not by itself isolate a twenty-date stadium tour going on sale simultaneously.", P,
 "C: Rejected: stopping the sale or rewriting the claim path to add seats or a waitlist."], cap="C4 component zoom: layout & release and outbox relay fixed")

push("Now the artist announces a twenty-date stadium tour — ten times the traffic, and two flagship dates land on the same Redis node and share one payment-provider rate limit. Then what?")
S(plain("Challenge 5 of 6 · one level deeper", "Every key is event-scoped, on-sales are on the calendar, and PSP quota is budgeted", cards(
  ("grn", "Dedicated cells from the calendar", "Every Redis key (<code>{event_id}</code>), DB partition and Kafka partition is scoped by event. Flagship dates are pinned to dedicated Redis and PostgreSQL cells 24 h ahead."),
  ("amb", "Staggered T0 + per-event PSP budget", "Stagger tour cities by 30–60 min across time zones; the AIMD controller caps each event's admission rate R to its share of the PSP's 300 auth/s contract ( plus a secondary PSP)."),
  ("red", "One active queue per tour account", "To stop 1 M fans joining all 20 queues (20 M slots), enforce one active queue or a 4-ticket tour cap per verified account, decided with the promoter."), cols=3)), [
 P, "C: Because every Redis hash tag, PostgreSQL partition, Kafka key and CDN path is already scoped by event_id, events share zero lock state by construction. And because stadium on-sales are scheduled on a calendar weeks in advance, we pre-place flagship dates onto dedicated Redis nodes and database cells the day before.", P,
 "C: The two things events do share are the payment provider's rate limit and the fans themselves. We stagger tour start times by thirty minutes and give each event's AIMD controller a ceiling from our provider quota, with a secondary provider behind the PSP client.", P,
 "C: And to stop every fan opening twenty tabs for all twenty dates, we enforce a tour-wide active-queue or ticket limit per verified account."])

say_slide([
 "<b>Immutable versioned layout URL</b> in <code>/queue/state</code> — no CDN purge needed",
 "<b>Two-stage sold_out flag</b>: adding rows clears <code>sold_out</code> and resumes the pointer",
 "<b>Waitlist is a Kafka consumer</b> of <code>SeatsReleased</code>; tours isolate into per-event cells"], [
 "[+]", "V: If asked, I'd say: releasing five thousand seats mid-sale is one transactional insert that bumps the layout version in the one-second queue state and clears the sold-out flag, so browsers fetch the new layout URL and the admission pointer resumes.",
 "[+]", "V: A waitlist is just a new consumer group on the seat event log that turns a released seat into a targeted hold for the next waitlisted fan, without touching the claim engine.",
 "[+]", "V: And for a twenty-date tour, because every key is already partitioned by event ID and on-sales are on the calendar, we pin flagship dates to dedicated cells ahead of time and budget the payment provider rate across shows.",
 "[pause: 1.0]",
 "N: Five challenges down. Which leaves the final, mandatory question: how would you know it is broken when every server dashboard is green?"])

# ───────── Challenge 6 · observability: green dashboards, frozen line ─────────
challenge(6, T, "Green dashboards, frozen line",
          "All your server dashboards are green — CPU is 20 %, HTTP 5xx is zero — yet the queue has stopped moving and fans on social media say nobody can buy a ticket. What happened, and how would you know before they tell you?",
          ["N: Challenge six is observability. In a contention and state-machine system, the worst failures are silent stalls where every machine looks idle."])

S(trace("Challenge 6 of 6 · the trace", "A slow PSP freezes seats and halts admissions with zero 500s", [
  ("10:06:00", "PSP slows 2 s → 14 s; 10 s timeout fires on 80 % of orders"),
  ("10:07:00", "1,900 orders enter UNKNOWN → " + B("3,800 seats frozen in PAYMENT_PENDING")),
  ("10:08:30", "10k shoppers stuck inside; AIMD sees unknown spike → " + B("dials R to 0")),
  ("10:10:00", "CPU 18 %, HTTP 5xx = 0 %: " + B("dashboards green while sale is dead"))],
  hedge=("Why infra metrics miss it", "When AIMD dials R to zero, load drops and servers look idle.")), [
 "C: Trace how a stadium sale dies with green server dashboards.", P,
 "C: Six minutes in, the payment provider slows to fourteen seconds, timing out eighty percent of orders.", P,
 "C: Nineteen hundred orders enter UNKNOWN, freezing thirty-eight hundred seats in PAYMENT_PENDING.", P,
 "C: Active shoppers hit ten thousand, so AIMD dials admission rate R down to zero.", P,
 "C: CPU drops to eighteen percent and HTTP 500s sit at zero!", P,
 "C: When admission control dials R to zero, servers look healthier than ever while the sale is dead."])

stage("Challenge 6 of 6 · the C4 delta", "V4 adds the sale prober and invariant checker", "v4", [
 "C: That produces V4, our final C4 container view.", P,
 "C: New at the bottom left: the sale prober. Every ten seconds it runs a synthetic fan through the CDN — join, admit, hold a dedicated canary seat, and release — while querying PostgreSQL directly to verify our conservation and staleness invariants."],
 vtag="V4", cap="V4: the sale prober runs a synthetic fan and checks state-machine invariants every 10 s")

S(plain("Challenge 6 of 6 · the fix, one level down", "Watch the promises and the state-machine conservation law, not CPU", cards(
  ("grn", "Conservation invariant", "Every 10 s: <code>COUNT(ticket) == COUNT(event_seat WHERE state='SOLD') == SUM(confirmed_order_seats)</code>. Any mismatch > 0 pages P1 and pauses admission."),
  ("grn", "State-age SLIs", "Page on: oldest expired <code>HELD</code> row > 30 s; seats in <code>PAYMENT_PENDING</code> > 1,000 or age > 10 m; admission rate <code>R &lt; 200/min</code> while <code>AVAILABLE &gt; 0</code>; map lag > 2 s."),
  ("grn", "Synthetic fan prober", "Every 10 s per live event: join → admit → hold canary seat <code>-1</code> → release via the CDN. Measures end-to-end purchase capability."), cols=3) +
   rejl(*ST.rej(6))), [
 "C: One level down, we measure three things tied directly to our properties.", P,
 f"C: First, the conservation invariant for {ps('S1')} and {ps('S2')}: every ten seconds, the number of issued ticket rows must equal the number of seats in state SOLD and the sum of seats on CONFIRMED orders. Any non-zero delta pages immediately.", P,
 f"C: Second, state-age SLIs for {ps('L1')}, {ps('L2')} and {ps('L3')}: the age of the oldest expired HELD row above thirty seconds, the count and age of seats frozen in PAYMENT_PENDING, the map version lag, and an alert whenever admission rate R drops below two hundred a minute while available seats remain.", P,
 "C: Third, the synthetic fan prober claiming and releasing reserved canary seat minus-one through the CDN every ten seconds.", P,
 "C: Rejected: alerting only on server CPU, latency and HTTP 5xx. A stalled admission pointer makes servers idle while no fan can buy a ticket."])

S(plain("Challenge 6 of 6 · reading the signals", "Symptom pairs: two metrics name the broken box at once", table(["Symptom", "Paired with", "Root cause and immediate action"], [
  ["Admission rate <code>R</code> drops to 0", "Hold p99 flat, <code>PAYMENT_PENDING</code> count high", "<b>Payment provider brownout</b>: fail over to secondary PSP, extend active holds"],
  ["Hold p99 > 300 ms", "<code>409 Conflict</code> ratio spiking (> 60 %)", "<b>Hot-section lock contention</b>: highlight remaining sections on the map"],
  ["Oldest expired <code>HELD</code> > 30 s", "Hold p99 normal, sales continuing", "<b>Sweeper lagging or dead</b>: lazy expiry still protects claims; scale sweeper workers"],
  ["Map version lag > 5 s", "Outbox table row count growing", "<b>Outbox relay or Kafka stall</b>: claims still safe (409 carries bitmap); restart relay"],
  ["<code>COUNT(ticket) != COUNT(SOLD)</code>", "any state", "<b>Invariant breach</b> (" + pid("S1") + "): trip kill switch to pause admission, page on-call"]], "bt xs mx")), [
 "C: In an incident, we read symptoms in pairs.", P,
 "C: Admission rate R dropping to zero while hold p99 is flat and PAYMENT_PENDING seats spike: that is our trace — a payment provider brownout. Fail over to the secondary provider and extend active holds.", P,
 "C: Hold p99 above three hundred milliseconds paired with a spike in 409 Conflicts: hot-section contention on the last front-row seats.", P,
 "C: Oldest expired HELD row over thirty seconds while sales continue normally: the sweeper is lagging; lazy expiry is keeping claims working, so scale or restart the sweeper.", P,
 "C: Map version lag over five seconds paired with a growing outbox table: the Kafka relay stalled.", P,
 "C: And tickets issued not equal to seats SOLD: a hard invariant breach — pause admissions immediately and page."])

push("Your synthetic fan passes every ten seconds on its dedicated canary seat, while real fans still can't complete checkout. How do you catch that — and how do you rehearse before the biggest stadium sale of the year?")
S(plain("Challenge 6 of 6 · one level deeper", "Real-fan checkout conversion SLI, a 2× game-day load test, and a graceful kill switch", cards(
  ("grn", "Real-traffic conversion SLI", "The primary business SLI is <code>confirmed_orders / admitted_shoppers</code> over a rolling 2-minute window. If admissions continue but conversion drops below 30 %, page immediately."),
  ("amb", "Pre-event 2× load test & game day", "48 h before every flagship sale: run 2 M simulated fans against the pre-warmed cell with a chaos PSP that injects 15 s timeouts, and verify sweeper and reconciler recovery."),
  ("red", "Degradation ladder & pause switch", "One operator switch pauses <code>admitted_up_to</code>, freezes active hold timers so shoppers inside don't lose carts, and posts a live timestamped banner on the CDN waiting page."), cols=3)), [
 P, "C: A canary seat has no contention and uses a test payment token, so it can pass while real cards fail. We pair the canary with the real-traffic checkout funnel SLI: confirmed orders divided by admitted shoppers over a rolling two-minute window.", P,
 "C: Forty-eight hours before any flagship on-sale, we run a two-times load test — two million simulated fans against the dedicated cell — and run a game day where we inject fifteen-second provider timeouts and kill the sweeper to verify every alert and runbook.", P,
 "C: And on the day, operators have a one-click pause switch that freezes the admission pointer, extends active hold timers so nobody inside loses their seats, and updates the one-second CDN banner."])

say_slide([
 "<b>Measure the promises</b>: conservation (<code>tickets == SOLD</code>), oldest expired hold, frozen <code>PAYMENT_PENDING</code> seats",
 "<b>Synthetic fan every 10 s</b> + rolling <b>admitted-to-confirmed conversion SLI</b>",
 "<b>48 h pre-event 2× load test</b> with a slow-PSP game day and a pause-and-extend switch"], [
 "[+]", "V: If asked, I'd say: server CPU and HTTP 500s stay green when the admission controller throttles a broken sale, so I alert on the state machine itself: conservation between tickets and sold seats, the age of the oldest expired hold, and the count of seats frozen in PAYMENT_PENDING.",
 "[+]", "V: I pair a ten-second synthetic fan probe with the real-traffic conversion ratio from admitted shopper to confirmed order.",
 "[+]", "V: And before every flagship on-sale we run a two-times load test with injected payment timeouts, backed by an operator switch that pauses admission and extends active holds without losing a single cart.",
 "[pause: 1.0]"])
