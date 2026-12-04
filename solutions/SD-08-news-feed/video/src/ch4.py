from dsl import *
import stack
P = "[+]"
B = lambda x: f'<span class="bad">{x}</span>'
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 6   # challenges

# ───────────────────────── 4 · C4 evolution through interviewer challenges ─────────────────────────
chapter(4, "Design, driven by challenges", 3, "V1 is the C4 container view; every challenge evolves it", [
 "C: Chapter four: the architecture, starting from version one as our C4 container view. Version one is deliberately the pull design: correct, simple, and the shape chapter five will recommend at small scale. Chapter two already told us where it breaks. Then the interviewer attacks it six times, and every fix either adds a C4 delta on the same canvas or zooms into a container's components."])

stage("C4 level 2 · containers", "Version 1: separate write and read paths, pulling by author", "v1", [
 "C: Version one, drawn in the order a post travels.", P,
 "C: The author, publishing from an app over HTTPS.", P,
 "C: The post service: a stateless Go tier that validates the client's idempotency key and commits the post.", P,
 "C: The posts store: sharded PostgreSQL for the post row and outbox, paired with Cassandra for the per-author newest-first index.", P,
 "C: On the read side, the reader opening the app.", P,
 "C: The feed service: a stateless Go read tier.", P,
 "C: It asks the social graph for the reader's two hundred followees and block set,", P,
 "C: reads recent post IDs from the posts store's author index, scores the top two hundred at the ranking service, and returns fifty hydrated posts. Simple, stateless, and right at one percent of our target scale."],
 vtag="V1", cap="V1: the initial C4 container view — pull on read from the author index")

stage("Flow · FR1 and FR2 on V1", "The happy path on V1: two write hops, four read hops", "flow-v1", [
 "C: Let's walk the happy path on version one once, by the numbers.", P,
 "C: One: the author POSTs a new post with an idempotency key to the post service.", P,
 "C: Two: the post service commits the post row and writes the author-index entry in the posts store.", P,
 "C: Three: a reader opens the app and calls GET v1 feed on the feed service.", P,
 "C: Four: the feed service fetches the reader's two hundred followees and block list from the social graph.", P,
 "C: Five: it queries those two hundred followees' recent post IDs from the author index in the posts store.", P,
 "C: Six: it sends the newest two hundred post IDs to the ranking service, and returns the top fifty. Now let's look at the two technology cards in version one before the interviewer breaks it."],
 cap="V1 happy path: publish a post, then assemble a feed on open")

S(tech(**ST.tech("post")), ST.say("post"))
S(tech(**ST.tech("postsdb")), ST.say("postsdb"))

# ───────── Challenge 1 · ninety thousand opens a second, and the 110 M-follower post ─────────
challenge(1, T, "Ninety thousand opens, and the 110 M-follower post",
          "Five hundred million daily users open the app five times a day, and on the other side a celebrity with 110 million followers posts. Walk me through what V1 does at peak, and what you'd build instead.",
          ["N: Challenge one is the crux of the news feed: pure pull melts on ordinary opens, and pure push stalls on the first celebrity post."], crux=True)

stage("Challenge 1 of 6 · the trace", "Seven p.m.: 90,000 opens a second, each a 200-way gather", "seq-c1-melt", [
 "C: Trace one open on V1 at seven p.m.", P,
 "C: Ninety thousand readers a second call GET feed.", P,
 "C: The feed service asks the social graph who u-seven follows,", P,
 "C: and gets two hundred authors.", P,
 "C: It reads two hundred author-index slices, one per followee.", P,
 "C: Times ninety thousand opens: eighteen million reads a second. Estimate one.", P,
 "C: The store's p-ninety-nine climbs from five milliseconds to nine hundred as queues build.", P,
 "C: Ranking waits for the slowest slice,", P,
 "C: and the reader gets a page after more than a second, or a timeout. Pull pays on every read."],
 q=True, red=True, cap="Challenge 1 trace: V1 gathers 200 author slices per open, 18 M reads/s at peak")

stage("Challenge 1 of 6 · the break", "V1 does a 200-way merge on every open across 90,000 opens/s", "v1-break", [
 "C: Here is version one with the break marked.", P,
 "C: The posts store takes eighteen million author-index reads a second,", P,
 f"C: because the feed service gathers two hundred authors on every open. That breaks {ps('L2')} on an ordinary evening."],
 cap="V1 break: 18 M author-index reads/s at peak")

S(plain("Challenge 1 of 6 · the options", "Six ways to build the feed, before picking one", table(["Approach", "Read at 90 k/s", "Fails when"], [
  ["A · pull from the database on open (V1)", "18 M reads/s", "any real scale: estimate 1"],
  ["B · push full post bodies", "1 read", "250 TB of RAM; every delete chases copies"],
  ["C · push post IDs to every follower", "1 read", "runner-up R1: next"],
  ["D · pull from a cached list per author", "18 M cache reads/s", "runner-up R2: correct, but the read cost"],
  ["E · a managed activity-feed service", "vendor's", "our 80 ms ranking and read-time privacy rules; the bill"],
  ["F · push IDs below a line, pull above it", "1 + ~20 reads", "to be earned: after R1 and R2"]], "bt xs mx")), [
 "C: Six options. Fast on the ones that fail on one obvious axis, slow on the two an interviewer will argue for.", P,
 "C: A is V1. Estimate one already broke it.", P,
 "C: B, push the whole post body: two hundred and fifty terabytes of memory, and every delete chases copies. Estimate four.", P,
 "C: C, push sixteen-byte IDs to every follower. Fan-out on write, the textbook answer. Runner-up R1.", P,
 "C: D, keep pulling, but from a cached recent list per author instead of the database. Fan-out on read, done well. It's correct, and it's the closest rival: runner-up R2.", P,
 "C: E, buy a managed activity-feed service: it can't run our eighty-millisecond ranking call or our read-time privacy rules, and the bill at half a billion daily users is its own design review.", P,
 "C: And F, push below a line and pull above it. I won't assert it. Let me earn it against R1 and R2 first."])

runner_up(1, ST.runner(1, "R1"), dict(
  view=[
 "C: Runner-up R1, drawn on the same board.", P,
 "C: Here's V1, exactly where we left it.", P,
 "C: R1 draws in three boxes. Post events: a Kafka log the post service feeds through an outbox.", P,
 "C: Fan-out workers that consume it and page through each author's followers.", P,
 "C: And a timeline cache in Redis: one sorted set of post IDs per reader.", P,
 "C: Now the colours. The log is R1's,", P,
 "C: so are the workers,", P,
 "C: and so is the timeline cache. Everything in blue is V1, unchanged; the feed service now reads one key."],
  how=[
 "C: How it works, step by step.", P,
 "C: At-ana, with two hundred followers, posts p-one.", P,
 "C: The post service publishes PostCreated through the outbox.", P,
 "C: A fan-out worker consumes it, keyed by author.", P,
 "C: It Z-ADDs p-one into each of the two hundred followers' timelines, trimming each to five hundred.", P,
 "C: Two hundred inserts, under two milliseconds.", P,
 "C: When reader u-seven opens the app, the feed service reads one sorted set,", P,
 "C: one key, one read. Estimate one is solved: ninety thousand reads a second, not eighteen million."],
  breaks=[
 "C: Where it breaks.", P,
 "C: At eight p.m., at-star, with a hundred and ten million followers, posts p-two.", P,
 "C: The workers start paging a hundred and ten million followers, a thousand at a time,", P,
 "C: and writing a hundred and ten million Z-ADDs at a hundred and twenty thousand a second.", P,
 "C: Nine hundred seconds. The whole fleet, for one post.", P,
 "C: Thirty seconds later, at-ana posts p-three. Her partition is free, but there's no free worker.", P,
 f"C: Her followers see it fourteen minutes late. {ps('L1')} is broken for everyone, by one author.", P,
 "C: That's estimate three: pure push pays per follower, and the tail has a hundred and ten million."],
  keeps=[
 "C: What does the pick keep from R1?", P,
 "C: Almost everything: the outbox, the log keyed by author, the workers, and sixteen-byte IDs pushed into a five-hundred-entry timeline per active follower. That's how ninety-nine percent of posts travel.", P,
 "C: What it adds: a line. Authors above it are never pushed. Their post is one write to their own recent list, merged when a reader opens."]))

