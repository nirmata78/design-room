from dsl import *
P = "[+]"

# ───────────────────────── 3 · API contracts and the data model, derived (GUIDELINES §3.4, §3.5) ─────────────────────────
chapter(3, "API and data model", 2, "Journeys → contracts → entities → columns, one step at a time", [
 "C: Chapter three. I won't write a finished API and five finished tables. I'll walk each requirement as a journey, let the contract fall out of it, and add each field only when something needs it. Then the entities, their names, and the columns, one group at a time."])

# ═════════ 3.1 · journeys → API ═════════
subchapter("3.1", "Journeys → API", ["N: Three point one: one journey per functional requirement. Watch what is known at each step; that is what decides the contract."])

# ── FR1 · create ──
stage("3.1 · journey for FR1", "An integrator creates a link: what is known, and what isn't", "j-create", [
 "C: FR1 first, because the code is born here. An integrator's bulk job creates a link.", P,
 "C: It sends the long URL, maybe an alias, and an idempotency key, so a retried call doesn't make a second link.", P,
 "C: What does the create service know at this point? The URL, maybe an alias, and who's asking. What it doesn't know is the code.", P,
 "C: So it has to pick one. Seven characters, from chapter two. How it picks is a decision I'll make in two slides.", P,
 "C: It inserts the code and the URL, with the code as the primary key.", P,
 "C: The insert succeeds, because nobody else holds that code.", P,
 "C: And it answers two-oh-one, with the short URL."],
 cap="Journey FR1: the URL is known, the code is not; the store decides whether a code is free")

api_build("3.1 · API for FR1", "POST /v1/links, one field at a time", "POST /v1/links", [
  ("POST /v1/links", ("FR1",)),
  ("Idempotency-Key: 7f3a-91c2", ("FR1",)),
  ('{"url": "https://example.com/spring-sale",', ("FR1",)),
  (' "alias": "spring-sale",', ("FR1", "S1")),
  (' "expiresAt": "2027-06-01T00:00Z"}', ("FR2",)),
  ('201 Created\n{"code": "aZ3kQ9x",\n "shortUrl": "https://sho.rt/aZ3kQ9x"}', ("FR1",)),
  ("409 Conflict   # the alias is taken", ("S1",))], [
 "C: The contract falls out of the journey.", P,
 "C: A POST, answered synchronously with two-oh-one: four hundred creates a second at peak is nothing, and the owner is waiting for the code.", P,
 "C: The idempotency key: FR1 says a retried request gets the same code, and a bulk job will retry.", P,
 "C: The long URL: what FR1 shortens.", P,
 f"C: An optional alias. It's where two owners can collide, so it's tied to {ps('S1')}.", P,
 "C: An optional expiry: FR2 must answer gone after it.", P,
 "C: The response: the code and the full short URL, so the client never builds it.", P,
 "C: And four-oh-nine when the alias is taken: the store's answer, passed straight through."], label="HTTP")

S(plain("3.1 · the field audit", "What the create call does not take, and why I say it out loud", cards(
  ("red", "the owner, in the body", "The authentication token says who is asking; a body field would let one owner create for another."),
  ("red", "a code length", "The length is a property of the space (chapter 2), not of a request."),
  ("red", "title, tags, notes", "No requirement here reads them. A dashboard feature, later."),
  ("red", "a QR code", "Out of scope: a picture of the same short URL, drawn by the client."), cols=2)), [
 "C: The fields I'm leaving out, said aloud, because an interviewer will ask.", P,
 "C: The owner, in the body. The authentication token already says who's asking, and a body field would let one owner create links for another.", P,
 "C: A code length. The length is a property of the space, decided in chapter two, not something a caller chooses.", P,
 "C: Title, tags and notes. No requirement here reads them.", P,
 "C: And a QR code: out of scope, and just a picture of the same short URL.",
 "N: A field with no requirement behind it is a question the interviewer gets to ask you. Cut it first. And the rate limit per key is a header on the response, not a field."])

