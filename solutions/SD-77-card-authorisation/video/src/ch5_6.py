from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])

# ───────────────────────── 5 · when you don't need all this ─────────────────────────
chapter(5, "When you don't need all this", 4, "The simpler design, and the number where it stops being enough", [
 "C: Chapter five. Before the recap, the much simpler design that is correct for a small issuer, and the number where it stops being."])

zoom("Alternate path", "Let the processor decide, with our limits and rules", "alt",
  strip(("fixb", "How it works", "The processor in front of us already holds balances it can be sent, and runs a rules product. We upload limits and rules; it decides, holds and answers the network. A posting job applies the clearing file to the core ledger."),
        ("case", "What it gives up", "Our own model, inline burst counters, a fail table we own, rules live in minutes, and decisions we can replay: fraud stays near the processor's average.")), [
 "C: The alternate: no auth service, no auth store, no model.", P,
 "C: A limits sync that uploads our rules and limits to the processor.", P,
 "C: And a posting job that applies the clearing file to the core ledger.", P,
 "C: The processor already sees every authorisation and runs a rules product. We upload limits and rules, it decides, holds and answers the network, and our posting job applies the file. Notice that the clearing half of our design survives almost unchanged: the file is still the money.", P,
 "C: What it gives up: our own model, inline counters, a fail table we own, rules live in minutes, and decisions we can replay. Fraud stays near the processor's average."],
 cap="The alternate design: processor-hosted authorisation, with a limits sync and a posting job")

key("Alternate · the crossover", [
 "<b>1 basis point</b> of $45 × 20 M a day ≈ <b>$90 k a day</b> at our volume",
 "<b>At ~2 M authorisations a day</b> (~150/s at peak), 1 bp ≈ <b>$270 k a month</b>: about a team of six",
 "<b>Below that, let the processor decide</b>; above it, a basis point pays for the team"], [
 P, "C: The crossover is a fraud number, not a throughput number. One basis point of forty-five dollars times twenty million a day is about ninety thousand dollars a day at our volume.", P,
 "C: At about two million authorisations a day, around a hundred and fifty a second at peak, one basis point is about two hundred and seventy thousand dollars a month: roughly what a team of six costs.", P,
 "V: So below that volume, I'd let the processor decide and spend the team elsewhere. Above it, each basis point our own model saves pays for the team that runs it.", "[pause: 0.8]"],
 heading="When processor-hosted authorisation wins")

# ───────────────────────── 6 · recap ─────────────────────────
chapter(6, "Recap", 5, "The final design, the component views, the trade-offs, and follow-ups", [
 "C: Chapter six, the recap: the final container view, the two containers we opened, the data model once, the stack against its rivals, the mistakes and the follow-ups."])

stage("Recap · the final container view", "V3, with each mechanism on the box that owns it", "recap", [
 "C: Version three, its mechanisms one at a time.", P,
 "C: The auth service: a budget per step and a fail table.", P,
 "C: The auth store: one conditional reserve per network message.", P,
 "C: The model scorer: a sixty-millisecond cut-off.", P,
 "C: The rule service: versioned rule sets, rolled out in stages.", P,
 "C: Clearing and posting: exact, then fuzzy, then expiry.", P,
 "C: The feature store: counters incremented inline.", P,
 "C: The decision log: decisions written by an outbox.", P,
 "C: And the stream jobs: SLIs on decisions."], vtag="V3", cap="Final C4 container view (V3) with mechanism badges")

stage("Recap · inside the auth service", "Every component a challenge touched", "recap-auth", [
 "C: Inside the auth service.", P,
 "C: The mapper: the network reference is the key.", P,
 "C: The feature reader: increment and read in one trip.", P,
 "C: The rules engine: a versioned rule set.", P,
 "C: The model client: the cut-off.", P,
 "C: The fail policy: cells and caps.", P,
 "C: And the reserve writer: one transaction for the message and the hold."],
 cap="C4 component recap: inside the auth service")

