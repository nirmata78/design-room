"""Chapter 2 · Back-of-the-envelope estimates as causal chains (SD-44)."""
from dsl import S, chapter, estimate, dia, plain, table, pid, ps

chapter(
    2, "Back-of-the-envelope — the causal chain", 1,
    "Seven major numbers from the scale line, each forcing a concrete architectural decision",
    ["N: Chapter two: seven major numbers, each starting from the scale line, compared against a labelled threshold, showing where the naive design breaks and what it forces."])

# Estimate 1: Write rate & sharding
estimate(
    "Chapter 2 · estimate 1 of 7", "40,000 journal entries/s (10,000 commits/s)",
    calc="From peak scale line: <b>10,000 payments/s</b> &times; ~4 entries per payment (clearing, payable, fee, plus state/outbox) = <b>40,000 journal rows/s</b> in 10,000 ACID commits/s.",
    threshold="One PostgreSQL primary with a synchronous standby: <b>~1,200–2,000 durable multi-row commits/s</b> (illustrative).",
    naive="A single primary saturates at ~15 % of peak; fsync wait queues blow past the 2 s deadline.",
    forces="<b>64 logical partitions across ~10 primaries, keyed by <code>merchant_id</code></b> — co-locating every 3-account capture in one single-partition transaction.",
    used_in=["V1", "C4", "ch5"],
    ref="E-writes",
    say=["C: First number: how hard do we hit the ledger database at peak?",
         "[+]",
         "C: Starting from the peak scale line: ten thousand payments a second, times roughly four rows per payment lifecycle — three journal legs plus payment state and outbox — gives forty thousand rows a second across ten thousand ACID commits a second.",
         "[+]",
         "C: Compare that to a labelled threshold: one PostgreSQL primary with a synchronous standby sustains roughly twelve hundred to two thousand durable multi-row commits a second, illustrative.",
         "[+]",
         "C: So the naive design — one primary for all merchants — saturates at about fifteen percent of peak. Commit queues pile up and blow through our two-second deadline.",
         "[+]",
         "C: That forces horizontal sharding: sixty-four logical partitions spread across roughly ten physical primaries, keyed by merchant ID so every three-account capture commits in one partition.",
         "[+]",
         "C: You will see this number again in version one, in challenge four's partition-key proof, and in chapter five's single-primary crossover."])

# Estimate 2: Contention (hot merchant + concurrent retries)
estimate(
    "Chapter 2 · estimate 2 of 7", "5,000 writes/s on one merchant · ~300 retries/s",
    calc="From peak scale line: one marketplace hits <b>5,000 captures/s</b>; ~3 % mobile/network retries = <b>300 duplicate attempts/s</b> (~15/s colliding inside a 50 ms window).",
    threshold="One updated <code>balance</code> row lock in PostgreSQL (~1.5 ms hold) caps at <b>~670 updates/s</b> (illustrative); " + pid("S1") + " allows <b>0</b> double executions.",
    naive="<code>UPDATE account SET balance = ...</code> stalls at 7.5&times; capacity; check-then-insert lets both racing retries pass and double-charge.",
    forces="<b>Append-only journal entries</b> + async balance projector (zero row-lock contention on capture) and <b>unique insert-first idempotency keys</b>.",
    used_in=["C1", "C2", "C4", "R2"],
    ref="E-hot",
    kind="contention",
    say=["C: Second number — our contention estimate: what happens on the hottest single merchant and under concurrent retries?",
         "[+]",
         "C: From the peak scale line, one large marketplace hits five thousand captures a second. Across the whole system, a typical three percent client retry rate during network jitter means three hundred duplicate requests a second — roughly fifteen every second colliding inside the same fifty-millisecond commit window.",
         "[+]",
         f"C: Two thresholds matter here. A single updated balance row in PostgreSQL holds its row lock for roughly one point five milliseconds, capping throughput at about six hundred seventy updates a second, illustrative. And {ps('S1')} allows zero double executions.",
         "[+]",
         "C: The naive design breaks in two ways: updating one merchant balance row stalls at seven-and-a-half times its ceiling, and check-then-insert on idempotency keys lets both racing threads charge the card.",
         "[+]",
         "C: This forces append-only journal inserts with an asynchronous balance projector, plus unique-constraint insert-first idempotency keys.",
         "[+]",
         "C: You will see this contention math in challenges one, two, and four, and in runner-up R2."])