S(plain("3.1 · how a code is made", "Four ways to pick the seven characters, one picked for V1", table(["Approach", "Unique without coordination", "Walkable?", "Fails when"], [
  ["A · hash of the URL, first 7", "no: a cut hash collides", "no", "two owners shorten one URL and want separate links"],
  ("pick", ["<b>B · random 7, the primary key decides</b>", "yes: retry on conflict", "no", "the space fills: 0.34 % retries at year ten"]),
  ["C · one global counter, base 62", "no: a round trip per create", "<b>yes, in order</b>", "the counter is down, or someone walks it"],
  ["D · counter ranges + a keyed shuffle", "yes: one lease per 1,000", "no", "a second system to run: earned in challenge 5"]], "bt xs mx") +
  line("V1 takes the simplest correct choice; the store, not the application, has the last word.", "a")), [
 f"C: Now the question from the journey: how is the code made? It's {ps('S1')} and {ps('S2')}, and it decides the primary key, so I settle it before version one.", P,
 "C: A, hash the long URL and keep seven characters. A cut hash collides like a random code, so it needs the same retry anyway, and worse: two owners shortening the same URL get the same code, with one owner's expiry and one owner's counts.", P,
 "C: B, which I pick for version one: draw seven random characters and insert. The primary key rejects a code that's taken, and we draw again: one and a half times a second at the peak, from estimate two. Nothing to coordinate, nothing to walk.", P,
 "C: C, one global counter in base sixty-two. Short and never collides, but every create asks one counter, and the codes come out in order: anyone can walk them, and they tell the world how many links we create.", P,
 "C: D, counter ranges with a keyed shuffle: no retries, not walkable, and a second system to run. Nothing in our numbers forces it yet. Challenge five will.", P,
 "V: Version one takes the simplest correct choice, and the store, not the application, has the last word."])

S(plain("3.1 · create, as pseudocode", "Draw, insert, let the key decide",
  pseudo("def create(url, alias, key, owner):\n    if hit := idempotency.get(key, owner):\n        return hit            # a retry: same code\n    for attempt in range(3):\n        code = alias or random_base62(7)\n        ok = insert_if_absent(code, url, owner)\n        if ok:\n            return 201, code\n        if alias:\n            return 409        # taken: owner picks\n    return 503                # 1 in 10 M: page", hl=(2, 6, 10))), [
 "C: As pseudocode, the key lines marked.",
 "C: Line two: a retried request with the same idempotency key gets the code it got the first time.",
 "C: Line six: insert if absent. That one statement is the whole uniqueness story; there is no read before it. Line ten: an alias that's taken is the owner's problem, a four-oh-nine; a random code that's taken just draws again.",
 "C: Three random collisions in a row is about one in ten million at year ten. Worth a page, not a design.",
 "N: The obvious algorithm is decided here, before version one, because the requirements already demand it. A Bloom filter to test whether a code exists is the trap answer: the insert already tells you, and a filter is a second truth to keep in sync."])

# ── FR2 · redirect ──
stage("3.1 · journey for FR2", "A browser knows one thing: the code", "j-redirect", [
 "C: FR2: the redirect, the product itself.", P,
 "C: A browser asks for slash a-Z-3-k-Q-9-x. The code is all it knows.", P,
 "C: The redirect service asks the shared cache, about a millisecond.", P,
 "C: A miss: nobody has clicked this link today.", P,
 "C: So it reads the store by primary key: the URL, the status and the expiry.", P,
 "C: Active, with its URL.", P,
 "C: It fills the cache for an hour, without waiting for that write,", P,
 "C: and answers three-oh-two with the Location. Every later click for the next hour stops at the cache."],
 cap="Journey FR2: cache, then store on a miss, fill the cache, answer 302")