stage("Recap · inside clearing and posting", "Every component a challenge touched", "recap-match", [
 "C: Inside clearing and posting.", P,
 "C: The loader: a checksum and record IDs.", P,
 "C: The exact matcher, by network reference.", P,
 "C: The fuzzy matcher, in a bounded window.", P,
 "C: The hold poster, from hold to posted.", P,
 "C: The ledger poster, keyed by record.", P,
 "C: And the expirer, which waits for the day's file."],
 cap="C4 component recap: inside clearing and posting")

stage("Recap · the data model, once", "Every table the design ended with", "erd-physical", [
 "C: The whole data model, once. From the requirements: accounts, holds, cards, decisions and rule sets. Challenge one added the message table; two, the hold's expiry and cleared amount, and clearing records; three, the degraded flag and exposure counters; four, card counters and the decision's features; five, the account's state, who decided, and clearing files; and six, the rule set's mode, slice and expiry."], cap="The whole physical model after six challenges")

S(plain("Recap · the trade-offs", "The stack, against its rivals", table(["Container", "Choice", "Rejected", "The deciding reason"], ST.summary(), "bt xs mx")), ST.summary_say() + [
 "N: Naming a product is not the signal. The property that rules out its rival is."])

S(plain("Recap · the mistakes", "What costs most in this round", table(["Mistake", "Instead"], [
  ["Debit the balance at authorisation", "a hold; the clearing file posts the real amount"],
  ["Read the balance, then write the hold", "one conditional write keyed by the network reference"],
  ["Treat a retry or an early reversal as new", "the reference is the key; tombstones for early reversals"],
  ["“Fail open” when the model is slow", "a budget, a cut-off, a fail table with a signed cap"],
  ["Decline advices that overdraw", "record them; over limit is an account state"],
  ["Watch CPU and errors", "approval rate by merchant category and rule version"]], "bt xs mx")), [
 "N: Six mistakes.", P,
 "N: Debiting at authorisation. Place a hold; the file moves the money.", P,
 "N: Reading the balance and then writing. Put the check inside the write.", P,
 "N: Treating a retry or an early reversal as new. The network's reference is the key.", P,
 "N: Failing open as a slogan. A budget, a cut-off, and a table someone signed.", P,
 "N: Declining advices. They are facts.", P,
 "N: And watching machines. Watch decisions."])

followups([
  ("Credit cards and a credit line", "available = limit − posted − holds; the reserve's check is unchanged"),
  ("Network tokens and mobile wallets", "a token-to-card map at the mapper; the token's own status checked first"),
  ("A second processor or network", "a second mapper to the same internal contract; references namespaced"),
  ("Disputes and chargebacks", "the decision log and the replayable features are the evidence"),
  ("Running it as teams", "authorisation, clearing, and fraud rules as three owners with one contract each")], [
 "C: Five follow-ups, and where each plugs in.", P,
 "C: Credit cards: available becomes the limit minus posted minus holds. The reserve's check is the same line.", P,
 "C: Network tokens and wallets: the mapper resolves the token to the card, and checks the token's own status first.", P,
 "C: A second processor: a second mapper to the same internal contract, with references namespaced by source.", P,
 "C: Disputes: the decision log with its replayable features is the evidence.", P,
 "C: And running it: authorisation, clearing, and fraud rules as three owners, each with one contract."])

key("The close", [
 "<b>Answer in milliseconds with a hold</b>: the check inside one write, keyed by the network's reference",
 "<b>Spend the deadline on what matters</b>: a cut-off, a fail table, and features counted inline",
 "<b>Let the ledger absorb what we did not decide</b>: advices recorded, the file posts the money"], [
 P, "V: Card authorisation is a promise made inside someone else's deadline. We answer in milliseconds with a hold, and the check lives inside one write keyed by the network's reference.",
 P, "V: We spend the deadline on what matters: a cut-off for the model, a fail table someone signed, and burst counters read inline.",
 P, "V: And we let the ledger absorb what we did not decide: advices are recorded, and the clearing file posts the money.", "[pause: 1.0]",
 "C: Thanks for watching. The written design, generated from this same script, is linked below."], heading="Card authorisation: a hold, not a debit")