# Estimate 3: Unknown outcomes
estimate(
    "Chapter 2 · estimate 3 of 7", "10 unknown outcomes/s (~290,000 / day)",
    calc="From peak &amp; monthly scale: <b>10,000/s &times; 0.1 %</b> processor timeout rate = <b>10 unknowns/s</b>; 290 M/day &times; 0.1 % = <b>290,000/day</b> (illustrative).",
    threshold="Human support triages tens per hour; " + pid("L2") + " requires <b>99 % resolved in ≤ 15 min</b> (initial target).",
    naive="Treating timeouts as declines double-charges up to 290,000 customers/day; manual ticket triage falls months behind on day one.",
    forces="<b>Durable <code>payment_attempt</code> row written before the call + explicit <code>UNKNOWN</code> state + automated inquiry job</b> as a first-class service.",
    used_in=["C1", "R1", "C6"],
    ref="E-unknown",
    say=["C: Third number: how many bank calls end in an ambiguous timeout?",
         "[+]",
         "C: At a conservative zero point one percent processor timeout rate, ten thousand payments a second produces ten unknown outcomes every single second — and two hundred ninety million payments a day produces two hundred ninety thousand unknowns every day, illustrative.",
         "[+]",
         f"C: Human operations can inspect tens of tickets an hour, while {ps('L2')} requires ninety-nine percent of unknowns resolved within fifteen minutes.",
         "[+]",
         "C: Treating timeouts as declines and retrying blindly could double-charge up to two hundred ninety thousand customers a day. Dumping them into a support queue falls months behind on day one.",
         "[+]",
         "C: That forces a durable attempt record written before calling the processor, an explicit UNKNOWN state, and an automated inquiry job.",
         "[+]",
         "C: This number drives challenge one, kills runner-up R1, and sets challenge six's operational alarm."])

# Estimate 4: Derived latency budget
estimate(
    "Chapter 2 · estimate 4 of 7", "2,000 ms latency budget, derived by subtraction",
    calc="From NFR: <b>2,000 ms</b> p99 deadline &minus; <b>1,500 ms</b> processor p99 = 500 ms left. Ours: 10 edge + 15 pre-commit + 50 adapter/net + 15 post-commit = <b>90 ms</b>; <b>410 ms spare</b>.",
    threshold="<b>2,000 ms p99</b> checkout deadline (initial target); crossing it triggers client timeouts and retry storms.",
    naive="Synchronous webhook calls, synchronous balance sums, or in-request processor retries blow past 2,000 ms and multiply duplicates.",
    forces="<b>Two tiny single-partition commits around one bounded processor call</b>; webhooks and balance projections strictly async via outbox.",
    used_in=["V1", "C1", "C3"],
    ref="E-budget",
    kind="budget",
    say=["C: Fourth number: our derived latency budget — subtracting what we do not control from the two-second deadline.",
         "[+]",
         "C: Start at two thousand milliseconds p99. An external card processor takes up to fifteen hundred milliseconds at p99, leaving five hundred milliseconds total. We spend ten milliseconds at edge validation, fifteen milliseconds for the pre-call commit, fifty milliseconds for adapter and network overhead, and fifteen milliseconds for the post-call journal commit — ninety milliseconds of our own work, leaving four hundred ten milliseconds of spare.",
         "[+]",
         "C: Two thousand milliseconds is our hard checkout target. Cross it and merchant clients time out and fire retries, turning a slow minute into a duplicate storm.",
         "[+]",
         "C: So any naive design that waits synchronously for merchant webhooks, sums ledger balances inline, or retries the processor inside the request breaks the deadline.",
         "[+]",
         "C: This forces a razor-thin hot path: two tiny single-partition commits around one bounded processor call, with webhooks and balance updates pushed off the request via the outbox.",
         "[+]",
         "C: You will see this budget shape version one, challenge one, and challenge three."])

