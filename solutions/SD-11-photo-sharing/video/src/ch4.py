from dsl import *
import stack
P = "[+]"
B = lambda x: f'<span class="bad">{x}</span>'
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 6   # challenges

# ───────────────────────── 4 · C4 evolution through interviewer challenges ─────────────────────────
chapter(4, "Design, driven by challenges", 3, "V1 is the C4 container view; every challenge changes it", [
 "C: The design, starting with version one: the simplest correct design. The estimates already decided that bytes go straight to the object store. Then the interviewer breaks it, six times."])

stage("C4 level 2 · containers", "The simplest correct design: bytes and facts apart", "v1", [
 "C: Version one, in the order a photo travels.", P,
 "C: The uploader, on a phone.", P,
 "C: A photo API. It opens an upload session, signs a URL, and finalizes. It never sees a byte of the photo.", P,
 "C: A metadata store: the rows for sessions and photos, sharded by owner.", P,
 "C: An object store, which the phone uploads to directly with the signed URL. It holds the original.", P,
 "C: The viewer, who lists photos through the API.", P,
 "C: And a CDN, which fetches the image from the object store on a miss and caches it near the viewer. Correct, durable, and simple."],
 vtag="V1", cap="V1: the C4 container view: bytes to the object store, facts to the API")

stage("Flow · FR1 and FR2 on V1", "Trace the bytes: they touch two boxes", "flow-v1", [
 "C: The happy path, numbered, once. And I'll trace the bytes as I go.", P,
 "C: One: the phone opens a session with the API and gets a signed URL. A few hundred bytes.", P,
 "C: Two: it PUTs the three megabytes straight to the object store.", P,
 "C: Three: it finalizes, and the API commits the photo row. A kilobyte.", P,
 "C: Four: a viewer lists the photos. URLs, not bytes.", P,
 "C: Five: the viewer GETs the image from the CDN.", P,
 "C: Six: on a miss, the CDN fills from the object store. The three megabytes touched exactly two of our boxes, and neither was a server we run."],
 cap="V1 happy path: upload, then view")

S(tech(**ST.tech("api")), ST.say("api"))
S(tech(**ST.tech("blob")), ST.say("blob"))

# ───────── Challenge 1 · thirty photos on a slow phone ─────────
challenge(1, T, "Thirty photos on a slow phone", "A user on a congested mobile link opens a profile with thirty photos. Walk me through what they download.",
          ["N: Challenge one is about what we serve, and it decides the shape of the whole pipeline."])

S(trace("Challenge 1 of 6 · the trace", "Thirty originals for a grid of thumbnails", [
  ("18:02:00", "a profile grid opens: 30 photos, each drawn about 320 pixels wide"),
  ("18:02:00", "V1 serves originals: 30 × 3 MB = " + B("90 MB")),
  ("18:02 → 18:08", "on a 2 Mbps link: " + B("six minutes, and the user has left")),
  ("every day", "1,000 views × 3 MB per photo: " + B("300 PB of egress, about $45 M a month"))],
  hedge=("What the screen needed", "A 320-pixel WebP is about 30 KB: the whole grid in under a megabyte.")), [
 "C: The trace.", P, "C: A profile grid opens: thirty photos, each drawn about three hundred and twenty pixels wide.", P,
 "C: Version one serves originals: ninety megabytes.", P,
 "C: On a congested two-megabit link, six minutes. The user left long before.", P,
 "C: And across the service, the estimate from chapter two: three hundred petabytes of egress a day.", P,
 "C: What the screen needed was a three-hundred-and-twenty-pixel WebP, about thirty kilobytes. The whole grid in under a megabyte."])

stage("Challenge 1 of 6 · the break", "V1 serves the bytes it stored", "v1-break", [
 "C: Version one, with the problem marked.", P,
 "C: The CDN serves exactly what it was given,", P,
 f"C: because the object store holds only the original. That's correct for {ps('S1')}, and wrong for every screen."],
 cap="V1: the CDN can only serve the original")

mech_slide(1, 5, "Sizes, made asynchronously", pid("L1") + " and the egress budget",
           "Make a few sizes per photo after the upload, off a queue, and publish the photo only once the sizes it needs exist.",
           "Phones downloading originals; uploads waiting on a resize; posts with broken images.",
           "A queue and a worker fleet; 16 % more bytes stored; a few seconds before others see it.", [
 "C: The mechanism.", P, f"C: It protects {ps('L1')}, and the egress budget.", P,
 "C: Make a small set of sizes for every photo after the upload, off a queue, and publish the photo only once the sizes it needs exist.", P,
 "C: It rules out phones downloading originals, uploads waiting on a resize, and posts that show a broken image.", P,
 "C: It costs a queue and a fleet of workers, about sixteen percent more bytes stored, and a few seconds before anyone else sees the photo."], part="Mechanism")

