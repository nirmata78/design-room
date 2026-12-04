from dsl import *
P = "[+]"

title_slide("SD-39 · Staff reference solution", "Nearby drivers &amp; ride matching:<br>fast where, exact who",
  ["5 M active drivers", "1.25 M writes/s", "match ≤ 5 s", "0 double-assigned"], "A system design round, driven by an interviewer's challenges · L6 / L7", [
 "N: S-D thirty-nine. Design nearby driver search and ride matching, at Staff level.", "[pause: 1.2]"])

# ───────────────────────── 1 · prompt, clarifying questions, C4 context ─────────────────────────
chapter(1, "Prompt, questions and context", 0, "Fast, lossy memory for where; one fenced write for who", [
 "C: Nearby drivers sounds like a geometry question: put cars on a map, find the closest one. It is asked everywhere because geometry is only the easy half. The hard half is contention: two riders in the same second being handed the same driver."])

S(plain("Before you watch", "What this video assumes, and what it explains", cards(
  ("blu", "Assumed: you know these", "C4 diagrams (context, container, component) · SQL transactions and a conditional <code>UPDATE … WHERE</code> · a leader elected behind a lease · Kafka topics and consumers · back-of-the-envelope arithmetic."),
  ("grn", "Explained here, before it is used", "<b>H3</b>, the hexagonal grid the whole location index is built on: four slides at the end of this chapter. For more depth, the theory chapter <i>Geospatial indexing</i> (<code>theory/10-geospatial-indexing.md</code>)."))), [
 "C: Before we start, what this video assumes.", P,
 "C: You should know C4 diagrams, SQL transactions and a conditional update, a leader elected behind a lease, Kafka basics, and back-of-the-envelope arithmetic. Those aren't explained here.", P,
 "C: One thing is explained, because everything about location depends on it: H3, the hexagonal grid. Four slides at the end of this chapter, before any number uses it. The theory chapter on geospatial indexing goes deeper."])

qs("Interviewer · the prompt", "“Design the system that matches riders to nearby drivers — drivers moving constantly, riders requesting a ride and expecting a match in seconds.”", [
 "I: Design the system that matches riders to nearby drivers — drivers moving constantly, riders requesting a ride and expecting a match in seconds.", "[pause: 1.5]"])

S(dia("Why it is harder than it looks", "Two problems that look like one: where vs who", "tension",
      chip=chips("1.25 M writes/s", "exact claim", "two stores"), cap="Two problems with opposite guarantees: fast lossy locations vs exact contended claims"), [
 "C: Here is the hook: two problems that look like one.",
 "C: First, a geospatial write problem: five million drivers report every four seconds — over a million writes a second — and we need an area lookup in milliseconds. That state can be fast, overwrite-only, and lossy.",
 "C: Second, a contention problem: two riders on the same block tap request in the same second, and both want the same car. That assignment must be exact. So the design keeps where drivers are and who gets which driver in different stores."])

S(plain("Before the design", "What this question grades", table(["Axis", "Weak signal", "Strong signal"], [
  ["<b>Requirements</b>", "“Find the nearest driver”", "Asks what must never happen: one driver assigned to two riders"],
  ["<b>Estimates</b>", "Skips the location write rate", "1.25 M writes/s (11 TB/day if durable), ruling out a database for live GPS"],
  ["<b>Correctness</b>", "Nearest wins, no claim step", "Two-phase match: candidate search, then a fenced conditional claim and lease"],
  ["<b>Depth</b>", "“Use a geohash”", "Cells as 1-D keys, k-ring neighbours, hot-cell split, sequence numbers, expiry"],
  ["<b>Operations</b>", "Watches HTTP 200 success rate", "Synthetic probe trips per city; counts “no drivers” next to idle drivers"]], "bt xs sig") +
  grade("The geo index may be four seconds stale. The driver claim may never be wrong.")), [
 "N: Five grading axes.", P,
 "N: Requirements: asking what must never happen — one driver assigned to two riders.", P,
 "N: Estimates: computing one point two five million location writes a second, and keeping live GPS out of durable databases.", P,
 "N: Correctness: separating candidate lookup from an atomic, fenced claim and an offer lease.", P,
 "N: Depth: cells as one-dimensional keys, neighbour rings, hot-cell splits, and expiry.", P,
 "N: Operations: probe trips per city, and counting no-driver answers next to idle drivers.", P,
 "C: And the rule for the round: the geo index may be four seconds stale; the driver claim may never be wrong."])