# Budget bar figure
S(dia("Chapter 2 · latency budget", "2,000 ms p99: the bank takes 1,500 ms, our code takes 90 ms", "budget"),
  ["C: Here is that subtraction as one bar. Fifteen hundred milliseconds belong to the external processor.",
   "C: Our entire stack — edge, pre-commit, adapter, and post-commit — takes ninety milliseconds. Notice two consequences: first, raw CPU speed is microseconds inside a second-long bank call, which informs our Go runtime choice. Second, four hundred ten milliseconds of spare absorbs network jitter and a synchronous standby failover without breaching two seconds."],
  steps=False)

# Estimate 5: Storage & key retention
estimate(
    "Chapter 2 · estimate 5 of 7", "580 TB of entries (7 yr) · 600 GB of keys (7 d)",
    calc="From retention &amp; monthly scale: 290 M/day &times; 4 entries &times; 2,555 days &approx; <b>2.9 trillion rows &times; 200 B &approx; 580 TB</b>; keys: 290 M &times; 7 d &times; 300 B &approx; <b>600 GB</b>.",
    threshold="Practical hot NVMe + B-tree index footprint per PostgreSQL shard: <b>~2–4 TB</b> (illustrative); 580 TB across 10 primaries = 58 TB each.",
    naive="Keeping 7 years of rows and unbounded idempotency keys in live PostgreSQL bloats indexes, stalls vacuum, and spikes write latency.",
    forces="<b>Time-partitioned hot tables (90 days live, ~21 TB total / ~2 TB per primary) + Parquet 7-year archive</b>; <b>7-day TTL</b> on idempotency keys.",
    used_in=["V1", "C2", "C5"],
    ref="E-storage",
    say=["C: Fifth number: seven years of immutable journal storage and idempotency-key footprint.",
         "[+]",
         "C: From the monthly and retention scale lines: two hundred ninety million payments a day times four entries times two thousand five hundred fifty-five days is roughly two point nine trillion rows. At two hundred bytes a row with indexes, that is about five hundred eighty terabytes. Seven days of idempotency keys at three hundred bytes each is about six hundred gigabytes.",
         "[+]",
         "C: A practical hot working set per PostgreSQL primary is two to four terabytes before B-tree depth and vacuum hurt tail latency, illustrative.",
         "[+]",
         "C: Keeping seven years of entries and forever-retained keys inside live primaries puts fifty-eight terabytes on every shard and stalls writes.",
         "[+]",
         "C: That forces monthly time partitions — ninety days hot, roughly two terabytes per primary — with older partitions archived as immutable Parquet in object storage for seven years, and a documented seven-day expiry on idempotency keys.",
         "[+]",
         "C: You will see this in version one, challenge two's key-expiry push, and challenge five."])

# Estimate 6: Reconciliation batch size
estimate(
    "Chapter 2 · estimate 6 of 7", "290 M settlement lines/day (~58 GB / day)",
    calc="From monthly scale: 9 B / 31 &approx; <b>290 M settled payments/day</b> &times; ~200 B/line &approx; <b>58 GB/day</b>. At 1 M lines/s in Spark, the outer join takes <b>~5 minutes</b>.",
    threshold="Finance close SLA: <b>breaks owned within 1 business day</b> (initial target); live primaries cannot absorb a 290 M-row join.",
    naive="Loading 290 M rows into live PostgreSQL locks payments; comparing daily totals hides offsetting errors; matching on amount + time collides.",
    forces="<b>Offline Spark batch join by <code>attempt_ref</code></b> against immutable ledger expectations, outputting only mismatches (~0.01 % &approx; 29 k rows) into an owned break queue.",
    used_in=["C5", "C6"],
    ref="E-recon",
    say=["C: Sixth number: how big is the daily settlement reconciliation job?",
         "[+]",
         "C: Nine billion payments a month is roughly two hundred ninety million lines a day. At two hundred bytes a line, processors drop about fifty-eight gigabytes of settlement files every night. A Spark outer join at one million lines a second finishes in roughly five minutes.",
         "[+]",
         "C: Our operational SLA requires every break owned within one business day, without touching live checkout latency.",
         "[+]",
         "C: Loading two hundred ninety million lines into PostgreSQL contends with ten thousand payments a second. Comparing daily totals hides offsetting errors, and matching by amount and timestamp collides on identical nine-ninety-nine subscriptions.",
         "[+]",
         "C: That forces an offline Spark join keyed by our own attempt reference, producing a small, typed, owned break queue.",
         "[+]",
         "C: You will see this in challenge five and challenge six."])