S(plain("Challenge 1 of 6 · the options", "Five places to make a size, one picked", table(["Approach", "Fresh", "Cheap to serve", "Fails when"], [
  ["A · serve the original (V1)", "yes", "no", "300 PB a day; minutes per grid"],
  ["B · resize inside the upload request", "yes", "yes", "the API needs the bytes; every post waits; a crash loses it"],
  ["C · resize on first view, then cache", "yes", "yes", "a viral post's first second hits every region at once"],
  ["D · the phone uploads its own sizes", "yes", "yes", "untrusted output; a new size needs a new app release"],
  ("pick", ["<b>E · precompute off a queue; publish on ready</b>", "seconds", "yes", "a few seconds before followers see it"])], "bt xs mx") +
  line("Precompute what nearly every view needs; make the rare rest on demand.", "a")), [
 "C: Five places to make a size.", P,
 "C: A, the original: version one.", P,
 "C: B, resize in the upload request: the API would need the bytes, and every post waits.", P,
 "C: C, resize on first view: a viral post's first second asks every region at once. A fallback, not a plan.", P,
 "C: D, the phone sends its own sizes: untrusted, and frozen into app releases.", P,
 "C: E, which I pick: precompute the sizes off a queue, and publish when they're ready.", P,
 "V: Precompute what nearly every view needs, and make the rare rest on demand."])

stage("Challenge 1 of 6 · the fix", "A media event log and image workers", "v2", [
 "C: Version two. Every box from version one stays exactly where it was.", P,
 "C: New: media events, a log keyed by photo ID. The API publishes photo uploaded after finalize.", P,
 "C: New: image workers. They read the original, write four sizes back to the object store, and tell the API they're ready.", P,
 "C: And downstream services consume the same log: the feed hears photo published, and only then."],
 vtag="V2", cap="V2: sizes made off a log; V1's boxes do not move")

S(tech(**ST.tech("proc")), ST.say("proc"))

push("They open the photo the instant they post it, and a follower opens it half a second later. What does each of them see?")
stage("Challenge 1 of 6 · one level deeper", "The uploader sees a local copy; followers see a finished post", "seq-publish", [
 "C: As a sequence.", P,
 "C: The app shows its own copy at once.", P,
 "C: It finalizes: state processing.", P,
 "C: Photo uploaded goes out.", P,
 "C: A worker takes the job.", P,
 "C: Four sizes, under a second.", P,
 "C: Ready.", P,
 "C: Only now: photo published.", P,
 "C: The feed consumes it.", P,
 "C: So the follower sees nothing for a moment, then a finished post. Nobody sees a broken image."],
 cap="Publish on ready: the follower never sees a photo without its sizes")

say_slide([
 "<b>Four sizes per photo</b>, made off a log, never in the request",
 "<b>Publish on ready</b>: followers never see a missing size",
 "<b>The uploader sees the phone's own copy</b> at once"], [
 "[+]", "V: If asked, I'd say: I make four sizes per photo off a log, never in the upload request,",
 "[+]", "V: and I publish the photo only when they exist, so a follower never sees a missing size.",
 "[+]", "V: The uploader sees the phone's own copy at once, and serving sizes instead of originals cuts egress thirty times.",
 "[pause: 1.0]",
 "N: That fix creates the next question: the upload now ends in a finalize that sets everything moving. What if it happens twice, or half?"])

# ───────── Challenge 2 · a train, a tunnel, three retries ─────────
challenge(2, T, "A train, a tunnel, three retries", "A user posts from a train. The connection drops twice, and the app retries everything. What ends up in your system?",
          ["N: Challenge two is the crux. Most answers stop at the pre-signed URL. The grade is for what happens when it's used twice."])

S(trace("Challenge 2 of 6 · the trace", "One photo, two sessions, two posts", [
  ("08:14:02", "the app opens session s-77 and starts a 12 MB PUT"),
  ("08:14:09", "a tunnel at 80 %; the app starts again: " + B("session s-78, 12 MB from zero")),
  ("08:14:30", "s-78 finalizes: photo 7311; the 201 is lost"),
  ("08:14:41", "the app retries the finalize, then the whole post: " + B("photo 7312, a duplicate")),
  ("forever", B("9.6 MB of s-77 never finalized, never deleted"))],
  hedge=("At scale", "If 1 % of uploads retry, that's a million duplicate posts a day, and 3 TB a day of orphans.")), [
 "C: The trace.", P, "C: The app opens session s-seventy-seven and starts a twelve-megabyte PUT.", P,
 "C: A tunnel at eighty percent. The app starts again from nothing: a second session, twelve megabytes from zero.", P,
 "C: That one finalizes as photo seventy-three eleven, and the answer is lost.", P,
 "C: The app retries, and a second photo appears on the profile.", P,
 "C: And nine point six megabytes of the first session sit in the bucket forever.", P,
 "C: At one percent of uploads, a million duplicate posts a day, and three terabytes of orphans, every day."])

stage("C4 level 3 · the photo API", "Inside the photo API: five components", "comp-api", [
 "C: Before the fix, one level down: the photo API's components.", P,
 "C: Upload sessions open a session for the uploader, and a URL signer signs its URL locally.", P,
 "C: A finalizer checks the object in the store, and commits the photo to the metadata store.", P,
 "C: A size tracker hears from the image workers, and marks the photo ready.", P,
 "C: And an outbox relay publishes what was committed to the media events log."],
 cap="C4 component view: the photo API")

