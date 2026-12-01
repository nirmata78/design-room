from dsl import *
P = "[+]"

title_slide("SD-47 · Staff reference solution", "Ticket &amp; seat booking:<br>fifty thousand seats, a million fans",
  ["50,000 seats", "1,000,000 fans in 60 s", "3-min checkout hold", "zero oversell"], "A system design round, driven by an interviewer's challenges · L6 / L7", [
 "N: S-D forty-seven. Design ticket and seat booking under extreme contention, at Staff level.", "[pause: 1.2]"])

# ───────────────────────── 1 · prompt, clarifying questions, C4 context ─────────────────────────
chapter(1, "Prompt, questions and context", 0, "Convert a stampede into a stream; change each seat atomically", [
 "C: A seat looks like a row with a boolean: available or sold. Anyone can write that in an afternoon. This question is not testing the boolean. It is testing what happens around it: a million people reaching fifty thousand rows in the same minute, a human who needs three minutes to type a card number, and a payment provider that sometimes goes silent."])

qs("Interviewer · the prompt", "“Design ticket booking for a stadium: fifty thousand seats, and a million people trying to buy them the moment sales open.”", [
 "I: Design ticket booking for a stadium: fifty thousand seats, and a million people trying to buy them the moment sales open.", "[pause: 1.5]"])

S(dia("Why it is harder than it looks", "Ninety-eight percent of fans leave without a ticket", "hook",
      chip=chips("1,000,000 at the door", "10,000 in the shop", "20,000 orders (2 %)"), cap="One stadium on-sale: 20:1 contention turns booking into load-shedding"), [
 "C: Here is the hook, as one picture: one stadium sale from the front door to the database.",
 "C: Fifty thousand seats at two and a half seats per purchase is twenty thousand winning orders. Out of a million fans arriving in the opening minute, only two percent can win. Ninety-eight percent will leave empty-handed whatever we build.",
 "C: So this is mostly a system for saying no, early, cheaply and fairly, so the ten thousand fans inside the shop can pick a seat and pay against a calm database."])

S(plain("Before the design", "What this question grades", table(["Axis", "Weak signal", "Strong signal"], [
  ["<b>Requirements</b>", "Starts drawing; never asks what fair means", "Asks about oversell, specific seats, checkout time, fairness, payment, map freshness"],
  ["<b>Correctness</b>", "Check availability, then insert a booking", "One conditional claim, a held state, dual-path expiry, fenced freeze before payment"],
  ["<b>Trade-offs</b>", "Names Redis or a distributed lock", "Compares six reservation options; lottery vs FIFO; staleness vs database load"],
  ["<b>Depth</b>", "Puts a queue in front and stops", "Admission rate from Little's law, AIMD dial, CDN-collapsed polling, fencing tokens"],
  ["<b>Operations</b>", "Watches CPU and HTTP 500s", "Oldest expired hold, seats frozen by unknown payments, conservation, synthetic fan"]], "bt xs sig") +
  grade("Two ways to fail run through the round: a seat sold twice, and a seat stuck so nobody can buy it.")), [
 "N: What this question grades.", P,
 "N: Requirements: asking whether fans pick specific seats, how long checkout takes, what fair means, and how the payment provider fails.", P,
 "N: Correctness: one conditional update instead of read-then-write, a third state for holds, expiry that never relies on a cron job alone, and a fenced freeze before calling payment.", P,
 "N: Trade-offs: defending database row semantics against distributed locks, and a pre-sale lottery against a bot-friendly footrace.", P,
 "N: Depth: sizing the admission rate from Little's law, collapsing a hundred thousand queue polls a second at the CDN, and reconciling ambiguous payment timeouts.", P,
 "N: Operations: watching seats frozen in limbo and the age of expired holds, not just server CPU.", P,
 "C: And the two failure modes I will keep in view all round: a seat sold twice, and a seat stuck in limbo so nobody can buy it."])

S(plain("Requirements · the scale line", "Three numbers every estimate starts from", '<div class="tiles" style="--n:3">'
  '<div class="tile blue"><b>50 k · 40 M</b><span>events · orders a month (100 M seats sold)</span></div>'
  '<div class="tile"><b>7 years</b><span>orders and tickets kept for audit (~420 GB/year)</span></div>'
  '<div class="tile red"><b>50 k · 1 M</b><span>seats in one stadium · fans arriving in 60 s at T0</span></div></div>' +
  line("Size storage for the monthly events; size the edge and contention path for the one-minute stadium spike.", "a")), [
 "C: I write down the scale line first.", P,
 "C: Across the platform, fifty thousand events a month selling a hundred million seats, which at two and a half seats an order is forty million orders a month.", P,
 "C: Retention for orders, payment attempts and tickets is seven years for financial audit and disputes, while temporary seat holds expire after five minutes.", P,
 "C: And the peak that shapes the architecture: one flagship stadium on-sale with fifty thousand individually numbered seats and one million fans arriving within sixty seconds of T0.", P,
 "C: So we size storage for the years, and we size the edge, the queue and the locking path for that sixty-second stampede."])

