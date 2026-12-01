from dsl import *
import stack
P = "[+]"
B = lambda x: f'<span class="bad">{x}</span>'
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 6   # challenges

# ───────────────────────── 4 · C4 evolution through interviewer challenges ─────────────────────────
chapter(4, "Design, driven by challenges", 3, "V1 is the C4 container view; every challenge changes or zooms it", [
 "C: Chapter four: the design. Version one is our C4 container view. Chapter two already proved that 1.25 million location writes a second belong in an in-memory cell index per city, not in PostgreSQL. So V1 starts with that split — and then the interviewer breaks it, six times."])

stage("C4 level 2 · containers", "V1: locations in memory per city, trips in PostgreSQL", "v1", [
 "C: Version one, in the order data flows.", P,
 "C: The rider, on a phone.", P,
 "C: The ride API: stateless Go pods taking requests and streaming updates.", P,
 "C: The regional trip store in PostgreSQL for trips, offers and driver availability.", P,
 "C: The driver, reporting GPS every four seconds.", P,
 "C: The driver gateway: a hundred pods holding five million open gRPC streams.", P,
 "C: The in-memory location index, sharded by city, mapping H3 cells to drivers. In V1, the ride API queries this index directly.", P,
 "C: The location log in Kafka, receiving one-second batches from the gateway.", P,
 "C: And the external trip lifecycle and analytics system."],
 vtag="V1", cap="V1: C4 container view — in-memory H3 index for 1.25 M writes/s, PostgreSQL for trips")

stage("Flow · FR1 and FR2 on V1", "The happy path on V1: six numbered arrows", "flow-v1", [
 "C: Walk the happy path on V1 once, numbered.", P,
 "C: One: every four seconds a driver streams their coordinate and sequence number to the gateway.", P,
 "C: Two: the gateway overwrites that driver's cell in the city's in-memory index.", P,
 "C: Three: a rider sends POST v1 rides to the ride API.", P,
 "C: Four: in V1, the ride API queries the location index for the nearest driver.", P,
 "C: Five: the ride API writes the trip and driver assignment in the trip store.", P,
 "C: Six: the ride API pushes the offer through the driver gateway. Simple, fast on writes — and ready to break."],
 cap="V1 happy path: location update (1–2), then ride request and offer (3–6)")

S(tech(**ST.tech("api")), ST.say("api"))
S(tech(**ST.tech("geo")), ST.say("geo"))

# ───────── Challenge 1 · two riders, one driver (the contention crux) ─────────
# Beat order (GUIDELINES §4.2, issue #18): options matrix → runner-ups R1, R2 deep-dived → the pick's mechanism, earned.
challenge(1, T, "Two riders, one driver", "Two riders on the same block tap request at the same instant, and your location index returns the same nearest driver to both. Walk me through what V1 does.",
          ["N: Challenge one is the crux. Candidates who treat ride matching as only a geohash fail here."], crux=True, race=True)

S(trace("Challenge 1 of 6 · the trace", "Two API pods, one nearest driver, a read-then-write race", [
  ("18:00:00.100", "r-77 hits API pod A → index returns driver d-42 as nearest available"),
  ("18:00:00.115", "r-78 hits API pod B → index also returns " + B("driver d-42")),
  ("18:00:00.180", "pod A and pod B both write offers for d-42 and push them to d-42"),
  ("18:00:03.400", B("d-42 accepts both → two riders stand at the kerb for one car (" + pid("S1") + ")"))],
  hedge=("How often", "Chapter 2's contention estimate: ~15 colliding pairs per hot downtown cell, every 2 s tick.")), [
 "C: Trace what V1 does.", P,
 "C: Rider r-seventy-seven hits API pod A, which queries the index and gets driver d-forty-two.", P,
 "C: Fifteen milliseconds later, rider r-seventy-eight hits API pod B, which queries the same index and also gets d-forty-two.", P,
 "C: Both pods write an offer and push it down d-forty-two's stream.", P,
 "C: The driver accepts both, and two riders stand at the kerb for one car.", P,
 "C: And this isn't rare. We computed it in chapter two: about fifteen colliding pairs per hot cell, every two seconds."])

stage("Challenge 1 of 6 · the break", "V1 does a read in the index, then an unguarded write in the store", "v1-break", [
 "C: Here is V1 with the break marked.", P,
 "C: Stateless ride API pods read candidates from the in-memory index,", P,
 f"C: and then write assignments to the trip store with no conditional claim. Read-then-write across two stores breaks {ps('S1')}."],
 cap="V1 break: stateless API pods race between reading the index and writing the trip store")

S(plain("Challenge 1 of 6 · the options", "Six ways to stop double assignment, before picking one", table(["Approach", "Keeps " + pid("S1"), "Fails when"], [
  ["A · positions and claims in one SQL database", "yes, with locks", "1.25 M spatial updates/s melt it (estimate 1)"],
  ["B · nearest wins, no claim step (V1)", "no", "~15 collisions per hot cell per tick"],
  ["C · a Redis lock per driver", "<b>not on failover</b>", "runner-up R1: next"],
  ["D · one global solver for all cities", "yes", "couples independent cities into one failure domain"],
  ["F · stateless pods + SQL compare-and-set", "<b>yes</b>", "runner-up R2: correct, but contention costs"],
  ["E · one writer per city + fenced compare-and-set", "yes", "to be earned: after R1 and R2"]], "bt xs mx")), [
 "C: Six options. I'll go fast on the ones that fail on one obvious axis, and slow on the two an interviewer would actually argue for.", P,
 "C: A, everything in one SQL database: estimate one already ruled it out at one point two five million writes a second.", P,
 "C: B is V1: no claim step, and we just saw it collide fifteen times a tick.", P,
 "C: C, a Redis lock per driver. This is the one interviewers name, so it gets a deep dive: runner-up R1.", P,
 "C: D, one global solver: correct, but it couples independent cities into one failure domain for nothing.", P,
 "C: F, stateless pods doing a conditional SQL update, with no leader. This one is actually correct. It's the closest rival, runner-up R2.", P,
 "C: And E, one writer per city with a fenced compare-and-set. I'm not going to assert it. Let me earn it against R1 and R2 first."])

runner_up(1, ST.runner(1, "R1"), dict(
  view=[
 "C: Runner-up R1, drawn as its own container view.", P,
 "C: The rider sends the request,", P, "C: to stateless ride API pods.", P,
 "C: A pod reads the nearest driver from the index,", P,
 "C: takes a lock on that driver in Redis,", P,
 "C: then writes the trip in PostgreSQL.", P,
 "C: The driver,", P, "C: on the gateway, which carries the offer.", P,
 "C: The two boxes marked runner-up are what's different from the pick: the pods,", P,
 "C: and the lock store."],
  how=[
 "C: How it works, step by step.", P,
 "C: Pod A reads the nearest driver: d-forty-two.", P,
 "C: It runs SET lock colon d-forty-two, with N-X and a fifteen-second expiry. N-X means only if the key doesn't exist. It gets OK.", P,
 "C: It writes trip r-seventy-seven with driver d-forty-two in PostgreSQL.", P,
 "C: Pod B tries the same lock and gets nil, so it moves to its next candidate.", P,
 "C: Accept, decline or the fifteen-second expiry releases the lock. On a normal day, this works."],
  breaks=[
 "C: Where it breaks. Three ways.", P,
 "C: Pod A's SET N-X succeeds. Redis replicates asynchronously, so the primary acknowledges before its replica has the key.", P,
 "C: Thirty milliseconds later the primary dies. The replica is promoted, without the lock.", P,
 f"C: Pod B now takes the same lock, and gets OK. Two riders, one driver: {ps('S1')} is broken, against a requirement of zero.", P,
 "C: Second: the lock and the trip live in two stores, with no atomic write between them. A pod that crashes between the two leaves an orphan lock and an idle driver for fifteen seconds.", P,
 "C: Third: a pod that pauses for twenty seconds in garbage collection wakes up after the lock expired and still writes. Without a fencing token, nothing stops it.", P,
 "C: And chapter two's number says how often the race happens: fifteen pairs per hot cell per tick. Any failover window will catch some of them. And here's the twist: once you add a fenced check in the database to fix the third problem, the lock itself is redundant."],
  keeps=[
 "C: So what does the pick keep from R1?", P,
 "C: Only the idea of a time limit. The fifteen-second expiry becomes the offer's expiry in challenge two.", P,
 "C: What it adds: the claim lives in the same durable row as the trip state, behind a synchronous standby."]))

