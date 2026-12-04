from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 6   # challenges

# ───────────────────────── 4 · C4 evolution through interviewer challenges ─────────────────────────
chapter(4, "Design, driven by challenges", 3, "V1 is the C4 container view; every challenge changes it", [
 "C: The design. I start directly with the container view, version one: the simplest thing that works. Then the interviewer breaks it, six times, and each fix is a change to this one picture, or a zoom into one of its boxes."])

stage("C4 level 2 · containers", "The simplest shortener: two services, a cache, a store", "v1", [
 "C: Version one, in the order a click travels.", P,
 "C: People clicking short links.", P,
 "C: The redirect service, in Go: stateless, and nothing but the redirect.", P,
 "C: A shared cache, Redis, read cache-aside: estimate three.", P,
 "C: The link store, PostgreSQL, sharded by code: estimate four.", P,
 "C: Owners and trust and safety,", P,
 "C: who talk to a separate create service. Two services from day one, because their requirements differ by ten times: twenty milliseconds and four nines against two hundred and three. The redirect is correct already: the store's primary key decides every code."],
 vtag="V1", cap="V1: the C4 container view, a redirect service and a create service over one store")

stage("Flow · FR1 and FR2 on V1", "A create, then a click", "flow-v1", [
 "C: The happy path, numbered, once.", P,
 "C: One: an owner creates a link.", P,
 "C: Two: the create service inserts it; the primary key decides.", P,
 "C: Three: someone clicks it.", P,
 "C: Four: the redirect service looks the code up in the shared cache.", P,
 "C: Five: on a miss, it reads the store, fills the cache, and answers three-oh-two. In version one it also adds one to the day's count, in the same store. FR one, two and three, end to end."],
 cap="V1 happy path: create, insert, click, cache, store on a miss")

S(tech(**ST.tech("store")), ST.say("store"))
S(tech(**ST.tech("cache")), ST.say("cache"))

# ───────── Challenge 1 · the viral link (the crux) ─────────
challenge(1, T, "One link, 40,000 clicks a second", "A link goes viral: forty thousand clicks a second, all on one code. What happens, and what happens when the cache shard that holds it restarts?",
          ["N: Challenge one is the crux. A read-heavy system is easy until all the reads are for one key."], crux=True)

stage("Challenge 1 of 6 · the trace", "A viral link on V1", "seq-c1-viral", [
 "C: The trace, on version one.", P,
 "C: At two minutes past two, k-7-P-q-2-m-Z goes from three clicks a second to forty thousand.", P,
 "C: The forty redirect servers share the load fine: a thousand a second each.", P,
 "C: But every one of them asks the shared cache for the same key, and a key lives on one shard.", P,
 "C: Shard four's tail goes from under a millisecond to nine, and its other three thousand codes slow down with it.", P,
 "C: At five past, a routine deploy restarts shard four. For two hundred milliseconds, nobody answers.", P,
 "C: Every one of those clicks misses, and goes to the store: eight thousand identical queries for one row.", P,
 "C: The store queues them, and the redirect's tail goes to six hundred milliseconds. Estimate five, exactly."],
 q=True, red=True, cap="Challenge 1 trace: one key on one shard, then a restart sends 8,000 misses to one row")

stage("Challenge 1 of 6 · the break", "One key: one shard, then one row", "v1-break", [
 "C: Version one, with the problem marked.", "[+2]",
 f"C: The shared cache holds the hot key once, on one node, and the store is right behind it. Both are single points for one key, which breaks {ps('L2')}."],
 cap="V1 break: the hot key lives on one cache shard, and one store row behind it")

S(plain("Challenge 1 of 6 · the options", "Six answers to one hot key, before picking one", table(["Approach", "Where the copies are", "Hop per click", "Fails when"], [
  ["A · every click to the store", "one row", "~5 ms", "estimate 3: always"],
  ["B · read replicas of the store", "3 rows", "~5 ms", "the cache was the fast path, not the store"],
  ["C · more copies in the shared cache", "8 keys × 3 regions", "~1 ms", "runner-up R1: next"],
  ["D · the edge keeps it for an hour", "every edge city", "none", "runner-up R2: control is lost"],
  ["E · rate-limit the hot code", "—", "—", "the product is the redirect: we'd drop real users"],
  ("pick", ["<b>F · a copy in every redirect server</b>", "40 servers' memory", "none", "to be earned: after R1 and R2"])], "bt xs mx")), [
 "C: Six options. Fast on the ones that fail on one obvious axis, slow on the two an interviewer will argue for.", P,
 "C: A, every click to the store. Estimate three ruled it out before we started.", P,
 "C: B, read replicas of the store. More rows, but the store was never the fast path.", P,
 "C: C, more copies of the hot key in the shared cache: replicas, or the key written eight times. It's the answer most people give. Runner-up R1.", P,
 "C: D, put a CDN in front and let it keep the answer for an hour. Zero load on us. Runner-up R2.", P,
 "C: E, rate-limit the hot code. The clicks are real users; the product is the redirect. No.", P,
 "C: And F, a copy in every redirect server's own memory. I won't assert it. Let me earn it against R1 and R2 first."])

runner_up(1, ST.runner(1, "R1"), dict(
  view=[
 "C: Runner-up R1, drawn on the same board. Nothing new to draw in: version one's boxes, exactly where they were.",
 "[+*]",
 "C: Two of them change behaviour, so they're coloured. The shared cache now holds several copies of a hot key, and the redirect service picks one at random. Everything else is version one."],
  how=[
 "C: How it works, step by step.", P,
 "C: A detector counts reads per key. k-7-P-q-2-m-Z crosses five thousand a second.", P,
 "C: It writes eight copies, with suffixes one to eight, which hash to eight different shards.", P,
 "C: It tells the redirect servers that this key is hot.", P,
 "C: A server now reads a random copy: suffix five.", P,
 "C: Each shard sees five thousand a second instead of forty thousand.", P,
 "C: Replica reads multiply that by two or three more. The load is spread. On load, R1 works."],
  breaks=[
 "C: So where does it break?", P,
 "C: The detector needs a window to see a key is hot: ten seconds.", P,
 "C: For those ten seconds, four hundred thousand clicks still land on one shard. Viral traffic doesn't wait for a detector.", P,
 "C: Then it writes eight copies in each of three regions: twenty-four keys.", P,
 "C: And every click still crosses the network: one to two milliseconds, from a budget of twenty.", P,
 "C: At three o'clock the link turns out to be phishing. The takedown must now find and delete twenty-four keys in three regions.", P,
 "C: One delete fails, and that copy answers for its full hour.", P,
 "C: Estimate five: forty thousand a second, eight copies, still a hop each, and twenty-four things to take back. R1 spreads the load and keeps the hop, the lag and the copies.", "[+*]"],
  keeps=[
 "C: What does the pick keep from R1?", P,
 "C: The idea itself: spread a hot key by keeping the same answer in many places.", P,
 "C: What it adds: the places are the redirect servers' own memory. Forty copies with no network hop and no detector, because a server only keeps what it's asked for. And single flight, so a miss sends one query per server, not one per click."]))

