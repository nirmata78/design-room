from dsl import *
P = "[+]"

# ───────────────────────── 3 · API contracts and the data model, derived ─────────────────────────
chapter(3, "API and data model", 2, "Journeys → contracts → entities → columns, one step at a time", [
 "C: Chapter three. I won't write a finished API and finished tables. I'll walk each requirement as a journey, let the endpoint fall out of it, add a field only when something needs it, and then build the data model a few columns at a time."])

# ═════════ 3.1 · journeys → API ═════════
subchapter("3.1", "Journeys → API", ["N: Three point one: one journey per functional requirement. What is known at each step decides the contract."])

# ── FR1 · submit ──
stage("3.1 · journey for FR1", "A team asks for one notification", "j-submit", [
 "C: FR1, the core one. A product team wants to tell one user something.", P,
 "C: What does it know at that moment? Which user, which approved message, the values to fill in, and a key of its own that stays the same if it retries.", P,
 "C: It asks us to send that template to user u-forty-two.", P,
 "C: We record the intent first, so a crash can't lose it: notification n-nine-oh-one, accepted.", P,
 "C: We hand it on for delivery, asynchronously.", P,
 "C: And we answer at once. Estimate one ruled out waiting for a vendor."],
 cap="Journey FR1: record the intent, hand it on, acknowledge at once")

api_build("3.1 · API for FR1", "POST /v1/notifications, one field at a time", "POST /v1/notifications", [
  ("POST /v1/notifications\nAuthorization: Bearer <team token>", ("FR1",)),
  ("Idempotency-Key: ord-882", ("S1",)),
  ('{"user_id": 42,', ("FR1",)),
  (' "template_id": "order_shipped",', ("FR1",)),
  (' "vars": {"order": "882"}}', ("FR2",)),
  ("HTTP/1.1 202 Accepted", ("L2",)),
  ('{"notif_id": "n-901", "state": "accepted"}', ("audit",))], [
 "C: Now the endpoint, field by field.", P,
 "C: POST v1 notifications. The team's identity comes from its token, never from the body, so one team can't send as another.", P,
 f"C: An Idempotency-Key header, chosen by the caller and stable across retries. That is the key {ps('S1')} is about.", P,
 "C: The body: the user.", P,
 "C: A template ID, not message text. A registered template is what lets us localise, review and classify.", P,
 "C: And the variables the template needs, for rendering.", P,
 f"C: The answer is two-oh-two Accepted. We promise an outcome, {ps('L2')}, not that it has happened.", P,
 "C: With our own notification ID and its state, so support can look it up later."])

api_build("3.1 · API for FR1, campaigns", "A campaign is one request, not 400 million", "POST /v1/campaigns", [
  ("POST /v1/campaigns\nIdempotency-Key: spring-sale-2026", ("S1",)),
  ('{"template_id": "spring_sale",', ("FR1",)),
  (' "audience_ref": "s3://aud/spring.parquet",', ("FR1",)),
  (' "send_at": "2026-04-01T09:00:00Z"}', ("FR1",)),
  ("HTTP/1.1 202 Accepted", ("L2",)),
  ('{"campaign_id": "c-55"}', ("FR4",))], [
 "C: Campaigns get their own endpoint, because they are a different shape.", P,
 "C: Again with a retry key: a campaign launched twice would be the worst duplicate of all.", P,
 "C: The template.", P,
 "C: A reference to an audience file the warehouse produced. We expand it ourselves; nobody posts four hundred million user IDs.", P,
 "C: And when to send.", P,
 "C: Two-oh-two again.", P,
 "C: It returns a campaign ID. That ID is what FR4 will halt."])

# ── FR2 · govern ──
stage("3.1 · journey for FR2", "The user states what may reach them", "j-prefs", [
 "C: FR2, governance. Part of it comes from the user.", P,
 "C: The user's app knows their choices, their time zone, their quiet hours, and the device token the operating system gave it.", P,
 "C: The user turns off marketing email and sets quiet hours.", P,
 "C: and we store that.", P,
 "C: The app registers its push token.", P,
 "C: and we bind that installation to this user."],
 cap="Journey FR2: preferences and the device token come from the user's app")

