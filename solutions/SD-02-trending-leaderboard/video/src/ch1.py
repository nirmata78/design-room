from dsl import *
P = "[+]"

title_slide("SD-02 · Staff reference solution", "Trending now &amp; Top-K:<br>sliding windows at 1 M reads/s",
  ["100 B views/month", "1 M reads/s peak", "10-min window", "50 M UGC keys"],
  "A system design round, driven by an interviewer's challenges · L6 / L7", [
 "N: S-D two. Design the real-time Top-ten trending leaderboard for a national streaming platform, at Staff level.", "[pause: 1.2]"])

# ───────────────────────── 1 · prompt, clarifying questions, C4 context ─────────────────────────
chapter(1, "Prompt, questions and context", 0, "Precompute on write, serve from cache, sum before top-K", [
 "C: A Top-ten trending carousel looks like a GROUP BY and an ORDER BY LIMIT ten. In an interview it is one of the sharpest traps in the streaming bank, because reads outnumber writes ten to one, partitions hide the true winner if you merge top-ten lists instead of counts, and a fifty-million-title catalog blows up naive window state by five hundred times."])

qs("Interviewer · the prompt", "“Design a system that shows the current top 10 trending shows across the country in near real time, based on a high-volume stream of ‘someone started watching X’ events.”", [
 "I: Design a system that shows the current top ten trending shows across the country in near real time, based on a high-volume stream of someone started watching X events.", "[pause: 1.5]"])

S(dia("Why it is harder than it looks", "Three traps behind a ten-item list", "tension",
      chip=chips("sum before top-K", "100k shows → 50M clips", "frozen cache vs quiet evening"),
      cap="The partition-merge trap, the 50M-key memory cliff, and the silent freeze"), [
 "C: Here is why this question separates Senior from Staff, in one picture.",
 "C: First, the partition-merge trap. If Show A ranks eleventh on all thirty-two stream partitions with nine hundred views each, it has twenty-eight thousand eight hundred views. If Show B gets a thousand views on one partition and zero everywhere else, and each partition emits only its local Top ten, Show A is dropped by every partition and vanishes.",
 "C: Second, the memory cliff. Exact sliding-window counters for a hundred thousand studio shows take thirty megabytes per region. Open the platform to fifty million user-generated clips across two hundred regions, and exact state jumps to three terabytes.",
 "C: Third, the operational trap. Once you properly cache the read path, a stalled stream job leaves a valid Top ten frozen in Redis while every HTTP dashboard stays green. A frozen leaderboard looks identical to a steady Sunday evening."])

S(plain("Before the design", "What this question grades", table(["Axis", "Weak signal", "Strong signal"], [
  ["<b>Requirements</b>", "Assumes a small catalog; ignores what “trending” means", "Pushes on cardinality (100k vs 50M), read/write ratio, and volume vs velocity"],
  ["<b>Correctness</b>", "Subtracts old events with no state plan; merges local top-10 lists", "Expires 10-s sub-buckets in a ring; sums counts across partitions before top-K"],
  ["<b>Trade-offs</b>", "Queries counters or sorts on every page view", "Precomputes on the write path; serves one immutable cached blob on read"],
  ["<b>Depth</b>", "Names Count-Min Sketch or Flink without sizing state", "Sizes 60 × 10-s sketches (30 MB/region), 1-s hot-key combine, Top-1,000 heap"],
  ["<b>Operations</b>", "Uses a 5-s cache TTL as the freshness mechanism", "Soft/hard TTL with single-flight polling, as-of age SLI, and a pulsed canary"]], "bt xs sig") +
  grade("Reads and writes have wildly different shapes: precompute on write, serve an immutable blob on read.")), [
 "N: Five axes the interviewer scores.", P,
 "N: Requirements: asking whether the key space is a hundred thousand studio titles or fifty million clips, and defending what trending means.", P,
 "N: Correctness: a concrete expiry mechanism for the sliding window, and summing partial counts before taking a top-ten heap.", P,
 "N: Trade-offs: recognizing the read-to-write asymmetry so no read ever touches the counters.", P,
 "N: Depth: sizing the exact ring buffer against a windowed Count-Min Sketch, and handling a twenty-thousand-a-second premiere.", P,
 "N: Operations: detecting when the leaderboard has silently gone stale without triggering a cache stampede.", P,
 "C: My rule for the whole round: the write path turns events into a two-kilobyte blob every two seconds, and the read path only hands out that blob."])

