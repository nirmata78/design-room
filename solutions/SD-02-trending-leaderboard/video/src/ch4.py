from dsl import *
import stack
P = "[+]"
B = lambda x: f'<span class="bad">{x}</span>'
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 6   # challenges

# ───────────────────────── 4 · C4 evolution through interviewer challenges ─────────────────────────
chapter(4, "Design, driven by challenges", 3, "V1 is the C4 container view; six interviewer challenges evolve it to V4", [
 "C: Chapter four: the architecture. Version one is our C4 container view, already split between precomputing on write and serving from cache on read. Then six interviewer challenges break it and evolve it to Version four."])

stage("C4 level 2 · containers", "V1: precompute on the write path, serve from cache on the read path", "v1", [
 "C: Version one, in the order a view-start travels.", P,
 "C: Player apps emit a view-start beacon after five seconds of playback.", P,
 "C: A stateless Go collector validates it, resolves Geo-IP region, clamps the clock, and appends.", P,
 "C: The view event log is a thirty-two-partition Kafka topic keyed by event ID.", P,
 "C: A Flink window counter maintains the ten-minute sliding counts and extracts the Top-K ranking.", P,
 "C: It joins winning title IDs with names and posters from the Catalog service,", P,
 "C: and writes the Top-twenty-five snapshot blob into the Redis leaderboard cache every two seconds.", P,
 "C: On the read side, the Go leaderboard API reads that cached blob,", P,
 "C: and serves it to the viewer without ever touching Flink or Kafka."],
 vtag="V1", cap="V1: C4 container view — write path precomputes into Redis, read path serves the cached blob")

stage("Flow · FR1, FR2 and FR3 on V1", "Seven numbered hops from player beacon to home-screen read", "flow-v1", [
 "C: The happy path on V1, numbered once.", P,
 "C: One: the player posts a view-start beacon to the collector.", P,
 "C: Two: the collector appends to Kafka with acks=all and answers 202.", P,
 "C: Three: the Flink window counter consumes the stream.", P,
 "C: Four: it enriches top titles with catalog metadata.", P,
 "C: Five: every two seconds it writes the Top-twenty-five blob to Redis.", P,
 "C: Six: the leaderboard API reads the cached blob.", P,
 "C: Seven: the viewer receives the Top-ten list in one hop."],
 cap="V1 happy path: steps 1–5 precompute on write; steps 6–7 serve from cache on read")

S(tech(**ST.tech("col")), ST.say("col"))
S(tech(**ST.tech("log")), ST.say("log"))

# ───────── Challenge 1 · sliding window expiry and client retries ─────────
challenge(1, T, "How do counts expire as the window slides?",
          "A show gets a million view-starts at 8:00 p.m. At 8:10:05 those views are outside the ten-minute window. How do they age out without storing every event in memory — and what happens when a retrying player sends the same view-start three times?",
          ["N: Challenge one drills into the window state: how old views expire, and how client retries are dropped."])

S(trace("Challenge 1 of 6 · the trace", "Sixty million events in ten minutes, plus mobile retries", [
  ("20:00:00", "premiere bursts to 100,000 starts/s; <code>show_42</code> takes 20,000/s"),
  ("20:00:02", "a subway rider's phone loses the 202 ack and retries <code>e9a1</code> three times"),
  ("20:09:59", "60,000,000 events sit in the 10-min window (" + B("1.44 GB of raw timestamps") + ")"),
  ("20:10:00", "naive tumbling window resets: " + B("leaderboard blanks out every 10 minutes")),
  ("20:10:05", "naive running total never subtracts: " + B("8 p.m. hits stay #1 all night"))],
  hedge=("Two needs", "Smooth expiry every few seconds without storing 60 M raw events, plus idempotency.")), [
 "C: Let's trace what breaks a naive counter.", P,
 "C: At eight p.m. the premiere hits a hundred thousand view-starts a second.", P,
 "C: Two seconds later a phone on a subway loses the 202 response and retries beacon e9a1 three times.", P,
 "C: By 20:09:59, sixty million events sit in the ten-minute window — one point four gigabytes if stored as raw timestamps.", P,
 "C: A ten-minute tumbling counter resets to zero at 20:10 and blanks the leaderboard.", P,
 "C: And an un-windowed counter never subtracts eight p.m. views at all.", P,
 "C: So we need smooth expiry without raw events, plus retry dedup."])

stage("C4 level 3 · the window counter", "Inside the Flink window counter: eight components", "comp-win", [
 "C: Let's open the C4 component view of the Flink window counter once.", P,
 "C: At the top, a Kafka source feeds Time and dedup, which clamps client clocks and checks a two-minute seen-ID filter checkpointed to GCS every fifteen seconds.", P,
 "C: In the middle left, a one-second Local combiner pre-sums views before shuffling into the sixty-slot Sub-window ring.", P,
 "C: On the right, a windowed Count-Min Sketch handles fifty-million-key overflow and feeds the Top-K ranker's min-heap.", P,
 "C: At the bottom, the Snapshot writer flushes Top-twenty-five blobs to Redis and one-minute rollups to ClickHouse."],
 cap="C4 component view: inside the Flink window counter")

zoom("Challenge 1 of 6 · the break", "Inside the window counter: raw events vs tumbling resets", "exp-break",
     strip(("case", "Naive answer", "“Keep a list of timestamps per title and evict ones older than 10 min — or use a 10-min tumbling window.”"),
           ("case", "Break", "Storing 60 M raw events blows up RAM and CPU on every tick; a tumbling window wipes out 9 m 59 s of history at every boundary.")), [
 "C: On our first zoom, the Sub-window ring is marked BREAKS.", P,
 "C: The ring is where expiry lives.", P,
 "C: The naive answer either keeps raw timestamps per title or uses a ten-minute tumbling reset.", P,
 "C: Sixty million timestamps turn every tick into a massive eviction scan, while a tumbling reset blanks the carousel every ten minutes."],
 q=True, red=True, cap="C4 component zoom: the sub-window ring breaks without bucketed expiry")

mech_slide(1, 6, "60-slot sub-window ring buffer + 2-min ID dedup", pid("S1") + " and " + pid("L1"),
           "Slice the 600-s window into 60 circular 10-s buckets per title plus a running rolling_sum. On each 10-s tick, advance head slot s, subtract bucket[s] from rolling_sum, zero it, and add new arrivals.",
           "Memory proportional to event volume, tumbling-window cliffs, and triple-counted mobile retries.",
           "10-second expiry granularity (1/60th of the window) and 300 bytes per active title.", [
 "C: Mechanism one is a sixty-slot circular ring buffer of ten-second sub-windows, paired with a two-minute event-ID dedup filter.", P,
 f"C: It protects {ps('S1')} and {ps('L1')}.", P,
 "C: Each title holds sixty uint32 counters — one per ten-second slice — plus a running rolling sum. When the ten-second tick advances to slot s, we subtract the expiring value in bucket s from rolling sum, zero bucket s, and add incoming views.", P,
 "C: That rules out raw-event memory growth, tumbling cliffs, and duplicate mobile retries.", P,
 "C: It costs ten seconds of expiry granularity and three hundred bytes per active title."], part="Mechanism")

