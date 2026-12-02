from dsl import *
P = "[+]"

title_slide("SD-08 · Staff reference solution", "News feed &amp; home timeline:<br>push for most, pull the few",
  ["500 M DAU", "90,000 opens/s peak", "110 M-follower tail", "p99 ≤ 200 ms"], "A system design round, driven by an interviewer's challenges · L6 / L7", [
 "N: S-D eight. Design a news feed and home timeline, at Staff level.", "[pause: 1.2]"])

# ───────────────────────── 1 · prompt, clarifying questions, C4 context ─────────────────────────
chapter(1, "Prompt, questions and context", 0, "Push post IDs for ordinary accounts; pull celebrities; filter on read", [
 "C: The news feed is the question everyone has studied. Push or pull, and every textbook says: both. Interviewers keep asking it anyway, because the grade is not on the word hybrid. It is on what comes after it: where the threshold sits and the arithmetic that puts it there, what happens when an account crosses it overnight, how a deleted post disappears from millions of precomputed timelines, and how the feed stays inside two hundred milliseconds when the ranker is slow or a cache shard is lost."])

S(plain("Before you watch", "What this video assumes, and what it explains", cards(
  ("blu", "Assumed: you know these", "C4 diagrams (context, container, component) · SQL transactions · Kafka topics, partitions and consumer offsets · a cache in front of a database · back-of-the-envelope arithmetic."),
  ("grn", "Explained here, before it is used", "<b>A timeline as a sorted set</b> and <b>time-ordered 64-bit IDs</b>: three slides at the end of this chapter. For more depth, the theory chapter <i>Feeds and fan-out</i> (<code>theory/11-feeds-and-fan-out.md</code>)."))), [
 "C: Before we start, what this video assumes.", P,
 "C: You should know C4 diagrams, SQL transactions, Kafka topics and consumer offsets, a cache in front of a database, and back-of-the-envelope arithmetic. Those aren't explained here.", P,
 "C: Two small things are explained, because the numbers and the data model lean on them: a timeline stored as a sorted set, and a post ID that sorts by time. Three slides at the end of this chapter. The theory chapter on feeds and fan-out goes deeper."])

qs("Interviewer · the prompt", "“Design the home feed for a social network with a billion users: the ranked list of posts a user sees when they open the app.”", [
 "I: Design the home feed for a social network with a billion users: the ranked list of posts a user sees when they open the app.", "[pause: 1.5]"])

S(dia("Why it is harder than it looks", "The follower distribution spans six orders of magnitude", "hook",
      chip=chips("median ~200 followers", "top 1 %: 10 k–100 k", "celebrity tail: 110 M"), cap="One post copied per follower: harmless for the median, fatal for the tail"), [
 "C: Here is the hook, as one picture: the follower distribution across six orders of magnitude.",
 "C: For ninety-nine percent of authors, the median follower count is around two hundred. Precomputing a feed by pushing a post ID into each follower's list is two hundred Redis inserts: under two milliseconds. In the top one percent, a creator has ten thousand to a hundred thousand followers. And at the tail, a celebrity has over a hundred million.",
 "C: If I push every post to every follower, one celebrity post is a hundred and ten million writes, fifteen minutes of the whole fan-out fleet. If I pull everything at read time, every feed open merges two hundred authors on the spot. The tail decides the architecture, and correctness has to live on the read path."])