key("The core thesis", [
 "<b>Precompute on write, serve from cache</b>: 1 M reads/s vs 1 list write every 2 s",
 "<b>Expire by sub-bucket, sum before top-K</b>: 60 × 10-s slots; never merge partial top-10 lists",
 "<b>Match state to cardinality</b>: exact rings at 100k titles; windowed Count-Min Sketch + top-1,000 heap at 50M",
 "<b>Prove freshness actively</b>: carry <code>as_of</code> and a synthetic canary title through every window"], [
 P, "V: Reads outnumber writes ten to one and leaderboard updates twenty-five thousand to one, so never sort on read.", P,
 "V: Precompute a ten-minute sliding window of ten-second sub-buckets on the write path, and sum across partitions before taking a top-K heap.", P,
 "V: Bound fifty million keys with a windowed Count-Min Sketch plus a heavy-hitter heap.", P,
 "V: And serve an immutable snapshot blob whose freshness is proved by a live canary."],
 heading="Four decisions that hold the design together")

S(plain("Requirements · the scale line", "Four numbers every estimate traces back to", '<div class="tiles" style="--n:4">'
  '<div class="tile blue"><b>100 B · 1 T</b><span>view-starts · leaderboard reads a month</span></div>'
  '<div class="tile"><b>10 min · 30 d</b><span>live sliding window · minute baseline history</span></div>'
  '<div class="tile red"><b>100 k/s · 1 M/s</b><span>Sunday 9 p.m. writes (1 show at 20 k/s) · reads</span></div>'
  '<div class="tile"><b>100 k → 50 M</b><span>studio shows → UGC clips across 200 regions</span></div></div>' +
  line("Size for the Sunday 9 p.m. premiere peak: 100,000 view-starts/s, 1,000,000 reads/s, and one finale at 20,000/s.", "a")), [
 "C: Let's lock the scale line first.", P,
 "C: One hundred billion view-start events a month, and one trillion leaderboard reads a month.", P,
 "C: The live leaderboard counts a ten-minute sliding window, while thirty days of one-minute regional snapshots are kept for velocity baselines and audits.", P,
 "C: At the Sunday nine p.m. peak, writes hit one hundred thousand view-starts a second, with one season finale taking twenty thousand a second. Reads hit one million a second.", P,
 "C: And the catalog starts at one hundred thousand studio titles, then expands to fifty million user-generated clips across two hundred regions.", P,
 "C: So I size for the Sunday peak: a hundred thousand writes a second, one million reads a second, and one hot title at twenty thousand."])

def clar(n, q, a, ask, ans, so):
    S(f'<div class="who">Clarifying question {n} of 5</div><div class="qq">{q}</div><div class="ans">{a}</div>',
      ["C: " + ask, P, "I: " + ans, "C: " + so], cls="qs")

clar(1, "What does “trending” mean, and how often does it refresh?",
     "Start with view-start count over the last 10 minutes, refreshed every 5 seconds.",
     "How are we defining trending — raw view-starts over a sliding window, or velocity against a show's baseline — and how fresh must it be?",
     "Start with a simple count over a sliding ten-minute window, refreshed within five seconds.",
     "A ten-minute sliding count refreshed every five seconds is our baseline, and I'll make sure our bucketed state can also score velocity lift over a seven-day baseline.")

clar(2, "How many titles exist — is the key space bounded or unbounded?",
     "Start with ~100,000 studio shows. Yes, it can grow to 50 million user-generated clips.",
     "How many distinct titles can appear? Is it a bounded catalog of a hundred thousand shows, or can it grow to tens of millions of user-generated clips?",
     "Start with a hundred thousand titles. And yes, phase two opens up user-generated content, around fifty million active keys.",
     "That hundred-thousand to fifty-million jump is the memory crux. I'll use exact ring buffers first and show the exact crossover to a windowed Count-Min Sketch.")