stage("Mechanism 1 · at protocol level", "One view-start through Geo-IP, 1-s combine, and the 60-slot ring", "seq-slide", [
 "C: At protocol level:", P,
 "C: The player posts beacon e9a1 for show s-42 after five seconds of dwell.", P,
 "C: The collector resolves US-NY from Geo-IP, clamps client_ts, and appends to Kafka.", P,
 "C: After two-minute ID dedup and the one-second combiner, a delta of plus three hundred and ten arrives at the sixty-slot ring.", P,
 "C: The ring adds three hundred and ten to bucket s and rolling_sum.", P,
 "C: On the next ten-second tick, it subtracts the expiring slot s plus one from rolling_sum and zeroes it.", P,
 "C: The updated ten-minute sum sifts into the Top-one-thousand min-heap,", P,
 "C: and the ranker emits the Top-twenty-five snapshot every two seconds."],
 cap="Sequence: 10-second sub-bucket accumulation, O(1) ring expiry, and 2-second Top-25 emission")

zoom("Challenge 1 of 6 · the fix", "Drop retries by event ID, expire views in O(1) via the 60-slot ring", "exp-fix",
     strip(("fixb", "Mechanism", "Time &amp; dedup keeps seen <code>event_id</code>s in RocksDB with a 2-min TTL (~290 MB across 32 tasks). Sub-window ring keeps <code>uint32[60]</code> + <code>rolling_sum</code> per title."),
           ("whyb", "Covers, and does not", "Covers mobile retries within 2 min and O(1) expiry for 100k studio titles. Does not bound 50M UGC clips yet (Challenge 3).")) + rejl(*ST.rej(1)), [
 "C: On the zoom, Time and dedup and the Sub-window ring turn green.", P,
 "C: Time and dedup.", P,
 "C: And the Sub-window ring.", P,
 "C: Seen event IDs live in RocksDB with a two-minute TTL — twelve million IDs is just two hundred and ninety megabytes across thirty-two tasks — while the ring updates and expires in O-of-one time.", P,
 "C: This covers mobile retries and smooth expiry for the studio catalog; fifty million clips come in Challenge three.", P,
 "C: Rejected: per-event Redis keys with a six-hundred-second TTL, which would require sixty million live timers."],
 cap="C4 component zoom: 2-minute event-ID dedup and the 60-slot sub-window ring")

S(plain("Challenge 1 of 6 · ring expiry as pseudocode", "O(1) addition on arrival, O(1) subtraction on the 10-second tick",
  pseudo("on_delta(title, ts, delta):\n  s = (ts // 10) % 60\n  while ring[title].head != s:\n    h = (ring[title].head + 1) % 60\n    ring[title].rolling_sum -= ring[title].bucket[h]\n    ring[title].bucket[h] = 0\n    ring[title].head = h\n  ring[title].bucket[s] += delta\n  ring[title].rolling_sum += delta", hl=(5, 6, 8, 9))), [
 "C: In nine lines of pseudocode: lines five and six step the head pointer forward to current slot s, subtracting and zeroing each expired ten-second bucket h. Lines eight and nine add the new delta to bucket s and rolling_sum.",
 f"C: The while loop ensures that even if a title was quiet for several ticks, every intermediate expired slot is subtracted once, preserving {ps('S1')}."])

S(tech(**ST.tech("win")), ST.say("win"))

push("What if an offline phone buffers a view-start on a flight and delivers it twenty minutes late — or has its device clock set to tomorrow?")
S(plain("Challenge 1 of 6 · one level deeper", "Why modulo 60 needs a strict server-time clamp", cards(
  ("red", "The modulo wrap trap", "An event from 20 minutes ago (1,200 s) maps to the same slot <code>(t // 10) % 60</code> as a brand-new event and corrupts the current bucket."),
  ("grn", "Drop > 10 min late", "If <code>server_ts - client_ts &gt; 600 s</code>, the view is already outside the 10-min live window: count <code>late_dropped</code> and discard."),
  ("amb", "Clamp skewed clocks", "If <code>client_ts</code> drifts more than ±60 s from <code>server_ts</code>, clamp to <code>server_ts</code> so future times cannot overwrite expiring slots."), cols=3)), [
 "C: Because slot index s is modulo sixty, a twenty-minute-old event — twelve hundred seconds — maps to the exact same slot as a brand-new event!", P,
 "C: That would corrupt today's bucket.", P,
 "C: So for a live ten-minute leaderboard, any beacon older than six hundred seconds has already aged out: we increment late_dropped and discard it.", P,
 "C: And any client clock skewed more than sixty seconds from server time is clamped to server_ts at the collector."])

say_slide([
  "<b>60 × 10-s circular ring buffer</b>: O(1) add on arrival, O(1) subtract when the 60th tick wraps",
  "<b>2-minute RocksDB ID filter</b>: drops mobile retries by client-minted UUIDv7 before counting",
  "<b>Strict ±60-s clock clamp</b>: prevents late or future timestamps from wrapping modulo 60"], [
 P, "V: If asked, I'd say: we slice the ten-minute window into a sixty-slot circular ring buffer of ten-second buckets per title with a running rolling sum, so addition and expiry are both O-of-one.", P,
 "V: Upstream, a two-minute RocksDB filter drops retried UUIDv7 beacons.", P,
 "V: And we clamp client timestamps within sixty seconds of server time and drop events older than ten minutes so modulo-sixty arithmetic never wraps an old view into the active slot.", "[pause: 1.0]",
 "N: Now the interviewer scales out across thirty-two partitions and a hot premiere."])

# ───────── Challenge 2 · partial counts across partitions, hot titles, and velocity ─────────
challenge(2, T, "32 aggregator tasks have partial counts — and one finale takes 20,000 starts/s",
          "Your stream has thirty-two tasks. A Sunday finale takes twenty thousand view-starts a second, while a documentary gets nine hundred views on every task. Why can't each task just emit its own Top 10 to merge, and how do you stop the finale from melting one task?",
          ["N: Challenge two tests the classic Top-K partition-merge trap paired with hot-key skew."])