api_build("3.1 · API for FR2", "Preferences and the device binding", "PATCH preferences", [
  ("PATCH /v1/users/42/preferences", ("FR2",)),
  ('{"channels": {"email.marketing": false},', ("S2",)),
  (' "tz": "Europe/Berlin",', ("S2",)),
  (' "quiet": ["22:00", "08:00"]}', ("S2",)),
  ("PUT /v1/users/42/devices/d-7", ("FR3",)),
  ('{"platform": "ios", "token": "T1"}', ("FR3",))], [
 "C: Two small contracts.", P,
 "C: A patch on the user's preferences.", P,
 f"C: Which channels and categories are allowed, for {ps('S2')}.", P,
 "C: The time zone, because quiet hours are local.", P,
 "C: and the quiet window itself.", P,
 "C: Then a put on a device, keyed by the installation ID, not by the token, because the token changes.", P,
 "C: With the platform and the current token, which delivery needs."])

# ── FR3 · deliver ──
stage("3.1 · journey for FR3", "A job comes off the queue and becomes a message", "j-deliver", [
 "C: FR3, delivery. Nobody outside calls this one; it's the platform talking to itself.", P,
 "C: A dispatcher takes the next job.", P,
 "C: It reads the user's preferences and devices as they are now.", P,
 "C: It renders the template in their language.", P,
 "C: It sends on the chosen channel.", P,
 "C: It gets the provider's acceptance.", P,
 "C: and records the outcome."],
 cap="Journey FR3: consume a job, read current preferences, render, send, record")

api_build("3.1 · contract for FR3", "The job on the queue carries IDs, not content", "DispatchJob", [
  ("message DispatchJob {", ("FR3",)),
  ("  string notif_id = 1;", ("L2",)),
  ("  int64  user_id = 2;", ("FR3",)),
  ("  string template_id = 3;", ("FR3",)),
  ("  map<string,string> vars = 4;\n}", ("FR3",))], [
 "C: That makes the internal contract: the job on the queue.", P,
 "C: A dispatch job.", P,
 f"C: The notification ID, so the outcome lands on the right row, which is how {ps('L2')} is checked.", P,
 "C: The user ID. Not their devices: those are read at send time, so a token that changed in the last hour is the current one.", P,
 "C: The template ID. Not rendered text: a fixed template then fixes everything still queued.", P,
 "C: And the variables.",
 "N: No priority, no channel, no campaign, no attempt number yet. Each arrives with the problem that needs it."], label="protobuf", lang="pseudo")

# ── FR4 · halt ──
stage("3.1 · journey for FR4", "Somebody needs to stop a campaign", "j-halt", [
 "C: FR4, halt.", P,
 "C: A campaign owner knows one thing: the campaign ID, and that something is wrong with it.", P,
 "C: They ask us to stop it.", P,
 "C: we mark it halted.", P,
 "C: and confirm that nothing new will be sent."],
 cap="Journey FR4: one call, one state change")

api_build("3.1 · API for FR4", "A cancel is a state change, not a delete", "POST cancel", [
  ("POST /v1/campaigns/c-55:cancel", ("FR4",)),
  ("HTTP/1.1 200 OK", ("FR4",)),
  ('{"campaign_id": "c-55", "state": "halted"}', ("S3",))], [
 "C: The contract is deliberately small.", P,
 "C: A cancel action on the campaign.", P,
 "C: Two hundred, not two-oh-two: when we answer, the halt is recorded.", P,
 f"C: And the new state. Not a delete: the campaign and what it already sent must stay auditable. {ps('S3')} is about what happens after this answer."])

# ── FR5 · inbox ──
stage("3.1 · journey for FR5", "The user opens the in-app inbox", "j-inbox", [
 "C: FR5, the inbox, the one channel we own completely.", P,
 "C: The app knows who the user is and the oldest item it is showing.", P,
 "C: It asks for what came before.", P,
 "C: we read that user's recent history.", P,
 "C: We return a page with read marks.", P,
 "C: and the app tells us when something is read."],
 cap="Journey FR5: page backwards through one user's notifications, mark as read")

