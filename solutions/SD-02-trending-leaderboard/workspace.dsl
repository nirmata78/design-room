workspace "SD-02 · Trending now / Top-K leaderboard" "Precompute sliding-window top-K on the write path; serve immutable regional blobs on the read path." {

    !identifiers hierarchical
    !impliedRelationships false

    model {
        player = softwareSystem "Player apps" "TVs, phones, web players." "External"
        viewer = person "Viewer" "Opens home screen; sees Top 10."
        cat    = softwareSystem "Catalog service" "Title metadata, takedowns." "External"
        ops    = softwareSystem "Alerting & on-call" "Pages on staleness or drift." "External"

        tr = softwareSystem "Trending leaderboard" "Near-real-time national and regional Top-10 shows." {
            col   = container "Collector" "Validate, Geo-IP, append." "Go" "App"
            log   = container "View event log" "32 partitions, by event ID." "Kafka" "Queue"
            win   = container "Window counter" "10-s ring, CMS, top-K." "Flink" "App" {
                src   = component "Kafka source" "Reads 32 partitions." "Flink"
                dedup = component "Time & dedup" "Clamps time; 2-m ID filter." "Flink"
                comb  = component "Local combiner" "1-s sums: region + NATIONAL." "Flink"
                ring  = component "Sub-window ring" "60 x 10-s buckets, sum." "Flink"
                cms   = component "Count-Min Sketch" "4 x 32,768 cells per 10 s." "Flink"
                heap  = component "Top-K ranker" "Top-1,000 heap -> Top 25." "Flink"
                sink  = component "Snapshot writer" "Writes Redis & ClickHouse." "Flink"
                ckpt  = component "Checkpoints" "State + offsets, 15 s." "GCS" "Bucket"
            }
            hist  = container "Baseline store" "30-day minute history." "ClickHouse" "Database"
            cache = container "Leaderboard cache" "Immutable Top-25 blobs." "Redis" "Database"
            api   = container "Leaderboard API" "In-RAM blobs, takedown filter." "Go" "App" {
                edge = component "HTTP handler" "Serves Top 10; cache headers." "Go"
                filt = component "Takedown filter" "Drops unplayable from Top 25." "Go"
                mem  = component "In-RAM snapshot" "201 regional blobs (400 KB)." "Go"
                poll = component "Single-flight poller" "Refreshes 201 blobs, 1 s." "Go"
                sli  = component "Freshness meter" "Tracks as_of age & canary." "Go"
            }
            cdn   = container "Edge CDN" "2-s cache, SWR shield." "CDN" "App"
            probe = container "Freshness prober" "Canary, as_of & rank audit." "Go" "App"
        }

        # ── L1 system context ──
        player -> tr "Sends view-start beacons" "HTTPS"
        viewer -> tr "Reads Top-10 leaderboard" "HTTPS"
        tr -> cat "Watches metadata & takedowns" "Event stream"
        tr -> ops "Pushes freshness & canary SLIs" "Webhook"

        # ── L2 containers ──
        player -> tr.col "POST /v1/views" "HTTPS"
        tr.col -> tr.log "Appends, acks=all" "Kafka"
        tr.win -> tr.log "Consumes stream" "Kafka"
        tr.win -> cat "Title metadata" "gRPC"
        tr.win -> tr.hist "1-m counts & baseline" "SQL"
        tr.win -> tr.cache "SET Top-25 blob" "Redis"
        tr.api -> tr.cache "Polls 201 blobs, 1 s" "Redis"
        tr.api -> cat "Takedown stream" "gRPC"
        viewer -> tr.api "GET /v1/trending" "HTTPS"
        viewer -> tr.cdn "GET /v1/trending" "HTTPS"
        tr.cdn -> tr.api "Fills on miss, 2 s" "HTTPS"
        tr.probe -> tr.cdn "Audits edge as_of" "HTTPS"
        tr.probe -> tr.api "Checks canary & SLIs" "HTTPS"
        tr.probe -> tr.hist "Shadow rank recount" "SQL"

        # ── Chapter 5 alternate path: one Redis instance with 10-s ZSET buckets and ZUNIONSTORE ──
        tr.col -> tr.cache "Lua ZINCRBY 10-s bucket" "Redis" "Alternate"

        # ── L3 window aggregator components ──
        tr.win.src -> tr.log "Reads partitions" "Kafka"
        tr.win.src -> tr.win.dedup "Raw beacons" "Memory"
        tr.win.dedup -> tr.win.ckpt "Snapshots 2-m IDs" "GCS"
        tr.win.dedup -> tr.win.comb "Unique views" "Memory"
        tr.win.comb -> tr.win.ring "1-s deltas by title" "Shuffle"
        tr.win.ring -> tr.win.cms "50M-key sketch" "Memory"
        tr.win.ring -> tr.win.heap "Exact ring sums" "Memory"
        tr.win.cms -> tr.win.heap "Sketch estimates" "Memory"
        tr.win.heap -> tr.win.sink "Top-25 per region" "Memory"
        tr.win.sink -> tr.cache "SET Top-25 blob" "Redis"
        tr.win.sink -> tr.hist "1-m top-1,000" "SQL"
        tr.win.heap -> tr.hist "7-d baseline" "SQL"

        # ── L3 leaderboard API components ──
        tr.cdn -> tr.api.edge "GET /v1/trending" "HTTPS"
        tr.probe -> tr.api.sli "Audits as_of & canary" "HTTPS"
        tr.api.edge -> tr.api.filt "Requests Top 10" "Memory"
        tr.api.edge -> tr.api.sli "Records serve age" "Memory"
        tr.api.filt -> cat "Takedown list" "gRPC"
        tr.api.filt -> tr.api.mem "Reads Top-25 blob" "Memory"
        tr.api.sli -> tr.api.mem "Checks _canary_count" "Memory"
        tr.api.poll -> tr.api.mem "Swaps pointer, 1 s" "Memory"
        tr.api.poll -> tr.cache "MGET 201 blobs" "Redis"
    }

    views {
        systemContext tr "c4-context" "Trending leaderboard — system context" {
            include *
            autoLayout lr 260 140
        }

        container tr "containers" "Trending leaderboard — containers" {
            include player viewer cat tr.col tr.log tr.win tr.hist tr.cache tr.api tr.cdn tr.probe
            exclude "relationship.tag==Alternate"
            autoLayout tb 80 30
        }

        container tr "alt" "Trending leaderboard — single-Redis alternate" {
            include player viewer tr.col tr.cache tr.api
            autoLayout lr 200 80
        }

        component tr.win "comp-win" "Window aggregator — components" {
            include tr.log tr.hist tr.cache tr.win.src tr.win.dedup tr.win.comb tr.win.ring tr.win.cms tr.win.heap tr.win.sink tr.win.ckpt
            autoLayout lr 160 120
        }

        component tr.api "comp-api" "Leaderboard API — components" {
            include tr.cdn cat tr.probe tr.cache tr.api.edge tr.api.filt tr.api.mem tr.api.poll tr.api.sli
            autoLayout lr 160 120
        }
    }
}