S(trace("Challenge 2 of 6 · the trace", "How merging local Top-10 lists loses the true #1 show", [
  ("21:00:00", "32 tasks each consume 1/32 of the event-ID-partitioned log"),
  ("21:00:10", "Doc D ranks <b>#11 on all 32 tasks</b> (900 each) → <b>28,800 total</b>"),
  ("21:00:10", "Show L ranks <b>#1 on task 0</b> (1,000), 0 elsewhere → <b>1,000 total</b>"),
  ("21:00:10", B("Naive merge of 32 local Top-10s: D is dropped everywhere; L wins with 1,000"))],
  hedge=("The dilemma", "Keying by event ID splits a title across 32 tasks; keying raw Kafka by title ID melts one partition at 20,000/s.")), [
 "C: Look at the trace.", P,
 "C: Thirty-two tasks each read one thirty-second of the event-ID-partitioned log.", P,
 "C: Documentary D ranks eleventh on all thirty-two tasks with nine hundred views each — twenty-eight thousand eight hundred total.", P,
 "C: Show L gets one thousand views on task zero and zero elsewhere.", P,
 "C: Merge thirty-two local Top-ten lists, and D is dropped everywhere while L wins with a thousand views!", P,
 "C: Yet keying raw Kafka by title ID pins Finale F's partition at twenty thousand starts a second."])

zoom("Challenge 2 of 6 · the break", "Truncating to Top 10 before summing across partitions breaks correctness", "part-break",
     strip(("case", "Naive answer", "“Have each partition compute its local Top 10, then merge the 32 Top-10 lists.”"),
           ("case", "Break", f"Top-K does not distribute over partial sums: truncating before summing violates {pid('S2')} and drops a title ranked 11th everywhere.")), [
 "C: On the zoom, the Top-K ranker is marked BREAKS.", P,
 "C: The Top-K ranker.", P,
 "C: The naive answer computes a local Top ten per partition and merges the thirty-two lists.", P,
 f"C: Top-K does not commute with addition: truncating before summing violates {ps('S2')}."],
 q=True, red=True, cap="C4 component zoom: taking a local Top-10 heap before summing across partitions loses the true winners")

mech_slide(2, 6, "1-s local combine, then shuffle by title before Top-K", pid("S2") + " and " + pid("L1"),
           "Stage 1 (event-ID key) combines local (region, title) deltas for 1 s and flushes one delta per active title. Stage 2 (title key) holds each title's complete ring buffer before updating a disjoint Top-10 min-heap.",
           "Dropping a title ranked #11 on every partition, and a 20,000/s premiere overloading one task.",
           "1 second of combine latency and at most 32 updates/s per hot title at Stage 2.", [
 "C: Mechanism two is two-stage combine-by-title followed by disjoint Top-K heaps.", P,
 f"C: It protects {ps('S2')} and {ps('L1')}.", P,
 "C: Stage one stays keyed by event ID and combines counts for one second, flushing at most thirty-two deltas a second for even the hottest finale. Stage two is keyed by title ID, so each title's ring buffer holds its complete sum before entering a local Top-ten min-heap of disjoint titles.", P,
 "C: Merging Top-ten lists of partial counts is wrong; merging Top-ten lists of completely summed, disjoint titles is exact.", P,
 "C: It costs one second of combine delay, well inside our five-second budget."], part="Mechanism")

zoom("Challenge 2 of 6 · the fix", "Combine locally for 1 s, shuffle deltas by title, then take the Top-K heap", "part-fix",
     strip(("fixb", "Mechanism", "32 Stage-1 combiners collapse 20,000/s on Finale F into 32 deltas/s. Stage-2 ring buffers hold 100 % of each title's count before sifting into a size-K min-heap."),
           ("whyb", "Covers, and does not", "Covers hot-show skew and guarantees complete sums before Top-K truncation. Still ranks raw volume rather than breakout velocity.")) + rejl(*ST.rej(2)), [
 "C: On the zoom, the Local combiner and Top-K ranker turn green.", P,
 "C: The Local combiner collapses twenty thousand events a second into thirty-two deltas.", P,
 "C: And the Top-K ranker sifts complete title totals into an O-of-log-K min-heap.", P,
 "C: Each Stage-two task sends its top winners over disjoint titles to the writer.", P,
 "C: That solves hot keys and exact partition sums.", P,
 "C: Rejected: merging thirty-two per-partition Top-ten lists computed over partial counts."],
 cap="C4 component zoom: 1-second local combiner before title-keyed ring buffers and disjoint min-heaps")

push("If you rank purely by raw ten-minute view count, the biggest show on the service sits at #1 all evening. What if product wants 'trending' to mean breaking out right now relative to normal?")

stage("Challenge 2 of 6 · the C4 delta", "V2 adds the ClickHouse baseline store for 7-day velocity lift", "v2", [
 "C: That push adds our first new container in Version two.", P,
 "C: New in V2: the ClickHouse baseline store. Every minute the aggregator flushes top-one-thousand counts per region to ClickHouse and loads each title's seven-day hour-of-week baseline so the ranker scores both raw volume and breakout velocity lift."],
 vtag="V2", cap="V2: adds the ClickHouse baseline store for 7-day historical velocity lift and shadow audits")

S(plain("Challenge 2 of 6 · velocity lift without small-number noise", "A damped z-score over the title's 7-day hour-of-week baseline", cards(
  ("grn", "Damped velocity score", "<code>lift_z = (views_10m - mean_7d) / sqrt(mean_7d + 500)</code>: measures surge above expected Sunday 9 p.m. traffic."),
  ("amb", "Why the +500 damping prior", "Prevents an obscure clip jumping from 1 to 15 views from outranking a premiere surging from 10,000 to 60,000."),
  ("", "Cold-start fallback", "For a new release with no 7-day history, <code>mean_7d</code> defaults to the genre's median launch baseline."), cols=3)), [
 "C: How we score velocity without small-denominator noise:", P,
 "C: We compute lift_z as current ten-minute views minus the seven-day mean for that hour of the week, divided by the square root of the mean plus a five-hundred-view prior.", P,
 "C: That plus-five-hundred prior stops a clip going from one view to fifteen from beating a genuine breakout.", P,
 "C: New releases use their genre's median launch baseline."])

say_slide([
  "<b>Never merge partial Top-10 lists</b>: sum counts by title across all partitions first, then take a Top-K heap",
  "<b>1-second local combiner</b>: collapses a 20,000/s hot finale on an event-ID log into 32 deltas/s",
  "<b>Damped velocity z-score</b>: compares the 10-min ring against ClickHouse 7-day hour-of-week baselines"], [
 P, "V: If asked, I'd say: never truncate to Top ten before summing across partitions — key the raw log by event ID, combine locally for one second, and shuffle deltas by title so each ring buffer holds the complete count before entering a min-heap.", P,
 "V: That one-second combiner also collapses a twenty-thousand-a-second finale into thirty-two updates a second.", P,
 "V: And V2 compares each title's ten-minute sum against its seven-day ClickHouse baseline with a damped z-score to surface real breakouts.", "[pause: 1.0]",
 "N: Now the interviewer pulls the fifty-million-key lever."])

# ───────── Challenge 3 · 50 million user-generated clips ─────────
challenge(3, T, "Memory blows up: 50 million user-generated clips",
          "We just opened the platform to user-generated clips: fifty million active titles across two hundred regions instead of a hundred thousand studio shows. Your exact ring buffers now take three terabytes of RAM. What do you change?",
          ["N: Challenge three is the algorithmic crux: exact versus approximate counting, tied directly to cardinality."])