runner_up(1, ST.runner(1, "R2"), dict(
  view=[
 "C: Runner-up R2, the strongest rival. Same pods, no lock store.", P,
 "C: The rider,", P, "C: the ride API pods,", P, "C: the index,", P,
 "C: and the trip store, where the claim is now a conditional update.", P,
 "C: The driver,", P, "C: and the gateway.", P,
 "C: The pods are marked runner-up: any pod can claim.", P,
 "C: And so is the store: the claim happens there."],
  how=[
 "C: How it works.", P,
 "C: Pod A reads candidates: d-forty-two, at version eighteen.", P,
 "C: It runs one UPDATE on driver state: set it offered, where the driver is d-forty-two, the state is available and the version is still eighteen.", P,
 "C: One row comes back: pod A owns d-forty-two, writes the offer and pushes it.", P,
 "C: Pod B runs the same update fifteen milliseconds later and gets zero rows. It re-reads the index and tries again."],
  breaks=[
 "C: Where does it break? Honestly, on safety, it doesn't.", P,
 f"C: Exactly one update wins, on any pod, through any failover. {ps('S1')} holds.", P,
 "C: It breaks on numbers. In a hot cell, seventy-four requests chase a hundred and eighty drivers every two seconds, nearest first: about fifteen colliding pairs.", P,
 "C: So about one downtown request in five loses its first choice, and retries.", P,
 "C: Each retry is about seven tenths of a second of lookup and claim. Two in a row eat the whole one point eight seconds of spare from our budget, and New Year's Eve is exactly when they stack.", P,
 "C: And first come, first served gives the nearest driver to whoever asked first, which is not the best match for the block. Hold that thought for challenge five.", P,
 "C: So R2 fails on the contention estimate and the derived budget, not on correctness."],
  keeps=[
 "C: What does the pick keep from R2?", P,
 "C: The compare-and-set, exactly: the same where-clause on state and version.", P,
 "C: What it adds: one writer per city, so no two pods race and a two-second batch becomes possible. And the epoch, which fences that one writer when it's deposed. So the pick is R2 plus two named fixes, not an assertion."]))

mech_slide(1, 5, "One city writer + a fenced conditional claim", pid("S1"),
           "One matcher leader per city (etcd lease, epoch) claims each driver with one conditional SQL UPDATE checking available, version and epoch.",
           "Two riders offered one driver; a deposed leader still assigning cars; R2's retries inside a tick.",
           "A few seconds of leader failover; one conditional write per offer.", [
 "C: Now the mechanism, earned.", P, f"C: It protects {ps('S1')}.", P,
 "C: One matcher leader per city, elected behind an etcd lease with an epoch number, so pods in the same city never race. And each driver is claimed with one conditional SQL update that checks available, the row version, and the city epoch.", P,
 "C: That rules out two riders getting one driver, a deposed leader still assigning cars, and R2's retries within a tick.", P,
 "C: It costs a few seconds of pause when a matcher leader dies, and one conditional write per offer."], part="Mechanism")

stage("Mechanism 1 · at protocol level", "A new leader at epoch 7 fences a deposed leader at epoch 6", "seq-claim", [
 "C: Watch the fencing token at protocol level.", P,
 "C: The new city leader holds epoch seven and sends a conditional UPDATE for d-forty-two at version eighteen, requiring city epoch at least seven.", P,
 "C: A millisecond later, an old leader waking from a pause with epoch six sends the same claim.", P,
 "C: PostgreSQL commits the first: one row returned, version nineteen, offered to r-seventy-seven.", P,
 "C: The old leader's update matches zero rows: version is nineteen and epoch is seven.", P,
 "C: The deposed leader learns it lost leadership from the database itself and drops its tick.", P,
 "C: Only the valid leader pushes offer o-nine-oh-one to the gateway."],
 cap="Fenced conditional claim: the database rejects a deposed matcher leader by version and epoch")

stage("Challenge 1 of 6 · the C4 delta", "V2 adds the Matcher: one leader per city", "v2", [
 "C: That gives us version two on the container view; V1's boxes never move.", P,
 "C: New: the matcher, one leader per city via etcd. The ride API enqueues requests with the matcher, which queries the index, executes the fenced claim in the trip store, and pushes the offer through the gateway."],
 vtag="V2", cap="V2: adds the single-leader Matcher per city; Ride API no longer queries the index directly")

S(plain("Challenge 1 of 6 · the claim, in SQL", "The entire safety guarantee is one WHERE clause",
  code("UPDATE driver_state\n   SET state = 'offered', trip_id = $2,\n       version = version + 1\n WHERE driver_id = $1 AND state = 'available'\n   AND version = $3\n   AND $4 >= (SELECT epoch FROM city_lease\n              WHERE city_id = driver_state.city_id)\nRETURNING version;", "sql", hl=(4, 5, 6)) +
  rejl(*ST.rej(1))), [
 "C: Here is the exact claim. Lines four and five check that the driver is still available at the version we read. Line six checks that our matcher's epoch is at least the city's current epoch.",
 "C: One row back means claimed; zero rows means lost, retry next tick. No lock is held across a network hop.", P,
 "C: Rejected: Redis SETNX as the driver claim. We just walked it: after a failover the asynchronous replica may not have the lock."])

stage("Challenge 1 of 6 · the data delta", "The claim needs two things the model didn't have", "erd-c1", [
 "C: This claim needs two things chapter three didn't have, and now they arrive, marked new.", P,
 "C: A version on driver state: the compare in compare-and-set.", P,
 "C: And a city lease table: city ID, epoch, leader ID. It mirrors the etcd leader lease so the database itself can fence a deposed leader."],
 cap="Data delta, challenge 1: driver_state.version and the city_lease table")

api_build("Challenge 1 of 6 · the API delta", "The offer carries the version it claimed", "StreamDriver offers", [
  ("message Offer {\n  string ride_id = 1; ...", (), "old"),
  ("  int64 driver_version = 4;", ("S1",)),
  ("}\nmessage Accept {\n  string ride_id = 1;", (), "old"),
  ("  int64 driver_version = 2;", ("S1",)),
  ("}", (), "old")], [
 "C: And the contract changes by one field in two messages.", P,
 "C: The offer carries the driver version the claim produced, nineteen.", P,
 f"C: The accept echoes it back. An accept for a claim that has since been superseded doesn't match the row's version, and is rejected. Same {ps('S1')}, enforced at the edge."],
 label="protobuf", lang="pseudo", delta=True)

S(tech(**ST.tech("match")), ST.say("match"))
S(tech(**ST.tech("trips")), ST.say("trips"))

push("The PostgreSQL primary for that region fails over in the middle of New Year's Eve. What happens to claims in flight?")
S(plain("Challenge 1 of 6 · one level deeper", "Synchronous cross-zone standby: pause for seconds, never double-assign", cards(
  ("grn", "Synchronous standby", "Every claim commits to a synchronous standby in a second zone before returning 1 row to the matcher."),
  ("amb", "10–30 s promotion pause", "During failover, claims fail closed; pending requests stay in the matcher's batch and retry."),
  ("red", "Honest trade-off", "Matching in that region pauses for 10–30 s so that double assignment stays at zero."), cols=3)), [
 P, "C: The regional PostgreSQL uses a synchronous cross-zone standby, so promotion never forgets a committed claim. That's exactly what R1's Redis could not promise.", P,
 "C: During the ten to thirty seconds of promotion, claims fail closed and requests wait in the matcher's batch.", P,
 f"C: Matching pauses briefly so {ps('S1')} is never broken."])