runner_up(1, ST.runner(1, "R2"), dict(
  view=[
 "C: Runner-up R2, the strongest rival, on the same board.", P,
 "C: V1 again. I've erased R1's log, workers and timelines, and the arrow from the feed service to the author index.", P,
 "C: R2 draws in one box instead, next to the feed service: an author cache in Redis, holding each author's last hundred post IDs.", P,
 "C: The feed service is coloured: it now reads two hundred of those lists per open,", P,
 "C: and the author cache is coloured: the one box V1 doesn't have. The post service also appends each new ID to its author's list; the sequence shows that arrow."],
  how=[
 "C: How it works.", P,
 "C: At-ana posts p-one.", P,
 "C: The post service pushes p-one onto her recent list and trims it to a hundred.", P,
 "C: One write per post, whatever the follower count. A celebrity costs the same as anyone.", P,
 "C: Reader u-seven opens the app.", P,
 "C: The feed service asks the graph for the followees,", P,
 "C: and gets two hundred.", P,
 "C: It reads those two hundred lists in one pipelined batch,", P,
 "C: and merges them by time.", P,
 "C: And a delete is trivial: the post is in one list. Nothing to chase."],
  breaks=[
 "C: Where does it break?", P,
 f"C: Honestly, on safety it doesn't. One copy of every list, deletes trivial, {ps('S1')} easy.", P,
 "C: It breaks on numbers. Ninety thousand opens a second,", P,
 "C: and each open reads two lists from shard one,", P,
 "C: a hundred and ninety-six more spread over almost every shard,", P,
 "C: and two from shard thirty-seven, which is pausing for forty milliseconds.", P,
 "C: That's eighteen million key reads a second, estimate one again, now in memory instead of on disk. Cheaper, but still about a hundred cache shards for reads alone.", P,
 f"C: And every open waits for its slowest of about a hundred shards. One pause anywhere shows up in everyone's p-ninety-nine: {ps('L2')} is at the mercy of the worst shard.", P,
 "C: Worst of all, the cost grows with followees, on every open, forever. R2 is correct; it loses on estimate one."],
  keeps=[
 "C: What does the pick keep from R2?", P,
 "C: The recent list per author, exactly. It becomes celeb colon author, but only for the twenty or so celebrities a reader follows.", P,
 "C: What it adds: push for everyone else, so an open reads one timeline plus about twenty lists, not two hundred. So the pick is R1 and R2, each used where its number is small."]))

mech_slide(1, 6, "Hybrid fan-out into bounded ID lists", pid("L1") + " and " + pid("L2"),
           "Push 16-byte post IDs into sorted sets for active followers of ordinary authors; for celebrities above the line, append 1 ID to celeb:{author} and merge on read.",
           "R2's 18 M reads/s on open, and R1's 110 M-write stall when a celebrity posts.",
           "A Kafka log, fan-out workers, 12 TB of Redis, and a ~10 ms read-time merge.", [
 "C: Now the mechanism, earned.", P,
 f"C: It protects {ps('L1')} and {ps('L2')}.", P,
 "C: Below the line, workers push sixteen-byte post IDs into active followers' sorted sets: R1. Above it, one write goes to the celebrity's recent list, and readers merge those few lists on open: R2.", P,
 "C: It rules out R2's eighteen million reads a second and R1's hundred-and-ten-million-write stall.", P,
 "C: It costs a Kafka log, fan-out workers, twelve terabytes of Redis, and a ten-millisecond merge on read."], part="Mechanism")

stage("Mechanism 1 · at protocol level", "Ordinary authors fan out on write; celebrities write once and merge on read", "seq-celebrity", [
 "C: Both paths at protocol level.", P,
 "C: At-ana, two hundred followers, posts p-one. The outbox relay publishes PostCreated with tier push.", P,
 "C: A fan-out worker consumes it,", P,
 "C: and pipelines Z-ADDs into her active followers' timelines, trimmed to five hundred.", P,
 "C: At-star, a hundred and ten million followers, posts p-two, tier pull.", P,
 "C: The worker consumes it,", P,
 "C: and writes one Z-ADD to celeb colon at-star, trimmed to a hundred. One write instead of a hundred and ten million.", P,
 "C: The partition is free again in a millisecond.", P,
 "C: When a reader opens the feed, the feed service reads their timeline plus the lists of the few celebrities they follow,", P,
 "C: five hundred IDs and about six lists, merged in ten milliseconds."],
 cap="Hybrid fan-out: 200 inserts for an ordinary post, 1 insert for a celebrity post")

stage("Challenge 1 of 6 · the C4 delta (V2)", "Add the event log, fan-out workers, and the timeline cache", "v2", [
 "C: Version two, on the same container grid. Every box from version one keeps its position.", P,
 "C: New: post events, a Kafka log keyed by author ID, fed from the post service's transactional outbox.", P,
 "C: New: fan-out workers in Go, consuming post events, paging followers from the social graph, and writing post IDs.", P,
 "C: And new: the timeline cache in Redis Cluster, holding each active reader's five-hundred-ID sorted set and each celebrity's hundred-ID recent list. The feed service still keeps its arrow to the author index: that's how a lost timeline is rebuilt, in challenge five."],
 vtag="V2", cap="V2: hybrid fan-out adds post events, fan-out workers, and the Redis timeline cache")

S(plain("Challenge 1 of 6 · rejected", "Why not push to everyone, in one line", rejl(*ST.rej(1))), [
 P, "C: Rejected, in one line: pushing every post to every follower. We just walked R1: one celebrity post is fifteen minutes of the fleet."])

stage("Challenge 1 of 6 · the data delta", "The hybrid needs two things the model didn't have", "erd-c1", [
 "C: This needs two things chapter three didn't have. They arrive now, marked new.", P,
 "C: An outbox on the post's own shard, committed in the same transaction as the post. A relay publishes it to Kafka. Without it, a crash between the commit and the publish leaves a post no follower ever receives.", P,
 "C: And the timeline cache: t-l colon reader, a sorted set of at most five hundred IDs, and celeb colon author, at most a hundred. Sixteen bytes an entry, estimate four."],
 cap="Data delta, challenge 1: the outbox and the timeline cache (timelines and celebrity lists)")

api_build("Challenge 1 of 6 · a new contract", "PostCreated: what crosses the log", "PostCreated event", [
  ("message PostCreated {", ("fanout",)),
  ("  int64 post_id = 1;", ("fanout",)),
  ("  int64 author_id = 2;", ("fanout",)),
  ("  int64 created_ms = 3;\n}", ("fanout",))], [
 "C: And one new contract: the event on the log. Field by field.", P,
 "C: PostCreated. Its consumer is the fan-out workers.", P,
 "C: The post ID: the only thing a timeline stores.", P,
 "C: The author ID: the partition key, so one author's posts stay in order, and what the workers page followers for.", P,
 "C: And the time, the sorted set's score. No text, no media: bodies stay in one place, estimate four.",
 "N: There is no tier field yet. It arrives in challenge two, with the line it describes."], label="protobuf", lang="pseudo")

S(tech(**ST.tech("events")), ST.say("events"))
S(tech(**ST.tech("timelines")), ST.say("timelines"))

push("New Year's Eve: ten times the normal posting rate — all ordinary accounts, no celebrities — for ten minutes. Your fan-out lag climbs to four minutes. How do close friends still see each other's posts within five seconds?")
S(plain("Challenge 1 of 6 · one level deeper", "Two priority lanes by tie strength, plus read-time pull for top close ties", cards(
  ("grn", "Fast lane for close ties", "Split Kafka into <code>feed.fast</code> (close friends by interaction score, plus celebrity list updates) and <code>feed.general</code> (casual follows); workers drain <code>feed.fast</code> first."),
  ("amb", "Spread across 128 partitions", "Events are keyed by <code>author_id</code>, so a global burst of millions of ordinary authors distributes evenly across every partition and worker."),
  ("red", "Honest limit + read backstop", "During the 10-minute 10× spike, casual follows in <code>feed.general</code> may slip to a minute; the read path also pulls the reader's top 10 close ties if lag exceeds 5 s."), cols=3)), [
 P, "C: First, we split post events into a fast lane for close friends and celebrity updates, and a general lane for casual follows; workers drain the fast lane first.", P,
 "C: Second, keying by author ID across a hundred and twenty-eight partitions spreads millions of ordinary authors evenly across every worker.", P,
 "C: During those ten minutes at midnight, casual follows may slip to a minute while close friends stay inside five seconds."])

