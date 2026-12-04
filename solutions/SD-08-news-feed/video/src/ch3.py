from dsl import *
P = "[+]"

# ───────────────────────── 3 · API contracts and the data model, derived (GUIDELINES §3.4, §3.5) ─────────────────────────
chapter(3, "API and data model", 2, "Journeys → contracts → entities → columns, one step at a time", [
 "C: Chapter three. I won't write a finished API and five finished tables. I'll walk each requirement as a journey, let the endpoint fall out of it, and add each field only when something needs it. Then the entities, their names, and the columns, one group at a time."])

# ═════════ 3.1 · journeys → API ═════════
subchapter("3.1", "Journeys → API", ["N: Three point one: one journey per functional requirement. Watch what is known at each step; that is what decides the contract."])

# ── FR2 · the reader opens the feed (the core one, first) ──
stage("3.1 · journey for FR2", "The reader opens the app: what is known, and what must happen", "j-read", [
 "C: FR2 first, because reads are fifty times more frequent. The reader opens the app.", P,
 "C: What does the phone know? Who the reader is, from the auth token. And, when scrolling, where the last page ended. Nothing else.", P,
 "C: It asks for the first page: fifty posts.", P,
 "C: The feed service has to learn who this reader follows and blocks. That lives in the social graph, owned by another team.", P,
 "C: Then the recent post IDs of those authors.", P,
 "C: Then scores for about two hundred candidates, from the ranking service.", P,
 "C: Then the bodies of the fifty winners.", P,
 "C: And it answers: fifty posts, and where to continue."],
 cap="Journey FR2: from what the phone knows to fifty ranked posts and a place to continue")

api_build("3.1 · API for FR2", "GET /v1/feed, one field at a time", "GET /v1/feed", [
  ("GET /v1/feed?limit=50", ("FR2",)),
  ("            &cursor=eyJzIjowLjgyfQ", ("FR2", "S3")),
  ("Authorization: Bearer <reader token>", ("FR2",)),
  ("HTTP/1.1 200 OK", ("L2",)),
  ('{"items": [{"post_id": "1860371549",', ("FR2",)),
  ('   "author": {"id": "u-42", "name": "Ana"},\n   "text": "Launch day", "media": [...]}],', ("FR2",)),
  (' "next_cursor": "eyJzIjowLjc3fQ"}', ("FR2", "S3"))], [
 "C: The endpoint falls out of the journey.", P,
 "C: GET v1 feed, with a limit of fifty: the first page FR2 names.", P,
 f"C: A cursor for every page after the first: an opaque value saying where the last page ended. Not an offset; challenge four shows why an offset repeats posts and breaks {ps('S3')}.", P,
 "C: The reader comes from the Authorization header, never from a parameter, so nobody reads someone else's feed.", P,
 f"C: A synchronous two hundred. Reading must answer in two hundred milliseconds, {ps('L2')}, so there is nothing to defer.", P,
 "C: The items: each one carries its post ID, so the client can de-duplicate and act on it.", P,
 "C: The author's display data, the text and the media references: exactly what the screen draws.", P,
 "C: And the next cursor, to continue."])

S(plain("3.1 · the field audit", "What is not in v1, and why I say it out loud", cards(
  ("red", "like_count, comment_count", "Not in any FR here: a separate counter service, read beside hydration (a follow-up)."),
  ("red", "rank score", "Internal. Shown to the client, it becomes a contract the ranking team can never change."),
  ("red", "offset, page number", "Repeats and skips posts when new ones arrive: the cursor replaces them."),
  ("red", "seen / read state", "No requirement here; it would turn every read into a write."), cols=2)), [
 "C: The fields I'm leaving out, said aloud, because an interviewer will ask.", P,
 "C: Like and comment counts: no requirement in scope. They come from a separate counter service, read beside hydration. That's a follow-up.", P,
 "C: The ranking score: internal. Expose it once and it's a contract the ranking team can never change.", P,
 "C: An offset or page number: it repeats and skips posts whenever new ones arrive. The cursor replaces it.", P,
 "C: Seen or read state: no requirement needs it, and it would turn every read into a write.",
 "N: A field with no requirement behind it is a question the interviewer gets to ask you. Cut it first."])

# ── FR1 · the author publishes ──
stage("3.1 · journey for FR1", "The author taps Post: commit the truth, answer fast", "j-publish", [
 "C: FR1: publishing.", P,
 "C: The phone knows who the author is, the text, and the IDs of media already uploaded through the media pipeline.", P,
 "C: It sends the post with its audience and a key that makes a retry safe.", P,
 "C: The post service commits the post. This row is the durable truth.", P,
 "C: It indexes the post under its author, newest first, because readers will ask for an author's recent posts.", P,
 "C: And it answers with the post's ID and time.", P,
 "C: Followers learn about it later. Not inside this request: the five-second freshness target gives us time, and a celebrity post could never finish inside a request."],
 cap="Journey FR1: commit the post and its author index, answer with the ID; followers are told later")

