workspace "SD-101 · Universal reporting" "Permission-aware dashboards over a work graph: one chart spec, one engine, the viewer's scope in every query and cache key." {

    # One workspace for every C4 picture of SD-101 (video and Markdown). Drawn by c4-diagrams (c4-diagrams@dev-standards;
    # placement is the "grid" of each view in views.json):
    #   render_c4.py --dsl workspace.dsl --spec views.json --out video/svg
    # V1 … V4, flows, challenge break/fix views and the recap are derived in views.json from the one master container view,
    # so every box keeps its pixel position from V1 to the recap.

    !identifiers hierarchical
    !impliedRelationships false

    model {
        user = person "Viewer" "Web, desktop, mobile."
        surf = softwareSystem "Product surfaces" "Portfolios, goals, pages." "External"
        oltp = softwareSystem "Work graph" "Tasks, projects: sharded MySQL." "External"
        acl  = softwareSystem "Permission service" "Who can see what." "External"

        rep = softwareSystem "Universal reporting" "Charts and dashboards over the work graph." {
            api = container "Query service" "Compiles a spec per viewer." "Go" "App" {
                valid   = component "Spec validator" "Checks against the catalog." "Go"
                compile = component "Compiler" "Spec + scope to SQL." "Go"
                scope   = component "Scope resolver" "Viewer to a predicate." "Go"
                guard   = component "Cost guard" "Estimate, per-org caps." "Go"
                keyer   = component "Result keyer" "Org, spec, scope, epoch." "Go"
                exec    = component "Executor" "Single-flight, pools." "Go"
                verify  = component "Leak verifier" "Canaries, shadow checks." "Go"
            }
            log    = container "Change log" "Row changes, epochs." "Kafka" "Queue"
            ingest = container "Ingester" "Flattens, versions rows." "Flink" "App" {
                src   = component "CDC reader" "Per-shard order." "Flink"
                flat  = component "Flattener" "Task, homes, fields." "Flink"
                ver   = component "Versioner" "Binlog position wins." "Flink"
                hist  = component "Interval writer" "Closes, opens intervals." "Flink"
                sink  = component "Store writer" "Batches per org." "Flink"
                epoch = component "Epoch publisher" "Committed positions." "Flink"
            }
            olap   = container "Analytics store" "Columnar, by org." "ClickHouse" "Database"
            cache  = container "Result cache" "Keyed by scope." "Redis" "Database"
            live   = container "Live hub" "Chart-dirty signals." "WebSocket" "App"
            agent  = container "Chart assistant" "English to a spec." "Hosted LLM" "App"
        }

        # ── L1 context ── arrows in C4 "uses" direction
        user -> rep "Builds, views charts" "HTTPS"
        surf -> rep "Embeds widgets" "HTTPS"
        rep -> acl "Resolves scope" "gRPC"
        oltp -> rep "Row changes" "CDC events"

        # ── L2 containers ──
        user -> rep.api "Chart queries" "HTTPS"
        surf -> rep.api "Widget queries" "HTTPS"
        rep.api -> acl "Viewer scope" "gRPC"
        rep.api -> rep.olap "Scoped SQL" "SQL"
        rep.api -> rep.cache "Results by scope" "RESP"
        oltp -> rep.log "Row changes" "Debezium"
        rep.ingest -> rep.log "Consumes changes" "Kafka"
        rep.ingest -> rep.olap "Inserts rows" "SQL"
        rep.live -> rep.log "Consumes epochs" "Kafka"
        user -> rep.live "Chart dirty" "WebSocket"
        user -> rep.agent "Asks" "HTTPS"
        rep.agent -> rep.api "Chart spec" "HTTPS"

        # ── the alternate path (chapter 5): small organisations, one read replica. Tagged so the master view leaves it out.
        rep.api -> oltp "Scoped SQL, replica" "SQL" "Alternate"

        # ── L3 query service ──
        user -> rep.api.valid "Spec, min epoch" "HTTPS"
        rep.api.valid -> rep.api.compile "Valid spec"
        rep.api.compile -> rep.api.scope "Viewer scope"
        rep.api.scope -> acl "Teams, members" "gRPC"
        rep.api.compile -> rep.api.guard "SQL, estimate"
        rep.api.guard -> rep.api.keyer "Admitted"
        rep.api.keyer -> rep.api.exec "On a miss"
        rep.api.exec -> rep.olap "Scoped SQL" "SQL"
        rep.api.verify -> rep.api.compile "Canary specs"

        # ── L3 ingester ──
        rep.ingest.src -> rep.log "Reads changes" "Kafka"
        rep.ingest.src -> rep.ingest.flat "Row images"
        rep.ingest.flat -> rep.ingest.ver "Task rows"
        rep.ingest.ver -> rep.ingest.hist "Before, after"
        rep.ingest.ver -> rep.ingest.sink "Versioned rows"
        rep.ingest.hist -> rep.ingest.sink "Intervals"
        rep.ingest.sink -> rep.olap "Batched inserts" "SQL"
        rep.ingest.sink -> rep.ingest.epoch "Committed"
        rep.ingest.epoch -> rep.log "Epochs" "Kafka"
    }

    views {
        systemContext rep "c4-context" "Universal reporting — system context" {
            include *
            autoLayout lr 260 140
        }

        container rep "containers" "Universal reporting — containers" {
            include user surf oltp acl rep.api rep.log rep.ingest rep.olap rep.cache rep.live rep.agent
            exclude "relationship.tag==Alternate"
            autoLayout tb 80 30
        }

        container rep "alt" "Universal reporting — the one-replica alternate" {
            include user rep.api oltp acl
            autoLayout lr 200 80
        }

        component rep.api "comp-query" "Query service — components" {
            include user acl rep.olap rep.api.valid rep.api.compile rep.api.scope rep.api.guard rep.api.keyer rep.api.exec rep.api.verify
            autoLayout lr 160 120
        }

        component rep.ingest "comp-ingest" "Ingester — components" {
            include rep.log rep.olap rep.ingest.src rep.ingest.flat rep.ingest.ver rep.ingest.hist rep.ingest.sink rep.ingest.epoch
            autoLayout lr 160 120
        }
    }
}
