workspace "SD-44 · Payment processing & double-entry ledger" "Take a payment once across unreliable banks, record balanced immutable entries, and prove the books agree." {

    # One workspace for every C4 picture of SD-44 (video and Markdown). Drawn by c4-diagrams (native renderer;
    # placement is the "grid" of each view in views.json):
    #   render_c4.py --dsl workspace.dsl --spec views.json --out video/svg
    # V1 … V5, flows, challenge break/fix views and the recap are all derived in views.json from the one master container view,
    # so every box keeps its pixel position from V1 to the recap.

    !identifiers hierarchical
    !impliedRelationships false

    model {
        merch = person "Merchant app" "Checkout, refunds, query."
        mwh   = softwareSystem "Merchant webhooks" "Async event endpoint." "External"
        fin   = person "Finance ops" "Breaks, adjustments, audit."
        proc  = softwareSystem "Card processors" "Auth, capture, daily files." "External"
        # runner-up R1 only (board view): backup processor for blind timeout failover
        proc2 = softwareSystem "Backup processor" "Second acquirer on timeout." "External"
        # chapter 5 only: hosted gateway for low-volume alternate
        gw    = softwareSystem "Payment gateway" "Hosted API, card vault." "External"

        sys = softwareSystem "Payments & ledger" "Pays once, balances books." {
            pay = container "Payment service" "API, state, double entry." "Go" "App" {
                edge  = component "API & validator" "Auth, minor units, 2 s." "Go"
                idem  = component "Idempotency gate" "Insert-first, req hash." "Go"
                fsm   = component "State machine" "Conditional transitions." "Go"
                pcli  = component "Processor client" "Attempt ref, deadline." "Go"
                cb    = component "Circuit breaker" "Stops new calls only." "Go"
                jpost = component "Journal & outbox" "Zero-sum + outbox row." "Go"
            }
            adp  = container "Processor adapter" "3 error classes." "Go" "App"
            db   = container "Ledger database" "64 shards by merchant." "PostgreSQL" "Database"
            inq  = container "Inquiry job" "Resolves UNKNOWN states." "Go" "App"
            log  = container "Event log" "Outbox WAL CDC." "Kafka" "Queue"
            wh   = container "Webhook sender" "Signed, retried events." "Go" "App"
            proj = container "Balance projector" "Async account balances." "Go" "App"
            rec  = container "Reconciliation" "Daily ref match, breaks." "Spark" "App" {
                load  = component "File loader" "Raw SFTP, checksum." "Spark"
                exp   = component "Expectations" "Captured attempt rows." "Spark"
                match = component "Ref matcher" "Outer join attempt_ref." "Spark"
                brk   = component "Break queue" "Typed, owned, aged." "Go"
                adj   = component "Adjuster" "Reversing entries." "Go"
            }
            # runner-up R2 only (board2 view): Redis lock store drawn into inq's cell
            lock = container "Lock store" "Lease per payment ID." "Redis" "Database"
            # chapter 5 only: low-volume gateway + single primary alternate
            apay = container "Payments app" "Go, polled outbox." "Go" "App"
            adb  = container "Ledger DB" "One primary + standby." "PostgreSQL" "Database"
        }

        # ── L1 context ── arrows in C4 "uses" direction
        merch -> sys "Pay, refund, query" "HTTPS"
        sys -> mwh "Signed events" "Webhook"
        sys -> proc "Auth, settle" "HTTPS, SFTP"
        fin -> sys "Breaks, adjust" "HTTPS"

        # ── L2 containers ──
        merch -> sys.pay "Pay, refund" "HTTPS"
        sys.wh -> merch "Signed webhooks" "Webhook"
        sys.pay -> sys.db "State, journal, outbox" "SQL"
        sys.pay -> sys.adp "Auth, capture, void" "gRPC"
        sys.adp -> proc "Charge, inquire" "HTTPS"
        sys.inq -> sys.db "Poll UNKNOWN, resolve" "SQL"
        sys.inq -> sys.adp "Inquire, reverse" "gRPC"
        sys.db -> sys.log "Outbox CDC" "Kafka"
        sys.wh -> sys.log "Reads events" "Kafka"
        sys.proj -> sys.log "Reads journal" "Kafka"
        sys.proj -> sys.db "Updates balances" "SQL"
        sys.rec -> proc "Settlement files" "SFTP"
        sys.rec -> sys.db "Expectations, breaks" "SQL"
        fin -> sys.rec "Triage, adjust" "HTTPS"

        # ── runner-up R1 (board view only) ──
        sys.adp -> proc2 "Failover on timeout" "HTTPS"
        # ── runner-up R2 (board2 view only) ──
        sys.pay -> sys.lock "Locks payment ID" "Redis"

        # ── chapter 5 alternate path ──
        merch -> sys.apay "Pay, refund, query" "HTTPS"
        sys.apay -> sys.adb "Journal, polled outbox" "SQL"
        sys.apay -> gw "Authorise, capture" "HTTPS"
        fin -> sys.adb "Daily file check" "SQL"

        # ── L3 payment service ──
        merch -> sys.pay.edge "Pay, refund" "HTTPS"
        sys.pay.edge -> sys.pay.idem "Key + hash"
        sys.pay.idem -> sys.db "Insert key first" "SQL"
        sys.pay.idem -> sys.pay.fsm "New intent"
        sys.pay.fsm -> sys.pay.pcli "Attempt ref"
        sys.pay.pcli -> sys.pay.cb "Check health"
        sys.pay.cb -> sys.adp "Authorise, capture" "gRPC"
        sys.pay.fsm -> sys.pay.jpost "Commit posting"
        sys.pay.jpost -> sys.db "Entries + outbox" "SQL"

        # ── L3 reconciliation ──
        sys.rec.load -> proc "Settlement file" "SFTP"
        sys.rec.load -> sys.rec.match "Raw lines"
        sys.rec.exp -> sys.db "Read captures" "SQL"
        sys.rec.exp -> sys.rec.match "Expected rows"
        sys.rec.match -> sys.rec.brk "Mismatches"
        fin -> sys.rec.brk "Triage breaks" "HTTPS"
        sys.rec.brk -> sys.rec.adj "Approved fix"
        sys.rec.adj -> sys.db "Reversing txn" "SQL"
    }

    views {
        systemContext sys "c4-context" "Payments & ledger — system context" {
            include merch mwh fin proc sys
            autoLayout lr 260 140
        }

        # Master container view: 11 elements in 3x5 grid. V1 … V5 are filters of it (views.json).
        container sys "containers" "Payments & ledger — containers" {
            include merch fin proc sys.pay sys.adp sys.db sys.inq sys.log sys.wh sys.proj sys.rec
            autoLayout tb 80 30
        }

        # Runner-up R1 board: same master layout with Backup processor in col 5 row 3 (fin excluded since hidden in R1).
        container sys "board" "Payments & ledger — runner-up board 1" {
            include merch proc proc2 sys.pay sys.adp sys.db sys.inq sys.log sys.wh sys.proj sys.rec
            autoLayout tb 80 30
        }

        # Runner-up R2 board: same master layout with Redis Lock store in proj's cell (directly above pay).
        container sys "board2" "Payments & ledger — runner-up board 2" {
            include merch fin proc sys.pay sys.adp sys.db sys.inq sys.log sys.wh sys.lock sys.rec
            autoLayout tb 80 30
        }

        # Chapter 5 alternate: gateway + single primary + polled outbox.
        container sys "alt" "Payments & ledger — gateway alternate" {
            include merch fin gw sys.apay sys.adb
            autoLayout lr 200 80
        }

        component sys.pay "comp-pay" "Payment service — components" {
            include merch sys.db sys.adp sys.pay.edge sys.pay.idem sys.pay.fsm sys.pay.pcli sys.pay.cb sys.pay.jpost
            autoLayout lr 160 120
        }

        component sys.rec "comp-rec" "Reconciliation — components" {
            include proc sys.db fin sys.rec.load sys.rec.exp sys.rec.match sys.rec.brk sys.rec.adj
            autoLayout lr 160 120
        }
    }
}
