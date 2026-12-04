from dsl import *
P = "[+]"

# ───────────────────────── 3 · API contracts and the data model, derived (GUIDELINES §3.4, §3.5) ─────────────────────────
chapter(3, "API and data model", 2, "Journeys → contracts → entities → columns, one step at a time", [
 "C: Chapter three. I won't write a finished API and five finished tables. I'll walk each requirement as a journey, let the contract fall out of it, and add each field only when something needs it. Then the entities, their names, and the columns, one group at a time."])

# ═════════ 3.1 · journeys → API ═════════
subchapter("3.1", "Journeys → API", ["N: Three point one: one journey per functional requirement. Watch what is known at each step; that is what decides the contract."])

# ── FR1 · evaluate (the hot path, first) ──
stage("3.1 · journey for FR1", "A checkout handler asks one question, two hundred million times a second", "j-eval", [
 "C: FR1 first, because it runs two hundred million times a second. A checkout handler is about to render the page.", P,
 "C: What does it know? The flag's name, the user, and what it did before the flag existed. It calls the SDK, in process.", P,
 "C: The SDK reads the flag from the ruleset in memory: one pointer, no lock.", P,
 "C: It gets the rules: the beta segment first, then ten percent of everyone else.", P,
 "C: User forty-four eleven isn't in beta, so it has to decide the ten percent. And it must decide it the same way on every request and every server. That's a question I'll answer in two slides.", P,
 "C: It answers true, in about a microsecond, with no network."],
 cap="Journey FR1: from what the handler knows to a variant, in memory, in ~1 µs")

api_build("3.1 · API for FR1", "flag(): a function call, built one argument at a time", "flag()", [
  ('flag("new-checkout",', ("FR1",)),
  ('     user={"key": "u-4411",', ("FR1", "S3")),
  ('           "country": "DE", "app": "4.9"},', ("FR1",)),
  ("     default=False)", ("S2",)),
  ("→ True       # never blocks, never throws", ("S1", "FR1"))], [
 "C: The contract falls out of the journey. It isn't HTTP at all: it's a function, because estimate one ruled out the network.", P,
 "C: The flag's key: what FR1 evaluates.", P,
 f"C: The user's key: the one attribute every percentage is computed from, so it's what {ps('S3')} depends on.", P,
 "C: The attributes the rules can target: country, app version. The caller passes what it already has; the SDK never looks anything up.", P,
 f"C: A default the caller chooses, for the day the SDK has no ruleset at all. That's {ps('S2')}, built into the signature.", P,
 f"C: And it returns a variant. It never blocks and never throws: on any problem it returns the default. {ps('S1')}."], lang="pseudo", label="SDK")

S(plain("3.1 · the field audit", "What the evaluation call does not take, and why I say it out loud", cards(
  ("red", "e-mail, name", "Not needed by any rule here; a hashed key is enough, and on phones it must never be there (challenge 3)."),
  ("red", "a timeout", "There is no I/O to time out. A timeout parameter would invite one."),
  ("red", "an exposure callback", "No requirement in scope; the counters that need it arrive in challenge 5."),
  ("red", "the reason, on every call", "FR4 asks for it, but rarely: explain is its own call, so the hot path returns one value."), cols=2)), [
 "C: The fields I'm leaving out, said aloud, because an interviewer will ask.", P,
 "C: E-mail or name: no rule here needs it. A key is enough, and on a phone it must never be there.", P,
 "C: A timeout: there's no I/O to time out, and a timeout parameter would invite someone to add some.", P,
 "C: An exposure callback per check: no requirement in scope needs it. The counters arrive in challenge five.", P,
 "C: And the reason for the decision on every call: FR4 asks for it, but rarely. It gets its own call, so the hot path returns one value.",
 "N: A field with no requirement behind it is a question the interviewer gets to ask you. Cut it first."])

