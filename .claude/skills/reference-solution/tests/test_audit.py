"""The fleet audit (issue #21): one fixture per tier, subsystem hashes, receipts, the upgrade queue, and the real fleet."""
import json, shutil, subprocess, sys, time

import pytest

from fleet_fixtures import SID, SKILL, audit, bs, ch4, edit_json, failing, fleet, fresh, make, put, run

REPO = SKILL.parents[2]


def test_up_to_date(tmp_path):
    r = run(fresh(tmp_path))
    assert (r["tier"], r["era"], r["failing_capabilities"]) == ("UP_TO_DATE", "derivation-first", [])
    assert r["youtube_status"] == "unpublished" and r["ready_to_upload"] and not r["receipt_missing"]


def test_without_a_receipt_outputs_and_times_decide(tmp_path):
    sol = make(tmp_path)
    r = run(sol)
    assert r["tier"] == "UP_TO_DATE" and r["receipt_missing"]
    later = time.time() + 60
    __import__("os").utime(sol / "video/src/ch4.py", (later, later))
    r = run(sol)
    assert r["tier"] == "RENDER_ONLY" and failing(r) == {"R03"}


def test_social_drift_is_not_a_video_render(tmp_path):
    sol = fresh(tmp_path)
    edit_json(sol / "social.json", lambda d: d.update(thesis="another"))
    r = run(sol)
    assert r["tier"] == "RENDER_ONLY" and r["stale_render_targets"] == ["social"] and "refresh-assets" in r["next_command"]


def test_narration_drift_is_a_video_render(tmp_path):
    sol = fresh(tmp_path)
    put(sol / "video/src/ch4.py", ch4().replace("line number 3 about", "line number three about"))
    r = run(sol)
    assert r["tier"] == "RENDER_ONLY" and {"R01", "R03"} == failing(r) and "video" in r["stale_render_targets"]
    assert "batch" in r["next_command"]


def test_patching_the_sheet_keeps_the_video_receipt(tmp_path):
    sol = fresh(tmp_path)
    before = bs.Hasher().all(sol, ("narration", "visual", "kit_video"))
    edit_json(sol / "sheet.json", lambda d: d["back"].pop("ops"))
    r = run(sol)
    assert r["tier"] == "PATCH_AUTHOR" and {"C11"} <= failing(r) and "R03" not in failing(r)
    assert bs.Hasher().all(sol, ("narration", "visual", "kit_video")) == before


def test_retired_document_field_is_a_patch(tmp_path):
    sol = fresh(tmp_path)
    edit_json(sol / "video/publish/meta.json", lambda d: d["linkedin"].update(document={"pdf": "x.pdf"}))
    r = run(sol)
    assert failing(r) == {"C13"} and r["tier"] == "PATCH_AUTHOR"


def test_stale_standalone_link(tmp_path):
    sol = fresh(tmp_path)
    p = tmp_path / "solutions/README.md"
    put(p, p.read_text() + f"| [{SID}]({SID}-demo.md) |\n")
    assert failing(run(sol)) == {"C14"}
    assert failing(run(sol, isolated=True)) == set()


@pytest.mark.parametrize("era", ["6ch-c4", "10ch-legacy", "mock-legacy"])
def test_older_eras_need_a_recut(tmp_path, era):
    sol = make(tmp_path)
    if era == "6ch-c4":
        put(sol / "video/src/gen.py", 'import dsl\ndsl.META.update(stem="demo-reference")\n')
        put(sol / "video/OUTLINE.md", "Scale line\nChallenges\n")
    elif era == "10ch-legacy":
        put(sol / "video/src/dsl.py", "")
    else:
        shutil.rmtree(sol / "video/src")
    r = run(sol)
    assert (r["era"], r["tier"]) == (era, "RECUT_AUTHOR") and r["next_command"] == f"/reference-solution upgrade {SID}"


def test_stray_mp4_and_stamp_refusal(tmp_path):
    sol = fresh(tmp_path)
    put(sol / "video/old-mock.mp4", "x")
    assert failing(run(sol)) == {"R03"}
    edit_json(sol / "sheet.json", lambda d: d.pop("ask"))
    r = fleet.stamp(sol, tmp_path)
    assert not r["stamped"] and "C11" in r["why"]


def test_upgrade_plan_patch_isolated(tmp_path):
    sol = fresh(tmp_path)
    edit_json(sol / "sheet.json", lambda d: d.pop("ask"))
    plan = fleet.upgrade_plan(tmp_path, tier="patch", isolated=True)
    [item] = plan["items"]
    assert item["tier"] == "PATCH_AUTHOR" and item["owned_paths"] == [f"solutions/{sol.name}/"]
    assert item["verify_command"].endswith(f"author {SID} --isolated")
    assert [f["id"] for f in item["failing_capabilities"]] == ["C11_SHEET_V2_RECALL_OPS"]
    assert audit.recipes()["C11_SHEET_V2_RECALL_OPS"] in item["agent_prompt"]
    assert "### C" not in item["agent_prompt"] and audit.recipes()["C02_DERIVATION_SPEC_OPT_IN"] not in item["agent_prompt"]
    assert fleet.upgrade_plan(tmp_path, tier="recut")["items"] == []


