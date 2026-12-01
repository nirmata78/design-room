workspace "SD-47 · Ticket booking under contention" "Sell 50,000 stadium seats to 1,000,000 arriving fans without overselling or freezing inventory." {

    !identifiers hierarchical
    !impliedRelationships false

    model {
        fan  = person "Fan" "Joins, picks seats, pays."
        prom = person "Promoter" "Sets layout, adds seats."
        psp  = softwareSystem "Payment provider" "Authorizes and captures." "External"
        noti = softwareSystem "Downstream & waitlist" "Emails, waitlist offers." "External"

        tb = softwareSystem "Ticket booking" "Sells 50k seats under contention." {
            cdn = container "CDN & gateway" "1 s cache, JWT check." "CDN"
            wait = container "Waiting room" "Lobby lottery, AIMD dial." "Go + Redis" "App"
            inv = container "Inventory service" "Claims, holds, sweeper." "Go" "App" {
                claim  = component "Claim engine" "Sorted NOWAIT update." "Go"
                sweep  = component "Hold sweeper" "SKIP LOCKED batches." "Go"
                freeze = component "Freeze & sell gate" "Fenced freeze, sell." "Go"
                layout = component "Layout & release" "Adds seats, versions." "Go"
                outb   = component "Outbox relay" "Tails outbox to Kafka." "Go"
            }
            db = container "Booking DB" "Seats, holds, orders." "PostgreSQL 16" "Database"
            ord = container "Order service" "Checkout saga, reconcile." "Go" "App" {
                chk   = component "Checkout saga" "Freezes, returns 202." "Go"
                psp_c = component "PSP client" "Auth, capture, void." "Go"
                wh    = component "Webhook receiver" "HMAC verify, dedup." "Go"
                rec   = component "Payment reconciler" "Polls UNKNOWN orders." "Go"
                iss   = component "Ticket issuer" "Sells, writes tickets." "Go"
            }
            bus   = container "Seat event log" "Events by event_id." "Kafka" "Queue"
            map   = container "Seat-map cache" "6 KB bitmaps, 304s." "Go + Redis" "Database"
            probe = container "Sale prober" "Synthetic fan, checks." "Go" "App"
            # chapter 5 alternate: one service for small venues
            app   = container "Booking monolith" "Map, claim, pay inline." "Go" "App"
        }

        # ── L1 context ──
        fan -> tb "Joins, holds, pays" "HTTPS"
        prom -> tb "Releases inventory" "HTTPS"
        tb -> psp "Authorizes, captures" "HTTPS"
        noti -> tb "Consumes seat events" "Kafka"

        # ── L2 containers ──
        fan -> tb.cdn "Joins, holds, pays" "HTTPS"
        tb.cdn -> tb.wait "Join, state, admit" "HTTPS"
        tb.cdn -> tb.map "GET bitmap ?v=" "HTTPS"
        tb.cdn -> tb.inv "POST holds" "HTTPS"
        tb.cdn -> tb.ord "POST orders" "HTTPS"
        tb.wait -> tb.inv "Reads hold p99" "gRPC"
        tb.inv -> tb.db "Claims, sweeps" "SQL"
        tb.inv -> tb.bus "Outbox events" "Kafka"
        tb.map -> tb.bus "Consumes events" "Kafka"
        noti -> tb.bus "Consumes events" "Kafka"
        tb.ord -> tb.db "Freeze, orders, tickets" "SQL"
        tb.ord -> psp "Auth, capture" "HTTPS"
        tb.probe -> tb.inv "Canary + invariants" "HTTPS"

        # ── chapter 5 alternate path ──
        tb.cdn -> tb.app "Map, holds, orders" "HTTPS"
        tb.app -> tb.db "Claims, orders" "SQL"
        tb.app -> psp "Auth, capture" "HTTPS"

        # ── L3 inventory service ──
        tb.cdn -> tb.inv.claim "POST holds" "HTTPS"
        prom -> tb.inv.layout "Adds seats" "HTTPS"
        tb.ord -> tb.inv.freeze "Freeze, sell" "gRPC"
        tb.inv.claim -> tb.db "NOWAIT claim" "SQL"
        tb.inv.layout -> tb.db "Inserts seats" "SQL"
        tb.inv.sweep -> tb.db "SKIP LOCKED" "SQL"
        tb.inv.freeze -> tb.db "Fenced update" "SQL"
        tb.inv.outb -> tb.db "Tails outbox" "SQL"
        tb.inv.outb -> tb.bus "Publishes" "Kafka"

        # ── L3 order service ──
        tb.cdn -> tb.ord.chk "POST orders" "HTTPS"
        tb.ord.chk -> tb.inv "Fenced freeze" "gRPC"
        tb.ord.chk -> tb.db "Order row" "SQL"
        tb.ord.chk -> tb.ord.psp_c "Authorize" "Call"
        tb.ord.psp_c -> psp "Auth, capture, void" "HTTPS"
        psp -> tb.ord.wh "Signed webhook" "HTTPS"
        tb.ord.rec -> tb.db "Reads UNKNOWN" "SQL"
        tb.ord.rec -> tb.ord.psp_c "Status query" "Call"
        tb.ord.wh -> tb.ord.iss "Approved" "Call"
        tb.ord.rec -> tb.ord.iss "Resolved" "Call"
        tb.ord.iss -> tb.inv "Sell seats" "gRPC"
        tb.ord.iss -> tb.db "Tickets, confirm" "SQL"
    }

    views {
        systemContext tb "c4-context" "Ticket booking — system context" {
            include *
            autoLayout lr 260 140
        }

        container tb "containers" "Ticket booking — containers" {
            include fan psp noti tb.cdn tb.wait tb.inv tb.db tb.ord tb.bus tb.map tb.probe
            autoLayout tb 80 30
        }

        container tb "alt" "Ticket booking — the one-service alternate" {
            include fan psp tb.cdn tb.app tb.db
            autoLayout lr 200 80
        }

        component tb.inv "comp-inv" "Inventory service — components" {
            include prom tb.cdn tb.ord tb.db tb.bus tb.inv.claim tb.inv.sweep tb.inv.freeze tb.inv.layout tb.inv.outb
            autoLayout lr 160 120
        }

        component tb.ord "comp-ord" "Order service — components" {
            include tb.cdn tb.inv tb.db psp tb.ord.chk tb.ord.psp_c tb.ord.wh tb.ord.rec tb.ord.iss
            autoLayout lr 160 120
        }
    }
}
