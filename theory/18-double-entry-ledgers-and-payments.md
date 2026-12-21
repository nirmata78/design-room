# 18 · Double-entry ledgers and the payment lifecycle

A payment question sounds like "charge the card and add to the merchant's balance". What it is graded on sits outside that
sentence: why a mutable `balance` column loses history and serialises under load, how double-entry bookkeeping turns money movement
into an immutable zero-sum journal, why amounts are always integer minor units, and how a single payment stretches from a
two-second checkout into refunds, chargebacks and settlement files months later. This chapter is the vocabulary for all four. It
complements [Correctness under failure](07-correctness-under-failure.md) (unknown outcomes, idempotency, sagas, reconciliation)
and [Card authorisation lifecycle](17-card-authorisation-lifecycle.md) (the issuer's side of the same transaction).

---

## Why a `balance` column is not a ledger

Updating `UPDATE accounts SET balance = balance + 9700 WHERE id = $1` fails on three axes at once:

1. **No audit trail.** When a balance is wrong, the row cannot say which payments, fees, refunds or bugs produced it. Regulators
   and finance require every balance to be explainable from immutable records for 7 years.
2. **No conservation check.** A bug that credits a merchant without debiting a clearing account invents money silently.
3. **Hot-row lock contention.** Every concurrent payment for a large merchant blocks on the same row lock, capping throughput at a
   few hundred updates per second per account.

## Double-entry bookkeeping in one rule

Every movement of money is recorded as a **journal transaction (posting)** made of two or more immutable **journal entries
(legs)** whose signed amounts sum to **zero** in one currency:

$$\sum_{i \in \text{txn}} \text{signed\_minor}_i = 0$$

One $100.00 customer capture with a $3.00 platform fee writes three append-only rows in one database transaction:

| Account | Account type | Entry (minor units, USD) | Direction |
|---|---|---:|---|
| `clearing:proc_a:usd` | Asset (owed by processor) | `+10000` | Debit |
| `payable:merchant_42:usd` | Liability (owed to merchant) | `-9700` | Credit |
| `revenue:fees:usd` | Revenue (platform fee) | `-300` | Credit |
| **Sum** | | **`0`** | **Zero-sum invariant** |

- **Immutable append-only.** Entries are never `UPDATE`d or `DELETE`d. Mistakes, refunds and chargebacks are recorded as **new
  offsetting journal transactions** referencing the original transaction ID.
- **Derived balances.** An account's true balance is the sum of its entries. A read-optimised `account_balance` table may cache a
  running total asynchronously from the journal stream, tagged with the last entry ID it folded, and can always be rebuilt.
- **Integer minor units + explicit currency.** Store `10000` (`BIGINT`) + `'USD'`, never IEEE-754 floats (`0.1 + 0.2 != 0.3`).
  For zero-decimal currencies (`JPY`) the minor unit is 1 yen; for three-decimal currencies (`KWD`) it is 1/1000 dinar.

## The payment lifecycle across time

| Stage | When | What happens externally | What the ledger records |
|---|---|---|---|
| **Authorise** | t = 0 (≤ 2 s) | Processor reserves funds on the customer's card | Payment state `AUTHORIZED`; no settled money yet (optional memo/hold) |
| **Capture** | t = 0 or hours later (shipment) | Processor commits the charge for clearing | Balanced posting: debit processor clearing, credit merchant payable & fee revenue |
| **Void** | before capture | Processor cancels the authorisation | Payment state `VOIDED`; no money moved |
| **Settle** | T+1 to T+3 days | Processor sends daily settlement file and wires net funds | Reconciliation matches each line by attempt reference; debit cash, credit processor clearing |
| **Refund (full / partial)** | days to months later | Processor returns funds to customer | New balanced posting reversing merchant payable (and fee per policy) against processor clearing; cumulative refunded ≤ captured |
| **Chargeback (dispute)** | up to 90–120 days later | Issuer forcibly pulls funds back via card network | New balanced adjusting entry + dispute fee; never mutates original capture |

## Payment intent vs processor attempt

A single customer **payment** (one business intent, keyed by the client's `Idempotency-Key`) can require one or more external
**attempts** to a processor (for example, a declined card retried with a different payment method, or a pre-send network reset).
Separating `payment` from `payment_attempt` gives every external call its own `attempt_ref` sent to the processor — which is the
key used later to **inquire** about an ambiguous timeout, **reverse** an abandoned call, and **match** every row in the daily
settlement file.

## Gateway vs direct processor integration

| Dimension | Payment gateway (blended) | Direct processor / acquirer (interchange-plus) |
|---|---|---|
| **Time to launch** | Days; one API, hosted tokenisation, fraud & disputes included | Months; PCI-DSS Level 1 scope, underwriting, network certification |
| **Variable cost (illustrative)** | ~2.9 % + $0.30 blended | ~1.8–2.4 % (interchange + margin; saves ~0.5–0.8 %) |
| **Fixed cost** | Minimal | Dedicated payments engineering & compliance (~$80 k/month illustrative) |
| **Break-even** | Below **~$10 M/month** card volume | Above **~$10 M/month** card volume |

Even behind a gateway, **the double-entry ledger remains yours**: a gateway's dashboard balance is not your company's books, and a
timed-out HTTP call to a gateway is still an unknown outcome that requires idempotency keys and reconciliation.

## Where this is decisive

[SD-44 Payment processing & double-entry ledger](../solutions/SD-44-payments-ledger/SD-44_Payments_Ledger_Reference_Design.md):
merchant-partitioned PostgreSQL journal with deferred zero-sum checks, durable attempt references for `UNKNOWN` timeouts,
insert-first idempotency keys, Debezium WAL outbox, async balance projection for hot merchants, and expectation-based daily
reconciliation.