api_build("3.1 · API for FR1", "POST /v1/posts, one field at a time", "POST /v1/posts", [
  ("POST /v1/posts\nAuthorization: Bearer <author token>", ("FR1",)),
  ("Idempotency-Key: 7c1e-4b9a-…", ("S2", "S3")),
  ('{"text": "Launch day",\n "media_ids": ["m-88"],', ("FR1",)),
  (' "audience": "followers"}', ("FR4",)),
  ("HTTP/1.1 201 Created", ("S2",)),
  ('{"post_id": "1860371549",\n "created_at": "2026-12-02T18:04:11Z"}', ("FR1", "FR4"))], [
 "C: The contract, field by field.", P,
 "C: POST v1 posts. The author is the token's owner, never a body field.", P,
 f"C: An Idempotency-Key, minted when the author taps Post. A mobile retry after a lost answer is normal: the key makes the retry return the same post instead of a second one, and the client can keep retrying until it hears back. That's {ps('S2')} and {ps('S3')}.", P,
 "C: The text and media IDs: what FR1 publishes. Media bytes never pass through here.", P,
 "C: The audience, because FR4 lets an author narrow it later.", P,
 f"C: Two-oh-one Created, synchronously. The commit is one row on one shard, at seventeen hundred a second: no reason to defer it. Once the author sees two-oh-one, the post is durable. That is {ps('S2')}.", P,
 "C: The post ID and its time. The ID is what deletes and timelines will refer to."])

# ── FR3 · follow ──
stage("3.1 · journey for FR3", "Follow: an edge in someone else's system", "j-follow", [
 "C: FR3: following.", P,
 "C: The reader follows u-forty-two.", P,
 "C: The feed service adds the edge in the social graph.", P,
 "C: And the next open includes u-forty-two's posts.", P,
 "C: The edge itself is the partner team's. We call it; we don't store it. What we must not do is copy history into the reader's timeline on every follow. The read path will cover it."],
 cap="Journey FR3: one edge in the social graph; the next open reflects it")

api_build("3.1 · API for FR3 and FR4", "Follow, block and delete: three idempotent calls", "follow-block-delete", [
  ("PUT /v1/follows/u-42      → 204", ("FR3",)),
  ("PUT /v1/blocks/u-9        → 204", ("FR4", "S1")),
  ("DELETE /v1/posts/1860371549\n                           → 204", ("FR4", "S1"))], [
 "C: These three are small, so one slide.", P,
 "C: PUT follows u-forty-two, answered two-oh-four. PUT, not POST, because following twice is the same as following once.", P,
 f"C: PUT blocks u-nine. FR4: a blocked author disappears from my feed within five seconds. That's {ps('S1')}.", P,
 f"C: And DELETE a post, by the ID that publishing returned. Also FR4, also {ps('S1')}."])

stage("3.1 · journey for FR4", "A delete is one row; the promise is about every reader", "j-remove", [
 "C: Walk the delete, because its promise is unusual.", P,
 "C: The author deletes post seventy-three eleven.", P,
 "C: The post service marks one row deleted.", P,
 "C: And answers.", P,
 "C: But the requirement isn't about that row. It's about every reader: within five seconds, no feed may return seventy-three eleven. Keep that in mind: whatever we precompute later, a delete must stay cheap."],
 cap="Journey FR4: one row marked deleted; the promise is that no reader sees it after 5 s")

S(plain("3.1 · every interface", "Five contracts, each tagged with what needs it", table(["Interface", "Serves", "The deciding field or choice"], [
  ["<code>GET /v1/feed</code>", "FR2", "a cursor, not an offset; synchronous within 200 ms"],
  ["<code>POST /v1/posts</code>", "FR1", "<code>Idempotency-Key</code>; <code>201</code> once durable"],
  ["<code>PUT /v1/follows/{id}</code>", "FR3", "idempotent; the edge lives in the social graph"],
  ["<code>PUT /v1/blocks/{id}</code> · <code>DELETE /v1/posts/{id}</code>", "FR4", "one write each; hidden everywhere within 5 s"],
  ["<code>Rank(viewer, candidate_ids[])</code> (gRPC)", "ranking", "IDs in, scores out; the deadline comes in chapter 2's budget"]], "bt xs mx")), [
 "C: All the interfaces on one slide.", P,
 "C: Read, with a cursor, synchronous.", P,
 "C: Publish, idempotent, two-oh-one once durable.", P,
 "C: Follow, idempotent, in the graph.", P,
 "C: Block and delete: one write each, with a five-second promise.", P,
 "C: And internally, Rank: candidate IDs in, scores out. Heavy features stay inside the ranking service."])