def clar(n, q, a, ask, ans, so):
    S(f'<div class="who">Clarifying question {n} of 6</div><div class="qq">{q}</div><div class="ans">{a}</div>',
      ["C: " + ask, P, "I: " + ans, "C: " + so], cls="qs")

clar(1, "Can we ever oversell?", "Never. Two people must never hold confirmed tickets for the same seat.",
     "First, can we ever oversell a seat and resolve it later with customer support?", "Never. Two people must never hold confirmed tickets for the same seat.",
     "Zero oversell is a hard invariant, not a target rate. Every seat needs one authoritative row and an atomic transition.")
clar(2, "Specific seats, or best available?", "Users pick specific seats from an interactive venue map.",
     "Do fans pick specific seats from a map, or ask for best available in a section?", "Users pick specific seats from an interactive venue map.",
     "That means inventory is fifty thousand distinct rows, not a counter we decrement, and two fans can click seat one-oh-two in the same millisecond.")
clar(3, "How long does checkout take?", "Users need about three minutes to enter payment details.",
     "Once a fan clicks their seats, how long do they have to complete payment?", "Users need about three minutes to enter payment details.",
     "A human typing a credit card cannot hold an open database transaction or row lock for minutes. The hold must be persisted state with an expiry timestamp.")
clar(4, "What does fair mean, and who decided?", "First-come is expected, or a queue or lottery if you argue for it.",
     "What does fairness mean at T0, and who decides the rule?", "First-come is expected, or a queue or lottery if you argue for it.",
     "Strict first-come at the millisecond sales open rewards low-latency bots. I will surface a pre-sale lobby lottery followed by first-come as an explicit product rule.")
clar(5, "How does the payment provider behave?", "External provider, two to ten seconds, and it can time out ambiguously.",
     "How does the external payment provider behave under load?", "External provider, two to ten seconds, and it can time out ambiguously.",
     "An ambiguous timeout means we do not know whether the card was charged. We must never release a seat whose payment is still in flight.")
clar(6, "How fresh must the seat map be?", "Within a couple of seconds; a click on a just-taken seat can fail gracefully.",
     "How fresh does the seat map in the browser need to be?", "Within a couple of seconds; a click on a just-taken seat can fail gracefully.",
     "That lets us split reads from writes: serve a versioned bitmap built once a second from cache, and let the atomic claim be the final judge.")

S(plain("Requirements · functional", "Five things the system must do", cards(
  ("", "FR1 · Join", "Enter a pre-sale lobby before T0 and get a signed admission pass when reached."),
  ("", "FR2 · Browse", "Fetch the venue layout and a seat availability map fresh within 2 s."),
  ("amb", "FR3 · Hold", "Atomically claim up to four specific seats for 5 minutes, all or nothing."),
  ("grn", "FR4 · Pay", "Freeze the held seats, authorize and capture payment once, issue tickets."),
  ("red", "FR5 · Release", "Return expired/declined holds to sale; let promoters add seats mid-sale."), cols=3)), [
 "C: Five functional requirements.", P,
 "C: FR1, join: enter a lobby before the sale opens, get a fair position at T0, and receive a short-lived signed admission pass when the line reaches you.", P,
 "C: FR2, browse: view the venue geometry and a seat availability map fresh to within a couple of seconds.", P,
 "C: FR3, hold: atomically reserve specific seats for five minutes, all or nothing.", P,
 "C: FR4, pay: freeze the hold, charge the card once through the payment provider, and issue tickets.", P,
 "C: FR5, release: return expired or failed holds to available inventory, and let the promoter release additional seats mid-sale."])

S(plain("Requirements · non-functional", "The numbers, and what each is for", '<p class="chips">all initial targets, not measurements</p><div class="tiles" style="--n:4">'
  '<div class="tile red"><b>0</b><span>oversold seats: a hard safety invariant</span></div>'
  '<div class="tile blue"><b>&le; 300 ms</b><span>hold claim latency at p99 for admitted fans</span></div>'
  '<div class="tile blue"><b>&le; 2 s</b><span>seat-map staleness in the shopper browser</span></div>'
  '<div class="tile"><b>&le; 30 s</b><span>oldest expired hold still unreleased</span></div></div>' +
  line("And the opening-minute stampede of 1,000,000 arrivals must not degrade admitted checkouts.", "a")), [
 "C: The non-functional targets, stated as initial targets.", P,
 "C: Zero oversold seats: an invariant, never a percentage.", P,
 "C: Hold claim latency under three hundred milliseconds at p99 for admitted shoppers.", P,
 "C: Seat-map staleness under two seconds.", P,
 "C: No expired hold waiting more than thirty seconds to be freed back onto the map.", P,
 "C: And surviving one million arrivals in the opening minute without degrading admitted checkouts."])