say_slide([
 "<b>One celebrity post is 110 M writes</b> — 15 minutes of fleet capacity",
 "<b>Push 16-byte post IDs</b> to active followers below the line; <b>pull celebrities</b> at read time",
 "<b>Two priority lanes</b> keep close friends inside 5 s during a 10 × holiday burst"], [
 "[+]", "V: If asked, I'd say: one celebrity post would be a hundred and ten million writes, fifteen minutes of fan-out that blocks everyone else.",
 "[+]", "V: So below a follower threshold I push sixteen-byte post IDs into active followers' Redis timelines, and above it I write one entry to the celebrity's recent list and merge it at read time.",
 "[+]", "V: Under a ten-times holiday burst, two priority lanes fan out close friends ahead of casual follows so close ties keep their five-second freshness.",
 "[pause: 1.0]",
 "N: That fix creates the next question: where exactly is that follower threshold, and what happens when an account crosses it overnight?"])

# ───────── Challenge 2 · where is the line, and who crosses it overnight? ─────────
challenge(2, T, "Where is the line, and who crosses it?",
          "Where exactly is the threshold between push and pull, and what happens when a viral account jumps from nine thousand to two million followers overnight?",
          ["N: Challenge two is the second half of the crux. Saying 'ten thousand' or 'a million' without arithmetic or crossing rules is where candidates stall."])

stage("Challenge 2 of 6 · the trace", "A guessed line: slow posts, flapping accounts, a 150 ms reader", "seq-c2-line", [
 "C: Trace what a guessed line does.", P,
 "C: Say we push everyone below a million followers.", P,
 "C: At-big, with nine hundred thousand followers, posts: below the line, so push.", P,
 "C: Nine hundred thousand Z-ADDs: seven and a half seconds of the fleet. Past five seconds already.", P,
 "C: At-newstar goes from nine thousand followers to two million overnight, then drifts back to nine hundred and ninety thousand.", P,
 "C: Near the line it flips between push and pull every hour.", P,
 "C: And half of every pushed insert lands in a timeline nobody has opened in months.", P,
 "C: On the read side, a power reader follows three hundred celebrities.", P,
 "C: Three hundred recent lists at half a millisecond each,", P,
 "C: a hundred and fifty milliseconds of a two-hundred budget, before ranking even starts. The line has two sides, and a guess satisfies neither."],
 q=True, red=True, cap="Challenge 2 trace: a guessed 1 M line breaks freshness, flaps, wastes inserts, and slows power readers")

stage("C4 level 3 · fan-out workers", "Inside the fan-out workers: six components", "comp-fanout", [
 "C: To fix this properly, let's open the fan-out workers container at C4 level three.", P,
 "C: At the top, an event consumer reads the fast and general Kafka lanes and hands each PostCreated event to the tier router.", P,
 "C: In the middle, for pushed authors, a follower pager fetches followers a thousand at a time from the social graph and passes them through an active filter.", P,
 "C: At the bottom, a timeline writer pipelines ZADDs into active viewers' timelines, while for pulled authors a celebrity writer appends one entry to the celebrity's recent-hundred list."],
 cap="C4 component view: inside the fan-out workers")

zoom("Challenge 2 of 6 · the break", "A single fixed cut-off flaps and wastes half its writes on inactive accounts", "tier-break",
     strip(("case", "Naive answer", "“Set a constant <code>CELEB_THRESHOLD = 1000000</code> and push to every follower below it.”"),
           ("case", "Break", "At 1 M, one post takes 8 s; accounts near the cut-off flap; and half of pushed inserts go to users inactive for months.")), [
 "C: On that component view, two components are in play.", P,
 "C: The tier router is marked,", P,
 "C: and so is the active filter.", P,
 "C: The naive answer sets a single constant at a million followers and pushes to every follower below it.", P,
 "C: That fails on three counts: a million inserts takes eight seconds, an account near the line flaps between modes, and half of all inserts go to accounts that haven't opened the app in months."], q=True, red=True, cap="C4 component zoom: the tier router and active filter")

mech_slide(2, 6, "Three tiers from arithmetic, with hysteresis", pid("L1") + " and " + pid("L2"),
           "Bound write fan-out (< 5 s) and read merge (< 20 stars): Push (< 10k, 30d active), Mid (10k–100k, 24h active), Pull (> 100k), with 100k / 50k hysteresis.",
           "Slow writes or heavy read merges, boundary flapping, and backfills on crossing.",
           "Follower-count tier state from graph, plus periodic pre-merge for power readers.", [
 "C: Mechanism two: three tiers from two-sided arithmetic, with hysteresis.", P,
 f"C: It protects {ps('L1')} and {ps('L2')}.", P,
 "C: Push below ten thousand followers targets thirty-day active users; Mid up to a hundred thousand targets twenty-four-hour active users; Pull above a hundred thousand demotes only below fifty thousand.", P,
 "C: It rules out slow fan-out, boundary flapping, and backfills on crossing.", P,
 "C: It costs tracking follower tiers and pre-merging extreme power readers."], part="Mechanism")

stage("Mechanism 2 · at protocol level", "Crossing the threshold with hysteresis requires zero backfill", "seq-tier", [
 "C: Watch what happens at protocol level when @newstar crosses the line overnight.", P,
 "C: On Monday, @newstar has nine thousand followers: tier push.", P,
 "C: Their twenty Monday posts were pushed into followers' timelines.", P,
 "C: On Tuesday, @newstar surges to two million followers, crossing the hundred-thousand promotion line.", P,
 "C: The tier router promotes @newstar to pull — and will only demote if they drop below fifty thousand.", P,
 "C: When @newstar publishes post ninety-nine on Tuesday, it writes one entry to celeb:@newstar. Zero follower timelines are backfilled or scrubbed.", P,
 "C: When a follower opens their feed, the feed service reads their timeline plus celeb:@newstar.", P,
 "C: Monday's twenty posts come from the viewer's timeline, Tuesday's post ninety-nine comes from celeb:@newstar,", P,
 "C: and the merger deduplicates by post ID. A seamless transition with zero backfill writes."],
 cap="Crossing the threshold: old posts sit in timelines and age out; new posts come from the celebrity merge")

zoom("Challenge 2 of 6 · the fix", "Three tiers, hysteresis, and active-only fan-out", "tier-fix",
     strip(("fixb", "Mechanism", "Push (&lt; 10 k): followers active in 30 d. Mid (10 k–100 k): followers active in 24 h. Pull (&gt; 100 k, demote &lt; 50 k): 1 write to <code>celeb:{author}</code>. Thresholds in config."),
           ("whyb", "Covers, and does not", "Halves writes on ordinary authors, cuts mid-tier writes ~10×, prevents flapping, zero backfill on crossing. Does not solve a reader following 300 celebrities.")) + rejl(*ST.rej(2)), [
 "C: The fix on the fan-out zoom.", P,
 "C: The tier router,", P,
 "C: the active filter,", P,
 "C: and the celebrity writer.", P,
 "C: Push under ten thousand hits thirty-day active followers, Mid hits twenty-four-hour active followers—cutting writes tenfold—and Pull appends once with a fifty-thousand demotion floor.", P,
 "C: It covers write amplification, flapping, and zero-backfill transitions.", P,
 "C: Rejected: one fixed follower cutoff without hysteresis or active filtering."], cap="C4 component zoom: three tiers with hysteresis and active filtering")

