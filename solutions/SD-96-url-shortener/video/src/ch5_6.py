from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])

# ───────────────────────── 5 · when you don't need all this ─────────────────────────
chapter(5, "When you don't need all this", 4, "The simpler design, and the number where it stops being enough", [
 "C: Before the recap: a much smaller design is correct at a smaller scale, and I should say where the line is."])

zoom("Alternate path", "One app, one PostgreSQL", "alt", strip(("fixb", "How it works", "One service creates and redirects, with an in-process cache; random 7-character codes and the primary key; counts by day in the same database; a replica for failover."),
                  ("case", "What it gives up", "One viral link above a few thousand clicks a second; regional creates; counts past a table; takedowns faster than the in-process lifetime.")), [
 "C: The alternate path: no edge, no shared cache, no log, no allocator.", P,
 "C: One link app, marked alternate.", P,
 "C: And one PostgreSQL with a replica.", P,
 "C: Random seven-character codes and the primary key, exactly as chapter three derived; an in-process cache with single flight; counts by day in the same database.", P,
 "C: What it gives up, precisely: a viral link above a few thousand clicks a second, creates in more than one region, counts past what a table holds, and a takedown faster than the in-process lifetime."], cap="The alternate: one app and one PostgreSQL")

key("Alternate · the crossover", [
 "<b>The hot set</b> (estimate 4): 100 GB at our scale; under ~1 M links a month it fits one box's RAM",
 "<b>One link's peak</b> (estimate 5): a few thousand clicks a second fit one app's memory",
 "<b>Below ~1,000 redirects a second</b>, one region, I'd ship this"], [
 "[+]",
 "C: Where is the line? Estimate four: our hot set is a hundred gigabytes. At a hundredth of the scale, a million links a month, it fits in one database's memory.",
 "[+]",
 "C: Estimate five: a viral link at a few thousand clicks a second is still served from one app's memory, with single flight.",
 "[+]",
 "V: Below about a thousand redirects a second, in one region, I'd ship one app and one database, and say out loud the number where I'd switch.", "[pause: 0.8]"], heading="When the simpler design wins")

# ───────────────────────── 6 · recap ─────────────────────────
chapter(6, "Recap", 5, "The final design, the trade-offs, and what comes next", [
 "C: The recap. The final picture with the mechanisms on it, the inside of the two services, the data model, the stack against its rivals, and the mistakes that cost most."])

stage("Recap · the final container view", "Where each mechanism ended up", "recap", [
 "C: Version five, the final design: the same picture as version one, with five boxes more. The mechanisms go on it one at a time.", P,
 "C: The create service makes codes from ranges, shuffled with a key.", P,
 "C: The allocator hands out those ranges.", P,
 "C: The edge keeps hot links for sixty seconds, and can be purged.", P,
 "C: The link store's primary key decides every code.", P,
 "C: The event log carries clicks and invalidations.", P,
 "C: Click stats count per minute.", P,
 "C: The prober creates, follows and blocks, from every region.", P,
 "C: The redirect service answers from memory, with single flight.", P,
 "C: And the shared cache sits behind it, cache-aside, least-frequently-used."], vtag="V5", cap="The final design with its mechanisms")

stage("Recap · inside the redirect service", "The components a challenge changed", "recap-redirect", [
 "C: One level down, inside the redirect service.", P,
 "C: The resolver coalesces misses: single flight.", P,
 "C: The in-process cache keeps sixty seconds, admitting by frequency.", P,
 "C: The cache client gives up after two milliseconds.", P,
 "C: The click emitter writes after the answer.", P,
 "C: And the listener drops a withdrawn code at once."],
 cap="C4 component view of the redirect service, with the mechanism each component carries")

stage("Recap · inside the create service", "The components a challenge changed", "recap-create", [
 "C: And inside the create service.", P,
 "C: The API handler is idempotent.", P,
 "C: The code generator shuffles with a key.", P,
 "C: The range holder leases a thousand at a time.", P,
 "C: The store writer lets the primary key decide.", P,
 "C: And the takedown handler writes the status, publishes the event and purges the edge."],
 cap="C4 component view of the create service, with the mechanism each component carries")