key("The thesis", [
 "<b>Where drivers are</b> lives in fast, overwrite-only, lossy memory, sharded by city",
 "<b>Who gets which driver</b> is one exact, fenced conditional write in a transactional store",
 "<b>One matcher per city</b> batches requests for two seconds and owns every claim"], [
 P, "V: Keep where drivers are as fast, overwrite-only, lossy memory, sharded by city.", P,
 "V: Keep who gets which driver as one exact, fenced conditional write in a transactional store.", P,
 "V: And give each city one matcher leader that batches requests for two seconds and owns every claim.", "[pause: 0.8]"],
 heading="Ride matching: one sentence for the whole round")

S(plain("Requirements · the scale line", "Three numbers every estimate starts from", '<div class="tiles" style="--n:3">'
  '<div class="tile blue"><b>900 M · 30 M</b><span>trips a month · trips a day worldwide</span></div>'
  '<div class="tile"><b>5 M · 4 s</b><span>active drivers at peak · one location report every 4 s</span></div>'
  '<div class="tile red"><b>3 × · 10 ×</b><span>evening rush · one city at midnight on New Year\'s Eve</span></div></div>' +
  line("Size location intake for the 5 M fleet; size matching for one city at 10 × peak, with 3,000 drivers in 2 km downtown.", "a")), [
 "C: Let's fix the scale line first.", P,
 "C: Nine hundred million trips a month, thirty million a day.", P,
 "C: Five million active drivers online at peak, each sending a location report every four seconds. Live positions stay in memory; batched breadcrumbs are kept thirty days for analytics.", P,
 "C: Peak is three times the average in the evening, and on New Year's Eve one large city jumps to ten times its normal peak for ten minutes, with three thousand drivers inside two kilometres downtown.", P,
 "C: So we size location intake for five million phones, and matching for the busiest city on its busiest night."])

def clar(n, q, a, ask, ans, so):
    S(f'<div class="who">Clarifying question {n} of 5</div><div class="qq">{q}</div><div class="ans">{a}</div>',
      ["C: " + ask, P, "I: " + ans, "C: " + so], cls="qs")

clar(1, "What must never happen?", "A driver must never be assigned to two riders at once.",
     "What must never happen?", "A driver must never be assigned to two riders at once.",
     "That's our safety property, and it needs an atomic claim step, not a spatial index.")
clar(2, "How fast must a rider get an offer?", "Under 5 seconds from request to an offer ringing on a driver's phone.",
     "How fast must a match be?", "Under five seconds from tapping request to an offer on a driver's phone.",
     "Five seconds leaves room for a two-second batch window, which beats greedy first-come matching.")
clar(3, "How should we rank candidates: straight-line distance or arrival time?", "Nearest by distance is fine to shortlist; road-network ETA should decide the match.",
     "Do we rank by straight-line distance or by driving time?", "Distance is fine to shortlist, but road-network ETA should decide who gets offered.",
     "Then the geo index shortlists the closest twenty by straight line, and we call routing for travel times.")
clar(4, "Do we ever match across cities?", "No. Cities are independent — no cross-city matching.",
     "Do we ever match across cities?", "No. Cities are independent.",
     "That's the biggest simplification on the board: a city is the unit of sharding, leadership, and fault isolation.")
clar(5, "What is in scope around the match?", "Location intake, indexing, matching, offers, and tracking the car until pickup. Not pricing, payment, or turn-by-turn navigation.",
     "Where does our boundary stop once a driver accepts?", "Location intake, the index, matching, offers, and streaming the approaching car. Leave pricing, payment, and navigation out.",
     "So we hand off to trip lifecycle once the ride starts, and call routing as an external service.")

S(plain("Requirements · functional", "Four things the system must do", cards(
  ("", "FR1 · Report", "Accept a location report from every online driver every 4 seconds."),
  ("grn", "FR2 · Match", "Turn a ride request into an offer to one nearby driver, ranked by ETA, within 5 seconds."),
  ("amb", "FR3 · Accept", "Let a driver accept or decline an offer; an accepted offer becomes a trip, exactly once."),
  ("red", "FR4 · Track", "Stream the assigned driver's approaching car position to the rider every few seconds."))), [
 "C: Four functional requirements.", P,
 "C: FR1, report: accept a location and sequence number from every online driver every four seconds.", P,
 "C: FR2, match: turn a request into an offer to one nearby driver, ranked by ETA, within five seconds.", P,
 "C: FR3, accept: an accepted offer becomes a trip, exactly once.", P,
 "C: FR4, track: stream the approaching car's position to the rider until pickup."])