S(plain("Requirements · properties", "Safety and liveness, each with a slug", cards(
  ("red", pid("S1"), "One seat never belongs to two confirmed orders or active holds."),
  ("red", pid("S2"), "Money never captures without tickets; tickets never issue unpaid."),
  ("grn", pid("L1"), "Every held seat sells or returns to available ≤ 30 s past expiry."),
  ("grn", pid("L2"), "Honest queue position, map ≤ 2 s stale, definite order outcome."),
  ("grn", pid("L3"), "1 M opening arrivals never degrade admitted shoppers' checkout."), cols=3)), [
 "C: I state our guarantees as two safety properties and three liveness properties.", P,
 f"V: {ps('S1')}: one seat never belongs to two confirmed orders or two active holds.", P,
 f"V: {ps('S2')}: money is never captured without issuing tickets, and tickets never issue without an approved payment.", P,
 f"C: Then liveness. {ps('L1')}: every held seat is eventually sold or returned to available within thirty seconds of expiring.", P,
 f"C: {ps('L2')}: every fan sees an honest queue position, a seat map within two seconds, and a definite payment outcome.", P,
 f"C: And {ps('L3')}: the opening-minute stampede of one million fans never takes down checkout for the fans we admitted."])

S(plain("Requirements · scope", "In, and out on purpose", cards(
  ("grn", "In scope", "Virtual waiting room and admission control, venue layout and availability bitmap, atomic holds and expiry, checkout saga with one PSP, mid-sale seat release, bot defenses, sale observability."),
  ("red", "Out, on purpose", "Event search and discovery. Dynamic pricing algorithms. Secondary fan-to-fan resale marketplace. Self-service refund UI. Native mobile rendering.")) +
  line("Downstream email delivery and the sold-out waitlist consume committed events from our log.", "")), [
 P, "C: In scope: the virtual waiting room and admission controller, the venue layout and availability bitmap, atomic holds with dual-path expiry, the checkout saga with the payment provider, mid-sale inventory addition, bot defenses, and observability.", P,
 "C: Out of scope, on purpose: event search, dynamic pricing algorithms, the secondary resale marketplace, the refund UI, and native mobile rendering.", P,
 "C: Email delivery and the waitlist sit outside the booking transaction as consumers of our committed seat events."])

stage("C4 level 1 · system context", "The system in its context, before any boxes inside it", "c4-context", [
 "C: Before looking inside, here is the C4 system context.", P,
 "C: The fan, arriving over HTTPS to join the line, browse the map, hold seats and pay.", P,
 "C: In the center, the ticket booking system.", P,
 "C: The promoter, who configures the venue layout and can release extra seats mid-sale over HTTPS.", P,
 "C: The external payment provider, called over HTTPS to authorize and capture cards, and calling us back asynchronously via webhooks when a slow charge settles.", P,
 "C: And downstream notification and waitlist services, consuming our seat and order events asynchronously over Kafka so nothing on the claim path waits for an email."],
 cap="C4 system context: fans and promoters over HTTPS, payment provider with webhooks, downstream consumers on Kafka")

key("The core", [
 "<b>Convert a stampede into a stream</b>: waiting room admits ~33 shoppers/s; 6.25 KB bitmap off the DB",
 "<b>One atomic conditional claim</b>: sorted <code>FOR UPDATE NOWAIT</code> + lazy and sweeper expiry",
 "<b>Fenced payment freeze</b>: move to <code>PAYMENT_PENDING</code> before PSP; treat timeouts as <code>UNKNOWN</code>"], [
 "V: The core is three things.", P,
 "V: A waiting room at the edge that converts a million arrivals into thirty-three admissions a second, paired with a versioned availability bitmap.", P,
 "V: A three-state seat claimed in one conditional update with a fencing token, plus lazy and sweeper expiry.", P,
 "V: And a payment path that freezes the hold before calling the provider and treats silence as unknown.", "[pause: 0.8]",
 "N: Notice how every clarifying question produced a concrete boundary: specific seats forced per-row contention, three-minute checkout forced holds as data, and ambiguous payment timeouts forced an unknown state."], heading="Ticket booking: the core, in three lines")