S(trace("Challenge 3 of 6 · the trace", "When a 500× catalog expansion hits an exact hash table", [
  ("Day 1 · 100k", "200 regions × 100k titles × 300 B = <b>6 GB</b> across 32 tasks"),
  ("UGC · 50M", "creators upload 50 M clips; 15 M clips touched every 10 min"),
  ("UGC + 4 min", "200 regions × 50 M × 300 B = " + B("3 TB of exact rings (94 GB/task)")),
  ("UGC + 5 min", B("checkpointing 10 B slots stalls Flink; task managers OOM"))],
  hedge=("The insight", "We only serve Top 10 (cache Top 25). Spending 3 TB on 49.99 M two-view clips is waste.")), [
 "C: The memory cliff in action.", P,
 "C: At a hundred thousand studio titles across two hundred regions, exact rings take six gigabytes.", P,
 "C: When fifty million user-generated clips launch,", P,
 "C: exact per-key rings jump to three terabytes — ninety-four gigabytes per task.", P,
 "C: Five minutes in, checkpointing ten billion slots OOMs the cluster.", P,
 "C: Yet we only render the Top ten! We need sub-linear state for the long tail."])

zoom("Challenge 3 of 6 · the break", "Exact per-title ring buffers cannot scale to 50 million keys × 200 regions", "ugc-break",
     strip(("case", "Naive answer", "“Scale out Flink RAM or spill all 10 billion ring buffers to RocksDB disk.”"),
           ("case", "Break", "Even on SSD, expiring 10 billion ring slots every 10 seconds demands 1 billion random read-modify-writes/s.")), [
 "C: On the zoom, the Sub-window ring is marked BREAKS at fifty million keys.", P,
 "C: The Sub-window ring.", P,
 "C: The naive answer spills ten billion ring buffers to disk.", P,
 "C: Expiring ten billion slots every ten seconds requires a billion disk updates a second."],
 q=True, red=True, cap="C4 component zoom: exact per-title rings blow up at 50 million keys")

mech_slide(3, 6, "Windowed Count-Min Sketch + Top-1,000 exact heap", pid("S3") + " and " + pid("S1"),
           "Keep 60 circular 10-s sketches per region (4 × 32,768 uint32s = 512 KB/slot, 30 MB/region) plus S_total. Add at 4 hashes; on 10-s expiry, subtract B[old] cell-by-cell. Promote Top-1,000 titles to exact rings.",
           "3 TB of per-key state and missing a rising viral clip.",
           "Fixed 30 MB/region (6 GB for 200 regions); bounded over-count ≤ εN, zero under-count.", [
 "C: Mechanism three is a windowed Count-Min Sketch paired with a Top-one-thousand heavy-hitter min-heap.", P,
 f"C: It protects {ps('S3')} and {ps('S1')}.", P,
 "C: Each ten-second slot in a region is a four-by-thirty-two-thousand-seven-hundred-and-sixty-eight uint32 matrix — five hundred and twelve kilobytes per slot, thirty megabytes per region, plus rolling total S_total. On expiry we subtract B[old] cell by cell in two hundred microseconds.", P,
 "C: That rules out three terabytes of per-key state while tracking every rising clip.", P,
 "C: It costs a fixed six gigabytes across two hundred regions, with bounded over-count epsilon N and zero under-count."], part="Mechanism")

S(plain("Challenge 3 of 6 · comparing the options", "Four ways to track 50 million keys over a sliding window", table(["Approach", "RAM (200 reg)", "Expires cleanly", "Fails when"], [
  ["A · Exact 60-slot ring buffer per key", "3 TB", "yes", "50 M keys × 200 regions OOMs RAM and disk IOPS"],
  ["B · Uniform 1 % random event sampling", "~60 MB", "yes", "high relative variance on regional #8–#10; misses rising clips"],
  ["C · Space-Saving / Misra-Gries counters only", "~120 MB", "no", "cannot subtract expired views from 10 minutes ago"],
  ("pick", ["<b>D · 60 × 10-s Count-Min Sketches + Top-1,000 exact rings</b>", "<b>6.06 GB</b>", "<b>yes</b>", "fixed 512 KB/bucket; top-1,000 heavy hitters tracked exactly"])], "bt xs mx") +
  line("Width w = 32,768 gives ε = e / w ≈ 0.0083 %; depth d = 4 gives collision probability δ = e⁻⁴ ≈ 1.8 %.", "a")), [
 "C: Four options compared.", P,
 "C: Option A, exact ring buffers for all keys: three terabytes.", P,
 "C: Option B, one percent random sampling: scrambles regional numbers eight to ten.", P,
 "C: Option C, Space-Saving counters without sub-buckets: cannot subtract views from ten minutes ago.", P,
 "C: Option D, our pick: sixty ten-second Count-Min Sketches per region plus exact rings for the top one thousand heavy hitters.", P,
 "V: Width thirty-two thousand seven hundred and sixty-eight gives epsilon under a hundredth of a percent with ninety-eight point two percent confidence."])

zoom("Challenge 3 of 6 · the fix", "60 ten-second sketches bound the tail; top-1,000 get exact rings", "ugc-fix",
     strip(("fixb", "Mechanism", "Each region keeps <code>CMS[60][4][32768]</code> (30 MB) + <code>S_total</code> + a Top-1,000 min-heap whose members also keep exact 60-slot rings (300 KB/region)."),
           ("whyb", "Covers, and does not", "Bounds state to 6.06 GB across 200 regions for any catalog size while keeping heavy hitters exact after promotion.")) + rejl(*ST.rej(3)), [
 "C: On the zoom, the Count-Min Sketch and Top-K ranker turn green.", P,
 "C: The Count-Min Sketch bounds fifty million keys in thirty megabytes per region.", P,
 "C: And the Top-K ranker promotes any title entering the Top one thousand to an exact three-hundred-byte ring buffer — just three hundred kilobytes per region.", P,
 "C: Promoting at rank one thousand means a rising clip has exact counts long before it reaches the Top twenty-five.", P,
 "C: That bounds memory to six point zero six gigabytes for any catalog size.", P,
 "C: Rejected: uniform one percent random sampling."],
 cap="C4 component zoom: windowed Count-Min Sketch + Top-1,000 exact heavy-hitter rings")

S(plain("Challenge 3 of 6 · windowed sketch expiry", "Cell-by-cell matrix subtraction in 131,072 integer ops",
  pseudo("cms_add(reg, title, s, delta):\n  est = INF\n  for r in 0..3:\n    c = hash(r, title) & 32767\n    B[reg][s][r][c] += delta; S_tot[reg][r][c] += delta\n    est = min(est, S_tot[reg][r][c])\n  if est >= heap[reg].min(): promote_exact(reg, title)\ncms_expire_slot(reg, old_s):\n  for r in 0..3, c in 0..32767:\n    S_tot[reg][r][c] -= B[reg][old_s][r][c]", hl=(5, 6, 7, 10))), [
 "C: In pseudocode: lines five and six increment four hash cells in active slot B[s] and total matrix S_tot, taking the minimum as est. Line seven promotes any title crossing rank one thousand to an exact ring, and line ten subtracts expiring matrix B[old_s] cell by cell."])

