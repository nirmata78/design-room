from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 6   # challenges

# ───────────────────────── 4 · C4 evolution through interviewer challenges ─────────────────────────
chapter(4, "Design, driven by challenges", 3, "V1 is the C4 container view; every challenge changes or zooms it", [
 "C: Chapter four: the design. Version one is the simplest container view that obeys the first two estimates: our own store of balances and holds beside the decision, and a hold instead of a debit. Then the interviewer breaks it, six times."])

stage("C4 level 2 · containers", "V1: decide, hold, clear", "v1", [
 "C: Version one, in the order an authorisation travels.", P,
 "C: The card network.", P,
 "C: The auth service: stateless Go instances that map ISO 8583 messages and decide.", P,
 "C: The rule service, which serves the current rule set.", P,
 "C: The fraud analysts who write the rules.", P,
 "C: The model scorer, a Python service that returns a fraud score over gRPC.", P,
 "C: The auth store: PostgreSQL, partitioned by account, holding balances, holds and messages.", P,
 "C: Clearing and posting, a Java job that turns the daily file into postings.", P,
 "C: The network's clearing side, which publishes the file.", P,
 "C: And the core ledger, which holds posted money and is owned by another team."],
 vtag="V1", cap="V1: C4 container view: auth service, auth store, model and rules; clearing and posting to the core ledger")

stage("Flow · FR1 and FR3 on V1", "The happy path on V1: six numbered arrows", "flow-v1", [
 "C: The happy path on version one, once, numbered.", P,
 "C: One: the network asks for an authorisation.", P,
 "C: Two: the auth service evaluates the current rule set.", P,
 "C: Three: it asks the model for a score.", P,
 "C: Four: it reserves the hold in the auth store and answers.", P,
 "C: Five, days later: clearing turns the hold into a posted amount.", P,
 "C: Six: and posts it to the core ledger. Correct on the happy path, already a hold and not a debit, and ready to break."],
 cap="V1 happy path: authorise, rules, score, hold; clear and post")

S(tech(**ST.tech("auth")), ST.say("auth"))
S(tech(**ST.tech("store")), ST.say("store"))

# ───────── Challenge 1 · two swipes, a retry, a reversal that came first (the crux) ─────────
challenge(1, T, "Two swipes, a retry and a reversal first", "Two cards on one account are used within two milliseconds, the network retries one of them, and a reversal arrives before the purchase it cancels. Walk me through what your design does.",
          ["N: Challenge one is the crux. The question is not how to decide; it's how one account's money changes exactly once, in any order."], crux=True, race=True)

stage("Challenge 1 of 6 · the trace", "Two reads of $100, a retry, and a reversal with nowhere to go", "seq-c1-race", [
 "C: Trace version one.", P,
 "C: At noon, a fuel pump asks for eighty dollars on account A-nineteen, which has a hundred available. It lands on auth instance A.", P,
 "C: Two milliseconds later, the other card on the account buys something online for sixty. It lands on instance B.", P,
 "C: A reads available: a hundred.", P,
 "C: B reads available: also a hundred, before A has written.", P,
 "C: A inserts a hold of eighty.", P,
 "C: B inserts a hold of sixty.", P,
 f"C: Available is minus forty. We approved both. {ps('S1')} broke.", P,
 "C: Then A's answer is lost on the way back, and the network retries R-one.", P,
 "C: A treats it as new and holds eighty again.", P,
 f"C: And a reversal that arrived before its purchase found nothing to release, and was dropped. {ps('S2')} broke. Estimate three said twenty-two thousand of these a day."],
 q=True, red=True, cap="Challenge 1 trace: a read-then-write check, a retry treated as new, an early reversal dropped")

stage("Challenge 1 of 6 · the break", "V1 reads, then writes, and keys nothing on the message", "v1-break", [
 "C: Version one, with the break marked.", P,
 "C: The auth service reads available and then writes, with nothing atomic between.", P,
 "C: And the auth store has no record of which network messages it has already applied."],
 cap="V1 break: read-then-write in the auth service, no message key in the auth store")

S(plain("Challenge 1 of 6 · the options", "Five places to make the money change once", table(["Approach", "No overdraft race", "Once per message", "Fails when"], [
  ["A · debit the core ledger at authorisation", "yes", "no", "the ledger's tail; a debit can't change amount"],
  ["B · read, then write, in our store", "<b>no</b>", "no", "two instances read the same balance"],
  ["C · a Redis lock per account, then read and write", "yes", "with a check", "runner-up R1: next"],
  ["D · one writer per account behind a Kafka partition", "<b>yes</b>", "yes", "runner-up R2: after that"],
  ["E · one conditional transaction keyed by the reference", "yes", "yes", "to be earned: after R1 and R2"]], "bt xs mx")), [
 "C: Five places the guarantee could live.", P,
 "C: A, debit the core ledger at authorisation. It puts another team's tail and nightly batch on our path, and a debit can't become seventy-two dollars three days later. Out.", P,
 "C: B, read and then write in our own store. That's version one, and it's what just broke.", P,
 "C: C, take a lock on the account in Redis, then read and write. An interviewer will name it. Runner-up R1.", P,
 "C: D, put every request for an account on one Kafka partition, so a single writer applies them in order. Elegant, and correct. Runner-up R2.", P,
 "C: And E, one conditional transaction in the account's partition, keyed by the network reference. I won't assert it. Let me earn it."])

runner_up(1, ST.runner(1, "R1"), dict(
  view=[
 "C: Runner-up R1, drawn on the same board.", P,
 "C: Here is version one, as we left it.", P,
 "C: R1 draws in one box: account locks in Redis, in the cell below the auth service.", P,
 "C: The auth service is coloured: it takes the lock before it reads.", P,
 "C: And so is the lock store. Everything else is unchanged."],
  how=[
 "C: How it works.", P,
 "C: Instance A sets a lock on A-nineteen if absent, with a two-hundred-millisecond lease.", P,
 "C: It gets it: A owns the account for two hundred milliseconds.", P,
 "C: It reads available: a hundred.", P,
 "C: It inserts the hold of eighty.", P,
 "C: It deletes the lock.", P,
 "C: Instance B waited for the lock, then read twenty, and declined. This is correct, while the lease holds."],
  breaks=[
 "C: Where does it break?", P,
 "C: A takes the lock with a two-hundred-millisecond lease.", P,
 "C: It reads a hundred.", P,
 "C: Then it pauses for two hundred and fifty milliseconds: a garbage collection, or a slow model call.", P,
 "C: The lease expires at two hundred.", P,
 "C: B asks for the lock, and gets it.", P,
 "C: B reads a hundred and holds sixty.", P,
 "C: A wakes up and holds eighty, on a read that is now stale.", P,
 "C: Two writers, and minus forty again.", P,
 f"C: Estimate four is why: inside a three-hundred-millisecond budget there is no lease that is both long enough to survive a pause and short enough to let the next swipe in. To be fair: with fencing tokens checked by the store, R1 can be made safe. But then the store does the check, and the lock is only a second system to keep consistent with it."],
  keeps=[
 "C: So what does the pick keep from R1?", P,
 "C: One owner per account at a time: the partition that holds the account decides.", P,
 "C: What it adds: the check lives inside the write. No lease to expire, no second system, one round trip instead of three."]))