runner_up(1, ST.runner(1, "R2"), dict(
  view=[
 "C: Runner-up R2, on the same board.", P,
 "C: Version one again.", P,
 "C: R2 draws in one box, in the free cell below the click path: an edge cache, a CDN, which the clicks now go through first.", P,
 "C: And colours it: it would keep every redirect for an hour."],
  how=[
 "C: How it works.", P,
 "C: Browsers in thirty cities ask for k-7-P-q-2-m-Z.", P,
 "C: The first request in each edge location misses and comes to us.", P,
 "C: We answer three-oh-two, with Cache-Control max-age thirty-six hundred.", P,
 "C: The edge answers from five milliseconds away.", P,
 "C: And the next thirty-nine thousand nine hundred and seventy clicks a second never reach us. On load, R2 is perfect."],
  breaks=[
 "C: So where does it break?", P,
 "C: At ten past two, every edge holds the redirect, for an hour.", P,
 "C: At three, trust and safety blocks it: phishing.", P,
 "C: It's blocked in our store and in our caches.", P,
 "C: At twenty past three, a victim clicks.", P,
 "C: The edge answers from its copy, which lives until ten past four. That's twelve times the five-minute takedown budget.", P,
 "C: And since ten past two, no click reached us at all, so FR3 has nothing to count. Estimate three's load is solved; two requirements are lost. R2 loses on control, not on load."],
  keeps=[
 "C: What does the pick keep from R2?", P,
 "C: The edge itself. It is the cheapest place to answer a viral link worldwide, and challenge two puts it in front.", P,
 "C: What it adds: a lifetime we can afford, sixty seconds, with a purge, and nothing kept in the browser. The in-process copies answer the rest."]))

mech_slide(1, 6, "Copies in memory, one miss per server", pid("L2"),
           "Each redirect server keeps what it was asked for in its own memory for 60 s (a not-found for 10 s). Concurrent misses for one code share one lookup.",
           "R1's hop and lag; the 8,000-query stampede; a scanner's 404s.",
           "~100 MB per server; up to 60 s of staleness, in the takedown budget.", [
 "C: Now the mechanism, earned.", P,
 f"C: It protects {ps('L2')}.", P,
 "C: Each redirect server keeps the answers it was asked for in its own memory, for sixty seconds, and ten seconds for a code that doesn't exist. When many requests miss the same code at once, they share one lookup: the first one leads, the others wait on its result. That's single flight, from the primer.", P,
 "C: It rules out R1's network hop and its detector lag, the eight-thousand-query stampede, and a scanner trying random codes, because a not-found is cached too.", P,
 "C: It costs about a hundred megabytes of memory per server, and up to sixty seconds of staleness. That number goes straight into challenge four's budget."], part="Mechanism")

stage("C4 level 3 · the redirect service", "Inside the redirect service: seven components", "comp-redirect", [
 "C: The fix lives inside the redirect service, so one level down, first: its components, whole.", P,
 "C: The HTTP handler parses the code and writes the three-oh-two. The edge, which arrives in challenge two, is drawn because it will call it.", P,
 "C: A resolver, which asks the in-process cache first.", P,
 "C: Then a cache client with a two-millisecond timeout, and a store client with twenty: a slow shard never holds a redirect longer than its budget.", P,
 "C: A click emitter, which challenge three needs.", P,
 "C: And an invalidation listener, which challenge four needs."],
 cap="C4 component view: the redirect service")

zoom("Challenge 1 of 6 · the fix", "The resolver and its memory", "hot-fix", strip(("fixb", "Mechanism", "The resolver reads its in-process cache; on a miss, the first request for a code looks it up and every concurrent request for that code waits on the same result."),
                  ("whyb", "Covers, and does not", "40,000/s as 1,000/s per server from memory, and a cold shard as ≤ 40 queries. Not a whole region restarting at once: the push.")) + rejl(*ST.rej(1)), [
 "C: The fix, in the redirect service.", P, "C: The resolver.", P, "C: And its in-process cache.", P,
 "C: One level down: the resolver reads its own memory first. On a miss, the first request for a code does the lookup, cache then store, and every concurrent request for that code waits on the same result.", P,
 "C: It covers forty thousand a second as a thousand per server, from memory, and a cold cache shard as at most forty queries to the store, one per server. It doesn't cover a whole region restarting at once. That's the push.", P,
 "C: Rejected, in one line: Redis replica reads alone. They spread the hot key over two or three nodes, not forty, and every click is still a hop."], cap="C4 component zoom: the resolver and the in-process cache")

stage("Mechanism 1 · as a sequence", "A thousand misses, one lookup", "seq-coalesce", [
 "C: Single flight, as a sequence.", P, "C: A thousand requests for k-7-P-q-2-m-Z arrive within twenty milliseconds.", P,
 "C: The in-process cache misses. The first request leads; nine hundred and ninety-nine wait on it.", P,
 "C: One GET to the shared cache.", P, "C: A miss: shard four is restarting.", P,
 "C: One SELECT to the store.", P, "C: The URL, active.", P,
 "C: A thousand three-oh-twos from one lookup, and the answer kept in memory for sixty seconds."],
 cap="Single flight: concurrent misses for one code share one lookup")

stage("Challenge 1 of 6 · the ERD delta", "A copy that lives in each server", "erd-c1", [
 "C: What this mechanism adds to the data model: a copy, not a table.", P,
 "C: The local entry, in each redirect server's memory: the code, the URL and the status, for sixty seconds, and a not-found for ten. It's derived, so losing it is a latency event, never data loss."],
 cap="ERD delta, challenge 1: local_entry in every redirect server")

S(tech(**ST.tech("local")), ST.say("local"))

push("A deploy restarts every redirect server in a region at once. And your takedown now waits a minute longer.")
S(plain("Challenge 1 of 6 · one level deeper", "Warm before traffic; count the minute", cards(
  ("grn", "Warm before ready", "A starting server loads the last hour's top 10,000 codes before it passes its readiness check."),
  ("amb", "Roll, never restart", "Deploys go one zone at a time; a region never has every memory cold at once."),
  ("red", "The minute is budgeted", "The 60 s lifetime is one line in challenge 4's takedown budget, and the listener drops a code early."), cols=3)), [
 "C: Two problems, two answers.", P,
 "C: A cold start: a new server loads the last hour's top ten thousand codes before it passes its readiness check, so it never takes traffic with an empty memory.", P,
 "C: And deploys roll one zone at a time, so a region never has all its memories cold together.", P,
 "C: The extra minute is real. It becomes one line in challenge four's takedown budget, and an invalidation listener will drop a code before its minute is up."])

