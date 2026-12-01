from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope ─────────────────────────
chapter(2, "Estimates", 1, "Every number starts from the scale line and forces one design decision", [
 "C: Back-of-the-envelope numbers next. Every row starts from our scale line — fifty thousand events a month, seven-year order retention, or the one-million-fan stadium spike — and ends in the architectural constraint it forces."])

S(plain("Estimates · contention and the edge", "Why a million fans cannot touch fifty thousand rows", table(["Number", "From", "Arithmetic", "Forces"], [
  ["Winners", "stadium peak", "50,000 seats ÷ 2.5 per order = <b>20,000 orders</b>; 20,000 ÷ 1 M = <b>2 %</b>", "98 % leave without a ticket; reject cheaply at the edge"],
  ["Unqueued writes", "stadium peak", "1,000,000 fans × 2 clicks ÷ 60 s ≈ <b>33,300 writes/s</b> on 50,000 rows", "row locks empty a 200-connection pool in ms; requires a waiting room"],
  ["Lobby joins", "stadium peak", "1 M ÷ 60 s = 16.7 k/s (×3 = <b>50,000/s</b>); 30-min lobby: <b>556/s</b>", "joins must be in-memory; a 30-minute pre-sale lobby flattens T0"],
  ["Queue polling", "stadium peak", "1,000,000 fans ÷ 10 s = <b>100,000 polls/s</b>; 1 s CDN TTL → <b>~200/s</b>", "poll payload must carry no user ID so ~200 POPs collapse it"]])), [
 "C: First, contention and the edge.", P,
 "C: Fifty thousand seats at two and a half per order is twenty thousand winning orders—just two percent of a million fans. Optimize the ninety-eight-percent rejection path at the edge.", P,
 "C: Without a queue, a million fans clicking twice in sixty seconds produces thirty-three thousand contended writes a second, emptying a two-hundred-connection pool in milliseconds.", P,
 "C: Opening a pre-sale lobby thirty minutes before T0 spreads a million joins to five hundred and fifty-six a second in Redis.", P,
 "C: And returning one user-free queue-state object cached for one second at the CDN collapses a hundred thousand polls a second to two hundred origin hits."])

S(plain("Estimates · inside the shop", "Little's law turns a stampede into a calm database", table(["Number", "From", "Arithmetic", "Forces"], [
  ["Admission rate R", "shop capacity", "10,000 active shoppers ÷ 5 min in shop = <b>2,000/min ≈ 33/s</b>", "R is governed by shop capacity and health, never arrival rate"],
  ["Time to sell out", "admission rate", "20,000 orders ÷ 0.7 conv = 28,600 admissions ÷ 2,000/min ≈ <b>14.3 min</b>", "show an honest ETA; position > 35,000 sees 'likely sold out'"],
  ["Seat-map reads", "active shoppers", "10,000 ÷ 2 s = <b>5,000 reads/s</b>; 50,000 bits ÷ 8 = <b>6.25 KB</b> bitmap", "31 MB/s raw, <b>1.5 MB/s</b> with HTTP 304; serve bitmap off the DB"],
  ["Hold writes", "admission rate", "33/s × 1.5 attempts ≈ <b>50 holds/s</b>; 10× section burst = <b>500/s</b>", "fits comfortably on one PostgreSQL primary per event"],
  ["Payments & disk", "orders, volume", "20,000 ÷ 900 s ≈ <b>25/s</b> × 10 s PSP = <b>250 in flight</b>; <b>420 GB/yr</b>", "async 202 checkout off the DB pool; partition by event_id"]], "bt xs mx")), [
 "C: Inside the shop after the waiting room:", P,
 "C: By Little's law, ten thousand active shoppers divided by five minutes gives an admission rate R of two thousand a minute, or thirty-three a second.", P,
 "C: At seventy percent conversion, sell-out takes twenty-eight thousand six hundred admissions—about fourteen minutes.", P,
 "C: Five thousand map refreshes a second over a six-point-two-five-kilobyte bitmap drop to one point five megabytes a second with HTTP 304.", P,
 "C: Thirty-three shoppers a second produce just fifty hold writes a second—trivial for one PostgreSQL primary.", P,
 "C: And two hundred and fifty in-flight payments force async 202 checkout off the DB pool, while four hundred and twenty gigabytes a year partitions cleanly by event ID."])

S(dia("Estimates · the hold latency budget", "One hundred milliseconds used, two hundred milliseconds spare", "budget",
      chip=chips("initial target p99 300 ms", "feedback signal for R"),
      cap="Hold request p99 budget: 100 ms used on a calm primary, 200 ms spare for section bursts"), [
 "C: Here is the three-hundred-millisecond p99 budget for a hold claim. Twenty milliseconds at the edge gateway for TLS and local JWT verification. Ten milliseconds in the inventory service checking per-account limits and the idempotency key. Forty milliseconds in PostgreSQL acquiring the sorted row locks and updating the seat rows. Fifteen milliseconds writing the hold and outbox rows on the synchronous commit. And fifteen milliseconds to return.",
 "C: That uses one hundred milliseconds and leaves two hundred milliseconds of spare headroom for hot-section bursts. The moment hold p99 starts eating into that spare, our admission controller knows the database is contending and dials back the admission rate R."])