# Estimate 7: Gateway vs direct processor break-even
estimate(
    "Chapter 2 · estimate 7 of 7", "Gateway vs direct break-even: ~$10 M / month",
    calc="Direct team + PCI Level 1 audit (~<b>$80 k / mo</b>) &divide; <b>0.7 %</b> blended gateway premium &approx; <b>$11.4 M / mo</b> (~<b>$10 M / mo</b>). Our scale: 9 B &times; ~$30 &approx; <b>$270 B / mo</b>.",
    threshold="<b>~$10 M / month</b> card volume crossover (illustrative): below it, a gateway wins; above it, direct interchange-plus pays for itself.",
    naive="Gateway-only at 9 B/month burns hundreds of millions a year in margin; building direct processor rails at $1 M/month wastes a team and delays launch 6 months.",
    forces="<b>Direct processor adapters behind one canonical port</b> at our volume (with a gateway as just another adapter) — and chapter 5's exact crossover.",
    used_in=["V1", "ch5"],
    ref="E-gateway",
    say=["C: Seventh and final major number: the business math of gateway versus direct processor integration.",
         "[+]",
         "C: A hosted gateway charges a blended rate roughly zero point seven percent above direct interchange-plus pricing, illustrative. A dedicated direct-integration team plus PCI Level One certification costs roughly eighty thousand dollars a month. Divide eighty thousand by zero point zero zero seven and you get about eleven million — roughly ten million dollars a month of card volume. Our scale at thirty dollars average ticket is hundreds of billions a month.",
         "[+]",
         "C: Ten million dollars a month is the crossover threshold.",
         "[+]",
         "C: Running exclusively on a blended gateway at nine billion payments a month leaves hundreds of millions on the table every year. Conversely, building direct processor rails for an early startup wastes six months of engineering.",
         "[+]",
         "C: That forces direct processor adapters behind one canonical Go port at our scale — and gives us the exact crossover for chapter five's simpler alternate.",
         "[+]",
         "C: You will see this in version one, challenge one's adapter card, and chapter five."])

# Closing summary table
S(plain(
    "Chapter 2 · summary", "Seven numbers, seven decisions",
    table(["Number", "Arithmetic", "What it forces"], [
        ["<b>40,000 entries/s</b>", "10 k/s &times; 4 rows; 10 k commits/s", "64 shards by <code>merchant_id</code>"],
        ["<b>5 k/s hot · 300/s retry</b>", "vs ~670/s row lock; 3 % retries", "Append-only + projector; insert-first keys"],
        ["<b>10 unknowns/s</b>", "10 k/s &times; 0.1 % timeout (290 k/d)", "Durable attempt + <code>UNKNOWN</code> + inquiry"],
        ["<b>90 ms / 2,000 ms</b>", "2,000 &minus; 1,500 bank &minus; 410 spare", "2 tiny commits; async webhooks"],
        ["<b>580 TB · 600 GB</b>", "2.9 T &times; 200 B; 7 d keys &times; 300 B", "90 d hot + Parquet archive; 7 d TTL"],
        ["<b>290 M lines/d</b>", "58 GB/d; ~5 min Spark join", "Offline Spark join by <code>attempt_ref</code>"],
        ["<b>~$10 M/mo</b>", "$80 k/mo &divide; 0.7 % gateway fee", "Direct adapters; gateway below line"],
    ], "bt xs")),
  ["C: All seven numbers on one slide, ready for the recap sheet.",
   "[+]", "C: Forty thousand entries a second forces sixty-four merchant-keyed shards.",
   "[+]", "C: Five thousand writes a second on one merchant and three hundred retries a second force append-only entries and insert-first keys.",
   "[+]", "C: Ten unknowns a second forces an automated inquiry service.",
   "[+]", "C: Ninety milliseconds inside a two-second budget keeps webhooks and balance updates off the request path.",
   "[+]", "C: Five hundred eighty terabytes forces ninety-day hot partitions plus seven-year Parquet archive and seven-day key expiry.",
   "[+]", "C: Two hundred ninety million settlement lines a day forces an offline Spark join by attempt reference.",
   "[+]", "C: And ten million dollars a month sets the direct-processor versus gateway boundary."])