say_slide([
 "<b>A viral link is a hot key</b>, not a load problem",
 "<b>A copy in every redirect server's memory</b>; misses coalesce: one query per server",
 "<b>The cost is a minute of staleness</b>, counted in the takedown budget"], [
 "[+]", "V: If asked, I'd say: a viral link is a hot key, not a load problem.",
 "[+]", "V: I answer it from memory on every redirect server, and coalesce misses, so one server sends one query, whatever the click rate. More copies in the shared cache still cost a hop each, and an hour at the edge costs us the takedown and the count.",
 "[+]", "V: The price is up to a minute of staleness, which I count in the takedown budget.",
 "[pause: 1.0]",
 "N: That fix moved answers closer to the user. The next question is how close they may go."])

# ───────── Challenge 2 · 301 or 302 ─────────
challenge(2, T, "301 or 302?", "Should the redirect be a 301 or a 302? A 301 would save you most of those servers.",
          ["N: Challenge two is a trade-off. It sounds like an HTTP detail. It's a product decision."])

stage("Challenge 2 of 6 · the trace", "What a 301 does, a week later", "seq-c2-301", [
 "C: The trace, with a three-oh-one.", P,
 "C: Monday, a user clicks k-7-P-q-2-m-Z.", P,
 "C: We answer three-oh-one: moved permanently.", P,
 "C: The browser keeps it, with no expiry.", P,
 "C: Tuesday, the user clicks again. The browser answers itself and never asks us.", P,
 "C: So that click is never counted.", P,
 "C: Tuesday at three, trust and safety blocks the link.", P,
 "C: Wednesday, the browser still goes straight to the phishing page.", P,
 f"C: Blocked here, answered there, for ever. That breaks {ps('S3')} and {ps('L3')} at once."],
 q=True, red=True, cap="Challenge 2 trace: a 301 is answered by the browser for ever: uncounted and unrecallable")

stage("Challenge 2 of 6 · the break", "An answer kept where we cannot reach", "v1-browser", [
 "C: Version one, with the problem marked.", P,
 "C: The browser. Whatever we let it keep, we can neither count nor take back."],
 cap="V1 break: a 301 lives in the browser, out of our reach")

S(plain("Challenge 2 of 6 · the layers", "Where an answer can live, and what each costs", table(["Layer", "Speed", "Cost to us", "Counted?", "Recallable?"], [
  ["<b>Browser</b> (301)", "0 ms", "nothing", "no", "<b>never</b>"],
  ["<b>Edge</b> (302, 60 s)", "~5 ms from the user", "per request, cheap", "from edge logs", "purge, or 60 s"],
  ["<b>Our servers</b> (302)", "~1 ms at the server", "servers", "every click", "at once"]], "bt sm") +
  line("301 against 302 is where on this line you let the answer live.", "a")), [
 "C: Three layers can answer, and each is a trade.", P,
 "C: The browser, with a three-oh-one: free and instant, never counted, and never recallable.", P,
 "C: The edge, with a three-oh-two it may keep for sixty seconds: five milliseconds from the user, cheap per request, counted from the edge's logs, and recallable by a purge or within a minute.", P,
 "C: Our servers: every click counted, and recallable at once, at the price of serving it.", P,
 "V: Three-oh-one against three-oh-two is where on this line you let the answer live."])

mech_slide(2, 6, "302 by default; the edge for 60 s, purgeable", pid("S3") + " and " + pid("L3"),
           "Every redirect is a 302 that browsers may not keep (private, max-age=0). The edge may keep it 60 s (a CDN-only lifetime) and tags it with a surrogate key, c/{code}, so one purge call finds every copy. A 301 is an owner's opt-in.",
           "R2's hour-long copy; a blocked link still answered; clicks we never see.",
           "Edge requests are billed; edge counts arrive from logs, minutes late; 60 s more in the takedown budget.", [
 "C: The mechanism.", P,
 f"C: It protects {ps('S3')} and {ps('L3')}.", P,
 "C: Every redirect is a three-oh-two that browsers may not keep. The edge may keep it for sixty seconds, through a lifetime only the CDN reads, and every copy carries a surrogate key, c slash the code, so one purge call finds them all. A three-oh-one exists only as an owner's opt-in, for a permanent link they never want counted.", P,
 "C: It rules out R2's hour-long copy, a blocked link still being answered, and clicks we never see.", P,
 "C: It costs edge requests, billed per request; counts from edge logs that arrive minutes late; and another sixty seconds in the takedown budget."], part="Mechanism")

stage("Challenge 2 of 6 · the C4 delta (V2)", "An edge cache in front, on a short leash", "v2", [
 "C: Version two. Everything from version one stays where it was. The people clicking no longer reach the redirect service directly.", P,
 "C: New: the edge cache, a CDN. It answers a viral link close to the user, and the create service can purge it."],
 vtag="V2", cap="V2: an edge cache added; V1's boxes do not move")

api_build("Challenge 2 of 6 · the API delta", "The redirect learns who may keep it", "GET /{code}", [
  ("GET /aZ3kQ9x  Host: sho.rt", (), "old"),
  ("HTTP/1.1 302 Found", (), "old"),
  ("Location: https://example.com/spring-sale", (), "old"),
  ("Cache-Control: private, max-age=0", ("browser", "S3")),
  ("CDN-Cache-Control: max-age=60", ("edge", "S3")),
  ("Surrogate-Key: c/aZ3kQ9x", ("edge", "FR4"))], [
 "C: The mechanism lives in three headers on the same response.", P,
 "C: Cache-Control, private, max-age zero: the browser may not keep it, so the next click comes back to us.", P,
 "C: A CDN-only lifetime of sixty seconds. Browsers ignore it; the edge obeys it.", P,
 "C: And a surrogate key, c slash the code: the tag one purge call uses to find every edge copy of this link."], label="HTTP", delta=True)

stage("Challenge 2 of 6 · the ERD delta", "A 301, only on request", "erd-c2", [
 "C: One column.", P,
 "C: Permanent, on the link: an owner who wants a three-oh-one asks for it, and the redirect reads it. Off by default."],
 cap="ERD delta, challenge 2: link.permanent, an owner's opt-in")

S(tech(**ST.tech("services")), ST.say("services"))

push("Finance says the edge bill for ten billion requests is the biggest line. And the clicks the edge answers never reach your counters.")
S(plain("Challenge 2 of 6 · one level deeper", "Pay for the edge only where it pays", cards(
  ("amb", "Only hot links at the edge", "The CDN caches a response only when we mark it: links over ~10 clicks/s. The long tail goes straight to us."),
  ("grn", "Edge clicks from edge logs", "Counted from the CDN's log stream, joined in the counting pipeline; minutes late, said aloud."),
  ("red", "Billed clicks: no edge", "If a click is money, it must hit our servers or a signed edge function."), cols=3)), [
 "C: Two pushes, three answers.", P,
 "C: The bill: we mark only hot links as cacheable at the edge, say over ten clicks a second. The long tail, which is most links, goes straight to us, so the edge only carries what it saves.", P,
 "C: The counts: clicks the edge answers are counted from the CDN's log stream, joined in the counting pipeline, minutes late, and the stats page says so.", P,
 "C: And if clicks ever become money, a billed click must reach our servers, or code we sign at the edge."])