say_slide([
 "<b>The index can be stale</b>; the claim can never be wrong",
 "<b>A Redis lock fails on failover; stateless CAS is safe but contended</b>",
 "<b>One writer per city + one fenced conditional UPDATE</b> on available, version, epoch"], [
 "[+]", "V: If asked, I'd say: the location index can be four seconds stale, but the claim can never be wrong.",
 "[+]", "V: A Redis lock loses claims on failover. Stateless pods with a conditional update are safe, but at fifteen collisions per hot cell per tick they retry past the budget.",
 "[+]", "V: So: keep their compare-and-set, add one matcher per city under an etcd lease, and fence it with the epoch in the same update, on a synchronous standby.",
 "[pause: 1.0]",
 "N: That fix creates the next question: we claimed the driver. What if their phone dies and never answers?"])

# ───────── Challenge 2 · the driver who vanishes ─────────
challenge(2, T, "The driver who vanishes", "A driver accepts the offer, drives into a tunnel five seconds later, and their phone crashes. What happens to the rider, and what happens to that driver's row in your database?",
          ["N: Challenge two is the second half of the crux: a claim without a lease is a resource leak."])

S(trace("Challenge 2 of 6 · the trace", "A trip nobody is driving, and a driver leaked from the pool", [
  ("18:02:00", "driver d-42 accepts offer o-901; trip t-5512 moves to accepted"),
  ("18:02:05", "d-42's phone crashes inside a tunnel; the gRPC stream goes silent"),
  ("18:02:05 → 18:09", B("the rider stares at a frozen car icon for seven minutes")),
  ("18:09:10", B("the rider cancels angry; d-42 reboots at 18:15 still stuck in state='on_trip'"))],
  hedge=("Two leaks at once", "The rider waits minutes for a ghost car, and the driver row stays locked until a human or a cron job cleans it up.")), [
 "C: Trace what happens without leases.", P,
 "C: Driver d-forty-two accepts offer o-nine-oh-one, and trip t-fifty-five-twelve starts.", P,
 "C: Five seconds later the phone crashes in a tunnel.", P,
 "C: The rider watches a frozen car icon for seven minutes.", P,
 "C: The rider cancels angry, and when the phone reboots, the driver is still marked on a trip.", P,
 "C: Two leaks: a stranded rider and a leaked driver."])

stage("C4 level 3 · inside the Matcher", "Six components inside the Matcher container", "comp-match", [
 "C: Open the matcher's C4 component view once in full.", P,
 "C: Requests arrive from the ride API into a batcher and a candidate finder that queries the location index.", P,
 "C: An ETA ranker calls routing and feeds a batch assigner that solves min-cost matching.", P,
 "C: The fenced claimer executes the conditional UPDATE in the trip store.", P,
 "C: And the offer manager pushes offers through the gateway and enforces timers and leases."],
 cap="C4 component view: inside the Matcher (shown whole before zooming)")

zoom("Challenge 2 of 6 · the break", "A claim without a heartbeat lease locks the driver forever", "vanish-break",
     strip(("case", "Naive answer", "“Wait for the driver to arrive, or let the rider tap cancel if the car doesn't move.”"),
           ("case", "Break", "The offer manager has no expiry after accept: a dead phone strands the rider and leaks the driver row.")), [
 "C: Zoom into the claimer and the offer manager.", P,
 "C: The offer manager is marked breaks.", P,
 "C: The naive answer is to let the rider cancel.", P,
 f"C: Without a post-accept timer, a dead phone strands the rider and wedges the driver row, breaking {ps('L2')}."],
 q=True, red=True, cap="C4 component zoom: the Offer manager lacks a post-accept lease")

mech_slide(2, 5, "Time-bounded offer and heartbeat leases", pid("L2") + " and " + pid("S2"),
           "Every offer expires in 15 s; every accepted trip holds a 30 s lease renewed by the driver stream's 4 s reports; every accept is idempotent on offer_id.",
           "Drivers wedged in offered or accepted forever; a retried accept creating two trips.",
           "Choosing the lease window (false releases in long tunnels vs rider wait); background lease sweeping.", [
 "C: Mechanism two: time-bounded leases and idempotent accepts.", P,
 f"C: It protects {ps('L2')} and {ps('S2')}.", P,
 "C: An offer expires in fifteen seconds. Once accepted, the trip holds a thirty-second lease renewed by every four-second coordinate report on the driver's stream. And accept carries the offer ID and version so retries are idempotent.", P,
 "C: That rules out ghost drivers and duplicate accepts.", P,
 "C: It costs tuning the lease window between tunnel drops and rider wait time."], part="Mechanism")

stage("Mechanism 2 · at protocol level", "A 30 s lease lapses when heartbeats stop, re-matching the rider", "seq-vanish", [
 "C: Walk the recovery sequence.", P,
 "C: Driver d-forty-two accepts offer o-nine-oh-one at version nineteen.", P,
 "C: The rider is told d-forty-two is four minutes away.", P,
 "C: The phone crashes in a tunnel; heartbeats stop.", P,
 "C: Thirty seconds pass without a renewal in the offer manager.", P,
 "C: The offer manager expires the lease: d-forty-two becomes unavailable at version twenty, and the trip returns to matching.", P,
 "C: The rider is re-matched at the front of the next two-second batch automatically."],
 cap="Heartbeat lease recovery: 30 s of silence frees the trip and re-matches the rider at the front of the batch")

zoom("Challenge 2 of 6 · the fix", "15 s offer expiry, 30 s heartbeat lease, idempotent accept", "vanish-fix",
     strip(("fixb", "Mechanism", "Offer row expires at +15 s. On accept: <code>lease_until = now() + 30 s</code>, bumped by every 4 s gRPC report. Accept checks <code>offer_id</code> and <code>version</code>."),
           ("whyb", "Covers, and does not", "App crashes, dead batteries, ignored offers, retried accepts. Not a connected phone sitting parked at a coffee shop: progress checks handle that.")) + rejl(*ST.rej(2)), [
 "C: On the matcher zoom, the offer manager is marked fixed.", P, "C: The offer manager.", P,
 "C: Offers expire at fifteen seconds; accepted trips hold a thirty-second lease renewed by four-second stream reports; accepts verify offer ID and row version.", P,
 "C: That covers dead phones, tunnels, ignored offers and duplicate accepts. A connected phone sitting parked is handled by a separate GPS-progress check.", P,
 "C: Rejected: a long fixed offer timeout. It either leaves riders waiting minutes or steals trips from slow drivers; only a heartbeat lease tells the two apart."],
 cap="C4 component zoom: Offer manager fixed with 15 s offer timer and 30 s stream heartbeat lease")

S(plain("Challenge 2 of 6 · choosing the lease number", "30 seconds balances two opposite errors", table(["Heartbeat lease", "Cost to rider when phone dies", "False release in a tunnel or lift"], [
  ["10 s (2 missed reports)", "only 10 s before re-match", "frequent: short underpasses and cell handoffs drop 2 packets"],
  ("pick", ["<b>30 s (7 missed reports)</b>", "<b>30 s wait, then auto re-match</b>", "<b>rare: only long tunnels; reconnecting app is told cleanly</b>"]),
  ["120 s (30 missed reports)", "2 full minutes watching a ghost car", "almost never, at the rider's expense"]], "bt sm") +
  line("30 s is an initial target; set it from the p99.5 inter-arrival gap of driver stream heartbeats per city.", "a")), [
 "C: Why thirty seconds? Two opposite errors.", P,
 "C: Ten seconds costs the rider only ten seconds, but every short underpass drops two packets and falsely releases willing drivers.", P,
 "C: Thirty seconds — seven missed reports — bounds rider wait to half a minute while surviving normal tunnels.", P,
 "C: Two minutes eliminates false releases at the rider's expense.", P,
 "C: Thirty seconds is our initial target, tuned from each city's heartbeat gap distribution."])

