# SD-96 URL shortener: reference solution (Staff L6/L7)

<!-- Video script for the reference-solution kit's build_video.py. [slide: v-NNN] = frames/v-NNN.png; [reveal: v-NNN] = the next
     reveal step of the same slide. Generated from src/*.py: edit the sources, not this file. -->
<!-- voices: N=af_heart@0.92 I=bf_emma@0.95 C=am_michael@0.9 V=am_michael@0.84 -->
<!-- names: C=Candidate V=Candidate N=Coach I=Interviewer -->
<!-- say: API=A-P-I HTTPS=H-T-T-P-S HTTP=H-T-T-P SQL=S-Q-L ID=I-D URL=U-R-L URLs=U-R-Ls CDN=C-D-N DNS=D-N-S PK=P-K LRU=L-R-U QR=Q-R PostgreSQL=Postgres-Q-L etcd=et-see-dee ClickHouse=Click-House Feistel=Fy-stel ristretto=ris-tretto p99=P-ninety-nine 302=three-oh-two 301=three-oh-one V1=version_one  -->


## 1 Prompt, questions and context

[slide: v-001]
[pause: 0.7]
N: S-D ninety-six. Design a URL shortener, at Staff level.
[pause: 1.6]

[pause: 1.4]
[slide: v-002]
[pause: 1.2]
C: Everyone has drawn this one: a hash, a table, a cache. It's still asked at every level, because the grade is on the three places where it is not simple.
[pause: 1.8]

[slide: v-003]
[pause: 0.6]
C: Before we start, what this video assumes.
[reveal: v-004]
[pause: 0.45]
C: You should know C4 diagrams, SQL primary keys and transactions, a cache-aside read, the basics of Kafka, what a CDN does, and back-of-the-envelope arithmetic. Those aren't explained here.
[reveal: v-005]
[pause: 0.45]
C: Two things are explained, because the numbers and the first design lean on them: how short codes are built from sixty-two characters, and how full that space gets; and what an HTTP redirect says on the wire, and who is allowed to keep it. Three slides at the end of this chapter. The theory chapter on short codes and redirects goes deeper.
[pause: 0.8]

[slide: v-006]
[pause: 0.6]
I: Design a URL shortener. A long URL goes in, a short link comes out, and anyone who opens the short link is redirected.
[pause: 1.5]

[slide: v-007]
[pause: 1.3]
C: Here is the hook, in one picture. Three places where this is not simple.
C: Codes: two servers must never hand out the same code, and nobody should be able to walk the codes in order. The redirect: one memory read, even when one link takes forty thousand clicks a second. And beside it: counts and takedowns, which must never slow the redirect, and yet a phishing link must die everywhere in five minutes.
C: Caches make the redirect fast. Every cached copy is one more a takedown has to reach. The round is that tension.
[pause: 1.1]

[slide: v-008]
[pause: 1.0]
N: What this question grades.
[reveal: v-009]
[pause: 0.45]
N: Requirements: does the candidate ask for the read to write ratio, the lifetime, aliases, analytics and the takedown time before drawing?
[reveal: v-010]
[pause: 0.45]
N: Codes: is the length computed, does the store decide uniqueness, and can anyone walk the codes in order?
[reveal: v-011]
[pause: 0.45]
N: The hot path: what happens when one link goes viral. Adding a cache is not an answer.
[reveal: v-012]
[pause: 0.45]
N: Trade-offs: three-oh-one or three-oh-two, argued as a product decision.
[reveal: v-013]
[pause: 0.45]
N: Operations: a takedown that reaches every copy, and probes that measure what users get.
[reveal: v-014]
[pause: 0.45]
C: And the rule I keep all round: the redirect is the product, and everything else stays out of its way.
[pause: 1.0]

[slide: v-015]
[pause: 0.6]
C: The interviewer gives me the scale, and I write it down first.
[reveal: v-016]
[pause: 0.45]
C: A hundred million new links a month. The bulk API can push creates to four hundred a second at peak.
[reveal: v-017]
[pause: 0.45]
C: Ten billion redirects a month, from three regions.
[reveal: v-018]
[pause: 0.45]
C: Links are kept for ever, so I plan for ten years: twelve billion links.
[reveal: v-019]
[pause: 0.45]
C: And the peak that matters: one link goes viral, and forty thousand clicks a second arrive for one code.
[reveal: v-020]
[pause: 0.45]
C: So I size the redirect for one key, not for the average.
[pause: 0.8]

[slide: v-021]
[pause: 0.6]
C: How many new links, and how many clicks?
[reveal: v-022]
[pause: 0.45]
I: A hundred million new links a month. Ten billion redirects.
C: A hundred reads for every write. This is a read path with a write path attached.
[pause: 0.6]

[slide: v-023]
[pause: 0.6]
C: How long does a link live?
[reveal: v-024]
[pause: 0.45]
I: For ever, by default. The creator can set an expiry date.
C: Then nothing is ever freed: ten years is twelve billion codes, and that sets the length.
[pause: 0.6]

[slide: v-025]
[pause: 0.6]
C: Can people choose their own alias?
[reveal: v-026]
[pause: 0.45]
I: Yes, paying users, first come first served.
C: Two customers can ask for the same alias in the same millisecond, so something must decide, exactly once.
[pause: 0.6]

[slide: v-027]
[pause: 0.6]
C: What analytics do owners see?
[reveal: v-028]
[pause: 0.45]
I: Clicks per link, by day and by country, within minutes. Not billed today. Product may bill per click later.
C: Not billed means a small, stated loss is allowed. I'll say when that changes.
[pause: 0.6]

[slide: v-029]
[pause: 0.6]
C: What about phishing and malware?
[reveal: v-030]
[pause: 0.45]
I: Legal wants a reported link dead everywhere within five minutes.
C: Everywhere includes every cache I'm about to add. Every copy of an answer becomes a liability.
[pause: 0.6]

[slide: v-031]
[pause: 0.6]
C: Who calls us, and from where?
[reveal: v-032]
[pause: 0.45]
I: Browsers all over the world, and integrators creating links in bulk through an API. Three regions.
C: So redirects must be answered in the user's region, and creates must not depend on one region being up.
[pause: 0.6]

[slide: v-033]
[pause: 0.6]
C: Four functional requirements.
[reveal: v-034]
[pause: 0.45]
C: One, create: a long URL in, a short link out, with an optional alias and expiry. A retried request gets the same code back, not a second link.
[reveal: v-035]
[pause: 0.45]
C: Two, redirect: a request for a code gets a redirect to its URL, or not found, or gone.
[reveal: v-036]
[pause: 0.45]
C: Three, count: clicks per link, per day and per country, shown to the owner within minutes.
[reveal: v-037]
[pause: 0.45]
C: Four, withdraw: an owner deletes a link, or trust and safety blocks it, and it stops everywhere within five minutes.
[pause: 0.8]

[slide: v-038]
[pause: 0.6]
C: The numbers, as initial targets.
[reveal: v-039]
[pause: 0.45]
C: A redirect under twenty milliseconds at the ninety-ninth percentile, measured at the server, with four nines.
[reveal: v-040]
[pause: 0.45]
C: A create under two hundred milliseconds, three nines. The owner can wait; the clicker can't.
[reveal: v-041]
[pause: 0.45]
C: A takedown everywhere within five minutes.
[reveal: v-042]
[pause: 0.45]
C: Counts may lag by minutes, and may lose a small, stated fraction of clicks, until clicks are billed.
[reveal: v-043]
[pause: 0.45]
C: And codes as short as the arithmetic allows.
[pause: 0.8]

[slide: v-044]
[pause: 0.6]
C: As properties, so every fix can say which one it protects. Safety first.
[reveal: v-045]
[pause: 0.45]
V: S-one, one code one url: two different links never get the same code.
[reveal: v-046]
[pause: 0.45]
V: S-two, not enumerable: nobody can list our links by walking the codes in order.
[reveal: v-047]
[pause: 0.45]
V: S-three, dead in 5 min: no layer answers a withdrawn code after five minutes.
[reveal: v-048]
[pause: 0.45]
C: Liveness. L-one, create never waits: a create never waits for another create.
[reveal: v-049]
[pause: 0.45]
C: L-two, redirect in 20ms: a live code redirects within twenty milliseconds, even when it's viral.
[reveal: v-050]
[pause: 0.45]
C: L-three, every click counted: every click is eventually counted, with a loss we state and measure.
[pause: 0.8]

[slide: v-051]
[pause: 0.6]
C: In scope: create, redirect, aliases, expiry, counts by day and country, takedowns, and a bulk API with a rate limit per key.
[reveal: v-052]
[pause: 0.45]
C: Out, on purpose: the malware classifier, which is a service we call; accounts and billing; QR codes, which are a picture of the same link; and editing a link's target.
[reveal: v-053]
[pause: 0.45]
C: One I'd say aloud: editing a target. It has the same problem as a takedown, every cached copy must change, plus a create. I keep it out and say so.
[pause: 0.8]

[slide: v-054]
[pause: 1.3]
C: Before any boxes inside it, the system in its context. I draw this first, in every round.
[reveal: v-055]
[pause: 0.45]
C: People clicking short links, from browsers anywhere, over HTTPS.
[reveal: v-056]
[pause: 0.45]
C: In the middle, the URL shortener, one box for now.
[reveal: v-057]
[pause: 0.45]
C: The browser then follows the Location header to the destination site on its own. We never proxy the page.
[reveal: v-058]
[pause: 0.45]
C: Owners create and withdraw links, and trust and safety blocks them, over HTTPS.
[reveal: v-059]
[pause: 0.45]
C: We call a URL classifier to check known-bad URLs.
[reveal: v-060]
[pause: 0.45]
C: And a data warehouse takes a daily click export, as a batch. That's the one asynchronous boundary in the picture; everything else is a request.
[pause: 1.1]

[slide: v-061]
[pause: 1.3]
C: Before the numbers, the background this design leans on. First, the codes.
[reveal: v-062]
[pause: 0.45]
C: A short code uses lower case, upper case and digits: sixty-two characters per position, in a space that grows by sixty-two times per character. The axis is logarithmic.
[reveal: v-063]
[pause: 0.45]
C: Twelve billion links over the ten-year plan. That's the number to place.
[reveal: v-064]
[pause: 0.45]
C: Six characters give fifty-seven billion codes. Twelve billion links would fill twenty-one percent of it.
[reveal: v-065]
[pause: 0.45]
C: Seven characters give three and a half trillion. The same links fill a third of one percent.
[reveal: v-066]
[pause: 0.45]
C: And here's why how full matters: a code drawn at random collides with an existing one with exactly that probability. One draw in five at six characters; one in three hundred at seven.
[pause: 1.1]

[slide: v-067]
[pause: 1.3]
C: Second, the redirect itself, as HTTP defines it in its semantics and caching standards.
[reveal: v-068]
[pause: 0.45]
C: The browser sends an ordinary GET with the code. That's all it knows.
[reveal: v-069]
[pause: 0.45]
C: We answer three-oh-two, Found. A three-oh-two means: ask me again next time. A three-oh-one means: this moved for ever, and the browser may never ask again.
[reveal: v-070]
[pause: 0.45]
C: The Location header carries the long URL, and the browser goes there on its own.
[reveal: v-071]
[pause: 0.45]
C: Cache-Control says who may keep this answer, and for how long. Private, max-age zero: nobody but the browser, and not even it.
[reveal: v-072]
[pause: 0.45]
C: So four places can hold an answer: the browser, an edge cache, our servers, and the store. Each copy closer to the user is faster, and one more copy to take back.
[pause: 1.1]

[slide: v-073]
[pause: 1.0]
C: Six words, so nothing later is new vocabulary.
[reveal: v-074]
[pause: 0.45]
C: A code: the seven characters after the slash, and the key of everything.
[reveal: v-075]
[pause: 0.45]
C: An alias: a code the owner chose.
[reveal: v-076]
[pause: 0.45]
C: A hot key: one key with more traffic than any single node can carry.
[reveal: v-077]
[pause: 0.45]
C: Single flight: when many requests miss the same key at once, they share one lookup.
[reveal: v-078]
[pause: 0.45]
C: A surrogate key: a tag on the edge's copies, so one purge call finds them all.
[reveal: v-079]
[pause: 0.45]
C: And a range lease: a server reserves a thousand I-Ds at once, so it doesn't ask for each one.
N: These are background. Which of them the design needs, and when, is the round. That is derived, not assumed.
[pause: 1.0]

[slide: v-080]
[pause: 0.7]
V: The core is three things.
[reveal: v-081]
[pause: 0.45]
V: A code generator that never collides and never counts out loud.
[reveal: v-082]
[pause: 0.45]
V: A redirect that is one memory read, even for one viral link.
[reveal: v-083]
[pause: 0.45]
V: And a side path for counting and withdrawal that never stands in front of the redirect.
[pause: 0.8]
N: Notice the candidate fixed the scale, the lifetime, the takedown time and the properties before drawing a box inside the system. That is the scoping signal.
[pause: 1.6]

[pause: 1.4]

## 2 Estimates

[slide: v-084]
[pause: 1.2]
C: Numbers next. For each one I say which capacity it's compared with, what the obvious design is, how that design breaks at this number, and what it forces. Seven numbers. Every figure is illustrative, and every one starts from the scale line.
[pause: 1.8]

[slide: v-085]
[pause: 0.6]
C: First, how many codes we need, because that sets the length.
[reveal: v-086]
[pause: 0.45]
C: A hundred million links a month, twelve months, ten years: twelve billion links. Six characters of base sixty-two are fifty-seven billion codes, so we'd be twenty-one percent full. Seven characters are three and a half trillion: a third of one percent.
[reveal: v-087]
[pause: 0.45]
C: The threshold is the primer's rule: a random code collides with probability equal to how full the space is.
[reveal: v-088]
[pause: 0.45]
C: So the naive design, six characters, or a hash of the URL cut to six, collides on one create in five by year ten, and the space is gone in about fifty years.
[reveal: v-089]
[pause: 0.45]
C: This forces seven characters: two hundred and ninety times headroom. And notice the create rate: a hundred million a month is forty a second on average. Writes are tiny; uniqueness is the problem, not throughput.
[reveal: v-090]
[pause: 0.45]
C: Chapter three uses it to choose how codes are made, and challenge five comes back to it.
[pause: 0.8]

[slide: v-091]
[pause: 0.6]
C: Second, contention: how often two creates want the same code.
[reveal: v-092]
[pause: 0.45]
C: At the peak of four hundred creates a second, with the space a third of a percent full, about one and a half creates a second draw a code that's taken. A second collision in a row is one in a hundred thousand. And aliases collide on purpose: two owners asking for spring sale three milliseconds apart.
[reveal: v-093]
[pause: 0.45]
C: A retry costs one more insert, about five milliseconds, against a two-hundred-millisecond create budget. Not crossed.
[reveal: v-094]
[pause: 0.45]
C: So the naive risk isn't the rate; it's the pattern. Check whether the code exists, then insert it. Both requests read free in the same millisecond, both insert, and one owner's printed flyer now opens somebody else's page.
[reveal: v-095]
[pause: 0.45]
C: This forces the store to decide: the code is the primary key, and an insert that conflicts does nothing and says so. A random code just draws again; an alias gets a four-oh-nine. No lock, and no read before the write. That's S-one, one code one url and L-one, create never waits together.
[reveal: v-096]
[pause: 0.45]
C: Chapter three writes that insert, and challenge five revisits it across regions.
[pause: 0.8]

[slide: v-097]
[pause: 0.6]
C: Third, the read rate.
[reveal: v-098]
[pause: 0.45]
C: Ten billion redirects over the two and a half million seconds of a month is about thirty-nine hundred a second. Call it four thousand: a hundred reads for every create.
[reveal: v-099]
[pause: 0.45]
C: One PostgreSQL primary serves tens of thousands of primary-key reads a second, if the rows are in memory. From disk, each read costs milliseconds.
[reveal: v-100]
[pause: 0.45]
C: So the naive design, every redirect reading the store, fits on average and fails anyway. The table is six terabytes, as the next number shows, so reads hit disk and the tail misses twenty milliseconds. And four nines for the redirect would mean four nines for the database.
[reveal: v-101]
[pause: 0.45]
C: This forces a cache in version one: read the cache, and only on a miss, the store. At a ninety-nine percent hit rate, the store sees about forty reads a second.
[reveal: v-102]
[pause: 0.45]
C: V1 is built on it, and challenge one tests what happens when one key is all of that traffic.
[pause: 0.8]

[slide: v-103]
[pause: 0.6]
C: Fourth, memory: what fits where.
[reveal: v-104]
[pause: 0.45]
C: Twelve billion links at about five hundred bytes each, the code, a two-hundred-byte URL on average, the owner, the dates and the index, is six terabytes; eighteen with replicas. But only the links people actually click need to be fast. Say two hundred million are clicked in a month: a hundred gigabytes. That's an assumption to measure, not a fact.
[reveal: v-105]
[pause: 0.45]
C: A cache node holds a few tens of gigabytes usefully. A database primary is comfortable up to a terabyte or two.
[reveal: v-106]
[pause: 0.45]
C: So both naive designs fail. Caching the whole table needs six terabytes of RAM. And one primary with six terabytes and twelve billion rows is one failure domain with maintenance that never finishes.
[reveal: v-107]
[pause: 0.45]
C: This forces a shared cache of about a hundred gigabytes, six shards with least-frequently-used eviction, and the store sharded by code: sixteen shards of a few hundred gigabytes. The code is the only key the redirect uses, so it's the shard key.
[reveal: v-108]
[pause: 0.45]
C: V1 uses both; chapter five turns the hundred gigabytes into the crossover.
[pause: 0.8]

[slide: v-109]
[pause: 0.6]
C: Fifth: the peak that isn't spread out.
[reveal: v-110]
[pause: 0.45]
C: A viral link is forty thousand clicks a second on one code. A key lives on one cache shard, so that's forty percent of a shard that does about a hundred thousand simple operations a second. And if that shard restarts and doesn't answer for two hundred milliseconds, forty thousand times nought point two is eight thousand misses, all for the same key.
[reveal: v-111]
[pause: 0.45]
C: The threshold is one shard for the key, and one row in the store behind it.
[reveal: v-112]
[pause: 0.45]
C: So the naive answer, it's cached, means one copy on one node. That node's tail grows for every other code it holds, and one cold moment sends eight thousand identical queries to one row.
[reveal: v-113]
[pause: 0.45]
C: This forces copies of the hot answer on every redirect server. Forty servers at a thousand a second each, from their own memory, and when they miss, one lookup per server, not one per click.
[reveal: v-114]
[pause: 0.45]
C: That's challenge one, and the number runner-up R1 is measured against.
[pause: 0.8]

[slide: v-115]
[pause: 0.6]
C: Sixth, counting.
[reveal: v-116]
[pause: 0.45]
C: Four thousand clicks a second at about two hundred bytes an event is under a megabyte a second: seventy gigabytes a day. Not much. But on the viral link it's forty thousand increments a second, on one row.
[reveal: v-117]
[pause: 0.45]
C: One row can take about a thousand serial updates a second, because each one waits for the previous commit.
[reveal: v-118]
[pause: 0.45]
C: So the naive count, an update per click, is forty times over on the viral row. Workers queue on the row lock, and the redirect, which waits for its worker, slows with them.
[reveal: v-119]
[pause: 0.45]
C: This forces the click to be recorded after the answer, into a log, and counted per minute somewhere else, with the counts saying how fresh they are.
[reveal: v-120]
[pause: 0.45]
C: Challenge three builds it.
[pause: 0.8]

[slide: v-121]
[pause: 0.6]
C: The last number is a budget, derived by subtraction.
[reveal: v-122]
[pause: 0.45]
C: Half a millisecond to parse the request. Two for the shared cache. Five if we also miss to the store. Half to write the response. Eight milliseconds on the worst normal path, twelve spare.
[reveal: v-123]
[pause: 0.45]
C: The threshold is the requirement itself: L-two, redirect in 20ms.
[reveal: v-124]
[pause: 0.45]
C: The naive additions can't fit. A synchronous click write is a millisecond on a quiet row and nine hundred on a hot one. A read from another region is seventy to a hundred and fifty. A safety check on every click is about fifty. Any one of them alone blows the budget.
[reveal: v-125]
[pause: 0.45]
C: So the spare is for a garbage-collection pause and a slow shard, never for a write: one miss allowed, nothing synchronous after the lookup, and every read served in the user's region.
[reveal: v-126]
[pause: 0.45]
C: Challenges one, three and five each spend from this budget.
[pause: 0.8]

[slide: v-127]
[pause: 1.3]
C: The same budget as one bar: three milliseconds to parse, ask the shared cache and respond, five for a miss to the store. Eight milliseconds used, twelve spare, and the spare is not for sale.
[pause: 1.1]

[slide: v-128]
[pause: 1.0]
C: On one slide, as I'd leave it on the whiteboard.
[reveal: v-129]
[pause: 0.45]
C: Twelve billion links: seven characters.
[reveal: v-130]
[pause: 0.45]
C: One and a half retries a second, and an alias asked for twice: the primary key decides.
[reveal: v-131]
[pause: 0.45]
C: Four thousand redirects a second: the store sees only misses.
[reveal: v-132]
[pause: 0.45]
C: Six terabytes, a hundred gigabytes hot: sixteen shards and a hundred-gigabyte cache.
[reveal: v-133]
[pause: 0.45]
C: Forty thousand on one key: copies in every server's memory, and one miss per server.
[reveal: v-134]
[pause: 0.45]
C: Forty thousand updates on one row: a click log, counted per minute.
[reveal: v-135]
[pause: 0.45]
C: And eight of twenty milliseconds: nothing synchronous after the lookup.
[reveal: v-136]
[pause: 0.45]
C: Two smaller numbers I'll need later: creates are forty a second on average, and a block of a thousand I-Ds lasts two and a half seconds at the peak. The click log is seventy gigabytes a day.
[pause: 1.0]

[pause: 1.4]

## 3 API and data model

[slide: v-137]
[pause: 1.2]
C: Chapter three. I won't write a finished API and five finished tables. I'll walk each requirement as a journey, let the contract fall out of it, and add each field only when something needs it. Then the entities, their names, and the columns, one group at a time.
[pause: 1.8]

[pause: 1.4]

## 3.1 Journeys → API

[slide: v-138]
[pause: 1.2]
N: Three point one: one journey per functional requirement. Watch what is known at each step; that is what decides the contract.
[pause: 1.8]

[slide: v-139]
[pause: 1.3]
C: FR1 first, because the code is born here. An integrator's bulk job creates a link.
[reveal: v-140]
[pause: 0.45]
C: It sends the long URL, maybe an alias, and an idempotency key, so a retried call doesn't make a second link.
[reveal: v-141]
[pause: 0.45]
C: What does the create service know at this point? The URL, maybe an alias, and who's asking. What it doesn't know is the code.
[reveal: v-142]
[pause: 0.45]
C: So it has to pick one. Seven characters, from chapter two. How it picks is a decision I'll make in two slides.
[reveal: v-143]
[pause: 0.45]
C: It inserts the code and the URL, with the code as the primary key.
[reveal: v-144]
[pause: 0.45]
C: The insert succeeds, because nobody else holds that code.
[reveal: v-145]
[pause: 0.45]
C: And it answers two-oh-one, with the short URL.
[pause: 1.1]

[slide: v-146]
[pause: 0.6]
C: The contract falls out of the journey.
[reveal: v-147]
[pause: 0.45]
C: A POST, answered synchronously with two-oh-one: four hundred creates a second at peak is nothing, and the owner is waiting for the code.
[reveal: v-148]
[pause: 0.45]
C: The idempotency key: FR1 says a retried request gets the same code, and a bulk job will retry.
[reveal: v-149]
[pause: 0.45]
C: The long URL: what FR1 shortens.
[reveal: v-150]
[pause: 0.45]
C: An optional alias. It's where two owners can collide, so it's tied to S-one, one code one url.
[reveal: v-151]
[pause: 0.45]
C: An optional expiry: FR2 must answer gone after it.
[reveal: v-152]
[pause: 0.45]
C: The response: the code and the full short URL, so the client never builds it.
[reveal: v-153]
[pause: 0.45]
C: And four-oh-nine when the alias is taken: the store's answer, passed straight through.
[pause: 0.8]

[slide: v-154]
[pause: 0.6]
C: The fields I'm leaving out, said aloud, because an interviewer will ask.
[reveal: v-155]
[pause: 0.45]
C: The owner, in the body. The authentication token already says who's asking, and a body field would let one owner create links for another.
[reveal: v-156]
[pause: 0.45]
C: A code length. The length is a property of the space, decided in chapter two, not something a caller chooses.
[reveal: v-157]
[pause: 0.45]
C: Title, tags and notes. No requirement here reads them.
[reveal: v-158]
[pause: 0.45]
C: And a QR code: out of scope, and just a picture of the same short URL.
N: A field with no requirement behind it is a question the interviewer gets to ask you. Cut it first. And the rate limit per key is a header on the response, not a field.
[pause: 0.8]

[slide: v-159]
[pause: 1.0]
C: Now the question from the journey: how is the code made? It's S-one, one code one url and S-two, not enumerable, and it decides the primary key, so I settle it before version one.
[reveal: v-160]
[pause: 0.45]
C: A, hash the long URL and keep seven characters. A cut hash collides like a random code, so it needs the same retry anyway, and worse: two owners shortening the same URL get the same code, with one owner's expiry and one owner's counts.
[reveal: v-161]
[pause: 0.45]
C: B, which I pick for version one: draw seven random characters and insert. The primary key rejects a code that's taken, and we draw again: one and a half times a second at the peak, from estimate two. Nothing to coordinate, nothing to walk.
[reveal: v-162]
[pause: 0.45]
C: C, one global counter in base sixty-two. Short and never collides, but every create asks one counter, and the codes come out in order: anyone can walk them, and they tell the world how many links we create.
[reveal: v-163]
[pause: 0.45]
C: D, counter ranges with a keyed shuffle: no retries, not walkable, and a second system to run. Nothing in our numbers forces it yet. Challenge five will.
[reveal: v-164]
[pause: 0.45]
V: Version one takes the simplest correct choice, and the store, not the application, has the last word.
[pause: 1.0]

[slide: v-165]
[pause: 1.0]
C: As pseudocode, the key lines marked.
C: Line two: a retried request with the same idempotency key gets the code it got the first time.
C: Line six: insert if absent. That one statement is the whole uniqueness story; there is no read before it. Line ten: an alias that's taken is the owner's problem, a four-oh-nine; a random code that's taken just draws again.
C: Three random collisions in a row is about one in ten million at year ten. Worth a page, not a design.
N: The obvious algorithm is decided here, before version one, because the requirements already demand it. A Bloom filter to test whether a code exists is the trap answer: the insert already tells you, and a filter is a second truth to keep in sync.
[pause: 1.0]

[slide: v-166]
[pause: 1.3]
C: FR2: the redirect, the product itself.
[reveal: v-167]
[pause: 0.45]
C: A browser asks for slash a-Z-3-k-Q-9-x. The code is all it knows.
[reveal: v-168]
[pause: 0.45]
C: The redirect service asks the shared cache, about a millisecond.
[reveal: v-169]
[pause: 0.45]
C: A miss: nobody has clicked this link today.
[reveal: v-170]
[pause: 0.45]
C: So it reads the store by primary key: the URL, the status and the expiry.
[reveal: v-171]
[pause: 0.45]
C: Active, with its URL.
[reveal: v-172]
[pause: 0.45]
C: It fills the cache for an hour, without waiting for that write,
[reveal: v-173]
[pause: 0.45]
C: and answers three-oh-two with the Location. Every later click for the next hour stops at the cache.
[pause: 1.1]

[slide: v-174]
[pause: 0.6]
C: The contract is HTTP itself, because a browser is the client.
[reveal: v-175]
[pause: 0.45]
C: A GET on the code, at the short host.
[reveal: v-176]
[pause: 0.45]
C: Three-oh-two, Found: the browser asks us again next time, which FR3 needs to count and FR4 needs to withdraw. Challenge two argues this choice in full.
[reveal: v-177]
[pause: 0.45]
C: The Location: the one thing the browser needs.
[reveal: v-178]
[pause: 0.45]
C: And the two ways to say no: four-oh-four for a code that never existed or was deleted, four-ten Gone for one that expired or was blocked, so search engines drop it.
[pause: 0.8]

[slide: v-179]
[pause: 0.6]
C: What the redirect response leaves out.
[reveal: v-180]
[pause: 0.45]
C: An HTML page in between. It costs the user a round trip and a render. The Location header alone is the product.
[reveal: v-181]
[pause: 0.45]
C: A click I-D in the destination URL. The destination would see it, and counting happens on our side anyway.
[reveal: v-182]
[pause: 0.45]
C: And a cookie. No requirement needs to know who clicked, and a cookie would make every answer private, which matters when the edge arrives in challenge two.
[pause: 0.8]

[slide: v-183]
[pause: 1.3]
C: FR3: counting.
[reveal: v-184]
[pause: 0.45]
C: The click has already been answered.
[reveal: v-185]
[pause: 0.45]
C: In version one, the redirect service then adds one to a row: this link, this day, this country.
[reveal: v-186]
[pause: 0.45]
C: One row per link, per day, per country, in the link store. That's the simplest thing that works, and chapter two already said where it breaks.
[reveal: v-187]
[pause: 0.45]
C: Later the owner asks for November, by day and by country.
[reveal: v-188]
[pause: 0.45]
C: The create service, which serves the owner's API, reads the rows,
[reveal: v-189]
[pause: 0.45]
C: and returns them.
[pause: 1.1]

[slide: v-190]
[pause: 0.6]
C: The contract.
[reveal: v-191]
[pause: 0.45]
C: A GET on the link's stats, synchronous, because the numbers already exist.
[reveal: v-192]
[pause: 0.45]
C: A date range, because FR3 counts by day.
[reveal: v-193]
[pause: 0.45]
C: And the grouping, by day and by country: what the owner's dashboard draws.
[reveal: v-194]
[pause: 0.45]
C: Two hundred.
[reveal: v-195]
[pause: 0.45]
C: Rows, one per day,
[reveal: v-196]
[pause: 0.45]
C: and country, with a count. Nothing per click: no requirement needs individual clicks, and they'd be the largest thing we store.
[pause: 0.8]

[slide: v-197]
[pause: 1.3]
C: FR4: a takedown. Trust and safety has a report: k-7-P-q-2-m-Z is phishing.
[reveal: v-198]
[pause: 0.45]
C: They post a takedown with the code and a reason.
[reveal: v-199]
[pause: 0.45]
C: The create service, which owns writes to links, sets the status to blocked.
[reveal: v-200]
[pause: 0.45]
C: And deletes the shared cache's copy.
[reveal: v-201]
[pause: 0.45]
C: It answers two hundred.
[reveal: v-202]
[pause: 0.45]
C: The next browser to click
[reveal: v-203]
[pause: 0.45]
C: gets four-ten Gone, with a warning page. In version one that's true at once, because there's only one copy outside the store. Challenge four adds the copies.
[pause: 1.1]

[slide: v-204]
[pause: 0.6]
C: Two calls, because two kinds of people withdraw.
[reveal: v-205]
[pause: 0.45]
C: An owner deletes their own link.
[reveal: v-206]
[pause: 0.45]
C: Trust and safety posts a takedown, for anyone's link.
[reveal: v-207]
[pause: 0.45]
C: With the code and a reason: the reason is what an appeal reads.
[reveal: v-208]
[pause: 0.45]
C: And a two hundred. In version one the takedown is complete when it returns. Hold on to that; challenge four changes it.
[pause: 0.8]

[slide: v-209]
[pause: 1.0]
C: Every interface on one slide.
[reveal: v-210]
[pause: 0.45]
C: Create, idempotent, where the store says two-oh-one or four-oh-nine.
[reveal: v-211]
[pause: 0.45]
C: The redirect: three-oh-two and a Location, or four-oh-four, or four-ten.
[reveal: v-212]
[pause: 0.45]
C: Stats, by day and country.
[reveal: v-213]
[pause: 0.45]
C: An owner's delete.
[reveal: v-214]
[pause: 0.45]
C: And a takedown, for any link, with a reason. Five contracts, and every field on them has a requirement behind it.
[pause: 1.0]

[pause: 1.4]

## 3.2 Entities and names

[slide: v-215]
[pause: 1.2]
N: Three point two: which things the journeys talk about, how they relate, and why each is called what it is.
[pause: 1.8]

[slide: v-216]
[pause: 1.3]
C: The things the journeys talked about, identity only.
[reveal: v-217]
[pause: 0.45]
C: An owner, identified by an owner I-D.
[reveal: v-218]
[pause: 0.45]
C: A link, identified by its code. The long URL is just an attribute.
[reveal: v-219]
[pause: 0.45]
C: An owner creates many links; every link has exactly one owner.
[reveal: v-220]
[pause: 0.45]
C: A click, which only exists as a click on a link.
[reveal: v-221]
[pause: 0.45]
C: A link receives many clicks.
[reveal: v-222]
[pause: 0.45]
C: A takedown, which only exists for a link.
[reveal: v-223]
[pause: 0.45]
C: And a link is withdrawn by at most one takedown.
[reveal: v-224]
[pause: 0.45]
C: The cardinality that is the protected property is the one in the note: a code names exactly one link. One URL can have many links, and that's exactly why a hash of the URL can't be the key.
[pause: 1.1]

[slide: v-225]
[pause: 1.0]
C: The names, and why each is its own thing.
[reveal: v-226]
[pause: 0.45]
C: Link is the truth: code to URL, with the owner, the dates and the status. Sharded by code, because the code is the only key the redirect ever uses.
[reveal: v-227]
[pause: 0.45]
C: Link by owner: the owner's dashboard lists their links newest first. In a store sharded by code, that question would touch all sixteen shards, so it gets its own table, keyed by owner. It's an index we maintain, not a second truth.
[reveal: v-228]
[pause: 0.45]
C: Daily count: derived from clicks, so it can be rebuilt. In version one it lives in the same store. Challenge three moves it.
[reveal: v-229]
[pause: 0.45]
C: And the cached link: a copy with a lifetime. Copies are what make the redirect fast, and what a takedown has to chase.
[reveal: v-230]
[pause: 0.45]
V: The redirect only ever asks by code. Every other way in is a second table, owned by someone else.
[pause: 1.0]

[pause: 1.4]

## 3.3 The physical model

[slide: v-231]
[pause: 1.2]
N: Three point three: the same physical model, built a few columns at a time. Each column appears with the reason it exists, and not before.
[pause: 1.8]

[slide: v-232]
[pause: 1.3]
C: The first step.
[reveal: v-233]
[pause: 0.45]
C: The link table, with the code as primary key: char seven. The key is the uniqueness authority.
[reveal: v-234]
[pause: 0.45]
C: The URL: what the redirect returns.
[reveal: v-235]
[pause: 0.45]
C: The owner and the creation time: FR1's who and when, and what the owner's list will sort by.
[reveal: v-236]
[pause: 0.45]
C: The expiry: FR2 answers four-ten after it.
[reveal: v-237]
[pause: 0.45]
C: And an idempotency table: the key the client sent, the owner, and the code it got. Written in the same transaction as the link, so a retry after a timeout finds the code instead of making a second link.
[pause: 1.1]

[slide: v-238]
[pause: 1.3]
C: The second step, for FR3 and FR4.
[reveal: v-239]
[pause: 0.45]
C: A status on the link: active, deleted or blocked. FR4 is a status change, never a delete of the row, so the audit and an appeal still have it.
[reveal: v-240]
[pause: 0.45]
C: Link by owner, keyed by owner and time: the dashboard's list.
[reveal: v-241]
[pause: 0.45]
C: Daily count, keyed by code, day and country: FR3 in version one.
[reveal: v-242]
[pause: 0.45]
C: And the cached copy in Redis: key link colon code, the URL and status, for an hour, plus or minus ten percent so a batch of links doesn't expire in the same second.
[pause: 1.1]

[slide: v-243]
[pause: 1.0]
C: The create, as SQL, the key lines marked.
C: Line six: on conflict on the code, do nothing. Line seven: returning the code. If no row comes back, someone else holds it: draw again, or four-oh-nine for an alias. Two concurrent inserts of spring sale can't both succeed; the index decides, inside the database, at commit.
C: Line eight: the idempotency row, in the same transaction. Either both exist or neither does, so a retry either finds its code or creates it once.
[pause: 1.0]

[slide: v-244]
[pause: 1.3]
C: The lifecycle, with only what the requirements need.
[reveal: v-245]
[pause: 0.45]
C: A link is active, and redirects.
[reveal: v-246]
[pause: 0.45]
C: It can expire:
[reveal: v-247]
[pause: 0.45]
C: when its expiry passes, it answers four-ten.
[reveal: v-248]
[pause: 0.45]
C: It can be deleted:
[reveal: v-249]
[pause: 0.45]
C: by its owner, and then it's a four-oh-four.
[reveal: v-250]
[pause: 0.45]
C: Or it can be blocked:
[reveal: v-251]
[pause: 0.45]
C: by trust and safety, a four-ten with a warning page.
N: Notice what is not here: no in-process cache, no edge, no click log, no allocator. Each of those answers a problem we haven't met yet. They arrive in the challenge that needs them.
[pause: 1.1]

[pause: 1.4]

## 4 Design, driven by challenges

[slide: v-252]
[pause: 1.2]
C: The design. I start directly with the container view, version one: the simplest thing that works. Then the interviewer breaks it, six times, and each fix is a change to this one picture, or a zoom into one of its boxes.
[pause: 1.8]

[slide: v-253]
[pause: 1.3]
C: Version one, in the order a click travels.
[reveal: v-254]
[pause: 0.45]
C: People clicking short links.
[reveal: v-255]
[pause: 0.45]
C: The redirect service, in Go: stateless, and nothing but the redirect.
[reveal: v-256]
[pause: 0.45]
C: A shared cache, Redis, read cache-aside: estimate three.
[reveal: v-257]
[pause: 0.45]
C: The link store, PostgreSQL, sharded by code: estimate four.
[reveal: v-258]
[pause: 0.45]
C: Owners and trust and safety,
[reveal: v-259]
[pause: 0.45]
C: who talk to a separate create service. Two services from day one, because their requirements differ by ten times: twenty milliseconds and four nines against two hundred and three. The redirect is correct already: the store's primary key decides every code.
[pause: 1.1]

[slide: v-260]
[pause: 1.3]
C: The happy path, numbered, once.
[reveal: v-261]
[pause: 0.45]
C: One: an owner creates a link.
[reveal: v-262]
[pause: 0.45]
C: Two: the create service inserts it; the primary key decides.
[reveal: v-263]
[pause: 0.45]
C: Three: someone clicks it.
[reveal: v-264]
[pause: 0.45]
C: Four: the redirect service looks the code up in the shared cache.
[reveal: v-265]
[pause: 0.45]
C: Five: on a miss, it reads the store, fills the cache, and answers three-oh-two. In version one it also adds one to the day's count, in the same store. FR one, two and three, end to end.
[pause: 1.1]

[slide: v-266]
[pause: 1.0]
C: link(code char(7) PRIMARY KEY, …), hashed to one of 16 shards. A create is INSERT … ON CONFLICT (code) DO NOTHING RETURNING code: no row back means the code was taken.
[reveal: v-267]
[pause: 0.45]
C: Why: Primary key on the code is the unique constraint.
[reveal: v-268]
[pause: 0.45]
C: Rejected: Cassandra or ScyllaDB. Uniqueness needs a lightweight transaction, a Paxos round per insert.
[reveal: v-269]
[pause: 0.45]
C: DynamoDB global tables. Last writer wins across regions.
[reveal: v-270]
[pause: 0.45]
C: One big PostgreSQL. 18 TB on one primary.
[pause: 1.0]

[slide: v-271]
[pause: 1.0]
C: 16,384 hash slots over 6 shards, ~17 GB of the hot set each. SET link:code … EX 3600±10% on a miss; allkeys-lfu.
[reveal: v-272]
[pause: 0.45]
C: Why: A replica per shard, so a shard's loss is a promotion, not a cold slice.
[reveal: v-273]
[pause: 0.45]
C: Rejected: Memcached. An honest equal.
[reveal: v-274]
[pause: 0.45]
C: No shared cache, store replicas only. Fine at 4,000 a second until a region's servers restart together.
[pause: 1.0]

[pause: 1.4]

## 4.1 Challenge 1: One link, 40,000 clicks a second

[slide: v-275]
[pause: 1.2]
N: Challenge one is the crux. A read-heavy system is easy until all the reads are for one key.
[pause: 1.8]

[slide: v-276]
[pause: 0.6]
I: A link goes viral: forty thousand clicks a second, all on one code. What happens, and what happens when the cache shard that holds it restarts?
[pause: 2.0]

[slide: v-277]
[pause: 1.3]
C: The trace, on version one.
[reveal: v-278]
[pause: 0.45]
C: At two minutes past two, k-7-P-q-2-m-Z goes from three clicks a second to forty thousand.
[reveal: v-279]
[pause: 0.45]
C: The forty redirect servers share the load fine: a thousand a second each.
[reveal: v-280]
[pause: 0.45]
C: But every one of them asks the shared cache for the same key, and a key lives on one shard.
[reveal: v-281]
[pause: 0.45]
C: Shard four's tail goes from under a millisecond to nine, and its other three thousand codes slow down with it.
[reveal: v-282]
[pause: 0.45]
C: At five past, a routine deploy restarts shard four. For two hundred milliseconds, nobody answers.
[reveal: v-283]
[pause: 0.45]
C: Every one of those clicks misses, and goes to the store: eight thousand identical queries for one row.
[reveal: v-284]
[pause: 0.45]
C: The store queues them, and the redirect's tail goes to six hundred milliseconds. Estimate five, exactly.
[pause: 1.1]

[slide: v-285]
[pause: 1.3]
C: Version one, with the problem marked.
[reveal: v-286]
[pause: 0.45]
C: The shared cache holds the hot key once, on one node, and the store is right behind it. Both are single points for one key, which breaks L-two, redirect in 20ms.
[pause: 1.1]

[slide: v-287]
[pause: 1.0]
C: Six options. Fast on the ones that fail on one obvious axis, slow on the two an interviewer will argue for.
[reveal: v-288]
[pause: 0.45]
C: A, every click to the store. Estimate three ruled it out before we started.
[reveal: v-289]
[pause: 0.45]
C: B, read replicas of the store. More rows, but the store was never the fast path.
[reveal: v-290]
[pause: 0.45]
C: C, more copies of the hot key in the shared cache: replicas, or the key written eight times. It's the answer most people give. Runner-up R1.
[reveal: v-291]
[pause: 0.45]
C: D, put a CDN in front and let it keep the answer for an hour. Zero load on us. Runner-up R2.
[reveal: v-292]
[pause: 0.45]
C: E, rate-limit the hot code. The clicks are real users; the product is the redirect. No.
[reveal: v-293]
[pause: 0.45]
C: And F, a copy in every redirect server's own memory. I won't assert it. Let me earn it against R1 and R2 first.
[pause: 1.0]

[slide: v-294]
[pause: 1.3]
C: Runner-up R1, drawn on the same board. Nothing new to draw in: version one's boxes, exactly where they were.
[reveal: v-295]
[pause: 0.45]
C: Two of them change behaviour, so they're coloured. The shared cache now holds several copies of a hot key, and the redirect service picks one at random. Everything else is version one.
[pause: 1.1]

[slide: v-296]
[pause: 1.3]
C: How it works, step by step.
[reveal: v-297]
[pause: 0.45]
C: A detector counts reads per key. k-7-P-q-2-m-Z crosses five thousand a second.
[reveal: v-298]
[pause: 0.45]
C: It writes eight copies, with suffixes one to eight, which hash to eight different shards.
[reveal: v-299]
[pause: 0.45]
C: It tells the redirect servers that this key is hot.
[reveal: v-300]
[pause: 0.45]
C: A server now reads a random copy: suffix five.
[reveal: v-301]
[pause: 0.45]
C: Each shard sees five thousand a second instead of forty thousand.
[reveal: v-302]
[pause: 0.45]
C: Replica reads multiply that by two or three more. The load is spread. On load, R1 works.
[pause: 1.1]

[slide: v-303]
[pause: 1.3]
C: So where does it break?
[reveal: v-304]
[pause: 0.45]
C: The detector needs a window to see a key is hot: ten seconds.
[reveal: v-305]
[pause: 0.45]
C: For those ten seconds, four hundred thousand clicks still land on one shard. Viral traffic doesn't wait for a detector.
[reveal: v-306]
[pause: 0.45]
C: Then it writes eight copies in each of three regions: twenty-four keys.
[reveal: v-307]
[pause: 0.45]
C: And every click still crosses the network: one to two milliseconds, from a budget of twenty.
[reveal: v-308]
[pause: 0.45]
C: At three o'clock the link turns out to be phishing. The takedown must now find and delete twenty-four keys in three regions.
[reveal: v-309]
[pause: 0.45]
C: One delete fails, and that copy answers for its full hour.
[reveal: v-310]
[pause: 0.45]
C: Estimate five: forty thousand a second, eight copies, still a hop each, and twenty-four things to take back. R1 spreads the load and keeps the hop, the lag and the copies.
[reveal: v-311]
[pause: 0.45]
[pause: 1.1]

[slide: v-312]
[pause: 0.6]
C: What does the pick keep from R1?
[reveal: v-313]
[pause: 0.45]
C: The idea itself: spread a hot key by keeping the same answer in many places.
[reveal: v-314]
[pause: 0.45]
C: What it adds: the places are the redirect servers' own memory. Forty copies with no network hop and no detector, because a server only keeps what it's asked for. And single flight, so a miss sends one query per server, not one per click.
[pause: 0.8]

[slide: v-315]
[pause: 1.3]
C: Runner-up R2, on the same board.
[reveal: v-316]
[pause: 0.45]
C: Version one again.
[reveal: v-317]
[pause: 0.45]
C: R2 draws in one box, in the free cell below the click path: an edge cache, a CDN, which the clicks now go through first.
[reveal: v-318]
[pause: 0.45]
C: And colours it: it would keep every redirect for an hour.
[pause: 1.1]

[slide: v-319]
[pause: 1.3]
C: How it works.
[reveal: v-320]
[pause: 0.45]
C: Browsers in thirty cities ask for k-7-P-q-2-m-Z.
[reveal: v-321]
[pause: 0.45]
C: The first request in each edge location misses and comes to us.
[reveal: v-322]
[pause: 0.45]
C: We answer three-oh-two, with Cache-Control max-age thirty-six hundred.
[reveal: v-323]
[pause: 0.45]
C: The edge answers from five milliseconds away.
[reveal: v-324]
[pause: 0.45]
C: And the next thirty-nine thousand nine hundred and seventy clicks a second never reach us. On load, R2 is perfect.
[pause: 1.1]

[slide: v-325]
[pause: 1.3]
C: So where does it break?
[reveal: v-326]
[pause: 0.45]
C: At ten past two, every edge holds the redirect, for an hour.
[reveal: v-327]
[pause: 0.45]
C: At three, trust and safety blocks it: phishing.
[reveal: v-328]
[pause: 0.45]
C: It's blocked in our store and in our caches.
[reveal: v-329]
[pause: 0.45]
C: At twenty past three, a victim clicks.
[reveal: v-330]
[pause: 0.45]
C: The edge answers from its copy, which lives until ten past four. That's twelve times the five-minute takedown budget.
[reveal: v-331]
[pause: 0.45]
C: And since ten past two, no click reached us at all, so FR3 has nothing to count. Estimate three's load is solved; two requirements are lost. R2 loses on control, not on load.
[pause: 1.1]

[slide: v-332]
[pause: 0.6]
C: What does the pick keep from R2?
[reveal: v-333]
[pause: 0.45]
C: The edge itself. It is the cheapest place to answer a viral link worldwide, and challenge two puts it in front.
[reveal: v-334]
[pause: 0.45]
C: What it adds: a lifetime we can afford, sixty seconds, with a purge, and nothing kept in the browser. The in-process copies answer the rest.
[pause: 0.8]

[slide: v-335]
[pause: 0.6]
C: Now the mechanism, earned.
[reveal: v-336]
[pause: 0.45]
C: It protects L-two, redirect in 20ms.
[reveal: v-337]
[pause: 0.45]
C: Each redirect server keeps the answers it was asked for in its own memory, for sixty seconds, and ten seconds for a code that doesn't exist. When many requests miss the same code at once, they share one lookup: the first one leads, the others wait on its result. That's single flight, from the primer.
[reveal: v-338]
[pause: 0.45]
C: It rules out R1's network hop and its detector lag, the eight-thousand-query stampede, and a scanner trying random codes, because a not-found is cached too.
[reveal: v-339]
[pause: 0.45]
C: It costs about a hundred megabytes of memory per server, and up to sixty seconds of staleness. That number goes straight into challenge four's budget.
[pause: 0.8]

[slide: v-340]
[pause: 1.3]
C: The fix lives inside the redirect service, so one level down, first: its components, whole.
[reveal: v-341]
[pause: 0.45]
C: The HTTP handler parses the code and writes the three-oh-two. The edge, which arrives in challenge two, is drawn because it will call it.
[reveal: v-342]
[pause: 0.45]
C: A resolver, which asks the in-process cache first.
[reveal: v-343]
[pause: 0.45]
C: Then a cache client with a two-millisecond timeout, and a store client with twenty: a slow shard never holds a redirect longer than its budget.
[reveal: v-344]
[pause: 0.45]
C: A click emitter, which challenge three needs.
[reveal: v-345]
[pause: 0.45]
C: And an invalidation listener, which challenge four needs.
[pause: 1.1]

[slide: v-346]
[pause: 1.3]
C: The fix, in the redirect service.
[reveal: v-347]
[pause: 0.45]
C: The resolver.
[reveal: v-348]
[pause: 0.45]
C: And its in-process cache.
[pause: 1.1]

[slide: v-349]
[pause: 0.6]
C: One level down: the resolver reads its own memory first. On a miss, the first request for a code does the lookup, cache then store, and every concurrent request for that code waits on the same result.
[reveal: v-350]
[pause: 0.45]
C: It covers forty thousand a second as a thousand per server, from memory, and a cold cache shard as at most forty queries to the store, one per server. It doesn't cover a whole region restarting at once. That's the push.
[reveal: v-351]
[pause: 0.45]
C: Rejected, in one line: Redis replica reads alone. They spread the hot key over two or three nodes, not forty, and every click is still a hop.
[pause: 0.8]

[slide: v-352]
[pause: 1.3]
C: Single flight, as a sequence.
[reveal: v-353]
[pause: 0.45]
C: A thousand requests for k-7-P-q-2-m-Z arrive within twenty milliseconds.
[reveal: v-354]
[pause: 0.45]
C: The in-process cache misses. The first request leads; nine hundred and ninety-nine wait on it.
[reveal: v-355]
[pause: 0.45]
C: One GET to the shared cache.
[reveal: v-356]
[pause: 0.45]
C: A miss: shard four is restarting.
[reveal: v-357]
[pause: 0.45]
C: One SELECT to the store.
[reveal: v-358]
[pause: 0.45]
C: The URL, active.
[reveal: v-359]
[pause: 0.45]
C: A thousand three-oh-twos from one lookup, and the answer kept in memory for sixty seconds.
[pause: 1.1]

[slide: v-360]
[pause: 1.3]
C: What this mechanism adds to the data model: a copy, not a table.
[reveal: v-361]
[pause: 0.45]
C: The local entry, in each redirect server's memory: the code, the URL and the status, for sixty seconds, and a not-found for ten. It's derived, so losing it is a latency event, never data loss.
[pause: 1.1]

[slide: v-362]
[pause: 1.0]
C: 300,000 entries times ~300 B, about 100 MB per redirect server; lifetime 60 s, 10 s for a not-found. Concurrent misses for one code share one lookup (single flight). A scan of random codes is admitted only if its frequency beats a resident code's (TinyLFU).
[reveal: v-363]
[pause: 0.45]
C: Why: TinyLFU admission keeps the hot set under scans.
[reveal: v-364]
[pause: 0.45]
C: Rejected: A plain LRU map. A scan of random codes evicts exactly the hot set.
[reveal: v-365]
[pause: 0.45]
C: A sidecar cache per host. One more hop and one more process, for a job a library does in process.
[pause: 1.0]

[slide: v-366]
[pause: 0.6]
I: A deploy restarts every redirect server in a region at once. And your takedown now waits a minute longer.
[pause: 1.5]

[slide: v-367]
[pause: 0.6]
C: Two problems, two answers.
[reveal: v-368]
[pause: 0.45]
C: A cold start: a new server loads the last hour's top ten thousand codes before it passes its readiness check, so it never takes traffic with an empty memory.
[reveal: v-369]
[pause: 0.45]
C: And deploys roll one zone at a time, so a region never has all its memories cold together.
[reveal: v-370]
[pause: 0.45]
C: The extra minute is real. It becomes one line in challenge four's takedown budget, and an invalidation listener will drop a code before its minute is up.
[pause: 0.8]

[slide: v-371]
[pause: 0.7]
V: If asked, I'd say: a viral link is a hot key, not a load problem.
[reveal: v-372]
[pause: 0.45]
V: I answer it from memory on every redirect server, and coalesce misses, so one server sends one query, whatever the click rate. More copies in the shared cache still cost a hop each, and an hour at the edge costs us the takedown and the count.
[reveal: v-373]
[pause: 0.45]
V: The price is up to a minute of staleness, which I count in the takedown budget.
[pause: 1.0]
N: That fix moved answers closer to the user. The next question is how close they may go.
[pause: 1.6]

[pause: 1.4]

## 4.2 Challenge 2: 301 or 302?

[slide: v-374]
[pause: 1.2]
N: Challenge two is a trade-off. It sounds like an HTTP detail. It's a product decision.
[pause: 1.8]

[slide: v-375]
[pause: 0.6]
I: Should the redirect be a 301 or a 302? A 301 would save you most of those servers.
[pause: 2.0]

[slide: v-376]
[pause: 1.3]
C: The trace, with a three-oh-one.
[reveal: v-377]
[pause: 0.45]
C: Monday, a user clicks k-7-P-q-2-m-Z.
[reveal: v-378]
[pause: 0.45]
C: We answer three-oh-one: moved permanently.
[reveal: v-379]
[pause: 0.45]
C: The browser keeps it, with no expiry.
[reveal: v-380]
[pause: 0.45]
C: Tuesday, the user clicks again. The browser answers itself and never asks us.
[reveal: v-381]
[pause: 0.45]
C: So that click is never counted.
[reveal: v-382]
[pause: 0.45]
C: Tuesday at three, trust and safety blocks the link.
[reveal: v-383]
[pause: 0.45]
C: Wednesday, the browser still goes straight to the phishing page.
[reveal: v-384]
[pause: 0.45]
C: Blocked here, answered there, for ever. That breaks S-three, dead in 5 min and L-three, every click counted at once.
[pause: 1.1]

[slide: v-385]
[pause: 1.3]
C: Version one, with the problem marked.
[reveal: v-386]
[pause: 0.45]
C: The browser. Whatever we let it keep, we can neither count nor take back.
[pause: 1.1]

[slide: v-387]
[pause: 1.0]
C: Three layers can answer, and each is a trade.
[reveal: v-388]
[pause: 0.45]
C: The browser, with a three-oh-one: free and instant, never counted, and never recallable.
[reveal: v-389]
[pause: 0.45]
C: The edge, with a three-oh-two it may keep for sixty seconds: five milliseconds from the user, cheap per request, counted from the edge's logs, and recallable by a purge or within a minute.
[reveal: v-390]
[pause: 0.45]
C: Our servers: every click counted, and recallable at once, at the price of serving it.
[reveal: v-391]
[pause: 0.45]
V: Three-oh-one against three-oh-two is where on this line you let the answer live.
[pause: 1.0]

[slide: v-392]
[pause: 0.6]
C: The mechanism.
[reveal: v-393]
[pause: 0.45]
C: It protects S-three, dead in 5 min and L-three, every click counted.
[reveal: v-394]
[pause: 0.45]
C: Every redirect is a three-oh-two that browsers may not keep. The edge may keep it for sixty seconds, through a lifetime only the CDN reads, and every copy carries a surrogate key, c slash the code, so one purge call finds them all. A three-oh-one exists only as an owner's opt-in, for a permanent link they never want counted.
[reveal: v-395]
[pause: 0.45]
C: It rules out R2's hour-long copy, a blocked link still being answered, and clicks we never see.
[reveal: v-396]
[pause: 0.45]
C: It costs edge requests, billed per request; counts from edge logs that arrive minutes late; and another sixty seconds in the takedown budget.
[pause: 0.8]

[slide: v-397]
[pause: 1.3]
C: Version two. Everything from version one stays where it was. The people clicking no longer reach the redirect service directly.
[reveal: v-398]
[pause: 0.45]
C: New: the edge cache, a CDN. It answers a viral link close to the user, and the create service can purge it.
[pause: 1.1]

[slide: v-399]
[pause: 0.6]
C: The mechanism lives in three headers on the same response.
[reveal: v-400]
[pause: 0.45]
C: Cache-Control, private, max-age zero: the browser may not keep it, so the next click comes back to us.
[reveal: v-401]
[pause: 0.45]
C: A CDN-only lifetime of sixty seconds. Browsers ignore it; the edge obeys it.
[reveal: v-402]
[pause: 0.45]
C: And a surrogate key, c slash the code: the tag one purge call uses to find every edge copy of this link.
[pause: 0.8]

[slide: v-403]
[pause: 1.3]
C: One column.
[reveal: v-404]
[pause: 0.45]
C: Permanent, on the link: an owner who wants a three-oh-one asks for it, and the redirect reads it. Off by default.
[pause: 1.1]

[slide: v-405]
[pause: 1.0]
C: Redirect pods scale on requests per second and warm their memory from the last hour's top codes before readiness; rollouts go one zone at a time. The CDN caches only responses we mark cacheable.
[reveal: v-406]
[pause: 0.45]
C: Why: Small static binaries, low and predictable pause times for a 20 ms p99, singleflight in the standard extensions.
[reveal: v-407]
[pause: 0.45]
C: Rejected: Java (Caffeine). An honest equal.
[reveal: v-408]
[pause: 0.45]
C: Serverless functions for the redirect. Cold starts break a 20 ms p99, and per-call pricing at 10 billion a month.
[reveal: v-409]
[pause: 0.45]
C: Build our own edge. Hundreds of points of presence, for a product whose core is a map lookup.
[pause: 1.0]

[slide: v-410]
[pause: 0.6]
I: Finance says the edge bill for ten billion requests is the biggest line. And the clicks the edge answers never reach your counters.
[pause: 1.5]

[slide: v-411]
[pause: 0.6]
C: Two pushes, three answers.
[reveal: v-412]
[pause: 0.45]
C: The bill: we mark only hot links as cacheable at the edge, say over ten clicks a second. The long tail, which is most links, goes straight to us, so the edge only carries what it saves.
[reveal: v-413]
[pause: 0.45]
C: The counts: clicks the edge answers are counted from the CDN's log stream, joined in the counting pipeline, minutes late, and the stats page says so.
[reveal: v-414]
[pause: 0.45]
C: And if clicks ever become money, a billed click must reach our servers, or code we sign at the edge.
[pause: 0.8]

[slide: v-415]
[pause: 0.7]
V: If asked, I'd say: three-oh-one against three-oh-two is a product decision, not an optimisation.
[reveal: v-416]
[pause: 0.45]
V: A three-oh-one is answered by the browser for ever, so we lose the click and the ability to take a link down.
[reveal: v-417]
[pause: 0.45]
V: I default to three-oh-two, let the edge keep hot links for sixty seconds with a purge, and offer three-oh-one only to owners who want a permanent, uncounted link.
[pause: 1.0]
N: That fix kept clicks coming back to us. The next question is what we do with them.
[pause: 1.6]

[pause: 1.4]

## 4.3 Challenge 3: Counting without slowing the redirect

[slide: v-418]
[pause: 1.2]
N: Challenge three is overload, hidden in a requirement that sounds like reporting.
[pause: 1.8]

[slide: v-419]
[pause: 0.6]
I: How do you count clicks per link, per day and per country, without touching the redirect's latency?
[pause: 2.0]

[slide: v-420]
[pause: 1.3]
C: The trace: version one's count, on the viral link.
[reveal: v-421]
[pause: 0.45]
C: Forty thousand clicks a second on k-7-P-q-2-m-Z.
[reveal: v-422]
[pause: 0.45]
C: Each one adds one to the same daily count row.
[reveal: v-423]
[pause: 0.45]
C: One row: each update waits for the previous commit, about a millisecond.
[reveal: v-424]
[pause: 0.45]
C: So the row takes about a thousand a second, and thirty-nine thousand a second join the queue.
[reveal: v-425]
[pause: 0.45]
C: Version one counted after the answer, but each worker still waits on its update before it takes the next request.
[reveal: v-426]
[pause: 0.45]
C: Workers run out, and the redirect's tail goes from five milliseconds to nine hundred. Estimate six.
[pause: 1.1]

[slide: v-427]
[pause: 1.3]
C: Version two, with the problem marked.
[reveal: v-428]
[pause: 0.45]
C: The link store takes a write per click. The redirect waits on it, which breaks L-two, redirect in 20ms, and the hottest link is the worst row.
[pause: 1.1]

[slide: v-429]
[pause: 0.6]
C: The mechanism.
[reveal: v-430]
[pause: 0.45]
C: It protects L-two, redirect in 20ms first, and then L-three, every click counted.
[reveal: v-431]
[pause: 0.45]
C: The redirect answers, then appends the click to a buffer in its own memory, which sums clicks per code and country every second. Once a second, a batch goes to a log, keyed by code. A stream job counts per minute into a columnar store. If the buffer is ever full, the click is dropped, and the drop is counted.
[reveal: v-432]
[pause: 0.45]
C: It rules out a row lock on the hot path, a hot row for every viral link, and the link store doing analytics.
[reveal: v-433]
[pause: 0.45]
C: It costs counts that are minutes late, which the API now says, and a small loss on a crash, which we state and measure.
[pause: 0.8]

[slide: v-434]
[pause: 1.3]
C: Version three. Everything stays where it was, and the redirect no longer writes to the store.
[reveal: v-435]
[pause: 0.45]
C: New: the event log, Kafka. The redirect writes clicks to it, after the answer.
[reveal: v-436]
[pause: 0.45]
C: And click stats: a Flink job counting per minute into ClickHouse. The create service reads counts from there for the owner.
[pause: 1.1]

[slide: v-437]
[pause: 1.3]
C: The fix, in the redirect service.
[reveal: v-438]
[pause: 0.45]
C: The click emitter.
[pause: 1.1]

[slide: v-439]
[pause: 0.6]
C: One level down: the handler writes the three-oh-two first, then hands the emitter the code, the country and the second. The emitter sums per second and sends one batch a second, keyed by code. If it's full, it drops; it never blocks the handler.
[reveal: v-440]
[pause: 0.45]
C: It covers any click rate: the viral link becomes about forty small messages a second per server, not forty thousand. It doesn't cover a server lost with a second it hasn't sent. That loss is stated.
[reveal: v-441]
[pause: 0.45]
C: Rejected, in one line: Cassandra counters. They remove the row lock but count a retried increment twice.
[pause: 0.8]

[slide: v-442]
[pause: 1.3]
C: The click path, as a sequence.
[reveal: v-443]
[pause: 0.45]
C: The three-oh-two is already sent.
[reveal: v-444]
[pause: 0.45]
C: The server appends the click to its buffer: this code, Germany, this second.
[reveal: v-445]
[pause: 0.45]
C: The buffer sums per code and country.
[reveal: v-446]
[pause: 0.45]
C: Once a second, one batch goes to the log, keyed by code.
[reveal: v-447]
[pause: 0.45]
C: The Flink job consumes it, partitioned by code.
[reveal: v-448]
[pause: 0.45]
C: One-minute windows, accepting data up to thirty seconds late.
[reveal: v-449]
[pause: 0.45]
C: It writes the minute's counts to ClickHouse.
[reveal: v-450]
[pause: 0.45]
C: The owner asks for stats by day,
[reveal: v-451]
[pause: 0.45]
C: and gets rows, with as-of fourteen oh six.
[pause: 1.1]

[slide: v-452]
[pause: 1.3]
C: What this needs in the data model.
[reveal: v-453]
[pause: 0.45]
C: A click event in the log: the code, the second, the country and how many clicks. Already summed per second at the source, so a viral link is a few messages, not forty thousand. Daily count is now rebuilt from these events, so a counting bug is fixed by replaying the log.
[pause: 1.1]

[slide: v-454]
[pause: 0.6]
C: One field on the stats response.
[reveal: v-455]
[pause: 0.45]
C: As-of: the minute the counts are complete to. A count that's minutes late must say so, or the owner reads a lag as a loss. That's L-three, every click counted, made visible.
[pause: 0.8]

[slide: v-456]
[pause: 1.0]
C: Topic clicks, 32 partitions, keyed by code, 7 days' retention. Today: acks=1, a 1 s linger, pre-aggregated per code and country each second. Billed: acks=all, an idempotent producer, a disk buffer and an event ID per click.
[reveal: v-457]
[pause: 0.45]
C: Why: A replayable, ordered log per partition.
[reveal: v-458]
[pause: 0.45]
C: Rejected: RabbitMQ. A queue.
[reveal: v-459]
[pause: 0.45]
C: Kinesis or Pub/Sub. Honest equals if we are on that cloud.
[pause: 1.0]

[slide: v-460]
[pause: 1.0]
C: Keyed by code; 1-minute tumbling windows; 30 s allowed lateness. Billed: de-duplicate by event ID in keyed state kept 24 h. ClickHouse table ORDER BY (code, day, country); rows with the same key are summed in the background.
[reveal: v-461]
[pause: 0.45]
C: Why: Event-time windows with a bound on lateness.
[reveal: v-462]
[pause: 0.45]
C: Rejected: Spark Structured Streaming. An honest equal.
[reveal: v-463]
[pause: 0.45]
C: Cassandra counters. Not idempotent.
[pause: 1.0]

[slide: v-464]
[pause: 0.6]
I: Product now bills per click. A lost click is lost money; a double-counted one is a refund.
[pause: 1.5]

[slide: v-465]
[pause: 0.6]
C: Then the loss is no longer a stated choice. Three changes, and the redirect still never waits.
[reveal: v-466]
[pause: 0.45]
C: An I-D at the source: the redirect mints an event I-D for every billed click, and sends raw events, not sums.
[reveal: v-467]
[pause: 0.45]
C: Durable, then at least once: a disk buffer, acknowledgements from all replicas and an idempotent producer. The buffer is trimmed only after the acknowledgement.
[reveal: v-468]
[pause: 0.45]
C: And de-duplicate, then bill: the counting job drops repeats by event I-D, keeping a day of state, and filters bots before anything is billed. The honest limit is a server's disk lost with an unflushed second, bounded and written into the billing terms.
[pause: 0.8]

[slide: v-469]
[pause: 0.7]
V: If asked, I'd say: the click is recorded after the answer, never before it.
[reveal: v-470]
[pause: 0.45]
V: Events go to a local buffer and a log keyed by code, and a stream job counts per minute. The stats say how fresh they are.
[reveal: v-471]
[pause: 0.45]
V: Today that's lossy by choice, and we measure the loss. If clicks are billed, I add event I-Ds, a durable buffer and de-duplication, and the redirect still doesn't wait.
[pause: 1.0]
N: Three challenges have added copies: in memory, at the edge, in a log. The next one asks for all of them back.
[pause: 1.6]

[pause: 1.4]

## 4.4 Challenge 4: Dead everywhere in five minutes

[slide: v-472]
[pause: 1.2]
N: Challenge four is correctness through every cache. Each earlier fix added a copy; now every copy is a liability.
[pause: 1.8]

[slide: v-473]
[pause: 0.6]
I: Legal reports a phishing link at 15:00. It must stop working everywhere by 15:05. Show me.
[pause: 2.0]

[slide: v-474]
[pause: 1.3]
C: The trace, on version three, with only version one's takedown.
[reveal: v-475]
[pause: 0.45]
C: At three o'clock, the status becomes blocked.
[reveal: v-476]
[pause: 0.45]
C: The shared cache still holds the link, for up to an hour. Version one deleted it; but a redirect that read the store a moment before the block can write it back.
[reveal: v-477]
[pause: 0.45]
C: Forty servers hold it in memory, up to sixty seconds each.
[reveal: v-478]
[pause: 0.45]
C: Thirty edge cities hold it, up to sixty seconds each.
[reveal: v-479]
[pause: 0.45]
C: And one browser got a three-oh-one last week.
[reveal: v-480]
[pause: 0.45]
C: At twenty past three, a victim clicks.
[reveal: v-481]
[pause: 0.45]
C: And lands on the phishing page, from a copy we forgot. The question is about the copies, not the row.
[pause: 1.1]

[slide: v-482]
[pause: 1.3]
C: Version three, with the problem marked.
[reveal: v-483]
[pause: 0.45]
C: The edge, the redirect servers' memories and the shared cache all answer without asking the store. A takedown that only writes the store breaks S-three, dead in 5 min.
[pause: 1.1]

[slide: v-484]
[pause: 0.6]
C: The mechanism.
[reveal: v-485]
[pause: 0.45]
C: It protects S-three, dead in 5 min.
[reveal: v-486]
[pause: 0.45]
C: A takedown writes blocked and its audit row in one transaction, then publishes an invalidation on the event log. Every redirect server drops the code from memory; one consumer per region deletes the shared key; and the create service purges the edge by its surrogate key. And every layer's lifetime is chosen so that, even if the event is lost, the sum fits inside five minutes.
[reveal: v-487]
[pause: 0.45]
C: It rules out a forgotten copy, a lost message, and a cache refilled by a read that raced the block.
[reveal: v-488]
[pause: 0.45]
C: It costs an event path and a purge to run, hit rate lost to short lifetimes, and it still can't reach a three-oh-one.
[pause: 0.8]

[slide: v-489]
[pause: 1.3]
C: The takedown, numbered, on the same picture.
[reveal: v-490]
[pause: 0.45]
C: One: trust and safety posts the takedown.
[reveal: v-491]
[pause: 0.45]
C: Two: the create service writes blocked, and the takedown row.
[reveal: v-492]
[pause: 0.45]
C: Three: it publishes an invalidation on the event log.
[reveal: v-493]
[pause: 0.45]
C: Four: every redirect server reads it.
[reveal: v-494]
[pause: 0.45]
C: Five: they drop the code, and one per region deletes the shared key.
[reveal: v-495]
[pause: 0.45]
C: Six: the create service purges the edge. No new box: version three already had every piece.
[pause: 1.1]

[slide: v-496]
[pause: 1.3]
C: The fix, in the redirect service.
[reveal: v-497]
[pause: 0.45]
C: The invalidation listener.
[pause: 1.1]

[slide: v-498]
[pause: 0.6]
C: One level down: every server reads invalidations in its own consumer group, from the latest offset, and on start it rewinds five minutes, so a server that was restarting replays what it missed. It drops the code at once. One consumer per region deletes the shared key, and the shared key's write is conditional on the status, so a racing read can't put a blocked link back.
[reveal: v-499]
[pause: 0.45]
C: It covers a restart and a slow consumer. It doesn't cover an event that's lost outright; then the lifetimes end every copy.
[reveal: v-500]
[pause: 0.45]
C: Rejected, in one line: Redis Pub/Sub for the invalidation. It's at most once: a server disconnected for a second never learns.
[pause: 0.8]

[slide: v-501]
[pause: 1.3]
C: The takedown as a sequence.
[reveal: v-502]
[pause: 0.45]
C: Trust and safety posts it.
[reveal: v-503]
[pause: 0.45]
C: Blocked, and the takedown row, in one transaction.
[reveal: v-504]
[pause: 0.45]
C: An invalidation on the event log.
[reveal: v-505]
[pause: 0.45]
C: Every server drops it; one per region deletes the shared key.
[reveal: v-506]
[pause: 0.45]
C: The edge is purged by surrogate key, with retries.
[reveal: v-507]
[pause: 0.45]
C: The call returns two-oh-two, with a deadline: fifteen oh five.
[reveal: v-508]
[pause: 0.45]
C: The next click reads blocked, and gets four-ten.
[pause: 1.1]

[slide: v-509]
[pause: 1.3]
C: The worst case, if the invalidation is lost entirely. Two seconds to commit and publish. Up to sixty seconds for an in-process copy to expire, and up to sixty for an edge copy. Ten more for purge retries. About two minutes, against five. The lifetimes aren't the mechanism; they're the backstop, and that's why each one is what it is.
[pause: 1.1]

[slide: v-510]
[pause: 1.3]
C: What this needs in the data model.
[reveal: v-511]
[pause: 0.45]
C: A takedown table: the code, the reason, who did it and when. Written in the same transaction as the status, so an appeal and an audit always find it.
[pause: 1.1]

[slide: v-512]
[pause: 0.6]
C: The contract changes too.
[reveal: v-513]
[pause: 0.45]
C: Two-oh-two, Accepted, instead of two hundred: the store is updated, but the copies take time to die, and the call shouldn't pretend otherwise.
[reveal: v-514]
[pause: 0.45]
C: With a deadline: the time by which no layer will answer. That's S-three, dead in 5 min, written on the wire, and something legal can quote.
[pause: 0.8]

[slide: v-515]
[pause: 1.0]
C: Each redirect server reads with its own consumer group from the latest offset, rewinding 5 min on start. Responses carry Surrogate-Key: c/{code}; the create service purges by it, with retries.
[reveal: v-516]
[pause: 0.45]
C: Why: We already run Kafka.
[reveal: v-517]
[pause: 0.45]
C: Rejected: Redis Pub/Sub. At most once.
[reveal: v-518]
[pause: 0.45]
C: Polling the store for changes. 40 servers asking every second, and slowest exactly when the store is.
[pause: 1.0]

[slide: v-519]
[pause: 0.6]
I: The invalidation event is lost. And the link was created as a 301 last week.
[pause: 1.5]

[slide: v-520]
[pause: 0.6]
C: Two pushes.
[reveal: v-521]
[pause: 0.45]
C: A lost event: that's what the lifetimes are for. Sixty seconds in memory, sixty at the edge: two minutes and twelve seconds, worst case, with no event at all.
[reveal: v-522]
[pause: 0.45]
C: A three-oh-one: it cannot be recalled, and I say so. That's why it's opt-in, and only issued after the URL classifier has passed the link.
[reveal: v-523]
[pause: 0.45]
C: And the cheapest takedown is the one you never need: every URL is checked at create, and live links are rescanned whenever the classifier's list changes.
[pause: 0.8]

[slide: v-524]
[pause: 0.7]
V: If asked, I'd say: every copy of the answer is a liability.
[reveal: v-525]
[pause: 0.45]
V: A takedown writes the status, publishes an invalidation, and purges the edge, and the call returns a deadline.
[reveal: v-526]
[pause: 0.45]
V: Each layer's lifetime is chosen so that even with a lost message, the worst case is inside five minutes. A three-oh-one can't be recalled, which is one more reason it isn't the default.
[pause: 1.0]
N: So far, one region. The next question takes one away.
[pause: 1.6]

[pause: 1.4]

## 4.5 Challenge 5: A region goes dark

[slide: v-527]
[pause: 1.2]
N: Challenge five is failure recovery. It reaches back to chapter three's choice of how codes are made.
[pause: 1.8]

[slide: v-528]
[pause: 0.6]
I: The Americas region goes down at 03:10, with the primaries of a third of your link-store shards in it. What still works?
[pause: 2.0]

[slide: v-529]
[pause: 1.3]
C: The trace.
[reveal: v-530]
[pause: 0.45]
C: At ten past three, the Americas region is lost.
[reveal: v-531]
[pause: 0.45]
C: An owner in Europe creates a link.
[reveal: v-532]
[pause: 0.45]
C: The random code 4-t-R-8-w-Q-e hashes to shard seven.
[reveal: v-533]
[pause: 0.45]
C: Shard seven's primary is in the Americas, so the insert has to go there.
[reveal: v-534]
[pause: 0.45]
C: It times out. A third of all creates fail, and even yesterday every one paid a ninety-millisecond round trip.
[reveal: v-535]
[pause: 0.45]
C: Meanwhile a browser in Europe clicks a link,
[reveal: v-536]
[pause: 0.45]
C: and gets its three-oh-two from the regional caches and replica. Redirects are fine; creates broke L-one, create never waits.
[pause: 1.1]

[slide: v-537]
[pause: 1.3]
C: Version three, with the problem marked.
[reveal: v-538]
[pause: 0.45]
C: The create service and the store. A random code can land on any shard, so a create depends on whichever region holds that shard's primary.
[pause: 1.1]

[slide: v-539]
[pause: 1.0]
C: Four options.
[reveal: v-540]
[pause: 0.45]
C: A, keep version one: insert at the code's home shard, wherever it is. A cross-region write on every create, and down when that region is.
[reveal: v-541]
[pause: 0.45]
C: B, keep random codes, but spend the first character on the region. It works, and it's the honest equal. It costs a character: six random characters per region, seven percent full by year ten, so retries grow.
[reveal: v-542]
[pause: 0.45]
C: C, one global consensus database. Every create pays a cross-region quorum. Right for money, wrong for a four-hundred-a-second link create.
[reveal: v-543]
[pause: 0.45]
C: D, which I pick: each region hands out numbers from its own slice of a counter, a thousand at a time, and shuffles them with a key. No retries, the whole seven-character space, and a create never leaves its region.
[pause: 1.0]

[slide: v-544]
[pause: 0.6]
C: The mechanism.
[reveal: v-545]
[pause: 0.45]
C: It protects L-one, create never waits, and keeps S-one, one code one url and S-two, not enumerable.
[reveal: v-546]
[pause: 0.45]
C: The numeric I-D space is split by its top bits, one slice per region. A create server leases a thousand I-Ds from its region's allocator, in one compare-and-set, and hands them out from memory. Each I-D is then shuffled by a keyed permutation, and written in base sixty-two.
[reveal: v-547]
[pause: 0.45]
C: It rules out cross-region creates, retries, and codes anyone can walk.
[reveal: v-548]
[pause: 0.45]
C: It costs an allocator per region, a secret key to keep, and the unused I-Ds of a server that dies: a gap, never a collision. There are two hundred and ninety times more codes than links.
[pause: 0.8]

[slide: v-549]
[pause: 1.3]
C: Version four. Nothing moves.
[reveal: v-550]
[pause: 0.45]
C: New: a range allocator, etcd, three nodes per region. The create service asks it once per thousand links: at the peak, once every two and a half seconds.
[pause: 1.1]

[slide: v-551]
[pause: 1.3]
C: The lease, as a sequence.
[reveal: v-552]
[pause: 0.45]
C: Server A asks: if the counter's revision is still seventeen, set next to forty-one thousand.
[reveal: v-553]
[pause: 0.45]
C: The leader appends it to its log.
[reveal: v-554]
[pause: 0.45]
C: A majority acknowledges.
[reveal: v-555]
[pause: 0.45]
C: Committed: A owns forty thousand to forty thousand nine hundred and ninety-nine.
[reveal: v-556]
[pause: 0.45]
C: Server B asked with the same revision a moment later.
[reveal: v-557]
[pause: 0.45]
C: It fails, because the revision is now eighteen. B reads again and takes the next block. No lock, no clock: the revision decides.
[reveal: v-558]
[pause: 0.45]
C: Each server hands its I-Ds out from memory, and leases the next block when half is used, so it always has runway.
[pause: 1.1]

[slide: v-559]
[pause: 1.0]
C: Key /alloc/{region}/next. A lease is one transaction: if ModRevision(next) == r, put next + 1000. Committed on a majority; no lock, no clock.
[reveal: v-560]
[pause: 0.45]
C: Why: Linearizable compare-and-set by revision.
[reveal: v-561]
[pause: 0.45]
C: Rejected: Redis INCRBY. Asynchronous replication.
[reveal: v-562]
[pause: 0.45]
C: A PostgreSQL sequence (INCREMENT 1000). Defensible.
[reveal: v-563]
[pause: 0.45]
C: ZooKeeper. The same guarantee.
[pause: 1.0]

[slide: v-564]
[pause: 1.3]
C: But a counter, in base sixty-two, is still a counter: forty thousand seventeen and forty thousand eighteen would be neighbours, and anyone could walk them. So the I-D goes through a keyed permutation first.
[reveal: v-565]
[pause: 0.45]
C: A four-round Feistel network over forty-two bits, with a secret round key; if a result lands above sixty-two to the seventh, it's run again until it doesn't, which is called cycle walking. Then base sixty-two.
[reveal: v-566]
[pause: 0.45]
C: I-D forty thousand seventeen becomes a-Z-3-k-Q-9-x.
[reveal: v-567]
[pause: 0.45]
C: The very next I-D becomes something unrelated.
[reveal: v-568]
[pause: 0.45]
C: And the next.
[reveal: v-569]
[pause: 0.45]
C: It's a bijection: two different I-Ds can never give the same code, so S-one, one code one url still comes from the counter, and S-two, not enumerable from the key.
[pause: 1.1]

[slide: v-570]
[pause: 1.0]
C: As pseudocode, the key lines marked.
C: Line four: split forty-two bits into two halves of twenty-one. Line six: each round swaps the halves and mixes one with a keyed function of the other. That step can be undone with the key, which is why it never maps two inputs to one output. Line eight: forty-two bits is a little more than sixty-two to the seventh, so a result above it goes round again, and lands inside within a couple of tries.
C: Rotating the key affects only new codes: old codes are stored, never recomputed.
[pause: 1.0]

[slide: v-571]
[pause: 1.3]
C: The fix lives inside the create service, so one level down, first: its components, whole.
[reveal: v-572]
[pause: 0.45]
C: The API handler, with the idempotency key and the four-oh-nine, and a rate limiter per key.
[reveal: v-573]
[pause: 0.45]
C: A code generator and a range holder, which leases from the allocator.
[reveal: v-574]
[pause: 0.45]
C: A store writer: insert if absent.
[reveal: v-575]
[pause: 0.45]
C: And the takedown handler from challenge four: status, event, purge.
[pause: 1.1]

[slide: v-576]
[pause: 1.3]
C: The fix, in the create service.
[reveal: v-577]
[pause: 0.45]
C: The code generator.
[reveal: v-578]
[pause: 0.45]
C: And the range holder.
[pause: 1.1]

[slide: v-579]
[pause: 0.6]
C: One level down: the range holder keeps between five hundred and fifteen hundred I-Ds of runway, and leases the next thousand at half-used. The generator shuffles each I-D and encodes it. Aliases still go through the primary key, with a four-oh-nine, and each alias has a home region fixed by a hash of the alias.
[reveal: v-580]
[pause: 0.45]
C: It covers a region creating on its own, with no retries. It doesn't cover an allocator that's down for longer than the runway: about two seconds at a region's peak, minutes on average. Then creates in that region pause, and redirects don't notice, which is the right way round.
[reveal: v-581]
[pause: 0.45]
C: Rejected, in one line: one global consensus database. Every create would pay a cross-region quorum.
[pause: 0.8]

[slide: v-582]
[pause: 1.3]
C: What this needs in the data model.
[reveal: v-583]
[pause: 0.45]
C: A range lease, in etcd, per region: the region's key, and the next free I-D. One row, touched once every few seconds.
[pause: 1.1]

[slide: v-584]
[pause: 0.6]
I: A link created in Asia is clicked in Europe 200 milliseconds later, before it has replicated.
[pause: 1.5]

[slide: v-585]
[pause: 1.3]
C: The case.
[reveal: v-586]
[pause: 0.45]
C: Nine-H-c-2-L-x-P was created in Asia two hundred milliseconds ago. Europe's replica doesn't have it yet.
[reveal: v-587]
[pause: 0.45]
C: A browser in Europe clicks it.
[reveal: v-588]
[pause: 0.45]
C: A local miss. But the code isn't random any more: un-shuffled with the key, its top bits say Asia.
[reveal: v-589]
[pause: 0.45]
C: So the redirect asks Asia once.
[reveal: v-590]
[pause: 0.45]
C: The URL, active: cache it here.
[reveal: v-591]
[pause: 0.45]
C: A three-oh-two, one round trip slower, and no false four-oh-four. Only a not-found for a code whose region bits point elsewhere pays that trip.
[pause: 1.1]

[slide: v-592]
[pause: 0.7]
V: If asked, I'd say: redirects never leave their region. Caches and replicas answer them, even with a primary gone.
[reveal: v-593]
[pause: 0.45]
V: Creates are regional because each region owns a slice of the I-D space, leased a thousand at a time, so a create never waits on another region.
[reveal: v-594]
[pause: 0.45]
V: And a keyed shuffle keeps those counter values unique and impossible to walk. The one gap is a brand-new link clicked elsewhere before it replicates, and that costs one lookup, not an error.
[pause: 1.0]
N: Every box now has a fix. The last question is how you'd know one of them stopped working.
[pause: 1.6]

[pause: 1.4]

## 4.6 Challenge 6: How would you know it's broken?

[slide: v-595]
[pause: 1.2]
N: Challenge six is always the same question. The answer is never CPU.
[pause: 1.8]

[slide: v-596]
[pause: 0.6]
I: Your dashboards are green. How do you know redirects are actually working, and that a takedown actually lands?
[pause: 2.0]

[slide: v-597]
[pause: 1.3]
C: The trace.
[reveal: v-598]
[pause: 0.45]
C: At ten to two, a configuration change has a typo: the shared cache's lifetime for links becomes zero.
[reveal: v-599]
[pause: 0.45]
C: Every lookup misses from then on.
[reveal: v-600]
[pause: 0.45]
C: At two, store reads go from forty a second to four thousand.
[reveal: v-601]
[pause: 0.45]
C: The median is fine. The tail goes from six milliseconds to eighteen. No errors.
[reveal: v-602]
[pause: 0.45]
C: CPU and error rate stay green all night.
[reveal: v-603]
[pause: 0.45]
C: At nine, the daily peak arrives, the store saturates, and that's the first page. Seven hours of a broken cache, and the first signal was the outage.
[pause: 1.1]

[slide: v-604]
[pause: 1.3]
C: Version four, with the problem marked.
[reveal: v-605]
[pause: 0.45]
C: The redirect service and the shared cache were both healthy by every box-level metric. What broke was the path between them, and nothing measured the path.
[pause: 1.1]

[slide: v-606]
[pause: 0.6]
C: The mechanism.
[reveal: v-607]
[pause: 0.45]
C: It protects L-two, redirect in 20ms and S-three, dead in 5 min, by measuring them.
[reveal: v-608]
[pause: 0.45]
C: A prober in every region does what users do: it creates a link, follows it through the edge, and once an hour blocks a test link and asks every layer until each one says four-ten. Those times are the service level indicators. And alerts fire on pairs of metrics that name a cause, not on one number.
[reveal: v-609]
[pause: 0.45]
C: It rules out green dashboards over a broken path, and a takedown nobody has ever timed.
[reveal: v-610]
[pause: 0.45]
C: It costs a prober to run, and test links kept out of the counts.
[pause: 0.8]

[slide: v-611]
[pause: 1.3]
C: Version five, the final design. Nothing moves.
[reveal: v-612]
[pause: 0.45]
C: New: the prober, in every region. It creates and blocks test links through the create service, and follows them through the edge, like a user.
[pause: 1.1]

[slide: v-613]
[pause: 1.3]
C: The prober, as a sequence.
[reveal: v-614]
[pause: 0.45]
C: Every minute, it creates a test link.
[reveal: v-615]
[pause: 0.45]
C: Two-oh-one.
[reveal: v-616]
[pause: 0.45]
C: It follows the link, through the edge.
[reveal: v-617]
[pause: 0.45]
C: Three-oh-two in six milliseconds, and the create-to-first-redirect time: four tenths of a second.
[reveal: v-618]
[pause: 0.45]
C: Every hour, it blocks a test link,
[reveal: v-619]
[pause: 0.45]
C: and asks every layer until each says four-ten: seventy-four seconds this hour. Takedown latency, measured, against a budget of three hundred.
[pause: 1.1]

[slide: v-620]
[pause: 1.0]
C: And the alerts, as pairs.
[reveal: v-621]
[pause: 0.45]
C: Store reads up, with the cache hit rate down: a cold or broken cache, not more traffic. That's tonight's failure, caught at two, not nine.
[reveal: v-622]
[pause: 0.45]
C: Four-oh-fours up, with creates flat: someone is scanning codes.
[reveal: v-623]
[pause: 0.45]
C: The redirect's tail up, with the hit rate flat: something synchronous has crept onto the path.
[reveal: v-624]
[pause: 0.45]
C: Dropped clicks up, with the emitter's buffer full: the log or the counting job is slow.
[reveal: v-625]
[pause: 0.45]
V: One metric says something changed; a pair says what.
[pause: 1.0]

[slide: v-626]
[pause: 0.6]
I: The probes pass. But one country's DNS sends its users to the wrong region.
[pause: 1.5]

[slide: v-627]
[pause: 0.6]
C: Then probes aren't enough, because they only see the path we gave them.
[reveal: v-628]
[pause: 0.45]
C: Real-user numbers: the edge's logs give the tail and the error rate per country and network, minute by minute.
[reveal: v-629]
[pause: 0.45]
C: An alert when the two diverge: probes green and one country red means routing or DNS, not our servers.
[reveal: v-630]
[pause: 0.45]
C: And pages on how fast the error budget burns, not on fixed thresholds.
[reveal: v-631]
[pause: 0.45]
C: Rejected, in one line: an outside uptime checker alone. One vantage point that sees only the edge, never create-to-redirect, and never a takedown.
[pause: 0.8]

[slide: v-632]
[pause: 0.7]
V: If asked, I'd say: I measure the path, not the boxes: probes that create a link and follow it, in every region.
[reveal: v-633]
[pause: 0.45]
V: A test takedown every hour, timed until every layer answers four-ten.
[reveal: v-634]
[pause: 0.45]
V: Then pairs of metrics give me causes, hit rate down with store reads up means a cold cache, and real-user numbers per country catch what the probes can't see.
[pause: 1.0]
N: That completes the design. One more question before the recap: when is all of this too much?
[pause: 1.6]

[pause: 1.4]

## 5 When you don't need all this

[slide: v-635]
[pause: 1.2]
C: Before the recap: a much smaller design is correct at a smaller scale, and I should say where the line is.
[pause: 1.8]

[slide: v-636]
[pause: 1.3]
C: The alternate path: no edge, no shared cache, no log, no allocator.
[reveal: v-637]
[pause: 0.45]
C: One link app, marked alternate.
[reveal: v-638]
[pause: 0.45]
C: And one PostgreSQL with a replica.
[pause: 1.1]

[slide: v-639]
[pause: 0.6]
C: Random seven-character codes and the primary key, exactly as chapter three derived; an in-process cache with single flight; counts by day in the same database.
[reveal: v-640]
[pause: 0.45]
C: What it gives up, precisely: a viral link above a few thousand clicks a second, creates in more than one region, counts past what a table holds, and a takedown faster than the in-process lifetime.
[pause: 0.8]

[slide: v-641]
[pause: 0.7]
C: Where is the line? Estimate four: our hot set is a hundred gigabytes. At a hundredth of the scale, a million links a month, it fits in one database's memory.
[reveal: v-642]
[pause: 0.45]
C: Estimate five: a viral link at a few thousand clicks a second is still served from one app's memory, with single flight.
[reveal: v-643]
[pause: 0.45]
V: Below about a thousand redirects a second, in one region, I'd ship one app and one database, and say out loud the number where I'd switch.
[pause: 1.6]

[pause: 1.4]

## 6 Recap

[slide: v-644]
[pause: 1.2]
C: The recap. The final picture with the mechanisms on it, the inside of the two services, the data model, the stack against its rivals, and the mistakes that cost most.
[pause: 1.8]

[slide: v-645]
[pause: 1.3]
C: Version five, the final design: the same picture as version one, with five boxes more. The mechanisms go on it one at a time.
[reveal: v-646]
[pause: 0.45]
C: The create service makes codes from ranges, shuffled with a key.
[reveal: v-647]
[pause: 0.45]
C: The allocator hands out those ranges.
[reveal: v-648]
[pause: 0.45]
C: The edge keeps hot links for sixty seconds, and can be purged.
[reveal: v-649]
[pause: 0.45]
C: The link store's primary key decides every code.
[reveal: v-650]
[pause: 0.45]
C: The event log carries clicks and invalidations.
[reveal: v-651]
[pause: 0.45]
C: Click stats count per minute.
[reveal: v-652]
[pause: 0.45]
C: The prober creates, follows and blocks, from every region.
[reveal: v-653]
[pause: 0.45]
C: The redirect service answers from memory, with single flight.
[reveal: v-654]
[pause: 0.45]
C: And the shared cache sits behind it, cache-aside, least-frequently-used.
[pause: 1.1]

[slide: v-655]
[pause: 1.3]
C: One level down, inside the redirect service.
[reveal: v-656]
[pause: 0.45]
C: The resolver coalesces misses: single flight.
[reveal: v-657]
[pause: 0.45]
C: The in-process cache keeps sixty seconds, admitting by frequency.
[reveal: v-658]
[pause: 0.45]
C: The cache client gives up after two milliseconds.
[reveal: v-659]
[pause: 0.45]
C: The click emitter writes after the answer.
[reveal: v-660]
[pause: 0.45]
C: And the listener drops a withdrawn code at once.
[pause: 1.1]

[slide: v-661]
[pause: 1.3]
C: And inside the create service.
[reveal: v-662]
[pause: 0.45]
C: The API handler is idempotent.
[reveal: v-663]
[pause: 0.45]
C: The code generator shuffles with a key.
[reveal: v-664]
[pause: 0.45]
C: The range holder leases a thousand at a time.
[reveal: v-665]
[pause: 0.45]
C: The store writer lets the primary key decide.
[reveal: v-666]
[pause: 0.45]
C: And the takedown handler writes the status, publishes the event and purges the edge.
[pause: 1.1]

[slide: v-667]
[pause: 1.3]
C: The whole physical model, once. The link table with its primary key, the idempotency table, the owner's list and the daily counts came from chapter three. The cached copy came with version one. The local entry with challenge one, the permanent flag with challenge two, the click event with challenge three, the takedown with challenge four, and the range lease with challenge five. No column arrived before the problem that needed it.
[pause: 1.1]

[slide: v-668]
[pause: 1.0]
C: The stack on one slide, as I would leave it on the whiteboard.
[reveal: v-669]
[pause: 0.45]
C: Link store: PostgreSQL, sharded by code. Not Cassandra, DynamoDB. PK is the uniqueness authority; no last-writer-wins across regions.
[reveal: v-670]
[pause: 0.45]
C: Shared cache: Redis Cluster. Not Memcached. A replica per shard: no cold slice.
[reveal: v-671]
[pause: 0.45]
C: Local cache: ristretto + singleflight. Not plain LRU. TinyLFU admission survives scans.
[reveal: v-672]
[pause: 0.45]
C: Services, edge: Go on Kubernetes; a bought CDN. Not Java, serverless, own edge. A 20 ms p99 with predictable pauses.
[reveal: v-673]
[pause: 0.45]
C: Click log: Kafka. Not RabbitMQ. Replay to recount.
[reveal: v-674]
[pause: 0.45]
C: Counting: Flink to ClickHouse. Not Cassandra counters. Idempotent, windowed, columnar.
[reveal: v-675]
[pause: 0.45]
C: Allocator: etcd (Raft). Not ZooKeeper, Redis INCRBY. Linearizable CAS; async replication can reissue a range.
[reveal: v-676]
[pause: 0.45]
N: Naming a product is not the signal. Naming the property that rules out its rival is.
[pause: 1.0]

[slide: v-677]
[pause: 1.0]
N: The mistakes that cost most in this round.
[reveal: v-678]
[pause: 0.45]
N: Hashing the URL and keeping six characters. Instead, the length from arithmetic, and the primary key decides.
[reveal: v-679]
[pause: 0.45]
N: Check, then insert. Instead, insert if absent, and a four-oh-nine for an alias.
[reveal: v-680]
[pause: 0.45]
N: Add a cache, for a viral link. Instead, a copy in every server's memory, and single flight.
[reveal: v-681]
[pause: 0.45]
N: Three-oh-one by default. Instead, three-oh-two, the edge for sixty seconds with a purge, and three-oh-one on request.
[reveal: v-682]
[pause: 0.45]
N: A counter update per click. Instead, after the answer, a log, counted per minute.
[reveal: v-683]
[pause: 0.45]
N: And a takedown that writes only the row. Instead, status, event and purge, with lifetimes that sum to under five minutes.
[pause: 1.0]

[slide: v-684]
[pause: 1.0]
C: The follow-up questions an interviewer asks next, and where I'd start.
[reveal: v-685]
[pause: 0.45]
C: Letting owners edit a link's target: that's a takedown plus a create, through every copy, so it inherits challenge four.
[reveal: v-686]
[pause: 0.45]
C: Private links to documents: a seven-character code is not a secret. Use a long random token, or a login.
[reveal: v-687]
[pause: 0.45]
C: A custom domain per customer: map the host to a tenant at the edge; the code space stays shared.
[reveal: v-688]
[pause: 0.45]
C: Billed clicks: challenge three's push, event I-Ds, a durable buffer and de-duplication.
[reveal: v-689]
[pause: 0.45]
C: Two teams, one quarter, at the manager layer: links and the redirect on one side, clicks and trust on the other. The contract between them is the click event and the invalidation event.
[reveal: v-690]
[pause: 0.45]
C: And build or buy: buy the CDN and the URL classifier. A shortener product is a fine answer if the business isn't the shortener; build the rest when it is.
[pause: 1.0]

[slide: v-691]
[pause: 0.7]
V: A URL shortener is a read path with a write path attached.
[reveal: v-692]
[pause: 0.45]
V: The redirect is the product, so it's one memory read, and nothing waits on anything else.
[reveal: v-693]
[pause: 0.45]
V: Codes are unique because the store, or a range, decides, and unwalkable because a key shuffles them.
[reveal: v-694]
[pause: 0.45]
V: And everything else, counting, takedowns, the edge, lives beside the redirect, with a number on how late it may be.
[pause: 1.0]
C: Thanks for watching. The written design, generated from this same script, is linked below.
[pause: 1.6]
