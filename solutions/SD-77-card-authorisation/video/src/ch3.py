from dsl import *
P = "[+]"

# ───────────────────────── 3 · API contracts and the data model, derived ─────────────────────────
chapter(3, "API and data model", 2, "Journeys → contracts → entities → columns, one step at a time", [
 "C: Chapter three. I won't write a finished API and finished tables. I'll walk each requirement as a journey, let the contract fall out of it, add a field only when something needs it, and then build the data model a few columns at a time."])

# ═════════ 3.1 · journeys → API ═════════
subchapter("3.1", "Journeys → API", ["N: Three point one: one journey per functional requirement. What is known at each step decides the contract."])

# ── FR1 · authorise ──
stage("3.1 · journey for FR1", "A card is tapped at a till", "j-auth", [
 "C: FR1, the core one. A cardholder is at a restaurant.", P,
 "C: Monday, twenty fourteen: they tap the card for sixty dollars.", P,
 "C: What does the network know at that moment? The card's token, the amount, the merchant and its category, and its own reference for this message, R-fifty-five twenty-one.", P,
 "C: It asks us: authorise R-fifty-five twenty-one, sixty dollars, a restaurant, chip.", P,
 "C: We check what is available on the account, and hold sixty.", P,
 "C: We answer approved, with an approval code, in ninety milliseconds. Synchronous, because the network waits.", P,
 "C: And note what did not happen: no money moved. We made a promise of sixty dollars."],
 cap="Journey FR1: the network asks, we hold the amount and answer synchronously")

api_build("3.1 · contract for FR1", "Authorise, as our edge maps it, one field at a time", "Authorise", [
  ("Authorise   # ISO 8583 0100, mapped", ("FR1",)),
  ("  network_ref: R-5521", ("S2",)),
  ("  token: tok_8f3a", ("FR1",)),
  ("  amount: 6000   currency: USD", ("S1",)),
  ("  mcc: 5812  merchant: m-311  entry: chip", ("FR1",)),
  ("  original_ref: null  # for incrementals", ("FR1",)),
  ("→ decision: approve   reason: 00", ("FR1",)),
  ("  auth_code: 4F21", ("matcher",))], [
 "C: Now the contract, field by field. The processor speaks ISO 8583; our edge maps every message to one internal shape, so nothing past the edge knows about bitmaps.", P,
 "C: Authorise: the request type.", P,
 f"C: The network's reference. Every retry of this message carries the same one, so it is the key {ps('S2')} needs.", P,
 "C: The card token, never the number: it finds the card and through it the account.", P,
 f"C: The amount in cents and the currency, which {ps('S1')} checks against what is available.", P,
 "C: The merchant category code, the merchant and the entry mode: chip, contactless or online. Rules and the model need them.", P,
 "C: An original reference, empty here. On an incremental authorisation, like the tip, it points at the hold to raise.", P,
 "C: The answer: approve or decline, with a reason code.", P,
 "C: And an approval code. The clearing record will carry it back, days later, which helps the matcher."])

# ── FR2 · reverse and advise ──
stage("3.1 · journey for FR2", "A cancel, and a decision someone else made", "j-reverse", [
 "C: FR2. Two kinds of message that change a hold after the fact.", P,
 "C: The merchant voided a purchase. The network knows the original reference.", P,
 "C: It sends a reversal, with its own reference, pointing at the original.", P,
 "C: We release the hold of the original.", P,
 "C: And acknowledge.", P,
 "C: The other kind: at two in the morning we were unreachable, and the network approved R-seventy-oh-one on our behalf.", P,
 "C: It tells us with an advice: approved by stand-in, forty dollars.", P,
 "C: We record a hold of forty, whatever the balance. Chapter two's sixth number: it is a fact, not a request.", P,
 "C: And acknowledge."],
 cap="Journey FR2: a reversal releases a hold; an advice records a decision the network made")