runner_up(1, ST.runner(1, "R2"), dict(
  view=[
 "C: Runner-up R2, the strongest rival, on the same board.", P,
 "C: Version one again. I've erased the lock store.", P,
 "C: R2 puts a request log in the same cell: a Kafka topic partitioned by account, with writers that apply it to the store.", P,
 "C: The auth service is coloured: it appends and waits for a reply.", P,
 "C: And so is the request log: one writer per partition owns each account's changes."],
  how=[
 "C: How it works.", P,
 "C: The auth instance appends R-one for account A-nineteen.", P,
 "C: All of A-nineteen's requests reach one writer, in order.", P,
 "C: It applies R-one: available a hundred, hold eighty.", P,
 "C: Then R-two: available twenty, decline.", P,
 "C: It answers R-one through a reply topic.", P,
 "C: One writer per account: no race and no lock. A genuinely good property."],
  breaks=[
 "C: Where does it break?", P,
 "C: At half past seven, R-nine hundred arrives with a two-second deadline.", P,
 "C: The instance appends it and waits for the reply.", P,
 "C: A writer restarts, and the consumer group rebalances.", P,
 "C: Partitions are paused for twenty seconds.", P,
 "C: At two seconds, no answer: the network stands in.", P,
 "C: Twenty seconds at fifteen hundred a second is thirty thousand decisions the network made for us.", P,
 "C: Estimate six counted what stand-in costs. R2 is correct in order, and late on the deadline: it puts an append, a consume and a reply between the swipe and the answer, and a rebalance can stall all three."],
  keeps=[
 "C: What does the pick keep from R2?", P,
 "C: Serial order per account: the account's partition applies one change at a time.", P,
 "C: What it adds: the answer comes back inside the request. There is no loop through a log, and no rebalance between the swipe and the answer."]))

mech_slide(1, T, "One conditional write per network message", pid("S1") + " and " + pid("S2"),
           "In the account's partition, one transaction: insert the message by its network reference; raise holds only where posted − holds covers the amount; insert the hold.",
           "Two approvals on one balance; a retry holding twice; an early reversal lost.",
           "Message rows kept past the retry window; a standby per partition; a hot fleet row.", [
 "C: Now the mechanism, earned.", P,
 f"C: It protects {ps('S1')} and {ps('S2')}.", P,
 "C: In the account's partition, one transaction. Insert the message, keyed by the network reference, and do nothing on conflict. Then raise the account's holds total only if posted minus holds still covers the amount. Then insert the hold and store the answer on the message.", P,
 "C: That rules out two approvals on one balance, a retry holding twice, and a reversal lost because it came first.", P,
 "C: It costs message rows kept past the retry window, a synchronous standby per partition, and the fleet account's writes queue on one row. Estimate three said sixteen percent overlap: a few milliseconds of wait, not a failure."], part="Mechanism")

stage("C4 level 3 · the auth service", "Inside the auth service: six components in decision order", "comp-auth", [
 "C: One level down, inside the auth service.", P,
 "C: A message from the network meets the message mapper, then the feature reader, which you'll meet in challenge four.", P,
 "C: Then the rules engine and the model client.", P,
 "C: And finally the fail policy, and the reserve writer, which owns the one write to the auth store."],
 cap="C4 component view: inside the auth service")

zoom("Challenge 1 of 6 · the fix, one level down", "The reference is the key; the check is inside the write", "res-fix",
  strip(("fixb", "Mechanism", "<code>INSERT message ON CONFLICT DO NOTHING</code>; zero rows means seen: return the stored answer. Then <code>UPDATE account SET holds = holds + :amt WHERE posted − holds ≥ :amt</code>; zero rows means decline. Then the hold, and the answer on the message, in the same commit."),
        ("whyb", "Covers, and does not", "Covers concurrent swipes, retries and reversals in any order. Not covered: decisions the network made without us (challenge 5).")) + rejl(*ST.rej(1)), [
 "C: In the auth service, the reserve writer carries the fix.", P,
 "C: It is the only component that writes money, and it does it in one transaction.", P,
 "C: One level down. Insert the message, doing nothing on conflict. Zero rows means we've seen this reference: return the stored answer. Then update the account's holds only where posted minus holds still covers the amount. Zero rows means decline. Then the hold, and the answer on the message, in the same commit.", P,
 "C: That covers concurrent swipes, retries and reversals in any order. Decisions the network made without us, it does not. That's challenge five.", P,
 "C: Rejected: debiting the core ledger at authorisation. Its tail and nightly batch sit on our path, and a debit can't become a different amount three days later."],
 cap="C4 component zoom: the reserve writer, one conditional write")

S(plain("Challenge 1 of 6 · the transaction", "The whole reserve, in the order it runs",
  pseudo('def reserve(msg):              # on account partition\n  if not insert(message(msg.ref), on_conflict=NONE):\n    return stored_answer(msg.ref)        # a retry\n  if msg.type == REVERSAL:\n    return release(msg.original_ref)     # or tombstone\n  ok = update(account, holds += msg.amount,\n              where=posted - holds >= msg.amount)\n  if not ok:\n    return answer(msg.ref, DECLINE, "51")\n  insert(hold(msg.ref, msg.amount, expires(msg.mcc)))\n  return answer(msg.ref, APPROVE)   # same commit', hl=(2, 6, 7))), [
 "C: As pseudocode, eleven lines, one transaction. Line two is the key: insert the message by its reference, and a retry returns the stored answer at once. Line four handles a reversal: release the original's hold, or, if the original hasn't arrived, leave a tombstone. Lines six and seven are the check inside the write: raise holds only where the balance still covers it, otherwise decline with reason fifty-one, insufficient funds. Then the hold, with an expiry from its merchant category, and the answer, in the same commit. Nothing reads a balance and decides later."])

stage("Mechanism 1 · at protocol level", "The retry gets the stored answer; the second swipe loses", "seq-reserve", [
 "C: At protocol level.", P,
 "C: The network asks for R-one, eighty dollars.", P,
 "C: The auth service begins a transaction and inserts the message R-one, doing nothing on conflict.", P,
 "C: One row: R-one is new.", P,
 "C: It raises the account's holds by eighty, only where posted minus holds is at least eighty.", P,
 "C: It inserts the hold, stores the answer on R-one, and commits.", P,
 "C: Approved.", P,
 "C: The network retries R-one.", P,
 "C: Zero rows: R-one is known, and its stored answer is approved. Nothing is held twice.", P,
 "C: And R-two for sixty: the update matches zero rows, so it declines."],
 cap="Conditional reserve: a retry returns the stored answer; the second swipe declines")

