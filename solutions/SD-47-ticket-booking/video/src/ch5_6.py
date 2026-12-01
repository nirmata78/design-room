from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])

# ───────────────────────── 5 · when you don't need all this ─────────────────────────
chapter(5, "When you don't need all this", 4, "The simpler one-service design, and the contention number where it stops working", [
 "C: Chapter five: when you don't need all this. Most venues are not fifty-thousand-seat stadiums with a million people at the door, and naming the simpler design and its exact crossover point is a Staff signal."])

zoom("Alternate path", "One Go service, one PostgreSQL primary, 1 s map cache", "alt",
     strip(("fixb", "How it works", "One booking monolith behind the CDN serves the seat map from a 1 s in-memory query cache and runs the exact same sorted <code>FOR UPDATE NOWAIT</code> claim, <code>SKIP LOCKED</code> sweeper, and fenced freeze on one PostgreSQL primary."),
           ("case", "What it gives up", "No virtual waiting room or Redis lobby lottery, no Kafka outbox or bitmap builder, and no multi-cell isolation — all arrivals reach the service directly.")), [
 "C: Here is the alternate architecture for an everyday theatre, comedy club or conference sale: no virtual waiting room, no Redis cluster, no Kafka log, and no separate bitmap builder.", P,
 "C: Just one stateless booking monolith, marked alternate, between the CDN and one PostgreSQL primary.", P,
 "C: It keeps the transactional heart we built in challenges one and two — the sorted FOR UPDATE NOWAIT conditional claim, lazy plus SKIP LOCKED expiry, and the fenced freeze before calling the payment provider — while serving the seat map from a one-second in-memory cache of a simple SELECT.", P,
 "C: What it gives up is edge load-shedding: every arriving buyer hits the service directly, and there is no pre-sale lobby lottery."], cap="The alternate: one Go monolith + one PostgreSQL primary, keeping the atomic claim and fenced freeze")

key("Alternate · the crossover", [
 "<b>One PostgreSQL primary</b> handles ~500 contended hold writes/s and 1 query/s for a 2,000-seat map",
 "<b>Below ~5,000 concurrent fans</b> at T0 (~100 hold attempts/s), ship the one-service design",
 "<b>Our stadium peak is 1,000,000 fans</b> (33,300 writes/s, 100,000 polls/s): <b>200× past the line</b>"], [
 "[+]",
 "C: Where is the crossover number from chapter two? One PostgreSQL primary easily executes five hundred short NOWAIT claim transactions a second, and caching a two-thousand-seat table in process memory for one second costs one database query a second.",
 "[+]",
 "V: Below about five thousand concurrent fans at opening — roughly a hundred hold attempts a second — I would ship the one-service PostgreSQL design and skip the waiting room, Redis and Kafka entirely.", "[+]",
 "V: Our stadium on-sale brings a million fans and thirty-three thousand contended writes a second — two hundred times past that threshold — which is why the waiting room and versioned bitmap exist.", "[pause: 0.8]"], heading="When the simpler design wins")

# ───────────────────────── 6 · recap ─────────────────────────
chapter(6, "Recap", 5, "The final C4 views with mechanism badges, the stack against its rivals, mistakes and follow-ups", [
 "C: Chapter six: the recap. We review the final container view and both component views with their mechanisms badged, compare every technology choice against the rival it beat, list the common mistakes, and answer five follow-ups."])

stage("Recap · the final container view", "V4 with every mechanism placed on the box that carries it", "recap", [
 "C: Here is V4, the final container view, on the exact same layout as V1. Let's place each mechanism badge.", P,
 "C: At the CDN and edge gateway: one-second collapsed queue-state caching and local Ed25519 JWT verification.", P,
 "C: In the waiting room: the pre-sale ZADD NX lobby lottery and the AIMD admission rate dial.", P,
 "C: In the inventory service: sorted FOR UPDATE NOWAIT claims with lazy expiry and the SKIP LOCKED sweeper.", P,
 "C: In the booking database: fenced seat rows, synchronous replication, and the unique ticket constraint.", P,
 "C: In the order service: the fenced ten-minute freeze before calling the payment provider and the UNKNOWN reconciler.", P,
 "C: On the seat event log: the transactional outbox relay partitioned by event.", P,
 "C: In the seat-map cache: the six-point-two-five-kilobyte versioned bitmap with HTTP 304.", P,
 "C: And in the sale prober: the ten-second synthetic fan and the ticket-to-seat conservation check."], vtag="V4", cap="The final C4 container view (V4) with every mechanism badged")

stage("Recap · inside the inventory service", "Where every seat is claimed, swept and relayed", "recap-inv", [
 "C: One level down, inside the inventory service.", P,
 "C: The claim engine runs the sorted NOWAIT lock and conditional update with lazy expiry.", P,
 "C: The hold sweeper frees abandoned holds every five seconds in batches of five hundred with SKIP LOCKED.", P,
 "C: The freeze and sell gate checks the hold's fencing token before moving seats to PAYMENT_PENDING or SOLD.", P,
 "C: The layout and release handler inserts mid-sale seats, bumps the layout version, and clears sold_out.", P,
 "C: And the outbox relay tails committed seat changes into Kafka in commit order."],
 cap="C4 component recap: inside the inventory service")