api_build("3.1 · contract for FR2", "Reversal: pointing at the message it undoes", "Reversal", [
  ("Reversal   # ISO 8583 0400", ("FR2",)),
  ("  network_ref: R-6611", ("S2",)),
  ("  original_ref: R-6610", ("FR2",)),
  ("  amount: 2500", ("FR2",)),
  ("→ ack", ("FR2",))], [
 "C: The reversal contract.", P,
 "C: A reversal.", P,
 "C: Its own network reference: a reversal can be retried too.", P,
 "C: The original it undoes. That is how it finds the hold, not by amount.", P,
 "C: The amount: a partial reversal releases part of the hold.", P,
 "C: And an acknowledgement. Nothing to decide."])

api_build("3.1 · contract for FR2, advice", "Advice: the network tells us what it decided", "Advice", [
  ("Advice   # ISO 8583 0120", ("FR2",)),
  ("  network_ref: R-7001", ("S2",)),
  ("  decided_by: stand-in   decision: approve", ("FR2",)),
  ("  amount: 4000", ("FR2",)),
  ("→ ack, always", ("FR2",))], [
 "C: And the advice.", P,
 "C: An advice.", P,
 "C: Its reference, which, if we were never reached, is the reference of the authorisation we never saw.", P,
 "C: Who decided, and what: stand-in, approve.", P,
 "C: The amount.", P,
 "C: And the answer is always an acknowledgement. There is no field for declining an advice, and that turns out to matter."])

# ── FR3 · clear ──
stage("3.1 · journey for FR3", "The daily file turns a promise into money", "j-clear", [
 "C: FR3, clearing. Nobody calls us; we fetch.", P,
 "C: Thursday at four, we fetch the day's file from the network's clearing side.", P,
 "C: Ten million records. One of them is C-eighty-eight: it refers to R-fifty-five twenty-one, for seventy-two dollars.", P,
 "C: We find the hold of R-fifty-five twenty-one, which was sixty.", P,
 "C: We post seventy-two and release the hold.", P,
 "C: And post seventy-two to the core ledger, with C-eighty-eight as the posting ID.", P,
 "C: The file is the money; the hold was the promise."],
 cap="Journey FR3: fetch the file, find the hold, post the real amount, release the hold")

api_build("3.1 · contract for FR3", "One clearing record, the line we match on", "ClearingRecord", [
  ("ClearingRecord   # one line of the file", ("FR3",)),
  ("  record_id: C-88", ("S2",)),
  ("  network_ref: R-5521   auth_code: 4F21", ("matcher",)),
  ("  token, merchant: m-311, date: Mon", ("matcher",)),
  ("  amount: 7200", ("FR3",))], [
 "C: The record contract, as the file defines it.", P,
 "C: One line of the daily file.", P,
 f"C: Its own record ID: a file can be sent twice, and {ps('S2')} says one posting per record.", P,
 "C: The network reference and the approval code from Monday: the matcher's strong keys.", P,
 "C: The card token, merchant and date: the weak keys, for the records whose reference is missing.", P,
 "C: And the real amount, which is the only one that moves money."])

api_build("3.1 · contract for FR3, posting", "Post to the core ledger, keyed by the record", "Post", [
  ("Post   # gRPC to the core ledger", ("FR3",)),
  ("  posting_id: C-88   # = record_id", ("ledger",)),
  ("  account_id: A-19   amount: -7200", ("FR3",)),
  ("→ posted | already_posted", ("S2",))], [
 "C: And the call to the core ledger.", P,
 "C: Post.", P,
 "C: The posting ID is the clearing record's ID, so the ledger itself can refuse a second posting.", P,
 "C: The account and the amount.", P,
 "C: The answer: posted, or already posted. A retry is harmless."])

# ── FR4 · change rules ──
stage("3.1 · journey for FR4", "An analyst changes the rules, without a deploy", "j-rules", [
 "C: FR4, the one with a human in it.", P,
 "C: An analyst knows the change and which version of the rules it edits.", P,
 "C: They submit a rule set derived from version fourteen: decline one-dollar tests followed by four hundred dollars.", P,
 "C: It is stored as version fifteen, not live.", P,
 "C: They promote it.", P,
 "C: The rule service pushes a snapshot of fifteen to every instance of the auth service.", P,
 "C: And every decision from then on records: rule set fifteen."],
 cap="Journey FR4: a new version, stored, promoted, pushed; every decision records it")