S(plain("3.1 · how a percentage is computed", "Four ways to pick the 10 %, one picked", table(["Approach", "Stable for a user", "Cost", "Fails when"], [
  ["A · <code>random() &lt; 0.10</code> per check", "no", "none", "always: a user flips per request"],
  ["B · <code>hash(user) mod 100</code>", "yes", "one hash", "every flag picks the same 1 % of users"],
  ["C · a stored assignment per user", "yes", "a lookup per check", "100 M × 5,000 rows; the network is back"],
  ("pick", ["<b>D · <code>hash(salt + key) mod 10,000</code></b>", "yes, per flag", "one hash", "the key changes: logged out, then in"])], "bt xs mx") +
  line("The variant is a function of the rule and the user, never of the server or the moment.", "a")), [
 f"C: The question from the journey: how does the SDK pick ten percent of users, the same way everywhere? It's {ps('S3')}, and it decides one field of the data model, so I settle it now.", P,
 "C: A, a random number per check. Ten percent of requests, not of users: one user gets the new checkout, refreshes, and gets the old one.", P,
 "C: B, the user's hash modulo a hundred. Stable, but every flag in the company picks the same unlucky one percent first.", P,
 "C: C, a stored assignment per user. Stable, but a hundred million users times five thousand flags, and a lookup per check brings back the network that estimate one ruled out.", P,
 "C: D, which I pick: a hash of a per-flag salt and the user key, modulo ten thousand. One hash, in process, and a different ten percent for every flag.", P,
 "V: The variant is a function of the rule and the user, never of the server or the moment."])

S(dia("3.1 · as a picture", "A rollout only ever adds users", "bucketing", cap="Ten thousand buckets: 10 % is buckets 0 to 999; 20 % keeps them and adds a thousand more"), [
 "C: As a picture. Ten thousand buckets. At ten percent, buckets zero to nine hundred ninety-nine get the new checkout. At twenty percent, those stay, and a thousand more join. User forty-four eleven hashes to bucket seven thirty-one: in at ten percent, in at twenty, on every server and after every restart."])

S(plain("3.1 · the math", "Why this hash, 10,000 buckets and a salt",
  tex(r"b = \mathrm{murmur3}(\mathit{salt} + \mathit{key}) \bmod 10000 \qquad \mathit{on} \iff b < \mathit{rollout\_bp}") +
  table(["Choice", "Why", "Without it"], [
  ["<b>murmur3</b>", "avalanche: any key spreads evenly over 0 … 2³² − 1, in about 10 ns", "sequential IDs and e-mails cluster"],
  ["<b>10,000</b> buckets", "1 bucket = 0.01 % = 10,000 users: <code>b &lt; 5</code> is 0.05 %", "mod 100: the first step is 1 M users"],
  ["<b>salt</b> per flag", "buckets independent across flags: P(A and B) = P(A) · P(B)", "one unlucky cohort gets every canary"],
  ["<b>b &lt; rollout_bp</b>", "b ignores the rollout: [0, 999] sits inside [0, 1999]", "10 → 20 % flips users back"]], "bt xs mx")), [
 "C: The same decision as math, because each piece is there for a reason.", P,
 "C: Why a hash like Murmur three? User keys aren't uniform: sequential I-Ds, time-ordered U-U-I-Ds, e-mail addresses. Its avalanche property means a one-bit change in the key changes about half the output bits, so any kind of key spreads evenly, in about ten nanoseconds. It isn't cryptographic and doesn't need to be.", P,
 "C: Why ten thousand and not a hundred? With a hundred, the smallest step is one percent: a million users. Far too big for a first canary. With ten thousand, one bucket is a basis point, ten thousand users. That's the smaller number from chapter two's summary.", P,
 "C: Why a salt? Without it, a user's bucket is the same for every flag, so the same early cohort gets every buggy canary, and two experiments always pick the same people. With a salt per flag, the buckets of two flags are independent. Changing a salt re-randomises an experiment, so it counts as a change to the rule.", P,
 "C: And why is it monotonic? The bucket doesn't depend on the rollout at all. Ten percent is zero to nine ninety-nine; twenty percent is zero to nineteen ninety-nine, which contains it. Raising the number only adds users. Rolling back from twenty to ten removes exactly the users who joined last."])

S(plain("3.1 · evaluation, as pseudocode", "Rules, then the hash: no I/O anywhere",
  pseudo("def flag(key, user, default):\n    f = ruleset.get(key)          # one immutable map\n    if f is None: return default\n    for rule in f.rules:\n        if rule.matches(user):\n            return rule.variant\n    b = murmur3(f.salt + user.key) % 10000\n    if b < f.rollout_bp:      # 10 % = 1000\n        return f.on\n    return f.off", hl=(2, 7, 8))), [
 "C: As pseudocode, the key lines marked.",
 "C: Line two: one immutable map, read without a lock. Line seven: the bucket, from the salt and the user key. Line eight: the rollout in basis points, a threshold on the bucket.",
 "C: No input but the rule and the user, and no I/O: the same answer anywhere, any time. Every SDK language implements this one spec, checked by shared test vectors, so a Go service and an iOS app put user forty-four eleven in the same bucket.",
 "N: The obvious algorithm is decided here, before version one, because the requirements already demand it. The challenges are for what the requirements don't settle."])