S(plain("Challenge 2 of 6 · the worker in code", "Three tiers and offset-last commit in twelve lines",
  pseudo('on PostCreated(evt):\n  if evt.tier == PULL:       # > 100k (demote < 50k)\n    redis.zadd("celeb:" + evt.a, evt.ts, evt.id, 100)\n  else:\n    win = 24h if evt.tier == MID else 30d\n    for page in graph.followers(evt.a, size=1000):\n      act = [u for u in page if u.seen <= win]\n      redis.pipe_zadd_trim(act, evt.ts, evt.id, 500)\n  kafka.commit(evt.offset)   # commit last', hl=(2, 5, 9))), [
 "C: In nine lines: line two writes one celebrity entry if tier is pull; line five picks a twenty-four-hour or thirty-day active window and pipelines ZADDs trimmed to five hundred; line nine commits the Kafka offset last."])

stage("Challenge 2 of 6 · the data delta", "The tier becomes state, with its own row", "erd-c2", [
 "C: The tiers need state the model didn't have.", P,
 "C: An author tier table: author ID, the tier, the follower count it was decided on, and when it last changed. The router reads it on every event; the hysteresis compares against it. It's small: one row per author, cached in each worker."],
 cap="Data delta, challenge 2: author_tier (tier, followers, changed_at)")

api_build("Challenge 2 of 6 · the API delta", "PostCreated carries the tier it was routed by", "PostCreated event", [
  ("message PostCreated {\n  int64 post_id = 1; ...", (), "old"),
  ("  Tier tier = 4;   // PUSH, MID, PULL", ("fanout", "L1")),
  ("}", (), "old")], [
 "C: And the event gains one field.", P,
 f"C: The tier, decided once by the post service when the post is created, from the author tier row. Every worker that handles the event routes it the same way, even if the author crosses the line a second later. That keeps {ps('L1')} predictable."],
 label="protobuf", lang="pseudo", delta=True)

S(tech(**ST.tech("fanout")), ST.say("fanout"))

push("Two edge cases: first, a power reader who follows three hundred celebrities — that's 150 milliseconds of Redis reads on every open. Second, product adds a 'catch up on the last 48 hours' chronological view for any returning user.")
S(plain("Challenge 2 of 6 · one level deeper", "Pre-merge the power reader; send 48-hour catch-up to the source of truth", cards(
  ("grn", "Power reader (> 50 celebrities)", "Cap the live read-time merge at the reader's top 50 celebrities by interaction score, and run a background job every 5 minutes that merges all 300 into <code>tl:{viewer}</code>."),
  ("amb", "48-hour chronological catch-up", "Never stretch Redis timelines to 2,000 unranked IDs: query the followees' Cassandra <code>author_index</code> partitions for the 48 h window, merge by time, and cache 10 min."),
  ("red", "Honest limit", "For a power reader, posts from their 51st–300th least-interacted celebrities arrive up to 5 minutes late; if 48 h catch-up becomes the main tab, it earns its own 48 h ZSET."), cols=3)), [
 P, "C: For a power reader following three hundred celebrities, we cap the live merge at their top fifty by affinity and pre-merge all three hundred in the background every five minutes.", P,
 "C: For forty-eight-hour chronological catch-up, we query the followees' Cassandra author-index partitions directly and cache the merged list for ten minutes rather than bloating Redis.", P,
 "C: The honest limit: a power reader sees their least-interacted celebrities up to five minutes late."])

say_slide([
 "<b>Derive the line from both sides</b>: &lt; 5 s write fan-out and &lt; 20 pulled stars per read",
 "<b>Three tiers with hysteresis</b> (10 k / 100 k, demote at 50 k) need <b>zero backfill</b>",
 "<b>Pre-merge power readers</b>; serve 48-hour catch-up from the <b>author index</b>"], [
 "[+]", "V: If asked, I'd say: I derive the threshold from both sides — a post's fan-out must finish well inside five seconds, and a reader should pull fewer than twenty celebrities.",
 "[+]", "V: That gives three tiers around ten thousand and a hundred thousand followers with hysteresis, and crossing needs no backfill because the read merge covers recent posts.",
 "[+]", "V: Power readers following hundreds of celebrities get their merge precomputed every few minutes, and a forty-eight-hour catch-up queries the Cassandra author index rather than bloating Redis.",
 "[pause: 1.0]",
 "N: That fix creates the next question: post IDs are now sitting in millions of Redis timelines. What happens when an author deletes a post or a reader blocks someone?"])

# ───────── Challenge 3 · delete, block, and 4.5 million post reads a second ─────────
challenge(3, T, "Delete, block, and 4.5 M post reads/s",
          "A creator with three million followers posts the wrong photo and deletes it forty seconds later — or a user blocks an author. That post ID is already in millions of timelines, and every feed open hydrates fifty posts. How does it disappear within five seconds without flattening your database?",
          [f"N: Challenge three tests {ps('S1')} and cache isolation: why you never chase deletes into timelines, and why hydration needs its own cache."])

stage("Challenge 3 of 6 · the trace", "A delete chasing copies loses the race; hydration melts SQL", "seq-c3-race", [
 "C: Trace the delete on V2.", P,
 "C: At nine p.m., at-ana, with three million followers, posts p-seventy-three eleven,", P,
 "C: and worker W-four starts Z-ADDing it into three million timelines, page by page.", P,
 "C: Forty seconds later she deletes it,", P,
 "C: and a naive delete job, W-nine, starts Z-REMing it from the same three million timelines.", P,
 "C: But W-four's last pages land after W-nine passed them.", P,
 "C: Seventy-three eleven stays in those timelines forever.", P,
 "C: Meanwhile every open hydrates fifty posts from SQL,", P,
 "C: four and a half million point reads a second: estimate five. Correctness has to live at the single point of hydration, not in the copies."],
 q=True, red=True, cap="Challenge 3 trace: a delete job races in-flight fan-out; hydration from SQL is 4.5 M reads/s")

stage("Challenge 3 of 6 · the break", "Chasing copies races fan-out; hydrating from SQL melts the store", "del-break", [
 "C: Version two, with both failure points marked.", P,
 "C: The timeline cache holds millions of copies of post IDs that race with in-flight fan-out,", P,
 f"C: and the posts store faces four and a half million point reads a second on hydration. Both {ps('S1')} and {ps('L2')} break."],
 cap="V2 break: deletes raced across timelines, and 4.5 M hydrations/s hitting PostgreSQL")

mech_slide(3, 6, "Isolated post cache + read-time visibility filter", pid("S1") + " and " + pid("L2"),
           "Timelines hold 16-byte IDs only. Hydrate 50 winning IDs via one multi-get on an isolated Memcached pool; filter blocks at merge and tombstones at hydration.",
           "Deletes racing fan-out across timelines, and 4.5 M SQL reads/s.",
           "100 GB Memcached pool, 20 ms multi-get, and a per-reader block-set check.", [
 "C: Mechanism three: isolated post cache plus read-time visibility filtering.", P,
 f"C: It protects {ps('S1')} and {ps('L2')}.", P,
 "C: Timelines store sixteen-byte IDs only. Every read filters blocked authors at merge and hydrates fifty IDs from an isolated Memcached pool; deleting a post updates one SQL row and invalidates one cache key.", P,
 "C: It rules out delete races across timelines and takes four and a half million reads a second off PostgreSQL.", P,
 "C: It costs a hundred-gigabyte Memcached pool and a twenty-millisecond multi-get."], part="Mechanism")

stage("Challenge 3 of 6 · the C4 delta (V3)", "Add the isolated Memcached post cache with delete invalidation", "v3", [
 "C: Version three adds our seventh and final in-scope container on the master layout.", P,
 "C: The post cache, in its own Memcached pool. The feed service multi-gets fifty posts from it on every open, the cache fills misses from the posts store, and the post service invalidates it on any delete or audience change."],
 vtag="V3", cap="V3: the isolated Memcached post cache serves 4.5 M hydrations/s and enforces deletes in one place")