clar(3, "Must the ranking be exact, and can events arrive twice?",
     "Approximate ranking is fine if heavy hitters are accurate. Players retry on flaky mobile networks.",
     "Must the Top-ten count be exact to the single view, and do players retry on network drops?",
     "Approximate ranking is fine as long as the heavy hitters are right. Players do retry on network errors.",
     "So I'll require five seconds of playback dwell before the player mints a beacon with a UUIDv7 event ID, deduplicate retries over two minutes, and keep sketch error under a tenth of a percent.")

clar(4, "What is the read volume compared to writes?",
     "Very high — shown on every home screen and dashboard: 1,000,000 reads/s at peak.",
     "How heavy is read traffic compared to the write stream?",
     "Very high. It sits on the home screen for every user and dashboard, around a million reads a second at peak.",
     "One million reads a second against one refresh every two seconds is a twenty-five-thousand-to-one asymmetry. Reads must never touch the stream counters.")

clar(5, "Is this one national list, or per-region too?",
     "National Top 10 first; Top 10 across 200 metro regions is the scale expansion.",
     "Do we serve one national Top ten, or per-region Top-ten lists too?",
     "National Top ten first, and Top ten across two hundred metro regions as the expansion target.",
     "Two hundred regions multiplies our state by two hundred and sets a classic trap if someone tries to sum regional Top-ten lists.")

S(plain("Requirements · functional", "Four capabilities the system must deliver", cards(
  ("", "FR1 · Ingest view-starts", "Accept 5-s dwell beacons with a client-minted event ID; resolve Geo-IP region; ack once durable."),
  ("grn", "FR2 · Sliding 10-min Top-K", "Rank the Top 10 over a sliding 10-minute window, expiring views past 600 s and scoring velocity lift."),
  ("amb", "FR3 · National &amp; regional reads", "Serve the national Top 10 and 200 regional Top-10 lists pre-joined with title metadata and posters."),
  ("red", "FR4 · 50M keys &amp; takedowns", "Scale from 100k shows to 50M UGC clips in bounded RAM, and remove pulled titles within 5 seconds."))), [
 "C: Four functional requirements.", P,
 "C: FR1: ingest view-start beacons after five seconds of dwell, carrying a device-minted event ID, resolve Geo-IP region, and acknowledge once durable.", P,
 "C: FR2: compute the Top-ten ranking over a sliding ten-minute window, aging out views older than ten minutes smoothly and scoring velocity lift.", P,
 "C: FR3: serve the national Top ten and two hundred regional Top-ten lists, pre-joined with title names and poster URLs.", P,
 "C: And FR4: scale from a hundred thousand studio titles to fifty million clips in bounded memory, while filtering emergency takedowns in under five seconds."])

S(plain("Requirements · non-functional", "Quantified targets that shape the architecture", '<p class="chips">initial targets, traceable to the scale line</p><div class="tiles" style="--n:4">'
  '<div class="tile blue"><b>100 k/s · 30 ms</b><span>peak write ingest · ack p99</span></div>'
  '<div class="tile blue"><b>1 M/s · 20 ms</b><span>peak leaderboard reads · edge p99</span></div>'
  '<div class="tile"><b>≤ 5 s</b><span>end-to-end staleness budget, p99</span></div>'
  '<div class="tile red"><b>≤ 8 GB · 99.99 %</b><span>total window state at 50M keys · read availability</span></div></div>' +
  line("A stream restart or checkpoint pause must never cause a read error or an empty carousel.", "a")), [
 "C: The non-functional targets.", P,
 "C: One hundred thousand view-starts a second at peak, acknowledged within thirty milliseconds at p99.", P,
 "C: One million leaderboard reads a second at peak, served in under twenty milliseconds at p99.", P,
 "C: End-to-end staleness at most five seconds at p99.", P,
 "C: Total cluster window state under eight gigabytes even at fifty million titles across two hundred regions, with four nines of read availability.", P,
 "C: And a stream restart must never cause a read error or an empty carousel."])

