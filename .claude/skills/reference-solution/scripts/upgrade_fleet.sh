#!/usr/bin/env bash
# upgrade_fleet.sh — gap-driven AI upgrades of the solution fleet, from a terminal (issue #21).
#
#   upgrade_fleet.sh [--tier patch|recut] [--ids "SD-39 SD-08"] [--limit N] [--agent claude|gemini|codex] [--keep-going] [--dry-run]
#
# One fresh agent session per queued solution (ref_solution.py upgrade-plan --isolated), each followed by two hard checks:
# `author <ID> --isolated` and `audit <ID> --isolated --fail-below RENDER_ONLY`. Stops at the first failure unless
# --keep-going. Then sync-indexes and audit. Status per solution: solutions/.batch-logs/upgrade-<time>.json.
# It never renders, commits or pushes. AGENT_ARGS overrides the agent's default flags.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export UPGRADE_HERE="$HERE"
exec python3 - "$@" <<'PY'
import argparse, json, os, pathlib, shlex, shutil, subprocess, sys, time

here = pathlib.Path(os.environ["UPGRADE_HERE"])
repo = here.parents[3]
rs = [sys.executable, str(here / "ref_solution.py")]
AGENTS = {"claude": (["claude", "-p"], "--permission-mode acceptEdits --allowedTools 'Bash(python3 .claude/skills/reference-solution/scripts/ref_solution.py:*)'", True),
          "gemini": (["gemini"], "--approval-mode auto_edit", False),
          "codex": (["codex", "exec"], "--sandbox workspace-write", True)}

ap = argparse.ArgumentParser(prog="upgrade_fleet.sh")
ap.add_argument("--tier", choices=["patch", "recut"], default="patch")
ap.add_argument("--ids", default="", help="space-separated SD-NN ids (any tier that needs authoring)")
ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--agent", choices=list(AGENTS), default="claude")
ap.add_argument("--keep-going", action="store_true")
ap.add_argument("--dry-run", action="store_true", help="print the queue and the commands; start no agent, write nothing")
a = ap.parse_args()

cmd = rs + ["upgrade-plan", *a.ids.split(), "--tier", "all" if a.ids else a.tier, "--isolated"]
if a.limit:
    cmd += ["--limit", str(a.limit)]
p = subprocess.run(cmd, cwd=repo, capture_output=True, text=True)
if p.returncode:
    sys.exit(p.stdout + p.stderr)
items = json.loads(p.stdout)["items"]
base, default_args, flag_prompt = AGENTS[a.agent]
extra = shlex.split(os.environ.get("AGENT_ARGS", default_args))
print(f"{len(items)} queued · agent {a.agent}")
for it in items:
    print(f"  {it['id']:7} {it['tier']:13} {it['era']:17} {' '.join(f['id'].split('_')[0] for f in it['failing_capabilities'])}")
if a.dry_run:
    for it in items:
        print(f"\n# {it['id']}\n{shlex.join(base + extra)} <prompt: {len(it['agent_prompt'])} characters>\n"
              f"{it['verify_command']}\n{it['audit_command']}")
    sys.exit(0)
if not items:
    sys.exit(0)
if not shutil.which(base[0]):
    sys.exit(f"{base[0]} is not on PATH")

logs = repo / "solutions" / ".batch-logs"
logs.mkdir(parents=True, exist_ok=True)
stamp = time.strftime("%Y%m%d-%H%M%S")
report, results = logs / f"upgrade-{stamp}.json", []
for it in items:
    t0 = time.time()
    log = logs / f"upgrade-{stamp}-{it['id']}.log"
    print(f"[{it['id']}] agent running → {log.relative_to(repo)}", flush=True)
    prompt = it["agent_prompt"]
    argv = base + extra + ([prompt] if flag_prompt else ["-p", prompt])
    with open(log, "w", encoding="utf-8") as fh:
        rc = subprocess.run(argv, cwd=repo, stdout=fh, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL).returncode
        status = "agent_failed" if rc else "ok"
        for name, extra_args in (("author_failed", ["author", it["id"], "--isolated"]),
                                 ("still_behind", ["audit", it["id"], "--isolated", "--fail-below", "RENDER_ONLY"])):
            if status == "ok" and subprocess.run(rs + extra_args, cwd=repo, stdout=fh, stderr=subprocess.STDOUT).returncode:
                status = name
    results.append(dict(id=it["id"], status=status, seconds=round(time.time() - t0), log=str(log.relative_to(repo))))
    report.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"[{it['id']}] {status}", flush=True)
    if status != "ok" and not a.keep_going:
        print("stopped at the first failure (--keep-going continues)")
        break

subprocess.run(rs + ["sync-indexes", "--all"], cwd=repo)
subprocess.run(rs + ["audit", "--all", "--table"], cwd=repo)
print(f"report: {report.relative_to(repo)}")
sys.exit(0 if len(results) == len(items) and all(r["status"] == "ok" for r in results) else 1)
PY
