from dsl import *
P = "[+]"

title_slide("SD-11 · Staff reference solution", "Photo &amp; video sharing:<br>upload, store, serve worldwide",
  ["100 M photos/day", "3 MB each", "1,000 views per photo", "kept forever"], "A system design round, driven by an interviewer's challenges · L6 / L7", [
 "N: S-D eleven. Design a photo-sharing service, at Staff level.", "[pause: 1.2]"])

# ───────────────────────── 1 · prompt, clarifying questions, C4 context ─────────────────────────
chapter(1, "Prompt, questions and context", 0, "Move bytes cheaply; keep the facts exact", [
 "C: Photo sharing sounds like a file upload and a web page. It's asked everywhere because the first answer usually routes three megabytes through an API server, and every number gets worse from there."])

qs("Interviewer · the prompt", "“Design a photo-sharing service: upload, storage, and serving to a global audience.”", [
 "I: Design a photo-sharing service: upload, storage, and serving to a global audience.", "[pause: 1.5]"])

S(dia("Why it is harder than it looks", "One photo: in once, kept forever, out a thousand times", "hook",
      chip=chips("3 MB in", "3.5 MB kept", "~100 MB out"), cap="One photo over its life: the bytes dwarf the facts"), [
 "C: Here is the hook, as one picture: one photo, over its life.",
 "C: It comes in once, three megabytes from a phone. It is kept forever, about three and a half megabytes with its smaller sizes. And it goes out about a thousand times, a hundred megabytes in all, mostly as small sizes.",
 "C: The facts about it fit in a kilobyte. The whole design keeps the two apart: bytes on a path built for bytes, facts on a path built for facts."])

S(plain("Before the design", "What this question grades", table(["Axis", "Weak signal", "Strong signal"], [
  ["<b>Requirements</b>", "“Users upload photos”, nothing on time or privacy", "Asks how soon a photo is visible, on what networks, and what delete must mean"],
  ["<b>Correctness</b>", "A retry posts twice; delete removes a row", "Idempotent upload sessions; a delete that stops the edge serving it"],
  ["<b>Trade-offs</b>", "“Use a bucket and a CDN”", "Precomputed against on-demand sizes; hit ratio against revocability"],
  ["<b>Depth</b>", "Stops at the boxes", "Signed resumable URLs, an outbox, lanes, tombstones, purge by key"],
  ["<b>Cost and operations</b>", "No number for storage", "The storage and egress lines, storage classes, the image the user actually saw"]], "bt xs sig") +
  grade("Trace the bytes. Which of your boxes does the 3 MB pass through?")), [
 "N: What this question grades.", P,
 "N: Requirements: how soon a photo must be visible, on what networks, and what delete has to mean.", P,
 "N: Correctness: a retried upload is not a second photo, and a delete stops the edge from serving it.", P,
 "N: Trade-offs: sizes made ahead of time against sizes made on demand, and a cache's hit ratio against your ability to take something back.", P,
 "N: Depth: signed resumable uploads, an outbox, work lanes, tombstones and purges, not just a bucket and a CDN.", P,
 "N: Cost and operations: a number for storage, and a way to know what image the user actually saw.", P,
 "C: And the question I'll keep asking myself all round: trace the bytes. Which of my boxes does the three megabytes pass through?"])

S(plain("Requirements · the scale line", "Three numbers every estimate starts from", '<div class="tiles" style="--n:3">'
  '<div class="tile blue"><b>3 B · 3 T</b><span>photos uploaded · images viewed a month</span></div>'
  '<div class="tile"><b>Forever</b><span>3 MB originals: 9 PB a month, never expired</span></div>'
  '<div class="tile red"><b>3 × · 10 ×</b><span>evening peak · New Year\'s Eve, for an hour</span></div></div>' +
  line("Size the byte paths for the peak; size the storage for the years.", "a")), [
 "C: The interviewer gives me the scale, and I write it down first.", P,
 "C: Three billion photos uploaded a month, a hundred million a day. And reads are a thousand times that: three trillion image views a month.", P,
 "C: Each original is about three megabytes, so nine petabytes of originals a month. And retention is forever: nothing expires unless the user deletes it.", P,
 "C: The peak: three times the average in the evening, and on New Year's Eve, ten times the uploads for an hour.", P,
 "C: So two different sizings: the byte paths for the peak, the storage for the years."])

