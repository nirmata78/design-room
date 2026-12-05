#!/usr/bin/env bash
# render_batch.sh — phase 2 of /reference-solution from a plain terminal, no AI (issue #13):
#   render_batch.sh SD-03 SD-25 SD-26 | --all-ready | --changed | --stale-render   [--keep-going] [--jobs N] [--keep-intermediates]
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/ref_solution.py" batch "$@"
