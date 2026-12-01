from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope ─────────────────────────
chapter(2, "Estimates", 1, "Each number from the scale line, and the constraint it forces", [
 "C: Back-of-the-envelope numbers next. Every number starts from the scale line in chapter one and ends in an architectural constraint: what it rules out, and what it forces."])

S(plain("Estimates · reads against writes", "Ninety thousand opens a second rule out pure pull", table(["Number", "From", "Arithmetic", "Forces"], [
  ["Feed opens", "75 B/month, 3 × peak", "2.5 B/day ÷ 86,400 s ≈ <b>29,000/s</b>; × 3 = <b>90,000/s</b> peak", "serve from memory; no relational join on open"],
  ["Pure pull reads", "90,000/s × 200 followees", "90,000 × 200 = <b>18 M author-index reads/s</b>", "rules out pure pull at 500 M DAU; precompute"],
  ["Post writes", "1.5 B/month (50 M/day)", "50 M ÷ 86,400 s ≈ <b>580/s</b> avg; × 3 = <b>1,700/s</b> peak", "source writes are small; 64 SQL shards take it easily"],
  ["Push fan-out", "580/s × 200 followers", "580 × 200 ≈ <b>120,000 inserts/s</b>; active-only (50 %) → <b>60,000/s</b>", "affordable in Redis; skip followers inactive > 30 d"]])), [
 "C: Reads against writes first.", P,
 "C: Two and a half billion opens a day hits ninety thousand a second at peak—ruling out SQL joins on open.", P,
 "C: Pulling two hundred followees on ninety thousand opens a second is eighteen million author-index reads a second—ruling out pure pull at scale.", P,
 "C: Fifty million posts a day is five hundred and eighty a second on average, seventeen hundred at peak—tiny at the source.", P,
 "C: Five hundred and eighty posts times two hundred followers is a hundred and twenty thousand inserts a second, and skipping inactive users halves that to sixty thousand."])

S(plain("Estimates · the celebrity tail and the threshold", "One post takes fifteen minutes of the fleet", table(["Number", "From", "Arithmetic", "Forces"], [
  ["One celebrity post", "110 M followers", "1.1 × 10⁸ ÷ 120,000 inserts/s ≈ <b>900 s (15 min)</b>", "kills pure push; pull celebrities at read time"],
  ["Threshold, write side", "5 s freshness target", "10,000 followers ≈ 0.08 s of fleet; 1 M followers ≈ <b>8 s</b>", "above ~100 k followers, one post alone misses 5 s"],
  ["Threshold, read side", "200 ms read budget", "20 pulled celebrities × 0.5 ms Redis read = <b>10 ms</b>", "average reader pulls ≤ 20 stars; line sits at 10 k–100 k"]])), [
 "C: Now the number that breaks pure push.", P,
 "C: One celebrity post to a hundred and ten million followers takes nine hundred seconds—fifteen minutes of the entire fleet. Pure push dies right there.", P,
 "C: On the write side, ten thousand followers takes under a tenth of a second, while a million takes eight seconds—already missing our five-second target.", P,
 "C: On the read side, twenty pulled celebrities at half a millisecond each cost ten milliseconds, putting the line around ten thousand to a hundred thousand followers."])

S(plain("Estimates · memory, hydration and shard loss", "IDs take 4 TB; post bodies would take 250 TB", table(["Number", "From", "Arithmetic", "Forces"], [
  ["Timeline RAM (IDs)", "500 M DAU × 500 entries", "500 M × 500 × 16 B = <b>4 TB</b>; × 3 replicas = <b>12 TB</b>", "fits a Redis cluster — only because rows are 16-byte IDs"],
  ["Bodies in timelines", "500 M × 500 × 1 KB", "2.5 × 10¹¹ × 1 KB = <b>250 TB</b> (750 TB replicated)", "60 × larger, and breaks delete: never store bodies in timelines"],
  ["Hydration reads", "90,000 opens/s × 50 posts", "90,000 × 50 = <b>4.5 M post reads/s</b>; 48 h hot set ≈ 100 GB", "rules out hydrating from PostgreSQL; isolated Memcached pool"],
  ["Shard-loss rebuild", "5 M users/shard (100 shards)", "20 % open in 10 min → 1,700/s × 200 = <b>340,000 reads/s</b>", "requires singleflight coalescing, a rebuild rate limit, and fallback"]])), [
 "C: Memory, hydration, and failure recovery.", P,
 "C: Five hundred million active users times five hundred sixteen-byte IDs is four terabytes, or twelve terabytes replicated.", P,
 "C: Storing one-kilobyte post bodies instead would take two hundred and fifty terabytes—sixty times more—and break deletes.", P,
 "C: Hydrating fifty posts on ninety thousand opens a second is four and a half million reads a second, forcing an isolated hundred-gigabyte Memcached pool.", P,
 "C: And losing one of a hundred shards triggers three hundred and forty thousand Cassandra reads a second unless rebuilds are coalesced and rate-limited."])

S(dia("Estimates · the 200 ms read budget", "Ranking gets a hard 80 ms deadline inside the 200 ms", "budget",
      chip=chips("initial target p99 200 ms", "140 ms used, 60 ms spare"),
      cap="The 200 ms read budget: 140 ms across five stages, 60 ms spare for tail jitter"), [
 "C: The two-hundred-millisecond read budget, as one bar. Ten milliseconds to read the viewer's timeline and followed celebrity lists from Redis. Ten milliseconds to read the block set and filter visibility. Eighty milliseconds as a hard deadline for the ranking service. Twenty milliseconds for a fifty-key multi-get from the post cache. And twenty milliseconds for serialization and network. One hundred and forty milliseconds used, sixty spare for garbage collection or a slow shard.",
 "C: The constraint it forces: ranking is half the active budget and belongs to another team, so it gets an eighty-millisecond timeout and an immediate local fallback."])
