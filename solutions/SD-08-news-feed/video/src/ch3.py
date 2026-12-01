from dsl import *
P = "[+]"

# ───────────────────────── 3 · API contracts and the data model ─────────────────────────
chapter(3, "API and data model", 2, "What crosses the wire, and which stores are truth versus derived", [
 "C: Chapter three: the wire contracts and the physical data model. Every endpoint is tagged with the functional requirement it serves, and every store is marked as either durable truth or a rebuildable derived view."])

S(plain("API · publish and read (FR1, FR2)", "Time-ordered post IDs on write; a score-and-ID cursor on read",
  chips("serves FR1 & FR2", "idempotent publish; cursor, never offset") +
  code('POST /v1/posts          Idempotency-Key: 7c1e9f4a-2b\n{"text": "Launch day", "media_ids": ["m_88"]}\n201 {"post_id": "1860371549", "created_at": "18:00Z"}\n\nGET /v1/feed?limit=50&cursor=eyJzIjowLjgyfQ\n200 {"items": [{"post_id": "186037", "author": "u_42",\n                "text": "Launch day"}],\n     "next_cursor": "eyJzIjowLjc3fQ", "fallback": false}', "http", hl=(1, 3, 5, 8))), [
 "C: Publishing and reading on the wire, serving FR1 and FR2.",
 "C: On POST v1 posts, the client sends an idempotency key minted when the user taps post, the text, media IDs uploaded through the media pipeline, and the audience. The server commits the post and outbox row and returns two-oh-one with a sixty-four-bit time-ordered post ID. A retry with the same key returns two hundred with the same post ID.",
 "C: On GET v1 feed, the client passes a limit of fifty and an opaque cursor. The cursor encodes the ranking score and post ID of the last item on the previous page — never an integer offset, which shifts when new posts arrive. And the response carries a boolean fallback flag so both the client and our telemetry know when ranking or timeline rebuild degraded."])

S(plain("API · all endpoints and internal RPCs", "Five contracts, each tied to a requirement", table(["Endpoint or RPC", "Serves", "What it does and returns"], [
  ["<code>POST /v1/posts</code> + <code>Idempotency-Key</code>", "FR1", "201 <code>{post_id}</code> (retry → 200); writes <code>post</code>, <code>outbox</code>, <code>author_index</code>"],
  ["<code>GET /v1/feed?limit=50&amp;cursor=</code>", "FR2", "200 <code>{items[50], next_cursor, fallback}</code>; cursor is <code>(score, post_id)</code>"],
  ["<code>POST</code> · <code>DELETE /v1/follows/{id}</code>", "FR3", "200; writes graph edge; no timeline backfill (merge or next post covers it)"],
  ["<code>DELETE /v1/posts/{id}</code> · <code>POST /v1/blocks/{id}</code>", "FR4", "200; sets <code>status=deleted</code> + outbox invalidation; hidden on read ≤ 5 s"],
  ["<code>Rank(viewer_id, candidate_ids[], deadline_ms=80)</code>", "FR2", "internal gRPC: 200 candidate IDs in, scores out within 80 ms or local fallback"]], "bt xs mx")), [
 "C: All five contracts in one table.", P,
 "C: Publish writes the post row, the outbox row, and the author-index entry, keyed by the client's idempotency key.", P,
 "C: Read returns fifty hydrated posts, the next score-and-ID cursor, and the fallback flag.", P,
 "C: Follow and unfollow update the social graph edge with no timeline backfill: if you follow a celebrity, your very next read merges their recent list; if you unfollow or block someone, your next read filters them out immediately.", P,
 "C: Delete and block write the tombstone and emit a cache invalidation event so the post disappears on read within five seconds.", P,
 "C: And internally, Rank takes the viewer ID, up to two hundred candidate post IDs, and an eighty-millisecond deadline: IDs in, scores out, while heavy user and post features stay inside the ranking service."])

S(dia("Data · physical model", "Three durable stores of truth above; two in-memory caches below", "erd-physical",
      cap="The physical model: sharded PostgreSQL and Cassandra hold truth; Redis and Memcached hold derived views"), [
 "C: The physical data model, built table by table.", P,
 "C: First, the post table in sharded PostgreSQL, the red header in the centre because the whole design hinges on it. Its primary key is a sixty-four-bit post ID packing a millisecond timestamp, the logical shard ID, and a sequence, plus a unique constraint on author and client idempotency key, the audience, and the status.", P,
 "C: Second, to its left, the outbox table on the exact same PostgreSQL shard, committed in the same local transaction as the post creation or deletion it announces.", P,
 "C: Third, to its right, the author index in Cassandra: partitioned by author ID and clustered by created-at descending and post ID. One single-partition slice scan returns any author's newest hundred post IDs for celebrity pulls, shard-loss rebuilds, or forty-eight-hour catch-up.", P,
 "C: Fourth, on the lower left in memory, the Redis Cluster timeline cache: a sorted set per active viewer capped at five hundred sixteen-byte IDs, a replicated sorted set per celebrity capped at a hundred IDs, and a five-minute ranked session snapshot for stable pagination. Derived and rebuildable.", P,
 "C: Fifth, on the lower right, the isolated Memcached post cache: hydrated post bodies and statuses with a five-minute TTL, plus a one-hour recently-removed tombstone set that backs up cache invalidation."])

S(dia("Data · the lifecycle of one post", "From published and fanned out to restricted, deleted and purged", "state-post",
      cap="The lifecycle of a post: visibility changes happen immediately on read; timeline cleanup is lazy"), [
 "C: And the lifecycle of one post.", P,
 "C: It starts Published when the post row and outbox row commit in PostgreSQL.", "[+2]",
 "C: The fan-out worker either pushes its ID to active followers or appends it to the celebrity's recent list: state FannedOut.", "[+2]",
 "C: If the author narrows the audience, the row becomes Restricted, enforced immediately by the read-time filter.", "[+2]",
 "C: If the author deletes the post — from FannedOut or Restricted — the row becomes Deleted, the post cache is invalidated, and the ID enters the recently-removed set, hiding it everywhere within five seconds.", "[+3]",
 "C: Later, a background job lazily trims stale IDs from timelines until the post is Purged.", "[+2]",
 "C: And if a viewer's timeline shard is lost or expired after thirty inactive days, opening the app transitions their view through Rebuilt by pulling the author index."])