push("Because hash collisions in a Count-Min Sketch only ever add, what stops ten million one-view clips from colliding with a mid-tier show and pushing a false title into the Top 10?")
S(plain("Challenge 3 of 6 · one level deeper", "Why collision noise cannot hijack a Top-10 slot", cards(
  ("grn", "Noise floor is tiny vs Top-10", "In an average region (300k views / 10 min), expected collision noise is <code>N / w ≈ 9 views</code> across 4 hashes — far below Top-10 volume."),
  ("grn", "Exact ring on promotion", "Once a candidate crosses the Top-1,000 threshold, an exact 60-slot ring tracks its true delta, so any collided key decays out."),
  ("amb", "Conservative update on B[s]", "Within the active 10-s slot, increment only cells equal to the current minimum, cutting multi-collision inflation by ~2×."), cols=3)), [
 "C: Three safeguards stop collision inflation.", P,
 "C: First, at three hundred thousand views per ten minutes in a region, N divided by thirty-two thousand seven hundred and sixty-eight is nine views per cell — orders of magnitude below a Top-ten show.", P,
 "C: Second, promotion at rank one thousand switches the candidate to an exact ring buffer long before it can reach rank ten.", P,
 "C: Third, conservative update inside the active bucket cuts collision noise in half."])

say_slide([
  "<b>Windowed Count-Min Sketch</b>: 60 × 10-s matrices (4 × 32,768) = 30 MB per region for 50M+ keys",
  "<b>Linear matrix subtraction</b>: expiring a 10-s bucket subtracts 131,072 integers from <code>S_total</code> in 0.2 ms",
  "<b>Top-1,000 exact promotion</b>: heavy hitters graduate to exact 300-byte rings (300 KB/region)"], [
 P, "V: If asked, I'd say: for fifty million keys we replace unbounded per-key maps with sixty ten-second Count-Min Sketches per region, bounding state to thirty megabytes per region.", P,
 "V: Because sketches are linear, expiring a ten-second bucket is a cell-by-cell matrix subtraction from the rolling total sketch — and it never under-counts.", P,
 "V: Promoting the top one thousand candidates per region into exact ring buffers costs only three hundred kilobytes and removes collision noise from the Top ten.", "[pause: 1.0]",
 "N: Next comes the two-hundred-region curveball."])

# ───────── Challenge 4 · 200 regions plus national Top 10 ─────────
challenge(4, T, "Top 10 for 200 regions, plus the national Top 10",
          "Now we want the Top 10 for each of two hundred metro regions, plus the national Top 10. Can we compute each region's Top 10 and merge those two hundred lists to get the national list?",
          ["N: Challenge four tests whether the candidate spots the partition-merge trap disguised as a regional roll-up."])

S(trace("Challenge 4 of 6 · the trace", "Why summing 200 regional Top-10s drops a national hit", [
  ("21:05:00", "Drama R is <b>#1 in Austin</b> (15,000 views), 0 elsewhere → <b>15,000 national</b>"),
  ("21:05:00", "Comedy C is <b>#11 in all 200 regions</b> (1,000 each) → <b>200,000 national</b>"),
  ("21:05:00", B("Naive sum of 200 regional Top-10s: Comedy C is absent everywhere (sum = 0)")),
  ("21:05:02", B("Drama R takes #10 with 15,000 views while a 200,000-view hit vanishes"))],
  hedge=("Same theorem", f"Truncating before summing across 200 regions violates {pid('S2')} just like across 32 partitions.")), [
 "C: Watch what happens when you sum two hundred regional Top-ten lists.", P,
 "C: Regional Drama R is number one in Austin with fifteen thousand views and zero elsewhere.", P,
 "C: National Comedy C ranks eleventh in all two hundred regions with a thousand views each: two hundred thousand views nationally!", P,
 "C: Because C ranked eleventh everywhere, every regional Top-ten list dropped it, giving it a merged score of zero,", P,
 "C: and letting a fifteen-thousand-view show take its spot.", P,
 f"C: Truncating before summing across regions violates {ps('S2')}."])

zoom("Challenge 4 of 6 · the break", "Merging regional Top-10 lists truncates before summing across regions", "reg-break",
     strip(("case", "Naive answer", "“We already compute 200 regional Top-10 lists — just sum them to get the national Top 10.”"),
           ("case", "Break", f"A title ranked #11 in every region beats a single-region #1 by 13×, yet is absent from every regional Top 10 ({pid('S2')}).")), [
 "C: On the zoom, the Top-K ranker is marked BREAKS.", P,
 "C: The Top-K ranker.", P,
 "C: The naive answer sums the two hundred regional Top-ten lists.", P,
 "C: Any show ranked eleventh across the country disappears before the national sum."],
 q=True, red=True, cap="C4 component zoom: summing truncated regional Top-10 lists drops national winners")

mech_slide(4, 6, "Dual-key combiner emit: NATIONAL as virtual region 201", pid("S2"),
           "In Stage 1 (1-s combiner), every view in region R adds +1 to (R, title_id) AND +1 to ('NATIONAL', title_id). Stage 2 shards by (region, title_id) so NATIONAL sums completely as region #201 before its Top-K heap.",
           "Regional truncation hiding a broad national hit, without a separate pipeline.",
           "1 extra virtual region out of 201 (+30.3 MB state, +0.5 % CPU).", [
 "C: Mechanism four is dual-key emission in the one-second combiner: treating NATIONAL as virtual region two hundred and one.", P,
 f"C: It protects {ps('S2')} across regions.", P,
 "C: Each incoming view in region R increments both `(R, title_id)` and `(NATIONAL, title_id)` in Stage one. Stage two shards by `(region, title_id)` across two hundred and one regional sketches and heaps.", P,
 "C: That gives the national leaderboard complete counts with no second pipeline,", P,
 "C: adding just thirty point three megabytes — half a percent of RAM."], part="Mechanism")

zoom("Challenge 4 of 6 · the fix", "Emit (region, title) and (NATIONAL, title) from the 1-s combiner", "reg-fix",
     strip(("fixb", "Mechanism", "The 1-s combiner emits deltas for both <code>(region, title_id)</code> and <code>('NATIONAL', title_id)</code>. Stage 2 shards by <code>(region, title_id)</code> across all 32 tasks."),
           ("whyb", "Alternative: Fagin's Threshold Algorithm", "Offline, sum regional Top-1,000 lists and check the upper bound <code>missing_regions × floor_1000</code>; live, virtual region 201 is exact.")) + rejl(*ST.rej(4)), [
 "C: On the zoom, the Local combiner and Top-K ranker turn green.", P,
 "C: The Local combiner emits both regional and NATIONAL deltas.", P,
 "C: And the Top-K ranker computes all two hundred and one lists over complete sums.", P,
 "C: Note that if you ever had to merge regional summaries offline, Fagin's Threshold Algorithm over Top-one-thousand lists bounds the worst-case missing sum; in streaming, virtual region two hundred and one is simpler and exact.", P,
 "C: That covers all two hundred regions plus national.", P,
 "C: Rejected: summing the two hundred regional Top-ten lists."],
 cap="C4 component zoom: dual-key combiner emit for 200 regions + NATIONAL")