stage("Mechanism 1 · the early reversal", "A reversal before its purchase leaves a tombstone", "seq-early-rev", [
 "C: The reversal that comes first.", P,
 "C: At two minutes past seven, a reversal of R-eighty-eight forty arrives.", P,
 "C: There's no message yet, so we insert R-eighty-eight forty as reversed before seen.", P,
 "C: And acknowledge.", P,
 "C: Sixty milliseconds later, the authorisation itself arrives.", P,
 "C: Inserting the message conflicts.", P,
 "C: It finds the tombstone: already reversed.", P,
 "C: We answer as the network expects, and place no hold.", P,
 "C: The order of arrival no longer matters."],
 cap="Early reversal: a tombstone row makes the late authorisation a no-op")

stage("Challenge 1 of 6 · the data delta", "The message table, keyed by the network", "erd-c1", [
 "C: The model gets one table, marked new.", P,
 "C: Message: keyed by the network reference, with its account, its type and the answer we gave. It is what makes a retry a lookup and a reversal order-free."],
 cap="Data delta, challenge 1: message, keyed by network_ref")

api_build("Challenge 1 of 6 · the API delta", "A retry gets the same answer; a reversal can come first", "Authorise", [
  ("Authorise   # a retry of R-5521", (), "old"),
  ("→ the stored answer, same auth_code", ("S2",)),
  ("Reversal   # before its original", (), "old"),
  ("→ ack; the original will be a no-op", ("S2",))], [
 "C: The contract changes in two places, both in what we answer.", P,
 "C: A retry of the same reference gets the stored answer, with the same approval code, never a second decision.", P,
 "C: And a reversal that arrives first is acknowledged, and its original, when it arrives, takes no effect."], delta=True)

push("The partition's primary dies after the commit and before the answer leaves. The network retries, against the new primary. Now what?")
S(plain("Challenge 1 of 6 · one level deeper", "The commit is what we answer from, wherever it lives", cards(
  ("grn", "Synchronous standby", "Each partition commits to a standby in another zone before answering: a failover loses no committed message."),
  ("grn", "The stored answer", "The retry finds R-1 on the new primary and returns the same answer and code: nothing is decided twice."),
  ("amb", "Past the retry window", "Message rows are kept for 45 days; anything later is caught by clearing, which matches by reference and posts once."), cols=3)), [
 P, "C: Each partition commits to a synchronous standby in another zone before we answer. A failover can lose an answer in flight, but never a committed message.", P,
 "C: So the retry lands on the new primary, finds R-one, and returns the same answer and approval code. Nothing is decided twice.", P,
 "C: And a retry later than any network would send it? Message rows are kept forty-five days, and past that, clearing matches by reference and posts once. That's the backstop."])

say_slide([
 "<b>The network reference is the key</b>: a retry is a lookup, never a second decision",
 "<b>The check lives inside the write</b>: holds rise only where posted − holds still covers the amount",
 "<b>A reversal can come first</b>: a tombstone makes its original a no-op"], [
 P, "V: If asked, I'd say: the network's reference is the key. A retry is a lookup that returns the stored answer, never a second decision.",
 P, "V: The balance check lives inside the write, in the account's partition, so no two swipes can read the same hundred dollars.",
 P, "V: And a reversal may arrive first: it leaves a tombstone, and its original becomes a no-op.",
 "[pause: 1.0]",
 "N: That fix makes every message take effect once. But it holds sixty dollars for a dinner that costs seventy-two. What happens to the tip?"])

# ───────── Challenge 2 · the tip ─────────
challenge(2, T, "The tip", "A restaurant authorises sixty dollars, the customer adds a twelve-dollar tip, and the clearing file says seventy-two. A hotel pre-authorises three hundred and checks out at one-eighty. What does your design do?",
          ["N: Challenge two: the amount we approved is not the amount that moves."])

stage("Challenge 2 of 6 · the trace", "A debit at the till meets a different amount in the file", "seq-c2-tip", [
 "C: Trace the naive version, the one that debits at the till.", P,
 "C: Monday at twenty fourteen, the restaurant authorises sixty dollars.", P,
 "C: Debit sixty: the balance goes from five hundred to four forty.", P,
 "C: Two minutes later the tip: twelve dollars more.", P,
 "C: Thursday at six, the clearing record says seventy-two.", P,
 "C: A second debit takes the balance to three sixty-eight, or twelve dollars go missing. Either way the books are wrong.", P,
 "C: And it's not only tips. A hotel pre-authorises three hundred and checks out at one-eighty.", P,
 "C: A fuel pump asks for one dollar and clears sixty-four."],
 q=True, red=True, cap="Challenge 2 trace: the cleared amount differs from the authorised one")

stage("C4 level 3 · clearing and posting", "Inside clearing and posting: six components in file order", "comp-match", [
 "C: One level down, inside clearing and posting.", P,
 "C: The file loader reads the network's file, and the exact matcher finds holds in the auth store.", P,
 "C: The fuzzy matcher, the hold poster and the ledger poster, which writes to the core ledger.", P,
 "C: And the hold expirer, which ends holds that never clear."],
 cap="C4 component view: inside clearing and posting")

zoom("Challenge 2 of 6 · the break", "Matching the amount, posting the hold", "match-break",
  strip(("case", "Naive answer", "“Match the record to the hold with the same amount, and post the hold.”"),
        ("case", "Why it fails", "The tip changed the amount, so nothing matches; and posting the hold posts $60 when the merchant was paid $72.")), [
 "C: The two components where the naive answer lives.", P,
 "C: The exact matcher, which matches on amount.", P,
 "C: And the hold poster, which posts the hold.", P,
 "C: The naive answer: match by amount, and post the hold.", P,
 f"C: But the tip changed the amount, so nothing matches, and posting the hold posts sixty when the merchant was paid seventy-two. {ps('L2')} and {ps('S2')} both wobble."],
 q=True, red=True, cap="C4 component zoom: matching by amount, posting the hold's amount")

mech_slide(2, T, "Holds with a lifetime; the file posts the money", pid("L2") + " and " + pid("S2"),
           "An incremental raises its hold. Clearing matches by reference, then in a bounded window, and posts the cleared amount as it ends the hold. Unclaimed holds expire.",
           "Posting the authorised amount; holds left forever; two coffees swapping holds.",
           "A three-hour batch each morning; a review queue operations owns.", [
 "C: The mechanism.", P,
 f"C: It protects {ps('L2')} and {ps('S2')}.", P,
 "C: An incremental authorisation raises its hold. Clearing matches exactly by the network reference, then within a bounded window, and posts the cleared amount in one transaction that also ends the hold. Holds that never clear expire after their merchant category's lifetime.", P,
 "C: That rules out posting the authorised amount, holds that live forever, and two forty-five-dollar coffees releasing each other's holds.", P,
 "C: It costs a three-hour batch every morning, and a review queue someone in operations owns."], part="Mechanism")

