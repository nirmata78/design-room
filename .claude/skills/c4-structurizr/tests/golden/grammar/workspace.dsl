/* Parity fixture: every construct parse_dsl supports, in one workspace.
   workspace.json beside it is the Structurizr CLI's export; see tests/test_dsl_parser.py to refresh it. */
workspace "Grammar" "Every supported construct." {
    !identifiers hierarchical
    !impliedRelationships false

    # a comment
    // another comment
    model {
        user = person "User" "Says \"hello\"." "Vip"
        ops = person "Operator" {
            description "Runs it."
            tags "Internal" "OnCall"
        }
        ext = softwareSystem "Partner" "An outside system." "External"
        far = softwareSystem "Unconnected"
        idle = softwareSystem "Idle neighbour of a component"

        sys = softwareSystem "Shop" "Sells things." {
            db = container "Store" "Rows." "PostgreSQL" "Database,Primary"
            bus = container "Bus" "" "Kafka" "Queue" {
                -> ext "Forwards"
            }
            api = container "API" "Serves." "Go" "App" {
                h = component "Handler" "Handles." "Go"
                r = component "Repository" {
                    technology "Go"
                    description "Reads and writes."
                    -> sys.db "Reads" "SQL"
                    this -> sys.bus "Publishes" "Kafka" "Async,Alternate"
                }
            }
            job = container "Job" "Nightly." "Go" {
                step = component "Step" "One step."
            }
            lone = container "Lone" "No relationships."
        }

        user -> sys "Uses" "HTTPS"
        ops -> sys "Operates"
        sys -> ext "Calls" "HTTPS"
        ext -> idle "Syncs"
        user -> sys.api "Calls" "HTTPS"
        user -> sys.api "Also calls" "gRPC"
        sys.api -> sys.db "Writes" \
            "SQL"
        user -> sys.api.h "Requests" "HTTPS"
        sys.api.h -> sys.api.r "Uses"
        sys.api.h -> ext "Charges" "HTTPS" "Alternate"
        sys.api.h -> sys.job.step "Triggers"
        sys.api.h -> sys.job "Schedules"
        ops -> sys.job.step "Reruns"
        ext -> idle
    }

    views {
        systemContext sys "ctx" "Context" {
            include *
            autoLayout
        }
        container sys "cont-all" {
            include *
            autoLayout lr 200 80
        }
        container sys "cont-trim" "Trimmed" {
            include *
            exclude ops
            exclude "relationship.tag==Alternate"
            autoLayout tb 80 30
        }
        container sys "cont-order" {
            include user sys.api sys.bus
            exclude "relationship.tag==Alternate"
            include sys.db ext
        }
        component sys.api "comp-all" {
            include *
            autoLayout rl
        }
        component sys.api "comp-pick" {
            title "Picked"
            include user sys.db sys.job.step ext sys.api.h sys.api.r
            autoLayout bt
        }
        styles {
            element "Element" {
                width 400
            }
        }
    }
}
