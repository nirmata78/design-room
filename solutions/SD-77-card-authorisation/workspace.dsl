workspace "SD-77 · Card authorisation and issuer processing" "Approve or decline card purchases inside the network's deadline, hold the money, and settle it from the clearing file." {

    # One workspace for every C4 picture of SD-77 (video and Markdown). Drawn by c4-diagrams (native renderer;
    # placement is the "grid" of each view in views.json):
    #   render_c4.py --dsl workspace.dsl --spec views.json --out video/svg
    # V1 … V3, flows, challenge break/fix views and the recap are all derived in views.json from the one master container view,
    # so every box keeps its pixel position from V1 to the recap.

    !identifiers hierarchical
    !impliedRelationships false

    model {
        ana = person "Fraud analysts" "Write and roll out rules."
        net = softwareSystem "Card network" "Via the processor link." "External"
        nclr = softwareSystem "Network clearing" "Daily clearing files." "External"
        ledger = softwareSystem "Core ledger" "Posted money, statements." "External"

        ia = softwareSystem "Issuer authorisation" "Decides, holds, clears." {
            auth = container "Auth service" "Maps, decides, replies." "Go" "App" {
                map  = component "Message mapper" "ISO 8583 in, answer out." "Go"
                fread = component "Feature reader" "Burst counters, 1 trip." "Go"
                reng = component "Rules engine" "Sandboxed rule set vN." "Go"
                mcli = component "Model client" "Score, 60 ms cut-off." "Go"
                pol  = component "Fail policy" "Table + exposure caps." "Go"
                res  = component "Reserve writer" "One conditional write." "Go"
            }
            store = container "Auth store" "Balances, holds, messages." "PostgreSQL" "Database"
            model = container "Model scorer" "Fraud score per auth." "Python" "App"
            rules = container "Rule service" "Versioned rule sets." "Go" "App"
            clear = container "Clearing & posting" "Network files: match, post." "Java" "App" {
                load = component "File loader" "Checksum, record IDs." "Java"
                exact = component "Exact matcher" "By network reference." "Java"
                fuzzy = component "Fuzzy matcher" "Card, merchant, window." "Java"
                post = component "Hold poster" "Hold to posted, once." "Java"
                lpost = component "Ledger poster" "Keyed by record ID." "Java"
                exp  = component "Hold expirer" "After the day's file." "Java"
            }
            feat = container "Feature store" "Burst and pattern counts." "Redis" "Database"
            log  = container "Decision log" "Decisions and advices." "Kafka" "Queue"
            jobs = container "Stream jobs" "Aggregates and SLIs." "Flink" "App"
            # runner-up R1 only (the board view): a lock per account in Redis, drawn into the feature store's cell
            lock = container "Account locks" "Lease per account." "Redis" "Database"
            # runner-up R2 only (board2): one writer per account behind a partitioned log, drawn into the decision log's cell
            wlog = container "Request log" "Partition per account." "Kafka" "Queue"
            # chapter 5 only: authorisation hosted by the processor
            sync = container "Limits sync" "Uploads rules, limits." "Go" "App"
            pjob = container "Posting job" "Clearing to ledger." "Java" "App"
        }

        # ── L1 context ── arrows from caller to what it uses (C4 "uses" direction)
        net -> ia "Auths, reversals, advices" "ISO 8583"
        ia -> nclr "Fetches clearing files" "SFTP"
        ana -> ia "Rules, rollouts" "HTTPS"
        ia -> ledger "Posts, reads changes" "gRPC"

        # ── L2 containers ──
        net -> ia.auth "Auth, advice" "ISO 8583"
        ia.auth -> ia.store "Writes holds" "SQL"
        ia.auth -> ia.model "Scores" "gRPC"
        ia.auth -> ia.rules "Loads rule set" "gRPC"
        ana -> ia.rules "Publishes rules" "HTTPS"
        ia.clear -> nclr "Clearing files" "SFTP"
        ia.clear -> ia.store "Updates holds" "SQL"
        ia.clear -> ledger "Writes postings" "gRPC"
        ia.auth -> ia.feat "Counts bursts" "Redis"
        ia.store -> ia.log "Outbox relay" "Kafka"
        ia.jobs -> ia.log "Consumes" "Kafka"
        ia.jobs -> ia.feat "Pattern counts" "Redis"

        # ── runner-up R1 (the board view only)
        ia.auth -> ia.lock "Locks account" "Redis"
        # ── runner-up R2 (board2 only)
        ia.auth -> ia.wlog "Appends, waits" "Kafka"
        ia.wlog -> ia.store "Writer applies" "SQL"

        # ── the alternate path (chapter 5): the processor decides with our uploaded limits and rules.
        ana -> ia.sync "Edits limits" "HTTPS"
        ia.sync -> net "Uploads rules" "HTTPS"
        ia.pjob -> nclr "Clearing files" "SFTP"
        ia.pjob -> ledger "Posts" "gRPC"

        # ── L3 auth service ──
        net -> ia.auth.map "Auth, advice" "ISO 8583"
        ia.auth.map -> ia.auth.fread "Request"
        ia.auth.map -> ia.auth.reng "Request"
        ia.auth.fread -> ia.feat "INCR + MGET" "Redis"
        ia.auth.fread -> ia.auth.reng "Features"
        ia.auth.reng -> ia.rules "Rule set vN" "gRPC"
        ia.auth.reng -> ia.auth.mcli "Rule verdict"
        ia.auth.mcli -> ia.model "Score" "gRPC"
        ia.auth.mcli -> ia.auth.pol "Score or late"
        ia.auth.pol -> ia.auth.res "Decision"
        ia.auth.res -> ia.store "Writes, one txn" "SQL"

        # ── L3 clearing & posting ──
        ia.clear.load -> nclr "Clearing file" "SFTP"
        ia.clear.load -> ia.clear.exact "New records"
        ia.clear.exact -> ia.store "Hold by ref" "SQL"
        ia.clear.exact -> ia.clear.fuzzy "No reference"
        ia.clear.exact -> ia.clear.post "Matched"
        ia.clear.fuzzy -> ia.clear.post "Matched"
        ia.clear.post -> ia.store "Hold to posted" "SQL"
        ia.clear.post -> ia.clear.lpost "Posted record"
        ia.clear.lpost -> ledger "Post by record ID" "gRPC"
        ia.clear.exp -> ia.store "Expire old holds" "SQL"
    }

    views {
        systemContext ia "c4-context" "Issuer authorisation — system context" {
            include *
            autoLayout lr 260 140
        }

        # The master container view: every container that ever appears (11 elements). V1 … V3 are filters of it (views.json).
        container ia "containers" "Issuer authorisation — containers" {
            include ana net nclr ledger ia.auth ia.store ia.model ia.rules ia.clear ia.feat ia.log ia.jobs
            autoLayout tb 80 30
        }

        # Runner-up R1: the master layout with a lock store drawn into the cell the feature store later takes.
        container ia "board" "Issuer authorisation — runner-up board" {
            include ana net nclr ledger ia.auth ia.store ia.model ia.rules ia.clear ia.lock ia.log ia.jobs
            autoLayout tb 80 30
        }

        # Runner-up R2: the master layout with a request log drawn into the decision log's cell.
        container ia "board2" "Issuer authorisation — runner-up board 2" {
            include ana net nclr ledger ia.auth ia.store ia.model ia.rules ia.clear ia.wlog ia.log ia.jobs
            autoLayout tb 80 30
        }

        # Chapter 5: the processor decides (a different system, not a delta of V3).
        container ia "alt" "Issuer authorisation — processor-hosted alternate" {
            include ana net nclr ledger ia.sync ia.pjob
            autoLayout lr 200 80
        }

        component ia.auth "comp-auth" "Auth service — components" {
            include net ia.store ia.model ia.rules ia.feat ia.auth.map ia.auth.fread ia.auth.reng ia.auth.mcli ia.auth.pol ia.auth.res
            autoLayout lr 160 120
        }

        component ia.clear "comp-match" "Clearing & posting — components" {
            include nclr ia.store ledger ia.clear.load ia.clear.exact ia.clear.fuzzy ia.clear.post ia.clear.lpost ia.clear.exp
            autoLayout lr 160 120
        }
    }
}
