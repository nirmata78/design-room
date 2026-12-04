from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope: every major number as a causal chain ─────────────────────────
# GUIDELINES §3.3 (issue #18): calculation → threshold (named, labelled) → the naive design and how it breaks → what it forces,
# and where the number is used later. A number that does not cross its threshold says so: that is a decision too.
chapter(2, "Estimates", 1, "Seven numbers, each one ending in a decision", [
 "C: Numbers next. For each one I say which capacity it is compared with, what the obvious design is, how that design breaks at this number, and what it forces. Seven numbers. Every figure is illustrative, and every one starts from the scale line."])

estimate("Estimates · 1 of 7 · feed opens", "90,000 opens a second; 18 million reads if we pull",
  "2.5 B opens/day ÷ 86,400 s ≈ 29,000/s; × 3 evening = <b>90,000/s</b>. × 200 followees = <b>18 M author-index reads/s</b>",
  "One Cassandra node: ~10–20 k partition reads/s <i>(illustrative)</i>. 18 M/s is <b>~1,000 nodes</b> of reads alone",
  "Pull on open: gather 200 followees' recent posts per open. Each open waits for the slowest of 200 reads, 90,000 times a second",
  "Reading must cost <b>one key per open</b>, not one per followee: some view per reader is <b>precomputed</b>",
  ["C1", "R2", "ch5"], [
 "C: The read side first, because reads outnumber writes fifty to one.", P,
 "C: Two and a half billion opens a day is about twenty-nine thousand a second. Three times that in the evening: ninety thousand opens a second. If every open gathers its two hundred followees' recent posts, that's eighteen million author-index reads a second.", P,
 "C: Compared with what? One Cassandra node serves roughly ten to twenty thousand partition reads a second. Illustrative, but the order of magnitude is the point: eighteen million a second is on the order of a thousand nodes, just for reads.", P,
 "C: The naive design is pull on open: fan-out on read. It's simple and always correct. But each open waits for the slowest of two hundred reads, ninety thousand times a second.", P,
 "C: So this number forces the first idea: an open must cost one key, not one per followee. Some view per reader has to be precomputed. How to build it is the crux of the round.", P,
 "C: V1 will still pull, on purpose, because it's correct. Challenge one breaks it with this number, runner-up R2 meets it again, and chapter five turns it into the crossover."],
 ref="E-opens")

estimate("Estimates · 2 of 7 · posts and fan-out", "1,700 posts a second become 120,000 inserts",
  "1.5 B posts/month ≈ 50 M/day ÷ 86,400 ≈ <b>580/s</b>; × 3 = <b>1,700/s</b>. × 200 followers = <b>120,000 inserts/s</b>; active only (~50 %) → <b>60,000/s</b>",
  "One Redis shard: ~100 k+ simple writes/s <i>(illustrative)</i>. <b>Not crossed</b>: a handful of shards, a few dozen workers",
  "Writing posts is not the problem: 1,700 rows/s fit a few SQL shards. Pushing to the <b>average</b> author's followers is cheap too",
  "Push is affordable for ordinary authors; <b>skip followers inactive for 30 days</b> and halve it",
  ["C1", "R1", "C2"], [
 "C: Second, the write side.", P,
 "C: One and a half billion posts a month is about fifty million a day: five hundred and eighty a second, seventeen hundred at peak. If each post's ID is copied to two hundred followers, that's a hundred and twenty thousand timeline inserts a second. About half of all followers haven't opened the app in thirty days; skip them, and it's sixty thousand.", P,
 "C: One Redis shard does well over a hundred thousand simple writes a second. This number does not cross its threshold: a handful of shards, a few dozen workers.", P,
 "C: So nothing breaks here. Seventeen hundred post rows a second fit a few SQL shards, and pushing the average post to its followers is cheap.", P,
 "C: The decision: push is affordable for ordinary authors, and the active-only filter halves it. A number that doesn't cross its threshold is still a decision.", P,
 "C: It's the case for runner-up R1, and challenge two sharpens the active filter."],
 ref="E-fanout")