def clar(n, q, a, ask, ans, so):
    S(f'<div class="who">Clarifying question {n} of 5</div><div class="qq">{q}</div><div class="ans">{a}</div>',
      ["C: " + ask, P, "I: " + ans, "C: " + so], cls="qs")

clar(1, "What is in scope?", "Upload, store and serve photos. The feed, comments and search are other teams.",
     "What is in scope: the feed as well, or the media itself?", "Upload, store and serve the photos. The feed, comments and search belong to other teams.",
     "So my system publishes facts that a feed consumes. I'll treat the feed as a customer of an event, not a box I design.")
clar(2, "How soon must a photo be viewable?", "The uploader sees it at once. Followers, within a few seconds.",
     "How soon after posting must a photo be viewable?", "The uploader sees it at once. Followers within a few seconds.",
     "At once for the uploader can be the phone's own copy. A few seconds for everyone else is my budget to make the sizes.")
clar(3, "What networks do uploads come from?", "Mostly phones on mobile networks. Uploads drop halfway and get retried.",
     "What do uploads come from?", "Mostly phones, on mobile networks. Uploads drop halfway, and the app retries.",
     "Then an upload has to resume, not restart, and a retry must never become a second post.")
clar(4, "What does delete mean?", "Private accounts exist. A deleted photo stops being served within minutes; its bytes are gone within 30 days.",
     "What must delete mean, and are there private photos?", "Private accounts exist. A deleted photo must stop being served within minutes, and its bytes must be gone within thirty days.",
     "That's the hard one: a CDN is built to keep serving. I'll need a way to take a photo back from the edge.")
clar(5, "And videos?", "Photos first. Short videos come later, on the same pipeline.",
     "Videos too?", "Photos first. Short videos later, on the same pipeline.",
     "Then I'll keep the pipeline media-shaped, and treat video as a follow-up: more bytes, the same seams.")

S(plain("Requirements · functional", "Four things the system must do", cards(
  ("", "FR1 · Upload", "Accept a photo and caption; acknowledge once durable; a retry changes nothing."),
  ("grn", "FR2 · View", "Serve any photo in the size the screen needs, worldwide."),
  ("amb", "FR3 · List", "A user's photos, newest first: the profile grid."),
  ("red", "FR4 · Delete", "Delete or make private; unserved within 10 minutes."))), [
 "C: Four functional requirements.", P,
 "C: One, upload: accept a photo with its caption, acknowledge it only once it is durable, and a retry changes nothing.", P,
 "C: Two, view: serve any photo in the size the screen needs, anywhere in the world.", P,
 "C: Three, list: a user's photos, newest first. The profile grid, and it shapes how I partition the facts.", P,
 "C: Four, delete: delete a photo or make it private, and stop serving it within ten minutes."])

S(plain("Requirements · non-functional", "The numbers, and what each is for", '<p class="chips">all initial targets, not measurements</p><div class="tiles" style="--n:4">'
  '<div class="tile blue"><b>3,500/s</b><span>uploads at peak; 11,600/s for an hour</span></div>'
  '<div class="tile blue"><b>5 s</b><span>visible to followers after finalize, p99</span></div>'
  '<div class="tile"><b>200 ms</b><span>first byte of an image, p99, worldwide</span></div>'
  '<div class="tile red"><b>11 nines</b><span>for an acknowledged original</span></div></div>' +
  line("A delete is unserved within 10 minutes; its bytes are gone within 30 days.", "a")), [
 "C: The numbers, and they are initial targets.", P,
 "C: Three and a half thousand uploads a second at the evening peak, and eleven thousand six hundred for an hour on New Year's Eve.", P,
 "C: Visible to followers within five seconds of the upload finishing, at the ninety-ninth percentile.", P,
 "C: The first byte of an image within two hundred milliseconds, anywhere. Views at four nines, uploads at three.", P,
 "C: And eleven nines of durability for an original we have acknowledged. That one is a promise to a person about their photos.", P,
 "C: Delete: unserved within ten minutes, the bytes gone within thirty days."])