S(tech(**ST.tech("hist")), ST.say("hist"))

push("What if a major metro like New York accounts for 30 % of national traffic, or clients spoof their region code in the JSON body?")
S(plain("Challenge 4 of 6 · one level deeper", "Server-side Geo-IP and sharding by (region, title_id)", cards(
  ("grn", "Sharded by (region, title_id)", "Stage 2 hashes the pair <code>(region, title_id)</code>, not <code>region</code> alone — spreading New York and NATIONAL across all 32 tasks."),
  ("grn", "Collector Geo-IP authority", "The collector ignores client-supplied region strings and maps the socket IP via an in-memory Geo-IP trie in ~2 µs."),
  ("amb", "Fast 2-s final merge", "Each of 32 tasks emits its local Top-25 per region (32 × 201 = 6,432 items) to the writer, which merges 201 blobs in < 5 ms."), cols=3)), [
 "C: First, Stage two shards by the pair `(region, title_id)`, never `region` alone,", P,
 "C: so New York's titles and NATIONAL's titles spread evenly across all thirty-two tasks.", P,
 "C: Second, the collector resolves the region from the socket IP via Geo-IP, never trusting the client body.", P,
 "C: Third, merging thirty-two disjoint Top-twenty-five lists across two hundred and one regions touches only six thousand four hundred items every two seconds."])

say_slide([
  "<b>Never merge regional Top-10 lists</b>: a show ranked #11 in 200 regions (200k views) vanishes",
  "<b>NATIONAL as virtual region 201</b>: 1-s combiner emits <code>(region, title)</code> + <code>(NATIONAL, title)</code> (+0.5 % RAM)",
  "<b>Shard Stage 2 by (region, title_id)</b>: spreads hot metros and NATIONAL evenly across all 32 tasks"], [
 P, "V: If asked, I'd say: summing two hundred regional Top-ten lists drops any national hit that ranked eleventh across the regions.", P,
 "V: Instead, our one-second combiner emits both the metro region and NATIONAL as virtual region two hundred and one, costing just thirty megabytes.", P,
 "V: And sharding Stage two by the pair of region and title ID spreads big metros and NATIONAL across all thirty-two tasks.", "[pause: 1.0]",
 "N: Now the interviewer hits the read path with one million requests a second."])

# ───────── Challenge 5 · 1M reads/s, cache stampedes, and instant takedowns ─────────
challenge(5, T, "One million reads a second at 9 p.m. — stampedes, torn reads, and rights takedowns",
          "Every home-screen open requests the leaderboard: one million reads a second at 9 p.m. If you store the ranking in a Redis sorted set or set a five-second cache TTL, what happens at 9:00:05 when the key expires — and what if a show in the Top 10 is hit by an emergency legal takedown at 9:03?",
          ["N: Challenge five tests the read path under extreme fan-out and emergency content takedowns."])

S(trace("Challenge 5 of 6 · the trace", "A 5-second delete TTL and a checkpoint pause at 9 p.m.", [
  ("21:00:00.0", "ranker writes <code>leaderboard:US</code> with a 5-s delete TTL"),
  ("21:00:04.8", "a Flink checkpoint delays the next write by 1.4 s"),
  ("21:00:05.0", B("Redis deletes the key; 1,000,000 viewers/s stampede the backend")),
  ("21:03:00.0", B("legal pulls show_42; 580k views in its ring keep it #1 until 21:13"))],
  hedge=("Two rules", "Decouple 2-s refresh from 60-s delete TTL, and filter takedowns on a Top-25 blob.")), [
 "C: Trace the read-path failures.", P,
 "C: At 21:00:00 the ranker writes the key with a five-second delete TTL.", P,
 "C: At 21:00:04.8 a checkpoint pauses the next write by one point four seconds.", P,
 "C: At 21:00:05.0 Redis deletes the key under one million reads a second, unleashing a stampede — while live ZSET reads would saturate one shard ten times over.", P,
 "C: Then at 21:03 legal pulls show forty-two, whose ring buffer would keep it at number one for ten more minutes.", P,
 "C: We decouple refresh cadence from key deletion, and filter takedowns on read."])

stage("Challenge 5 of 6 · the C4 delta", "V3 adds the Edge CDN shield in front of the in-RAM API cache", "v3", [
 "C: Version three adds the Edge CDN container.", P,
 "C: New in V3: an Edge CDN with a two-second max-age and stale-while-revalidate in front of the Leaderboard API, while each API pod caches all two hundred and one Top-twenty-five blobs in its own RAM."],
 vtag="V3", cap="V3: adds Edge CDN with 2-s stale-while-revalidate in front of the Leaderboard API")

stage("Flow · FR3 and FR4 on V3", "How 1,000,000 viewer reads collapse to 50 Redis reads a second", "flow-read", [
 "C: Follow the read flow on V3.", P,
 "C: One: every two seconds Flink atomically overwrites each regional Top-twenty-five blob in Redis with a sixty-second safety TTL.", P,
 "C: Two: once a second, each of fifty API pods runs one batched MGET for all two hundred and one blobs — fifty Redis reads a second total.", P,
 "C: Three: the API pod filters those twenty-five items against the Catalog takedown stream and swaps its Top-ten pointer in RAM.", P,
 "C: Four: one million viewers a second hit the Edge CDN.", P,
 "C: Five: edge revalidations hit the API pod's RAM in zero point two milliseconds."],
 cap="V3 read flow: atomic Redis blob write -> 1-s single-flight API poll + takedown filter -> 2-s Edge CDN")

stage("C4 level 3 · the leaderboard API", "Inside the Leaderboard API: five components", "comp-api", [
 "C: Now open the C4 component view of the Leaderboard API.", P,
 "C: On the left, the Edge CDN calls the HTTP handler, which reads through the Takedown filter fed by the Catalog service.", P,
 "C: In the middle and bottom, the four-hundred-kilobyte In-RAM snapshot table is refreshed once a second by the Single-flight poller from Redis.", P,
 "C: On the right, the Freshness meter tracks the served as-of age and canary count for the Freshness prober."],
 cap="C4 component view: inside the Leaderboard API")