# ── FR2 · deliver (V1: a poll) ──
stage("3.1 · journey for FR2", "How the ruleset gets into memory: the simplest way", "j-poll", [
 "C: FR2: delivery. The simplest thing that could work, and the one V1 will use.", P,
 "C: Each SDK, every thirty seconds, on its own clock,", P,
 "C: asks the flag service for its service's ruleset.", P,
 "C: The flag service reads the latest version of the three hundred flags checkout uses,", P,
 "C: as of one environment version, eight twelve.", P,
 "C: And answers with the whole ruleset: three hundred kilobytes.", P,
 "C: The SDK builds a new immutable ruleset and swaps one pointer. Chapter two already priced this: a hundred megabytes a second, and thirty seconds for a kill. Challenge one breaks it."],
 cap="Journey FR2 in V1: a poll every 30 s, the whole ruleset each time")

api_build("3.1 · API for FR2", "GET /v1/rulesets, one field at a time", "GET /v1/rulesets", [
  ("GET /v1/rulesets/prod/checkout", ("FR2",)),
  ("HTTP/1.1 200 OK", ("FR2",)),
  ('{"env_version": 812,', ("L2", "sdk")),
  (' "flags": [{"key": "new-checkout",', ("FR1",)),
  ('   "v": 14, "rules": [...],', ("FR1", "FR4")),
  ('   "rollout_bp": 1000, "salt": "9c1e"}]}', ("S3",))], [
 "C: The contract.", P,
 "C: GET v1 rulesets, by environment and service, so a service downloads its three hundred flags, not five thousand.", P,
 "C: A synchronous two hundred: it's a read of state that already exists.", P,
 f"C: The environment version the ruleset was built from. The SDK reports it, which is how we'll know whether a server is behind: {ps('L2')}.", P,
 "C: The flags, by key,", P,
 "C: each with its own version and its ordered rules. The flag's version is what explain will cite.", P,
 f"C: And the rollout in basis points with the flag's salt: the two numbers the hash needs, so every SDK computes the same bucket. {ps('S3')}."])

# ── FR3 · change and kill ──
stage("3.1 · journey for FR3", "An engineer raises a rollout: one transaction", "j-change", [
 "C: FR3: a change. An engineer raises new checkout from ten to twenty percent.", P,
 "C: The request carries the version they were looking at, fourteen, and a reason.", P,
 "C: The flag service checks that fourteen is still current. If someone else saved in between, this edit would silently overwrite theirs.", P,
 "C: Then one transaction: the next environment version, eight thirteen, flag version fifteen, and a change row.", P,
 "C: Committed.", P,
 "C: It answers with both numbers.", P,
 "C: A kill is the same write with the rollout at zero. In V1 nothing distinguishes them, and that's on purpose: challenge four will."],
 cap="Journey FR3: a change is checked against the version it was made from, then committed in one transaction")

api_build("3.1 · API for FR3", "PUT a change, POST a kill", "change-kill", [
  ("PUT /v1/flags/new-checkout/envs/prod", ("FR3",)),
  ('If-Match: "14"', ("FR3",)),
  ('{"rules": [...], "rollout_bp": 2000,', ("FR3",)),
  (' "reason": "24 h clean at 10 %"}', ("FR4",)),
  ('200 OK  {"version": 15,\n         "env_version": 813}', ("FR3", "FR4")),
  ("POST /v1/flags/new-checkout/kill", ("FR3", "L1")),
  ('{"env": "prod", "incident": "INC-441"}', ("FR4",))], [
 "C: The contract, field by field.", P,
 "C: PUT the flag's definition in one environment. PUT, because saving the same definition twice is the same as saving it once.", P,
 "C: If-Match, with the version the editor was looking at. Two engineers editing at once get a four-twelve instead of a lost update.", P,
 "C: The rules and the rollout: what FR3 changes.", P,
 "C: A reason, required, because FR4 asks who changed what and why.", P,
 "C: A two hundred with the flag's new version and the environment's. In V1 the change is live the moment it commits.", P,
 f"C: And a kill: its own verb, so it can have its own path later. {ps('L1')} is about this call.", P,
 "C: It carries the environment and an incident, for the audit."])

