from dsl import *
P = "[+]"

# ───────────────────────── 3 · API contracts and the data model ─────────────────────────
chapter(3, "API and data model", 2, "What crosses the wire, and what is stored", [
 "C: The API next, then the data. Every contract is tagged with the requirement it serves."])

S(plain("API · evaluation (FR1) and delivery (FR2)", "A function call, and a stream that never ends",
  chips("serves FR1 and FR2", "the stream resumes by version") +
  code('flag("new-checkout", user, default=false)  # in process\n\nGET /v1/stream?env=prod&service=checkout\nLast-Event-ID: 812\n\n200 OK  (text/event-stream)\nid: 813\nevent: patch\ndata: {"flag":"new-checkout","v":15,"state":"killed",\n       "rules":{"rollout_bp":0},"salt":"9c1e"}', "http", hl=(1, 4, 7))), [
 "C: Evaluation is a function call: a flag key, the user's attributes, and a default the caller chooses. It never blocks and never throws; on any problem it returns that default. FR1.",
 "C: Delivery is FR2: one HTTP request per instance that never ends, a server-sent event stream. Each change is an event whose ID is the environment's version number. On reconnect the SDK sends the last version it applied, and the stream resumes from there.",
 "C: That version number is the spine of the design. Every later challenge leans on it."])

S(plain("API · the stream, on the wire", "Server-sent events: one HTTP response that stays open",
  code('GET /v1/stream?env=prod&service=checkout\nAccept: text/event-stream\nLast-Event-ID: 812\n200 OK  (Content-Type: text/event-stream)\n: keepalive\nid: 813\nevent: patch\ndata: {"flag":"new-checkout", ...}', "http", hl=(3, 5, 6)) +
  strip(("whyb", "Heartbeat", "A comment every 15 s keeps proxies and NATs open."),
        ("case", "Half-open socket", "30 s of silence: the SDK drops it."),
        ("fixb", "Reconnect", "0–5 s of jitter, then the last <code>id</code>."), cols="three")), [
 "C: What that stream is on the wire, because nothing here is exotic. The SDK sends an ordinary HTTP GET that accepts an event stream, with the last version it applied. A cold start sends none.",
 "C: The relay answers two hundred and never ends the response; on HTTP one point one it's chunked. Each event is a few lines, an I-D, an event type and the data, closed by a blank line.", P,
 "C: When nothing changes, the relay writes a comment line every fifteen seconds. SDKs ignore it. Load balancers and NATs see traffic, so they don't drop a quiet stream.", P,
 "C: It also finds a half-open socket: after thirty seconds of silence, the SDK treats the connection as dead.", P,
 "C: And it reconnects after zero to five seconds of jitter, sending the last I-D it applied, so the relay knows where to resume."])

S(plain("API · change, kill, snapshots and explain", "Four more contracts, each tagged", table(["Contract", "Serves", "Key fields", "What it returns"], [
  ["<code>PUT /v1/flags/{key}/envs/{env}</code>", "FR3", "<code>If-Match</code> version; rules, rollout plan, reason", "<code>202</code>: a proposal, pending approval"],
  ["<code>POST /v1/flags/{key}/kill</code>", "FR3", "env, reason, incident", "<code>200</code>: the new version, already live"],
  ["<code>GET /v1/snapshots/{env}/{service}/latest</code>", "FR2", "<code>If-None-Match</code>", "a signed ruleset and its version"],
  ["<code>GET /v1/explain?flag=…&user=…</code>", "FR4", "flag, user attributes, version", "the variant and the rule that chose it"]], "bt xs mx")), [
 "C: Four more contracts.", P,
 "C: A change, FR3: a PUT with If-Match on the current version, so two edits can't overwrite each other, the rules, a rollout plan and a reason. It returns two-oh-two: a proposal, not a live change.", P,
 "C: A kill, also FR3, and deliberately different: a POST with a reason and an incident. It returns the new version, already live. No approval queue.", P,
 "C: A snapshot, for FR2 at start-up: the signed ruleset for one environment and service.", P,
 "C: And explain, FR4: give it a flag and a user, and it returns the variant and the rule that chose it."])

