from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])

# ───────────────────────── 5 · when you don't need all this ─────────────────────────
chapter(5, "When you don't need all this", 4, "The simpler design, and the number where it stops being enough", [
 "C: Chapter five: before the recap, it is just as important to state when you don't need a Kafka fan-out fleet, three author tiers, and a twelve-terabyte Redis cluster — and the exact number where you do."])

zoom("Alternate path", "One feed server pulls on a miss and caches the reader's feed for 60 seconds", "alt",
     strip(("fixb", "How it works", "No Kafka, no fan-out workers, no precomputed timelines. One stateless <code>Feed server</code> writes posts to PostgreSQL (with an <code>(author_id, created_at DESC)</code> index) and caches each reader's merged feed in Redis for 60 seconds."),
           ("case", "What it gives up", "Up to 60 seconds of staleness on a cache hit, and a 200-way index query on every cache miss (or when a user pulls to refresh).")), [
 "C: Here is the alternate design at ten to a hundred times smaller scale: no Kafka event log, no fan-out workers, no precomputed timelines, and no celebrity tier router.", P,
 "C: One stateless feed server, marked alternate.", P,
 "C: When an author posts, the server writes the row to PostgreSQL with a composite index on author ID and created-at descending. When a reader opens the app, the server checks Redis for a cached feed result for that viewer. On a hit, it returns in two milliseconds; on a miss, it queries the two hundred followees' recent posts from PostgreSQL read replicas, ranks them, and caches the result for sixty seconds.", P,
 "C: What it gives up, named precisely: up to sixty seconds of staleness while a cached result lives, and a two-hundred-author index query on every cache miss or pull-to-refresh."], cap="The alternate path: pull on cache miss with a 60-second per-reader result cache")

key("Alternate · the crossover", [
 "<b>At 1,000 opens/s peak (~5 M DAU)</b> with an 80 % 60 s cache hit rate: <code>200 misses/s × 200 followees = 40,000</code> index reads/s",
 "<b>One PostgreSQL read-replica cluster handles 40,000 index reads/s</b> easily — no fan-out pipeline needed",
 "<b>We peak at 90,000 opens/s (18 M reads/s on misses)</b>: ninety times past the crossover"], [
 "[+]",
 "C: Where is the crossover number from chapter two? At a thousand feed opens a second at peak — roughly five million daily active users — an eighty-percent hit rate on a sixty-second result cache leaves two hundred misses a second. Times two hundred followees, that is forty thousand index reads a second.",
 "[+]",
 "V: Below about a thousand feed opens a second at peak, roughly five million daily active users, I would ship the pull-plus-result-cache design on a handful of PostgreSQL read replicas,",
 "[+]",
 "V: and state the crossover metrics — cache-miss merge latency and replica read IOPS — that trigger building the push fan-out pipeline. At ninety thousand opens a second, we are ninety times past that line.", "[pause: 0.8]"], heading="When the simpler design wins")

# ───────────────────────── 6 · recap ─────────────────────────
chapter(6, "Recap", 5, "The final design, the component views, the trade-offs, and follow-ups", [
 "C: Chapter six, the recap: the final container view with every mechanism badged in place, both level-three component views we opened, the technology stack against its rejected rivals, the common mistakes, and the follow-up questions an interviewer asks next."])

stage("Recap · the final container view", "Where every mechanism landed on the master container layout", "recap", [
 "C: Version three, our final container view — the exact same layout as version one, with four containers added and every mechanism badged.", P,
 "C: The post service: client idempotency keys and a transactional outbox.", P,
 "C: The posts store: sharded PostgreSQL by time-ordered post ID, plus Cassandra for per-author range scans.", P,
 "C: Post events in Kafka: keyed by author ID, split into fast and general priority lanes.", P,
 "C: Fan-out workers: three author tiers with hysteresis, pushing only to active followers.", P,
 "C: The timeline cache in Redis Cluster: five-hundred-ID sorted sets per viewer and hundred-ID recent lists per celebrity.", P,
 "C: The post cache in an isolated Memcached pool: fifty-key multi-gets, five-minute TTL, and a one-hour tombstone set.", P,
 "C: And the feed service: read-time visibility filtering, an eighty-millisecond ranking deadline, and rate-limited rebuilds."], vtag="V3", cap="The final C4 container view with its seven mechanism badges")

stage("Recap · the whole data model", "The physical model once, and which challenge added what", "erd-physical", [
 "C: The whole physical model, once. Chapter three built the post and the author index. Challenge one added the outbox and the timeline cache, challenge two the author tier, challenge three the post cache and the recently-removed set, and challenge four the session snapshot. Only the post table is truth; everything below it can be rebuilt."],
 cap="The physical model: post is truth; the author index is durable and derived; the caches are rebuildable")

stage("Recap · inside the fan-out workers", "Every component touched in Challenge 2, badged", "recap-fanout", [
 "C: One level down, inside the fan-out workers container.", P,
 "C: The event consumer drains the fast lane ahead of the general lane and commits the Kafka offset last.", P,
 "C: The tier router applies the ten-thousand and hundred-thousand follower thresholds with a fifty-thousand hysteresis floor.", P,
 "C: The follower pager streams followers a thousand at a time from the social graph.", P,
 "C: The active filter keeps thirty-day active followers for push and twenty-four-hour active followers for the mid tier.", P,
 "C: The timeline writer pipelines idempotent ZADDs keyed by post ID and trims to five hundred.", P,
 "C: And the celebrity writer appends one entry to the celebrity's recent-hundred list."],
 cap="C4 component recap: fan-out workers")