# ═════════ 3.2 · entities and names ═════════
subchapter("3.2", "Entities and names", ["N: Three point two: which things the journeys talk about, how they relate, and why each is called what it is."])

stage("3.2 · conceptual model", "Three roles, two relationships, and one skewed cardinality", "erd-concept", [
 "C: The journeys talk about three things. Identity only.", P,
 "C: A reader, identified by user ID.", P,
 "C: An author, also identified by user ID.", P,
 "C: A reader follows authors: many to many.", P,
 "C: A post, with its ID and text.", P,
 "C: An author writes many posts, and every post has one author.", P,
 "C: Read the note: reader and author are one user in two roles. And the many-to-many is wildly skewed: two hundred followees on average, up to a hundred and ten million followers. That skew, not any table, is what the whole design is about."],
 cap="Conceptual model (Chen): READER follows AUTHOR (N:M, skewed); AUTHOR writes POST")

S(plain("3.2 · naming and boundaries", "&ldquo;Feed&rdquo; is four things: only one of them is truth", table(["Name", "What it is", "Store", "Truth?"], [
  ["<b>post</b>", "the post itself: text, audience, status", "PostgreSQL row", "<b>yes</b>"],
  ["<b>author_index</b>", "an author's post IDs, newest first", "Cassandra partition", "derived, durable"],
  ["<b>timeline</b>", "one reader's candidate post IDs", "memory (challenge 1)", "derived, rebuildable"],
  ["<b>feed</b>", "the ranked, filtered, hydrated response", "never stored", "no"]], "bt sm") +
  line("Nothing in a store is called <code>feed</code>: a feed is computed on every open, from one truth and its copies.", "a")), [
 "C: A naming question before any table. Feed means four different things.", P,
 "C: The post: text, audience, status. The only truth. A PostgreSQL row.", P,
 "C: The author index: one author's post IDs, newest first. Derived from posts, but durable, in Cassandra, because readers ask for an author's recent posts by author.", P,
 "C: The timeline: one reader's candidate post IDs. Derived and rebuildable. It doesn't exist yet; it arrives in challenge one.", P,
 "C: And the feed: the ranked, filtered, hydrated response. Never stored.", P,
 "C: So nothing in a store is called feed. That one rule answers the delete question before it's asked: copies may be stale, because the truth is checked when the feed is computed."])

# ═════════ 3.3 · the physical model, column group by column group ═════════
subchapter("3.3", "The physical model", ["N: Three point three: the same physical model, built a few columns at a time. Each column appears with the reason it exists, and not before."])

stage("3.3 · physical · post", "post: each column group tied to a step of a journey", "erd-3a", [
 "C: The post table, from the FR1 journey.", P,
 "C: Its identity: the sixty-four-bit time-ordered post ID from the primer. Sharded by it.", P,
 "C: Who wrote it, and what: author ID, indexed, the text, and the media IDs.", P,
 "C: The client key, unique: the Idempotency-Key. A retried POST hits the unique key and returns the existing post.", P,
 "C: And when it was created."],
 cap="Physical model, step 1: post (identity, the FR1 fields, the idempotency key, the time)")

stage("3.3 · physical · author index and visibility", "author_index for FR2; audience and status for FR4", "erd-3b", [
 "C: Two additions, on the same picture.", P,
 "C: The author index, from the FR2 journey: partitioned by author ID, clustered by time descending, holding post IDs. One partition read returns an author's newest posts. It's how V1 pulls.", P,
 "C: And two columns on post, for FR4: the audience, and the status. A delete sets status deleted. That's the one write the delete journey promised."],
 cap="Physical model, step 2: the author index (Cassandra) and the post's audience and status")

S(dia("3.3 · the post's lifecycle", "What the status column can hold, from the FRs alone", "state-post",
      cap="A post's lifecycle as the requirements define it: published, restricted, deleted"), [
 "C: The status column's lifecycle, from the requirements alone.", P,
 "C: A post starts published.", "[+2]",
 "C: Narrowing the audience makes it restricted.", "[+2]",
 "C: And a delete, from either state, makes it deleted: hidden within five seconds.", "[+*]",
 "N: Notice what is not here: no outbox, no timeline, no tier, no cache, no session. Each of those answers a problem we haven't met yet. They arrive in the challenge that needs them."])