say_slide([
 "<b>301 against 302 is a product decision</b>, not an optimisation",
 "<b>A 301 lives in the browser for ever</b>: uncounted, unrecallable",
 "<b>302 by default</b>; the edge keeps it 60 s and can be purged; 301 on request"], [
 "[+]", "V: If asked, I'd say: three-oh-one against three-oh-two is a product decision, not an optimisation.",
 "[+]", "V: A three-oh-one is answered by the browser for ever, so we lose the click and the ability to take a link down.",
 "[+]", "V: I default to three-oh-two, let the edge keep hot links for sixty seconds with a purge, and offer three-oh-one only to owners who want a permanent, uncounted link.",
 "[pause: 1.0]",
 "N: That fix kept clicks coming back to us. The next question is what we do with them."])

# ───────── Challenge 3 · counting ─────────
challenge(3, T, "Counting without slowing the redirect", "How do you count clicks per link, per day and per country, without touching the redirect's latency?",
          ["N: Challenge three is overload, hidden in a requirement that sounds like reporting."])

stage("Challenge 3 of 6 · the trace", "V1's count, on the viral link", "seq-c3-update", [
 "C: The trace: version one's count, on the viral link.", P,
 "C: Forty thousand clicks a second on k-7-P-q-2-m-Z.", P,
 "C: Each one adds one to the same daily count row.", P,
 "C: One row: each update waits for the previous commit, about a millisecond.", P,
 "C: So the row takes about a thousand a second, and thirty-nine thousand a second join the queue.", P,
 "C: Version one counted after the answer, but each worker still waits on its update before it takes the next request.", P,
 "C: Workers run out, and the redirect's tail goes from five milliseconds to nine hundred. Estimate six."],
 q=True, red=True, cap="Challenge 3 trace: an UPDATE per click queues on one row and drags the redirect with it")

stage("Challenge 3 of 6 · the break", "The redirect writes to the store on every click", "v2-count", [
 "C: Version two, with the problem marked.", P,
 f"C: The link store takes a write per click. The redirect waits on it, which breaks {ps('L2')}, and the hottest link is the worst row."],
 cap="V2 break: a write per click on the store the redirect reads from")

mech_slide(3, 6, "Count after the answer, off the path", pid("L2") + ", then " + pid("L3"),
           "The redirect answers, then appends the click to a local buffer that sums per code and country each second. A batch a second goes to a log keyed by code; a stream job counts per minute into a columnar store. If the buffer is full, it drops and counts the drop.",
           "A row lock on the hot path; one hot row per viral link; the store doing analytics.",
           "Counts minutes late, with asOf; a stated, measured loss on a crash.", [
 "C: The mechanism.", P,
 f"C: It protects {ps('L2')} first, and then {ps('L3')}.", P,
 "C: The redirect answers, then appends the click to a buffer in its own memory, which sums clicks per code and country every second. Once a second, a batch goes to a log, keyed by code. A stream job counts per minute into a columnar store. If the buffer is ever full, the click is dropped, and the drop is counted.", P,
 "C: It rules out a row lock on the hot path, a hot row for every viral link, and the link store doing analytics.", P,
 "C: It costs counts that are minutes late, which the API now says, and a small loss on a crash, which we state and measure."], part="Mechanism")

stage("Challenge 3 of 6 · the C4 delta (V3)", "A log and a counting store, beside the redirect", "v3", [
 "C: Version three. Everything stays where it was, and the redirect no longer writes to the store.", P,
 "C: New: the event log, Kafka. The redirect writes clicks to it, after the answer.", P,
 "C: And click stats: a Flink job counting per minute into ClickHouse. The create service reads counts from there for the owner."],
 vtag="V3", cap="V3: the event log and click stats added; V2's boxes do not move")

zoom("Challenge 3 of 6 · the fix", "The click emitter", "emit-fix", strip(("fixb", "Mechanism", "The handler writes the 302 first, then gives the emitter (code, country, second). The emitter sums per second and sends one batch a second, keyed by code; it never blocks the handler."),
                  ("whyb", "Covers, and does not", "Any click rate as ~40 small messages a second per server. Not a server lost with an unsent second: that loss is stated.")) + rejl(*ST.rej(3)), [
 "C: The fix, in the redirect service.", P, "C: The click emitter.", P,
 "C: One level down: the handler writes the three-oh-two first, then hands the emitter the code, the country and the second. The emitter sums per second and sends one batch a second, keyed by code. If it's full, it drops; it never blocks the handler.", P,
 "C: It covers any click rate: the viral link becomes about forty small messages a second per server, not forty thousand. It doesn't cover a server lost with a second it hasn't sent. That loss is stated.", P,
 "C: Rejected, in one line: Cassandra counters. They remove the row lock but count a retried increment twice."], cap="C4 component zoom: the click emitter")

stage("Mechanism 3 · as a sequence", "From a 302 to a number on the owner's page", "seq-clicks", [
 "C: The click path, as a sequence.", P, "C: The three-oh-two is already sent.", P,
 "C: The server appends the click to its buffer: this code, Germany, this second.", P,
 "C: The buffer sums per code and country.", P,
 "C: Once a second, one batch goes to the log, keyed by code.", P,
 "C: The Flink job consumes it, partitioned by code.", P,
 "C: One-minute windows, accepting data up to thirty seconds late.", P,
 "C: It writes the minute's counts to ClickHouse.", P,
 "C: The owner asks for stats by day,", P,
 "C: and gets rows, with as-of fourteen oh six."],
 cap="Counting off the path: buffer, log, per-minute windows, a columnar store")

stage("Challenge 3 of 6 · the ERD delta", "The click, as an event", "erd-c3", [
 "C: What this needs in the data model.", P,
 "C: A click event in the log: the code, the second, the country and how many clicks. Already summed per second at the source, so a viral link is a few messages, not forty thousand. Daily count is now rebuilt from these events, so a counting bug is fixed by replaying the log."],
 cap="ERD delta, challenge 3: click_event, in the log")

api_build("Challenge 3 of 6 · the API delta", "Stats say how fresh they are", "GET stats", [
  ("GET /v1/links/aZ3kQ9x/stats …", (), "old"),
  ("200 OK", (), "old"),
  ('{"asOf": "2026-11-30T14:06Z",', ("L3", "owner")),
  (' "rows": [...]}', (), "old")], [
 "C: One field on the stats response.", P,
 f"C: As-of: the minute the counts are complete to. A count that's minutes late must say so, or the owner reads a lag as a loss. That's {ps('L3')}, made visible."], label="HTTP", delta=True)

