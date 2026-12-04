from dsl import *
P = "[+]"

title_slide("SD-96 · Staff reference solution", "URL shortener:<br>codes, a hot redirect, takedowns",
  ["100 M links/month", "10 B clicks/month", "40 k/s on one link", "dead in 5 min"], "A system design round, driven by an interviewer's challenges · L6 / L7", [
 "N: S-D ninety-six. Design a URL shortener, at Staff level.", "[pause: 1.2]"])

# ───────────────────────── 1 · prompt, clarifying questions, C4 context ─────────────────────────
chapter(1, "Prompt, questions and context", 0, "One code, one redirect, ten billion times a month", [
 "C: Everyone has drawn this one: a hash, a table, a cache. It's still asked at every level, because the grade is on the three places where it is not simple."])

S(plain("Before you watch", "What this video assumes, and what it explains", cards(
  ("blu", "Assumed: you know these", "C4 diagrams (context, container, component) · SQL primary keys and transactions · a cache-aside read · Kafka basics · what a CDN does · back-of-the-envelope arithmetic."),
  ("grn", "Explained here, before it is used", "<b>Short codes in base 62</b> and how full a code space gets, and <b>an HTTP redirect</b>: who may keep the answer. Three slides at the end of this chapter. For more depth, the theory chapter <i>Short codes and redirects</i> (<code>theory/13-short-codes-and-redirects.md</code>)."))), [
 "C: Before we start, what this video assumes.", P,
 "C: You should know C4 diagrams, SQL primary keys and transactions, a cache-aside read, the basics of Kafka, what a CDN does, and back-of-the-envelope arithmetic. Those aren't explained here.", P,
 "C: Two things are explained, because the numbers and the first design lean on them: how short codes are built from sixty-two characters, and how full that space gets; and what an HTTP redirect says on the wire, and who is allowed to keep it. Three slides at the end of this chapter. The theory chapter on short codes and redirects goes deeper."])

qs("Interviewer · the prompt", "“Design a URL shortener: a long URL goes in, a short link comes out, and anyone who opens the short link is redirected.”", [
 "I: Design a URL shortener. A long URL goes in, a short link comes out, and anyone who opens the short link is redirected.", "[pause: 1.5]"])

S(dia("Why it is harder than it looks", "Three places where it is not simple", "tension",
      chip=chips("codes", "the redirect", "beside it"), cap="Unique codes without a lock, a redirect that is one memory read, and everything else kept out of its way"), [
 "C: Here is the hook, in one picture. Three places where this is not simple.",
 "C: Codes: two servers must never hand out the same code, and nobody should be able to walk the codes in order. The redirect: one memory read, even when one link takes forty thousand clicks a second. And beside it: counts and takedowns, which must never slow the redirect, and yet a phishing link must die everywhere in five minutes.",
 "C: Caches make the redirect fast. Every cached copy is one more a takedown has to reach. The round is that tension."])

S(plain("Before the design", "What this question grades", table(["Axis", "Weak signal", "Strong signal"], [
  ["<b>Requirements</b>", "“Shorten and redirect”, no numbers", "Read:write ratio, lifetime, aliases, analytics, takedown time asked first"],
  ["<b>Codes</b>", "Hash the URL, keep six characters", "Length from arithmetic; the primary key decides; codes not walkable"],
  ["<b>Hot path</b>", "“Add a cache”", "One viral key: copies in memory, one miss per server"],
  ["<b>Trade-offs</b>", "301 because it is permanent", "301 against 302 as a product decision, with its cost"],
  ["<b>Operations</b>", "CPU and error rate", "Takedown through every copy, timed; probes on the user's path"]], "bt xs sig") +
  grade("The redirect is the product; everything else must stay out of its way.")), [
 "N: What this question grades.", P,
 "N: Requirements: does the candidate ask for the read to write ratio, the lifetime, aliases, analytics and the takedown time before drawing?", P,
 "N: Codes: is the length computed, does the store decide uniqueness, and can anyone walk the codes in order?", P,
 "N: The hot path: what happens when one link goes viral. Adding a cache is not an answer.", P,
 "N: Trade-offs: three-oh-one or three-oh-two, argued as a product decision.", P,
 "N: Operations: a takedown that reaches every copy, and probes that measure what users get.", P,
 "C: And the rule I keep all round: the redirect is the product, and everything else stays out of its way."])

