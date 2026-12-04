from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])

# ───────────────────────── 5 · when you don't need all this ─────────────────────────
chapter(5, "When you don't need all this", 4, "The simpler design, and the number where it stops being enough", [
 "C: Chapter five: when you don't need all this. Before the recap, let's show the simpler design that works for a smaller fleet, and the crossover number from chapter two."])

zoom("Alternate path", "One Go service and one PostgreSQL + PostGIS database with SKIP LOCKED", "alt",
     strip(("fixb", "How it works", "Drivers report every 15 s into an unlogged PostGIS table with a GiST index. A ride request runs one query: nearest available driver within 2 km, claimed atomically with <code>FOR UPDATE SKIP LOCKED</code>."),
           ("case", "What it gives up", "Heap and GiST index churn on every GPS update; greedy first-come matching (no 2 s min-cost batch); one database failure domain.")), [
 "C: The alternate path: no in-memory H3 shards, no etcd city leader.", P,
 "C: One ride service,", P, "C: and one PostgreSQL primary with PostGIS.", P,
 "C: Drivers report every fifteen seconds into an unlogged PostGIS table. A request queries the nearest available driver within two kilometres and claims them atomically in the same query with SELECT FOR UPDATE SKIP LOCKED.", P,
 "C: What it gives up: heap and spatial-index churn on every location update, no two-second batch assignment, and a single database failure domain."],
 cap="The alternate design: one service + PostgreSQL/PostGIS with FOR UPDATE SKIP LOCKED")

key("Alternate · the crossover", [
 "<b>20,000 active drivers ÷ 15 s</b> = <code>1,300 updates/s</code> — one tuned PostGIS primary handles it",
 "<b>Below ~20,000 active drivers</b> (one or two cities), ship PostGIS + <code>SKIP LOCKED</code>",
 "<b>At 5 M drivers ÷ 4 s = 1.25 M writes/s</b>, we are nearly 1,000 × past that line"], [
 "[+]",
 "C: Twenty thousand active drivers reporting every fifteen seconds is thirteen hundred updates a second — well inside one tuned PostgreSQL primary.",
 "[+]",
 "V: Below about twenty thousand active drivers, a city or two, I would ship PostgreSQL with PostGIS and FOR UPDATE SKIP LOCKED,",
 "[+]",
 "V: and state the crossover number out loud: our five million drivers every four seconds is one point two five million writes a second, nearly a thousand times past one spatial database.", "[pause: 0.8]"],
 heading="When the single-database design wins")

# ───────────────────────── 6 · recap ─────────────────────────
chapter(6, "Recap", 5, "The final design, the component zooms, the trade-offs, and follow-ups", [
 "C: Chapter six: the recap. The final C4 container view with mechanism badges, the two component views we opened, the stack against its rivals, common mistakes, and follow-ups."])

stage("Recap · the final container view", "V4 with every mechanism placed on the box that owns it", "recap", [
 "C: Version four, the final container view, with its mechanisms one at a time.", P,
 "C: Ride API: idempotent 202 requests and car streams.", P,
 "C: Driver gateway: five million gRPC streams whose frames renew trip leases.", P,
 "C: Location index: H3 k-rings, resolution-nine hot splits, monotonic sequence numbers, and twelve-second silence expiry.", P,
 "C: Matcher: one leader per city via etcd, solving a two-second min-cost batch on road ETAs.", P,
 "C: Trip store: fenced conditional SQL claims with a synchronous standby.", P,
 "C: Location log: one-second breadcrumb batches to Kafka off the hot path.", P,
 "C: And probe riders: synthetic trips every minute plus gateway-to-index conservation."],
 vtag="V4", cap="Final C4 container view (V4) with mechanism badges")

stage("Recap · inside the Matcher", "Every component inside the city Matcher, badged", "recap-match", [
 "C: Inside the city matcher container.", P,
 "C: The batcher collects a two-second request window.", P,
 "C: The candidate finder pulls twenty nearby drivers by H3 haversine.", P,
 "C: The ETA ranker fetches a cell-cached road travel-time matrix with a detour fallback.", P,
 "C: The batch assigner solves min-cost bipartite matching.", P,
 "C: The fenced claimer executes the conditional SQL UPDATE with the city epoch.", P,
 "C: And the offer manager runs the fifteen-second offer timer and thirty-second heartbeat lease."],
 cap="C4 component recap: inside the Matcher")

stage("Recap · inside the Location index", "Every component inside the in-memory Location index, badged", "recap-geo", [
 "C: And inside the in-memory location index.", P,
 "C: The ingest gate drops out-of-order sequence numbers.", P,
 "C: The H3 mapper computes resolution-eight and resolution-nine cells.", P,
 "C: The driver table overwrites the latest position in RAM.", P,
 "C: The cell table splits hot cells over three hundred drivers to resolution nine.", P,
 "C: The expiry sweeper evicts drivers silent over twelve seconds.", P,
 "C: And the k-ring reader expands rings one, two and three to twenty candidates."],
 cap="C4 component recap: inside the Location index")

