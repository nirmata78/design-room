# 11 · Feeds and fan-out — a materialised view per reader

Home timelines, notification inboxes, activity streams, "people you follow" lists: they all ask *what has everyone I follow
done recently?* The answer is a **join between a follow graph and a stream of posts**, and the whole design is about when that
join is computed: when the post is written, when the reader opens the app, or a mix decided per author.

---

## The two pure answers

| | **Fan-out on read (pull)** | **Fan-out on write (push)** |
|---|---|---|
| On a new post | one write: append to the author's own list | one write **per follower**: copy the post ID into each follower's timeline |
| On an open | gather every followee's recent posts, merge, rank | read one key: the reader's timeline |
| Cost grows with | followees × opens | followers × posts |
| Breaks on | read rate: 90 k opens/s × 200 followees = 18 M reads/s | the tail: one 110 M-follower post = 900 s of a 120 k inserts/s fleet |
| Deletes, blocks | trivial: one copy of everything | every copy is stale; enforce visibility on read, never by chasing copies |
| Good for | small scale, or authors with huge audiences | ordinary authors with modest audiences, read-heavy products |

{: .say }
> "Reads outnumber writes fifty to one, so I precompute a timeline per reader by pushing post IDs. But the follower distribution
> has a tail of a hundred million, so above a line I don't push: those authors are pulled and merged when the reader opens."

## The hybrid, and where the line sits

The line is **derived from both sides**, never guessed:

- **Write side**: a post's fan-out must finish well inside the freshness target. At 120 k inserts/s for the whole fleet, 10 k
  followers take 0.08 s and 1 M take 8 s. So push stops somewhere between 10 k and 100 k.
- **Read side**: every pulled author costs a read on every open. About 20 lists at ~0.5 ms each is 10 ms of a 200 ms budget.
  So the line must be high enough that a typical reader follows fewer than ~20 pulled authors.
- **Tiers and hysteresis**: push below ~10 k followers (to followers active in 30 days), a mid tier to ~100 k (followers active
  in 24 hours), pull above 100 k. Promote at 100 k, demote only below 50 k, so an account near the line does not flap.
- **Crossing needs no backfill**: posts already pushed stay in timelines and age out; new posts come from the author's list;
  the merge de-duplicates by post ID.
- **Power readers** who follow hundreds of pulled authors get their merge precomputed in the background every few minutes.

## What a timeline is, physically

- **A sorted set per reader**: member = post ID, score = time (or a ranking score). Inserting the same member twice changes
  nothing, which makes at-least-once fan-out safe. Read the newest N in one call; trim to a hard bound (500).
- **IDs, not bodies**: 500 M readers × 500 entries × 16 B = 4 TB; with 1 KB bodies, 250 TB. Bodies live once, in a separate
  post cache, and are **hydrated** for the ~50 posts actually shown.
- **Time-ordered 64-bit IDs** (Twitter's *Snowflake* layout: 41–42 bits of milliseconds, a machine or shard number, a per-ms
  sequence) sort by time without a lookup and are minted without coordination.
- **Active readers only**: a reader idle for 30 days has no timeline; it is rebuilt by pull on their next open.
- **Derived, so rebuildable**: losing a cache shard is a latency event, not data loss. Coalesce rebuilds per reader
  (*singleflight*) and rate-limit them, or the rebuild wave flattens the store every reader depends on.

## The read path, in order

1. Read the reader's timeline and the lists of the pulled authors they follow; merge and de-duplicate by post ID.
2. Filter visibility **now**: blocks, mutes, audience, deletes (a short "recently removed" set covers a lost invalidation).
3. Rank a few hundred candidates under a **hard deadline** with a local fallback (recency plus affinity), and count fallbacks.
4. Hydrate the winning ~50 from the post cache with one multi-get.
5. Return a **cursor** — the last item's `(score, post_id)` over a short-lived ranked snapshot — never an offset, which repeats and
   skips items whenever new posts arrive.

## When you do not need any of this

Below roughly 1,000 opens a second at peak (a few million daily users), pull on open with a 60-second per-reader result
cache over a `(author_id, created_at DESC)` index is enough: 200 misses/s × 200 followees = 40,000 index reads/s on a few
read replicas. Name the crossover number, and push becomes an evolution rather than a starting point.

## Traps

- **"Hybrid" with no number.** The grade is on the arithmetic that places the line, and on what happens when an account crosses it.
- **Bodies in timelines.** 60 × the memory, and every edit or delete chases copies.
- **Deleting from every timeline.** The delete fans out as wide as the post and races in-flight inserts; filter on read instead.
- **Offset pagination** on a live feed.
- **Waiting on ranking** without a deadline: your latency becomes the ranking team's worst day.
- **Watching only server health.** A routing bug can drop a whole tier's posts with every request returning 200 in 140 ms;
  measure *post-to-visible* time with synthetic authors and followers in every tier.

**Sources.** Redis documentation, *Sorted sets*; Twitter Engineering, *Announcing Snowflake* (2010). **Decisive in:**
[SD-08 News feed](../solutions/SD-08-news-feed/SD-08_News_Feed_Reference_Design.md).
