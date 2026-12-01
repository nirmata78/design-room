from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope ─────────────────────────
chapter(2, "Estimates", 1, "Each number from the scale line, and the constraint it forces", [
 "C: Numbers next. Each starts from the scale line and ends in a constraint: what it rules out, and what it forces. All illustrative, prices included."])

S(plain("Estimates · the upload path", "Few writes, many bytes, long connections", table(["Number", "From", "Arithmetic", "Forces"], [
  ["Uploads", "monthly volume", "100 M ÷ 86,400 s ≈ <b>1,200/s</b>; × 3 = 3,500/s; New Year's Eve 11,600/s", "the row writes are small; bytes and CPU are the work"],
  ["Upload bytes", "the peak", "3,500/s × 3 MB ≈ <b>10 GB/s</b>, about 83 Gbps", "no server of ours in the byte path"],
  ["Open uploads", "the peak", "3,500/s × ~12 s on a mobile link ≈ <b>42,000</b> at once", "direct, resumable upload to the object store"],
  ["Metadata", "monthly volume", "100 M rows × 1 KB = 100 GB a day → <b>36 TB</b> a year", "shard by owner; the ID carries the shard"]])), [
 "C: The upload path first.", P,
 "C: A hundred million uploads a day is about twelve hundred a second; three and a half thousand at the peak, over eleven thousand on New Year's Eve. As row writes, small. The work is bytes and CPU.", P,
 "C: Times three megabytes: ten gigabytes a second at the peak. That rules out any server of ours in the byte path.", P,
 "C: And a phone takes about twelve seconds to send three megabytes, so forty-two thousand uploads are open at once. Proxied, that's forty-two thousand slow connections in our API tier. So the phone uploads straight to the object store, and it must be able to resume.", P,
 "C: The facts: a kilobyte a photo is thirty-six terabytes a year, forever. Past one machine within two years, so sharded, with an ID that names its shard."])

S(plain("Estimates · the read path", "A thousand views a photo decide what we serve", table(["Number", "From", "Arithmetic", "Forces"], [
  ["Views", "monthly volume", "100 M × 1,000 = 100 B a day ≈ <b>1.2 M/s</b>; × 3 = 3.5 M/s", "an edge cache; no row read per view"],
  ["Egress, originals", "views", "100 B × 3 MB = <b>300 PB a day</b>; at $0.005/GB ≈ $45 M a month", "never serve the original"],
  ["Egress, sizes", "views", "100 B × ~100 KB = <b>10 PB a day</b>: 0.9 Tbps, 2.8 Tbps peak; ≈ $1.5 M a month", "sizes per screen; a 95 % hit ratio"]])), [
 "C: The read path.", P,
 "C: A thousand views a photo is a hundred billion views a day: over a million a second. Only an edge cache serves that, with no database read per view.", P,
 "C: Serving originals: three hundred petabytes a day. At half a cent a gigabyte, an illustrative bulk price, about forty-five million dollars a month.", P,
 "C: Serving sizes that fit the screen, about a hundred kilobytes on average: ten petabytes a day, about one and a half million dollars a month. Thirty times less. That decides that we make sizes, and that the CDN must hit ninety-five percent of the time."])

S(plain("Estimates · storage, compute and money", "The bill grows every month, forever", table(["Number", "From", "Arithmetic", "Forces"], [
  ["Bytes kept", "volume, retention", "300 TB originals + 48 TB of sizes ≈ <b>350 TB a day</b> → 128 PB a year", "storage that grows forever"],
  ["Storage money", "bytes kept", "128 PB × $20/TB-month ≈ <b>$2.6 M a month</b> after year 1; $12.8 M by year 5", "originals to a colder class"],
  ["Resize CPU", "the peak", "3,500/s × (0.6 WebP + 2.0 AVIF) CPU-s ≈ <b>9,000 cores</b>; 77 % is AVIF", "AVIF in a lane that may lag"]])), [
 "C: Storage, compute, and money.", P,
 "C: Three hundred terabytes of originals a day, plus forty-eight of sizes: a hundred and twenty-eight petabytes a year, never deleted.", P,
 "C: At twenty dollars a terabyte-month, two and a half million dollars a month after year one, twelve point eight million by year five. This number should change my mind about something, and it will: originals that almost nobody reads can't stay in the most expensive class.", P,
 "C: Compute: four WebP sizes take about point six CPU-seconds; AVIF copies of the two big ones, two more. Nine thousand cores at the peak, seventy-seven percent of it AVIF. So AVIF goes in a lane that may fall behind."])

S(dia("Estimates · the visibility budget", "Five seconds, from finalize to a follower's screen", "budget", chip=chips("initial target", "worst case"),
      cap="The visibility budget, worst case, against the 5 s target"), [
 "C: The visibility budget, worst case. Seven tenths of a second to finalize and get the event out. Half a second waiting in the queue. A second to read the original and make four sizes. Seven tenths to write them and mark the photo ready. And a third of a second for the first CDN fill. Three point three seconds of five.",
 "C: The spare is for a busy queue. And it forces one thing: the sizes that publishing needs must never wait behind the AVIF work."])