stage("Mechanism 3 · at protocol level", "One delete write, one cache invalidation, enforced on every read", "seq-delete", [
 "C: Here is the delete flow at protocol level.", P,
 "C: The author calls DELETE on post seventy-three eleven.", P,
 "C: The post service sets status deleted and writes an outbox row in one PostgreSQL transaction.", P,
 "C: It returns two hundred OK.", P,
 "C: The relay deletes post seventy-three eleven from Memcached and adds the ID to the recently-removed set for one hour.", P,
 "C: Three million viewer timelines still hold the sixteen-byte ID seventy-three eleven.", P,
 "C: When any of those viewers opens their feed, the hydrator multi-gets fifty post IDs from the post cache,", P,
 "C: sees that seventy-three eleven is in recently-removed or marked deleted, and drops it before returning the page.", P,
 "C: The viewer never sees the deleted post, and a background sweeper trims the stale ID from timelines lazily."],
 cap="Delete on the read path: one write hides the post everywhere within 5 seconds")

stage("Challenge 3 of 6 · the data delta", "The post cache, and a short list of what was just removed", "erd-c3", [
 "C: What this mechanism needs in the store, marked new.", P,
 "C: The post cache, in Memcached: post colon ID holds the body and the status, with a five-minute TTL as the backstop. Next to it, removed colon recent: the set of post IDs deleted or restricted in the last hour, checked on every hydration. The timelines don't change at all; they were never trusted."],
 cap="Data delta, challenge 3: post_cache (post bodies with status) and removed:recent")

S(tech(**ST.tech("pcache")), ST.say("pcache"))

push("Two failures on that cache: first, the Kafka cache-invalidation event is delayed or lost. Second, one viral post is in every reader's top fifty, so 90,000 requests a second all hit the single Memcached node owning that post ID.")
S(plain("Challenge 3 of 6 · one level deeper", "A 1-hour tombstone set + 5-min TTL backstop, and a tiny in-process local cache", cards(
  ("grn", "Tombstone set + 5-min TTL", "Deletes write synchronously to a replicated <code>removed:recent</code> Redis set (1 h TTL) checked at hydration, and Memcached entries carry a 5-min max TTL as an ultimate backstop."),
  ("amb", "In-process local cache for hot keys", "Each feed-service pod keeps a 5,000-entry in-process LRU (5 s TTL) for the hottest post bodies, absorbing viral single-key traffic before Memcached."),
  ("red", "Honest limit", "A post already rendered on a viewer's screen stays until they scroll or pull to refresh; the 5 s guarantee is on what our servers return."), cols=3)), [
 P, "C: First, deletes write synchronously to a replicated one-hour recently-removed set checked at hydration, backed by a five-minute hard TTL in Memcached.", P,
 "C: Second, each feed pod keeps a five-thousand-entry local cache with a five-second TTL so a viral post never hammers one Memcached node.", P,
 "C: Honest limit: a post already rendered on screen stays until the next scroll or refresh."])

say_slide([
 "<b>Timelines hold 16-byte IDs</b> — never trust copies for visibility",
 "<b>Hydrate 50 IDs from an isolated Memcached pool</b>; drop deleted and blocked posts on read",
 "<b>A 1-hour tombstone set + 5-min TTL</b> and a <b>5 s in-process local cache</b> cover lost events and viral hot keys"], [
 "[+]", "V: If asked, I'd say: fanned-out IDs are untrusted copies, so I never chase a delete across millions of timelines.",
 "[+]", "V: Every page filters blocked and unfollowed authors at merge and hydrates fifty posts from an isolated Memcached pool, so a delete is one write and one invalidation that takes effect within seconds everywhere.",
 "[+]", "V: A one-hour tombstone set with a five-minute cache TTL covers lost invalidations, and a small five-second in-process cache in the feed pods absorbs viral hot posts.",
 "[pause: 1.0]",
 "N: That fix creates the next question: inside the feed service, workers can crash mid-fan-out and new posts arrive while a user scrolls. How do you prevent duplicates and skipped posts?"])

# ───────── Challenge 4 · twice, or never: worker crashes and a shifting scroll ─────────
challenge(4, T, "Twice, or never: crashes and scroll shift",
          "You said a duplicate on screen is a bug and a missed close-friend post is worse. Where do duplicates and skipped posts come from when fan-out workers crash and new posts arrive while a user scrolls?",
          ["N: Challenge four enters the feed service at C4 level three: idempotent timeline writes and cursor pagination over a session snapshot."])

stage("Challenge 4 of 6 · the trace", "A replay appends twice; an offset repeats and skips", "seq-c4-dupes", [
 "C: Both ways a post repeats or gets skipped.", P,
 "C: Worker W-three takes p-nine,", P,
 "C: appends it to a thousand timelines,", P,
 "C: and crashes before committing its offset.", P,
 "C: Kafka delivers p-nine again: at-least-once.", P,
 "C: W-seven appends it again. In a plain list, a thousand readers now have it twice.", P,
 "C: On the read side, a reader asks for offset zero,", P,
 "C: and gets items zero to forty-nine, p-nine twice among them.", P,
 "C: Twelve new posts land on top while they read.", P,
 "C: They ask for offset fifty,", P,
 "C: and get twelve posts they've seen, while twelve others are never shown. We need idempotent writes and a cursor pinned to what the reader saw."],
 q=True, red=True, cap="Challenge 4 trace: a replayed event appends twice; offset pagination repeats and skips")

stage("C4 level 3 · the feed service", "Inside the feed service: seven components", "comp-feed", [
 "C: Let's open the feed service at C4 level three, because challenges four, five and six all live inside it.", P,
 "C: At the top left, a candidate merger reads the viewer's timeline and followed celebrity lists from Redis, and passes them to a visibility filter that checks the social graph's block and mute set.", P,
 "C: In the centre, a ranking client calls the ranking service under an eighty-millisecond deadline and hands the scored list to a cursor paginator.", P,
 "C: At the bottom left, a post hydrator multi-gets fifty posts from the Memcached post cache.", P,
 "C: And on the right, a timeline rebuilder handles cache misses from the posts store, while a synthetic prober measures end-to-end freshness."],
 cap="C4 component view: inside the feed service")

zoom("Challenge 4 of 6 · the break", "Plain lists duplicate on replay; offsets shift on scroll", "dup-break",
     strip(("case", "Naive answer", "“Turn on Kafka exactly-once semantics, and paginate with <code>?offset=50&amp;limit=50</code>.”"),
           ("case", "Break", "Kafka transactions cannot wrap an external Redis write, and offset pagination repeats or skips whenever the list changes.")), [
 "C: Inside the feed service, two components are marked.", P,
 "C: The candidate merger,", P,
 "C: and the cursor paginator.", P,
 "C: The naive answer asks Kafka for exactly-once delivery and uses offset-and-limit pagination.", P,
 "C: But Kafka's transactional coordinator doesn't control Redis, and an integer offset shifts every time a new post arrives or ranking scores change."], q=True, red=True, cap="C4 component zoom: candidate merger and cursor paginator")

mech_slide(4, 6, "Idempotent ZSETs + session-snapshot cursor", pid("S3") + " and " + pid("L1"),
           "Key each Redis ZSET by post_id so replayed ZADDs are no-ops; on page 1, pin 200 ranked IDs for 5 min and paginate strictly after (score, post_id).",
           "Duplicates from worker replays, and repeated or skipped posts on scroll.",
           "~3 KB in Redis per active scroll session (5-min TTL); new posts show on refresh.", [
 "C: Mechanism four: idempotent sorted sets plus a session-snapshot cursor.", P,
 f"C: It protects {ps('S3')} and {ps('L1')}.", P,
 "C: Keying each Redis sorted set by post ID makes replayed ZADDs a no-op, while pinning two hundred ranked IDs for five minutes lets subsequent pages slice strictly after `(score, post_id)`.", P,
 "C: It rules out worker-replay duplicates and mid-scroll shift.", P,
 "C: It costs three kilobytes per active scroll session; new posts appear on pull-to-refresh."], part="Mechanism")