stage("Recap · the data model", "The whole physical model, once, as the challenges left it", "erd-physical", [
 "C: And the whole physical model, once. Chapter three built trip, driver state and the in-memory position entry. Challenge one added the version and the city lease. Challenge two the offer table and the lease. Challenges three and four the finer cell and the sequence number. Every column on this picture arrived with the problem that needed it."],
 cap="The final physical model: trip, driver_state, offer, city_lease in PostgreSQL; driver_pos in memory per city")

S(plain("Recap · the stack against its rivals", "Every technology choice, what we rejected, and the deciding property",
        table(["Container", "Choice", "Rejected", "The deciding reason"], ST.summary(), "bt xs mx")),
  ST.summary_say() + [
 "N: Naming a product is not the signal. Naming the property or failure mode that rules out its rival is."])

S(plain("Recap · the mistakes that cost most", "Six traps interviewers watch for in ride matching", table(["Common mistake", "What to do instead"], [
  ["Writing 1.25 M GPS updates/s to a database", "in-memory H3 index per city; 1 s Kafka batches off the path"],
  ["Nearest driver wins with no claim step", "two-phase match: shortlist, then one fenced SQL UPDATE"],
  ["Redis SETNX locks for driver claims", "PostgreSQL conditional UPDATE + sync standby + epoch fence"],
  ["Querying a single geohash prefix cell", "H3 k-rings (Ring 1+) + res-9 split over 300 drivers"],
  ["Straight-line greedy first-come matching", "shortlist 20, cached road-ETA matrix, 2 s min-cost batch"],
  ["Watching HTTP 200 success rate", "synthetic probe trips + idle-next-to-'no' cross-check"]], "bt sm")), [
 "N: Six mistakes that cost most in this round.", P,
 "N: Writing every location update to a durable database. Instead, overwrite in memory and batch history to Kafka.", P,
 "N: Returning the nearest driver with no claim step. Instead, one fenced conditional update.", P,
 "N: Using asynchronous Redis locks for claims. Instead, regional PostgreSQL with a synchronous standby and epoch fence.", P,
 "N: Querying a single geohash cell. Instead, expanding H3 rings and splitting hot cells.", P,
 "N: Straight-line greedy matching. Instead, a two-second min-cost batch on road ETAs.", P,
 "N: And watching HTTP 200 rates. Instead, synthetic probe trips and idle-next-to-no alerts."])

followups([
  ("Curveball: offer a driver their next ride before drop-off", "index on-trip drivers under 2 min from drop-off at their destination H3 cell; ETA = remaining trip + pickup"),
  ("Pooled rides (two riders sharing one car)", "replace binary state='available' in the SQL CAS claim with remaining_seats >= req.seats and a detour constraint"),
  ("How does surge pricing plug in?", "the city matcher already knows pending requests vs available drivers per H3 cell every 2 s; publish that ratio to pricing"),
  ("Expanding to a second continent", "cities are independent: deploy regional gateway + index + matcher + PostgreSQL stacks; zero cross-region coordination"),
  ("Week-one build order at the manager layer", "ship PostGIS + SKIP LOCKED for city 1; split out the in-memory H3 index and city matcher before ~20,000 active drivers")], [
 "C: Five follow-ups interviewers ask next.", P,
 "C: Offering a driver their next ride before drop-off: index on-trip drivers within two minutes of drop-off at their destination H3 cell, adding remaining trip time to pickup ETA.", P,
 "C: Pooled rides: replace binary available in the SQL claim with remaining seats greater than or equal to requested seats, plus a detour cap.", P,
 "C: Surge pricing: the city matcher publishes its per-cell request-to-driver ratio every two seconds to pricing.", P,
 "C: A second continent: cities share nothing, so deploy another regional stack with zero cross-region locks.", P,
 "C: And week-one build order: launch city one on PostGIS and SKIP LOCKED, then split out the in-memory H3 index and city matcher before twenty thousand drivers."])

key("The close", [
 "<b>Where drivers are</b>: 1.25 M writes/s in fast, overwrite-only, lossy H3 memory per city",
 "<b>Who gets which driver</b>: one fenced conditional SQL UPDATE per claim, owned by one city matcher",
 "<b>Every state has a lease</b>, every batch uses road ETA, and probes watch what riders feel"], [
 P, "V: Keep where drivers are as fast, overwrite-only, lossy H3 memory per city.", P,
 "V: Keep who gets which driver as one exact, fenced conditional write, owned by one matcher per city.", P,
 "V: Bound every offer and trip with a lease, solve every two-second batch on road ETA, and measure health with synthetic probe trips.", "[pause: 1.0]",
 "C: Thanks for watching. The written design, generated from this same script, is linked below."],
 heading="Nearby drivers & ride matching: fast where, exact who")
