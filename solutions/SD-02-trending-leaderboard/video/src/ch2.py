from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope ─────────────────────────
chapter(2, "Estimates", 1, "Every number from the scale line, and the design decision it forces", [
 "C: Chapter two: back-of-the-envelope estimates. Every number starts from our scale line in chapter one and ends with the exact architectural constraint it forces."])

S(plain("Estimates · write stream and log", "One hundred thousand view-starts a second at Sunday peak", table(["Number", "From", "Arithmetic", "Forces"], [
  ["Write rate", "100 B views/mo", "10¹¹ ÷ 2.6 × 10⁶ s ≈ <b>38.5 k/s</b>; peak <b>100 k/s</b>", "durable partitioned log; no DB write per view"],
  ["Bandwidth", "peak writes", "100 k/s × 160 B = <b>16 MB/s</b>; × 3 = <b>48 MB/s</b>", "32 Kafka partitions across 6 brokers"],
  ["Log (3 days)", "average writes", "6.2 MB/s × 259,200 s × 3 ≈ <b>4.8 TB</b>", "3 days on brokers; 10-min replay reads 10 GB in 2 s"],
  ["Hot finale", "peak skew", "<b>20,000 starts/s</b> on one title (20 % of peak)", "key log by event ID + 1-s local combine before shuffle"]])), [
 "C: First, the write stream, from one hundred billion view-starts a month.", P,
 "C: Divided by two point six million seconds, that is thirty-eight thousand five hundred events a second on average, and one hundred thousand a second at Sunday peak. That rules out per-event database updates and forces a partitioned stream.", P,
 "C: At one hundred and sixty bytes per beacon, peak ingress is sixteen megabytes a second, forty-eight replicated: thirty-two Kafka partitions on six brokers.", P,
 "C: Three days of log takes four point eight terabytes, and replaying a ten-minute window reads just ten gigabytes in two seconds.", P,
 "C: One finale takes twenty thousand starts a second — twenty percent of national traffic. Keying the raw log by title ID would overload one partition, so we key by event ID and run a one-second local combiner first."])

S(plain("Estimates · read/write asymmetry", "Why the read path must never touch the counters", table(["Number", "From", "Arithmetic", "Forces"], [
  ["Read rate", "1 T reads/mo", "10¹² ÷ 2.6 × 10⁶ s ≈ <b>385 k/s</b>; peak <b>1,000,000/s</b>", "edge CDN + in-RAM API cache; never sort on read"],
  ["Blob writes", "201 lists, 2-s tick", "(200 regions + 1 national) ÷ 2 s ≈ <b>100 writes/s</b>", "<b>10,000 : 1</b> reads to blob writes (25,000 : 1 at 5 s)"],
  ["Total payload", "201 regional lists", "201 lists × 25 items × 80 B = <b>400 KB</b> total", "every API pod holds all 201 regional blobs in local RAM"]])), [
 "C: Second, the read-to-write asymmetry, from one trillion reads a month.", P,
 "C: That averages three hundred and eighty-five thousand reads a second and peaks at one million a second — ruling out live queries against counters.", P,
 "C: Meanwhile, two hundred regions plus one national list emitted every two seconds is only one hundred blob writes a second: a ten-thousand-to-one read-to-write ratio.", P,
 "C: And all two hundred and one Top-twenty-five blobs at two kilobytes each total just four hundred kilobytes — small enough to sit inside the process RAM of every API pod."])

S(plain("Estimates · window state &amp; the cardinality cliff", "From 100,000 studio shows to 50 million user-generated clips", table(["State model", "From", "Arithmetic", "Forces"], [
  ["10-s buckets", "10-min window", "60 slots × 4 B + 60 B key ≈ <b>300 B / title</b>", "O(1) circular ring expiry; no raw events in RAM"],
  ["Exact · 100k", "studio catalog", "100 k × 300 B = <b>30 MB</b>; × 200 reg = <b>6 GB</b>", "exact per-title rings fit in Flink RAM for 100k shows"],
  ["Exact · 50M", "UGC expansion", "50 M × 300 B = <b>15 GB</b>; × 200 reg = <b>3 TB</b>", "rules out exact maps at 50M keys; 3 TB OOMs tasks"],
  ["Sketch · 50M", "4 × 32,768 CMS", "512 KB × 60 = <b>30 MB/reg</b>; × 200 = <b>6 GB</b>", "windowed Count-Min Sketch + top-1,000 exact heap"]])), [
 "C: Third, window memory.", P,
 "C: Slicing ten minutes into sixty ten-second uint32 buckets plus key overhead takes three hundred bytes per active title.", P,
 "C: For one hundred thousand studio titles, that is thirty megabytes per list, or six gigabytes across two hundred regions — fitting easily in exact hash tables.", P,
 "C: At fifty million user-generated clips across two hundred regions, exact ring buffers jump to three terabytes and ten billion slots to expire every ten seconds. Exact maps are ruled out.", P,
 "C: A Count-Min Sketch of depth four and width thirty-two thousand seven hundred and sixty-eight takes five hundred and twelve kilobytes per ten-second slot — thirty megabytes per region for sixty slots, and six gigabytes across all two hundred regions, regardless of catalog size."])

S(dia("Estimates · the 5-second freshness budget", "Four seconds used at p99, one second of spare", "budget",
      chip=chips("initial target p99 ≤ 5 s", "all stages asynchronous"),
      cap="End-to-end staleness budget from player beacon to the viewer's screen"), [
 "C: Finally, the five-second freshness budget at p99: half a second for player beacon dispatch, two hundred milliseconds through the collector and Kafka, two seconds for the one-second combiner and two-second sliding emit, three hundred milliseconds to write Redis, and one second for the API pod poller and Edge CDN.",
 "C: That uses four seconds of the five-second budget with zero synchronous cross-service calls on the read path."])