api_build("3.1 · API for FR2", "GET /{code}: a redirect, not a page", "GET /{code}", [
  ("GET /aZ3kQ9x  Host: sho.rt", ("FR2",)),
  ("HTTP/1.1 302 Found", ("FR2", "FR3")),
  ("Location: https://example.com/spring-sale", ("FR2", "browser")),
  ("404 Not Found  ·  410 Gone", ("FR4", "FR2"))], [
 "C: The contract is HTTP itself, because a browser is the client.", P,
 "C: A GET on the code, at the short host.", P,
 "C: Three-oh-two, Found: the browser asks us again next time, which FR3 needs to count and FR4 needs to withdraw. Challenge two argues this choice in full.", P,
 "C: The Location: the one thing the browser needs.", P,
 "C: And the two ways to say no: four-oh-four for a code that never existed or was deleted, four-ten Gone for one that expired or was blocked, so search engines drop it."], label="HTTP")

S(plain("3.1 · what the redirect leaves out", "No page, no cookie, no click ID", cards(
  ("red", "an HTML page", "A page in between costs a round trip and a render; the Location alone is the product."),
  ("red", "a click ID in the URL", "The destination would see it; counting happens on our side."),
  ("red", "a cookie", "No requirement needs to know the clicker; a cookie would make every answer private."), cols=3)), [
 "C: What the redirect response leaves out.", P,
 "C: An HTML page in between. It costs the user a round trip and a render. The Location header alone is the product.", P,
 "C: A click I-D in the destination URL. The destination would see it, and counting happens on our side anyway.", P,
 "C: And a cookie. No requirement needs to know who clicked, and a cookie would make every answer private, which matters when the edge arrives in challenge two."])

# ── FR3 · count ──
stage("3.1 · journey for FR3", "A click becomes a number on the owner's page", "j-count", [
 "C: FR3: counting.", P,
 "C: The click has already been answered.", P,
 "C: In version one, the redirect service then adds one to a row: this link, this day, this country.", P,
 "C: One row per link, per day, per country, in the link store. That's the simplest thing that works, and chapter two already said where it breaks.", P,
 "C: Later the owner asks for November, by day and by country.", P,
 "C: The create service, which serves the owner's API, reads the rows,", P,
 "C: and returns them."],
 cap="Journey FR3 in V1: one row per link, day and country, updated after the answer")

api_build("3.1 · API for FR3", "GET …/stats, one field at a time", "GET stats", [
  ("GET /v1/links/aZ3kQ9x/stats", ("FR3",)),
  ("    ?from=2026-11-01&to=2026-11-30", ("FR3",)),
  ("    &by=day,country", ("FR3", "owner")),
  ("200 OK", ("FR3",)),
  ('{"rows": [{"day": "2026-11-02",', ("FR3", "owner")),
  ('   "country": "DE", "clicks": 1840}]}', ("FR3",))], [
 "C: The contract.", P,
 "C: A GET on the link's stats, synchronous, because the numbers already exist.", P,
 "C: A date range, because FR3 counts by day.", P,
 "C: And the grouping, by day and by country: what the owner's dashboard draws.", P,
 "C: Two hundred.", P,
 "C: Rows, one per day,", P,
 "C: and country, with a count. Nothing per click: no requirement needs individual clicks, and they'd be the largest thing we store."], label="HTTP")

# ── FR4 · withdraw ──
stage("3.1 · journey for FR4", "Trust and safety blocks a phishing link", "j-withdraw", [
 "C: FR4: a takedown. Trust and safety has a report: k-7-P-q-2-m-Z is phishing.", P,
 "C: They post a takedown with the code and a reason.", P,
 "C: The create service, which owns writes to links, sets the status to blocked.", P,
 "C: And deletes the shared cache's copy.", P,
 "C: It answers two hundred.", P,
 "C: The next browser to click", P,
 "C: gets four-ten Gone, with a warning page. In version one that's true at once, because there's only one copy outside the store. Challenge four adds the copies."],
 cap="Journey FR4 in V1: status in the store, one cached copy deleted, 410 from then on")