api_build("3.1 · API for FR4", "A rule set is a version, not an edit", "POST rulesets", [
  ("POST /v1/rulesets", ("FR4",)),
  ('{"parent": 14,', ("S3",)),
  (' "rules": ["amount > 300 && tests > 0"]}', ("FR4",)),
  ('→ 201 {"version": 15}', ("S3",)),
  ("POST /v1/rulesets/15:promote", ("FR4",))], [
 "C: The rule contract.", P,
 "C: POST a rule set.", P,
 f"C: Its parent version, so a change is a new version and never an edit in place. {ps('S3')} needs every old version to stay readable.", P,
 "C: The rules, as expressions in a small, sandboxed language. Data, not code.", P,
 "C: The answer: version fifteen, created.", P,
 "C: And a separate promote call, so storing and going live are two steps."])

S(plain("3.1 · the field audit", "What is not in the contract, said out loud", cards(
  ("red", "the card number", "The processor's vault keeps it; a token is enough. Card data stays out of our scope."),
  ("red", "the cardholder's name", "No rule or model here needs it; it would only widen what we must protect."),
  ("red", "the balance in the answer", "The network needs yes or no; a balance would leak through every merchant."),
  ("red", "a decline of an advice", "The network has already decided; we can only record it."), cols=2)), [
 "C: And what I'm leaving out, because an interviewer will ask.", P,
 "C: The card number: no. The processor's vault keeps it, and a token is enough. That keeps card data out of our scope.", P,
 "C: The cardholder's name: no requirement here needs it.", P,
 "C: The balance in the answer: no. The network needs yes or no, and a balance would leak to every merchant.", P,
 "C: And a way to decline an advice: no. The network has already decided.",
 "N: A field with no requirement behind it is a question the interviewer gets to ask you."])

S(plain("3.1 · all the interfaces", "Six contracts, each from one requirement", table(["Interface", "Answer", "From"], [
  ["<code>Authorise</code> (incl. incremental)", "approve / decline, <code>auth_code</code>", "FR1"],
  ["<code>Reversal</code>", "ack", "FR2"],
  ["<code>Advice</code>", "ack, always", "FR2"],
  ["<code>ClearingRecord</code> in the daily file", "a match, a posting", "FR3"],
  ["<code>Post</code> to the core ledger, by <code>posting_id</code>", "posted / already posted", "FR3"],
  ["<code>POST /v1/rulesets</code> · <code>…:promote</code>", "201 <code>version</code>", "FR4"]], "bt sm")), [
 "C: All of it on one slide.", P,
 "C: Authorise, including incremental.", P,
 "C: Reversal.", P,
 "C: Advice.", P,
 "C: The clearing record.", P,
 "C: The posting to the ledger.", P,
 "C: And rule sets. Challenges will add a few fields, and each time I'll mark it new."])

# ═════════ 3.2 · entities and names ═════════
subchapter("3.2", "Entities and names", ["N: Three point two: which things exist, how they relate, and why each has that name."])

stage("3.2 · conceptual model", "The things the journeys talked about", "erd-concept", [
 "C: The conceptual model, identity only.", P,
 "C: In the middle, the hold, identified by its own ID.", P,
 "C: An account carries many holds; every hold belongs to exactly one account.", P,
 "C: A message, identified by the network's reference, creates or changes at most one hold. A reversal creates none.", P,
 "C: An account has several cards: the family's, or a fleet's two thousand.", P,
 "C: A clearing record settles a hold: usually one per hold, sometimes several for a split shipment, and sometimes none.", P,
 "C: A decision answers exactly one message.", P,
 "C: Now read the note: one network reference changes money at most once. That cardinality is the second safety property."],
 cap="Conceptual model (Chen): the protected cardinality is one network reference to at most one effect")