stage("Mechanism 2 · at protocol level", "Available stays right through the whole life of a hold", "seq-clearing", [
 "C: At protocol level, watching the available balance.", P,
 "C: Monday: posted five hundred, holds sixty, available four forty.", P,
 "C: The incremental, R-fifty-five thirty, raises the hold to seventy-two. Available four twenty-eight.", P,
 "C: Thursday: C-eighty-eight, seventy-two, for R-fifty-five twenty-one. An exact match.", P,
 "C: One transaction: posted down seventy-two, holds down seventy-two, the hold marked cleared.", P,
 "C: Posted four twenty-eight, holds zero: available is still four twenty-eight. The customer saw the right number all week.", P,
 "C: We post seventy-two to the core ledger, with C-eighty-eight as the posting ID.", P,
 "C: No reference? Then the same card and merchant, within twenty percent, within seven days.", P,
 "C: And if nothing matches: post anyway, because the file is the money, and queue it for review."],
 cap="Clearing: one transaction moves the amount from holds to posted; available never jumps")

zoom("Challenge 2 of 6 · the fix, one level down", "Exact, then bounded fuzzy, then expiry", "match-fix",
  strip(("fixb", "Mechanism", "Exact on <code>network_ref</code>, then <code>auth_code</code>; fuzzy: same token and merchant, ±20 %, 7 days, closest first, at most one hold per record. Post the <b>cleared</b> amount and end the hold in one transaction. Expiry: 7 days, 30 for hotels and car hire."),
        ("whyb", "Covers, and does not", "Covers tips, partial shipments, pre-authorisations and abandoned holds. Not covered: a file that arrives late or twice (challenge 5).")) + rejl(*ST.rej(2)), [
 "C: Three components carry the fix.", P,
 "C: The fuzzy matcher.", P, "C: the hold poster.", P, "C: and the hold expirer.", P,
 "C: One level down. Exact on the network reference, then on the approval code. Then fuzzy: same card token and merchant, within twenty percent, within seven days, closest first, and at most one hold per record. Post the cleared amount and end the hold in one transaction. A hold that never clears expires after seven days, thirty for hotels and car hire.", P,
 "C: That covers tips, split shipments, pre-authorisations and abandoned holds. A file that arrives late or twice is challenge five.", P,
 "C: Rejected: debiting the balance at authorisation. The final amount differs by the tip. A hold is placed, and clearing moves the money."],
 cap="C4 component zoom: fuzzy matcher, hold poster and expirer")

S(dia("Challenge 2 of 6 · the lifecycle", "The hold's states, after the tip", "state-hold",
      cap="A hold's lifecycle after challenge 2: incremental, cleared for the real amount, reversed, expired, posted late"), [
 "C: The hold's lifecycle, as it is now.", P,
 "C: It starts approved, and an incremental raises it without changing its state.", "[+2]",
 "C: Clearing, for more or less than the hold: cleared.", "[+2]",
 "C: A reversal: released.", "[+2]",
 "C: Its lifetime runs out: expired.", "[+2]",
 "C: And a clearing record that arrives after expiry still posts: posted late.",
 "N: Every path ends somewhere named. That's the liveness property, drawn."])

stage("Challenge 2 of 6 · the data delta", "A hold that ends, and the record that ended it", "erd-c2", [
 "C: Two additions.", P,
 "C: The hold gets an expiry, set from its merchant category, and the amount that actually cleared.", P,
 "C: And a clearing record table: its own ID, the file it came from, the network reference, and the hold it matched, if any."],
 cap="Data delta, challenge 2: hold.expires_at and cleared_amount; clearing_record")

api_build("Challenge 2 of 6 · the API delta", "An incremental names its original; a posting names its hold", "Authorise", [
  ("Authorise   # incremental, the tip", (), "old"),
  ("  original_ref: R-5521   amount: 1200", ("FR1",)),
  ("→ approve; hold R-5521 now 7200", ("S1",)),
  ("Post   posting_id: C-88", (), "old"),
  ("  hold_id: H-77   cleared: 7200", ("matcher",))], [
 "C: The contracts.", P,
 "C: An incremental authorisation carries its original reference and the extra amount.", P,
 f"C: The answer raises that hold, under the same check as any other, so {ps('S1')} still holds.", P,
 "C: And the posting now names the hold it ended and the cleared amount, so a dispute months later can trace both."], delta=True)

S(tech(**ST.tech("match")), ST.say("match"))

push("A clearing record arrives for a hold that already expired, or that we never had. What do you post?")
S(plain("Challenge 2 of 6 · one level deeper", "The file is the money: post it, then explain it", cards(
  ("grn", "Post anyway", "The merchant is being paid: post the cleared amount even with no hold, as posted late or unmatched."),
  ("amb", "Over limit is allowed here", "If that takes available below zero, the account is over limit: it is not our approval."),
  ("red", "A queue someone owns", "Unmatched records and expired holds both land in review, with an age alarm."), cols=3)), [
 P, "C: We post it anyway. The network will move the money whatever our books say, so our books follow the file: posted late, or unmatched.", P,
 "C: If that takes the account below zero, that's allowed here. It wasn't our approval.", P,
 "C: And both directions of mismatch, records without holds and holds that expired, land in a review queue with an age alarm and an owner."])

say_slide([
 "<b>A hold, never a debit</b>: available = posted − holds, all week",
 "<b>The file posts the money</b>, the cleared amount, in the same transaction that ends the hold",
 "<b>Every hold ends</b>: cleared, reversed, or expired by merchant category"], [
 P, "V: If asked, I'd say: we place a hold, never a debit, so available stays posted minus holds all week.",
 P, "V: The clearing file posts the money: the cleared amount, in the same transaction that ends the hold.",
 P, "V: And every hold ends: cleared, reversed, or expired after its merchant category's lifetime.",
 "[pause: 1.0]",
 "N: Money is now right. The next question is about time: what if one step of the decision is slow?"])

# ───────── Challenge 3 · the model at 1.8 s ─────────
challenge(3, T, "The model at 1.8 seconds", "Tonight a model release made scoring slow: p99 is one point eight seconds. What happens to your authorisations, and who decided that?",
          ["N: Challenge three is about the deadline, and about who owns the answer when a step is late."])

stage("Challenge 3 of 6 · the trace", "Waiting for the model spends the network's deadline", "seq-c3-slow", [
 "C: Trace it.", P,
 "C: At eight, a model release doubles the features each score fetches.", P,
 "C: At one minute past, R-three thousand and one arrives, with two seconds to answer.", P,
 "C: The auth service asks for a score, and waits.", P,
 "C: The model's p99 is now one point eight seconds.", P,
 "C: Thirty percent of answers miss two seconds, and the network stands in, on limits set months ago.", P,
 "C: Or someone flips a switch to fail open: ninety thousand unscored decisions a minute.", P,
 "C: Estimate five priced that: about thirteen thousand dollars of exposure a minute."],
 q=True, red=True, cap="Challenge 3 trace: a slow model spends the deadline, or fails open")

zoom("Challenge 3 of 6 · the break", "The model client waits for as long as the model takes", "model-break",
  strip(("case", "Naive answer", "“Set a timeout, and fail open.”"),
        ("case", "Why it fails", "A timeout with no slice of a budget still eats the deadline; fail open is $780 k an hour, and nobody signed it.")), [
 "C: Inside the auth service.", P,
 "C: The model client is marked: it waits for as long as the model takes.", P,
 "C: The naive answer: a timeout, and fail open.", P,
 f"C: But a timeout that isn't a slice of a budget still eats the deadline, and fail open is seven hundred and eighty thousand dollars an hour that nobody signed. {ps('L1')} breaks, or the bank's money does."],
 q=True, red=True, cap="C4 component zoom: the model client has no budget")

