from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])

# ───────────────────────── 5 · when you don't need all this ─────────────────────────
chapter(5, "When you don't need all this", 4, "The single-Redis design at 20× lower scale, and the crossover number", [
 "C: Chapter five: when you don't need all this. Here is the much simpler architecture that works at smaller scale, what it gives up, and the exact crossover number from chapter two."])

zoom("Alternate path", "One Redis instance with 10-second ZSET buckets and ZUNIONSTORE", "alt",
     strip(("fixb", "How it works", "Collector runs a Lua script on one Redis primary: <code>ZINCRBY trending:{region}:{t//10} 1 title_id</code> with <code>EXPIRE 660</code>. Every 2 s a worker runs <code>ZUNIONSTORE</code> across the last 60 buckets and caches the Top-25 JSON."),
           ("case", "What it gives up", "All titles live in Redis sorted sets (~50k keys max); single-thread write ceiling (~50k ops/s); no replayable Kafka log; no 30-day ClickHouse baseline.")), [
 "C: The alternate path: no Kafka, no Flink, no Count-Min Sketch, and no ClickHouse.", P,
 "C: One Redis primary does it all, marked ALTERNATE.", P,
 "C: The collector calls a Redis Lua script that checks a two-minute dedup key and runs ZINCRBY on a ten-second bucketed sorted set with a six-hundred-and-sixty-second TTL. Every two seconds a background worker runs ZUNIONSTORE over the last sixty buckets and caches the Top-twenty-five JSON blob.", P,
 "C: What it gives up: every active title lives in Redis RAM, writes share one thread, and there is no replayable log or thirty-day velocity baseline."],
 cap="The alternate path: collector increments 10-s Redis ZSET buckets directly; background worker runs ZUNIONSTORE")

key("Alternate · the crossover", [
 "<b>Write ceiling</b>: one Redis primary handles ~50,000 scripted <code>ZINCRBY</code>/s; we peak at <code>100,000/s</code> (+200 regions)",
 "<b>Union ceiling</b>: <code>ZUNIONSTORE</code> across 60 buckets × 200 regions works up to ~<code>50,000 active titles</code>",
 "<b>The rule</b>: below <code>5,000 view-starts/s</code> and <code>50,000 studio titles</code>, ship the single-Redis ZSET design"], [
 P, "C: Where is the crossover? One Redis primary handles about fifty thousand scripted updates a second, whereas we peak at one hundred thousand view-starts a second across two hundred regions.", P,
 "C: And ZUNIONSTORE across sixty buckets every two seconds stalls the Redis thread once active keys pass fifty thousand.", P,
 "V: Below five thousand view-starts a second and fifty thousand studio titles, I'd ship the single-Redis ZUNIONSTORE design, and switch to Kafka plus Flink rings and sketches when writes pass ten thousand a second or user-generated clips launch.", "[pause: 0.8]"],
 heading="When the single-Redis design wins")

# ───────────────────────── 6 · recap ─────────────────────────
chapter(6, "Recap", 5, "The final C4 design, inside both containers, the stack, and follow-ups", [
 "C: Chapter six: the recap. Let's review the final C4 container view, both level-three component views, the stack against its rivals, and the top follow-up questions."])

stage("Recap · the final container view", "V4 with every mechanism placed on the box that carries it", "recap", [
 "C: Version four, on the same layout as Version one.", P,
 "C: The collector resolves Geo-IP and clamps skewed timestamps.", P,
 "C: The Kafka log is keyed by event ID across thirty-two partitions so a hot finale never pins one broker.", P,
 "C: The Flink window counter runs Mechanisms one through four: two-minute ID dedup, the one-second dual-key combiner, sixty-slot ten-second rings, and the windowed Count-Min Sketch.", P,
 "C: ClickHouse stores thirty days of one-minute baselines for velocity lift and shadow audits.", P,
 "C: Redis holds Mechanism five: one immutable Top-twenty-five JSON blob per region with a sixty-second safety TTL.", P,
 "C: The Go Leaderboard API caches all two hundred and one blobs in four hundred kilobytes of pod RAM and filters takedowns.", P,
 "C: The Edge CDN shields the API with a two-second max-age and stale-while-revalidate.", P,
 "C: And the Freshness prober runs Mechanism six: checking edge as-of age, the pulsed canary show, and ClickHouse shadow ranks."],
 vtag="V4", cap="Final C4 container view (V4) with mechanism badges M1–M6")

stage("Recap · inside the window counter", "Every component of the Flink aggregator and the mechanism it carries", "recap-win", [
 "C: Inside the Flink window counter.", P,
 "C: Time and dedup clamps clocks and drops retried event IDs over two minutes.", P,
 "C: The Local combiner sums views for one second and emits both regional and NATIONAL deltas.", P,
 "C: The Sub-window ring expires ten-second buckets in O-of-one time.", P,
 "C: The Count-Min Sketch bounds fifty million clips in thirty megabytes per region.", P,
 "C: The Top-K ranker maintains disjoint Top-one-thousand heaps and scores velocity lift.", P,
 "C: The Snapshot writer emits the pre-joined Top-twenty-five JSON blob every two seconds.", P,
 "C: And fifteen-second async checkpoints recover the ten-minute window on failover."],
 cap="C4 component recap: inside the window counter")