stage("Challenge 2 of 6 · the data delta", "An offer becomes its own row; a trip gets a lease", "erd-c2", [
 "C: The data model grows again, because of this failure.", P,
 "C: An offer becomes its own table: offer ID, the trip, the driver, when it expires, and its outcome. A ride can now be offered to several drivers in turn, so we need to tell those offers apart, and a fifteen-second expiry needs a place to live.", P,
 "C: And driver state gets lease-until: the thirty-second heartbeat lease, renewed by every report."],
 cap="Data delta, challenge 2: the offer table and driver_state.lease_until")

api_build("Challenge 2 of 6 · the API delta", "Accept names the offer, and the offer says when it dies", "StreamDriver offers", [
  ("message Offer {\n  string ride_id = 1; ...", (), "old"),
  ("  string offer_id = 5;\n  Timestamp expires_at = 6;", ("L2",)),
  ("}\nmessage Accept {", (), "old"),
  ("  string offer_id = 3;", ("S2",)),
  ("  int64 driver_version = 2;\n}", (), "old")], [
 "C: And the contract changes once more.", P,
 f"C: The offer gets an ID and an expiry, so the phone can show the countdown and the server can release the driver at fifteen seconds. That's {ps('L2')}.", P,
 f"C: Accept now names the offer, not the ride. An accept for an expired offer, or a second accept of the same offer, changes nothing: {ps('S2')}."],
 label="protobuf", lang="pseudo", delta=True)

S(dia("Challenge 2 of 6 · the lifecycle, with its timers", "Every state now has a timer or an event that exits it", "state-trip",
      cap="The ride and driver-claim state machine after challenge 2: every non-terminal state has a bounded lease"), [
 "C: Chapter three's lifecycle, now with the timers this challenge added.", P,
 "C: A request starts in matching, inside its city's two-second batch.", "[+2]",
 "C: A fenced claim moves it to offered with a fifteen-second timer.", "[+2]",
 "C: Accepting moves it to accepted under a thirty-second lease renewed by four-second stream heartbeats.", "[+2]",
 "C: Arrival at pickup enters on trip and hands off to trip lifecycle.", "[+3]",
 "C: At the bottom, the two recovery loops: an unanswered or declined offer expires after fifteen seconds, frees the driver, and returns to matching.", "[+3]",
 "C: And thirty seconds of silence from an accepted driver lapses the lease, marks the ghost driver unavailable, and puts the rider at the front of the next batch."])

S(tech(**ST.tech("gw")), ST.say("gw"))

push("The driver's phone exits the tunnel after 40 seconds and sends: 'I'm still on trip t-5512, heading to pickup.' What happens?")
S(plain("Challenge 2 of 6 · one level deeper", "The store's version wins; the phone is told, never argued with", cards(
  ("grn", "Version mismatch on reconnect", "The phone reconnects claiming trip t-5512 at version 19; the store holds version 20 (reassigned to another driver)."),
  ("amb", "Clean state reset", "The gateway sends a TripReassigned event; the driver app clears the trip screen and transitions back to available at version 21."), cols=2)), [
 P, "C: The reconnecting phone claims trip t-fifty-five-twelve at version nineteen, while the store is already at version twenty.", P,
 "C: The store wins: the gateway pushes trip-reassigned, the app clears the stale screen, and the driver returns to available."])

say_slide([
 "<b>Every claim is a lease</b>: 15 s to accept, 30 s renewed by stream heartbeats",
 "<b>Idempotent accept</b> on <code>offer_id</code> and <code>driver_version</code>",
 "<b>A late phone loses to the row version</b> and resets cleanly"], [
 "[+]", "V: If asked, I'd say: every claim is a lease — fifteen seconds to accept, then thirty seconds renewed by four-second stream reports.",
 "[+]", "V: Accepts are idempotent on offer ID and row version,",
 "[+]", "V: and a phone that vanishes for thirty seconds is released and fenced by the row version when it returns.",
 "[pause: 1.0]",
 "N: That fix creates the next question: how does the location index find the right twenty candidates across boundaries and dense downtown cells?"])

# ───────── Challenge 3 · boundaries and hot cells ─────────
challenge(3, T, "Boundaries and hot cells", "Two geometry failures: at 7 a.m. in a suburb, the nearest driver is 50 metres away across a cell boundary and your cell lookup misses them. At 6 p.m. downtown, one cell holds 3,000 drivers. How does your index handle both?",
          ["N: Challenge three opens the geospatial index: cell boundaries at one extreme, hot downtown cells at the other."])

S(trace("Challenge 3 of 6 · the trace", "Too few drivers in one cell, then too many in another", [
  ("07:15 suburb", "pickup lands 20 m inside cell A (0 drivers); cell B across the street holds driver d-19 at 50 m"),
  ("07:15 suburb", B("single-cell lookup returns 0 drivers → false 'no drivers available'")),
  ("18:00 downtown", "pickup lands in Midtown cell C holding 3,000 active drivers"),
  ("18:00 downtown", B("query returns all 3,000 drivers → 3,000 routing pairs per request"))],
  hedge=("One fixed cell query fails both", "A single cell misses the car across the street, while a coarse cell downtown floods the ranker.")), [
 "C: Trace both extremes.", P,
 "C: Seven-fifteen in a suburb: a pickup lands twenty metres inside empty cell A, while driver d-nineteen sits fifty metres away in cell B.", P,
 "C: A single-cell lookup returns zero drivers.", P,
 "C: Six p.m. downtown: a pickup lands in cell C holding three thousand drivers.", P,
 "C: Returning all three thousand floods the ranker.", P,
 "C: One fixed cell lookup fails both."])

stage("C4 level 3 · inside the Location index", "Six components inside each city's in-memory Location index shard", "comp-geo", [
 "C: Open the location index's C4 component view once in full.", P,
 "C: Four-second updates from the gateway pass through an ingest gate and an H3 mapper.", P,
 "C: Two in-memory hash tables hold the state: the driver table and the cell table.", P,
 "C: An expiry sweeper evicts drivers silent over twelve seconds.", P,
 "C: And the k-ring reader serves candidate shortlists to the matcher."],
 cap="C4 component view: inside the Location index (in-memory per city shard)")

zoom("Challenge 3 of 6 · the break", "A single-cell lookup misses neighbours and drowns in dense cells", "cell-break",
     strip(("case", "Naive answer", "“Hash (lat, lng) to one geohash prefix or cell ID and return the drivers in that bucket.”"),
           ("case", "Break", "A point near a cell edge ignores adjacent cells, and a fixed coarse bucket returns 3,000 drivers downtown.")), [
 "C: Zoom into the mapper, the cell table, and the k-ring reader.", P,
 "C: The k-ring reader is marked breaks.", P,
 "C: Hashing into one cell bucket misses the car fifty metres across the border,", P,
 f"C: and returns three thousand cars in Midtown, breaking {ps('L1')}."],
 q=True, red=True, cap="C4 component zoom: a single-cell query fails on boundaries and hot cells")

mech_slide(3, 5, "Equidistant hexagonal k-rings + hot-cell splitting", pid("L1"),
           "Index drivers in H3 resolution-8 hexagons (6 equidistant neighbours); expand k-rings (k = 1, 2, 3) until 20 candidates; dual-index cells over 300 drivers at resolution 9.",
           "Missing a driver across a cell border; scanning thousands of drivers in a dense downtown cell.",
           "19 map lookups for a k = 2 ring; maintaining a second resolution-9 map entry for hot cells.", [
 "C: Mechanism three: H3 hexagonal k-rings with hot-cell splitting.", P,
 f"C: It protects {ps('L1')}.", P,
 "C: Every point maps to an H3 resolution-eight hexagon with six equidistant neighbours. Queries always include ring one and expand out to ring three until they find twenty drivers; cells over three hundred drivers are dual-indexed at resolution nine.", P,
 "C: That rules out boundary blindness and three-thousand-driver scans.", P,
 "C: It costs nineteen hash-map lookups per query and a second map entry in hot cells."], part="Mechanism")

