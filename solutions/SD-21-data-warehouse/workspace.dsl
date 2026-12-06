workspace "SD-21 · Data warehouse / batch analytics platform" "Land immutable raw, build reproducible layers, publish atomic audited snapshots by 8 a.m., and price every query." {

    # One workspace for every C4 picture of SD-21 (video and Markdown). Drawn by c4-diagrams:
    #   render_c4.py --dsl workspace.dsl --spec views.json --out video/svg
    # V1 … V3, flows, challenge break/fix views and the recap are all derived in views.json from the one master container
    # view, so every box keeps its pixel position from V1 to the recap.

    !identifiers hierarchical
    !impliedRelationships false

    model {
        analyst = person "Analyst" "500; SQL and notebooks."
        src     = softwareSystem "Source services" "100: 70 DBs, 30 event streams." "External"
        bi      = softwareSystem "BI dashboards" "Finance and exec views." "External"

        dw = softwareSystem "Analytics platform" "Lands, builds, publishes, serves." {
            ingest = container "Ingest" "CDC + events, hourly landing." "Debezium + Kafka" "Queue" {
                reader   = component "CDC reader" "Tails binlog / WAL." "Debezium"
                consumer = component "Event consumer" "Reads 30 event topics." "Kafka"
                log      = component "Change topics" "One per table, 7 days." "Kafka"
                check    = component "Contract check" "Validates; quarantines." "Go"
                registry = component "Contract registry" "Schemas, owners." "Registry"
                lander   = component "Raw lander" "Hourly Parquet + commit." "Connect"
            }
            lake    = container "Lake storage" "Parquet, every layer." "S3" "Bucket"
            orch    = container "Orchestrator" "Dataset DAG, retries, backfill." "Airflow" "App" {
                specs   = component "Dataset specs" "Inputs, tier, checks." "YAML in git"
                planner = component "DAG planner" "Specs → one run graph." "Python"
                sched   = component "Scheduler" "Data-aware triggers." "Airflow"
                pools   = component "Priority pools" "Tier 1 first, backfill last." "Pools"
                bplan   = component "Backfill planner" "Lineage × dates, pinned." "Python"
                runs    = component "Run store" "Runs, pinned inputs." "PostgreSQL"
            }
            spark   = container "Batch compute" "Builds one day per job." "Spark on K8s" "App"
            query   = container "Query engine" "Analyst SQL, own pools." "Trino" "App" {
                coord   = component "Coordinator" "Parses, prunes, plans." "Trino"
                guard   = component "Scan guard" "Rejects plans over cap." "Plugin"
                meter   = component "Cost meter" "Bytes × price per team." "Python"
                groups  = component "Resource groups" "Per-team concurrency." "Trino"
                workers = component "Workers" "Scan row groups." "Trino"
            }
            catalog = container "Table catalog" "Snapshots, branches." "Iceberg" "Database"
            gate    = container "Quality gate" "Audits a branch; blocks." "Python + SQL" "App"
            sla     = container "SLA monitor" "Completeness, ETA, labels." "Python" "App"

            # chapter 5 only: the single-database alternate path
            cron = container "dbt scheduler" "Nightly extract + models." "dbt + cron" "App"
            mono = container "Columnar DB" "Raw, models, queries." "ClickHouse" "Database"
        }

        # ── L1 context ── arrows in C4 "uses" direction
        dw -> src "Captures changes" "CDC, Kafka"
        analyst -> dw "Runs SQL" "JDBC"
        bi -> dw "Reads published marts" "JDBC"

        # ── L2 containers ── V1
        dw.ingest -> src "Tails logs, topics" "CDC"
        dw.ingest -> dw.lake "Lands hourly files" "Parquet"
        dw.orch -> dw.spark "Submits day jobs" "K8s API"
        dw.spark -> dw.lake "Reads, writes files" "S3"
        dw.query -> dw.lake "Scans Parquet" "S3"
        analyst -> dw.query "Runs SQL" "JDBC"
        bi -> dw.query "Reads marts" "JDBC"
        # V2 (challenge 1: snapshots, branches and the gate)
        dw.spark -> dw.catalog "Commits snapshot" "Iceberg"
        dw.query -> dw.catalog "Resolves main" "Iceberg"
        dw.orch -> dw.gate "Runs audit" "HTTPS"
        dw.gate -> dw.spark "Runs check SQL" "Spark SQL"
        dw.gate -> dw.catalog "Fast-forwards main" "Iceberg"
        # V3 (challenge 5: the SLA monitor)
        dw.sla -> dw.orch "Reads runs, watermarks" "REST"

        # ── the alternate path (chapter 5): below ~0.5 TB a day, one columnar database and dbt
        dw.cron -> src "Nightly extract" "SQL"
        dw.cron -> dw.mono "Loads, runs models" "SQL"
        analyst -> dw.mono "Runs SQL" "HTTPS"

        # ── L3 ingest (comp-ingest) ──
        dw.ingest.reader -> src "Tails binlog / WAL" "CDC"
        dw.ingest.consumer -> src "Reads event topics" "Kafka"
        dw.ingest.reader -> dw.ingest.log "Appends row changes" "Kafka"
        dw.ingest.consumer -> dw.ingest.log "Appends events" "Kafka"
        dw.ingest.check -> dw.ingest.log "Reads each record" "Kafka"
        dw.ingest.check -> dw.ingest.registry "Looks up contract" "HTTPS"
        dw.ingest.check -> dw.ingest.lander "Forwards valid" "Kafka"
        dw.ingest.lander -> dw.lake "Writes hourly files" "S3"
        dw.ingest.lander -> dw.catalog "Commits raw" "Iceberg"

        # ── L3 orchestrator (comp-orch) ──
        dw.orch.planner -> dw.orch.specs "Reads specs" "Git"
        dw.orch.sched -> dw.orch.planner "Gets ready tasks"
        dw.orch.sched -> dw.catalog "Watches commits" "Iceberg"
        dw.orch.sched -> dw.orch.pools "Queues task"
        dw.orch.pools -> dw.spark "Submits job" "K8s API"
        dw.orch.sched -> dw.gate "Runs audit" "HTTPS"
        dw.orch.pools -> dw.orch.runs "Records attempts" "SQL"
        dw.orch.bplan -> dw.orch.planner "Gets subgraph"
        dw.orch.bplan -> dw.orch.pools "Queues at low priority"
        dw.orch.bplan -> dw.orch.runs "Reads pinned inputs" "SQL"

        # ── L3 query engine (comp-query) ──
        analyst -> dw.query.coord "Submits SQL" "JDBC"
        dw.query.coord -> dw.catalog "Resolves snapshot" "Iceberg"
        dw.query.coord -> dw.query.guard "Checks plan bytes"
        dw.query.guard -> dw.query.meter "Reads team spend"
        dw.query.coord -> dw.query.meter "Emits finished query"
        dw.query.coord -> dw.query.groups "Admits by team"
        dw.query.groups -> dw.query.workers "Schedules splits"
        dw.query.workers -> dw.lake "Reads row groups" "S3"
    }

    views {
        systemContext dw "c4-context" "Analytics platform — system context" {
            include *
            autoLayout lr 260 140
        }

        # The master container view: every container that ever appears (11 elements). V1 … V3 are filters of it (views.json).
        container dw "containers" "Analytics platform — containers" {
            include analyst src bi dw.ingest dw.lake dw.orch dw.spark dw.query dw.catalog dw.gate dw.sla
            autoLayout tb 80 30
        }

        # Chapter 5: one columnar database and dbt on a nightly schedule.
        container dw "alt" "Analytics platform — the single-database alternate" {
            include analyst src dw.cron dw.mono
            autoLayout lr 200 80
        }

        component dw.ingest "comp-ingest" "Ingest — components" {
            include src dw.lake dw.catalog dw.ingest.reader dw.ingest.consumer dw.ingest.log dw.ingest.check dw.ingest.registry dw.ingest.lander
            autoLayout lr 160 120
        }

        component dw.orch "comp-orch" "Orchestrator — components" {
            include dw.spark dw.catalog dw.gate dw.orch.specs dw.orch.planner dw.orch.sched dw.orch.pools dw.orch.bplan dw.orch.runs
            autoLayout lr 160 120
        }

        component dw.query "comp-query" "Query engine — components" {
            include analyst dw.lake dw.catalog dw.query.coord dw.query.guard dw.query.meter dw.query.groups dw.query.workers
            autoLayout lr 160 120
        }
    }
}