mech_slide(3, T, "A budget per step, a cut-off, and a fail table someone signed", pid("L1"),
           "Each step has a slice of 300 ms; the model gets 60 ms and a hard cut-off. Past it, a fail table by amount × merchant risk decides, under a capped exposure per cell.",
           "A slow dependency becoming our tail; stand-in on stale limits; fail open as a slogan.",
           "Some fraud approved on rules alone; once the cap is spent, declines.", [
 "C: The mechanism.", P,
 f"C: It protects {ps('L1')}.", P,
 "C: Every step has a slice of the three hundred milliseconds. The model gets sixty, with a hard cut-off. Past it, a fail table, by amount and merchant risk, decides whether to approve on rules alone or decline, and an exposure counter per cell enforces the cap.", P,
 "C: That rules out a slow dependency becoming our tail, stand-in on stale limits, and fail open as a slogan.", P,
 "C: It costs some fraud approved on rules alone while the model is late, and, once the cap is spent, declines a good customer would rather not see."], part="Mechanism")

zoom("Challenge 3 of 6 · the fix, one level down", "A 60 ms cut-off, then the fail table", "model-fix",
  strip(("fixb", "Mechanism", "The model client scores in parallel with the rules and cancels at 60 ms. The fail policy reads the cell for amount × merchant risk, and approves only while that cell's hourly exposure is under its share of the $250 k cap."),
        ("whyb", "Covers, and does not", "Covers a slow or dead model. Not covered: rules that are wrong (challenge 6).")) + rejl(*ST.rej(3)), [
 "C: Two components change.", P,
 "C: The model client.", P, "C: and the fail policy.", P,
 "C: One level down. The model client starts the score in parallel with the rules and cancels it at sixty milliseconds. The fail policy reads its cell. Under fifty dollars at low-risk merchants, approve on rules. Fifty to five hundred, approve while that cell's hourly exposure is under its share of the quarter-million cap. Over five hundred, or a high-risk category, decline.", P,
 "C: That covers a slow or dead model and a slow feature fetch. Rules that are themselves wrong are challenge six.", P,
 "C: Rejected: waiting for the model. Its slowness becomes ours."],
 cap="C4 component zoom: model client cut-off and the fail policy")

S(plain("Challenge 3 of 6 · the fail table", "What we do when the model is late, cell by cell", table(["Amount × merchant", "Low-risk (grocery, transit)", "Medium (retail, dining)", "High (electronics, gift cards, crypto)"], [
  ["<b>under $50</b>", "approve on rules", "approve on rules", "approve while cap"],
  ["<b>$50 – $500</b>", "approve while cap", "approve while cap", "decline"],
  ["<b>over $500</b>", "approve while cap", "decline", "decline"]], "bt sm") +
  line("Owners: risk writes the cells, finance signs the $250 k/hour cap, the on-call can only tighten.", "a")), [
 "C: The table itself, because an interviewer will ask what fail open actually means.", P,
 "C: Under fifty dollars: approve on rules, except at high-risk merchants, where we approve only while the cap lasts.", P,
 "C: Fifty to five hundred: approve while the cap lasts, but decline at high-risk merchants.", P,
 "C: Over five hundred: approve only at low-risk merchants and only under the cap; otherwise decline.", P,
 "C: And the owners: risk writes the cells, finance signs the cap, and the on-call engineer can only make it stricter."])

stage("Challenge 3 of 6 · the data delta", "Which cell decided, and how much exposure it has spent", "erd-c3", [
 "C: Two additions.", P,
 "C: The decision records whether it was degraded, and which cell decided.", P,
 "C: And a small counters store in Redis, with an exposure counter per cell per hour. Challenge four will use it for much more."],
 cap="Data delta, challenge 3: decision.degraded and the exposure counters")

api_build("Challenge 3 of 6 · the API delta", "The decision says it was made without the model", "Decision", [
  ("Decision   # recorded per message", (), "old"),
  ("  degraded: model_late", ("S3",)),
  ("  cell: under_50 / low_risk", ("S3",)),
  ("  score: null   cut_off_ms: 60", ("audit",))], [
 "C: The network's contract doesn't change at all: it still gets yes or no.", P,
 f"C: The decision record does. It says it was degraded, and why, for {ps('S3')}.", P,
 "C: which cell decided.", P,
 "C: and that there was no score, because of the cut-off. That's what a dispute or an auditor will ask."], delta=True)

S(tech(**ST.tech("model")), ST.say("model"))

push("It's 21:30 and the cap is spent. The model is still slow. Who decides what happens next?")
S(plain("Challenge 3 of 6 · one level deeper", "Spending the cap is a decision with names on it", cards(
  ("grn", "Cells tighten by themselves", "When a cell's share is spent it switches to decline; small low-risk purchases keep working."),
  ("amb", "Risk can re-cut, not raise", "The risk on-call can move cap between cells; raising the total needs finance."),
  ("red", "Roll back the model", "The page goes to the model owners: roll back the release, which is the real fix."), cols=3)), [
 P, "C: When a cell's share is spent, it switches to decline by itself. Small, low-risk purchases keep working.", P,
 "C: The risk on-call can move cap between cells. Raising the total needs finance, because it's the bank's money.", P,
 "C: And the page goes to the model's owners, because the real fix is rolling back their release."])

say_slide([
 "<b>A slice of the deadline per step</b>; the model gets 60 ms and a hard cut-off",
 "<b>A fail table by amount × merchant risk</b>, not “fail open”",
 "<b>An exposure cap someone signed</b>, counted live per cell"], [
 P, "V: If asked, I'd say: every step has a slice of the three hundred milliseconds, and the model gets sixty, with a hard cut-off.",
 P, "V: When it's late, a table by amount and merchant risk decides. Not fail open, not fail closed.",
 P, "V: And the exposure that table allows has a cap someone signed, counted live per cell.",
 "[pause: 1.0]",
 "N: The model is now bounded. But the model is only as good as its inputs. What if an input is seconds old?"])

# ───────── Challenge 4 · four swipes in nine seconds ─────────
challenge(4, T, "Four swipes in nine seconds", "A stolen card number is used online four times in nine seconds, for two hundred and forty dollars each. Your rule says more than three in ten minutes is a decline. Why did all four go through?",
          ["N: Challenge four: features that arrive after the fraud is over."])

stage("Challenge 4 of 6 · the trace", "A counter computed downstream lands after the burst", "seq-c4-burst", [
 "C: Trace it, with burst counts computed by a stream job, as most designs first draw them.", P,
 "C: At three twelve and one second, card T-fifty-five spends two hundred and forty dollars online.", P,
 "C: The auth service reads the counter: zero swipes in ten minutes.", P,
 "C: It emits an event to the stream.", P,
 "C: Three seconds later, another two-forty: the counter reads one.", P,
 "C: Two seconds after that: still one.", P,
 "C: At nine seconds: two.", P,
 "C: The stream runs five to eight seconds behind.", P,
 "C: At fifteen seconds it writes four.", P,
 "C: The rule, more than three in ten minutes, never fired. Nine hundred and sixty dollars."],
 q=True, red=True, cap="Challenge 4 trace: a counter from a lagging stream misses a nine-second burst")