api_build("3.1 · API for FR5", "The inbox is a page over the ledger", "GET inbox", [
  ("GET /v1/users/42/inbox", ("FR5",)),
  ("    ?before=n-870&limit=20", ("FR5",)),
  ('{"items": [{"notif_id": "n-901",', ("FR5",)),
  ('   "title": "Order shipped",', ("FR5",)),
  ('   "read_at": null}]}', ("FR5",)),
  ("POST /v1/users/42/inbox/n-901:read", ("FR5",))], [
 "C: The inbox contract.", P,
 "C: A read of one user's inbox.", P,
 "C: paged backwards from an item the app already has. A cursor, not an offset, because new items keep arriving at the top.", P,
 "C: Each item has its ID.", P,
 "C: the text, rendered at read time.", P,
 "C: and when it was read.", P,
 "C: And a call to mark one read."])

S(plain("3.1 · the field audit", "What is not in the contract, said out loud", cards(
  ("red", "body text from the caller", "It would bypass localisation, review and priority. Teams register templates."),
  ("red", "channel chosen by the caller", "The user's preferences choose the channel. A team cannot demand SMS."),
  ("red", "priority in the request", "Nothing yet needs it. When challenge 2 does, it will not come from the caller."),
  ("red", "device tokens in the job", "They change; the dispatcher reads the current ones."), cols=2)), [
 "C: And what I'm leaving out, because an interviewer will ask.", P,
 "C: Free text from the caller: no. Teams register templates.", P,
 "C: A channel chosen by the caller: no. The user's preferences decide.", P,
 "C: A priority field: not yet, and when it comes it won't be the caller's to set.", P,
 "C: Device tokens inside the job: no, they go stale.",
 "N: A field with no requirement behind it is a question the interviewer gets to ask you."])

S(plain("3.1 · all the interfaces", "Six contracts, each from one requirement", table(["Interface", "Answer", "From"], [
  ["<code>POST /v1/notifications</code> + <code>Idempotency-Key</code>", "202 <code>notif_id</code>", "FR1"],
  ["<code>POST /v1/campaigns</code>", "202 <code>campaign_id</code>", "FR1"],
  ["<code>PATCH …/preferences</code> · <code>PUT …/devices/{id}</code>", "200", "FR2 · FR3"],
  ["<code>DispatchJob</code> on the queue", "an outcome on the ledger row", "FR3"],
  ["<code>POST /v1/campaigns/{id}:cancel</code>", "200 <code>halted</code>", "FR4"],
  ["<code>GET …/inbox</code> · <code>POST …:read</code>", "a page · 200", "FR5"]], "bt sm")), [
 "C: All of it on one slide.", P,
 "C: Submit one notification.", P,
 "C: Submit a campaign.", P,
 "C: Set preferences and register a device.", P,
 "C: The job on the queue.", P,
 "C: Halt a campaign.", P,
 "C: And read the inbox. Challenges will add a few fields and one endpoint, and each time I'll mark it new."])

# ═════════ 3.2 · entities and names ═════════
subchapter("3.2", "Entities and names", ["N: Three point two: which things exist, how they relate, and why each has that name."])

stage("3.2 · conceptual model", "The things the journeys talked about", "erd-concept", [
 "C: The conceptual model, identity only.", P,
 "C: In the middle, the notification, identified by its own ID, and carrying the caller's retry key.", P,
 "C: A tenant, that is, a product team.", P,
 "C: Each one submits many notifications; every notification has exactly one.", P,
 "C: A user", P,
 "C: receives many.", P,
 "C: A template", P,
 "C: renders many.", P,
 "C: A campaign", P,
 "C: groups many; a single transactional notification belongs to none.", "[+2]",
 "C: And a device is owned by a user.", P,
 "C: Now read the note: one tenant, user and retry key is at most one notification. That cardinality is the first safety property."],
 cap="Conceptual model (Chen): the protected cardinality is one (tenant, user, key) to at most one notification")