stage("Recap · inside the feed service", "Every component touched in Challenges 4, 5 and 6, badged", "recap-feed", [
 "C: And one level down inside the feed service.", P,
 "C: The candidate merger combines the viewer's Redis timeline with followed celebrity lists and top close ties, deduplicating by post ID.", P,
 "C: The visibility filter drops blocked, muted and unfollowed authors.", P,
 "C: The ranking client enforces the hard eighty-millisecond deadline and falls back to recency plus close-tie affinity.", P,
 "C: The cursor paginator slices the pinned five-minute session snapshot strictly after score and post ID.", P,
 "C: The post hydrator runs one fifty-key multi-get against Memcached and drops tombstones.", P,
 "C: The timeline rebuilder protects Cassandra on shard misses with per-user singleflight and a five-hundred-per-second token bucket.", P,
 "C: And the synthetic prober measures post-to-visible freshness across all three tiers every minute."],
 cap="C4 component recap: feed service")

S(plain("Recap · the trade-offs", "The stack, against the rivals each choice beat", table(["Container", "Choice", "Rejected", "The deciding reason"], ST.summary(), "bt xs mx")), ST.summary_say() + [
 "N: Notice that every product name in that table is justified by the property its rival fails on: memory footprint, ACID outbox, replayability, or cache isolation."])

S(plain("Recap · the mistakes", "What costs the most points in a news-feed round", table(["Mistake", "Instead"], [
  ["Defending pure push or pure pull alone", "hybrid fan-out with a threshold derived from write freshness (&lt; 5 s) and read merge (&lt; 20 stars)"],
  ["Storing 1 KB post bodies in every follower's timeline", "16-byte post IDs in Redis (4 TB vs 250 TB), hydrated from one Memcached post cache"],
  ["Chasing deletes and blocks across millions of timelines", "filter blocked authors at merge and drop deleted posts at hydration; cleanup is lazy"],
  ["Offset pagination (<code>?offset=50</code>) on a live feed", "a <code>(score, post_id)</code> cursor over a 5-minute ranked session snapshot"],
  ["Unbounded waits on ranking and unthrottled cache-miss rebuilds", "an 80 ms ranking deadline with fallback, and singleflight + a 500/s rebuild token bucket"],
  ["Watching only CPU and HTTP 200 latency dashboards", "synthetic authors and followers per tier measuring <code>post-to-visible</code> freshness"]], "bt xs mx")), [
 "N: Six common mistakes that cost the most points in this round.", P,
 "N: Picking pure push or pure pull and defending it. Instead, use a hybrid with a threshold derived from both sides of the arithmetic.", P,
 "N: Storing post bodies in timelines. Instead, store sixteen-byte post IDs — four terabytes instead of two hundred and fifty — and hydrate from an isolated post cache.", P,
 "N: Chasing deletes across millions of timelines. Instead, filter visibility on the read path so a delete is one write.", P,
 "N: Using integer offsets for pagination. Instead, encode score and post ID in the cursor over a session snapshot.", P,
 "N: Waiting forever on ranking or running unthrottled cache-miss rebuilds. Instead, put an eighty-millisecond deadline on ranking and a token bucket on rebuilds.", P,
 "N: And watching only server uptime. Instead, probe post-to-visible freshness per tier with synthetic accounts."])

followups([
  ("48-hour chronological catch-up as default tab", "materialise a 48 h ZSET of IDs per active user (~2× Redis RAM), priced first"),
  ("Like and comment counts on hydrated posts", "fetch from a separate sharded counter cache alongside post hydration"),
  ("Active-active across three global regions", "home each viewer's timeline locally; replicate Kafka events and timeline backups"),
  ("Close-Friends or paid subscriber-only posts", "tag audience on post row; fan out to sublist and verify in read-time filter"),
  ("EM layer: sequencing the build across teams", "pull+cache MVP → shadow push → celeb tiers; Publish, Fan-out, Serving teams")], [
 "C: Five follow-up questions an interviewer commonly asks next, and where to start on each.", P,
 "C: If forty-eight-hour chronological catch-up becomes the default tab rather than a rare feature, it earns its own forty-eight-hour sorted set of IDs per active viewer, roughly doubling Redis memory.", P,
 "C: Like and comment counts change thousands of times a second on viral posts, so they are fetched from a separate counter cache alongside post hydration rather than rewriting the Memcached post body on every like.", P,
 "C: For multi-region active-active, each viewer's timeline is homed in their primary region, Kafka post events replicate across regions, and the cross-region timeline replica serves failovers.", P,
 "C: Close-friends or subscriber-only posts carry an audience tag on the post row, fan out only to that sublist, and are verified by the read-time visibility filter at hydration.", P,
 "C: And at the manager layer: ship the chapter-five pull-plus-cache MVP first, shadow-write push timelines before cutting over by cohort, and split ownership across three team seams — publish, fan-out and timelines, and feed serving."])

key("The close", [
 "<b>Push 16-byte post IDs</b> to active followers below the line; <b>pull celebrities</b> at read time",
 "<b>Derive the threshold from arithmetic</b> (10 k / 100 k with hysteresis) — zero backfill on crossing",
 "<b>Keep correctness on the read path</b>, and give every dependency a <b>deadline, a fallback, and a freshness probe</b>"], [
 P, "V: A home feed is a materialised view: push sixteen-byte post IDs to active followers of ordinary accounts, and pull celebrities at read time.", P,
 "V: Derive the threshold from both sides of the arithmetic with hysteresis so crossing needs no backfill.", P,
 "V: Keep every correctness rule on the read path, and give every dependency — ranking, timeline shards, and fan-out lanes — a hard deadline, a degraded fallback, and a synthetic freshness probe.", "[pause: 1.0]",
 "C: Thanks for watching. The written reference design, generated from this same source, is linked below."], heading="News feed: push for most, pull the few, filter on read")