S(plain("Requirements · the scale line", "Four numbers every estimate starts from", '<div class="tiles" style="--n:4">'
  '<div class="tile blue"><b>100 M</b><span>new links a month; 400 a second at peak (bulk API)</span></div>'
  '<div class="tile"><b>10 B</b><span>redirects a month, three regions</span></div>'
  '<div class="tile"><b>12 B</b><span>links in a 10-year plan; kept for ever</span></div>'
  '<div class="tile red"><b>40,000/s</b><span>clicks on one code, when a link goes viral</span></div></div>' +
  line("Size the redirect for one key, not for the average.", "a")), [
 "C: The interviewer gives me the scale, and I write it down first.", P,
 "C: A hundred million new links a month. The bulk API can push creates to four hundred a second at peak.", P,
 "C: Ten billion redirects a month, from three regions.", P,
 "C: Links are kept for ever, so I plan for ten years: twelve billion links.", P,
 "C: And the peak that matters: one link goes viral, and forty thousand clicks a second arrive for one code.", P,
 "C: So I size the redirect for one key, not for the average."])

def clar(n, q, a, ask, ans, so):
    S(f'<div class="who">Clarifying question {n} of 6</div><div class="qq">{q}</div><div class="ans">{a}</div>',
      ["C: " + ask, P, "I: " + ans, "C: " + so], cls="qs")

clar(1, "How many links, and how many clicks?", "100 million new links a month; 10 billion redirects.",
     "How many new links, and how many clicks?", "A hundred million new links a month. Ten billion redirects.",
     "A hundred reads for every write. This is a read path with a write path attached.")
clar(2, "How long does a link live?", "For ever by default; an optional expiry date.",
     "How long does a link live?", "For ever, by default. The creator can set an expiry date.",
     "Then nothing is ever freed: ten years is twelve billion codes, and that sets the length.")
clar(3, "Custom aliases?", "Yes, for paying users, first come first served.",
     "Can people choose their own alias?", "Yes, paying users, first come first served.",
     "Two customers can ask for the same alias in the same millisecond, so something must decide, exactly once.")
clar(4, "What analytics?", "Clicks per link, per day and per country. Not billed today.",
     "What analytics do owners see?", "Clicks per link, by day and by country, within minutes. Not billed today. Product may bill per click later.",
     "Not billed means a small, stated loss is allowed. I'll say when that changes.")
clar(5, "Abuse?", "A reported phishing link must be dead everywhere within five minutes.",
     "What about phishing and malware?", "Legal wants a reported link dead everywhere within five minutes.",
     "Everywhere includes every cache I'm about to add. Every copy of an answer becomes a liability.")
clar(6, "Who calls us, and from where?", "Browsers worldwide; an API for bulk creates; three regions.",
     "Who calls us, and from where?", "Browsers all over the world, and integrators creating links in bulk through an API. Three regions.",
     "So redirects must be answered in the user's region, and creates must not depend on one region being up.")

S(plain("Requirements · functional", "Four things the system must do", cards(
  ("", "FR1 · Create", "Long URL in, short link out; optional alias and expiry; a retried request gets the same code."),
  ("grn", "FR2 · Redirect", "A code gets a redirect to its URL, or not found, or gone."),
  ("amb", "FR3 · Count", "Clicks per link, per day and per country, for the owner, within minutes."),
  ("red", "FR4 · Withdraw", "An owner deletes, or trust and safety blocks; it stops everywhere within five minutes."))), [
 "C: Four functional requirements.", P,
 "C: One, create: a long URL in, a short link out, with an optional alias and expiry. A retried request gets the same code back, not a second link.", P,
 "C: Two, redirect: a request for a code gets a redirect to its URL, or not found, or gone.", P,
 "C: Three, count: clicks per link, per day and per country, shown to the owner within minutes.", P,
 "C: Four, withdraw: an owner deletes a link, or trust and safety blocks it, and it stops everywhere within five minutes."])