S(dia("Mechanism 3 · drawn", "Ring 0 + Ring 1 (6) + Ring 2 (12) = 19 hash-map lookups", "kring",
      chip=chips("H3 res 8 ≈ 0.74 km²", "19 cells ≈ 14 km²", "res 9 ≈ 0.1 km²"), cap="H3 k-ring lookup: the green driver 50 m away in the adjacent cell is always found in Ring 1"), [
 "C: Drawn: the pickup in ring zero, six neighbours in ring one, twelve in ring two — nineteen cells covering fourteen square kilometres.",
 "C: The green driver fifty metres away across the cell boundary is always caught in ring one, and because each H3 ID is a sixty-four-bit integer, the whole query is nineteen map lookups."])

S(plain("Challenge 3 of 6 · choosing the cell system", "Four ways to cut the map, one picked", table(["Spatial index", "Cell shape", "Neighbours", "Trade-off for moving drivers"], [
  ["Geohash", "rectangles, base-32 prefix", "8 (4 edge, 4 corner at √2 ×)", "points 50 m apart across a meridian share no prefix; distorts at high latitude"],
  ["Quadtree", "squares, split dynamically", "tree walk across branches", "1.25 M moving points/s constantly rebalance and lock the tree"],
  ["Hilbert cube-quads", "quads on a cube, Hilbert curve", "8 (corners further than edges)", "fast range scans, but cell area varies ~2 × across the cube face"],
  ("pick", ["<b>Uber H3</b>", "<b>hexagons, 16 resolutions</b>", "<b>6, all equidistant</b>", "<b>children don't nest strictly inside parents — irrelevant for point lookup</b>"])], "bt xs mx")), [
 "C: Compare the four spatial indexes.", P,
 "C: Geohash rectangles share no prefix across prime meridians and distort with latitude.", P,
 "C: A dynamic quadtree constantly locks and rebalances under one point two five million moving updates a second.", P,
 "C: Spherical cube-quads along a Hilbert curve are great for range scans, but cell area still varies by two times.", P,
 "C: H3 hexagons have six equidistant neighbours, so a ring is a true circle."])

zoom("Challenge 3 of 6 · the fix", "Expanding k-rings for suburbs; H3 res-9 split for downtown", "cell-fix",
     strip(("fixb", "Mechanism", "Cell table maintains res 8 (0.74 km²) and, when <code>len(cell) > 300</code>, res 9 (0.1 km²). Query expands <code>k = 1 → 2 → 3</code> until ≥ 20 available drivers, then sorts by haversine."),
           ("whyb", "Covers, and does not", "Cell boundaries and downtown density spikes. Not rivers or one-way bridges: road ETA in Challenge 5 solves that.")) + rejl(*ST.rej(3)), [
 "C: On the location index zoom, the cell table and k-ring reader are marked fixed.", P,
 "C: The cell table,", P, "C: and the k-ring reader.", P,
 "C: Cells over three hundred drivers populate resolution-nine child cells; sparse queries expand k from one to three until twenty candidates are found, then sort by haversine.", P,
 "C: That covers boundaries and density; Challenge 5 handles rivers and bridges.", P,
 "C: Rejected: geohash prefixes alone. Neighbours across a boundary share no prefix, and cells distort with latitude."],
 cap="C4 component zoom: Cell table and k-ring reader fixed with expanding rings and res-9 hot-cell splits")

S(plain("Challenge 3 of 6 · the k-ring query, as pseudocode", "Expand rings until 20 candidates; finer cells where crowded",
  pseudo("def shortlist(pickup, limit=20):\n    res = 9 if is_hot(h3(pickup, 8)) else 8\n    origin = h3(pickup, res)\n    cands = []\n    for k in (0, 1, 2, 3):          # ring k only\n        for cell in h3_ring(origin, k):\n            cands.extend(cells[res][cell])\n        if len(cands) >= limit and k >= 1:\n            break                   # include k=1\n    return top_k_haversine(cands, pickup, limit)", hl=(2, 5, 8))), [
 "C: In pseudocode: line two switches to resolution nine in a hot cell. Line five expands ring zero through ring three, and line eight always includes ring one before sorting the top twenty by haversine."])

stage("Challenge 3 of 6 · the data delta", "The position entry gets a second, finer cell", "erd-c3", [
 "C: One column follows from this fix.", P,
 "C: The in-memory position entry gets cell nine: the resolution-nine cell, filled only for drivers in a cell over three hundred."],
 cap="Data delta, challenge 3: driver_pos.cell9 for hot cells")

push("A stadium concert lets out: 20,000 riders in one cell tap request at once, and there are only 400 drivers within 5 kilometres.")
S(plain("Challenge 3 of 6 · one level deeper", "When demand exceeds supply 50 ×, it is a queue and pricing problem", cards(
  ("grn", "Pickup-zone FIFO queue", "Requests in a saturated event cell enter an explicit virtual queue ordered by request time, matched as cars enter the zone."),
  ("amb", "Supply & surge signal", "Emit cell supply-demand ratio to the pricing service to trigger surge and guide empty drivers toward the stadium."),
  ("red", "Honest wait estimate", "Show the rider their queue position and a 15–25 min wait up front instead of timing out after 5 s."), cols=3)), [
 P, "C: Requests in a saturated event cell join a pickup-zone FIFO queue.", P,
 "C: The matcher publishes the cell's supply-demand ratio to pricing to trigger surge and attract drivers.", P,
 "C: And the app shows an honest wait time instead of timing out."])

say_slide([
 "<b>H3 hexagons</b> give 6 equidistant neighbours; a radius is 19 map lookups",
 "<b>Always include Ring 1</b>, and expand <code>k = 1 → 2 → 3</code> in sparse suburbs",
 "<b>Split cells > 300 drivers to H3 res 9</b> so downtown scans stay small"], [
 "[+]", "V: If asked, I'd say: H3 hexagons give six equidistant neighbours, turning a two-kilometre search into nineteen map lookups.",
 "[+]", "V: Every query includes at least ring one and expands to ring three in suburbs,",
 "[+]", "V: while cells over three hundred drivers split to resolution nine.",
 "[pause: 1.0]",
 "N: That fix creates the next question: this H3 index lives in volatile RAM. What happens when a shard crashes?"])

# ───────── Challenge 4 · a location shard dies ─────────
challenge(4, T, "A location shard dies", "Your location index lives only in memory. The shard for a major city crashes with 50,000 active drivers on it. What breaks, for how long, and what happens when a phone flushes an old buffered GPS fix right after?",
          ["N: Challenge four tests whether you treat locations as true soft state."])

S(trace("Challenge 4 of 6 · the trace", "Four seconds of an empty shard, then a 30-second-old buffered packet", [
  ("18:00:00.0", "city 12's index shard crashes; 50,000 drivers disappear from RAM"),
  ("18:00:00.4", "gateway pods switch routing to a fresh city-12 shard (0 drivers)"),
  ("18:00:04.0", "every online driver has sent their next 4 s report → shard is 100 % refilled"),
  ("18:00:04.3", B("driver d-42's phone flushes a buffered fix from 17:59:34 (seq 4805) after seq 4812"))],
  hedge=("Two distinct hazards", "Surviving the 4-second refill window without false 'no drivers', and stopping an old packet from teleporting a car backwards.")), [
 "C: Trace the crash.", P,
 "C: At eighteen hundred, city twelve's shard crashes with fifty thousand drivers in RAM.", P,
 "C: The gateway switches to an empty standby shard.", P,
 "C: Within four seconds every online driver reports once and refills the shard.", P,
 "C: Then at four point three seconds, a phone flushes a buffered packet from thirty seconds ago, sequence four thousand eight hundred and five, after sequence four thousand eight hundred and twelve.", P,
 "C: Two hazards: the four-second refill window, and out-of-order packets."])

