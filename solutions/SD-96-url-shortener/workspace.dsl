workspace "SD-96 · URL shortener" "Short codes for 100 million new links a month and redirects for 10 billion clicks, worldwide." {

    # One workspace for every C4 picture of SD-96 (video and Markdown). Drawn by c4-diagrams (c4-diagrams@dev-standards;
    # placement is the "grid" of each view in views.json; autoLayout sets the fallback rank direction):
    #   render_c4.py --dsl workspace.dsl --spec views.json --out video/svg
    # V1 … V5, flows, challenge breaks, runner-ups and the recap are all derived in views.json from the one master container
    # view below, so every box keeps its pixel position from V1 to the recap.

    !identifiers hierarchical
    !impliedRelationships false

    model {
        user  = person "People clicking" "Open short links."
        owner = person "Owners and T&S" "Create; withdraw links."
        dest  = softwareSystem "Destination sites" "The long URLs." "External"
        clsf  = softwareSystem "URL classifier" "Known-bad URLs." "External"
        wh    = softwareSystem "Data warehouse" "Daily click export." "External"

        sh = softwareSystem "URL shortener" "Short codes, redirects." {
            edge     = container "Edge cache" "Copies near the user." "CDN" "App"
            redirect = container "Redirect service" "Answers 302 from memory." "Go" "App" {
                handler = component "HTTP handler" "Parses; answers 302." "Go"
                resolve = component "Resolver" "Single flight per code." "Go"
                local   = component "In-process cache" "60 s; 10 s for a 404." "ristretto"
                cclient = component "Cache client" "2 ms timeout." "Go"
                sclient = component "Store client" "20 ms timeout." "pgx"
                emit    = component "Click emitter" "Buffers after the answer." "Go"
                listen  = component "Invalidation listener" "Drops a code at once." "Go"
            }
            create   = container "Create service" "Codes, aliases, takedowns." "Go" "App" {
                api    = component "API handler" "Idempotency key; 409." "Go"
                limit  = component "Rate limiter" "Token bucket per key." "Go"
                gen    = component "Code generator" "Next ID, then a shuffle." "Go"
                holder = component "Range holder" "1,000 IDs a lease." "Go"
                writer = component "Store writer" "ON CONFLICT DO NOTHING." "pgx"
                tkd    = component "Takedown handler" "Status, event, purge." "Go"
            }
            cache  = container "Shared cache" "Hot links, LFU." "Redis Cluster" "Database"
            store  = container "Link store" "PK on code; 16 shards." "PostgreSQL" "Database"
            events = container "Event log" "Clicks, invalidations." "Kafka" "Queue"
            stats  = container "Click stats" "Counts per minute." "Flink, ClickHouse" "Database"
            alloc  = container "Range allocator" "1,000 IDs per lease." "etcd" "Database"
            probe  = container "Prober" "Create, follow, block." "Go" "App"
            app    = container "Link app" "Create, redirect, cache." "Go" "App"
            pg     = container "One PostgreSQL" "Links, counts; a replica." "PostgreSQL" "Database"
        }

        # ── L1 context ── arrows point from the user to what it uses (C4 "uses" direction)
        user -> sh "Opens short links" "HTTPS"
        user -> dest "Follows Location" "HTTPS"
        owner -> sh "Creates, withdraws" "HTTPS"
        sh -> clsf "Checks URLs" "HTTPS"
        sh -> wh "Daily click export" "Batch"

        # ── L2 containers ──
        user -> sh.redirect "Opens short link" "HTTPS"
        user -> sh.edge "Opens short link" "HTTPS"
        sh.edge -> sh.redirect "On a miss" "HTTPS"
        sh.redirect -> sh.cache "Looks up code" "RESP"
        sh.redirect -> sh.store "Reads on a miss" "SQL"
        sh.redirect -> sh.events "Clicks; invalidations" "Kafka"
        sh.stats -> sh.events "Counts clicks" "Kafka"
        owner -> sh.create "Creates, withdraws" "HTTPS"
        sh.create -> sh.store "Inserts" "SQL"
        sh.create -> sh.events "Invalidations" "Kafka"
        sh.create -> sh.edge "Purges" "HTTPS"
        sh.create -> sh.stats "Reads counts" "SQL"
        sh.create -> sh.alloc "Leases ranges" "gRPC"
        sh.probe -> sh.edge "Follows test links" "HTTPS"
        sh.probe -> sh.create "Creates, blocks" "HTTPS"

        # ── L3 redirect service ──
        sh.edge -> sh.redirect.handler "On a miss" "HTTPS"
        sh.redirect.handler -> sh.redirect.resolve "Resolves code"
        sh.redirect.handler -> sh.redirect.emit "After the answer"
        sh.redirect.resolve -> sh.redirect.local "Reads first"
        sh.redirect.resolve -> sh.redirect.cclient "On a miss"
        sh.redirect.resolve -> sh.redirect.sclient "Then"
        sh.redirect.cclient -> sh.cache "GET link:code" "RESP"
        sh.redirect.sclient -> sh.store "SELECT by code" "SQL"
        sh.redirect.emit -> sh.events "Clicks" "Kafka"
        sh.redirect.listen -> sh.events "Invalidations" "Kafka"
        sh.redirect.listen -> sh.redirect.local "Drops codes"
        sh.redirect.listen -> sh.cache "Deletes keys" "RESP"

        # ── L3 create service ──
        owner -> sh.create.api "Creates, withdraws" "HTTPS"
        sh.create.api -> sh.create.limit "Checks"
        sh.create.api -> sh.create.gen "Next code"
        sh.create.api -> sh.create.writer "Inserts"
        sh.create.api -> sh.create.tkd "Withdraws"
        sh.create.gen -> sh.create.holder "Next ID"
        sh.create.holder -> sh.alloc "Leases 1,000" "gRPC"
        sh.create.writer -> sh.store "INSERT" "SQL"
        sh.create.tkd -> sh.store "status = blocked" "SQL"
        sh.create.tkd -> sh.events "Invalidation" "Kafka"
        sh.create.tkd -> sh.edge "Purge c/code" "HTTPS"

        # ── chapter 5: the alternate, one app and one database ──
        user -> sh.app "Opens short links" "HTTPS"
        owner -> sh.app "Creates" "HTTPS"
        sh.app -> sh.pg "Links, counts" "SQL"
    }

    views {
        systemContext sh "c4-context" "URL shortener — system context" {
            include sh user owner dest clsf wh
            autoLayout lr 260 140
        }

        # The master container view: every container that ever appears. V1 … V5 are filters of it (views.json).
        container sh "containers" "URL shortener — containers" {
            include user owner sh.edge sh.redirect sh.create sh.cache sh.store sh.events sh.stats sh.alloc sh.probe
            autoLayout tb 80 30
        }

        # Chapter 5: one app and one database, drawn on its own (a smaller system, not a delta of V5).
        container sh "alt" "URL shortener — the one-database alternate" {
            include user owner sh.app sh.pg
            autoLayout lr 200 80
        }

        component sh.redirect "comp-redirect" "Redirect service — its components" {
            include sh.edge sh.cache sh.store sh.events sh.redirect.handler sh.redirect.resolve sh.redirect.local sh.redirect.cclient sh.redirect.sclient sh.redirect.emit sh.redirect.listen
            autoLayout lr 160 120
        }

        component sh.create "comp-create" "Create service — its components" {
            include owner sh.alloc sh.store sh.events sh.edge sh.create.api sh.create.limit sh.create.gen sh.create.holder sh.create.writer sh.create.tkd
            autoLayout lr 160 120
        }
    }
}