S(plain("Requirements · non-functional", "The numbers, and what each is for", '<p class="chips">all initial targets, not measurements</p><div class="tiles" style="--n:4">'
  '<div class="tile blue"><b>&lt; 20 ms</b><span>redirect p99 at the server; 99.99 %</span></div>'
  '<div class="tile"><b>&lt; 200 ms</b><span>create p99; 99.9 %</span></div>'
  '<div class="tile red"><b>≤ 5 min</b><span>a takedown, everywhere</span></div>'
  '<div class="tile"><b>minutes</b><span>counts may lag; a stated, measured loss</span></div></div>' +
  line("Codes as short as the arithmetic allows.", "a")), [
 "C: The numbers, as initial targets.", P,
 "C: A redirect under twenty milliseconds at the ninety-ninth percentile, measured at the server, with four nines.", P,
 "C: A create under two hundred milliseconds, three nines. The owner can wait; the clicker can't.", P,
 "C: A takedown everywhere within five minutes.", P,
 "C: Counts may lag by minutes, and may lose a small, stated fraction of clicks, until clicks are billed.", P,
 "C: And codes as short as the arithmetic allows."])

S(plain("Requirements · properties", "What must never happen, and what must eventually happen", cards(
  ("red", pid("S1"), "Two different links never get the same code."),
  ("red", pid("S2"), "Nobody can list links by walking codes in order."),
  ("red", pid("S3"), "No layer answers a withdrawn code after 5 min."),
  ("grn", pid("L1"), "A create never waits for another create."),
  ("grn", pid("L2"), "A live code redirects within 20 ms, even when viral."),
  ("grn", pid("L3"), "Every click is counted, with a stated loss."), cols=3)), [
 "C: As properties, so every fix can say which one it protects. Safety first.", P,
 f"V: {ps('S1')}: two different links never get the same code.", P,
 f"V: {ps('S2')}: nobody can list our links by walking the codes in order.", P,
 f"V: {ps('S3')}: no layer answers a withdrawn code after five minutes.", P,
 f"C: Liveness. {ps('L1')}: a create never waits for another create.", P,
 f"C: {ps('L2')}: a live code redirects within twenty milliseconds, even when it's viral.", P,
 f"C: {ps('L3')}: every click is eventually counted, with a loss we state and measure."])

S(plain("Requirements · scope", "In, and out on purpose", cards(
  ("grn", "In scope", "Create, redirect, aliases, expiry, counts by day and country, takedowns, a bulk API with a rate limit per key."),
  ("red", "Out, on purpose", "The malware classifier (a service we call). Accounts and billing. QR codes. Editing a link's target.")) +
  line("Editing a target is a takedown plus a create: it moves every cache problem, so I keep it out.", "")), [
 P, "C: In scope: create, redirect, aliases, expiry, counts by day and country, takedowns, and a bulk API with a rate limit per key.", P,
 "C: Out, on purpose: the malware classifier, which is a service we call; accounts and billing; QR codes, which are a picture of the same link; and editing a link's target.", P,
 "C: One I'd say aloud: editing a target. It has the same problem as a takedown, every cached copy must change, plus a create. I keep it out and say so."])

stage("C4 level 1 · system context", "The shortener in its context, one box for now", "c4-context", [
 "C: Before any boxes inside it, the system in its context. I draw this first, in every round.", P,
 "C: People clicking short links, from browsers anywhere, over HTTPS.", P,
 "C: In the middle, the URL shortener, one box for now.", P,
 "C: The browser then follows the Location header to the destination site on its own. We never proxy the page.", P,
 "C: Owners create and withdraw links, and trust and safety blocks them, over HTTPS.", P,
 "C: We call a URL classifier to check known-bad URLs.", P,
 "C: And a data warehouse takes a daily click export, as a batch. That's the one asynchronous boundary in the picture; everything else is a request."],
 cap="C4 system context: who clicks, who creates, and the systems beside us")