zoom("Challenge 5 of 6 · the break", "Per-request Redis queries and short delete TTLs fail at 1 M reads/s", "cache-break",
     strip(("case", "Naive answer", "“Run ZREVRANGE 0 9 on Redis per request, or cache the Top-10 key with a 5-second delete TTL.”"),
           ("case", "Break", "1 M reads/s overwhelms a single Redis shard (~100k ops/s), exposes torn updates, and stampedes on a 5-s TTL expiry.")), [
 "C: On the API zoom, the Leaderboard cache is marked BREAKS under per-request queries or a five-second delete TTL.", P,
 "C: The Leaderboard cache.", P,
 "C: The naive answer runs ZREVRANGE per request or expires the key every five seconds.", P,
 "C: One million reads a second saturates one Redis thread ten times over, and a five-second delete TTL stampedes on any writer pause."],
 q=True, red=True, cap="C4 component zoom: querying Redis per request or deleting on a 5-s TTL breaks read insulation")

mech_slide(5, 6, "Immutable Top-25 blobs + 3-tier read insulation", pid("L2") + " and " + pid("L1"),
           "Ranker writes one Top-25 JSON blob per region via atomic Redis SET EX 60. Each API pod polls all 201 blobs (400 KB) every 1 s, filters takedowns to slice Top 10, and serves CDN (max-age=2, SWR=3).",
           "Torn rankings, Redis hot keys, TTL stampedes, and 10-min takedown lag.",
           "400 KB of RAM per API pod and storing 25 items per blob instead of 10.", [
 "C: Mechanism five is immutable Top-twenty-five blobs with three-tier read insulation.", P,
 f"C: It protects {ps('L2')} and {ps('L1')}.", P,
 "C: The ranker overwrites one pre-joined Top-twenty-five JSON blob per region via atomic Redis SET EX sixty. Each API pod polls all two hundred and one blobs once a second, filters taken-down titles, slices the Top ten in RAM, and serves the CDN.", P,
 "C: That eliminates torn reads, Redis hot keys, cache stampedes, and takedown delays.", P,
 "C: It costs four hundred kilobytes of RAM per API pod."], part="Mechanism")

stage("Mechanism 5 · at protocol level", "1,000,000 viewer reads decoupled from 1-second single-flight Redis polling", "seq-read", [
 "C: In the sequence diagram:", P,
 "C: The API pod's one-second ticker runs one MGET for all two hundred and one blobs from Redis.", P,
 "C: It filters the Top twenty-five against takedowns and swaps the Top-ten pointer in RAM.", P,
 "C: A viewer requests GET v1 trending.", P,
 "C: Ninety-eight percent hit at the Edge CDN within the two-second max-age or three-second SWR window.", P,
 "C: Edge revalidations send a conditional GET to the API,", P,
 "C: which answers from pod RAM in zero point two milliseconds,", P,
 "C: delivering the Top ten in twelve milliseconds with zero per-request Redis load."],
 cap="Sequence: 1-s background MGET into API pod RAM + 2-s Edge CDN shield")

zoom("Challenge 5 of 6 · the fix", "Single-flight 1-s poller, 400 KB in-RAM cache, and Top-25 takedown filter", "cache-fix",
     strip(("fixb", "Mechanism", "Single-flight poller runs 1 MGET/s per pod (50 pods = 50 ops/s on Redis). In-RAM snapshot holds all 201 blobs (400 KB). Takedown filter drops unplayable titles from Top 25 and promotes #11."),
           ("whyb", "Covers, and does not", "Insulates Redis from 1 M reads/s, prevents stampedes during 60-s restarts, and applies takedowns in < 2 s. Needs active probing for stalls > 60 s (Challenge 6).")) + rejl(*ST.rej(5)), [
 "C: On the zoom, three components turn green.", P,
 "C: The Takedown filter.", P,
 "C: The In-RAM snapshot.", P,
 "C: And the Single-flight poller.", P,
 "C: Fifty API pods polling once a second puts a constant fifty reads a second on Redis, and filtering the pre-computed Top twenty-five promotes number eleven to number ten in under two seconds on a takedown.", P,
 "C: Now, because the read path stays up during a writer failure, we need Challenge six to detect when the writer stalls.", P,
 "C: Rejected: a five-second Redis TTL that deletes the key on expiry."],
 cap="C4 component zoom: single-flight poller, in-RAM snapshot, and Top-25 takedown filter")

S(tech(**ST.tech("cache")), ST.say("cache"))
S(tech(**ST.tech("api")), ST.say("api"))

push("What if all fifty API pods restart at once during a bad deployment, or Redis itself fails over?")
S(plain("Challenge 5 of 6 · one level deeper", "Static stability across all three read tiers", cards(
  ("grn", "CDN stale-if-error=60", "If the API deployment blips for 30 s, the Edge CDN serves the last valid Top 10 with zero user-visible errors."),
  ("grn", "In-RAM last-known-good", "If Redis fails over, the poller keeps its last-known-good 400 KB map in pod RAM until Redis returns."),
  ("amb", "Explicit stale flag", "When <code>now - as_of &gt; 15 s</code>, the API marks <code>stale: true</code> so internal tools see the age while viewers still see a list."), cols=3)), [
 "C: Each tier shields the one below it.", P,
 "C: If the API tier blips during a rollout, the CDN's sixty-second stale-if-error serves the last cached Top ten.", P,
 "C: If Redis fails over, each API pod keeps serving its last-known-good four-hundred-kilobyte map in RAM.", P,
 "C: And if as_of age exceeds fifteen seconds, the API flags stale equals true in the JSON."])

say_slide([
  "<b>Atomic Top-25 JSON blob</b>: one Redis <code>SET EX 60</code> every 2 s — zero sorting or joins on read",
  "<b>400 KB in-RAM pod cache + 2-s CDN</b>: collapses 1,000,000 viewer reads/s to 50 Redis reads/s",
  "<b>Instant takedown promotion</b>: API filters unplayable shows out of the Top 25 and promotes #11 in &lt; 2 s"], [
 P, "V: If asked, I'd say: we write one immutable Top-twenty-five JSON blob per region every two seconds with a sixty-second safety TTL.", P,
 "V: Each API pod polls all two hundred and one blobs into four hundred kilobytes of local RAM once a second behind a two-second Edge CDN, turning a million viewer reads a second into fifty Redis polls.", P,
 "V: And caching twenty-five items lets the API filter out a taken-down title in memory and promote number eleven immediately.", "[pause: 1.0]",
 "N: Finally, Challenge six: how would you know it has silently gone stale?"])

# ───────── Challenge 6 · observability: silent staleness vs a quiet news day ─────────
challenge(6, T, "“How would you know it has silently gone stale?”",
          "Your read path is so well cached that when the stream job freezes on a bad watermark or stops expiring old buckets at 2 a.m., the API keeps returning 200 OK in five milliseconds. A frozen leaderboard looks exactly like a quiet evening. How do you detect it?",
          ["N: Challenge six is the operational crux: distinguishing a frozen leaderboard from a steady evening."])