estimate("Estimates · 3 of 7 · the celebrity post", "One post, 110 million followers: 15 minutes of the fleet",
  "110 M followers ÷ 120,000 inserts/s ≈ <b>900 s (15 min)</b> of the whole fan-out fleet, for one post",
  pid("L1") + ": a post visible to active followers within <b>5 s</b>, p95",
  "Push to every follower: one celebrity post is 110 M writes, and every ordinary post queues behind it",
  "Authors above some follower count are <b>never pushed</b>: their posts are <b>pulled</b> at read time",
  ["C1", "R1", "C2"], [
 "C: Third, the number that breaks push.", P,
 "C: A celebrity with a hundred and ten million followers posts once. At a hundred and twenty thousand inserts a second, the whole fleet's capacity, that's nine hundred seconds. Fifteen minutes, for one post.", P,
 f"C: The threshold is the freshness requirement, {ps('L1')}: five seconds at p-ninety-five.", P,
 "C: So the naive design, push to every follower, fails twice: the celebrity's own post arrives minutes late, and every ordinary post queues behind it.", P,
 "C: This forces the second idea: above some follower count, an author is never pushed. Their posts are pulled when the reader opens. Where that line sits is challenge two.", P,
 "C: It breaks runner-up R1 in challenge one."],
 ref="E-celeb")

estimate("Estimates · 4 of 7 · timeline memory", "IDs take 4 terabytes; post bodies would take 250",
  "500 M readers × 500 entries × 16 B = <b>4 TB</b>; × 3 replicas = <b>12 TB</b>. With 1 KB bodies: <b>250 TB</b> (750 TB replicated)",
  "One cache node: ~64–100 GB of usable RAM <i>(illustrative)</i>. 12 TB ≈ <b>150 nodes</b>; 750 TB ≈ <b>9,000</b>",
  "Copy the post itself into every timeline: 60 × the memory, and an edit or delete must chase every copy",
  "Timelines hold <b>16-byte IDs only</b>, bounded at <b>500</b>, for <b>active</b> readers; bodies live in one place",
  ["C1", "C3", "C6"], [
 "C: Fourth, how much memory a precomputed view costs.", P,
 "C: Five hundred million readers, five hundred entries each, sixteen bytes an entry from the primer: four terabytes. Three replicas: twelve. If each entry carried a one-kilobyte post body instead, two hundred and fifty terabytes, seven hundred and fifty replicated.", P,
 "C: A cache node has sixty-four to a hundred gigabytes of usable memory. Twelve terabytes is about a hundred and fifty nodes: a real cluster, but an ordinary one. Seven hundred and fifty terabytes is nine thousand.", P,
 "C: So the naive design, copying the post into every timeline, costs sixty times the memory. Worse, an edit or a delete must then chase every copy.", P,
 "C: This forces the shape of a timeline: sixteen-byte IDs only, capped at five hundred, only for readers active in the last thirty days. Post bodies live in exactly one place.", P,
 "C: You'll see it in challenge one's timeline cache, in challenge three's deletes, and in challenge six's memory bill."],
 ref="E-ram")

estimate("Estimates · 5 of 7 · hydration", "4.5 million post reads a second, from a 100 GB hot set",
  "90,000 opens/s × 50 posts = <b>4.5 M post reads/s</b>. Hot set: 50 M posts/day × 2 days × 1 KB ≈ <b>100 GB</b>",
  "One PostgreSQL shard: ~10–50 k point reads/s <i>(illustrative)</i>. 4.5 M/s is <b>90–450 shards</b> of read capacity",
  "Hydrate from the database of record: hundreds of shards sized for reads of 100 GB of data",
  "An <b>isolated post cache</b> in memory: 100 GB serves 4.5 M reads/s; the database fills misses",
  ["C3", "V3"], [
 "C: Fifth: once we have fifty winning IDs, we need fifty post bodies. Hydration.", P,
 "C: Ninety thousand opens a second times fifty posts is four and a half million post reads a second. But which posts? Mostly the last two days: fifty million a day, two days, a kilobyte each. About a hundred gigabytes.", P,
 "C: One PostgreSQL shard serves ten to fifty thousand point reads a second. Four and a half million is ninety to four hundred and fifty shards of read capacity.", P,
 "C: So the naive design, hydrate from the database of record, buys hundreds of shards to read a hundred gigabytes.", P,
 "C: This forces a separate post cache in memory: a hundred gigabytes serves four and a half million reads a second, and the database only fills misses. Isolated, so a hot post can't evict timelines.", P,
 "C: That's challenge three and version three."],
 ref="E-hydrate")