zoom("Challenge 2 of 6 · the break", "Every retry is a new upload", "up-break", strip(("case", "Naive answer", "“The pre-signed URL handles it: the client just uploads again.”"),
                  ("case", "Break", "Nothing ties a retry to the first try: a new session, new bytes from zero, a second photo.")), [
 "C: The same picture, with the sessions, the signer and the finalizer in play.", P,
 "C: Upload sessions are marked,", P, "C: and so is the finalizer.", P,
 "C: The naive answer: the pre-signed URL handles it; the client just uploads again.", P,
 "C: But nothing ties a retry to the first try. A new session, the bytes again from zero, and a second photo."], q=True, red=True, cap="C4 component zoom: sessions and the finalizer")

mech_slide(2, 5, "An idempotent, resumable upload session", pid("S2"),
           "The app mints a key when the user taps share. The session is unique on (owner, key), the bytes resume from the stored offset, and finalize commits only from pending.",
           "A second photo, a restart from zero, and an orphan per retry.",
           "A key minted on the phone; a session row; a lifecycle rule for abandoned uploads.", [
 "C: The mechanism.", P, f"C: It protects {ps('S2')}.", P,
 "C: The app mints a key when the user taps share, and keeps it until the post succeeds. The session is unique on owner and key. The bytes resume from whatever the store already has. And finalize commits only from pending.", P,
 "C: It rules out a second photo, a restart from zero, and an orphan for every retry.", P,
 "C: It costs a key minted on the phone, a session row, and a rule that cleans up abandoned uploads."], part="Mechanism")

stage("Mechanism 2 · at protocol level", "The same key, the same session, the rest of the bytes", "seq-resume", [
 "C: At protocol level.", P,
 "C: Open a session with key c9a1. The insert does nothing if that owner already has that key.", P,
 "C: Session s-seventy-seven, and a signed resumable URL.", P,
 "C: The tunnel cuts the PUT at nine point six of twelve megabytes.", P,
 "C: The app retries, with the same key.", P,
 "C: The same session, the same URL.", P,
 "C: It asks the store what it has.", P,
 "C: Nine point six megabytes are stored.", P,
 "C: It sends the rest.", P,
 "C: Finalize.", P,
 "C: The session and the photo commit in one transaction.", P,
 "C: Photo seventy-three eleven. Finalize again: the same ID."],
 cap="An idempotent, resumable upload session")

zoom("Challenge 2 of 6 · the fix", "One key, one session, one photo", "up-fix", strip(("fixb", "Mechanism", "<code>UNIQUE (owner_id, client_key)</code> on the session; a resumable URL for <code>incoming/{session}</code>; finalize: <code>UPDATE … SET done WHERE state = 'pending'</code>, then the photo, one transaction."),
                  ("whyb", "Covers, and does not", "Any retry of any step, a double tap, a dropped link. Not the same picture posted twice on purpose: two photos, by design.")) + rejl(*ST.rej(2)), [
 "C: The fix, on the same zoom.", P, "C: Upload sessions.", P, "C: And the finalizer.", P,
 "C: One level down. The session table has a unique constraint on the owner and the client's key. The signed URL is resumable, for one object key under the incoming prefix. And finalize is a conditional update: set the session done where it is still pending, then insert the photo, in one transaction. Zero rows updated means it already happened, so we return that photo.", P,
 "C: It covers any retry of any step, a double tap, a dropped link. It does not merge the same picture posted twice on purpose. That's two photos, by design.", P,
 "C: Rejected: deduplicating by a hash of the content. Two posts of one picture are two photos by intent, and a hash match would tell a stranger who has that image."], cap="C4 component zoom: sessions and the finalizer, fixed")

S(tech(**ST.tech("meta")), ST.say("meta"))

push("Finalize commits the photo, and the process dies before it tells anyone. Does the photo ever get its sizes?")
zoom("Challenge 2 of 6 · one level deeper", "An outbox, keys that overwrite, and a rule for orphans", "outbox-fix", strip(("fixb", "Outbox", "The photo row and <code>photo.uploaded</code> commit together; the relay tails the outbox and publishes at least once."),
                  ("fixb", "Redo-safe workers", "Sizes go to <code>p/{id}/{token}/{size}</code>: a redelivered job overwrites the same objects; ready is a set bit, not a count."),
                  ("whyb", "Orphans", "A session never finalized: its bytes are deleted by a seven-day rule on <code>incoming/</code>.")), [
 "C: The trap is a dual write: commit a row, then publish an event, and die in between.", P,
 "C: So the outbox relay is the fix.", P,
 "C: The photo row and its event commit in one transaction, on one shard, and the relay publishes at least once. A crash makes the event late, never lost.", P,
 "C: So a job can arrive twice. Every size goes to a key derived from the photo, so a redo overwrites, and ready is a bit that's set, not a counter.", P,
 "C: And a session that never finalizes is cleaned up by a seven-day lifecycle rule. No sweeper to write."], cap="C4 component zoom: the outbox relay")