S(tech(**ST.tech("events")), ST.say("events"))
S(tech(**ST.tech("stats")), ST.say("stats"))

push("Product now bills per click. A lost click is lost money; a double-counted one is a refund.")
S(plain("Challenge 3 of 6 · one level deeper", "Billed clicks: exactly once, still after the answer", cards(
  ("blu", "An ID at the source", "The redirect mints an event ID per billed click; raw events, not per-second sums."),
  ("grn", "Durable, then at least once", "A disk buffer; acks=all and an idempotent producer; the buffer is trimmed only after the ack."),
  ("amb", "De-duplicate, then bill", "The job drops repeats by event ID (24 h of state) and filters bots before a click is billed."), cols=3)), [
 "C: Then the loss is no longer a stated choice. Three changes, and the redirect still never waits.", P,
 "C: An I-D at the source: the redirect mints an event I-D for every billed click, and sends raw events, not sums.", P,
 "C: Durable, then at least once: a disk buffer, acknowledgements from all replicas and an idempotent producer. The buffer is trimmed only after the acknowledgement.", P,
 "C: And de-duplicate, then bill: the counting job drops repeats by event I-D, keeping a day of state, and filters bots before anything is billed. The honest limit is a server's disk lost with an unflushed second, bounded and written into the billing terms."])

say_slide([
 "<b>The click is recorded after the answer</b>, never before it",
 "<b>A buffer, a log keyed by code, per-minute counts</b>; asOf on every answer",
 "<b>Lossy by choice today</b>; event IDs and de-duplication if billed"], [
 "[+]", "V: If asked, I'd say: the click is recorded after the answer, never before it.",
 "[+]", "V: Events go to a local buffer and a log keyed by code, and a stream job counts per minute. The stats say how fresh they are.",
 "[+]", "V: Today that's lossy by choice, and we measure the loss. If clicks are billed, I add event I-Ds, a durable buffer and de-duplication, and the redirect still doesn't wait.",
 "[pause: 1.0]",
 "N: Three challenges have added copies: in memory, at the edge, in a log. The next one asks for all of them back."])

# ───────── Challenge 4 · dead everywhere in five minutes ─────────
challenge(4, T, "Dead everywhere in five minutes", "Legal reports a phishing link at 15:00. It must stop working everywhere by 15:05. Show me.",
          ["N: Challenge four is correctness through every cache. Each earlier fix added a copy; now every copy is a liability."])

stage("Challenge 4 of 6 · the trace", "A takedown on V3, layer by layer", "seq-c4-copies", [
 "C: The trace, on version three, with only version one's takedown.", P,
 "C: At three o'clock, the status becomes blocked.", P,
 "C: The shared cache still holds the link, for up to an hour. Version one deleted it; but a redirect that read the store a moment before the block can write it back.", P,
 "C: Forty servers hold it in memory, up to sixty seconds each.", P,
 "C: Thirty edge cities hold it, up to sixty seconds each.", P,
 "C: And one browser got a three-oh-one last week.", P,
 "C: At twenty past three, a victim clicks.", P,
 "C: And lands on the phishing page, from a copy we forgot. The question is about the copies, not the row."],
 q=True, red=True, cap="Challenge 4 trace: the row is blocked; five layers of copies are not")

stage("Challenge 4 of 6 · the break", "Every layer that answers is a layer to reach", "v3-copies", [
 "C: Version three, with the problem marked.", "[+3]",
 f"C: The edge, the redirect servers' memories and the shared cache all answer without asking the store. A takedown that only writes the store breaks {ps('S3')}."],
 cap="V3 break: three layers of copies answer without the store")

mech_slide(4, 6, "Status, an event, a purge, and lifetimes that sum", pid("S3"),
           "A takedown writes blocked and its audit row in one transaction, then publishes an invalidation: every redirect server drops the code, one per region deletes the shared key, and the create service purges the edge by surrogate key. Every layer's lifetime is chosen so the sum fits 5 min.",
           "A forgotten copy; a lost message; a cache refilled by a read that raced the block.",
           "An event path and a purge to run; short lifetimes cost hit rate; a 301 is still out of reach.", [
 "C: The mechanism.", P,
 f"C: It protects {ps('S3')}.", P,
 "C: A takedown writes blocked and its audit row in one transaction, then publishes an invalidation on the event log. Every redirect server drops the code from memory; one consumer per region deletes the shared key; and the create service purges the edge by its surrogate key. And every layer's lifetime is chosen so that, even if the event is lost, the sum fits inside five minutes.", P,
 "C: It rules out a forgotten copy, a lost message, and a cache refilled by a read that raced the block.", P,
 "C: It costs an event path and a purge to run, hit rate lost to short lifetimes, and it still can't reach a three-oh-one."], part="Mechanism")

stage("Flow · a takedown on V3", "From the report to every layer", "flow-takedown", [
 "C: The takedown, numbered, on the same picture.", P,
 "C: One: trust and safety posts the takedown.", P,
 "C: Two: the create service writes blocked, and the takedown row.", P,
 "C: Three: it publishes an invalidation on the event log.", P,
 "C: Four: every redirect server reads it.", P,
 "C: Five: they drop the code, and one per region deletes the shared key.", P,
 "C: Six: the create service purges the edge. No new box: version three already had every piece."],
 cap="A takedown on V3: status, event, drop, delete, purge")

zoom("Challenge 4 of 6 · the fix", "The invalidation listener", "listen-fix", strip(("fixb", "Mechanism", "Each server reads invalidations in its own consumer group, from the latest offset, rewinding 5 minutes on start; it drops the code at once. One consumer per region deletes the shared key."),
                  ("whyb", "Covers, and does not", "A server that was restarting replays what it missed. Not a lost event: then the lifetimes end the copies.")) + rejl(*ST.rej(4)), [
 "C: The fix, in the redirect service.", P, "C: The invalidation listener.", P,
 "C: One level down: every server reads invalidations in its own consumer group, from the latest offset, and on start it rewinds five minutes, so a server that was restarting replays what it missed. It drops the code at once. One consumer per region deletes the shared key, and the shared key's write is conditional on the status, so a racing read can't put a blocked link back.", P,
 "C: It covers a restart and a slow consumer. It doesn't cover an event that's lost outright; then the lifetimes end every copy.", P,
 "C: Rejected, in one line: Redis Pub/Sub for the invalidation. It's at most once: a server disconnected for a second never learns."], cap="C4 component zoom: the invalidation listener")