zoom("Challenge 4 of 6 · the break", "Volatile RAM loses the table, and blind overwrites accept stale packets", "shard-break",
     strip(("case", "Naive answer", "“Add synchronous replication or a disk write-ahead log to the location index.”"),
           ("case", "Break", "Sync replication doubles 1.25 M writes/s to save data that is stale in 4 s, and still lets a late packet overwrite a newer one.")), [
 "C: Zoom into the ingest gate, driver table, and expiry sweeper.", P,
 "C: The driver table is marked breaks.", P,
 "C: Replicating the index synchronously doubles one point two five million writes a second for data that expires in four seconds,", P,
 "C: and still lets an old buffered packet overwrite a fresh one."],
 q=True, red=True, cap="C4 component zoom: Driver table lost on crash; naive replication wastes 1.25 M writes/s")

mech_slide(4, 5, "Soft state: refill from reports, monotonic seq, silence TTL", pid("L3") + " and " + pid("L1"),
           "Treat the index as soft state: refill a crashed shard from the next 4 s of driver streams, reject any update with seq <= cur.seq, and evict drivers silent > 12 s.",
           "Doubling 1.25 M writes/s for synchronous replication; buffered old GPS fixes teleporting a driver backwards; ghost cars staying indexed.",
           "A 4 s cold-refill window on shard crash (or 1 async warm standby for top cities).", [
 "C: Mechanism four: soft state with monotonic sequence numbers and silence expiry.", P,
 f"C: It protects {ps('L3')} and {ps('L1')}.", P,
 "C: A new shard starts empty and refills from the next four seconds of driver reports. The ingest gate drops any report whose sequence number is not newer than stored, and the sweeper evicts drivers silent over twelve seconds.", P,
 "C: That rules out synchronous replication cost, backwards GPS jumps, and ghost cars.", P,
 "C: It costs a four-second cold-refill window."], part="Mechanism")

zoom("Challenge 4 of 6 · the fix", "Drop older sequence numbers; expire after 12 s; refill in 4 s", "shard-fix",
     strip(("fixb", "Mechanism", "Ingest gate enforces <code>seq > cur.seq</code>. Expiry sweeper evicts <code>now - seen_at > 12 s</code>. Replacement shard refills from the next 4 s of gRPC reports."),
           ("whyb", "Covers, and does not", "Shard crashes, out-of-order mobile packets, dead phones. Not historical breadcrumbs for analytics: the batched Kafka location log owns history.")) + rejl(*ST.rej(4)), [
 "C: On the zoom, the ingest gate and expiry sweeper are marked fixed.", P,
 "C: The ingest gate,", P, "C: and the expiry sweeper.", P,
 "C: Ingest enforces monotonic sequence numbers, the sweeper evicts silence after twelve seconds, and a crashed shard refills from live streams in four seconds.", P,
 "C: Historical breadcrumbs go to Kafka in one-second batches off the hot path.", P,
 "C: Rejected: replicating the index synchronously. It doubles 1.25 million writes a second to protect coordinates that are stale in four seconds."],
 cap="C4 component zoom: Ingest gate enforces monotonic seq; Expiry sweeper evicts silent drivers after 12 s")

S(plain("Challenge 4 of 6 · what replication would cost", "Don't pay database prices for 4-second soft state", table(["Strategy", "Extra write load", "Recovery window", "Verdict"], [
  ["Synchronous replica / WAL", "+1.25 M writes/s on the hot path", "0 s", "no — pays durable-DB cost for 4 s soft state"],
  ["Async warm standby (top 20 cities)", "+250 k writes/s off the hot path", "< 0.5 s", "yes for mega-cities on New Year's Eve"],
  ("pick", ["<b>Cold refill from 4 s driver stream</b>", "<b>0 extra writes</b>", "<b>≤ 4 s (1 report interval)</b>", "<b>default for every city shard</b>"])], "bt sm")), [
 "C: Compare the three recovery strategies.", P,
 "C: Synchronous replication adds one point two five million writes a second on the hot path. No.", P,
 "C: An asynchronous warm standby off the hot path is worth running for the top twenty mega-cities.", P,
 "C: Cold refill from the four-second stream costs zero extra writes and is our default everywhere else."])

S(plain("Challenge 4 of 6 · ingest and expiry, as pseudocode", "Latest sequence wins; cell move is atomic in shard memory",
  pseudo("def on_location(d, lat, lng, seq, now):\n    cur = drivers.get(d)\n    if cur and seq <= cur.seq: return   # old fix: drop\n    c8, c9 = h3(lat, lng, 8), h3(lat, lng, 9)\n    if cur and cur.c8 != c8:\n        cells[8][cur.c8].discard(d)\n    cells[8][c8].add(d)\n    if len(cells[8][c8]) > 300: cells[9][c9].add(d)\n    drivers[d] = Entry(c8, c9, lat, lng, seq, now)", hl=(3, 6, 9))), [
 "C: In pseudocode: line three drops any packet whose sequence number is not newer. Lines six through nine move the driver between H3 cells in memory with no WAL and no disk I/O."])

stage("Challenge 4 of 6 · the data delta", "The position entry gets a sequence number", "erd-c4", [
 "C: And the data model gets the column this challenge needs.", P,
 "C: Seq on the in-memory position entry: the last sequence number accepted, so an older buffered fix is dropped."],
 cap="Data delta, challenge 4: driver_pos.seq")

api_build("Challenge 4 of 6 · the API delta", "The report carries a per-driver sequence number", "StreamDriver reports", [
  ("message LocationReport {\n  double lat = 1;\n  double lng = 2;\n  int64 ts_ms = 3;", (), "old"),
  ("  int64 seq = 4;", ("L3",)),
  ("}", (), "old")], [
 "C: And the report gains one field, marked new.", P,
 f"C: A sequence number, incremented by the phone on every fix. The ingest gate keeps a report only if its sequence is newer than the stored one. That's {ps('L3')}: only recent, in-order positions."],
 label="protobuf", lang="pseudo", delta=True)

S(tech(**ST.tech("log")), ST.say("log"))

push("Four seconds of an empty shard in New Year's Eve Manhattan means 8,000 riders get told 'no drivers available' during the refill.")
S(plain("Challenge 4 of 6 · one level deeper", "Hold the batch one extra tick during refill; warm standby for top cities", cards(
  ("grn", "Refill grace tick in Matcher", "When a shard's uptime is < 5 s, the city matcher holds its 2 s batch for one extra tick (4 s total) instead of returning 'no drivers'."),
  ("amb", "Async warm standby for Tier-1 cities", "The 20 largest cities tee location streams to a passive standby shard in a second zone, already warm on failover."),
  ("red", "Honest limit", "A smaller city that loses a shard adds 2 s of match latency for one 4 s window — still inside our 5 s p95 budget."), cols=3)), [
 P, "C: When a shard's uptime is under five seconds, the city matcher holds its batch one extra two-second tick instead of returning false no-driver answers.", P,
 "C: The top twenty cities keep an async warm standby subscribed to the gateway stream.", P,
 "C: Small cities refill cold, adding two seconds of wait for one four-second window."])

say_slide([
 "<b>Live location is soft state</b>: stale in 4 s, so never synchronously replicated",
 "<b>Monotonic <code>seq</code></b> drops out-of-order buffered GPS fixes; <b>12 s TTL</b> evicts silence",
 "<b>Matcher waits one extra tick</b> while a restarted shard refills"], [
 "[+]", "V: If asked, I'd say: live location is four-second soft state, so we never replicate it synchronously.",
 "[+]", "V: A crashed shard refills from the next four seconds of reports, monotonic sequence numbers drop old buffered fixes, and a twelve-second TTL evicts silent phones.",
 "[+]", "V: Holding the matcher batch one extra tick hides the refill window.",
 "[pause: 1.0]",
 "N: That fix creates the next question: we have twenty fresh candidates by straight-line distance. What if the closest one is across a river?"])

# ───────── Challenge 5 · nearest is not closest (road ETA + batch assignment) ─────────
challenge(5, T, "Nearest is not closest", "The nearest driver by straight line is 200 metres away — across a river with the nearest bridge two kilometres upstream. And at rush hour, matching riders one by one leaves half the block with ten-minute waits. What do you change?",
          ["N: Challenge five separates a good answer from an exceptional one: road-network ETA and windowed bipartite batch matching."])