say_slide([
 "<b>The app mints a key</b> when the user taps share",
 "<b>One session per key</b>; the bytes resume; finalize commits once",
 "<b>Row and event commit together</b>; every redo overwrites"], [
 "[+]", "V: If asked, I'd say: the app mints a key when the user taps share,",
 "[+]", "V: the session is unique on that key, the bytes resume from what the store has, and finalize commits only once.",
 "[+]", "V: The photo row and its event commit in one transaction, and every later step writes to keys derived from the photo, so a redo overwrites instead of duplicating.",
 "[pause: 1.0]",
 "N: That fix creates the next question: every photo now reliably enters the queue. What if the queue can't keep up?"])

# ───────── Challenge 3 · four hours behind on New Year's Eve ─────────
challenge(3, T, "Four hours behind on New Year's Eve", "Midnight, New Year's Eve: uploads go to ten times normal. Your resize queue ends up four hours behind. What do users see, and what do you do?",
          ["N: Challenge three is overload, on a night that's on the calendar."])

S(trace("Challenge 3 of 6 · the trace", "One queue, every job the same, ten times the arrivals", [
  ("23:59", "3,500 jobs/s, each 2.6 CPU-s; the fleet's cap is 9,000 cores ≈ 3,460 jobs/s"),
  ("00:00", "11,600 uploads/s for an hour: " + B("8,100 jobs/s more than the fleet clears")),
  ("01:00", B("29 M jobs behind; nobody's midnight photo is published")),
  ("01:00 → 05:00", "drains at ~2,000 spare jobs/s: " + B("four hours behind"))],
  hedge=("What was waiting", "Mostly AVIF copies nobody needed tonight, in front of the WebP sizes everybody did.")), [
 "C: The trace.", P, "C: Just before midnight: three and a half thousand jobs a second, each two point six CPU-seconds, against a fleet capped at nine thousand cores.", P,
 "C: At midnight, eleven thousand six hundred uploads a second, for an hour. Eight thousand jobs a second more than the fleet can clear.", P,
 "C: By one o'clock, twenty-nine million jobs behind. Nobody's midnight photo is published.", P,
 "C: It drains at about two thousand spare jobs a second: four hours.", P,
 "C: And what was in the way was mostly AVIF work nobody needed that night, queued in front of the WebP sizes everybody did."])

stage("Challenge 3 of 6 · the break", "One queue: everything waits behind everything", "lag-break", [
 "C: Version two, with the problem marked.", P,
 "C: One queue, first in, first out,", P,
 f"C: and workers that treat a job they need now and a job that can wait for a week the same. {ps('L1')} is gone for the night."],
 cap="V2: one queue, one kind of job")

mech_slide(3, 5, "Lanes by what publishing needs", pid("L1") + " and " + pid("L2"),
           "Split the work by what the next promise needs: a fast lane with only what publishing needs, a bulk lane for the rest, and a way to make any missing size on a read.",
           "Optional work delaying required work; a view that fails because a size is late.",
           "Two lanes to run; a read path that can do CPU work; bulk work hours late on a bad night.", [
 "C: The mechanism.", P, f"C: It protects {ps('L1')} and {ps('L2')}.", P,
 "C: Split the work by what the next promise needs. A fast lane with only what publishing needs. A bulk lane for the rest. And a way to make any missing size when someone asks for it.", P,
 "C: It rules out optional work delaying required work, and a view that fails because a size is late.", P,
 "C: It costs two lanes to run, a read path that can do CPU work, and bulk work that can be hours late on a bad night."], part="Mechanism")

S(tech(**ST.tech("queue")), ST.say("queue"))

stage("Challenge 3 of 6 · the fix", "An image origin behind the CDN", "v3", [
 "C: Version three. Two lanes in the media log, which the picture can't show, and one new box it can.", P,
 "C: The image origin. The CDN no longer reads the bucket directly: every miss comes here. If the size exists it serves it; if not, it makes it, from the stored 1080."],
 vtag="V3", cap="V3: the CDN fills through an image origin")

stage("C4 level 3 · the image origin", "Inside the image origin: five components", "comp-origin", [
 "C: One level down, the origin's components.", P,
 "C: A miss from the CDN meets a URL verifier, then an access check against the photo's status in the metadata store.", P,
 "C: A size resolver reads the size from the object store, and if it's missing, an on-demand resizer makes it and writes it back.", P,
 "C: And a purger, which consumes delete events. That one is challenge five."],
 cap="C4 component view: the image origin")

zoom("Challenge 3 of 6 · the fix, one level down", "The fast lane publishes; the origin covers the rest", "resize-fix", strip(("fixb", "Mechanism", "Fast lane: four WebP sizes, 0.6 CPU-s: 11,600/s needs 7,000 cores, within the 9,000. Bulk lane: AVIF, may lag. Scale on the oldest job's age; pre-scale for the calendar."),
                  ("whyb", "Covers, and does not", "Publishing keeps up at 10×; a missing size is made on a miss in ~300 ms. AVIF is hours late tonight: the CDN serves WebP meanwhile.")) + rejl(*ST.rej(3)), [
 "C: In the origin, the box in play.", P, "C: The on-demand resizer.", P,
 "C: One level down. The fast lane makes only the four WebP sizes: at ten times the uploads, seven thousand cores, inside the nine thousand we have. AVIF moves to the bulk lane, which may fall behind. The fleet scales on the age of the oldest job, and for a night on the calendar we pre-scale.", P,
 "C: So publishing keeps up. A missing size is made on the CDN miss in about three hundred milliseconds, and the CDN serves WebP until the AVIF exists.", P,
 "C: Rejected: autoscaling the workers on CPU. A fleet at its cap shows flat CPU while the backlog grows. Scale on the age of the oldest job."], cap="C4 component zoom: the on-demand resizer")