S(plain("3.2 · naming · notification", "Why the row is a notification, not a message", table(["Candidate name", "What it would mean", "Verdict"], [
  ["message", "bytes sent on one channel", "too late: a suppressed intent sends no bytes but must be recorded"],
  ["event", "something that happened in a product", "too early: the team has already decided to notify"],
  ("pick", ["<b>notification</b>", "one intent to tell one user one thing", "it resolves exactly once: delivered, suppressed, halted or failed"])], "bt sm") +
  line("Sends are attempts of a notification; they get their own table when retries arrive.", "")), [
 "C: Naming matters here.", P,
 "C: Message would mean bytes on a channel. But an intent we suppress sends nothing, and still must be on record.", P,
 "C: Event would mean something that happened in a product. By the time it reaches us, the team has decided to notify.", P,
 "C: So it's a notification: one intent to tell one user one thing, which resolves exactly once.", P,
 "C: Individual sends are attempts, and they get their own table when we need retries."])

S(plain("3.2 · naming · template and campaign", "Content and its class are not one run of it", table(["Part", "Changes", "Owner", "Entity"], [
  ["wording, languages, variables", "reviewed, rarely", "the team, through review", "<b>template</b>"],
  ["which audience, when, halted or not", "per run; one contended flag", "the campaign owner", "<b>campaign</b>"]], "bt sm") +
  line("A template outlives its campaigns; a campaign is the small row that can be stopped.", "a")), [
 "C: Template and campaign look like one thing and aren't.", P,
 "C: A template is the wording, its languages and its variables. It changes rarely, through review.", P,
 "C: A campaign is one run of a template against one audience at one time.", P,
 "C: So the template outlives its campaigns, and the campaign is the small row that carries the one flag that can stop it."])

S(plain("3.2 · naming · preference and device", "Changed by the person, or by the operating system", table(["Thing", "Who changes it", "Lifetime", "Entity"], [
  ["channels, categories, quiet hours", "the user", "as long as the account", "<b>user_preference</b>"],
  ["push address of one installation", "the operating system", "until reinstall or uninstall", "<b>device_token</b>"]], "bt sm") +
  line("Keyed by installation: one device belongs to at most one user at a time.", "a")), [
 "C: Preferences and device tokens are also kept apart.", P,
 "C: Preferences are changed by the person and live as long as the account.", P,
 "C: A token is changed by the operating system, without asking anyone, and belongs to an installation.", P,
 "C: So the token is keyed by installation: one device, at most one user at a time."])

# ═════════ 3.3 · the physical model, column group by column group ═════════
subchapter("3.3", "The physical model", ["N: Three point three: the physical model, a few columns at a time, each with the reason it exists."])

stage("3.3 · physical · notification", "The ledger row, built from the FR1 journey", "erd-3a", [
 "C: The notification table first, from the submit journey.", P,
 "C: The table.", P,
 "C: It is keyed by user, then day, then notification ID. User and day make the partition, which is estimate five; it also makes the inbox a read of a few partitions.", P,
 "C: The tenant and the retry key, from the header.", P,
 "C: The template and variables, not rendered text.", P,
 "C: And the state."],
 cap="Physical model, step 1: notification, partitioned by (user, day)")

stage("3.3 · physical · the rest of FR2 to FR4", "Preferences, devices, templates and campaigns", "erd-3b", [
 "C: Then the other requirements, on the same picture.", P,
 "C: User preferences: channels, time zone, quiet hours.", P,
 "C: Device tokens, keyed by installation, pointing at one user.", P,
 "C: Templates: the owning tenant, the body per language, and the schema the variables must satisfy.", P,
 "C: Campaigns: the template, the audience reference, and a state.", P,
 "C: And on the notification, the campaign it came from, if any, so a halt can find its messages."],
 cap="Physical model, step 2: preferences, device tokens, templates, campaigns")

S(dia("3.3 · the lifecycle", "What the state column holds, from the requirements alone", "state-notif-v1",
      cap="A notification's lifecycle from the requirements: accepted, sent, delivered; suppressed, halted or failed"), [
 "C: The lifecycle of that state column, from the requirements alone.", P,
 "C: It starts accepted.", "[+2]",
 "C: A provider takes it: sent.", "[+2]",
 "C: A receipt or an inbox read: delivered.", "[+2]",
 "C: Preferences can suppress it.", "[+2]",
 "C: a halt can stop it.", "[+2]",
 "C: and delivery can fail. Every path ends somewhere named.",
 "N: Not here yet: deferred for quiet hours, and waiting for a receipt. Each arrives with its challenge."])