def status():
    return subprocess.run(["git", "--no-optional-locks", "-C", str(REPO), "status", "--porcelain", "--ignored", "--", "solutions"],
                          capture_output=True, text=True, check=True).stdout


def test_real_fleet_is_classified_quickly_and_read_only():
    before = status()
    t0 = time.time()
    p = subprocess.run([sys.executable, str(SKILL / "scripts/ref_solution.py"), "audit", "--all"], capture_output=True, text=True,
                       env={**__import__("os").environ, "PYTHONDONTWRITEBYTECODE": "1"})
    assert p.returncode == 0, p.stderr[-2000:]
    assert time.time() - t0 < 2.0
    r = json.loads(p.stdout)
    assert r["counts"]["total"] == len(list((REPO / "solutions").glob("SD-*/")))
    assert sum(r["counts"]["by_tier"].values()) == r["counts"]["total"]
    assert status() == before
    patch = fleet.upgrade_plan(tier="patch", isolated=True)
    assert all(i["tier"] == "PATCH_AUTHOR" and i["agent_prompt"] for i in patch["items"])


def test_fail_below():
    cmd = [sys.executable, str(SKILL / "scripts/ref_solution.py"), "audit", "SD-24", "--fail-below", "RENDER_ONLY"]
    assert subprocess.run(cmd, capture_output=True).returncode == 1


def test_batch_finish_records_the_receipt_and_drops_stray_mp4s(tmp_path, monkeypatch):
    sys.path.insert(0, str(SKILL / "scripts"))
    import batch
    import ref_solution as rs
    sol = fresh(tmp_path)
    inputs = bs.video_inputs(sol)
    put(sol / "video/old-mock.mp4", "x")
    put(sol / "video/old-mock.srt", "x")
    monkeypatch.setattr(rs, "st_publish", lambda s, a: {"status": "ok"})
    monkeypatch.setattr(batch, "qa", lambda mp4, n: ([], [], {}))
    monkeypatch.setattr(rs.fleet, "ffprobe", lambda p: {"format": {"duration": "125"}, "chapters": []})
    row = {}
    batch.finish(sol, type("A", (), {"keep_intermediates": True})(), row, inputs)
    assert row["removed_stray"] == ["old-mock.mp4", "old-mock.srt"] and bs.read(sol)["video"]["minutes"] == 2.1
    assert run(sol)["tier"] == "UP_TO_DATE"


# ── spec 3.1 (2026-12-21, SD-102 review) ──────────────────────────────────────────────────────────────────────────
def test_five_old_style_estimates_fail_deciding_numbers(tmp_path):
    sol = fresh(tmp_path)
    put(sol / "video/src/ch2.py", "".join(f'estimate("e{i}", kind={"budget" if i == 0 else None!r})\n' for i in range(5)))
    r = run(sol)
    assert "C15" in failing(r) and "C03" not in failing(r) and r["tier"] == "RECUT_AUTHOR"


def test_missing_formal_spec_is_a_patch(tmp_path):
    sol = fresh(tmp_path)
    put(sol / "video/src/ch3.py", 'dsl.frs(FR1="Read")\napi_build("k", "t", "GET /x", [])\n')
    r = run(sol)
    assert failing(r) >= {"C16"} and "C15" not in failing(r)


def test_lifecycle_promised_but_never_grown(tmp_path):
    sol = fresh(tmp_path)
    put(sol / "video/diagrams.py", 'import seqsvg, erdsvg\nerdsvg.Chen()\nerdsvg.ERD(stages=("3a",))\n'
        'm = States(10, 10)\nm.save(OUT / "state-object.svg")\n')
    put(sol / "video/src/ch3.py", 'dsl.frs(FR1="Read")\napi_build("k", "t", "GET /x", [])\nspec("k", "t", "x", [], "n")\n'
        'wire("a", "b", "k", "t", [])\ndia("k", "t", "state-object", ["N: This is not the final lifecycle."])\n')
    assert "C17" in failing(run(sol))


def test_five_challenges_need_a_mature_v1(tmp_path):
    sol = fresh(tmp_path)
    put(sol / "video/src/ch4.py", "".join(f'challenge({i}, 5, "c{i}", "q")\n' for i in range(1, 6)))
    r = run(sol)
    assert "C18" in failing(r) and r["tier"] == "RECUT_AUTHOR"


def test_a_log_without_topology(tmp_path):
    sol = fresh(tmp_path)
    edit_json(sol / "stack.json", lambda d: d.update(stack=[{"id": "log", "heading": "Change log", "pick": "Kafka, keyed by ws"}]))
    assert "C19" in failing(run(sol))
    edit_json(sol / "stack.json", lambda d: d["stack"][0].update(topology={"topics": [], "key_why": "k", "partitions_why": "p"}))
    put(sol / "video/src/ch4.py", ch4() + 'S(table(*ST.topology("log")))\n')
    assert "C19" not in failing(run(sol))