estimate("Estimates · 6 of 7 · losing a cache shard", "One lost shard: 340,000 rebuild reads a second",
  "500 M timelines ÷ 100 shards = <b>5 M per shard</b>; 20 % open in 10 min ≈ <b>1,700/s</b> × 200 followees = <b>340,000 reads/s</b>",
  "Spare read capacity of the author index, beyond normal traffic: ~<b>100 k reads/s</b> <i>(illustrative)</i>",
  "Rebuild every missing timeline on first open, unthrottled: 3 × the spare, and the slowdown hits <b>every</b> reader",
  "Rebuilds <b>coalesced and rate-limited</b> (500/s ≈ 100 k reads/s); readers over the limit get a <b>degraded</b> feed",
  ["C5"], [
 "C: Sixth: failure. A timeline is derived, so losing it is never data loss. But what does rebuilding cost?", P,
 "C: Five hundred million timelines over a hundred shards: five million per shard. If one dies and a fifth of those readers open the app in the next ten minutes, that's seventeen hundred rebuilds a second, each pulling two hundred followees. Three hundred and forty thousand reads a second.", P,
 "C: Compare it with the author index's spare capacity beyond normal traffic: say a hundred thousand reads a second.", P,
 "C: The naive design rebuilds every missing timeline on first open. That's three times the spare, and the slowdown hits every reader of the store, not just the five million.", P,
 "C: So rebuilds must be coalesced per reader and rate-limited: five hundred a second is a hundred thousand reads. Readers over the limit get a degraded feed at once.", P,
 "C: That's challenge five."],
 ref="E-rebuild")

estimate("Estimates · 7 of 7 · the latency budget", "Why ranking gets 80 ms and not 150",
  "200 ms − 20 network − 10 timeline read − 10 visibility filter − 20 hydration = <b>140 ms</b> of room",
  pid("L2") + ": first page within <b>200 ms</b> at p99 (the clarifying answer)",
  "Wait for ranking: 70 ms on a good day fits; on a bad model rollout, <b>300 ms</b> blows the whole feed",
  "Ranking gets a hard <b>80 ms deadline</b> and a local fallback; <b>60 ms</b> stays spare for tail jitter",
  ["C5"], [
 "C: The last number is a budget, derived by subtraction.", P,
 "C: Start from two hundred milliseconds. Subtract what is fixed: twenty for network and serialisation, ten to read the timeline and celebrity lists, ten for the block and visibility check, twenty for the fifty-post multi-get. A hundred and forty milliseconds remain.", P,
 f"C: The threshold is the requirement itself: {ps('L2')}.", P,
 "C: The naive design waits for ranking. Seventy milliseconds on a good day fits. On the day a heavier model rolls out at three hundred, the whole feed is late, and ranking belongs to another team.", P,
 "C: So ranking gets a hard eighty-millisecond deadline and a local fallback, and sixty milliseconds stay spare for tail jitter, a slow shard or a garbage-collection pause.", P,
 "C: That deadline is enforced in challenge five."],
 ref="E-budget", kind="budget")

S(dia("Estimates · the budget as one bar", "200 ms, stage by stage, with the spare named", "budget",
      chip=chips("initial target", "p99 ≤ 200 ms"),
      cap="The 200 ms read budget: 140 ms across the stages, ranking capped at 80 ms, 60 ms spare"), [
 "C: The same budget as one bar: twenty milliseconds to fetch and filter, eighty for ranking, twenty for the post cache, twenty for the network. A hundred and forty used, sixty spare."])

S(plain("Estimates · summary", "Seven numbers and the decision each one made", table(["Number", "Arithmetic", "Decision it forced"], [
  ["<b>90 k opens/s · 18 M reads/s</b>", "2.5 B/day × 3; × 200 followees", "precompute a view per reader"],
  ["<b>120 k inserts/s</b>", "580 posts/s × 200; 50 % active", "push is affordable for ordinary authors"],
  ["<b>900 s per celebrity post</b>", "110 M ÷ 120 k/s", "pull authors above a line"],
  ["<b>4 TB vs 250 TB</b>", "500 M × 500 × 16 B", "16-byte IDs, 500 per active reader"],
  ["<b>4.5 M post reads/s</b>", "90 k × 50; 100 GB hot", "an isolated post cache"],
  ["<b>340 k rebuild reads/s</b>", "1,700/s × 200", "coalesced, rate-limited rebuilds"],
  ["<b>80 ms for ranking</b>", "200 − 60 fixed, 60 spare", "a hard deadline with a fallback"]], "bt xs mx")), [
 "C: On one slide, as I'd leave it on the whiteboard.", P,
 "C: Ninety thousand opens and eighteen million reads: precompute.", P,
 "C: A hundred and twenty thousand inserts: push is affordable for most.", P,
 "C: Nine hundred seconds per celebrity post: pull above a line.", P,
 "C: Four terabytes against two hundred and fifty: IDs only.", P,
 "C: Four and a half million post reads: a post cache.", P,
 "C: Three hundred and forty thousand rebuild reads: coalesce and rate-limit.", P,
 "C: And eighty milliseconds for ranking, with a fallback.",
 "N: Notice every row ends in a decision, not a number. That is what is graded in this chapter."])