S(plain("Before the design", "What this question grades", table(["Axis", "Weak signal", "Strong signal"], [
  ["<b>Requirements</b>", "“Friends' posts sorted by time”", "Asks the follower distribution and finds the tail; asks “twice or never?”"],
  ["<b>Correctness</b>", "Post bodies copied into timelines; deletes chased", "16-byte IDs only; hydrated from one post cache; visibility filtered on read"],
  ["<b>Trade-offs</b>", "Picks pure push or pure pull and defends it", "Hybrid with a threshold derived from arithmetic, hysteresis, active-only fan-out"],
  ["<b>Depth</b>", "Stops at “add a Redis cache”", "Crossing the threshold without backfill; singleflight rebuilds; ranking deadline"],
  ["<b>Operations</b>", "CPU and HTTP 200 dashboards", "Freshness SLI from synthetic accounts per tier; quality metrics; the RAM lever"]], "bt xs sig") +
  grade("“Hybrid” earns nothing alone. The threshold arithmetic, the crossing rules, and read-path correctness do.")), [
 "N: What this question grades, across five axes.", P,
 "N: Requirements: asking for the follower distribution to uncover the celebrity tail, and asking whether a duplicate or a missed post is worse.", P,
 "N: Correctness: storing post IDs rather than bodies, hydrating from one post cache, and enforcing deletes and blocks on the read path.", P,
 "N: Trade-offs: deriving the push-versus-pull threshold from both sides of the arithmetic, and skipping inactive followers.", P,
 "N: Depth: handling an account that crosses the threshold without a backfill, controlling a shard-loss rebuild stampede, and putting a hard deadline on ranking.", P,
 "N: Operations: measuring post-to-visible freshness with synthetic accounts in every tier, and knowing the levers on the memory bill.", P,
 "C: And the question I'll keep in front of me all round: where does truth live, and where are the copies? Because a feed is full of copies."])

key("The thesis", [
 "<b>A home feed is a materialised view</b>: cheap to read for almost everyone, impossible to precompute for a few",
 "<b>Push post IDs to active followers</b> below a derived threshold; <b>pull celebrities</b> at read time",
 "<b>Keep every correctness rule</b> — deletes, blocks, audience — on the read path"], [
 P, "V: A home feed is a materialised view that is cheap to read for almost everyone and impossible to precompute for a few.", P,
 "V: Push post IDs into bounded timelines for active followers of ordinary accounts, pull celebrities at read time, and derive the line between them from arithmetic.", P,
 "V: And keep every correctness rule — deletes, blocks, audience — on the read path, never in the copies.", "[pause: 0.8]"], heading="News feed: the thesis")

S(plain("Requirements · the scale line", "Three numbers every estimate starts from", '<div class="tiles" style="--n:3">'
  '<div class="tile blue"><b>1.5 B · 75 B</b><span>posts published · feed opens a month (500 M DAU)</span></div>'
  '<div class="tile"><b>500 IDs · Forever</b><span>active timeline bound (30 d) · posts kept forever (~18 B/yr)</span></div>'
  '<div class="tile red"><b>3 × · 110 M · 10 ×</b><span>evening peak (90 k opens/s) · celebrity tail · NYE burst</span></div></div>' +
  line("Size the read path for 90,000 opens/s; size fan-out for the 110 M tail and the 10 × burst.", "a")), [
 "C: I write the scale line down first.", P,
 "C: Five hundred million daily active users out of a billion total: fifty million posts and two and a half billion opens a day, following two hundred accounts on average.", P,
 "C: Posts live forever—eighteen billion rows a year—while each active viewer's precomputed timeline holds at most five hundred post IDs.", P,
 "C: Peak has three shapes: ninety thousand opens a second in the evening, one celebrity with a hundred and ten million followers, and a ten-times New Year's Eve burst.", P,
 "C: So I size reads for ninety thousand opens a second, and writes for the hundred-and-ten-million tail."])

def clar(n, q, a, ask, ans, so):
    S(f'<div class="who">Clarifying question {n} of 6</div><div class="qq">{q}</div><div class="ans">{a}</div>',
      ["C: " + ask, P, "I: " + ans, "C: " + so], cls="qs")

clar(1, "Users and read-to-write ratio?", "1 B total users, 500 M daily active. Feed opens are ~50–100 × post writes.",
     "How many users are active daily, and what is the read-to-write ratio?",
     "One billion total users, five hundred million daily active. Feed opens are fifty to a hundred times post writes.",
     "Fifty to a hundred reads per write is why we precompute at all, and five hundred million daily active means half the billion users are inactive on any given month.")
clar(2, "How many accounts does a user follow, and what is the distribution?", "Average ~200 followees. On the other side, celebrities have over 100 M followers.",
     "How many accounts does a user follow on average, and what does the tail of the distribution look like?",
     "About two hundred on average. On the other side, some celebrity accounts have over a hundred million followers.",
     "That tail is the crux. Precomputing for two hundred followers is cheap; precomputing for a hundred million is impossible inside a five-second budget.")
