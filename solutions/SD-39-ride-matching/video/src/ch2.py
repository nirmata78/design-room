from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope ─────────────────────────
chapter(2, "Estimates", 1, "Each number from the scale line, and the constraint it forces", [
 "C: Numbers next. Every estimate starts from the scale line and ends in a constraint: what it rules out, and what it forces. All figures are illustrative."])

S(plain("Estimates · driver locations", "1.25 million writes a second, each stale in four seconds", table(["Number", "From", "Arithmetic", "Forces"], [
  ["Location writes", "5 M drivers, 4 s", "5,000,000 ÷ 4 s = <b>1.25 M/s</b>; × 100 B = 125 MB/s", "in-memory overwrite-only; no disk on the hot path"],
  ["If written durably", "location writes", "1.25 M/s × 86,400 s ≈ <b>1.1 × 10¹¹ rows/day</b> ≈ 11 TB/day", "rules out a relational or quorum DB for live GPS"],
  ["Live index RAM", "5 M drivers", "5,000,000 × 200 B per entry ≈ <b>1 GB</b> total", "fits in RAM easily; shard by city for isolation, not size"],
  ["Gateway fleet", "5 M drivers", "5,000,000 streams ÷ 50,000 per pod = <b>100 pods</b>", "persistent bidirectional gRPC streams"]])), [
 "C: The location write path first, because this one calculation decides half the round.", P,
 "C: Five million active drivers reporting every four seconds is one point two five million writes a second, a hundred and twenty-five megabytes a second.", P,
 "C: Written durably, that is a hundred and ten billion rows — eleven terabytes a day — of data that is obsolete in four seconds. That rules out a database for live GPS.", P,
 "C: In memory, keeping only the latest position per driver at two hundred bytes each is one gigabyte worldwide. So we shard by city for fault isolation, not memory capacity.", P,
 "C: And five million persistent gRPC streams at fifty thousand per pod takes a hundred gateway pods."])

S(plain("Estimates · city density and cells", "Suburbs need expanding rings; downtown cells need splitting", table(["Number", "From", "Arithmetic", "Forces"], [
  ["2 km search area", "H3 res 8 (0.74 km²)", "k = 2 ring around pickup = <b>19 cells</b> ≈ 14 km²", "19 hash-map lookups, never a spatial table scan"],
  ["Downtown density", "3,000 drivers in 2 km", "3,000 ÷ 17 cells ≈ <b>180/cell</b>; busiest > 300", "dual-index cells > 300 drivers at H3 res 9 (0.1 km²)"],
  ["Suburb density", "quiet hour", "≈ <b>0.5 drivers</b> per res-8 cell", "expand k-ring (k = 1 → 2 → 3) until 20 candidates"]])), [
 "C: Next, spatial density.", P,
 "C: At H3 resolution eight, each hexagon is zero point seven four square kilometres. A two-kilometre search is the k-equals-two ring: nineteen cells, or nineteen hash-map lookups.", P,
 "C: Downtown at six p.m., three thousand drivers sit inside two kilometres — about a hundred and eighty per cell, and over three hundred in the busiest cells. Cells over three hundred drivers are also indexed at resolution nine, a tenth of a square kilometre.", P,
 "C: In a quiet suburb, a cell holds half a driver on average, so the query expands ring by ring until it has twenty candidates."])

S(plain("Estimates · matching and ETA", "Matching is 600 × smaller than location writes", table(["Number", "From", "Arithmetic", "Forces"], [
  ["Ride requests", "900 M/month, 3 × peak", "(30 M ÷ 86,400 ≈ 350/s) × 2 tries × 3 peak = <b>2,100/s</b>", "claims fit comfortably in regional PostgreSQL"],
  ["One city on NYE", "10 % city × 10 surge", "210/s × 10 = <b>2,100 req/s</b> in one city for 10 min", "one city matcher leader (4,200 req / 2 s tick) still copes"],
  ["ETA matrix pairs", "2,100 req/s × 20", "2,100/s × 20 shortlisted = <b>42,000 pairs/s</b>", "shortlist 20 by haversine first; batch and cache by cell pair"]])), [
 "C: Now the matching path.", P,
 "C: Thirty million trips a day is three hundred and fifty a second; doubled for retries and tripled for evening peak, two thousand one hundred requests a second globally. Six hundred times smaller than location writes, so regional PostgreSQL handles the claims easily.", P,
 "C: On New Year's Eve, one large city at ten times its normal peak also hits two thousand one hundred requests a second for ten minutes — four thousand two hundred per two-second tick. One single-leader matcher in Go handles that in memory.", P,
 "C: And twenty shortlisted candidates per request gives forty-two thousand ETA pairs a second: batched per tick and cached by H3 cell pair."])

S(dia("Estimates · the 5-second match budget", "From tap to offer ringing on the driver's phone", "budget",
      chip=chips("initial target", "p95 ≤ 5 s"), cap="The 5 s match latency budget: 2 s batch wait + 0.7 s index/ETA/claim + 0.5 s push = 3.2 s of 5 s"), [
 "C: The five-second latency budget on one bar: up to two seconds waiting for the batch tick, seven tenths of a second for the nineteen-cell lookup, the ETA matrix and the SQL claim, and half a second to push the offer down the driver's stream. Three point two seconds out of five.",
 "C: The one point eight seconds of spare budget absorbs a slow ETA call — capped by a three-hundred-millisecond timeout — or a claim retry."])