api_build("3.1 · API for FR4", "Withdraw: an owner's delete and a takedown", "withdraw", [
  ("DELETE /v1/links/aZ3kQ9x", ("FR4",)),
  ("POST /v1/takedowns", ("FR4",)),
  ('{"code": "k7Pq2mZ", "reason": "phishing"}', ("FR4",)),
  ("200 OK", ("FR4",))], [
 "C: Two calls, because two kinds of people withdraw.", P,
 "C: An owner deletes their own link.", P,
 "C: Trust and safety posts a takedown, for anyone's link.", P,
 "C: With the code and a reason: the reason is what an appeal reads.", P,
 "C: And a two hundred. In version one the takedown is complete when it returns. Hold on to that; challenge four changes it."], label="HTTP")

S(plain("3.1 · every interface", "Five contracts, each tagged with what needs it", table(["Interface", "Serves", "The deciding field or choice"], [
  ["<code>POST /v1/links</code>", "FR1", "<code>Idempotency-Key</code>; the store decides: 201 or 409"],
  ["<code>GET /{code}</code>", "FR2", "302 + Location; 404 or 410"],
  ["<code>GET /v1/links/{code}/stats</code>", "FR3", "by day and country"],
  ["<code>DELETE /v1/links/{code}</code>", "FR4", "the owner's own link"],
  ["<code>POST /v1/takedowns</code>", "FR4", "any link, with a reason"]], "bt sm")), [
 "C: Every interface on one slide.", P,
 "C: Create, idempotent, where the store says two-oh-one or four-oh-nine.", P,
 "C: The redirect: three-oh-two and a Location, or four-oh-four, or four-ten.", P,
 "C: Stats, by day and country.", P,
 "C: An owner's delete.", P,
 "C: And a takedown, for any link, with a reason. Five contracts, and every field on them has a requirement behind it."])

# ═════════ 3.2 · entities and names ═════════
subchapter("3.2", "Entities and names", ["N: Three point two: which things the journeys talk about, how they relate, and why each is called what it is."])

stage("3.2 · conceptual model", "Four things, and one name that must be unique", "erd-concept", [
 "C: The things the journeys talked about, identity only.", P,
 "C: An owner, identified by an owner I-D.", P,
 "C: A link, identified by its code. The long URL is just an attribute.", P,
 "C: An owner creates many links; every link has exactly one owner.", P,
 "C: A click, which only exists as a click on a link.", P,
 "C: A link receives many clicks.", P,
 "C: A takedown, which only exists for a link.", P,
 "C: And a link is withdrawn by at most one takedown.", P,
 "C: The cardinality that is the protected property is the one in the note: a code names exactly one link. One URL can have many links, and that's exactly why a hash of the URL can't be the key."],
 cap="Conceptual model (Chen): OWNER creates LINKs; a LINK receives CLICKs and is withdrawn by at most one TAKEDOWN")

S(plain("3.2 · naming and boundaries", "One link, four places it lives", table(["Name", "What it is", "Store", "Truth?"], [
  ["<b>link</b>", "code → URL, owner, dates, status", "PostgreSQL, sharded by code", "<b>yes</b>"],
  ["<b>link_by_owner</b>", "the owner's list, newest first", "PostgreSQL, sharded by owner", "an index"],
  ["<b>daily_count</b>", "clicks per link, day, country", "PostgreSQL in V1", "derived"],
  ["<b>cached_link</b>", "a copy of code → URL, status", "Redis, 1 h", "a copy"]], "bt sm") +
  line("The redirect only ever asks by <code>code</code>; every other way in is a second table, owned by someone else.", "a")), [
 "C: The names, and why each is its own thing.", P,
 "C: Link is the truth: code to URL, with the owner, the dates and the status. Sharded by code, because the code is the only key the redirect ever uses.", P,
 "C: Link by owner: the owner's dashboard lists their links newest first. In a store sharded by code, that question would touch all sixteen shards, so it gets its own table, keyed by owner. It's an index we maintain, not a second truth.", P,
 "C: Daily count: derived from clicks, so it can be rebuilt. In version one it lives in the same store. Challenge three moves it.", P,
 "C: And the cached link: a copy with a lifetime. Copies are what make the redirect fast, and what a takedown has to chase.", P,
 "V: The redirect only ever asks by code. Every other way in is a second table, owned by someone else."])