stage("Recap · inside the order service", "Where every hold is frozen, reconciled and ticketed", "recap-ord", [
 "C: And inside the order service.", P,
 "C: The checkout saga freezes the seats before returning 202 Accepted.", P,
 "C: The PSP client authorizes first and captures only after tickets commit.", P,
 "C: The webhook receiver verifies HMAC signatures and deduplicates provider callbacks.", P,
 "C: The payment reconciler polls UNKNOWN orders with backoff and voids past the ten-minute freeze deadline.", P,
 "C: And the ticket issuer executes the idempotent CONFIRMING transition and writes the unique ticket rows."],
 cap="C4 component recap: inside the order service")

S(plain("Recap · the trade-offs", "The stack, against the rivals each container beat", table(["Container", "Choice", "Rejected", "The deciding reason"], ST.summary(), "bt xs mx")), ST.summary_say() + [
 "N: Notice that every technology choice is defended by the failure mode of its rival: Redis TTLs lose the transactional tie to the order row, and per-shopper SQL scans starve the claim locks."])

S(plain("Recap · the mistakes", "Six traps that sink candidates in this round", table(["Mistake", "Instead"], [
  ["Check seat availability in code, then INSERT a booking", "One conditional <code>UPDATE … WHERE state='AVAILABLE' OR expired</code>"],
  ["Hold a database row lock across a 3-minute human checkout", "Persist <code>HELD</code> state with <code>expires_at</code> and a fencing token"],
  ["Rely only on a periodic cron job to expire abandoned holds", "Lazy expiry inside the claim predicate + a 5 s <code>SKIP LOCKED</code> sweeper"],
  ["Release an expired hold while a payment call is in flight, or treat timeout as decline", "Fenced freeze to <code>PAYMENT_PENDING</code> before calling PSP; reconcile <code>UNKNOWN</code>"],
  ["Let 1,000,000 browsers query PostgreSQL or poll per-user queue endpoints", "Waiting room with 1 s CDN-cached queue state and a 6.25 KB versioned bitmap"],
  ["Strict first-come at T0, rewarding 5 ms data-centre bots", "Pre-sale lobby lottery (<code>ZADD NX</code> random score), FIFO after T0, per-card limits"]], "bt xs mx")), [
 "N: The six mistakes that cost most in this round.", P,
 "N: Checking seat availability in application code before inserting a booking. Instead, make the check and the change one conditional UPDATE.", P,
 "N: Holding a database transaction or row lock open across a three-minute human checkout. Instead, store HELD as data with a timestamp and a fencing token.", P,
 "N: Relying only on a cron job to expire holds. Instead, evaluate lazy expiry inside the claim predicate and run a SKIP LOCKED sweeper for the map.", P,
 "N: Releasing a hold while payment is in flight or treating a timeout as a decline. Instead, freeze to PAYMENT_PENDING with the fencing token and reconcile UNKNOWN.", P,
 "N: Letting a million browsers query PostgreSQL for the seat map or poll per-user queue state. Instead, serve a one-second CDN-cached queue state and a six-kilobyte versioned bitmap.", P,
 "N: And strict first-come at T0. Instead, run a pre-sale lobby lottery and enforce ticket caps per verified account and payment card."])

followups([
  ("Best-available 4 adjacent seats", "allocator hands disjoint section pairs to the same conditional claim"),
  ("Dynamic pricing or mid-sale drops", "hold records locked_price_cents at claim so active carts never change"),
  ("Fan-to-fan resale after sell-out", "atomic swap revokes seller barcode and issues new ticket_id after escrow"),
  ("Multi-region global tours", "home each event to venue's region (single writer); CDN & poll are global"),
  ("EM layer: phased delivery & teams", "V1+sweeper+freeze → 6 KB bitmap → waiting room; 3 clear team seams")], [
 "C: Five follow-up questions an interviewer often asks next.", P,
 "C: If the fan asks for four adjacent best-available seats instead of picking from the map, a server-side allocator assigns disjoint seat pairs from an in-memory section bitmap and commits via the exact same conditional claim, eliminating collisions.", P,
 "C: For dynamic pricing, the hold row captures locked_price_cents at claim time so a mid-sale price update never changes an active cart.", P,
 "C: For a fan-to-fan resale marketplace, settlement is one atomic swap that revokes the seller's ticket barcode and issues a fresh ticket row after payment capture.", P,
 "C: For multi-region deployments, every event is homed to a single regional primary near the venue while the CDN edge is global — never multi-master writes on seat rows.", P,
 "C: And at the manager layer, ship the transactional core and fenced freeze first, the bitmap read pipeline second, and either buy a commercial waiting room for season one or build it as team three."])

key("The close", [
 "<b>Convert a stampede into a stream</b> at the edge: 1 M arrivals → ~33 admissions/s",
 "<b>One place and one atomic way</b> to change a seat: sorted <code>NOWAIT</code>, lazy + sweeper expiry",
 "<b>Freeze before calling payment</b>; treat silence as <code>UNKNOWN</code> and probe conservation"], [
 "V: This is not a booking system, it is a rejection system.", P,
 "V: Fifty thousand seats cannot be shared with a million people, so the design converts a stampede into a stream at the edge,", P,
 "V: gives every seat one authoritative row and one atomic conditional way to change it, with lazy and sweeper expiry,", P,
 "V: and freezes holds with a fencing token before calling payment, treating silence as unknown and verifying conservation every ten seconds.", "[pause: 1.0]",
 "C: Thanks for watching. The written reference design, generated from this same script, is linked below."], heading="Ticket booking under contention: convert a stampede into a stream")