stage("Recap · inside the leaderboard API", "How the serving tier handles 1 M reads/s and instant takedowns", "recap-api", [
 "C: Inside the Leaderboard API.", P,
 "C: The HTTP handler serves Top-ten responses with two-second stale-while-revalidate headers.", P,
 "C: The Takedown filter removes unplayable titles from the Top twenty-five and promotes number eleven in under two seconds.", P,
 "C: The In-RAM snapshot table holds all two hundred and one blobs in four hundred kilobytes of RAM.", P,
 "C: The Single-flight poller refreshes those blobs from Redis once a second in one MGET.", P,
 "C: And the Freshness meter exposes the served as-of age and canary count."],
 cap="C4 component recap: inside the leaderboard API")

S(plain("Recap · the trade-offs", "The stack, against the rivals an interviewer will name",
  table(["Container", "Choice", "Rejected", "The deciding reason"], ST.summary(), "bt xs mx")),
  ST.summary_say() + [
 "N: Naming a product is not the signal. Naming the property or number that rules out its rival is."])

S(plain("Recap · common mistakes", "Six traps that sink otherwise strong candidates on SD-02", table(["Mistake", "Instead"], [
  ["Sorting or querying counters on read", "precompute on write; serve an immutable 2 KB blob from RAM &amp; CDN"],
  ["“Subtract old events” with no state model", "60 × 10-s circular sub-buckets + a running <code>rolling_sum</code>"],
  ["Merging per-partition or per-region Top-10 lists", "sum counts by title first (1-s combiner + <code>NATIONAL</code> region 201)"],
  ["Keying the raw Kafka topic by <code>title_id</code>", "key raw log by <code>event_id</code> + 1-s local combiner for hot shows"],
  ["5-second Redis delete TTL for freshness", "2-s atomic overwrite with a 60-s safety TTL + single-flight polling"],
  ["Alerting only on HTTP 500s or unchanged order", "edge <code>as_of</code> age SLI + pulsed <code>__canary__</code> title + shadow recount"]], "bt xs mx")), [
 "N: Six mistakes to avoid.", P,
 "N: Sorting or querying counters on read. Instead, precompute on write and serve a two-kilobyte blob.", P,
 "N: Saying subtract old events without a state layout. Instead, rotate sixty ten-second sub-buckets.", P,
 "N: Merging partition or regional Top-ten lists. Instead, sum counts by title first and emit NATIONAL as virtual region two hundred and one.", P,
 "N: Keying the raw log by title ID. Instead, key by event ID and combine locally for one second.", P,
 "N: Using a five-second delete TTL. Instead, overwrite atomically every two seconds with a sixty-second safety TTL.", P,
 "N: And alerting only on HTTP errors or rank changes. Instead, alert on edge as-of age and a pulsed synthetic canary."])

followups([
  ("Personalized “Trending for you” by genre?", "emit 20 genre sub-lists (4,000 blobs = 8 MB in API RAM) and intersect with user genres"),
  ("24-hour and 7-day trending tabs?", "query ClickHouse <code>baseline</code> rollups every 30 s and cache as immutable blobs"),
  ("Botnet view-stuffing a clip into Top 10?", "dedup by <code>(user_id, title_id)</code> over 10 min in RocksDB + require signed playback tokens"),
  ("Global multi-continent Top 10?", "run regional pipeline per continent and stream 1-s <code>(GLOBAL, title_id, delta)</code> summaries"),
  ("Live-updating open home screens?", "push 400-byte rank diffs over Server-Sent Events only when Top-10 order changes")], [
 "C: Five follow-ups to be ready for.", P,
 "C: Personalized trending by genre: emit twenty genre lists per region — eight megabytes in API RAM — and blend the user's top genres.", P,
 "C: Twenty-four-hour and seven-day tabs: query ClickHouse minute baselines every thirty seconds.", P,
 "C: Botnet view-stuffing: deduplicate by user ID and title ID over the ten-minute window so one account counts once.", P,
 "C: Global multi-continent Top ten: stream one-second pre-combined title deltas from each continent to a global ranker.", P,
 "C: And live home-screen updates: push rank diffs over Server-Sent Events when the Top-ten order changes."])

key("The close", [
 "<b>Precompute on write, serve an immutable blob on read</b>: 1 M reads/s → 50 Redis reads/s",
 "<b>Expire by 10-s sub-bucket, sum before Top-K</b>: 60-slot rings + 1-s dual-key combiner",
 "<b>Bound 50M keys, prove freshness live</b>: 30 MB/region Count-Min Sketch + pulsed <code>__canary__</code> show"], [
 P, "V: Precompute on the write path and serve an immutable two-kilobyte blob on the read path.", P,
 "V: Expire views smoothly with sixty ten-second sub-buckets, and always sum partial counts across partitions and regions before taking a Top-K heap.", P,
 "V: Bound fifty million keys in thirty megabytes per region with a windowed Count-Min Sketch plus exact Top-one-thousand rings, and prove freshness with an edge as-of SLI and a pulsed canary.", "[pause: 1.0]",
 "C: Thanks for watching. The written reference design, generated from this same script, is linked below."],
 heading="SD-02 · Trending now / Top-K leaderboard")