stage("Challenge 4 of 6 · the break", "The counters come from a stream that lags the swipe", "v2-break", [
 "C: The container view, with counters drawn the way most designs first draw them.", P,
 "C: The stream jobs compute every count.", P,
 "C: and write it into the feature store, five to eight seconds after the swipe that should have moved it."],
 cap="Break: burst counters written by the stream jobs, seconds behind the decisions")

mech_slide(4, T, "Two-speed features, logged with the decision", pid("S3"),
           "Burst counters are incremented and read inside the decision, one trip to Redis. Slow patterns come from stream jobs reading a decision log written by an outbox.",
           "A burst slipping between swipes; decisions that cannot be replayed.",
           "3 ms of budget; a counter store on the path; a log of 40 GB a day.", [
 "C: The mechanism.", P,
 f"C: It protects decision quality, and {ps('S3')}.", P,
 "C: Burst counters are incremented and read inside the decision, in one round trip to Redis. Slow patterns, like a merchant's history or a device graph, come from stream jobs that consume a decision log, written by an outbox in the same transaction as the hold.", P,
 "C: That rules out a burst slipping between swipes, a decision whose inputs can't be replayed, and features lost when a job lags.", P,
 "C: It costs three milliseconds of the budget, a counter store on the path, which needs its own row in the fail table, and a log of forty gigabytes a day."], part="Mechanism")

stage("Challenge 4 of 6 · the C4 delta", "V2 adds the feature store, the decision log and the jobs", "v2", [
 "C: That gives version two on the same board; version one's boxes don't move.", P,
 "C: New: the feature store, Redis, which the auth service increments and reads inline.", P,
 "C: New: the decision log, Kafka, fed by an outbox relay from the auth store, so a decision is on the log if and only if it committed.", P,
 "C: And new: the stream jobs, Flink, which consume the log and write slow pattern counts back to the feature store."],
 vtag="V2", cap="V2: adds the feature store, the decision log and the stream jobs")

zoom("Challenge 4 of 6 · the fix, one level down", "Increment and read in one round trip", "feat-fix",
  strip(("fixb", "Mechanism", "One pipeline: <code>INCR</code> this minute's bucket <code>card:{t}:{m}</code>, <code>MGET</code> the nine before it and the job-written patterns. The rules see the count <b>including</b> this swipe; the values go into the decision's <code>features</code>."),
        ("whyb", "Covers, and does not", "Covers bursts within milliseconds. A counter store outage is a fail-table row: decline above $50 online until it is back.")) + rejl(*ST.rej(4)), [
 "C: Inside the auth service, the feature reader.", P,
 "C: It is the one component that changes.", P,
 "C: One level down. One pipeline to Redis: increment this minute's bucket for the card, fetch the nine buckets before it, and the pattern values the jobs wrote. The rules see the count including this swipe. And every value goes into the decision's features.", P,
 "C: That covers bursts within milliseconds. If the counter store is down, that's a row in the fail table: decline above fifty dollars online until it's back.", P,
 "C: Rejected: burst counters from a stream processor. They land seconds late, after the burst is over."],
 cap="C4 component zoom: the feature reader")

S(plain("Challenge 4 of 6 · the read", "Count this swipe, then decide",
  pseudo('def burst(t, now):                 # one round trip\n  m = minute(now)\n  p = redis.pipeline()\n  p.incr(f"card:{t}:{m}"); p.expire(.., 900)\n  p.mget([f"card:{t}:{m-i}" for i in 1..9])\n  p.mget(f"pat:{t}:merchants", f"pat:{t}:device")\n  n, _, prev, pats = p.execute(timeout=5ms)\n  return dict(card_10m=n + sum(prev), **pats)\n\n# rule: decline if card_10m > 3 and online\n# swipe 4 at 03:12:09 sees card_10m = 4', hl=(4, 7, 11))), [
 "C: The read, as pseudocode. Line four increments this minute's bucket for the card before deciding, so the count includes this swipe. Line five fetches the nine buckets before it, and line seven runs the whole pipeline in one round trip with a five-millisecond timeout. The last line is the point: the fourth swipe at three twelve and nine seconds sees four, and the rule fires. A swipe that is then declined still counted, which is what we want: attempts are the signal."])

stage("Challenge 4 of 6 · the data delta", "Counters keyed by card and window; features kept", "erd-c4", [
 "C: Two additions.", P,
 "C: In the counters store, a bucket per card and minute, expiring after fifteen minutes.", P,
 f"C: And on the decision, the features it saw, as values, so a replay seven years later sees what the decision saw. That's {ps('S3')}."],
 cap="Data delta, challenge 4: card counters, decision.features")

api_build("Challenge 4 of 6 · the API delta", "The decision event carries what was seen", "DecisionEvent", [
  ("message DecisionEvent {\n  string network_ref = 1; ...", (), "old"),
  ("  int32  ruleset_ver = 4;", ("S3",)),
  ("  map<string,double> features = 5;", ("S3",)),
  ("  float  score = 6;   // or unset", ("audit",)),
  ("}", ("audit",))], [
 "C: The event on the decision log.", P,
 "C: Its reference and decision, as before.", P,
 "C: The rule-set version.", P,
 "C: The features, as values, not as a pointer to a counter that has since moved.", P,
 "C: and the score, if there was one."], label="protobuf", lang="pseudo", delta=True)

S(tech(**ST.tech("feat")), ST.say("feat"))
S(tech(**ST.tech("log")), ST.say("log"))

push("The counter store loses a node and comes back empty. Every card reads zero. Now what?")
S(plain("Challenge 4 of 6 · one level deeper", "Empty counters are a known state, not a silent one", cards(
  ("amb", "A fail-table row", "Counters missing or reset: decline above $50 online for the counters' window, approve the rest on rules."),
  ("grn", "Rebuilt from the log", "The stream jobs replay the last hour of the decision log into the counters: minutes, not the full window."),
  ("red", "An alarm on the rebuild", "Online approval rate by card age watched until the counters are whole."), cols=3)), [
 P, "C: An empty counter store is a known state. The fail table has a row for it: decline above fifty dollars online for the counters' window, approve the rest on rules.", P,
 "C: The stream jobs rebuild the counters by replaying the last hour of the decision log. Minutes, not the full window.", P,
 "C: And until they're whole, we watch the online approval rate by card age, because new cards are where bursts show first."])

say_slide([
 "<b>Two speeds of feature</b>: bursts counted inline, patterns from the stream",
 "<b>Count this swipe before deciding</b>, in one round trip",
 "<b>Log the values with the decision</b>, from an outbox, for replay"], [
 P, "V: If asked, I'd say: features come at two speeds. Bursts are counted inline; slow patterns come from the stream.",
 P, "V: The burst counter includes this swipe, in one round trip, before the rules run.",
 P, "V: And the values go with the decision onto a log written by an outbox, so every decision can be replayed.",
 "[pause: 1.0]",
 "N: Every input is now inside the deadline. What if we aren't there at all?"])