clar(3, "Latency, depth, and ranked or chronological?", "p99 under 200 ms for the first 50 posts, paginated after. Ranked by an existing scoring service.",
     "What is the latency target for opening the feed, how many posts per page, and is it ranked?",
     "P-ninety-nine under two hundred milliseconds for the first fifty posts, paginated after that. Ranked. Assume an ML scoring service exists; treat the model as a black box.",
     "Then ranking is an external call that must fit inside my two-hundred-millisecond budget, with a hard deadline and a fallback when it runs slow.")
clar(4, "How fresh must a new post be?", "Within 5 seconds (p95) for close follows; up to a minute is tolerable generally.",
     "How soon after an author taps post must it appear in followers' feeds?",
     "Seconds for people you follow closely — say five seconds at p-ninety-five. A minute is tolerable generally.",
     "That rules out synchronous fan-out in the post request, and tells me close friends deserve a higher-priority fan-out lane than casual follows.")
clar(5, "What content types, and what must delete or block mean?", "Text and image IDs (video out of scope). Deleted or blocked posts must vanish within 5 seconds.",
     "What content is in a post, and how quickly must a delete, block or audience change take effect?",
     "Text and images; video is out of scope. When a post is deleted or a user blocks an author, that content must disappear from feeds within five seconds.",
     "Five seconds across millions of followers means I cannot chase deletes through precomputed timelines. Timelines must hold IDs only, and visibility must be checked on read.")
clar(6, "Which is worse: seeing a post twice, or missing a close friend's post?", "A duplicate on screen is a visible bug; missing a close friend's post is worse.",
     "Which failure is worse for the product: a user seeing the same post twice, or missing a close friend's post?",
     "Missing a close friend's post is worse. A duplicate on screen is a bug.",
     "That fixes my correctness rules: at-least-once fan-out into an idempotent set keyed by post ID, a stable cursor so scrolling never repeats items, and read-time pull for close ties.")

S(plain("Requirements · functional", "Four things the system must do", cards(
  ("", "FR1 · Publish", "Accept a post (text and media IDs) idempotently; make it visible to followers."),
  ("grn", "FR2 · Read", "Serve the ranked home feed: first 50 items within 200 ms, then paginated by cursor."),
  ("amb", "FR3 · Follow", "Follow and unfollow accounts with immediate effect on the reader's feed."),
  ("red", "FR4 · Remove", "Delete a post, block/mute an author, or narrow audience; hidden within 5 seconds."))), [
 "C: Four functional requirements.", P,
 "C: FR1, publish: accept a post with text and media references idempotently, and make it visible to the author's followers.", P,
 "C: FR2, read: serve the ranked home feed, fifty posts on open within two hundred milliseconds, then paginated with a stable cursor.", P,
 "C: FR3, follow: follow and unfollow accounts with immediate effect on the reader's feed.", P,
 "C: FR4, remove: delete a post, block or mute an author, or narrow a post's audience, and have it gone from every feed within five seconds."])

S(plain("Requirements · non-functional", "The numbers, and what each is for", '<p class="chips">all initial targets, not measurements</p><div class="tiles" style="--n:4">'
  '<div class="tile blue"><b>200 ms</b><span>feed open p99 at 90,000 opens/s peak</span></div>'
  '<div class="tile blue"><b>5 s</b><span>post visible to active followers, p95</span></div>'
  '<div class="tile"><b>99.95 %</b><span>read availability (degrade, never fail)</span></div>'
  '<div class="tile red"><b>5 s</b><span>deleted or blocked content hidden everywhere</span></div></div>' +
  line("And an acknowledged post is never lost: the posts store is truth; every timeline is derived and rebuildable.", "a")), [
 "C: Non-functional targets.", P,
 "C: Two hundred milliseconds at the ninety-ninth percentile for the first page, at a peak of ninety thousand opens a second.", P,
 "C: Five seconds at p-ninety-five from publish to visible for active followers.", P,
 "C: Three nines and a half on read availability: if ranking or a cache shard fails, serve a degraded feed rather than an error.", P,
 "C: Five seconds for a deleted post or a newly blocked author to disappear everywhere.", P,
 "C: And an acknowledged post is never lost: the posts store is the durable truth, while every timeline is derived and can be rebuilt."])

