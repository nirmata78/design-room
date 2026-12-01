workspace "SD-39 · Nearby / ride matching (geo)" "Match riders to nearby moving drivers: locations in fast, lossy memory per city; assignments as one fenced conditional claim." {

    # One workspace for every C4 picture of SD-39 (video and Markdown). Drawn by c4-diagrams:
    #   render_c4.py --dsl workspace.dsl --spec views.json --out video/svg
    # V1 … V4, flows, challenge break/fix views and the recap are all derived in views.json from the one master container view,
    # so every box keeps its pixel position from V1 to the recap.

    !identifiers hierarchical
    !impliedRelationships false

    model {
        rider  = person "Rider" "Taps request; tracks car."
        driver = person "Driver" "Location every 4 s; accepts."
        eta    = softwareSystem "Routing / ETA" "Road-network travel times." "External"
        life   = softwareSystem "Trip lifecycle" "Pricing, payment, analytics." "External"

        rm = softwareSystem "Ride matching" "Finds, claims and offers nearby drivers." {
            api = container "Ride API" "Requests and car feed." "Go" "App"
            gw  = container "Driver gateway" "5 M streams, offers." "Go + gRPC" "App"
            geo = container "Location index" "In-memory H3 per city." "Go + H3" "Database" {
                ing   = component "Ingest gate" "Drops older seq." "Go"
                cell  = component "H3 mapper" "lat, lng → res 8 / 9." "H3"
                dtab  = component "Driver table" "driver → cell, seq, t." "Map"
                ctab  = component "Cell table" "cell → driver set." "Map"
                exp   = component "Expiry sweeper" "Evicts silent > 12 s." "Go"
                query = component "k-ring reader" "Rings k = 1..3; res 9." "Go"
            }
            match = container "Matcher" "One leader per city; 2 s batch." "Go + etcd" "App" {
                batch  = component "Batcher" "2 s request window." "Go"
                cand   = component "Candidate finder" "k-ring shortlist of 20." "Go"
                rank   = component "ETA ranker" "Road matrix + cache." "Go"
                assign = component "Batch assigner" "Min-cost matching." "Go"
                claim  = component "Fenced claimer" "CAS with city epoch." "Go"
                offer  = component "Offer manager" "15 s offer, 30 s lease." "Go"
            }
            trips = container "Trip store" "Trips, offers, driver state." "PostgreSQL" "Database"
            log   = container "Location log" "1 s breadcrumb batches." "Kafka" "Queue"
            probe = container "Probe riders" "Synthetic driver + rider trips." "Go" "App"

            # challenge 1 only: runner-up R1, a Redis lock per driver taken by stateless API pods
            lock    = container "Lock store" "lock:driver, TTL 15 s." "Redis" "Database"

            # chapter 5 only: the single-database PostGIS alternate path
            mono    = container "Ride service" "Locations, requests, claims." "Go" "App"
            postgis = container "PostGIS store" "GiST index + SKIP LOCKED." "PostGIS" "Database"
        }

        # ── L1 context ── arrows in C4 "uses" direction
        rider -> rm "Requests ride; tracks car" "HTTPS"
        driver -> rm "Streams location; accepts" "gRPC"
        rm -> eta "Fetches ETA matrix" "gRPC"
        life -> rm "Consumes trip & location events" "Kafka"

        # ── L2 containers ──
        rider -> rm.api "POST /rides, stream" "HTTPS"
        driver -> rm.gw "4 s fix, offers" "gRPC"
        rm.gw -> rm.geo "Cell, seq" "gRPC"
        rm.gw -> rm.log "1 s batches" "Kafka"
        life -> rm.log "Consumes history" "Kafka"
        # V1 only (hidden once Matcher enters in V2):
        rm.api -> rm.geo "Nearest driver" "gRPC"
        rm.api -> rm.gw "Pushes offer" "gRPC"
        # V1 and V2+:
        rm.api -> rm.trips "Trip + claim" "SQL"
        # challenge 1, runner-up R1 only:
        rm.api -> rm.lock "SET NX PX" "Redis"
        # V2+ (Matcher owns matching and claims):
        rm.api -> rm.match "Enqueues ride" "gRPC"
        rm.match -> rm.geo "k-ring lookup" "gRPC"
        rm.match -> rm.trips "Fenced claim" "SQL"
        rm.match -> rm.gw "Offer, lease" "gRPC"
        # V3+ (Routing / ETA matrix):
        rm.match -> eta "ETA matrix" "gRPC"
        # V4 (Probe riders):
        rm.probe -> rm.api "Probe ride" "HTTPS"
        rm.probe -> rm.gw "Probe driver" "gRPC"

        # ── the alternate path (chapter 5): below ~20,000 drivers one PostGIS primary serves queries and claims.
        rider -> rm.mono "POST /rides" "HTTPS"
        driver -> rm.mono "Location every 15 s" "HTTPS"
        rm.mono -> rm.postgis "Radius + SKIP LOCKED" "SQL"

        # ── L3 matcher (comp-match) ──
        rm.api -> rm.match.batch "Enqueues request" "gRPC"
        rm.match.batch -> rm.match.cand "2 s tick batch"
        rm.match.cand -> rm.geo "k-ring lookup" "gRPC"
        rm.match.cand -> rm.match.rank "Top 20 each"
        rm.match.rank -> eta "ETA matrix" "gRPC"
        rm.match.rank -> rm.match.assign "Cost matrix"
        rm.match.assign -> rm.match.claim "Chosen pairs"
        rm.match.claim -> rm.trips "Fenced UPDATE" "SQL"
        rm.match.claim -> rm.match.offer "Claimed driver"
        rm.match.offer -> rm.gw "Offer, heartbeats" "gRPC"
        rm.match.offer -> rm.trips "Accept, expire" "SQL"

        # ── L3 location index (comp-geo) ──
        rm.gw -> rm.geo.ing "Location + seq" "gRPC"
        rm.geo.ing -> rm.geo.cell "Newer seq"
        rm.geo.ing -> rm.geo.dtab "Checks cur.seq"
        rm.geo.cell -> rm.geo.ctab "Res 8 + hot res 9"
        rm.geo.dtab -> rm.geo.ctab "Moves old → new"
        rm.geo.exp -> rm.geo.dtab "Scans seen_at"
        rm.geo.exp -> rm.geo.ctab "Evicts > 12 s"
        rm.match -> rm.geo.query "k-ring pickup" "gRPC"
        rm.geo.query -> rm.geo.ctab "19 cell lookups"
        rm.geo.query -> rm.geo.dtab "Reads lat, lng"
    }

    views {
        systemContext rm "c4-context" "Ride matching — system context" {
            include *
            autoLayout lr 260 140
        }

        # The master container view: every container that ever appears (11 elements). V1 … V4 are filters of it (views.json).
        container rm "containers" "Ride matching — containers" {
            include rider driver eta life rm.api rm.gw rm.geo rm.match rm.trips rm.log rm.probe
            autoLayout tb 80 30
        }

        # Chapter 5: one service and one PostGIS database with SKIP LOCKED.
        container rm "alt" "Ride matching — the PostGIS alternate" {
            include rider driver rm.mono rm.postgis
            autoLayout lr 200 80
        }

        # Challenge 1, runner-up R1: stateless API pods take a Redis lock per driver, then write the trip.
        container rm "ru-redis" "Runner-up R1 — a Redis lock per driver" {
            include rider driver rm.api rm.lock rm.geo rm.trips rm.gw
            autoLayout lr 200 80
        }

        # Challenge 1, runner-up R2: the same stateless API pods, claiming with a conditional UPDATE and no city leader.
        container rm "ru-cas" "Runner-up R2 — stateless pods + SQL compare-and-set" {
            include rider driver rm.api rm.geo rm.trips rm.gw
            autoLayout lr 200 80
        }

        component rm.match "comp-match" "Matcher — components" {
            include rm.api rm.geo eta rm.trips rm.gw rm.match.batch rm.match.cand rm.match.rank rm.match.assign rm.match.claim rm.match.offer
            autoLayout lr 160 120
        }

        component rm.geo "comp-geo" "Location index — components" {
            include rm.gw rm.match rm.geo.ing rm.geo.cell rm.geo.dtab rm.geo.ctab rm.geo.exp rm.geo.query
            autoLayout lr 160 120
        }
    }
}