S(plain("Requirements · non-functional", "The numbers, and what each is for", '<p class="chips">all initial targets, not measurements</p><div class="tiles" style="--n:4">'
  '<div class="tile red"><b>0</b><span>drivers assigned to two active trips</span></div>'
  '<div class="tile blue"><b>≤ 5 s</b><span>request to offer on the driver\'s phone, p95</span></div>'
  '<div class="tile"><b>≤ 12 s</b><span>oldest driver location eligible for a match</span></div>'
  '<div class="tile blue"><b>99.95 %</b><span>matching availability per city, isolated</span></div></div>' +
  line("A shard or matcher outage in one city must never affect another city.", "a")), [
 "C: The non-functional targets.", P,
 "C: Zero drivers on two trips at once.", P,
 "C: Five seconds from request to offer at the ninety-fifth percentile.", P,
 "C: No location older than twelve seconds used for a match.", P,
 "C: Three and a half nines of availability per city.", P,
 "C: And strict city isolation: one city's outage never touches another city."])

S(plain("Requirements · properties", "Safety and liveness, with the slugs every fix will cite", cards(
  ("red", pid("S1"), "A driver is never offered or assigned to two trips at the same time."),
  ("red", pid("S2"), "An accepted offer creates at most one trip; a retried request or accept changes nothing."),
  ("grn", pid("L1"), "Every request gets an offer to a nearby driver, or a clear no-drivers answer, within 5 s."),
  ("grn", pid("L2"), "A driver who ignores an offer or vanishes after accepting is released within seconds."),
  ("grn", pid("L3"), "Only recent, in-order positions are indexed; silent drivers expire after 12 s."), cols=3)), [
 "C: As properties, so every fix names the one it protects.", P,
 f"V: {ps('S1')}: a driver is never offered or assigned to two trips at once.", P,
 f"V: {ps('S2')}: an accepted offer creates at most one trip; a retry changes nothing.", P,
 f"C: Liveness. {ps('L1')}: every request gets an offer or a clear no within five seconds.", P,
 f"C: {ps('L2')}: a driver who ignores an offer or vanishes after accepting is released within seconds.", P,
 f"C: And {ps('L3')}: only recent, in-order positions sit in the index; silence expires after twelve seconds."])

S(plain("Requirements · scope", "In, and out on purpose", cards(
  ("grn", "In scope", "Driver location streams, in-memory H3 cell index, candidate shortlist, ETA matrix ranking, batched assignment, fenced SQL claims, offer and heartbeat leases, car tracking, synthetic probes."),
  ("red", "Out, on purpose", "Surge pricing models, fare calculation and payment, turn-by-turn routing engine (SD-40), fraud detection, driver onboarding, pooled multi-rider capacity.")) +
  line("Pooled rides generalize the claim from binary <code>available</code> to remaining seat count; surge is pricing's lever when demand exceeds supply.", "")), [
 P, "C: In scope: location streams, the in-memory cell index, candidate shortlisting, ETA ranking, batched assignment, fenced claims, leases, car tracking, and probes.", P,
 "C: Out, on purpose: surge pricing models, payment, the routing engine itself, fraud, onboarding, and pooled rides.", P,
 "C: Two seams to name aloud: pooled rides replace binary availability with a seat count in the same conditional claim, and surge is pricing's lever when demand exceeds supply."])

stage("C4 level 1 · system context", "The system in its context: riders, drivers, routing, and lifecycle", "c4-context", [
 "C: Before any internal boxes, the system in its C4 level-one context.", P,
 "C: The rider requests rides and tracks the car over HTTPS.", P,
 "C: Ride matching sits in the middle: one system that ingests positions, matches requests, and claims drivers.", P,
 "C: Five million active drivers hold open gRPC streams: coordinates up every four seconds, offers down.", P,
 "C: Routing and ETA is called synchronously over gRPC for road travel times on a shortlist.", P,
 "C: And the trip lifecycle and analytics system consumes started trips and batched location history from Kafka."],
 cap="C4 system context: sync HTTPS/gRPC on the match path, async Kafka to lifecycle and analytics")