# ── Background: what the numbers and V1 lean on (sources: RFC 9110, HTTP semantics, for 301, 302 and Location;
#    RFC 9111, HTTP caching, for Cache-Control; the base-62 arithmetic is ours) ──
stage("Background · codes 1 of 3", "62 characters, and how full the space gets", "codespace", [
 "C: Before the numbers, the background this design leans on. First, the codes.", P,
 "C: A short code uses lower case, upper case and digits: sixty-two characters per position, in a space that grows by sixty-two times per character. The axis is logarithmic.", P,
 "C: Twelve billion links over the ten-year plan. That's the number to place.", P,
 "C: Six characters give fifty-seven billion codes. Twelve billion links would fill twenty-one percent of it.", P,
 "C: Seven characters give three and a half trillion. The same links fill a third of one percent.", P,
 "C: And here's why how full matters: a code drawn at random collides with an existing one with exactly that probability. One draw in five at six characters; one in three hundred at seven."],
 cap="Base 62: six characters against seven, and how full each gets with twelve billion links")

stage("Background · codes 2 of 3", "A redirect on the wire, and who may keep it", "redirect-wire", [
 "C: Second, the redirect itself, as HTTP defines it in its semantics and caching standards.", P,
 "C: The browser sends an ordinary GET with the code. That's all it knows.", P,
 "C: We answer three-oh-two, Found. A three-oh-two means: ask me again next time. A three-oh-one means: this moved for ever, and the browser may never ask again.", P,
 "C: The Location header carries the long URL, and the browser goes there on its own.", P,
 "C: Cache-Control says who may keep this answer, and for how long. Private, max-age zero: nobody but the browser, and not even it.", P,
 "C: So four places can hold an answer: the browser, an edge cache, our servers, and the store. Each copy closer to the user is faster, and one more copy to take back."],
 cap="An HTTP redirect: GET, 302 or 301, Location, and Cache-Control deciding who keeps it")

S(plain("Background · codes 3 of 3", "The words this video uses, and where", table(["Term", "Meaning", "Used in"], [
  ["<b>code</b>", "the 7 characters after the slash: the key of everything", "chapter 2; V1"],
  ["<b>alias</b>", "a code the owner chose: <code>spring-sale</code>", "chapter 3"],
  ["<b>hot key</b>", "one key with a share of traffic no single node can carry", "chapter 2; challenge 1"],
  ["<b>single flight</b>", "concurrent misses for one key share one lookup", "challenge 1"],
  ["<b>surrogate key</b>", "a tag on edge copies, so one purge finds them all", "challenge 2; challenge 4"],
  ["<b>range lease</b>", "a server reserves 1,000 IDs at once", "challenge 5"]], "bt sm")), [
 "C: Six words, so nothing later is new vocabulary.", P,
 "C: A code: the seven characters after the slash, and the key of everything.", P,
 "C: An alias: a code the owner chose.", P,
 "C: A hot key: one key with more traffic than any single node can carry.", P,
 "C: Single flight: when many requests miss the same key at once, they share one lookup.", P,
 "C: A surrogate key: a tag on the edge's copies, so one purge call finds them all.", P,
 "C: And a range lease: a server reserves a thousand I-Ds at once, so it doesn't ask for each one.",
 "N: These are background. Which of them the design needs, and when, is the round. That is derived, not assumed."])

key("The core", [
 "<b>A code generator</b> that never collides and never counts out loud",
 "<b>A redirect</b> that is one memory read, even for one viral link",
 "<b>A side path</b> for counting and withdrawal that never stands in front of it"], [
 "V: The core is three things.", P,
 "V: A code generator that never collides and never counts out loud.", P,
 "V: A redirect that is one memory read, even for one viral link.", P,
 "V: And a side path for counting and withdrawal that never stands in front of the redirect.", "[pause: 0.8]",
 "N: Notice the candidate fixed the scale, the lifetime, the takedown time and the properties before drawing a box inside the system. That is the scoping signal."], heading="URL shortener: system scope and core thesis")
