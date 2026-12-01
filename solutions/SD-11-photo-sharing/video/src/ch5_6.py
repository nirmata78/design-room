from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])

# ───────────────────────── 5 · when you don't need all this ─────────────────────────
chapter(5, "When you don't need all this", 4, "The simpler design, and the number where it stops being enough", [
 "C: Before the recap: a much smaller design is correct at a smaller scale, and I should say where the line is."])

zoom("Alternate path", "One server takes the photo and resizes it", "alt", strip(("fixb", "How it works", "The app POSTs the photo to one service; it resizes in the request with libvips, writes the original and four sizes to a bucket, and a row to one PostgreSQL primary. A CDN sits in front of the bucket."),
                  ("case", "What it gives up", "A held connection per upload; no resume; a resize failure fails the post; no lanes; delete still needs the purge.")), [
 "C: The alternate path: no session dance, no event log, no worker fleet, no origin.", P,
 "C: One photo server, marked alternate.", P,
 "C: The app POSTs the photo to it. It resizes in the request with libvips, writes the original and four sizes to a bucket, and a row to one PostgreSQL primary. A CDN sits in front of the bucket.", P,
 "C: What it gives up, precisely: every upload holds a connection for its whole transfer, there's no resume, a resize failure fails the post, and there are no lanes. And delete still needs the purge: that part never goes away."], cap="The alternate: one server takes the bytes and resizes inline")

key("Alternate · the crossover", [
 "<b>Held connections</b>: 50 uploads/s × 12 s = <code>600</code> at once, 1.2 Gbps, 30 cores",
 "<b>One server tier is enough</b> below ~50 uploads a second, about 4 M a day",
 "<b>We peak at 3,500/s</b>: seventy times past it"], [
 "[+]",
 "C: Where is the line? Fifty uploads a second, each held for twelve seconds, is six hundred connections, a gigabit and a bit of bytes, and thirty cores of resizing. A couple of ordinary servers.",
 "[+]",
 "V: Below about fifty uploads a second, about four million photos a day, I'd ship the one-server version,", "[+]",
 "V: and say out loud the number where I'd switch. We peak at three and a half thousand: seventy times past it.", "[pause: 0.8]"], heading="When the simpler design wins")

# ───────────────────────── 6 · recap ─────────────────────────
chapter(6, "Recap", 5, "The final design, the trade-offs, and what comes next", [
 "C: The recap. The final picture with the mechanisms on it, the inside of the API and the origin, the stack against its rivals, and the mistakes that cost most."])

stage("Recap · the final container view", "Where each mechanism ended up", "recap", [
 "C: Version four, the final design: the same picture as version one, with four boxes more. The mechanisms go on it one at a time.", P,
 "C: The photo API: idempotent sessions and an outbox.", P,
 "C: The metadata store, sharded by owner, with IDs that name their shard.", P,
 "C: Media events in two lanes.", P,
 "C: The object store, with storage classes by age.", P,
 "C: The image workers, which publish only when the sizes are ready.", P,
 "C: The CDN, with immutable URLs and a purge key per photo.", P,
 "C: The image origin, which resizes on a miss and refuses a tombstone.", P,
 "C: And the prober: canaries, and beacons from the devices."], vtag="V4", cap="The final design with its mechanisms")

stage("Recap · inside the photo API", "Where every upload becomes exactly one photo", "recap-api", [
 "C: One level down, inside the photo API. The same components, each with what it ended up doing.", P,
 "C: Upload sessions are unique on the client's key.", P,
 "C: The URL signer scopes each URL to one object, one type, a size and an expiry.", P,
 "C: The finalizer commits only from pending.", P,
 "C: The size tracker publishes only when the photo is ready.", P,
 "C: And the outbox relay publishes what was committed, at least once."],
 cap="C4 component view of the photo API, with the mechanism each component carries")

stage("Recap · inside the image origin", "Where the edge can be told no", "recap-origin", [
 "C: And inside the image origin, the CDN's only way in.", P,
 "C: The verifier checks the token in the URL.", P,
 "C: The access check refuses a tombstone.", P,
 "C: The resizer makes a missing size on a miss.", P,
 "C: And the purger purges every size by one key."],
 cap="C4 component view of the image origin, with the mechanism each component carries")

S(plain("Recap · the trade-offs", "The stack, against its rivals", table(["Container", "Choice", "Rejected", "The deciding reason"], ST.summary(), "bt xs mx")), ST.summary_say() + [
 "N: Naming a product is not the signal. Naming the property that rules out its rival is. Interviewers go one level down on whichever box you name, so name only what you can defend."])

S(plain("Recap · the mistakes", "What costs most in this round", table(["Mistake", "Instead"], [
  ["Uploading the bytes through the API", "a signed, resumable upload straight to the object store"],
  ["Resizing inside the request", "sizes off a log, published when ready"],
  ["Serving the original", "sizes per screen, from the CDN"],
  ["A retry that posts twice", "a key from the phone; one session; finalize from pending"],
  ["One storage class, forever", "originals cold at 30 days; the bill drives formats"],
  ["Delete that removes a row", "a tombstone, a purge by key, an origin that refuses"]], "bt sm")), [
 "N: The mistakes that cost most in this round.", P,
 "N: Uploading the bytes through the API. Instead, a signed, resumable upload straight to the object store.", P,
 "N: Resizing inside the request. Instead, sizes made off a log, and published when ready.", P,
 "N: Serving the original. Instead, sizes per screen, from the CDN.", P,
 "N: A retry that posts twice. Instead, a key minted on the phone, one session per key, and a finalize that commits once.", P,
 "N: One storage class, forever. Instead, originals cold at thirty days, and a bill that decides formats.", P,
 "N: And a delete that removes a row. Instead, a tombstone, a purge by key, and an origin that refuses."])

followups([
  ("Short videos: what changes?", "the same session, log and CDN; a bitrate ladder of segments; bytes × 10"),
  ("A second region, and data residency", "originals in the owner's region; metadata homed with the shard; the CDN global"),
  ("Deduplicate identical images across users?", "refcounted blobs by hash: little saved for photos, and a privacy side channel"),
  ("A moderation takedown", "the delete path, plus a legal hold that keeps the bytes out of the purge"),
  ("Week one, at the manager layer", "sessions, the outbox, the fast lane and the CDN; tiering in month two; three team seams")], [
 "C: The follow-ups an interviewer asks next, and where I'd start.", P,
 "C: Short videos: the same session, log and CDN, with a bitrate ladder in segments.", P,
 "C: A second region: originals in the owner's region, the CDN global.", P,
 "C: Deduplication across users: little saved, and it leaks who has what.", P,
 "C: A takedown: the delete path, plus a legal hold.", P,
 "C: And week one at the manager layer: sessions, outbox, fast lane and CDN first, tiering in month two, and three team seams: upload, media pipeline, delivery."])

key("The close", [
 "<b>Bytes and facts travel separately</b>",
 "<b>Our servers sign, record and decide</b>; they never carry a byte",
 "<b>Then the bill shapes the rest</b>: sizes, classes, formats"], [
 "V: Bytes and facts travel separately.", P,
 "V: The bytes go from the phone to object storage and out through the CDN, and never through a server of ours.", P,
 "V: Our services only sign, record and decide.", P,
 "V: Then the bill, not the traffic, shapes the rest.", "[pause: 1.0]",
 "C: Thanks for watching. The written design, generated from this same script, is linked below."], heading="Photo sharing: move bytes cheaply, keep the facts exact")