stage("Mechanism 4 · as a sequence", "A takedown, at the protocol level", "seq-takedown", [
 "C: The takedown as a sequence.", P, "C: Trust and safety posts it.", P,
 "C: Blocked, and the takedown row, in one transaction.", P,
 "C: An invalidation on the event log.", P,
 "C: Every server drops it; one per region deletes the shared key.", P,
 "C: The edge is purged by surrogate key, with retries.", P,
 "C: The call returns two-oh-two, with a deadline: fifteen oh five.", P,
 "C: The next click reads blocked, and gets four-ten."],
 cap="A takedown: commit, invalidate, drop, delete, purge; answered with a deadline")

S(dia("Mechanism 4 · the budget", "Five minutes, with the event lost", "takedown-budget",
      chip=chips("initial target", "≤ 5 min"),
      cap="Takedown worst case with the invalidation lost: 132 s of 300"), [
 "C: The worst case, if the invalidation is lost entirely. Two seconds to commit and publish. Up to sixty seconds for an in-process copy to expire, and up to sixty for an edge copy. Ten more for purge retries. About two minutes, against five. The lifetimes aren't the mechanism; they're the backstop, and that's why each one is what it is."])

stage("Challenge 4 of 6 · the ERD delta", "A takedown is a record", "erd-c4", [
 "C: What this needs in the data model.", P,
 "C: A takedown table: the code, the reason, who did it and when. Written in the same transaction as the status, so an appeal and an audit always find it."],
 cap="ERD delta, challenge 4: takedown, the audit")

api_build("Challenge 4 of 6 · the API delta", "A takedown is accepted, with a deadline", "withdraw", [
  ("POST /v1/takedowns", (), "old"),
  ('{"code": "k7Pq2mZ", "reason": "phishing"}', (), "old"),
  ("202 Accepted", ("S3",)),
  ('{"deadline": "2026-12-02T15:05:00Z"}', ("S3", "FR4"))], [
 "C: The contract changes too.", P,
 "C: Two-oh-two, Accepted, instead of two hundred: the store is updated, but the copies take time to die, and the call shouldn't pretend otherwise.", P,
 f"C: With a deadline: the time by which no layer will answer. That's {ps('S3')}, written on the wire, and something legal can quote."], label="HTTP", delta=True)

S(tech(**ST.tech("invalidation")), ST.say("invalidation"))

push("The invalidation event is lost. And the link was created as a 301 last week.")
S(plain("Challenge 4 of 6 · one level deeper", "The backstop, and the copy nobody can reach", cards(
  ("grn", "Lifetimes are the backstop", "60 s in memory, 60 s at the edge: 132 s worst case with no event at all."),
  ("red", "A 301 cannot be recalled", "Say so. That is why 301 is opt-in, and only after the URL classifier has passed it."),
  ("amb", "Before, not only after", "Check every URL at create; rescan live links when the classifier's list changes."), cols=3)), [
 "C: Two pushes.", P,
 "C: A lost event: that's what the lifetimes are for. Sixty seconds in memory, sixty at the edge: two minutes and twelve seconds, worst case, with no event at all.", P,
 "C: A three-oh-one: it cannot be recalled, and I say so. That's why it's opt-in, and only issued after the URL classifier has passed the link.", P,
 "C: And the cheapest takedown is the one you never need: every URL is checked at create, and live links are rescanned whenever the classifier's list changes."])

say_slide([
 "<b>Every copy of the answer is a liability</b>",
 "<b>Status, an event, a purge</b>; a 202 with a deadline",
 "<b>Lifetimes that sum to under five minutes</b>, even with the event lost"], [
 "[+]", "V: If asked, I'd say: every copy of the answer is a liability.",
 "[+]", "V: A takedown writes the status, publishes an invalidation, and purges the edge, and the call returns a deadline.",
 "[+]", "V: Each layer's lifetime is chosen so that even with a lost message, the worst case is inside five minutes. A three-oh-one can't be recalled, which is one more reason it isn't the default.",
 "[pause: 1.0]",
 "N: So far, one region. The next question takes one away."])

# ───────── Challenge 5 · a region goes dark ─────────
challenge(5, T, "A region goes dark", "The Americas region goes down at 03:10, with the primaries of a third of your link-store shards in it. What still works?",
          ["N: Challenge five is failure recovery. It reaches back to chapter three's choice of how codes are made."])

stage("Challenge 5 of 6 · the trace", "Creates and clicks, with one region gone", "seq-c5-region", [
 "C: The trace.", P,
 "C: At ten past three, the Americas region is lost.", P,
 "C: An owner in Europe creates a link.", P,
 "C: The random code 4-t-R-8-w-Q-e hashes to shard seven.", P,
 "C: Shard seven's primary is in the Americas, so the insert has to go there.", P,
 "C: It times out. A third of all creates fail, and even yesterday every one paid a ninety-millisecond round trip.", P,
 "C: Meanwhile a browser in Europe clicks a link,", P,
 f"C: and gets its three-oh-two from the regional caches and replica. Redirects are fine; creates broke {ps('L1')}."],
 q=True, red=True, cap="Challenge 5 trace: a random code's shard may live in another region")

stage("Challenge 5 of 6 · the break", "A create depends on the code's home region", "v3-region", [
 "C: Version three, with the problem marked.", "[+2]",
 "C: The create service and the store. A random code can land on any shard, so a create depends on whichever region holds that shard's primary."],
 cap="V3 break: creates write to a primary that may be in another region")

S(plain("Challenge 5 of 6 · the options", "Four ways to create in every region", table(["Approach", "A create needs", "Codes walkable?", "Fails when"], [
  ["A · insert at the code's home shard", "a cross-region write", "no", "that region is down; 90 ms every time"],
  ["B · random, with a region character", "a local write", "no", "costs a character: 62⁶ per region, 7 % full"],
  ["C · one global consensus database", "a cross-region quorum", "no", "every create pays it: right for money"],
  ("pick", ["<b>D · counter ranges per region + a keyed shuffle</b>", "a lease per 1,000", "no, shuffled", "the allocator is down longer than a range lasts"])], "bt xs mx")), [
 "C: Four options.", P,
 "C: A, keep version one: insert at the code's home shard, wherever it is. A cross-region write on every create, and down when that region is.", P,
 "C: B, keep random codes, but spend the first character on the region. It works, and it's the honest equal. It costs a character: six random characters per region, seven percent full by year ten, so retries grow.", P,
 "C: C, one global consensus database. Every create pays a cross-region quorum. Right for money, wrong for a four-hundred-a-second link create.", P,
 "C: D, which I pick: each region hands out numbers from its own slice of a counter, a thousand at a time, and shuffles them with a key. No retries, the whole seven-character space, and a create never leaves its region."])

