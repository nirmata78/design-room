"""Synthetic solutions for the audit and YouTube tests: the smallest folder that has every capability, and ways to break it."""
import json, os, pathlib, sys, time

SKILL = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "kit"))
import audit, build_state as bs, fleet  # noqa: E402,E401

SID, NAME, STEM = "SD-900", "SD-900-demo", "demo-reference"
PROBE = lambda mp4: {"format": {"duration": "3600.0"}, "chapters": [{"start_time": "0", "tags": {"title": "1 Prompt"}}]}


def put(p: pathlib.Path, body):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(body if isinstance(body, str) else json.dumps(body, indent=2), encoding="utf-8")


def gen_py(extra=""):
    return ('import dsl\ndsl.META.update(title="demo", stem="%s", spec_version="3.1", say="API=A-P-I"%s)\n' % (STEM, extra))


def ch4(lines=60):
    spoken = ",\n".join(f' "C: Spoken line number {i} about the API design."' for i in range(lines))
    return ('challenge(1, 3, "Hot key", "Where?", crux=True)\nrunner_up(1, R1, {})\nstage("t", "t", "comp-x", ["C: Look."])\n'
            'challenge(2, 3, "Deploy", "How?")\nchallenge(3, 3, "How would you know?", "Know?")\n'
            f'plain_say = [\n{spoken}]\n')


def make(root: pathlib.Path) -> pathlib.Path:
    sol = root / "solutions" / NAME
    v = sol / "video"
    put(sol / "workspace.dsl", 'workspace {\n  model {\n    user = person "User"\n    app = softwareSystem "App" {\n'
        '      api = container "API" {\n        x = component "X"\n      }\n      db = container "DB"\n    }\n'
        '    user -> api "calls" "HTTPS"\n    api -> db "reads" "SQL"\n  }\n  views {\n    component api "comp-x" {\n    }\n  }\n}\n'
        '    component api "comp-x"\n')
    put(sol / "views.json", {"views": {"ru": {"from": "containers", "runner_up": ["db"]}, "comp-x": {},
                                       "recap-x": {"from": "comp-x", "badges": {"x": "m"}}, "recap": {}}})
    put(sol / "stack.json", {"challenges": {"1": {"rejected": ["a", "b"], "runner_ups": [
        {"id": "R1", "view": "ru", "how_seq": "h", "breaks_seq": "b", "number_ref": "E1"}]}}})
    put(v / "OUTLINE.md", "Format: derivation-first\n## Causal chain\n## 3.1 Journeys\n## 3.2 Entities\n## 3.3 Physical\n## Runner-ups\n")
    put(v / "src/gen.py", gen_py())
    put(v / "src/ch1.py", 'plain("Before you watch", "x")\n')
    put(v / "src/ch2.py", 'derive("k", "t", [], [], [], ref="E1")\nestimate("e1", ref="E1", deciding=True)\n'
        'brief("k", "t", [dict(number="1", kind="budget")], [])\nchapter(2, "Estimates", 1, "s", ["C: Numbers."])\n')
    put(v / "src/ch3.py", 'dsl.frs(FR1="Read")\napi_build("k", "t", "GET /x", [])\nspec("k", "t", "openapi: 3.1.0", [], "OpenAPI 3.1")\n'
        'wire("GET /x", "200", "k", "t", [])\n')
    put(v / "src/ch4.py", ch4())
    put(v / "diagrams.py", 'import seqsvg, erdsvg\nerdsvg.Chen()\nerdsvg.ERD(stages=("3a",))\n')
    for name in ("recap", "recap-x", "erd"):
        put(v / "svg" / f"{name}.svg", "<svg/>")
    put(sol / f"{SID}_Demo_Reference_Design.md", "# demo\n")
    two, three, four = [["a", "b"]] * 3, [["a", "b", "c"]] * 4, [["a", "b", "c", "V2"]] * 4
    put(sol / "sheet.json", {"id": SID, "title": "Demo", "thesis": "t", "view": "recap", "v1": "v", "scale": two, "fr": two,
                             "nfr": two, "estimates": three, "api": three[:2], "challenges": four, "ask": ["a", "b", "c"],
                             "traps": ["a", "b"], "crux": {"estimates": [1], "challenges": [1]},
                             "back": {"component": "recap-x", "component_title": "X", "erd": "erd", "contracts": [["a", "b"]] * 2,
                                      "ops": {"sli": "s", "cost": "c", "rollout": "r", "org": "o"}}})
    legs = {"legs": ["user->api", "db->api"]}
    schema = json.loads((SKILL / "schemas/social-card.schema.json").read_text(encoding="utf-8"))
    social = {k: "x" for k in schema.get("required", [])}
    social.update(thesis="t", guardrail="g", kpis=[["1", "a"]] * 4, api=[["GET", "/x", "y"]] * 2, math=[["1", "a", "b"]] * 3,
                  data=[["a", "b"]] * 2, tradeoffs=[["a", "b"]] * 2, paths={"write": legs, "read": legs},
                  crux={"elements": ["db"], "edges": ["api->db"]})
    put(sol / "social.json", social)
    for f in ("recap-sheet.png", "recap-sheet-back.png", "social-card.gif"):
        put(v / "publish" / f, "x")
    put(v / "publish/meta.json", {"mp4": f"{STEM}.mp4", "thumbnail": {"kicker": "k", "title": "t", "sub": "s"},
                                  "youtube": {"title": "T", "tags": ["a"], "description_top": ["d"], "description_bottom": ["e"],
                                              "playlist": "p"},
                                  "linkedin": {"post": ["hook"], "first_comment": "c"}})
    link = f"{NAME}/{SID}_Demo_Reference_Design.md"
    put(root / "Question-Bank.md", f"| {SID} | demo [solution](solutions/{link}) |\n")
    put(root / "solutions/README.md", f"| [{SID}]({link}) |\n")
    put(root / "solutions/VIDEOS.md", "| Problem | Bar | Length | Watch | Reference solution |\n|---|---|---|---|---|\n"
        f"| {SID} · Demo | Staff | pending render | *not published yet* | [reference design]({link}) |\n")
    past = time.time() - 3600
    for p in bs.source_files(sol):
        os.utime(p, (past, past))
    put(v / f"{STEM}.mp4", "not really a video")
    return sol


def fresh(root: pathlib.Path) -> pathlib.Path:
    sol = make(root)
    r = fleet.stamp(sol, root, probe=PROBE)
    assert r["stamped"] and r["video"], r
    return sol


def run(sol: pathlib.Path, **kw) -> dict:
    return audit.audit_solution(sol, sol.parents[1], **kw)


def failing(r: dict) -> set:
    return {f["id"].split("_")[0] for f in r["failing_capabilities"]}


def edit_json(p: pathlib.Path, fn):
    d = json.loads(p.read_text(encoding="utf-8"))
    fn(d)
    put(p, d)