S(plain("Requirements · properties", "Safety and liveness, named with slugs", cards(
  ("red", pid("S1"), "A viewer never sees deleted, blocked, or out-of-audience content past 5 s."),
  ("red", pid("S2"), "An acknowledged post is never lost, even if every timeline cache is lost."),
  ("red", pid("S3"), "A post never appears twice in the same feed session."),
  ("grn", pid("L1"), "A new post reaches active followers' feeds within 5 s at p95."),
  ("grn", pid("L2"), "Every feed open returns within 200 ms at p99, degraded if needed."),
  ("grn", pid("L3"), "A lost or expired timeline is rebuilt on open without overloading the store."), cols=3)), [
 "C: I'll state those as three safety properties and three liveness properties, so every mechanism can name the one it protects.", P,
 f"V: {ps('S1')}: a viewer never sees deleted, blocked, or out-of-audience content for longer than five seconds.", P,
 f"V: {ps('S2')}: an acknowledged post is never lost, even if every timeline cache is wiped.", P,
 f"V: {ps('S3')}: a post never appears twice in the same feed session.", P,
 f"C: Liveness. {ps('L1')}: a new post reaches active followers' feeds within five seconds at p-ninety-five.", P,
 f"C: {ps('L2')}: every feed open answers within two hundred milliseconds at p-ninety-nine, degraded if it must.", P,
 f"C: And {ps('L3')}: a lost or expired timeline is rebuilt on the reader's next open without flattening the database."])

S(plain("Requirements · scope", "In, and out on purpose", cards(
  ("grn", "In scope", "Post write + outbox, hybrid fan-out, timeline and celebrity caches, post hydration cache, read-time visibility filter, cursor pagination, ranking under a deadline, shard-loss rebuild, freshness probes."),
  ("red", "Out, on purpose", "Training the ranking ML model. Media upload and CDN (SD-11). Push notifications (SD-12). Social graph storage internals (SD-14). Ad auctions. Like and comment counter service.")) +
  line("Going deep on the ML ranking features is the classic trap here; the systems problem is calling ranking under an 80 ms deadline.", "")), [
 P, "C: In scope: post creation and the outbox, hybrid fan-out, the timeline, celebrity and post caches, read-time filtering, cursor pagination, calling ranking under a deadline, rebuilding a lost shard, and measuring freshness.", P,
 "C: Out, on purpose: training the ranking model, media upload and CDN which is S-D eleven, push notifications, the social graph's internal storage, ad insertion, and like or comment counters, which belong to a separate counter tier.", P,
 "C: Naming that boundary aloud matters: in a systems round, ranking is an eighty-millisecond dependency with a fallback, not an M-L lecture."])

stage("C4 level 1 · system context", "The system in its context, before any boxes inside it", "c4-context", [
 "C: Before any containers inside our boundary, the C4 system context.", P,
 "C: The author, on a phone or browser, publishes and deletes posts over synchronous HTTPS.", P,
 "C: In the centre, the news feed system, one box at level one: it stores posts, builds timelines, and serves the home feed.", P,
 "C: The reader opens and scrolls the home feed over synchronous HTTPS, fifty to a hundred times more often than authors post.", P,
 "C: To the left, the social graph service, owned by a partner team: we read followers, followees, blocks and follower counts over gRPC, and consume block and tier events.", P,
 "C: To the right, the ranking service: we send two hundred candidate post IDs over gRPC with an eighty-millisecond deadline, and get scores back."],
 cap="C4 system context: authors, readers, and two external dependencies behind strict contracts")