# ── FR4 · audit and explain ──
stage("3.1 · journey for FR4", "Why did this user get that variant?", "j-explain", [
 "C: FR4: a PM asks why user forty-four eleven saw the new checkout at two o'clock.", P,
 "C: The flag service asks the store which environment version was live at two.", P,
 "C: Eight thirteen: new checkout version fifteen, at twenty percent.", P,
 "C: It runs the SDK's own evaluator on that version and that user. Same code, so the same answer.", P,
 "C: True: the rollout rule, bucket seven thirty-one is below two thousand, changed by an engineer at eleven oh two. Audit and explanation come from the same immutable rows.", "[+*]"],
 cap="Journey FR4: the version live at that moment, the same evaluator, and the change that made it")

api_build("3.1 · API for FR4", "GET /v1/explain, one field at a time", "GET /v1/explain", [
  ("GET /v1/explain?flag=new-checkout", ("FR4",)),
  ("    &user=u-4411&at=2026-12-02T14:00Z", ("FR4", "S3")),
  ("HTTP/1.1 200 OK", ("FR4",)),
  ('{"variant": true, "rule": "rollout",', ("FR4",)),
  (' "bucket": 731, "version": 15,', ("FR4", "S3")),
  (' "changed_by": "eng@", "reason": "..."}', ("FR4",))], [
 "C: The contract.", P,
 "C: GET explain, for a flag,", P,
 f"C: a user and a moment. Because the bucket is a pure function, {ps('S3')}, the answer is reproducible after the fact.", P,
 "C: A two hundred.", P,
 "C: The variant and the rule that chose it,", P,
 "C: the bucket and the flag's version,", P,
 "C: and who made that version, and why: the audit, joined in."])

S(plain("3.1 · every interface", "Six contracts, each tagged with what needs it", table(["Interface", "Serves", "The deciding field or choice"], [
  ["<code>flag(key, user, default)</code>", "FR1", "in process; never blocks, never throws"],
  ["<code>GET /v1/rulesets/{env}/{service}</code>", "FR2", "per service; carries <code>env_version</code> (V1: polled every 30 s)"],
  ["<code>POST /v1/evaluate</code> (phones, V1)", "FR1, FR2", "user in, values out: the simplest thing for a phone"],
  ["<code>PUT /v1/flags/{key}/envs/{env}</code>", "FR3", "<code>If-Match</code>; a reason; live at once in V1"],
  ["<code>POST /v1/flags/{key}/kill</code>", "FR3", "its own verb, for its own path later"],
  ["<code>GET /v1/explain</code> · <code>GET …/history</code>", "FR4", "the version live then, the same evaluator"]], "bt xs mx")), [
 "C: All the interfaces on one slide.", P,
 "C: Evaluate, in process.", P,
 "C: Deliver, per service, carrying the environment version.", P,
 "C: And for phones, in V1, the simplest thing: send the user, get the values back. Chapter two already warned what that does at fifty thousand a second.", P,
 "C: Change, guarded by If-Match, with a reason.", P,
 "C: Kill, its own verb.", P,
 "C: And explain and history for FR4."])

# ═════════ 3.2 · entities and names ═════════
subchapter("3.2", "Entities and names", ["N: Three point two: which things the journeys talk about, how they relate, and why each is called what it is."])

stage("3.2 · conceptual model", "Four things, and one sequence that must not have holes", "erd-concept", [
 "C: The journeys talk about four things. Identity only.", P,
 "C: A service, by name.", P,
 "C: A flag, by key, with its kind.", P,
 "C: A service uses many flags, and a flag is used by many services.", P,
 "C: A version: one definition of a flag in one environment. It can't exist without its flag, so it's weak, identified by environment and number within it.", P,
 "C: A flag has many versions; every version belongs to one flag.", P,
 "C: A change, identified by its environment version, with who made it.", P,
 "C: And each change makes exactly one version, and each version comes from exactly one change. Read the note: that one-to-one, and the gapless sequence of environment versions, is the property delivery will protect.", "[+*]"],
 cap="Conceptual model (Chen): SERVICE uses FLAG (N:M); FLAG has VERSIONs; each VERSION made by exactly one CHANGE")