stage("Mechanism 4 · at protocol level", "Re-delivery is a ZADD no-op; page 2 slices the pinned session snapshot", "seq-dedupe", [
 "C: At protocol level.", P,
 "C: Worker three ZADDs post nine to a thousand timelines and crashes before committing its offset.", P,
 "C: Worker seven replays post nine from the uncommitted offset.", P,
 "C: ZADD with the same post ID member is an idempotent no-op in Redis.", P,
 "C: Now the reader requests page one of their feed.", P,
 "C: The feed service ranks two hundred candidate IDs and saves that ordered list in sess viewer for five minutes.", P,
 "C: It returns the first fifty items plus a cursor holding score zero point eight two and post ID fifty-one.", P,
 "C: Twelve new posts arrive at the top of the viewer's timeline while they read.", P,
 "C: The reader scrolls and requests page two with cursor zero point eight two, fifty-one.", P,
 "C: The paginator slices the pinned session snapshot strictly after that pair: zero duplicates, zero skipped items."],
 cap="Idempotent ZADD on write; cursor over a pinned session snapshot on read")

zoom("Challenge 4 of 6 · the fix", "Deduplicate by post ID; paginate strictly after (score, post_id)", "dup-fix",
     strip(("fixb", "Mechanism", "Timeline is <code>ZSET(score=ts, member=post_id)</code>; merger deduplicates across timeline + celeb sets; page 1 writes <code>sess:{viewer}</code> (200 ranked IDs, 5 m TTL); cursor is <code>(score, post_id)</code>."),
           ("whyb", "Covers, and does not", "Covers worker crashes, dual push+pull overlap, new arrivals during scroll, and ranker non-determinism. New posts appear on pull-to-refresh.")) + rejl(*ST.rej(4)), [
 "C: On the component zoom, the fix touches the same two components.", P,
 "C: The candidate merger,", P,
 "C: and the cursor paginator.", P,
 "C: One level down: Redis sorted sets enforce uniqueness on post ID per timeline, and the merger deduplicates post IDs across the viewer's timeline and celebrity lists. On page one, the paginator stores the two hundred ranked IDs in sess viewer with a five-minute TTL and issues a cursor encoding the last item's score and post ID.", P,
 "C: That covers worker crashes, overlap when an account crosses the celebrity threshold, new posts arriving mid-scroll, and ranker non-determinism between pages.", P,
 "C: Rejected: relying on broker-only exactly-once delivery. The broker cannot atomically commit a Redis write; an idempotent data structure in Redis gives end-to-end idempotency cheaply."], cap="C4 component zoom: candidate merger and cursor paginator, fixed")

S(plain("Challenge 4 of 6 · cursor and snapshot in code", "Slice strictly after (score, post_id) on the session snapshot",
  pseudo('def page_feed(v, cur, limit=50):\n  if cur is None:                 # page 1 or refresh\n    cands = merge_filter(v)       # tl + celebs - blocks\n    ranked = rank_deadline(v, cands, 80_ms)\n    redis.setex("sess:" + v, 300, ranked)\n  else:\n    ranked = redis.get("sess:" + v) or rebuild_ranked(v)\n    ranked = [x for x in ranked if (x.s, x.id) < cur]\n  page = ranked[:limit]\n  return hydrate(page), encode(page[-1].s, page[-1].id)', hl=(2, 5, 8))), [
 "C: Here is the paginator in ten lines. Line two: when cursor is empty — page one or pull-to-refresh — we merge, filter, rank under our eighty-millisecond deadline, and store the ranked candidate list in Redis for three hundred seconds on line five. Line eight: on page two and beyond, we load that snapshot and keep only items whose score-and-ID tuple is strictly less than the cursor's tuple, then hydrate fifty."])

stage("Challenge 4 of 6 · the data delta", "A session snapshot per scrolling reader", "erd-c4", [
 "C: One thing is new in the store.", P,
 "C: sess colon reader: the two hundred ranked IDs from page one, kept for five minutes. Three kilobytes per scrolling reader. The idempotency needs nothing new: the sorted set from the primer already refuses a second copy of a member."],
 cap="Data delta, challenge 4: the session snapshot sess:{viewer_id}")

S(tech(**ST.tech("feed")), ST.say("feed"))

push("What if the user scrolls five pages later after their 5-minute session snapshot expired — or what if a close friend posted two seconds ago and the fan-out worker hasn't reached this viewer's timeline yet when page one opens?")
S(plain("Challenge 4 of 6 · one level deeper", "Deterministic tie-break on snapshot expiry; live pull of top close ties", cards(
  ("grn", "Expired session snapshot", "If <code>sess:{viewer}</code> expired after 5 minutes, re-rank current candidates and slice strictly below <code>(cursor.score, cursor.id)</code> so no item above the cursor's score band repeats."),
  ("grn", "Close-tie read backstop", "On page 1, the merger also pulls the last 5 post IDs of the viewer's top 10 close friends from their author indexes (or cache), covering any fan-out lag."),
  ("amb", "Honest limit", "After a 5-minute idle gap, re-ranking on page 3 can shift the relative order of low-scored items not yet seen, but never repeats an item above the cursor."), cols=3)), [
 P, "C: If the user leaves the app idle for ten minutes and then scrolls to page three after the session snapshot expired, we re-run candidate merge and rank, and filter strictly below the cursor's score and post ID tuple so we still don't repeat higher-scored items.", P,
 "C: And to protect the interviewer's rule that missing a close friend's post is worse than anything: on page one, alongside the celebrity lists, the merger also pulls the newest post IDs of the viewer's top ten close friends, so even if fan-out is lagging by a few seconds, a close friend's post is there immediately.", P,
 "C: The honest limit: after an expired five-minute session, re-ranking can reorder unseen lower items, which is imperceptible to the user."])

say_slide([
 "<b>At-least-once fan-out + Redis ZSET</b> keyed by <code>post_id</code> makes replays a no-op",
 "<b>Cursor encodes <code>(score, post_id)</code></b> over a 5-minute ranked session snapshot",
 "<b>Page 1 pulls top close friends</b> so fan-out lag never drops a close tie"], [
 "[+]", "V: If asked, I'd say: fan-out is at-least-once into a Redis sorted set keyed by post ID, so a worker crash and replay is a no-op.",
 "[+]", "V: Pagination never uses an offset: page one pins the two hundred ranked IDs for the session and returns a cursor with the last item's score and post ID, so scrolling never repeats or reshuffles.",
 "[+]", "V: And pulling the viewer's top close ties at read time ensures a lagging fan-out worker never hides a close friend's post.",
 "[pause: 1.0]",
 "N: That fix creates the next question: all of this assumes the viewer's timeline shard is up and the ranker answers in 80 milliseconds. What when both break on Sunday night?"])

# ───────── Challenge 5 · a timeline shard is lost, and the ranker takes 300 ms ─────────
challenge(5, T, "A shard is lost, and ranking takes 300 ms",
          "Sunday at 8 p.m.: a timeline cache shard holding five million users is lost — and at the same time, a model rollout pushes the ranking service from 70 milliseconds to 300. What do users see, and how do you stop both from cascading into a full outage?",
          ["N: Challenge five tests failure recovery and latency budgets: surviving a cache-shard stampede and a slow external ML dependency at peak."])

stage("Challenge 5 of 6 · the trace", "A rebuild wave melts the store; a 300 ms ranker breaks 200 ms", "seq-c5-cascade", [
 "C: How two local faults become a global outage.", P,
 "C: At eight p.m., shard thirty-seven dies: five million timelines gone.", P,
 "C: Seventeen hundred cold opens a second arrive,", P,
 "C: each misses,", P,
 "C: and each rebuilds by pulling two hundred followees,", P,
 "C: three hundred and forty thousand reads a second: estimate six.", P,
 "C: The store's p-ninety-nine goes from five to four hundred milliseconds, for every reader, not just the five million.", P,
 "C: And on the same evening a new ranking model answers in three hundred milliseconds.", P,
 "C: Feed p-ninety-nine reaches four hundred and twenty, then timeouts. Both recovery and ranking need hard bounds."],
 q=True, red=True, cap="Challenge 5 trace: an unthrottled rebuild wave and a slow ranker turn one lost shard into an outage")