S(tech(**ST.tech("origin")), ST.say("origin"))

push("One upload is a thirty-thousand-by-thirty-thousand PNG. It crashes the worker, and it's redelivered forever.")
S(plain("Challenge 3 of 6 · one level deeper", "Refuse it before decoding; never let one job block a partition", cards(
  ("grn", "Check the header first", "Over 100 megapixels, or more pixels than the file size can explain: refused before a byte is decoded."),
  ("amb", "Attempts, then a retry topic", "A crash or timeout moves the job to a retry topic and commits past it; three attempts, then a dead letter."),
  ("red", "Honest end", "The photo goes to failed and the user is told. A dead letter that nobody reads is an alert."), cols=3)), [
 P, "C: That's a decompression bomb: megabytes on disk, gigabytes decoded. The worker reads the header first and refuses anything over a hundred megapixels.", P,
 "C: A job that still crashes moves to a retry topic, and the worker commits past it, so one image never blocks a partition. Three attempts, then a dead letter.", P,
 "C: The photo goes to failed, and the user is told."])

say_slide([
 "<b>The fast lane holds only what publishing needs</b>: four WebP sizes",
 "<b>AVIF waits in a bulk lane</b>; the origin makes any missing size",
 "<b>Scale on the oldest job's age</b>; pre-scale for the calendar"], [
 "[+]", "V: If asked, I'd say: the fast lane holds only what publishing needs, four WebP sizes, so it keeps up at ten times on the fleet we have.",
 "[+]", "V: AVIF waits in a bulk lane, and the image origin makes any missing size on a CDN miss, so a view never fails.",
 "[+]", "V: The fleet scales on the age of the oldest job, and for New Year's Eve we pre-scale, because it's on the calendar.",
 "[pause: 1.0]",
 "N: That fix creates the next question: we can always make an image. What does keeping all of them cost?"])

# ───────── Challenge 4 · the storage bill ─────────
challenge(4, T, "The storage bill in year three", "Year three. Finance says storage is seven point seven million dollars a month and grows by two and a half million every year. Where's the money going, and what's your first lever?",
          ["N: Challenge four is cost. At the manager bar, it's a question about the design, not about procurement."])

S(trace("Challenge 4 of 6 · the trace", "Where the bytes are, and who reads them", [
  ("year 3", "384 PB, all in the standard class at $20/TB-month: " + B("$7.7 M a month")),
  ("of it", "86 % are originals; 14 % are the four sizes"),
  ("after 30 days", "an original is read about once a year: a new format, a download"),
  ("every year", B("+128 PB, +$2.6 M a month, forever"))],
  hedge=("The point", "We pay hot prices for bytes nobody reads; the sizes are what views actually touch.")), [
 "C: The trace.", P, "C: Year three: three hundred and eighty-four petabytes, all in the standard class: seven point seven million dollars a month.", P,
 "C: Eighty-six percent of the bytes are originals. Fourteen percent are the sizes.", P,
 "C: And after thirty days an original is read about once a year: to make a new format, or for a download.", P,
 "C: And every year adds two and a half million dollars a month, forever.", P,
 "C: Hot prices for bytes almost nobody reads."])

zoom("Challenge 4 of 6 · the break", "One storage class for every byte, forever", "cost-break", strip(("case", "Naive answer", "“Negotiate a better price per terabyte.”"),
                  ("case", "Break", "A discount moves the line; it doesn't bend it. Every original stays at the hot price for life.")), [
 "C: Version three.", P, "C: The object store is marked.", P,
 "C: The naive answer: negotiate a better price per terabyte.", P,
 "C: A discount moves the line, but doesn't bend it. Every original still sits at the hot price for life."], q=True, red=True, cap="V3: the object store, one class")

mech_slide(4, 5, "Storage classes by age; sizes by value", pid("S1") + ", at a price that holds",
           "Match each byte's class to how often it is read: originals cold after 30 days, sizes hot; spend CPU on formats that shrink what is served.",
           "A bill that grows at the hot price forever.",
           "Retrieval fees and slower reads for cold bytes; a minimum storage duration; more CPU per photo.", [
 "C: The mechanism.", P, f"C: It protects {ps('S1')}, at a price the business can keep paying.", P,
 "C: Match each byte's storage class to how often it's read. Originals go cold after thirty days; the sizes stay hot. And spend CPU on formats that shrink the bytes we serve.", P,
 "C: It rules out a bill that grows at the hot price forever.", P,
 "C: It costs retrieval fees and slower reads for cold bytes, a minimum storage duration, and more CPU per photo."], part="Mechanism")

S(dia("Challenge 4 of 6 · the number", "Same bytes, a third of the bill", "cost", chip=chips("illustrative prices", "end of each year"),
      cap="The storage bill per month: one class against classes by age"), [
 "C: The number. Amber is one class: twelve point eight million dollars a month by year five. Green moves originals to a four-dollar cold class after thirty days: four point one million. The same bytes, the same durability, a third of the bill.",
 "C: And notice what's left: the sizes are now the biggest storage line. So the next lever is the sizes themselves."])