# ───────── Challenge 5 · down for twenty minutes ─────────
challenge(5, T, "Down for twenty minutes", "At two in the morning your authorisation path is down for twenty minutes. The network stands in. What happens when you come back?",
          ["N: Challenge five: decisions we did not make."])

stage("Challenge 5 of 6 · the trace", "Refusing an advice only makes the books disagree", "seq-c5-standin", [
 "C: Trace it.", P,
 "C: From two to two twenty, we're down.", P,
 "C: The network stands in: up to a hundred and fifty dollars each, four hundred a day, limits we set months ago.", P,
 "C: At two twenty-one, advices arrive: R-seventy-oh-one, sixty dollars, then R-seventy-oh-two, eighty.", P,
 f"C: Account A-nineteen has thirty-five available. Our reserve writer checks: never below zero, {ps('S1')}?", P,
 "C: Refused. The advices are dropped.", P,
 "C: Thursday, clearing brings sixty and eighty, with no holds to match.", P,
 "C: Posted goes to minus a hundred and five, and our books disagree with the network's for a whole morning."],
 q=True, red=True, cap="Challenge 5 trace: advices refused by the balance check, clearing with no holds")

zoom("Challenge 5 of 6 · the break", "The reserve writer treats a fact as a request", "advice-break",
  strip(("case", "Naive answer", "“Apply the same check to advices: never below zero.”"),
        ("case", "Why it fails", "The network has already approved and the merchant will be paid. Refusing the record loses the hold, not the money.")), [
 "C: Inside the auth service.", P,
 "C: The reserve writer is marked: it applies the approval check to advices too.", P,
 "C: The naive answer: same check for everything, never below zero.", P,
 f"C: But the network has already approved, and the merchant will be paid. Refusing the record loses the hold, not the money. {ps('S2')} breaks the other way: the effect happens zero times."],
 q=True, red=True, cap="C4 component zoom: the reserve writer refuses advices")

mech_slide(5, T, "Advices are facts; over limit is a state", pid("S2") + " and " + pid("L2"),
           "Advices are recorded once by reference, with no balance check. Below zero, an account is over limit. Files load once by checksum; expiry waits for the day's file.",
           "Lost stand-in holds; unmatched postings; a late file posting twice.",
           "Accounts can go negative, so collections needs a process.", [
 "C: The mechanism.", P,
 f"C: It protects {ps('S2')} and {ps('L2')}.", P,
 f"C: Advices are recorded once, by reference, with no balance check, as holds decided by stand-in. {ps('S1')} was always about our own approvals. An account taken below zero becomes over limit and declines new authorisations. The clearing file is idempotent by checksum and by record ID, and expiry waits until the day's file is in.", P,
 "C: That rules out lost stand-in holds, postings with nothing to match, a late file posting twice, and expiry releasing holds the file was about to clear.", P,
 "C: It costs accounts that can go negative, so collections needs a process, and an expirer that waits a day."], part="Mechanism")

zoom("Challenge 5 of 6 · the fix, one level down", "The file is idempotent; expiry waits for it", "advice-fix",
  strip(("fixb", "Mechanism", "Advices take the reserve's insert path with <code>decided_by = stand-in</code> and skip the check. The file loader refuses a checksum it has loaded; each record is a unique <code>record_id</code>. The expirer runs only after the day's file is fully loaded."),
        ("whyb", "Covers, and does not", "Covers stand-in, replays and late files. Not covered: our own limits for stand-in being wrong, which is a review the risk team owns.")) + rejl(*ST.rej(5)), [
 "C: This time the fix is in clearing and posting.", P,
 "C: The file loader.", P, "C: and the hold expirer.", P,
 "C: One level down. Advices take the reserve's insert path, marked decided by stand-in, and skip the check. The file loader refuses a checksum it has already loaded, and every record is a unique record ID. The expirer runs only after the day's file is fully in.", P,
 "C: That covers stand-in, replays and late files. Whether the stand-in limits we gave the network are right is a review the risk team owns.", P,
 "C: Rejected: declining advices that overdraw. The network has already approved; refusing only makes the books disagree."],
 cap="C4 component zoom: file loader and hold expirer")

S(dia("Challenge 5 of 6 · the account lifecycle", "Over limit is a state the account can be in", "state-account",
      cap="An account's lifecycle: open, over limit after an advice or a late clearing, collections if unpaid"), [
 "C: Which gives the account a lifecycle.", P,
 "C: It starts open.", "[+2]",
 "C: An advice or a late clearing can take it over limit, where new authorisations decline.", P,
 "C: A deposit that covers it brings it back.", "[+2]",
 "C: And unpaid for thirty days, it goes to collections, which another team owns."])

stage("Challenge 5 of 6 · the data delta", "Who decided, and which file it came in", "erd-c5", [
 "C: Three additions.", P,
 "C: The account gets a state: open, over limit, collections.", P,
 "C: The message records who decided: us, or stand-in.", P,
 "C: And a clearing file table, with a unique checksum, so the same file is never loaded twice."],
 cap="Data delta, challenge 5: account.state, message.decided_by, clearing_file")

api_build("Challenge 5 of 6 · the API delta", "An advice is acknowledged, always, and marked", "Advice", [
  ("Advice   network_ref: R-7001", (), "old"),
  ("  decided_by: stand-in   amount: 6000", ("S2",)),
  ("→ ack; hold recorded, no balance check", ("S2",)),
  ("→ account A-19: over_limit", ("ledger",))], [
 "C: The contract: an advice, as before.", P,
 "C: marked as decided by stand-in.", P,
 "C: Acknowledged, always, with the hold recorded and no balance check.", P,
 "C: And the account's new state, which the core ledger and the customer's app both see."], delta=True)

push("The clearing file arrives six hours late, with three percent of its records duplicated. What do you do?")
S(plain("Challenge 5 of 6 · one level deeper", "Late and duplicated is a normal Tuesday", cards(
  ("grn", "Duplicates are free", "Each record posts once by <code>record_id</code>; the ledger refuses a second <code>posting_id</code>."),
  ("amb", "Late means expiry waits", "Holds due to expire stay until the file is in; nobody's money is released early."),
  ("red", "Reconcile both books", "Nightly: auth store's posted vs the core ledger's, per account; a difference pages the owners."), cols=3)), [
 P, "C: Duplicates cost nothing: each record posts once by its record ID, and the ledger itself refuses a second posting ID.", P,
 "C: Late means expiry waits. Holds due to expire stay until the file is in, so no money is released early and then charged again.", P,
 "C: And every night we reconcile: posted balances in the auth store against the core ledger's, per account. Any difference pages the owners of both."])

say_slide([
 "<b>An advice is a fact</b>: recorded once, never declined",
 "<b>Over limit is a state</b>, not a violation of our own approvals",
 "<b>Files are idempotent; expiry waits</b> for the day's file"], [
 P, "V: If asked, I'd say: an advice is a fact. It's recorded once, and never declined.",
 P, "V: An account taken below zero by stand-in is over limit, a state, not a violation of our own approvals.",
 P, "V: And clearing files are idempotent by checksum and record, and expiry waits for the day's file.",
 "[pause: 1.0]",
 "N: The machinery is now correct. The last question is about people: what if a correct machine makes the wrong decisions?"])

