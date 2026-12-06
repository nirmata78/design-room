workspace "SD-102 · Reactive object sync engine" "Local-first state sync of a work graph: query-shaped replicas on every client, one ordered change feed per workspace, access as data." {

    # One workspace for every C4 picture of SD-102 (video and Markdown). Drawn by c4-diagrams (c4-diagrams@dev-standards;
    # placement is the "grid" of each view in views.json):
    #   render_c4.py --dsl workspace.dsl --spec views.json --out video/svg
    # V1 … V3, flows, challenge break/fix views and the recap are derived in views.json from the one master container view,
    # so every box keeps its pixel position from V1 to the recap.

    !identifiers hierarchical
    !impliedRelationships false

    model {
        member = person "Member" "Web, mobile, desktop."
        admin  = person "Workspace admin" "Changes who sees what."
        auto   = softwareSystem "Automations" "Rules, integrations." "External"
        search = softwareSystem "Search service" "Full-text, org-wide." "External"

        eng = softwareSystem "Object sync engine" "Local replicas of the work graph, kept live." {
            client = container "Client SDK" "Local store, mutation queue." "IndexedDB, SQLite" "App" {
                ui     = component "Live queries" "Re-render changed keys." "TypeScript"
                store  = component "Local store" "Rows with versions." "IndexedDB"
                queue  = component "Mutation queue" "Pending, by ID." "TypeScript"
                rebase = component "Rebaser" "Server state + pending." "TypeScript"
                conn   = component "Sync connection" "Leader tab only." "WebSocket"
                bus    = component "Tab bus" "Other tabs re-read." "BroadcastChannel"
                mig    = component "Schema migrator" "Local schema version." "TypeScript"
            }
            sync = container "Sync server" "Sockets, deltas, reach." "Go" "App" {
                hs    = component "Handshake" "Token, cursor, scope." "Go"
                reg   = component "Subscription registry" "Projections by home." "Go"
                feed  = component "Feed reader" "Changes by workspace." "Go"
                scope = component "Scope tracker" "Reach per session." "Go"
                diff  = component "Delta builder" "Put, patch, evict." "Go"
                fp    = component "Fingerprints" "Versions each session has." "Go"
                lanes = component "Send lanes" "Evictions before data." "Go"
                audit = component "Audit checker" "Compares client hashes." "Go"
            }
            db     = container "Work graph DB" "Objects, homes, members." "PostgreSQL" "Database"
            log    = container "Change log" "Ordered per workspace." "Kafka" "Queue"
            inval  = container "Invalidator" "Coalesces, routes changes." "Go" "App"
            loader = container "Object loader" "Loads rows, runs mutators." "Go" "App"
            cache  = container "Object cache" "Rows by version." "Redis" "Database"
        }

        # ── L1 context ── arrows in C4 "uses" direction
        member -> eng "Reads, edits, live" "WebSocket"
        admin -> eng "Changes access" "WebSocket"
        auto -> eng "Bulk mutations" "HTTPS"
        member -> search "Full-text search" "HTTPS"
        eng -> search "Change feed" "Events"

        # ── L2 containers ──
        member -> eng.client "Reads, edits" "In-app"
        eng.client -> eng.sync "Subscribe, push" "WebSocket" "Live"
        eng.client -> search "Search" "HTTPS"
        auto -> eng.sync "Bulk mutations" "HTTPS"
        eng.sync -> eng.db "Queries, mutations" "SQL"
        eng.db -> eng.log "Row changes" "CDC"
        eng.sync -> eng.log "Reads the feed" "Kafka"
        eng.inval -> eng.log "Invalidations" "Kafka"
        eng.sync -> eng.loader "Load, mutate" "gRPC"
        eng.loader -> eng.db "Misses, mutators" "SQL"
        eng.loader -> eng.cache "Rows by version" "RESP"

        # ── the alternate path (chapter 5): pull since a version, poked. Tagged so the master view leaves it out.
        eng.client -> eng.sync "Pull since v, poke" "WebSocket" "Alternate"

        # ── L3 sync server ──
        eng.client -> eng.sync.hs "Hello, subscribe" "WebSocket"
        eng.sync.hs -> eng.sync.reg "Subscriptions"
        eng.sync.hs -> eng.sync.scope "Scope version"
        eng.sync.reg -> eng.loader "Load by key" "gRPC"
        eng.sync.feed -> eng.log "Reads the feed" "Kafka"
        eng.sync.feed -> eng.sync.reg "Match by home"
        eng.sync.feed -> eng.sync.scope "Access changes"
        eng.sync.feed -> eng.sync.diff "Changed objects"
        eng.sync.diff -> eng.sync.scope "Still reachable?"
        eng.sync.diff -> eng.sync.fp "Versions held"
        eng.sync.diff -> eng.sync.lanes "Put, patch, evict"
        eng.sync.lanes -> eng.client "Frames" "WebSocket"
        eng.sync.audit -> eng.sync.fp "Server hashes"

        # ── L3 client SDK ──
        member -> eng.client.ui "Taps, types" "In-app"
        eng.client.ui -> eng.client.store "Live queries"
        eng.client.ui -> eng.client.queue "Mutations"
        eng.client.queue -> eng.client.store "Optimistic writes"
        eng.client.rebase -> eng.client.store "Server state + pending"
        eng.client.rebase -> eng.client.queue "Unacked"
        eng.client.conn -> eng.client.rebase "Deltas, acks"
        eng.client.conn -> eng.client.queue "Push pending"
        eng.client.conn -> eng.sync "Frames" "WebSocket"
        eng.client.rebase -> eng.client.bus "Changed keys"
        eng.client.mig -> eng.client.store "Local schema"
    }

    views {
        systemContext eng "c4-context" "Object sync engine — system context" {
            include *
            autoLayout lr 260 140
        }

        container eng "containers" "Object sync engine — containers" {
            include member auto search eng.client eng.sync eng.db eng.log eng.inval eng.loader eng.cache
            exclude "relationship.tag==Alternate"
            autoLayout tb 80 30
        }

        container eng "alt" "Object sync engine — pull since a version" {
            include member eng.client eng.sync eng.db
            exclude "relationship.tag==Live"
            autoLayout lr 200 80
        }

        component eng.sync "comp-sync" "Sync server — components" {
            include eng.client eng.log eng.loader eng.sync.hs eng.sync.reg eng.sync.feed eng.sync.scope eng.sync.diff eng.sync.fp eng.sync.lanes eng.sync.audit
            autoLayout lr 160 120
        }

        component eng.client "comp-client" "Client SDK — components" {
            include member eng.sync eng.client.ui eng.client.store eng.client.queue eng.client.rebase eng.client.conn eng.client.bus eng.client.mig
            autoLayout lr 160 120
        }
    }
}