zoom("Challenge 4 of 6 · the fix", "A lifecycle rule, and smaller bytes", "cost-fix", strip(("fixb", "Mechanism", "A rule on <code>o/</code>: cold class at 30 days. Sizes stay hot. AVIF for 1080 and 640: ~30 % fewer bytes stored and served."),
                  ("whyb", "Covers, and does not", "The 86 % that nobody reads. A delete inside the cold class's 90-day minimum is billed anyway: deletes are rare, so fine.")) + rejl(*ST.rej(4)), [
 "C: The fix, on two boxes.", P, "C: The object store,", P, "C: and the image workers.", P,
 "C: One level down. A lifecycle rule on the originals' prefix moves them to the cold class at thirty days. The sizes stay hot, because views touch them. And the bulk lane makes AVIF copies of the two big sizes, about thirty percent fewer bytes, stored and served, which also cuts the egress line.", P,
 "C: It covers the eighty-six percent that nobody reads. One wrinkle: the cold class bills a minimum of ninety days, so a delete soon after moving is billed anyway. Deletes are rare; that's fine.", P,
 f"C: Rejected: deleting originals once the sizes exist. Then no new format or size can ever be made, and the user's own copy is gone. That breaks {ps('S1')}."], cap="V3: the object store and the workers, fixed")

push("Product wants AVIF for every photo we have, all hundred and ten billion of them.")
S(plain("Challenge 4 of 6 · one level deeper", "Pay for the views, not for the archive", cards(
  ("amb", "A backfill, priced", "110 B × 2 CPU-s ≈ 61 M core-hours, plus reading 330 PB back from the cold class: millions, mostly for photos nobody opens."),
  ("grn", "Lazily, at the origin", "Make the AVIF on the first miss that asks for it, from the stored 1080; old views follow a steep power law."),
  ("red", "Honest limit", "The first viewer of an old photo waits ~300 ms once; re-encoding a lossy size costs a little quality: checked by a perceptual score."), cols=3)), [
 P, "C: Price it first: sixty-one million core-hours, plus reading three hundred and thirty petabytes back from the cold class. Millions, mostly for photos nobody opens.", P,
 "C: So lazily, at the origin: the first miss that asks for an AVIF makes it from the 1080. Old views follow a steep power law, so the cost follows the views.", P,
 "C: The limit: the first viewer waits about three hundred milliseconds, once, and each re-encode is checked against a perceptual score."])

say_slide([
 "<b>86 % of the bytes are originals</b> nobody reads after a month",
 "<b>Cold at 30 days</b>: $12.8 M becomes $4.1 M by year five",
 "<b>Then shrink the sizes</b>: AVIF where it is viewed, made lazily"], [
 "[+]", "V: If asked, I'd say: eighty-six percent of the bytes are originals that nobody reads after a month,",
 "[+]", "V: so a lifecycle rule moves them to a cold class at thirty days, which turns twelve point eight million dollars a month into about four by year five.",
 "[+]", "V: Then the sizes are the line to work on: AVIF for the big ones, made lazily for old photos, so we pay for views and not for the archive.",
 "[pause: 1.0]",
 "N: That fix creates the next question: we keep everything, cheaply, forever. Except when the user asks us not to."])

# ───────── Challenge 5 · deleted, but still on the CDN ─────────
challenge(5, T, "Deleted, but still on the CDN", "A photo went viral last night. This morning the owner deletes it. An hour later it still loads, everywhere. Why, and what do you change?",
          ["N: Challenge five is the property most designs break without noticing: delete."])

S(trace("Challenge 5 of 6 · the trace", "A viral photo, a delete, and a year-long cache", [
  ("Tue 22:00", "photo 7311 goes viral: 2 M views; cached on every CDN POP"),
  ("Wed 08:10", "the owner deletes it; the row and the objects are deleted"),
  ("Wed 09:10", B("still served from every POP: cached as immutable for a year")),
  ("Wed 09:30", B("the URL, pasted in a group chat, still opens it"))],
  hedge=("What was promised", "Unserved within 10 minutes. The cache was built to do the opposite.")), [
 "C: The trace.", P, "C: Tuesday night, photo seventy-three eleven goes viral: two million views, cached on every point of presence.", P,
 "C: Wednesday morning the owner deletes it, and the row and the objects are deleted.", P,
 "C: An hour later it's still served everywhere. We told the CDN it was immutable for a year.", P,
 "C: And the URL, pasted into a group chat, still opens it.", P,
 "C: We promised ten minutes. The cache was built to do the opposite."])

S(tech(**ST.tech("cdn")), ST.say("cdn"))

zoom("Challenge 5 of 6 · the break", "Nothing between the edge and the bytes can say no", "del-break", strip(("case", "Naive answer", "“Delete the objects; the cache expires eventually.”"),
                  ("case", "Break", "Eventually is a year. And without a check on a miss, any copy left anywhere refills the edge.")), [
 "C: Inside the origin: the verifier, the access check, the resolver.", P, "C: The access check is marked.", P,
 "C: The naive answer: delete the objects, and the cache expires eventually.", P,
 "C: Eventually is a year. And with no check on a miss, any copy left anywhere can refill the edge."], q=True, red=True, cap="C4 component zoom: the origin's access check")