S(trace("Challenge 5 of 6 · the trace", "200 metres across a river, and greedy matching steals the wrong car", [
  ("18:00:00.1", "r-77 (west bank) asks; d-42 is 200 m across the river, d-51 is 900 m on west bank"),
  ("18:00:00.1", B("straight-line greedy gives d-42 to r-77 → 12 min via bridge (d-51 was 4 min)")),
  ("18:00:00.8", "r-78 (east bank, 2 min from d-42) requests 700 ms later"),
  ("18:00:00.8", B("d-42 is gone → r-78 gets d-51 across bridge (11 min): 23 min total vs 6 min"))],
  hedge=("Two mistakes", "Haversine ignores rivers, and greedy matching commits before seeing the request 700 ms later.")), [
 "C: Trace how straight-line greedy matching gets both riders wrong.", P,
 "C: Rider r-seventy-seven on the west bank requests; d-forty-two is two hundred metres across the river, d-fifty-one is nine hundred metres away on the same bank.", P,
 "C: Straight-line greedy sends d-forty-two across the bridge: twelve minutes instead of four.", P,
 "C: Seven hundred milliseconds later, r-seventy-eight on the east bank requests, two minutes from d-forty-two.", P,
 "C: With d-forty-two gone, r-seventy-eight gets d-fifty-one across the bridge: twenty-three minutes total wait instead of six.", P,
 "C: Haversine ignores rivers, and greedy matching ignores requests arriving half a second later."])

zoom("Challenge 5 of 6 · the break", "Distance ranking and per-request greedy assignment", "eta-break",
     strip(("case", "Naive answer", "“Take the top driver by haversine distance as each request arrives.”"),
           ("case", "Break", "Candidate finder ranks by straight line across rivers, and a one-at-a-time assigner steals cars from neighboring riders.")), [
 "C: Inside the matcher, look at the candidate finder and the assigner.", P,
 "C: The candidate finder,", P, "C: and the assigner are marked breaks.", P,
 "C: Straight line ignores road topology,", P,
 "C: and greedy one-by-one matching steals cars from neighbouring requests."],
 q=True, red=True, cap="C4 component zoom: straight-line candidate ranking and greedy one-by-one assignment")

mech_slide(5, 5, "Haversine shortlist → road ETA matrix → 2 s min-cost batch", pid("L1"),
           "Every 2 s tick: shortlist 20 drivers per request by H3 haversine, fetch one cached road-ETA matrix, and solve min-cost bipartite matching.",
           "Cross-river assignments; greedy first-come matches that inflate city-wide pickup ETAs.",
           "Up to 2 s batch wait; 42,000 ETA pairs/s (cached 30 s by H3 cell pair); 300 ms routing timeout.", [
 "C: Mechanism five: a three-stage funnel every two-second tick.", P,
 f"C: It protects {ps('L1')} and cuts city-wide wait times.", P,
 "C: Shortlist twenty drivers per request by H3 haversine, fetch one batched road-ETA matrix cached by H3 cell pair for thirty seconds, and solve min-cost bipartite matching over the batch before claiming.", P,
 "C: That rules out cross-river picks and greedy theft.", P,
 "C: It costs up to two seconds of batch window wait and an external RPC capped at three hundred milliseconds."], part="Mechanism")

stage("Challenge 5 of 6 · the C4 delta", "V3 connects the Matcher to the external Routing / ETA service", "v3", [
 "C: On the container view, version three adds the external routing and ETA connection.", P,
 "C: Once per two-second tick, the city matcher calls routing for the road travel-time matrix over its shortlist."],
 vtag="V3", cap="V3: Matcher calls external Routing / ETA for batched road-network travel times")

zoom("Challenge 5 of 6 · the fix, one level down", "2 s batch window, cell-cached ETA matrix, min-cost bipartite solver", "eta-fix",
     strip(("fixb", "Mechanism", "Batcher holds requests up to 2 s (0.5 s off-peak). ETA ranker checks a 30 s cell-pair cache, asks Routing for misses (300 ms cap). Batch assigner solves min-cost bipartite matching."),
           ("whyb", "Covers, and does not", "Rivers, one-way streets, highway ramps, and concurrent nearby riders. Not future requests arriving after the 2 s tick closes.")) + rejl(*ST.rej(5)), [
 "C: On the matcher zoom, three components are marked fixed.", P,
 "C: The batcher,", P, "C: the ETA ranker,", P, "C: and the batch assigner.", P,
 "C: Caching ETA by H3 resolution-nine cell pair for thirty seconds removes most repeat routing calls downtown. And the solve stays small: with twenty candidates per request, even the New Year's Eve tick of four thousand two hundred requests is a sparse graph of eighty-four thousand edges, split into independent neighbourhood clusters and solved in milliseconds.", P,
 "C: It covers rivers, one-ways and concurrent riders in the two-second window.", P,
 "C: Rejected: straight-line distance and greedy first-come matching. A river turns two hundred metres into twelve minutes, and greedy matching steals cars from the next request."],
 cap="C4 component zoom: Batcher, ETA ranker, and Batch assigner fixed")

S(plain("Challenge 5 of 6 · greedy vs batched assignment", "The river trace in numbers: 23 minutes vs 6 minutes", table(["Matching strategy", "r-77 (west bank) gets", "r-78 (east bank) gets", "Combined pickup ETA"], [
  ["Greedy, straight-line haversine", "d-42 (east bank): 12 min via bridge", "d-51 (west bank): 11 min via bridge", "<b>23 min</b> (both cross the river)"],
  ["Greedy, road-network ETA", "d-51 (west bank): 4 min", "d-42 (east bank): 2 min", "<b>6 min</b> (fails if r-77 was closer to d-42 by ETA too)"],
  ("pick", ["<b>2 s batch, min-cost on road ETA</b>", "<b>d-51 (west bank): 4 min</b>", "<b>d-42 (east bank): 2 min</b>", "<b>6 min</b> — globally optimal across the 2 s window"])], "bt sm")), [
 "C: Our river trace in numbers.", P,
 "C: Greedy by straight line sends both cars over the bridge: twenty-three minutes total.", P,
 "C: Greedy by road ETA fixes the river, but still fails whenever the first rider takes the only car near the second rider.", P,
 "C: Batched min-cost assignment on road ETA optimizes across all riders in the two-second window: six minutes total."])

S(plain("Challenge 5 of 6 · one matcher tick, as pseudocode", "Shortlist, cached ETA matrix with fallback, min-cost solve, fenced claims",
  pseudo("def run_city_tick(city, epoch):         # every 2 s\n    reqs = batcher.drain(city)\n    cands = {r: geo.top20(r.pickup) for r in reqs}\n    eta = ranker.matrix(reqs, cands, timeout_ms=300,\n                        fallback=haversine_s * 1.4)\n    pairs = min_cost_bipartite(reqs, cands, eta)\n    for r, d in pairs:\n        v = claim_sql(d.id, r.id, d.version, epoch)\n        if v: offer_mgr.send(d.id, r.id, v, ttl=15)\n        else: batcher.requeue_front(r)  # retry next", hl=(4, 6, 8))), [
 "C: One tick in ten lines: line four fetches the ETA matrix with a three-hundred-millisecond timeout and detour fallback. Line six solves min-cost bipartite matching, and line eight runs our fenced SQL claim."])