S(trace("Challenge 6 of 6 · the trace", "Two subtle bugs that keep every HTTP dashboard green", [
  ("02:10:00", "Bug A: idle partition freezes watermark; API serves cached blob (" + B("HTTP 200 = 100 %") + ")"),
  ("02:25:00", "Bug B: job writes every 2 s, but broken <code>cms_expire_slot</code> stops subtracting"),
  ("02:40:00", B("as_of is fresh and HTTP is 200, yet 9 p.m. shows stay stuck at #1 at 2:40 a.m."))],
  hedge=("Why churn alerts fail", "A dominant finale keeps the true Top 10 unchanged for an hour — while Bug B still mutates counts.")), [
 "C: Look at two silent bugs.", P,
 "C: In Bug A, an idle partition freezes the watermark at 02:10 a.m. Because our cache insulates reads, HTTP 200s stay at one hundred percent!", P,
 "C: In Bug B, the job writes fresh timestamps every two seconds, but broken bucket subtraction stops expiring old views,", P,
 "C: leaving nine p.m. shows stuck at number one at two forty a.m.", P,
 "C: And rank-churn alerts fail because a real finale stays unchanged for an hour."])

stage("Challenge 6 of 6 · the C4 delta", "V4 adds the Freshness prober for canary, edge as_of, and shadow audits", "v4", [
 "C: Version four adds our final container: the Freshness prober.", P,
 "C: New in V4: the Freshness prober injects a pulsed synthetic canary title, checks the served as-of age through the public CDN and the API, and runs a one-minute shadow SQL recount in ClickHouse."],
 vtag="V4", cap="V4: adds the Freshness prober checking edge as_of age, synthetic canary decay, and ClickHouse shadow ranks")

zoom("Challenge 6 of 6 · the fix", "Measure as_of age at the edge, pulse a canary, and shadow-audit ranks", "obs-fix",
     strip(("fixb", "Mechanism", "1) <b>Edge <code>as_of</code> SLI</b>: page if <code>now - blob.as_of &gt; 15 s</code>. 2) <b>Pulsed canary <code>__canary__</code></b>: 600 views in slot 0 verifies both addition and +600-s subtraction. 3) <b>ClickHouse shadow recount</b> every 1 min."),
           ("whyb", "Covers, and does not", "Catches frozen writers (Bug A) in 15 s, broken expiry (Bug B) in 10 s, and rank drift within 1 min — even when real rankings are static.")) + rejl(*ST.rej(6)), [
 "C: On the API zoom, the Freshness meter and Freshness prober turn green.", P,
 "C: The Freshness meter.", P,
 "C: And the Freshness prober.", P,
 "C: Check one catches Bug A: the prober reads `as_of` on the served blob and pages if `now - as_of` exceeds fifteen seconds. Check two catches Bug B: the prober injects a pulsed wave of views for reserved title `__canary__` — six hundred views in slot zero, ten per slot after. The ranker writes its score into `_canary_count` and the API strips `__canary__` before returning to users. If `_canary_count` fails to rise immediately or fails to drop by six hundred after six hundred seconds, window expiry is broken! Check three compares the served Top ten against a one-minute ClickHouse recount.", P,
 "C: Together they prove the pipeline is emitting, sliding, expiring, and accurate.", P,
 "C: Rejected: alerting when the Top-ten title order has not changed for ten minutes."],
 cap="C4 component zoom: Freshness meter and Freshness prober verifying as_of age, pulsed canary expiry, and shadow ranks")

S(plain("Challenge 6 of 6 · reading the signals", "Symptom pairs: what each combination diagnoses", table(["Primary signal", "Paired with", "Root cause &amp; automated action"], [
  ["<code>now - as_of &gt; 15 s</code> all regions", "one Kafka partition watermark frozen", "idle partition holding watermark → exclude after 10 s idle"],
  ["<code>as_of</code> fresh (&lt; 3 s)", "<code>_canary_count</code> fails to drop at +600 s", "ring or sketch subtraction broken → page &amp; roll back Flink build"],
  ["API <code>as_of</code> fresh (&lt; 3 s)", "CDN <code>X-Leaderboard-As-Of &gt; 15 s</code>", "CDN edge serving stuck cache → purge key &amp; shift CDN weight"],
  ["<code>_canary_count</code> &gt; injected × 1.05", "dedup RocksDB hit rate drops to 0 %", "2-min ID dedup filter disabled or TTL misconfigured"],
  ["ClickHouse top-10 overlap &lt; 0.9", "sketch collision rate &gt; 1 % in 1 region", "botnet key-flooding one region → tighten per-IP rate limit"]], "bt xs mx")), [
 "C: We diagnose incidents from symptom pairs.", P,
 "C: Stale as-of across all regions plus one silent Kafka partition means an idle partition is holding back the watermark — fixed by a ten-second idle timeout.", P,
 "C: Fresh as-of paired with a canary count that fails to drop at six hundred seconds pinpoints broken bucket subtraction.", P,
 "C: Fresh API as-of paired with a stale CDN header pinpoints a stuck CDN edge.", P,
 "C: Canary count five percent above injected paired with zero dedup hits pinpoints a broken ID filter.", P,
 "C: And low ClickHouse overlap in one region paired with high sketch saturation pinpoints a regional key-flooding attack."])

push("What if the prober checks the API directly and sees a fresh two-second blob, while the CDN or the player app's local cache is showing users a thirty-minute-old list?")
S(plain("Challenge 6 of 6 · one level deeper", "Probe through the front door, and close the loop from the player", cards(
  ("grn", "Probe the public CDN URL", "The prober fetches <code>https://api.../v1/trending</code> through external CDN edges without cache-busting, checking <code>X-Leaderboard-As-Of</code>."),
  ("grn", "Client telemetry on POST /v1/views", "When a viewer clicks a show from the Trending carousel, the view beacon carries <code>carousel_as_of</code>; the collector histograms <code>server_ts - carousel_as_of</code>."), cols=2)), [
 "C: We check from outside in.", P,
 "C: The prober queries the public CDN URL without cache-busting headers so it measures the exact response edge viewers get.", P,
 "C: And when a viewer clicks a show in the Trending carousel, the player includes `carousel_as_of` in the view beacon so we histogram real client-observed staleness."])

say_slide([
  "<b><code>as_of</code> age SLI at the CDN edge</b>: pages when <code>now - as_of &gt; 15 s</code>, even if all HTTP responses are 200 OK",
  "<b>Pulsed synthetic <code>__canary__</code> title</b>: proves new views add immediately AND expire at +600 s",
  "<b>ClickHouse shadow recount + client beacons</b>: verifies Top-10 accuracy and real viewer staleness"], [
 P, "V: If asked, I'd say: because our cache hides writer outages from users, HTTP 200s stay green while a leaderboard is frozen, and unchanged rankings can just be a popular finale.", P,
 "V: So we alert on the served watermark age `now - as_of` through the public CDN edge.", P,
 "V: And we inject a pulsed synthetic canary title to verify that counts both add immediately and subtract after six hundred seconds, backed by a one-minute ClickHouse shadow recount.", "[pause: 1.0]",
 "N: Six challenges done. Let's look at when you don't need all this."])