mech_slide(5, 5, "A revocable edge: tombstone, purge by key", pid("S3"),
           "Delete writes a tombstone and an event in one transaction; a purger purges every size by its surrogate key; the origin answers 410 for a tombstone, so nothing refills.",
           "A deleted photo served for the cache's lifetime, or refilled from a stray copy.",
           "Purge calls with vendor rate limits; a status check on every origin miss; a short delay, stated in the contract.", [
 "C: The mechanism.", P, f"C: It protects {ps('S3')}.", P,
 "C: Delete writes a tombstone and an event in one transaction. A purger purges every size of the photo by its surrogate key. And the origin answers four-ten for a tombstone, so nothing can refill the edge.", P,
 "C: It rules out a deleted photo served for the cache's lifetime, or refilled from a stray copy.", P,
 "C: It costs purge calls against vendor rate limits, a status check on every origin miss, and a short delay that the contract states."], part="Mechanism")

stage("Mechanism 5 · at protocol level", "Tombstone, purge, and an origin that refuses", "seq-delete", [
 "C: At protocol level.", P,
 "C: The owner deletes photo seventy-three eleven.", P,
 "C: The API writes the tombstone and an outbox row, one transaction.", P,
 "C: Two-oh-two: unserved within ten minutes.", P,
 "C: The relay publishes photo deleted.", P,
 "C: The origin's purger consumes it.", P,
 "C: It purges the surrogate key: every size, every format, in one call per vendor.", P,
 "C: Each vendor confirms.", P,
 "C: The next request at any point of presence is a miss.", P,
 "C: It reaches the origin.", P,
 "C: The access check finds a tombstone.", P,
 "C: Four-ten, gone, cacheable for an hour. Nothing refilled the edge. About a minute end to end, against a promise of ten."],
 cap="Delete: a tombstone, a purge by key, a refusal on the miss")

zoom("Challenge 5 of 6 · the fix", "Refuse on the miss; purge by key; rotate for private", "del-fix", strip(("fixb", "Mechanism", "Access check: status cached 30 s, 410 for a tombstone. Purger: purge <code>photo-{id}</code> on both CDNs, retried until each confirms. Going private rotates the URL token: old URLs name nothing."),
                  ("whyb", "Covers, and does not", "Every size and format, both vendors, any stray copy. Not what a device already saved, or a screenshot: said plainly in the product.")) + rejl(*ST.rej(5)), [
 "C: The fix, on two components.", P, "C: The access check,", P, "C: and the purger.", P,
 "C: One level down. The access check caches each photo's status for thirty seconds and answers four-ten for a tombstone. The purger purges the photo's key on both CDNs and retries until each one confirms. And making an account private rotates every photo's URL token: the old URLs now name nothing, and followers get the new ones.", P,
 "C: It covers every size and format, both vendors, and any stray copy. It does not reach what a device already saved, or a screenshot. The product should say that plainly.", P,
 "C: Rejected: short CDN lifetimes for every photo. A one-hour lifetime turns ninety-five percent hits into misses for the long tail. A purge and an origin that refuses get there in minutes."], cap="C4 component zoom: the access check and the purger")

push("One point of presence misses the purge. How would you even know?")
S(plain("Challenge 5 of 6 · one level deeper", "Trust the purge, then check it", cards(
  ("grn", "Check after purging", "Ten minutes after a delete, fetch a sample of deleted photos from every POP: a 200 pages and re-purges."),
  ("amb", "A ceiling on the edge", "Edge lifetime capped at 7 days, browsers keep a year: a missed purge is bounded, not forever."),
  ("red", "Honest limit", "A browser that already cached it keeps it until it evicts. The promise is about what we serve."), cols=3)), [
 P, "C: Trust the purge, then check it: ten minutes later, a prober fetches a sample of deleted photos from every point of presence. A two hundred pages and re-purges.", P,
 "C: And a ceiling: the edge keeps an object at most seven days, so a missed purge is bounded.", P,
 "C: The limit: a browser that already cached it keeps it. The promise is about what we serve."])

say_slide([
 "<b>Delete is a tombstone and an event</b>, one transaction",
 "<b>Purge every size by one key</b>; the origin answers 410",
 "<b>Going private rotates the token</b>; a prober checks the edge"], [
 "[+]", "V: If asked, I'd say: delete is a tombstone and an event, committed together,",
 "[+]", "V: a purger purges every size by one surrogate key on both CDNs, and the origin answers four-ten, so nothing refills the edge.",
 "[+]", "V: Going private rotates the URL token, and a prober checks the edge ten minutes later. What a device already saved is out of reach, and we say so.",
 "[pause: 1.0]",
 "N: That fix creates the last question. Every part can now be right. How would you know when one of them isn't?"])

# ───────── Challenge 6 · grey squares, green dashboards ─────────
challenge(6, T, "Grey squares, green dashboards", "Support says users in one country see grey squares instead of photos. Every dashboard is green. What happened, and how would you have known first?",
          ["N: Challenge six is observability, and here it's about an image nobody saw, not a server that's down."])