S(plain("3.2 · naming · hold", "Why it is a hold, not a debit or a payment", table(["Candidate name", "What it would mean", "Verdict"], [
  ["debit", "money left the account", "wrong: nothing moved; the amount may change or never clear"],
  ["payment", "money reached the merchant", "wrong: that is settlement, days later, not ours"],
  ("pick", ["<b>hold</b>", "money reserved against available balance", "it ends exactly once: cleared, reversed or expired"])], "bt sm") +
  line("available = posted − active holds: the one line of arithmetic this design protects.", "a")), [
 "C: Naming matters here.", P,
 "C: Debit would mean money left the account. It hasn't, and the amount may change.", P,
 "C: Payment would mean the merchant got paid. That's settlement, days later, and not ours.", P,
 "C: So it's a hold: money reserved, which ends exactly once.", P,
 "C: And the arithmetic it gives us: available equals posted minus active holds."])

S(plain("3.2 · naming · message and hold", "What the network said, and what it did to money", table(["Thing", "Key", "How many", "Entity"], [
  ["an authorisation, reversal, advice, retry", "the network's reference", "one per arrival, even a repeat", "<b>message</b>"],
  ["money reserved on an account", "our hold ID", "at most one per authorisation", "<b>hold</b>"]], "bt sm") +
  line("A retry is a second arrival of the same message, never a second hold.", "a")), [
 "C: Message and hold look like one thing and aren't.", P,
 "C: A message is what the network said: an authorisation, a reversal, an advice. Its key is the network's reference.", P,
 "C: A hold is what happened to money. At most one per authorisation, and none for a reversal.", P,
 "C: Keeping them apart is what lets a retry be a second arrival of the same message, never a second hold."])

S(plain("3.2 · naming · decision and rule set", "One answer, and the logic version that produced it", table(["Thing", "Changes", "Kept", "Entity"], [
  ["approve or decline, with inputs and features", "never: written once", "7 years", "<b>decision</b>"],
  ["the rules analysts write", "several times a day, as versions", "every version", "<b>ruleset</b>"]], "bt sm") +
  line("A decision names its rule-set version: replaying it needs that version, unchanged.", "a")), [
 "C: Last pair: decision and rule set.", P,
 "C: A decision is written once and kept seven years, with its inputs.", P,
 "C: A rule set changes several times a day, so each change is a new version, and no version is ever edited.", P,
 "C: So a decision names its rule-set version, and replaying it later needs that exact version."])

# ═════════ 3.3 · the physical model, column group by column group ═════════
subchapter("3.3", "The physical model", ["N: Three point three: the physical model, a few columns at a time, each with the reason it exists."])

stage("3.3 · physical · account and hold", "The two tables the FR1 journey needs", "erd-3a", [
 "C: The account and the hold first, from the authorise journey.", P,
 "C: The account table.", P,
 "C: Keyed by account, with the posted balance and the total of active holds. Available is posted minus holds, computed, never stored twice.", P,
 "C: The hold table.", P,
 "C: Keyed by account first, then hold ID: every hold lives in its account's partition, which is estimate two.", P,
 "C: Its amount and its state."],
 cap="Physical model, step 1: account and hold, both keyed by account")

stage("3.3 · physical · the rest of FR1 to FR4", "Cards, the network's keys, decisions and rule sets", "erd-3b", [
 "C: Then the other requirements, on the same picture.", P,
 "C: Cards, keyed by token, pointing at one account, with a status and limits.", P,
 "C: On the hold: the network reference, unique; the approval code; and the merchant category. Clearing needs the first two, expiry the third.", P,
 "C: Decisions: the reference they answer, the result, and the rule-set version.", P,
 "C: And rule sets: version, parent, and the rules themselves."],
 cap="Physical model, step 2: cards, the hold's network keys, decisions, rule sets")

S(dia("3.3 · the lifecycle", "What the hold's state column holds, from the requirements alone", "state-hold-v1",
      cap="A hold's lifecycle from the requirements: approved, then cleared or reversed"), [
 "C: The lifecycle of the hold's state, from the requirements alone.", P,
 "C: It starts approved: the hold is placed.", "[+2]",
 "C: A clearing record arrives: cleared.", "[+2]",
 "C: Or a reversal: released.",
 "N: Not here yet: holds that never clear, and amounts that change. Each arrives with its challenge."])