# ───────── Challenge 6 · declines doubled ─────────
challenge(6, T, "Declines doubled", "At seven forty an analyst enforces a new rule set. Ten minutes later, grocery declines have doubled, and every dashboard is green. How would you know, and what would you do?",
          ["N: Challenge six is operations: a correct system doing the wrong thing."])

stage("Challenge 6 of 6 · the trace", "Every panel green while approvals fall", "seq-c6-typo", [
 "C: Trace it.", P,
 "C: At seven forty, an analyst enforces version two-twelve, with a typo that widens a merchant list.", P,
 "C: It goes to every instance at once.", P,
 "C: At seven forty-one, grocery approvals fall from ninety-six percent to seventy-one.", P,
 "C: The dashboards: zero errors, ninety-two milliseconds at p99, forty percent CPU.", P,
 "C: Every panel is green.", P,
 "C: At seven fifty-five, complaints online. At ten past eight, support pages us."],
 q=True, red=True, cap="Challenge 6 trace: a rule typo halves grocery approvals behind green dashboards")

mech_slide(6, T, "SLIs on decisions; rules rolled out like code", pid("S3") + " and " + pid("L1"),
           "Stream jobs track approval rate by merchant category and rule version against last week. Rules go backtest, shadow, 5 % slice, enforce; rollback re-points.",
           "A typo reaching every card at once; a regression only customers notice.",
           "Minutes before a rule is fully live; a release process for analysts.", [
 "C: The mechanism.", P,
 f"C: It protects {ps('S3')}, and {ps('L1')} in its real sense: the right answer, in time.", P,
 "C: The stream jobs compute approval rate by merchant category and by rule version, the stand-in count and the degraded count, each against the same hour last week. And rules roll out like code: backtest, then shadow, then a five-percent slice, then enforce, each version with an expiry. Rollback re-points the active version.", P,
 "C: That rules out a typo reaching every card at once, a regression only customers notice, and a rule nobody remembers adding.", P,
 "C: It costs minutes before a rule is fully live, and analysts learning a release process."], part="Mechanism")

stage("Challenge 6 of 6 · the C4 delta", "V3: the jobs watch decisions; the rule service stages them", "v3", [
 "C: That gives version three. No new boxes: two change.", P,
 "C: The rule service stages every version: shadow, slice, enforce, and rolls back by re-pointing.", P,
 "C: And the stream jobs compute the decision SLIs, and alarm to the rule service, which can roll back the version that is new."],
 vtag="V3", cap="V3: decision SLIs in the stream jobs; staged rule versions in the rule service")

S(plain("Challenge 6 of 6 · the signals", "Watch decisions, not machines", table(["SLI", "Baseline", "Page when", "First move"], [
  ["<b>approval rate</b> by merchant category", "same hour last week", "−5 points for 5 min", "roll back the newest rule version"],
  ["<b>approval rate</b> by rule version", "the previous version", "−3 points on the slice", "stop the slice"],
  ["<b>stand-in count</b>", "~0 / min", "&gt; 100 / min", "our path is late: check the budget"],
  ["<b>degraded count</b> by cell", "~0 / min", "cap 50 % spent", "page the model owners"],
  ["<b>unmatched clearing</b>", "~1 %", "&gt; 3 % of a file", "page clearing and operations"]], "bt xs mx") + rejl(*ST.rej(6))), [
 "C: The signals, as a table.", P,
 "C: Approval rate by merchant category, against the same hour last week. Down five points for five minutes pages, and the first move is rolling back the newest version.", P,
 "C: Approval rate by rule version, on the slice, against the previous version. Down three points stops the slice.", P,
 "C: Stand-in count: normally near zero. Over a hundred a minute means our path is late.", P,
 "C: Degraded count by cell: half the cap spent pages the model owners.", P,
 "C: And unmatched clearing: over three percent of a file pages clearing and operations. Five signals, all about decisions.", P,
 "C: Rejected: dashboards of CPU, errors and latency. The machines were fine while declines doubled."])

stage("Challenge 6 of 6 · the data delta", "A rule set knows its stage, its slice and its end", "erd-c6", [
 "C: One change.", P,
 "C: The rule set gets a mode, shadow, slice or enforce, the size of its slice, and an expiry, so a rule nobody renews stops on its own."],
 cap="Data delta, challenge 6: ruleset.mode, slice, expires_at")

api_build("Challenge 6 of 6 · the API delta", "Promote in stages; roll back by re-pointing", "POST promote", [
  ("POST /v1/rulesets/212:promote", (), "old"),
  ('{"mode": "slice", "slice_pct": 5,', ("FR4",)),
  (' "expires_at": "2027-03-01"}', ("S3",)),
  ("POST /v1/rulesets/active", ("FR4",)),
  ('{"version": 211}   # rollback', ("FR4",))], [
 "C: The contract.", P,
 "C: Promote now takes a mode and a slice size.", P,
 "C: and an expiry.", P,
 "C: Rollback is one call that re-points the active version.", P,
 "C: to the last good one. Nothing is edited, so the decisions made under two-twelve still replay under two-twelve."], delta=True)

S(tech(**ST.tech("rules")), ST.say("rules"))

push("Shadow mode shows the new rule declining 0.4 % more. Is that fraud caught, or customers lost? How do you know?")
S(plain("Challenge 6 of 6 · one level deeper", "Shadow can count declines; it cannot see false ones", cards(
  ("amb", "Backtest on labelled history", "Replay last quarter's decisions, whose chargebacks are known: caught fraud vs good customers declined."),
  ("grn", "Ask the customer", "A declined slice purchase sends an “was this you?” message; a “yes” is a labelled false positive in minutes."),
  ("red", "Expiry by default", "Every rule expires in 90 days unless renewed with its measured precision."), cols=3)), [
 P, "C: Shadow mode can count declines, but it can't see which ones were wrong: the labels arrive thirty to ninety days later. So the first check is a backtest on last quarter, whose chargebacks are already known.", P,
 "C: Second, on the slice, a declined purchase sends the customer a was-this-you message. A yes is a labelled false positive within minutes.", P,
 "C: And every rule expires in ninety days unless someone renews it, with its measured precision attached."])

say_slide([
 "<b>Watch decisions, not machines</b>: approval rate by merchant category and rule version",
 "<b>Rules roll out like code</b>: backtest, shadow, slice, enforce",
 "<b>Rollback is re-pointing</b>, and every rule expires"], [
 P, "V: If asked, I'd say: I'd watch decisions, not machines: approval rate by merchant category and by rule version, against last week.",
 P, "V: Rules roll out like code: backtest, shadow, a five-percent slice, then enforce.",
 P, "V: And rollback is re-pointing the active version, while every rule expires unless renewed.",
 "[pause: 1.0]",
 "N: That's the design. Next: when you don't need any of it."])