stage("Recap · the whole data model", "Every table, and the challenge that added it", "erd-physical", [
 "C: The whole physical model, once. The link table with its primary key, the idempotency table, the owner's list and the daily counts came from chapter three. The cached copy came with version one. The local entry with challenge one, the permanent flag with challenge two, the click event with challenge three, the takedown with challenge four, and the range lease with challenge five. No column arrived before the problem that needed it."],
 cap="The physical model, whole: chapter 3's tables and each challenge's delta")

S(plain("Recap · the trade-offs", "The stack, against its rivals", table(["Container", "Choice", "Rejected", "The deciding reason"], ST.summary(), "bt xs mx") +
  grade("Naming a product is not the signal. Naming the property that rules out its rival is.")), ST.summary_say() + [P,
 "N: Naming a product is not the signal. Naming the property that rules out its rival is."])

S(plain("Recap · the mistakes", "What costs most in this round", table(["Mistake", "Instead"], [
  ["Hash the URL and keep six characters", "length from arithmetic; the primary key decides"],
  ["Check, then insert", "insert if absent; 409 for an alias"],
  ["“Add a cache” for a viral link", "a copy in every server's memory; single flight"],
  ["301 by default", "302; the edge for 60 s with a purge; 301 on request"],
  ["A counter update per click", "after the answer: a log, counted per minute"],
  ["A takedown that writes only the row", "status, event, purge; lifetimes that sum"]], "bt sm")), [
 "N: The mistakes that cost most in this round.", P,
 "N: Hashing the URL and keeping six characters. Instead, the length from arithmetic, and the primary key decides.", P,
 "N: Check, then insert. Instead, insert if absent, and a four-oh-nine for an alias.", P,
 "N: Add a cache, for a viral link. Instead, a copy in every server's memory, and single flight.", P,
 "N: Three-oh-one by default. Instead, three-oh-two, the edge for sixty seconds with a purge, and three-oh-one on request.", P,
 "N: A counter update per click. Instead, after the answer, a log, counted per minute.", P,
 "N: And a takedown that writes only the row. Instead, status, event and purge, with lifetimes that sum to under five minutes."])

followups([
  ("Let owners edit a link's target", "a takedown plus a create: every copy"),
  ("Private links to documents", "not a short code: a long token, or a login"),
  ("A custom domain per customer", "host → tenant at the edge; same code space"),
  ("Clicks become billed", "challenge 3's push: IDs, durable buffer, dedup"),
  ("Two teams, one quarter", "links and redirect · clicks and trust"),
  ("Build or buy?", "buy the CDN and the classifier; build the rest")], [
 "C: The follow-up questions an interviewer asks next, and where I'd start.", P,
 "C: Letting owners edit a link's target: that's a takedown plus a create, through every copy, so it inherits challenge four.", P,
 "C: Private links to documents: a seven-character code is not a secret. Use a long random token, or a login.", P,
 "C: A custom domain per customer: map the host to a tenant at the edge; the code space stays shared.", P,
 "C: Billed clicks: challenge three's push, event I-Ds, a durable buffer and de-duplication.", P,
 "C: Two teams, one quarter, at the manager layer: links and the redirect on one side, clicks and trust on the other. The contract between them is the click event and the invalidation event.", P,
 "C: And build or buy: buy the CDN and the URL classifier. A shortener product is a fine answer if the business isn't the shortener; build the rest when it is."])

key("The close", [
 "<b>The redirect is the product</b>: one memory read, nothing waits",
 "<b>Codes are unique</b> because the store or a range decides, and <b>unwalkable</b> because a key shuffles them",
 "<b>Everything else lives beside it</b>, with a number on how late it may be"], [
 "V: A URL shortener is a read path with a write path attached.", P,
 "V: The redirect is the product, so it's one memory read, and nothing waits on anything else.", P,
 "V: Codes are unique because the store, or a range, decides, and unwalkable because a key shuffles them.", P,
 "V: And everything else, counting, takedowns, the edge, lives beside the redirect, with a number on how late it may be.", "[pause: 1.0]",
 "C: Thanks for watching. The written design, generated from this same script, is linked below."], heading="A read path with a write path attached")