# ── Background: what the numbers and the data model lean on (sources: the Redis sorted-set documentation; Twitter
#    Engineering's 2010 post announcing Snowflake, its time-ordered ID service) ──
stage("Background · timelines 1 of 3", "A timeline is a sorted set: one key per reader", "tl-zset", [
 "C: Before the numbers, the background this design leans on. First: how a timeline is stored. Not as a table of rows, but as a sorted set, the structure Redis documents as Z-SET.", P,
 "C: One key per reader, here t-l colon u-seven. Each member is a post ID, and each member's score is the post's time, so the set is always in time order.", P,
 "C: Z-ADD inserts a post. Members are unique: adding the same post ID again changes nothing new. Remember that: it matters when a worker crashes and replays.", P,
 "C: Z-REV-RANGE returns the newest fifty, already sorted, in one call.", P,
 "C: And a trim keeps the newest five hundred, so a timeline has a hard upper bound in memory."],
 cap="A timeline as a sorted set: member = post ID, score = time; insert, newest 50, trim to 500")

stage("Background · timelines 2 of 3", "A 64-bit post ID that sorts by time", "tl-id", [
 "C: Second: the post ID. Twitter described this layout in 2010 under the name Snowflake, and most large feeds use a variant.", P,
 "C: The high forty-two bits are milliseconds since an epoch,", P,
 "C: the next twelve name the shard that minted it,", P,
 "C: and the low ten bits are a sequence within that millisecond.", P,
 "C: So sorting by ID is sorting by time, and the post service mints IDs itself, without asking anyone.", P,
 "C: And a timeline entry is the eight-byte ID plus an eight-byte score: sixteen bytes. Chapter two multiplies that number."],
 cap="A time-ordered 64-bit ID: 42 bits of time, 12 of shard, 10 of sequence; a timeline entry is 16 bytes")

S(plain("Background · timelines 3 of 3", "The words this video uses, and where", table(["Term", "Meaning", "Used in"], [
  ["<b>fan-out on write (push)</b>", "copy a new post's ID into each follower's timeline", "chapter 2; runner-up R1"],
  ["<b>fan-out on read (pull)</b>", "gather followees' recent posts when the reader opens", "V1; runner-up R2"],
  ["<b>timeline</b>", "a reader's sorted set of post IDs: derived, rebuildable", "the data model; challenge 1"],
  ["<b>hydration</b>", "turning 50 IDs into 50 post bodies for the screen", "chapter 2; challenge 3"],
  ["<b>cursor</b>", "where the last page ended, as a value, not an offset", "the read API; challenge 4"]], "bt sm")), [
 "C: Five words, so nothing later is new vocabulary.", P,
 "C: Fan-out on write, or push: copy a new post's ID into every follower's timeline when it is posted. Chapter two prices it.", P,
 "C: Fan-out on read, or pull: gather the followees' recent posts when the reader opens the app. That's V1.", P,
 "C: A timeline: one reader's sorted set of post IDs. Derived, so it can always be rebuilt.", P,
 "C: Hydration: turning the fifty winning IDs into fifty post bodies. Chapter two prices that too.", P,
 "C: And a cursor: where the last page ended, carried as a value rather than an offset. Challenge four explains why.",
 "N: The names are background. Which one to use, and where the line between them sits, is the round. That is derived, not assumed."])

key("The core", [
 "<b>A durable source of truth</b> for posts and per-author indexes",
 "<b>A per-reader bounded ID view</b> built by push below the line and pull above it",
 "<b>A read path inside 200 ms</b> that filters visibility, bounds ranking, and hydrates 50 posts",
 "<b>A protected rebuild path</b> when a timeline shard is lost or a user returns"], [
 "V: The core is four things.", P,
 "V: A durable source of truth for posts and per-author indexes.", P,
 "V: A per-reader bounded view of post IDs, built by push below the threshold and pull above it.", P,
 "V: A read path inside two hundred milliseconds that filters visibility, puts a deadline on ranking, and hydrates fifty posts.", P,
 "V: And a protected rebuild path for when a timeline shard is lost or an inactive user comes back.", "[pause: 0.8]",
 "N: Notice how the candidate found the celebrity tail, refused to put post bodies or delete truth into timelines, and drew the external contracts before opening the box."], heading="News feed: the core, in four lines")