S(plain("Requirements · properties", "Safety and liveness, each with a slug", cards(
  ("red", pid("S1"), "Counted inside its 600-s window; subtracted once when its 10-s bucket expires."),
  ("red", pid("S2"), "Partial counts summed across all partitions before any Top-K truncation."),
  ("red", pid("S3"), "Never under-counted; sketch over-count bounded by εN with probability 1 − δ."),
  ("grn", pid("L1"), "New views reach the served Top-10 snapshot within 5 s p99, proved by a canary."),
  ("grn", pid("L2"), "Reads finish in < 20 ms from cache, insulated from write spikes or restarts."), cols=3)), [
 "C: Five properties with descriptive slugs. Safety first.", P,
 f"V: {ps('S1')}: every view is counted during its ten-minute window and subtracted once when its ten-second bucket expires.", P,
 f"V: {ps('S2')}: partial counts are summed across all partitions before any Top-K truncation.", P,
 f"V: {ps('S3')}: under approximate counting, a title is never under-counted and its over-count is bounded by epsilon N.", P,
 f"C: And liveness. {ps('L1')}: the served leaderboard reflects new view-starts within five seconds at p99.", P,
 f"C: {ps('L2')}: reads complete in under twenty milliseconds from cache, insulated from write spikes and restarts."])

S(plain("Requirements · scope", "What we build today, and what is out on purpose", cards(
  ("grn", "In scope", "Beacon intake, Geo-IP mapping, 2-min retry dedup, 10-min sliding window (exact &amp; sketch), 200 regional + national Top-10, velocity baseline, blob cache, takedown filter, canary prober."),
  ("red", "Out, on purpose", "Personalized per-user recommendations. Video encoding, DRM and media chunk CDN. User billing and royalties. Deep ML botnet classifiers.")) +
  line("Video playback runs on its own media CDN; our system only sees the 160-byte view-start beacon.", "")), [
 P, "C: In scope: beacon intake, Geo-IP resolution, retry dedup, the ten-minute sliding window in exact and sketch modes, national and two hundred regional Top-ten lists, velocity baselines, the blob cache, takedown filtering, and the canary prober.", P,
 "C: Out on purpose: personalized recommendations, video transcoding and playback CDN, royalty billing, and ML botnet classifiers.", P,
 "C: We never touch video bytes — only the one-hundred-and-sixty-byte view-start beacon after five seconds of playback."])

stage("C4 level 1 · system context", "The system in its context: sync HTTP edges, async catalog and alerts", "c4-context", [
 "C: Here is the C4 level-one system context.", P,
 "C: On the left, player apps send batched view-start beacons over HTTPS after five seconds of playback.", P,
 "C: In the center sits our Trending leaderboard system.", P,
 "C: At the top, viewers fetch the current Top-ten list over HTTPS at up to one million requests a second.", P,
 "C: On the right, we consume an event stream from the Catalog service carrying title names, posters and takedown flags.", P,
 "C: And at the bottom, our freshness prober pushes staleness and canary SLIs to alerting and on-call."],
 cap="C4 system context: player beacons in, cached leaderboard reads out, catalog stream and alerting beside it")

key("The core", [
 "<b>Write path precomputes</b>: 100k events/s → 60 × 10-s sub-buckets → 2 KB regional snapshot every 2 s",
 "<b>Read path only hands out blobs</b>: 1 M reads/s served from CDN and API pod RAM",
 "<b>Counts merge before Top-K</b>: complete per-title totals first, min-heap second"], [
 P, "V: The core is three things. The write path precomputes the sliding window in ten-second sub-buckets and emits a two-kilobyte snapshot every two seconds.", P,
 "V: The read path only hands out that immutable snapshot from edge and pod memory.", P,
 "V: And partial counts are always summed by title before any Top-K heap truncates the list.", "[pause: 0.8]",
 "N: Notice how the candidate locked the read-write asymmetry, the cardinality cliff, and the five properties before drawing any internals."],
 heading="Three invariants before we draw V1")