# ── Background: H3 before any estimate or box uses it (sources: Uber Engineering's H3 post, 2018; h3geo.org) ──
stage("Background · H3 1 of 4", "Uber's hexagonal grid: one distance to every neighbour", "h3-why-hex", [
 "C: Before the numbers, the one piece of background this design leans on: H3. It's the hexagonal grid Uber built and open-sourced in 2018, to bucket rides, drivers and demand into cells. Surge pricing, for example, compares supply and demand per hexagon.", P,
 "C: Why not squares? A square has four neighbours at one distance and four more, at the corners, about one and a half times farther. So a ring of squares is a square, not a circle.", P,
 "C: A hexagon has six neighbours, all at the same distance from its centre. Rings of hexagons approximate a circle, which is exactly what a search radius is."],
 cap="Why H3 uses hexagons: squares have two neighbour distances, hexagons one")

stage("Background · H3 2 of 4", "Sixteen resolutions, each about a seventh of the last", "h3-hier", [
 "C: H3 is a hierarchy, with sixteen resolutions, zero to fifteen.", P,
 "C: Take one resolution-eight cell, about three quarters of a square kilometre.", P,
 "C: It has seven children at resolution nine. They don't tile the parent exactly; the hierarchy is approximate in space, but exact in the IDs.", P,
 "C: Each finer resolution has about a seventh of the area. We use two: resolution eight for every driver, about five hundred metres across, and resolution nine, two hundred metres, only for crowded cells.", P,
 "C: Moving between parent and children is a few bit operations on the ID, so splitting a hot cell costs nothing to compute."],
 cap="H3 resolutions 7–10: average area and edge length; res 8 for every driver, res 9 for hot cells")

stage("Background · H3 3 of 4", "A position becomes a 64-bit cell ID, and the ID is a key", "h3-index", [
 "C: How does that turn into an index?", P,
 "C: The city is covered in cells,", P,
 "C: and drivers sit in them.", P,
 "C: One function, lat-lng to cell, turns a position and a resolution into a sixty-four-bit integer.", P,
 "C: That integer is the key of an ordinary hash map in memory: cell to the set of drivers in it. A driver who moves is removed from one set and added to another.", P,
 "C: And grid disk, which older versions call k-ring, returns a cell plus k rings around it: one, seven, nineteen, thirty-seven cells. So near me becomes a handful of exact-key lookups, with no spatial tree at all."],
 cap="latLngToCell turns a position into a 64-bit cell ID; a hash map from cell to drivers; gridDisk for neighbours")

S(plain("Background · H3 4 of 4", "The H3 words this video uses, and where", table(["Term", "Meaning", "Used in"], [
  ["<b>cell</b>", "one hexagon, named by a 64-bit ID", "the cell table, chapter 3"],
  ["<b>resolution</b>", "the cell size: res 8 ≈ 0.74 km², res 9 ≈ 0.1 km²", "the density estimate, chapter 2"],
  ["<b>gridDisk / k-ring</b>", "a cell plus k rings: 1, 7, 19, 37 cells", "challenge 3: expanding rings"],
  ["<b>hot-cell split</b>", "index a crowded cell at res 9 as well", "challenge 3"],
  ["<b>cell boundary</b>", "a pickup near an edge has its nearest driver next door", "challenge 3: the break"]], "bt sm")), [
 "C: Five words, so nothing later is new vocabulary.", P,
 "C: A cell: one hexagon, named by a sixty-four-bit ID. The cell table in chapter three is keyed by it.", P,
 "C: A resolution: the cell size. Chapter two's density estimate counts drivers per resolution-eight cell.", P,
 "C: Grid disk, or k-ring: a cell plus its rings. Challenge three expands them until there are enough candidates.", P,
 "C: A hot-cell split: a crowded cell indexed at resolution nine as well.", P,
 "C: And the cell boundary: a pickup near an edge has its nearest driver in the next cell. That's challenge three's first break."])

key("The core", [
 "<b>An in-memory H3 cell index per city</b>: 1.25 M writes/s, overwrite-only, 12 s expiry",
 "<b>One matcher leader per city</b>: 2 s min-cost batching over a road-ETA shortlist",
 "<b>Fenced conditional claims and leases</b>: one PostgreSQL UPDATE per offer, 15 s and 30 s timers"], [
 "V: The core is three things.", P,
 "V: An in-memory H3 cell index per city that absorbs one point two five million writes a second by overwriting in place.", P,
 "V: One matcher leader per city that batches requests for two seconds and solves min-cost assignment over road ETAs.", P,
 "V: And fenced conditional claims with time-bounded leases, so no driver is double-assigned or leaked.", "[pause: 0.8]",
 "N: Notice the candidate separated the soft-state geo index from the strongly consistent claim before drawing any internals."],
 heading="Ride matching: the core, in three lines")