zoom("Challenge 5 of 6 · the break", "Unthrottled rebuilds melt the store; slow ranking blows 200 ms", "resil-break",
     strip(("case", "Naive answer", "“On a cache miss, rebuild from the database; and wait for ranking because quality matters.”"),
           ("case", "Break", "1,700 rebuilds/s × 200 queries = 340,000 reads/s on Cassandra; waiting 300 ms for ranking breaks the 200 ms SLO.")), [
 "C: Inside the feed service, look at the two components that fail.", P,
 "C: The ranking client,", P,
 "C: and the timeline rebuilder.", P,
 "C: The naive answer rebuilds every missing timeline on demand and waits however long ranking takes.", P,
 "C: That turns one lost cache shard into a three-hundred-and-forty-thousand-read stampede on Cassandra, and makes our feed's latency equal to the ranking team's worst day."], q=True, red=True, cap="C4 component zoom: ranking client and timeline rebuilder")

mech_slide(5, 6, "Token-bucket rebuilds + 80 ms ranking deadline", pid("L2") + " and " + pid("L3"),
           "Coalesce misses per viewer via singleflight behind a 500/s rebuild token bucket (excess gets celebs + top 20 close ties); cap Rank at 80 ms with recency fallback.",
           "Rebuild stampedes melting Cassandra, and slow ranking breaking 200 ms.",
           "Counted recency fallback on timeouts, and partial first open above rebuild cap.", [
 "C: Mechanism five: coalesced, rate-limited rebuilds plus an eighty-millisecond ranking deadline.", P,
 f"C: It protects {ps('L2')} and {ps('L3')}.", P,
 "C: Singleflight behind a five-hundred-per-second token bucket caps Cassandra at a hundred thousand reads a second—serving celebrities plus twenty close ties above the cap—while Rank cuts off at eighty milliseconds with recency fallback.", P,
 "C: It rules out rebuild stampedes and ranking tail outages.", P,
 "C: It costs a flagged degraded feed on misses above the cap or slow ranking."], part="Mechanism")

stage("Mechanism 5 · at protocol level", "Singleflight + token bucket on shard miss; 80 ms timeout on ranking", "seq-rebuild", [
 "C: Let's trace a cold open during both failures at protocol level.", P,
 "C: The reader calls GET v1 feed while their timeline shard is cold.", P,
 "C: The feed service checks Redis and gets a cache miss.", P,
 "C: Singleflight merges duplicate taps from that user, and the rebuilder requests a token from the five-hundred-per-second bucket.", P,
 "C: With a token, it reads two hundred followees from Cassandra; without a token, it reads only the viewer's top twenty close friends and queues an async backfill.", P,
 "C: It writes the rebuilt timeline back to Redis asynchronously.", P,
 "C: Next, it calls Rank with two hundred candidate IDs and an eighty-millisecond deadline.", P,
 "C: The new model is taking three hundred milliseconds, so at eighty milliseconds the deadline fires.", P,
 "C: The feed service orders the candidates by recency and close-tie score, hydrates fifty posts, and returns in a hundred and forty milliseconds with fallback set to true."],
 cap="Degrade, never fail: capped rebuilds protect Cassandra; the 80 ms deadline protects the 200 ms SLO")

zoom("Challenge 5 of 6 · the fix", "Cap rebuild blast radius at 500/s; cut off ranking at 80 ms", "resil-fix",
     strip(("fixb", "Mechanism", "Rebuilder: <code>singleflight</code> per viewer + 500/s token bucket (100 k CQL reads/s max); over limit → celebrities + top 20 close ties. Ranking client: <code>context.WithTimeout(80ms)</code> → local recency + affinity fallback."),
           ("whyb", "Covers, and does not", "Stops a lost shard from cascading and keeps feed p99 ≤ 200 ms when ranking stalls. Does not hide a whole-region Redis loss without cross-region replicas.")) + rejl(*ST.rej(5)), [
 "C: On the feed service zoom, the fix lands on those two components.", P,
 "C: The ranking client,", P,
 "C: and the timeline rebuilder.", P,
 "C: One level down: the rebuilder wraps per-viewer misses in singleflight and draws from a five-hundred-rebuild-per-second token bucket. Readers who get a token get a full two-hundred-followee pull; readers over the limit get an instant degraded feed of celebrities plus top twenty close ties while a background worker warms their timeline. And the ranking client passes an eighty-millisecond gRPC deadline, falling back to recency weighted by close-tie affinity and setting fallback true.", P,
 "C: That caps the Cassandra blast radius regardless of how many users open at once, and keeps feed p-ninety-nine under two hundred milliseconds even if ranking is completely down.", P,
 "C: Rejected: synchronous cross-region timeline replication and unbounded ranking waits. Synchronous cross-region writes add tens of milliseconds to sixty thousand inserts a second for data we can rebuild, and waiting on ranking makes our availability theirs."], cap="C4 component zoom: ranking client and timeline rebuilder, fixed")

S(plain("Challenge 5 of 6 · the resilient read path in code", "Token-bucket rebuild and 80 ms ranking deadline in twelve lines",
  pseudo('def get_candidates(v):\n  ids = redis.zrevrange("tl:" + v, 0, 500)\n  if not ids:                     # shard miss or 30d\n    if rebuild_limiter.allow():   # 500/s global cap\n      ids = singleflight(v, lambda: pull_all(v, 200))\n      async_backfill("tl:" + v, ids)\n    else:\n      ids = pull_authors(v, top_close_ties=20)\n  return merge_dedupe(ids, pull_celebrities(v))', hl=(3, 4, 8, 9))), [
 "C: Here is the resilient gather in nine lines. Line three: on a timeline cache miss, we ask the global rebuild limiter on line four. If a token is available, singleflight coalesces concurrent requests for that viewer, pulls their two hundred followees, and backfills Redis asynchronously. Line eight: if the token bucket is empty during a shard-loss wave, we pull only their top twenty close ties immediately, then on line nine merge their followed celebrities and pass the set to the eighty-millisecond ranking call."])

api_build("Challenge 5 of 6 · the API delta", "The response says when it degraded", "GET /v1/feed", [
  ('{"items": [...],\n "next_cursor": "eyJzIjowLjc3fQ",', (), "old"),
  (' "fallback": true}', ("L2",)),
  ], [
 "C: And the read contract gains one field.", P,
 f"C: fallback: true when ranking timed out or the timeline was served degraded. The client may offer a refresh; and it is what we count. {ps('L2')} is kept by degrading, so the degradation must be visible, or it becomes the silent failure of challenge six."],
 delta=True)

push("Two pushes: first, what if an entire regional Redis timeline cluster is lost, not just one shard? Second, the ranking team asks for 120 milliseconds for a heavier model that lifts engagement — and what if your fallback rate sits at 30 percent for a week and nobody notices?")
S(plain("Challenge 5 of 6 · one level deeper", "Cross-region replica or activity warm-up; pre-rank on prefetch; SLI owner on fallback", cards(
  ("grn", "Whole-region timeline loss", "Route timeline reads to an asynchronous cross-region Redis replica (1–2 s stale) while warming the local cluster at 500 rebuilds/s in order of user activity."),
  ("amb", "The 120 ms ranking ask", "Do not move the 200 ms user SLO: either pre-rank on app background/prefetch before open, rank the top 20 fast and 30 async, or shrink hydration by 40 ms first."),
  ("red", "Fallback rate is ranking's SLI", "A 30 % fallback rate is a silent quality outage: page the ranking team when fallback exceeds 1 %, and auto-rollback any model canary that breaches it."), cols=3)), [
 P, "C: If an entire regional Redis cluster fails, we read from an asynchronous cross-region replica while warming locally at five hundred rebuilds a second.", P,
 "C: If the ranking team wants a hundred and twenty milliseconds, we keep the two-hundred-millisecond user SLO and either pre-rank on app prefetch, use a two-stage ranker, or trim hydration first.", P,
 "C: And the ranking fallback rate is an SLI with a one-percent budget that pages the ranking team and auto-rolls back bad canaries."])

say_slide([
 "<b>A timeline is derived</b>: losing a shard is a latency problem, not data loss",
 "<b>Singleflight + a 500/s rebuild token bucket</b> protect Cassandra; excess opens get an instant degraded feed",
 "<b>An 80 ms ranking deadline</b> with a counted fallback keeps p99 ≤ 200 ms"], [
 "[+]", "V: If asked, I'd say: a timeline is a derived view, so losing a cache shard is a latency problem, not data loss.",
 "[+]", "V: I protect the author index with per-user singleflight and a global rebuild rate limit, serving an instant degraded feed of celebrities and close friends to anyone over the cap.",
 "[+]", "V: And ranking gets a hard eighty-millisecond deadline with a recency-and-affinity fallback whose rate is an SLI owned by the ranking team.",
 "[pause: 1.0]",
 "N: That fix leads straight into our final challenge: when every fallback works and every server returns 200 OK in 140 milliseconds, how do you know the feed hasn't silently broken?"])

