# 17 · The card authorisation lifecycle: holds, clearing, stand-in and the issuer's deadline

A card question sounds like "check the balance and say yes". The things it is graded on sit outside that sentence: who sets
the deadline, why the money does not move when you say yes, what the amount turns out to be days later, and what happens to
decisions somebody else made for you. This chapter is the vocabulary for all four, from the issuer's side. It follows the
public ISO 8583 message standard and the card networks' public issuer documentation, and it complements
[Correctness under failure](07-correctness-under-failure.md) (idempotency, reconciliation) and
[Reliability and operations](08-reliability-and-operations.md) (budgets, fail policies, SLIs).

---

## The parties

| Party | Who | Does |
|---|---|---|
| **Cardholder** | the customer | taps, inserts or types a card |
| **Merchant** | the shop, the till, the website | asks to be paid |
| **Acquirer** | the merchant's bank | forwards the request into the network; later receives the funds |
| **Card network** | the scheme that routes card traffic | routes by card number range, **sets the deadline**, stands in when the issuer is late, runs clearing and settlement |
| **Processor** | the issuer's technical front end (optional) | terminates the network link, often keeps the card numbers in a vault and hands the issuer a **token** |
| **Issuer** | the cardholder's bank: us | says yes or no, holds the money, posts it when it clears |

## Two passes: a decision now, money later

1. **Authorisation** (seconds). The request travels merchant → acquirer → network → issuer. The issuer answers approve or
   decline with an approval code and a reason code, inside the network's timeout (about 2 s end to end). **No money moves.** The
   issuer places a **hold**: available balance drops, posted balance does not.
2. **Clearing** (hours to days). The network sends the issuer a **clearing file**: one record per purchase, with the amount the
   merchant actually charged. That record moves the money: the issuer posts it and releases the hold.
3. **Settlement**. The network moves funds between issuer and acquirer, net, per day. It is the network's process, not the
   issuer's system.

The rule that follows: **available = posted − active holds.** The customer's app shows available; the statement shows posted.

## The messages (ISO 8583 message types)

| Type | Name | Issuer's job |
|---|---|---|
| 0100 / 0110 | authorisation request / response | decide; place a hold |
| 0100 with an original reference | **incremental authorisation** | raise an existing hold (a tip, a longer hotel stay, a fuel pump that asked $1) |
| 0120 / 0130 | **advice** / acknowledgement | record a decision already made, usually by stand-in; it cannot be declined |
| 0400 / 0410 | **reversal** / acknowledgement | release a hold, fully or partly; it can arrive before its original |
| — | **clearing record** (in a daily file) | post the real amount; end the hold |

Every message carries a network reference (trace and retrieval numbers, a transmission time): the network resends the same one
when it does not hear back, so it is the issuer's **idempotency key**. A retry is a second arrival of the same message.

## Holds and their end

- A hold is a **promise**, not a debit. The amount can change (incremental, partial reversal, a cleared amount that differs by
  a tip or a currency rate) and it may **never clear** (an abandoned pre-authorisation).
- Every hold must end exactly once: **cleared**, **reversed**, or **expired**. Expiry is by merchant category code (MCC): around
  7 days for most purchases, up to 30 for hotels and car hire.
- A clearing record can arrive **after** its hold expired, or with **no hold at all** (an offline purchase, a stand-in we never
  recorded). The network will move the money regardless, so the issuer posts it and explains it afterwards.
- Matching a record to its hold: exactly by reference first, then by approval code; a bounded **fuzzy** match (same card and
  merchant, amount within a tolerance, a date window) for the rest; anything unmatched, in either direction, goes to a queue
  someone owns.

## Stand-in

If the issuer does not answer in time, or is unreachable, the network **decides on its behalf** using limits the issuer gave it
in advance (a per-purchase and a per-day amount, sometimes simple rules), then sends an **advice**. Consequences:

- Every millisecond past the deadline is a decision made with less information than the issuer has.
- Advices are facts. Refusing to record one because it overdraws the account does not stop the payment; it only makes the
  issuer's books disagree with the network's. The account becomes **over limit**, a state with its own process.
- The stand-in limits are a risk decision someone must own and review.

## The deadline as a budget

The network's ~2 s is the outer wall; an issuer sets its own target well inside it (a few hundred milliseconds at p99) so that
a retry or a failover still lands in time. The target is then split into **slices per step** (parse, state, counters, rules,
model score, the reservation, the reply), with one honest spare. A step that can be slow (usually the fraud model) gets a
**cut-off**, and a written **fail policy** says what happens past it: approve on rules for small, low-risk purchases, decline
for large or high-risk ones, under an exposure cap that risk and finance have signed. "Fail open" is not a policy.

## Fraud signals at two speeds

| Signal | Speed needed | Where it is computed |
|---|---|---|
| bursts per card (swipes in 10 minutes), per device | **exact at decision time** | counted inline, in the decision's own round trip |
| merchant history, distinct merchants per day, device graphs | minutes are fine | stream jobs over a log of decisions |
| labels: chargebacks, customer reports | arrive **30–90 days later** | offline; used for backtests and training |

Because labels are late, a new rule is judged by a **backtest** on labelled history, then **shadow** (counts declines, cannot see
false ones), then a small **slice** with an alarm, then enforcement; every decision records the rule-set and model versions and
the feature values it saw, so it can be replayed.

## What to watch

Not CPU and error rate, which stay green while a bad rule halves approvals. Watch decisions: **approval rate by merchant
category and by rule version** against the same hour last week, **stand-in count**, **degraded (fail-table) decisions**, and
**unmatched clearing**. Reconcile the issuer's posted balances against the core ledger nightly.

## Out of the issuer's authorisation path, on purpose

- **Card numbers**: a processor's vault and tokens keep card data (and its compliance scope) out of the decision system.
- **3-D Secure** (the online challenge): its result arrives as an input field of the authorisation.
- **Disputes and chargebacks**: a separate process; the decision log is its evidence.

## Where this is decisive

[SD-77 Card authorisation & issuer processing](../solutions/SD-77-card-authorisation/SD-77_Card_Authorisation_Reference_Design.md):
holds, one conditional write per network reference, a budget with a fail table, inline burst counters, advices as facts, and a
clearing match that posts the real amount.