S(trace("Challenge 6 of 6 · the trace", "A codec update, two days of green", [
  ("Mon 14:00", "worker build 4.12 updates the WebP encoder"),
  ("Mon 14:00 →", "HEIC photos from one phone model get a 1080 with a bad header: " + B("2 % of uploads")),
  ("Mon → Wed", "every metric green: 200s in 30 ms, lag flat, no errors"),
  ("Wed", B("support tickets from one country, where that phone is popular"))],
  hedge=("What the dashboards saw", "Nothing. Every byte was served on time. It just didn't decode.")), [
 "C: The trace.", P, "C: Monday at two, worker build four point twelve updates the WebP encoder.", P,
 "C: For HEIC photos from one phone model, the 1080 size is written with a bad header. Two percent of uploads.", P,
 "C: For two days every metric is green: two hundreds in thirty milliseconds, lag flat, no errors.", P,
 "C: On Wednesday, support tickets, from the one country where that phone is popular.", P,
 "C: Every byte was served on time. It just didn't decode."])

stage("Challenge 6 of 6 · the C4 delta", "An image prober, and beacons from the devices", "v4", [
 "C: This one changes the container view, so it is version four. Version three, carried, with one box new.", P,
 "C: The image prober. It uploads canary photos through the API and fetches every size through the CDN, every minute, and it collects decode beacons from the apps."],
 vtag="V4", cap="V4: the image prober watches what users would see")

S(plain("Challenge 6 of 6 · the fix, one level down", "Measure the image the device rendered", cards(
  ("grn", "Device beacons as the SLI", "Share of images that decoded and drew, and time to image, per format, app version and country."),
  ("grn", "Canaries through the whole path", "Every minute, per format (JPEG, HEIC, PNG), from five regions: upload, fetch every size, decode, compare a perceptual hash."),
  ("grn", "Conservation", "Per minute: finalized = published + failed + still processing; nothing vanishes."), cols=3) +
  strip(("whyb", "Answering support", "Photo ID → its sizes, their hashes, the worker build that made each one."), cols="one")), [
 "C: One level down: measure the image the device rendered, not the request we answered.", P,
 "C: Device beacons are the SLI: the share of images that decoded and drew, and the time to image, by format, app version and country. That one would have fired on Monday afternoon.", P,
 "C: Canaries through the whole path: every minute, each format from five regions, every size fetched, decoded and compared to a perceptual hash.", P,
 "C: Conservation, per minute: photos finalized equals published plus failed plus still processing. Nothing vanishes quietly.", P,
 "C: And to answer support: from a photo ID, its sizes, their hashes, and the worker build that made each one."])

S(plain("Challenge 6 of 6 · reading the signals", "Symptoms in pairs: what each one means", table(["Symptom", "Paired with", "Means"], [
  ["Decode failures up, one format", "one worker build", "an encoder bug: roll back, re-make those sizes"],
  ["Time to image up", "CDN hit ratio down", "a cache key change: misses everywhere"],
  ["Oldest fast-lane job > 30 s", "workers flat at the cap", "overload: scale, or the bulk lane is leaking in"],
  ["Finalized above published", "no failures", "a stuck outbox relay"],
  ["A deleted photo returns 200", "one POP", "a missed purge: re-purge"]], "bt sm")), [
 "C: Read symptoms in pairs; one number alone is not a diagnosis.", P,
 "C: Decode failures up for one format, and one worker build: an encoder bug. Roll back, and re-make those sizes. Our case.", P,
 "C: Time to image up, with the hit ratio down: a cache key change, misses everywhere.", P,
 "C: The oldest fast-lane job over thirty seconds, with workers at the cap: overload.", P,
 "C: Finalized above published, with no failures: a stuck outbox relay.", P,
 "C: A deleted photo answering two hundred at one point of presence: a missed purge."])

push("The canaries all pass, and users still see grey squares.")
S(plain("Challenge 6 of 6 · one level deeper", "The canary is a sample; the devices are the truth", cards(
  ("grn", "Canaries mirror the mix", "A canary per format, size class and device family that uploads more than 1 %, refreshed as the mix moves."),
  ("amb", "Beacons outrank canaries", "The device beacon is the SLI; a canary that passes while beacons fail is itself a bug to fix."), cols=2)), [
 P, "C: Then the canaries don't look like the users. So there's a canary for every format, size class and device family that uploads more than one percent, refreshed as the mix changes.", P,
 "C: And the beacons outrank them. The device is the ground truth; a canary that passes while beacons fail is itself a bug to fix."])

say_slide([
 "<b>Measure the image that drew</b>: device beacons are the SLI",
 "<b>Canaries through the whole path</b>, per format, every minute",
 "<b>Conservation</b>: every finalized photo is published, failed or in flight"], [
 "[+]", "V: If asked, I'd say: I'd measure the image the device actually drew, from beacons, by format, app version and country, and make that the SLI,",
 "[+]", "V: with canaries through the whole path every minute, one per format,",
 "[+]", "V: and a conservation check, so a photo never vanishes between finalize and publish. Then a wrong image pages, even when every server is healthy.",
 "[pause: 1.0]"])