# ═════════ 3.3 · the physical model, column group by column group ═════════
subchapter("3.3", "The physical model", ["N: Three point three: the same physical model, built a few columns at a time. Each column appears with the reason it exists, and not before."])

stage("3.3 · physical · link and idempotency", "The redirect's row, and the create's memory", "erd-3a", [
 "C: The first step.", P,
 "C: The link table, with the code as primary key: char seven. The key is the uniqueness authority.", P,
 "C: The URL: what the redirect returns.", P,
 "C: The owner and the creation time: FR1's who and when, and what the owner's list will sort by.", P,
 "C: The expiry: FR2 answers four-ten after it.", P,
 "C: And an idempotency table: the key the client sent, the owner, and the code it got. Written in the same transaction as the link, so a retry after a timeout finds the code instead of making a second link."],
 cap="Physical model, step 1: link (the PK decides) and idempotency (same transaction)")

stage("3.3 · physical · status, the owner's list, counts, the copy", "What FR3 and FR4 need, and V1's cache", "erd-3b", [
 "C: The second step, for FR3 and FR4.", P,
 "C: A status on the link: active, deleted or blocked. FR4 is a status change, never a delete of the row, so the audit and an appeal still have it.", P,
 "C: Link by owner, keyed by owner and time: the dashboard's list.", P,
 "C: Daily count, keyed by code, day and country: FR3 in version one.", P,
 "C: And the cached copy in Redis: key link colon code, the URL and status, for an hour, plus or minus ten percent so a batch of links doesn't expire in the same second."],
 cap="Physical model, step 2: status, link_by_owner, daily_count, and the cached copy")

S(plain("3.3 · a create, as SQL", "One statement decides; one transaction remembers",
  code("BEGIN;\nINSERT INTO link (code, url, owner_id,\n                  created_at, expires_at)\nVALUES ('aZ3kQ9x', 'https://…/spring-sale',\n        4411, now(), '2027-06-01')\nON CONFLICT (code) DO NOTHING\nRETURNING code;            -- no row: taken\nINSERT INTO idempotency (key, owner_id, code)\nVALUES ('7f3a-91c2', 4411, 'aZ3kQ9x');\nCOMMIT;", "sql", hl=(6, 7, 8))), [
 "C: The create, as SQL, the key lines marked.",
 "C: Line six: on conflict on the code, do nothing. Line seven: returning the code. If no row comes back, someone else holds it: draw again, or four-oh-nine for an alias. Two concurrent inserts of spring sale can't both succeed; the index decides, inside the database, at commit.",
 "C: Line eight: the idempotency row, in the same transaction. Either both exist or neither does, so a retry either finds its code or creates it once."])

stage("3.3 · the life of one link", "What a link can be, from the FRs alone", "state-link", [
 "C: The lifecycle, with only what the requirements need.", P,
 "C: A link is active, and redirects.", P,
 "C: It can expire:", P,
 "C: when its expiry passes, it answers four-ten.", P,
 "C: It can be deleted:", P,
 "C: by its owner, and then it's a four-oh-four.", P,
 "C: Or it can be blocked:", P,
 "C: by trust and safety, a four-ten with a warning page.",
 "N: Notice what is not here: no in-process cache, no edge, no click log, no allocator. Each of those answers a problem we haven't met yet. They arrive in the challenge that needs them."],
 cap="A link's lifecycle as the requirements define it: active, then expired, deleted or blocked")