# ───────── Challenge 6 · how would you know the feed silently got worse? ─────────
challenge(6, T, "How would you know it silently got worse?",
          "Every dashboard is green, p99 latency is 140 milliseconds, and the error rate is zero — yet user engagement dropped two percent this week. What broke, and how would you have caught it in five minutes instead of seven days?",
          ["N: Challenge six is observability — always the last challenge. A feed that degrades gracefully can fail silently while every HTTP metric is green."])

stage("Challenge 6 of 6 · the trace", "A tier-routing bug drops 30 % of mid-tier authors, silently", "seq-c6-silent", [
 "C: How a hybrid feed fails silently.", P,
 "C: Monday at ten, a config push marks thirty percent of mid-tier authors as pull.", P,
 "C: The tier router stops pushing their posts.", P,
 "C: Zero errors, flat lag.", P,
 "C: A follower opens the feed.", P,
 "C: The merge pulls only authors over a hundred thousand as celebrities, so those mid-tier posts are in neither place.", P,
 "C: Two hundred OK, in a hundred and forty milliseconds, without them.", P,
 "C: A week later engagement is down two percent, and every dashboard is green. Server health never measured whether posts reach followers."],
 q=True, red=True, cap="Challenge 6 trace: mid-tier posts silently stop reaching followers; every server metric is green")

zoom("Challenge 6 of 6 · the fix", "Synthetic tiers measure post-to-visible freshness", "obs-fix",
     strip(("fixb", "Mechanism", "The synthetic prober runs canary authors in all 3 tiers (Push, Mid, Pull) that post every 60 s, and canary followers that poll <code>GET /v1/feed</code> to measure <code>post_to_visible_seconds</code> per tier (SLO: p95 ≤ 5 s)."),
           ("whyb", "Covers, and does not", "Catches tier-routing mismatches, stuck lanes, broken celebrity merges, and stale delete filters within 2 minutes. Paired with quality SLIs for ranking regressions.")) + rejl(*ST.rej(6)), [
 "C: Inside the feed service, the fix lives in our seventh component.", P,
 "C: The synthetic prober.", P,
 "C: Canary authors in Push, Mid, and Pull publish every sixty seconds while canary followers poll every second to record post-to-visible freshness per tier—catching Monday's bug within two minutes.", P,
 "C: That covers tier-routing bugs, stuck lanes, celebrity merges, and delete filters.", P,
 "C: Rejected: relying on CPU, memory, and HTTP 200 latency dashboards."], cap="C4 component zoom: the synthetic prober measures the user promise per tier")

S(plain("Challenge 6 of 6 · measuring the promise", "Freshness probes per tier, quality SLIs, and conservation", cards(
  ("grn", "Freshness SLI per tier", "Canary authors in Push, Mid and Pull post every 60 s; readers measure <code>post_to_visible</code> and <code>delete_to_hidden</code> (≤ 5 s)."),
  ("grn", "Feed quality SLIs", "Track <code>empty_feed_rate</code>, <code>ranking_fallback_rate</code> (&lt; 1 %), <code>degraded_rebuild_rate</code>, and close-tie top-10 share."),
  ("grn", "Event conservation", "Every minute: <code>posts_committed == push_done + mid_done + celeb_appends</code>; any gap pages."), cols=3) +
  strip(("whyb", "Catching Monday's bug", "At 10:02, <code>post_to_visible{tier='mid'}</code> breaches 60 s and pages with the offending tier named."), cols="one")), [
 "C: Three pillars of observability.", P,
 "C: Synthetic freshness and delete-to-hidden SLIs per tier under five seconds.", P,
 "C: Live quality SLIs: empty-feed rate, ranking fallback rate, degraded rebuild rate, and close-tie share.", P,
 "C: Per-minute conservation: committed posts must equal completed push, mid, and celebrity writes.", P,
 "C: Together they page on Monday's bug at ten-oh-two with the offending tier named."])

S(plain("Challenge 6 of 6 · reading the signals", "Symptom pairs: two metrics, one root cause", table(["When you see", "Paired with", "Root cause and action"], [
  ["<code>post_to_visible{tier='mid'}</code> &gt; 60 s", "Kafka lag flat, errors = 0", "tier-routing mismatch: mid-tier authors marked pull but not in celebrity merge"],
  ["<code>feed.general</code> lag climbing", "post rate flat", "fan-out workers slow or Redis pipeline contention (not a traffic burst)"],
  ["<code>ranking_fallback_rate</code> &gt; 5 %", "Rank service p99 normal (60 ms)", "client deadline or circuit-breaker misconfigured in feed service"],
  ["Cassandra <code>author_index</code> reads 3 ×", "Redis timeline hit ratio drops 1 %", "a timeline shard died and triggered a rebuild wave (capped at 500/s)"],
  ["Session engagement down 2 %", "freshness, fallback &amp; empty-feed all normal", "a ranking model quality regression: roll back the model canary"]], "bt xs")), [
 "C: Reading metrics in pairs:", P,
 "C: Mid-tier freshness breaching with flat lag pinpoints a tier-routing mismatch.", P,
 "C: General lag climbing with flat post rate pinpoints slow workers or Redis contention.", P,
 "C: High fallback rate while Rank p-ninety-nine is sixty milliseconds pinpoints our client timeout config.", P,
 "C: Cassandra reads tripling with a one-percent Redis hit drop pinpoints a capped shard rebuild.", P,
 "C: And engagement down while freshness and fallbacks are normal pinpoints a ranking model regression."])

push("Finance says the Redis timeline cluster's RAM bill doubled over two quarters while daily active users grew only ten percent. Where did the memory go, and what lever do you pull before buying more nodes?")
S(plain("Challenge 6 of 6 · one level deeper", "Observe cost per active user, and pull the three memory levers first", cards(
  ("grn", "Active window drift", "Track <code>inserts_to_inactive_share</code>: if the 30-day active cut-off drifted to 90 days, tighten it back to 30 d (or 14 d) to drop dormant timelines."),
  ("amb", "Timeline depth bound (500 → 300)", "Measure scroll depth: if 99 % of sessions read ≤ 250 items, trimming the sorted-set cap from 500 to 300 IDs saves 40 % of cluster RAM immediately."),
  ("red", "Mid-tier threshold lever", "Track <code>entries_per_timeline</code> by author tier: if mid-tier creators swelled, tighten mid-tier active targeting to 24 h or lower the pull threshold."), cols=3)), [
 P, "C: First lever: check if the thirty-day active cutoff drifted and tighten it to drop dormant timelines.", P,
 "C: Second lever: if ninety-nine percent of sessions read under two hundred and fifty items, trimming the sorted-set cap from five hundred to three hundred saves forty percent of RAM immediately.", P,
 "C: Third lever: tighten the mid-tier active window or pull threshold before buying double the hardware."])

say_slide([
 "<b>Measure the user promise</b>: synthetic authors and followers time <code>post-to-visible</code> per tier",
 "<b>Track quality SLIs</b> — empty feeds, ranking fallbacks, close-tie share — and read symptoms in pairs",
 "<b>Watch RAM per DAU</b> and pull the active-window or 500 → 300 bound lever before buying hardware"], [
 "[+]", "V: If asked, I'd say: I measure the promise to the user, not just server health — synthetic authors and followers in all three tiers post and read every minute so we know post-to-visible freshness per tier.",
 "[+]", "V: I pair that with quality SLIs like empty-feed rate, ranking fallback rate, and close-tie share, and read symptoms in pairs to isolate routing bugs from ranking regressions.",
 "[+]", "V: And I track timeline RAM per daily active user so we pull the thirty-day active window or the five-hundred-ID cap before buying a bigger Redis cluster.",
 "[pause: 1.0]"])