S(plain("Requirements · properties", "What must never happen, and what must eventually happen", cards(
  ("red", pid("S1"), "An acknowledged photo is never lost."),
  ("red", pid("S2"), "A retried upload never creates a second photo."),
  ("red", pid("S3"), "A deleted or private photo is not served to anyone who may not see it, beyond 10 minutes."),
  ("grn", pid("L1"), "Every acknowledged photo is viewable in every size within 5 s."),
  ("grn", pid("L2"), "Every view of a photo that exists returns an image, never an error."), cols=3)), [
 "C: As properties, so every fix can say which one it protects. Safety first.", P,
 f"V: {ps('S1')}: an acknowledged photo is never lost.", P,
 f"V: {ps('S2')}: a retried upload never creates a second photo.", P,
 f"V: {ps('S3')}: a deleted or private photo is not served to anyone who may not see it, for longer than ten minutes.", P,
 f"C: Liveness. {ps('L1')}: every acknowledged photo is viewable, in every size, within five seconds.", P,
 f"C: {ps('L2')}: every view of a photo that exists returns an image. Perhaps a smaller one, never a broken one."])

S(plain("Requirements · scope", "In, and out on purpose", cards(
  ("grn", "In scope", "Upload sessions, storage, sizes and formats, serving through the edge, listing, delete and privacy, storage cost, monitoring."),
  ("red", "Out, on purpose", "Feed ranking and fan-out. Comments and likes. Search. The moderation models. Ads. Video transcoding, for now.")) +
  line("The feed is a consumer of one event: <code>photo.published</code>.", "")), [
 P, "C: In scope: upload sessions, storage, the sizes and formats, serving through the edge, listing, delete and privacy, what it all costs, and how we watch it.", P,
 "C: Out, on purpose: feed ranking and fan-out, comments and likes, search, the moderation models, ads, and video transcoding for now.", P,
 "C: One of those I'd say aloud: the feed is a consumer of one event, photo published. That event is the contract between my system and theirs."])

stage("C4 level 1 · system context", "The system in its context, before any boxes inside it", "c4-context", [
 "C: Before any boxes inside it, the system in its context.", P,
 "C: The uploader, on a phone. Everything they send is over HTTPS, and most of it is bytes.", P,
 "C: In the middle, the system, one box for now: upload, store, serve.", P,
 "C: The viewer: scrolls and opens photos, also over HTTPS, and three orders of magnitude more often than anyone uploads.", P,
 "C: And downstream services, the feed, search and moderation, which consume our photo events from a log. Nothing on the upload path waits for them."],
 cap="C4 system context: who uploads, who views, and who consumes the events")

key("The core", [
 "<b>A byte path</b> that never touches our servers: phone → object store → CDN",
 "<b>A fact path</b> that is idempotent and transactional: sessions, rows, an outbox",
 "<b>Sizes made asynchronously</b>, served from the edge, kept by age"], [
 "V: The core is three things.", P,
 "V: A byte path that never touches our servers: from the phone to object storage, and out through the CDN.", P,
 "V: A fact path that is idempotent and transactional.", P,
 "V: And sizes made asynchronously, served from the edge, and stored by age.", "[pause: 0.8]",
 "N: Notice the candidate fixed the scale, asked what delete means and drew the context before any internals. That is the scoping signal."], heading="Photo sharing: the core, in three lines")