push("The external Routing / ETA service goes down for ten minutes during evening rush. Does matching stop?")
S(plain("Challenge 5 of 6 · one level deeper", "Degrade ranking to cell-pair cache + detour factor; never block the claim", cards(
  ("grn", "30 s cell-pair ETA cache first", "Hot cell pairs remain warm in the matcher's local cache; on a routing timeout, serve the last cached cell-to-cell travel time."),
  ("amb", "Haversine × city detour factor", "On a cache miss when routing is down, estimate ETA as straight-line distance × city detour factor (e.g., 1.4 × at 25 km/h), penalizing cross-river cell pairs."),
  ("red", "Mark fallback matches", "Tag fallback offers in telemetry and widen the ETA range shown to the rider; matching availability stays 99.95 %."), cols=3)), [
 P, "C: On a three-hundred-millisecond timeout, the ranker first serves warm cell-pair travel times from its local cache.", P,
 "C: On a cache miss, it uses haversine distance times the city's detour factor plus static river-crossing penalties.", P,
 f"C: Ranking degrades gently while {ps('L1')} stays up."])

say_slide([
 "<b>Distance shortlists 20</b>; road-network ETA ranks them",
 "<b>2 s batch window</b> solves min-cost bipartite matching across the city",
 "<b>300 ms routing timeout</b> degrades to cached cell pairs or haversine × detour"], [
 "[+]", "V: If asked, I'd say: straight-line distance shortlists twenty candidates; road-network ETA ranks them.",
 "[+]", "V: Every two seconds the city matcher fetches one cell-cached ETA matrix and solves min-cost bipartite matching before claiming.",
 "[+]", "V: If routing times out at three hundred milliseconds, we fall back to cached cell pairs and haversine times a detour factor.",
 "[pause: 1.0]",
 "N: That fix creates the last question: every service can return HTTP 200 while riders get no cars. How would you know it is broken?"])

# ───────── Challenge 6 · observability ("no drivers" next to idle drivers) ─────────
challenge(6, T, "“No drivers” next to idle drivers", "Riders in one city are told 'no drivers available' for fifty minutes while hundreds of drivers sit idle on the street. Every server dashboard — CPU, latency, error rate — is green. How did it happen, and how would you catch it in one minute?",
          ["N: Challenge six is observability: an empty index returns a valid HTTP 200 'no drivers' response with zero server errors."])

S(trace("Challenge 6 of 6 · the trace", "A silent forwarding bug makes idle drivers invisible", [
  ("17:40", "gateway canary deploy breaks city-ID routing for 15 % of driver streams in city 3"),
  ("17:40:12", "after 12 s of silence, those drivers expire cleanly from city 3's location index"),
  ("17:41 → 18:30", B("riders in those neighbourhoods get 'no drivers available' in 35 ms (HTTP 200, 0 errors)")),
  ("18:30", B("drivers complain on social media that their app says online with zero ride offers"))],
  hedge=("Why server metrics stayed green", "'No drivers available' is a valid business outcome, not an HTTP 500.")), [
 "C: Trace the silent failure.", P,
 "C: At seventeen-forty, a gateway deploy drops location forwarding for fifteen percent of streams in city three.", P,
 "C: Twelve seconds later those drivers expire cleanly from the index while still online on the gateway.", P,
 "C: For fifty minutes nearby riders get no-drivers-available in thirty-five milliseconds: HTTP 200, zero errors.", P,
 "C: Complaints arrive on social media first.", P,
 "C: Server error dashboards cannot see this because no-drivers is a valid 200 response."])

stage("Challenge 6 of 6 · the C4 delta", "V4 adds Probe riders: synthetic driver + rider trips in every city", "v4", [
 "C: Version four adds our final container.", P,
 "C: Probe riders: every minute in every city, a synthetic driver reports through the gateway and a synthetic rider requests thirty metres away through the ride API, asserting an offer arrives within five seconds."],
 vtag="V4", cap="V4: adds Probe riders running synthetic end-to-end match loops in every city")

S(plain("Challenge 6 of 6 · the fix, one level down", "Four signals that measure what riders and drivers actually experience", cards(
  ("grn", "1 · Synthetic probe trips", "Every minute per city: fake driver + fake rider 30 m apart; assert offer ≤ 5 s."),
  ("grn", "2 · Idle-next-to-'no' check", "Count 'no drivers' answers where the gateway shows an idle driver within 2 km."),
  ("grn", "3 · Per-pod unindexed share", "Compare each gateway pod's online drivers against the index; page if > 0.5 % missing."),
  ("grn", "4 · Continuous " + pid("S1") + " audit", "Audit driver_state and offer rows: 0 drivers on two active trips at once."), cols=2) +
  rejl(*ST.rej(6))), [
 "C: Four domain SLIs replace generic HTTP metrics.", P,
 "C: First, synthetic probe trips every minute per city.", P,
 "C: Second, counting no-driver answers where the gateway sees connected available drivers within two kilometres.", P,
 "C: Third, per-pod unindexed share: connected drivers on each gateway pod missing from the location index.", P,
 f"C: And fourth, a continuous audit of driver state verifying zero double assignments for {ps('S1')}.", P,
 "C: Rejected: watching HTTP 200 request success rate. No-drivers-available is a fast 200 response, so server dashboards stay green."])

S(plain("Challenge 6 of 6 · symptom pairs", "One metric is an alert; a pair of metrics is a diagnosis", table(["Symptom A", "Paired with Symptom B", "Root cause and immediate action"], [
  ["'No drivers' rate up in one city", "gateway shows idle drivers nearby (unindexed share > 0.5 %)", "gateway → index forwarding break: roll back or drain offending gateway pod"],
  ["'No drivers' rate up in one city", "0 idle drivers on gateway; offers accepted 100 %", "genuine demand surge (stadium/rain): trigger pricing surge, not an incident"],
  ["Offer expiry rate jumps to 40 %", "concentrated on one driver app version or carrier", "downward gRPC stream or notification bug on client: roll back app flag"],
  ["Claim CAS failures spike briefly", "city_lease epoch just incremented in etcd", "normal 5 s matcher leader failover: verify new leader settled"],
  ["Request-to-offer p95 > 4.5 s", "ETA ranker fallback counter rising", "Routing / ETA service degraded: running on haversine × detour fallback"]], "bt xs mx")), [
 "C: Pair symptoms to diagnose in seconds.", P,
 "C: No-drivers up with idle drivers on the gateway is an index forwarding break — drain the bad gateway pod.", P,
 "C: No-drivers up with zero idle drivers on the gateway is real demand — surge pricing's job.", P,
 "C: Offer expiries spiking on one app version is a client notification bug.", P,
 "C: Claim CAS failures spiking as city lease epoch increments is a normal leader failover.", P,
 "C: And time-to-offer rising with the ETA fallback counter means routing is timing out."])

push("Your synthetic probe trip passes every minute in city 3, yet 15 % of real riders still get 'no drivers available'. How?")
S(plain("Challenge 6 of 6 · one level deeper", "Probes test one path; passive conservation checks cover 100 % of pods and cells", cards(
  ("grn", "Why the single probe passed", "The probe driver connected to one of the 85 % healthy gateway pods, while canary pod #7 dropped all of its 5,000 drivers."),
  ("amb", "Pod & cell conservation", "Every 10 s: for each gateway pod, assert <code>indexed_in_geo(pod) / connected_available(pod) ≥ 99.5 %</code>; rotate probes across pods."), cols=2)), [
 P, "C: One probe driver can land on a healthy gateway pod while canary pod seven drops all five thousand of its drivers.", P,
 "C: Pairing rotated probes with per-pod conservation — indexed drivers divided by connected available drivers — flags that broken pod in twelve seconds."])

say_slide([
 "<b>'No drivers' is an HTTP 200</b>, so server error dashboards stay green",
 "<b>Synthetic probe trips</b> every minute per city + <b>idle-next-to-'no'</b> cross-check",
 "<b>Per-pod conservation</b>: <code>indexed / connected_available ≥ 99.5 %</code> catches one bad pod in 12 s"], [
 "[+]", "V: If asked, I'd say: no-drivers-available is an HTTP 200, so server error rates cannot see an index gap.",
 "[+]", "V: We run synthetic driver-and-rider probe trips every minute per city, and alert whenever no-drivers is returned next to connected idle drivers.",
 "[+]", "V: Pairing probes with per-pod gateway-to-index conservation catches a single bad pod within twelve seconds.",
 "[pause: 1.0]"])