mech_slide(5, 6, "Counter ranges per region, then a keyed shuffle", pid("L1") + ", keeping " + pid("S1") + " and " + pid("S2"),
           "The ID space is split by its top bits, one slice per region. A create server leases 1,000 IDs from its region's allocator in one compare-and-set, and hands them out locally. Each ID is shuffled by a keyed permutation, then written in base 62.",
           "Cross-region creates; retries; a counter anyone can walk.",
           "An allocator per region; a secret key to keep; unused IDs lost when a server dies.", [
 "C: The mechanism.", P,
 f"C: It protects {ps('L1')}, and keeps {ps('S1')} and {ps('S2')}.", P,
 "C: The numeric I-D space is split by its top bits, one slice per region. A create server leases a thousand I-Ds from its region's allocator, in one compare-and-set, and hands them out from memory. Each I-D is then shuffled by a keyed permutation, and written in base sixty-two.", P,
 "C: It rules out cross-region creates, retries, and codes anyone can walk.", P,
 "C: It costs an allocator per region, a secret key to keep, and the unused I-Ds of a server that dies: a gap, never a collision. There are two hundred and ninety times more codes than links."], part="Mechanism")

stage("Challenge 5 of 6 · the C4 delta (V4)", "A range allocator per region", "v4", [
 "C: Version four. Nothing moves.", P,
 "C: New: a range allocator, etcd, three nodes per region. The create service asks it once per thousand links: at the peak, once every two and a half seconds."],
 vtag="V4", cap="V4: a range allocator added; V3's boxes do not move")

stage("Mechanism 5 · as a sequence", "Two servers race for the next block", "seq-lease", [
 "C: The lease, as a sequence.", P,
 "C: Server A asks: if the counter's revision is still seventeen, set next to forty-one thousand.", P,
 "C: The leader appends it to its log.", P,
 "C: A majority acknowledges.", P,
 "C: Committed: A owns forty thousand to forty thousand nine hundred and ninety-nine.", P,
 "C: Server B asked with the same revision a moment later.", P,
 "C: It fails, because the revision is now eighteen. B reads again and takes the next block. No lock, no clock: the revision decides.", P,
 "C: Each server hands its I-Ds out from memory, and leases the next block when half is used, so it always has runway."],
 cap="A range lease: a compare-and-set on a revision, committed by a majority")

S(tech(**ST.tech("alloc")), ST.say("alloc"))

stage("Mechanism 5 · the shuffle", "A counter is walkable; a keyed permutation is not", "feistel", [
 "C: But a counter, in base sixty-two, is still a counter: forty thousand seventeen and forty thousand eighteen would be neighbours, and anyone could walk them. So the I-D goes through a keyed permutation first.", P,
 "C: A four-round Feistel network over forty-two bits, with a secret round key; if a result lands above sixty-two to the seventh, it's run again until it doesn't, which is called cycle walking. Then base sixty-two.", P,
 "C: I-D forty thousand seventeen becomes a-Z-3-k-Q-9-x.", P,
 "C: The very next I-D becomes something unrelated.", P,
 "C: And the next.", P,
 f"C: It's a bijection: two different I-Ds can never give the same code, so {ps('S1')} still comes from the counter, and {ps('S2')} from the key."],
 cap="A keyed permutation: unique in, unique out, neighbours unrelated")

S(plain("Mechanism 5 · as pseudocode", "Four rounds, then base 62",
  pseudo("def code_for(id):                  # id < 62^7\n    x = id\n    while True:\n        l, r = x >> 21, x & MASK21\n        for k in round_keys:          # 4 rounds\n            l, r = r, l ^ (F(r, k) & MASK21)\n        x = (l << 21) | r\n        if x < 62 ** 7:              # cycle walk\n            return base62(x, 7)", hl=(4, 6, 8))), [
 "C: As pseudocode, the key lines marked.",
 "C: Line four: split forty-two bits into two halves of twenty-one. Line six: each round swaps the halves and mixes one with a keyed function of the other. That step can be undone with the key, which is why it never maps two inputs to one output. Line eight: forty-two bits is a little more than sixty-two to the seventh, so a result above it goes round again, and lands inside within a couple of tries.",
 "C: Rotating the key affects only new codes: old codes are stored, never recomputed."])

stage("C4 level 3 · the create service", "Inside the create service: six components", "comp-create", [
 "C: The fix lives inside the create service, so one level down, first: its components, whole.", P,
 "C: The API handler, with the idempotency key and the four-oh-nine, and a rate limiter per key.", P,
 "C: A code generator and a range holder, which leases from the allocator.", P,
 "C: A store writer: insert if absent.", P,
 "C: And the takedown handler from challenge four: status, event, purge."],
 cap="C4 component view: the create service")

zoom("Challenge 5 of 6 · the fix", "The generator and its range", "code-fix", strip(("fixb", "Mechanism", "The range holder keeps 500–1,500 IDs of runway and leases the next 1,000 at half-used; the generator shuffles each ID and encodes it. Aliases still go through the primary key."),
                  ("whyb", "Covers, and does not", "A region creating alone, with no retries. Not an allocator down for longer than the runway: 1.3–3.8 s at the regional peak, minutes on average.")) + rejl(*ST.rej(5)), [
 "C: The fix, in the create service.", P, "C: The code generator.", P, "C: And the range holder.", P,
 "C: One level down: the range holder keeps between five hundred and fifteen hundred I-Ds of runway, and leases the next thousand at half-used. The generator shuffles each I-D and encodes it. Aliases still go through the primary key, with a four-oh-nine, and each alias has a home region fixed by a hash of the alias.", P,
 "C: It covers a region creating on its own, with no retries. It doesn't cover an allocator that's down for longer than the runway: about two seconds at a region's peak, minutes on average. Then creates in that region pause, and redirects don't notice, which is the right way round.", P,
 "C: Rejected, in one line: one global consensus database. Every create would pay a cross-region quorum."], cap="C4 component zoom: the code generator and the range holder")

stage("Challenge 5 of 6 · the ERD delta", "The only state the allocator keeps", "erd-c5", [
 "C: What this needs in the data model.", P,
 "C: A range lease, in etcd, per region: the region's key, and the next free I-D. One row, touched once every few seconds."],
 cap="ERD delta, challenge 5: range_lease, in etcd")

push("A link created in Asia is clicked in Europe 200 milliseconds later, before it has replicated.")
stage("Challenge 5 of 6 · one level deeper", "A brand-new link, clicked in another region", "seq-c5-new", [
 "C: The case.", P,
 "C: Nine-H-c-2-L-x-P was created in Asia two hundred milliseconds ago. Europe's replica doesn't have it yet.", P,
 "C: A browser in Europe clicks it.", P,
 "C: A local miss. But the code isn't random any more: un-shuffled with the key, its top bits say Asia.", P,
 "C: So the redirect asks Asia once.", P,
 "C: The URL, active: cache it here.", P,
 "C: A three-oh-two, one round trip slower, and no false four-oh-four. Only a not-found for a code whose region bits point elsewhere pays that trip."],
 cap="A new code clicked before it replicates: one cross-region lookup, not a 404")