S(plain("3.2 · naming and boundaries", "Two version numbers, and four copies of a flag", table(["Name", "What it is", "Store", "Truth?"], [
  ["<b>flag</b>", "identity: key, kind, owner, default", "PostgreSQL row", "<b>yes</b>"],
  ["<b>flag_version</b>", "one immutable definition: new-checkout v15 in prod", "PostgreSQL row", "<b>yes</b>"],
  ["<b>change_log</b>", "env_version 813: the order of every change, and the audit", "PostgreSQL row", "<b>yes</b>"],
  ["<b>ruleset</b>", "~300 flags compiled for one service, as of one env_version", "SDK memory", "derived"]], "bt sm") +
  line("<code>version</code> counts one flag's edits (15); <code>env_version</code> counts every change in an environment (813). Delivery speaks only <code>env_version</code>.", "a")), [
 "C: A naming question before any table, because this system has two version numbers and they must never be confused.", P,
 "C: The flag: identity. Key, kind, owner, default.", P,
 "C: A flag version: one immutable definition, new checkout version fifteen in prod. A change never edits it; it adds the next one.", P,
 "C: The change log: environment version eight thirteen. The order of every change in an environment, and at the same time the audit. Chapter two's audit is two gigabytes in seven years, so it lives here, in the same transaction.", P,
 "C: And the ruleset: three hundred flags compiled for one service, as of one environment version. Derived, in memory, rebuildable from the rows above.", P,
 "C: So: version counts one flag's edits, fifteen. Environment version counts every change in an environment, eight thirteen. Delivery only ever speaks the environment version, because it's a claim about the whole ruleset."])

# ═════════ 3.3 · the physical model, column group by column group ═════════
subchapter("3.3", "The physical model", ["N: Three point three: the same physical model, built a few columns at a time. Each column appears with the reason it exists, and not before."])

stage("3.3 · physical · flag and flag_version", "Identity, and an immutable definition per environment", "erd-3a", [
 "C: The flag, from the FR3 journey.", P,
 "C: Its key.", P,
 "C: Its kind, release, kill or config; its owner; and its default, the old behaviour from the primer.", P,
 "C: The flag version, keyed by flag, environment and version: immutable.", P,
 "C: Its rules, its rollout in basis points, and its salt: exactly what the hash in three point one needs, and what the ruleset contract carries.", P,
 "C: And its state: on, or killed."],
 cap="Physical model, step 1: flag (identity) and flag_version (immutable rules, rollout_bp, salt)")

stage("3.3 · physical · the change log, the counter, the ruleset", "The order of changes, and the copy every SDK holds", "erd-3b", [
 "C: Three additions, on the same picture.", P,
 "C: The change log, from FR3 and FR4: keyed by environment and environment version, pointing at the flag version it made, with the actor and the reason. One row is both the delivery order and the audit.", P,
 "C: The environment head: one row per environment holding its current version. Estimate five: its row lock is what makes versions commit in order, without gaps.", P,
 "C: And the ruleset in each SDK's memory: its environment version and the compiled flags. Derived, never edited in place."],
 cap="Physical model, step 2: change_log, env_head (one counter row), and the ruleset in SDK memory")

S(plain("3.3 · a change, as SQL", "One transaction: the counter, the version, the audit row",
  code("BEGIN;\nUPDATE env_head SET version = version + 1  -- row lock\n WHERE env = 'prod' RETURNING version;     -- 813\nINSERT INTO flag_version (flag_key, env, version,\n  rules, rollout_bp, salt, state) VALUES\n  ('new-checkout', 'prod', 15, '[...]',\n   2000, '9c1e', 'on');\nINSERT INTO change_log\n  (env, env_version, flag_key, version, actor, reason)\nVALUES ('prod', 813, 'new-checkout', 15,\n  'eng@', '24 h clean at 10 %');\nCOMMIT;", "sql", hl=(2, 3, 12))), [
 "C: The write, as SQL.",
 "C: First the counter row, incremented inside the transaction. Its row lock makes writers of one environment take turns, so eight thirteen commits before eight fourteen exists, and a rollback gives its number back. Estimate five said the queueing costs nothing at a third of a change per second.",
 "C: Then the new immutable flag version, fifteen. Then the change row: who and why.",
 "C: All of it commits, or none of it. An audit row can never be missing for a live change."])

S(dia("3.3 · the life of one flag", "What a flag can be, from the FRs alone", "state-flag",
      cap="A flag's lifecycle as the requirements define it: off, rolling out, fully on, archived, or killed"), [
 "C: And the life of one flag, from the requirements alone.", P,
 "C: It's created off: everyone gets the default.", "[+2]",
 "C: A rollout above zero puts it in rolling out.", "[+2]",
 "C: At a hundred percent it's fully on, and both code branches are still alive.", "[+2]",
 "C: When the old branch is removed from the code, it's archived.", "[+2]",
 "C: And from rolling out or fully on, a kill sends it to killed: rollout zero, at once.", "[+*]",
 "N: Notice what is not here: no approvals, no staged regions, no snapshot, no expiry. Each of those answers a problem we haven't met yet. They arrive in the challenge that needs them."])