S(dia("Data · physical model", "Where each piece of state lives, and its key", "erd-physical", cap="The physical model: three durable tables, a snapshot per version, and two derived copies"), [
 "C: The physical model, one piece at a time.", P,
 "C: A flag: its key, its kind, release, kill or config, an owner, an expiry date, and a default.", P,
 "C: A flag version, per environment: the rules and the salt for its hash. Immutable: a change is a new row.", P,
 "C: A change log: one row per change, with its environment version, who, why and who approved. It is both the delivery feed and the audit.", P,
 "C: A snapshot in the blob store: one signed object per environment, service and version.", P,
 "C: The ruleset in each SDK's memory: compiled, with its version, swapped whole, never edited in place.", P,
 "C: And the client ruleset on the CDN, per app and schema version, with no user lists in it. Only the three tables are written by people. Everything else is derived from them."])

S(plain("Data · a kill, as SQL", "One transaction: version, audit row, wake-up",
  code("BEGIN;\nUPDATE env_head SET version = version + 1  -- row lock\n WHERE env = 'prod' RETURNING version;     -- 813\nINSERT INTO flag_version\n  (flag_key, env, version, rules, salt, state)\nVALUES ('new-checkout', 'prod', 15,\n  '{\"rollout_bp\":0}', '9c1e', 'killed');\nINSERT INTO change_log\n  (env, env_version, flag_key, version, actor, reason)\nVALUES ('prod', 813, 'new-checkout', 15,\n  'oncall@', 'INC-441');\nNOTIFY flag_changes, 'prod:813';  COMMIT;", "sql", hl=(2, 3, 12))), [
 "C: The write, as SQL: the kill we'll follow later.",
 "C: First, the version number. It comes from a counter row for the environment, incremented inside the transaction. The row lock makes writers of one environment take turns, so numbers commit in order, with no gaps. I'm deliberately not using a database sequence: a sequence hands out numbers outside the transaction, so eight fourteen could commit before eight thirteen, and a rollback would leave a hole that never fills. At four hundred changes a day, a lock costs nothing.",
 "C: Then a new immutable flag version: fifteen, killed. Then the change log row, which is also the audit: who, why and the incident.",
 "C: And the notify, which PostgreSQL delivers only if the transaction commits. All of it happens, or none of it."])

S(plain("Data · what a relay reads", "Tail every change, or only the latest per flag",
  code("-- live tail: every change after 812, in order\nSELECT c.env_version, v.*\n  FROM change_log c JOIN flag_version v\n USING (flag_key, env, version)\n WHERE c.env = 'prod' AND c.env_version > 812\n ORDER BY c.env_version;\n-- catch-up: each changed flag once, latest wins\nSELECT DISTINCT ON (c.flag_key) c.env_version, v.*\n  FROM change_log c JOIN flag_version v\n USING (flag_key, env, version)\n WHERE c.env = 'prod' AND c.env_version > 812\n ORDER BY c.flag_key, c.env_version DESC;", "sql", hl=(6, 8, 12))), [
 "C: And the two reads. The live tail is every change after the relay's position, in version order: a range scan on environment and version.",
 "C: The catch-up read keeps only the newest row for each flag. That's safe because a flag version holds the flag's whole rule, not a diff, so the newest one makes every older one irrelevant. Challenge two uses it."])

S(dia("Data · the life of one flag", "A flag is born with an expiry date", "state-flag",
      cap="The lifecycle of one flag: proposed, rolling out, fully on, cleanup due, archived, or reverted"), [
 "C: And the life of one flag, because flags that never die are this system's slow failure.", P,
 "C: It's proposed, with a reason.", "[+2]",
 "C: Once approved, it rolls out: one, ten, fifty percent.", "[+2]",
 "C: If the SLOs hold, it's fully on, and both code branches are still alive.", "[+2]",
 "C: Thirty days at a hundred percent, and cleanup is due.", "[+2]",
 "C: When the old branch is deleted from the code, it's archived.", "[+3]",
 "C: And from rolling out, or from fully on, a breach or a kill sends it back to the previous version. Challenge five lives here, and challenge six's push."])