say_slide([
 "<b>Redirects never leave their region</b>: caches and replicas answer them",
 "<b>Each region creates from its own slice</b> of the ID space, a thousand at a time",
 "<b>A keyed shuffle</b> keeps codes unique and unwalkable"], [
 "[+]", "V: If asked, I'd say: redirects never leave their region. Caches and replicas answer them, even with a primary gone.",
 "[+]", "V: Creates are regional because each region owns a slice of the I-D space, leased a thousand at a time, so a create never waits on another region.",
 "[+]", "V: And a keyed shuffle keeps those counter values unique and impossible to walk. The one gap is a brand-new link clicked elsewhere before it replicates, and that costs one lookup, not an error.",
 "[pause: 1.0]",
 "N: Every box now has a fix. The last question is how you'd know one of them stopped working."])

# ───────── Challenge 6 · observability ─────────
challenge(6, T, "How would you know it's broken?", "Your dashboards are green. How do you know redirects are actually working, and that a takedown actually lands?",
          ["N: Challenge six is always the same question. The answer is never CPU."])

stage("Challenge 6 of 6 · the trace", "A quiet failure, all night", "seq-c6-ttl0", [
 "C: The trace.", P,
 "C: At ten to two, a configuration change has a typo: the shared cache's lifetime for links becomes zero.", P,
 "C: Every lookup misses from then on.", P,
 "C: At two, store reads go from forty a second to four thousand.", P,
 "C: The median is fine. The tail goes from six milliseconds to eighteen. No errors.", P,
 "C: CPU and error rate stay green all night.", P,
 "C: At nine, the daily peak arrives, the store saturates, and that's the first page. Seven hours of a broken cache, and the first signal was the outage."],
 q=True, red=True, cap="Challenge 6 trace: a cache that stopped caching, invisible to CPU and errors")

stage("Challenge 6 of 6 · the break", "We watched boxes, not the path", "v4-blind", [
 "C: Version four, with the problem marked.", "[+2]",
 "C: The redirect service and the shared cache were both healthy by every box-level metric. What broke was the path between them, and nothing measured the path."],
 cap="V4 break: healthy boxes, a broken path")

mech_slide(6, 6, "SLIs on the user's path, and symptom pairs", pid("L2") + " and " + pid("S3"),
           "A prober in every region creates a link, follows it through the edge, and once an hour blocks one and asks every layer until each says 410. Its numbers are the SLIs. Alerts fire on pairs of metrics that name a cause.",
           "Green dashboards over a broken path; a takedown nobody has timed.",
           "A prober to run; test links to keep out of the counts.", [
 "C: The mechanism.", P,
 f"C: It protects {ps('L2')} and {ps('S3')}, by measuring them.", P,
 "C: A prober in every region does what users do: it creates a link, follows it through the edge, and once an hour blocks a test link and asks every layer until each one says four-ten. Those times are the service level indicators. And alerts fire on pairs of metrics that name a cause, not on one number.", P,
 "C: It rules out green dashboards over a broken path, and a takedown nobody has ever timed.", P,
 "C: It costs a prober to run, and test links kept out of the counts."], part="Mechanism")

stage("Challenge 6 of 6 · the C4 delta (V5)", "A prober that uses the product", "v5", [
 "C: Version five, the final design. Nothing moves.", P,
 "C: New: the prober, in every region. It creates and blocks test links through the create service, and follows them through the edge, like a user."],
 vtag="V5", cap="V5: the prober added; V4's boxes do not move")

stage("Mechanism 6 · as a sequence", "Create, follow, block, time it", "seq-probe", [
 "C: The prober, as a sequence.", P,
 "C: Every minute, it creates a test link.", P,
 "C: Two-oh-one.", P,
 "C: It follows the link, through the edge.", P,
 "C: Three-oh-two in six milliseconds, and the create-to-first-redirect time: four tenths of a second.", P,
 "C: Every hour, it blocks a test link,", P,
 "C: and asks every layer until each says four-ten: seventy-four seconds this hour. Takedown latency, measured, against a budget of three hundred."],
 cap="The prober: create-to-redirect time every minute, takedown latency every hour")

S(plain("Challenge 6 of 6 · symptom pairs", "Two metrics, one cause", table(["This moves", "with this", "means"], [
  ["store reads ↑", "cache hit rate ↓", "a cold or broken cache, not more traffic"],
  ["404 rate ↑", "creates flat", "someone is scanning codes"],
  ["redirect p99 ↑", "hit rate flat", "something synchronous crept onto the path"],
  ["dropped clicks ↑", "emitter buffer full", "the log or the counting job is slow"]], "bt sm") +
  line("One metric says something changed; a pair says what.", "a")), [
 "C: And the alerts, as pairs.", P,
 "C: Store reads up, with the cache hit rate down: a cold or broken cache, not more traffic. That's tonight's failure, caught at two, not nine.", P,
 "C: Four-oh-fours up, with creates flat: someone is scanning codes.", P,
 "C: The redirect's tail up, with the hit rate flat: something synchronous has crept onto the path.", P,
 "C: Dropped clicks up, with the emitter's buffer full: the log or the counting job is slow.", P,
 "V: One metric says something changed; a pair says what."])

push("The probes pass. But one country's DNS sends its users to the wrong region.")
S(plain("Challenge 6 of 6 · one level deeper", "Probes see our path; users see theirs", cards(
  ("blu", "Real users, per country", "Edge logs give p99 and error rate per country and network, minute by minute."),
  ("amb", "Alert on divergence", "Probes green and one country red: routing or DNS, not our servers."),
  ("grn", "Burn rate, not thresholds", "Page when the error budget burns fast; ticket when it burns slowly."), cols=3)) + rejl(*ST.rej(6)), [
 "C: Then probes aren't enough, because they only see the path we gave them.", P,
 "C: Real-user numbers: the edge's logs give the tail and the error rate per country and network, minute by minute.", P,
 "C: An alert when the two diverge: probes green and one country red means routing or DNS, not our servers.", P,
 "C: And pages on how fast the error budget burns, not on fixed thresholds.", P,
 "C: Rejected, in one line: an outside uptime checker alone. One vantage point that sees only the edge, never create-to-redirect, and never a takedown."])

say_slide([
 "<b>Measure the path, not the boxes</b>: create, follow, block, from every region",
 "<b>Takedown latency is an SLI</b>, timed every hour",
 "<b>Pairs of metrics name a cause</b>; real users per country catch what probes can't"], [
 "[+]", "V: If asked, I'd say: I measure the path, not the boxes: probes that create a link and follow it, in every region.",
 "[+]", "V: A test takedown every hour, timed until every layer answers four-ten.",
 "[+]", "V: Then pairs of metrics give me causes, hit rate down with store reads up means a cold cache, and real-user numbers per country catch what the probes can't see.",
 "[pause: 1.0]",
 "N: That completes the design. One more question before the recap: when is all of this too much?"])
