"""`ref_solution.py up`: what it decides for each kind of gap, and the render queue behind it."""
import sys, types

import pytest

from fleet_fixtures import PROBE, SKILL, bs, ch4, edit_json, fleet, fresh, put

sys.path.insert(0, str(SKILL / "scripts"))
import ref_solution as rs  # noqa: E402
import up  # noqa: E402

ARGS = lambda **kw: types.SimpleNamespace(**{**dict(wait=False, retry=False, no_video=False, encoder="x264"), **kw})


@pytest.fixture(autouse=True)
def sandbox(tmp_path, monkeypatch):
    """No worker, no Chromium: a private queue, stages that only record that they ran."""
    ran, spawned = [], []
    monkeypatch.setenv("REF_RENDER_DIR", str(tmp_path / "render"))
    monkeypatch.setenv("REF_NO_NOTIFY", "1")
    monkeypatch.setattr(up, "spawn_worker", lambda: spawned.append(1))
    monkeypatch.setattr(up, "missing_tools", lambda: [])

    def stage(name):
        def run(sol, a):
            ran.append(name)
            h = bs.Hasher()
            key = {"diagrams": "c4", "markdown": "deck_md", "sheet": "sheet"}.get(name)
            if key:
                bs.update(sol, hashes={key: h.one(sol, key)})
            return {"status": "ok"}
        return run
    monkeypatch.setattr(rs, "STAGES", {n: stage(n) for n in rs.STAGES})
    return types.SimpleNamespace(ran=ran, spawned=spawned)


def render_ok(claimed):
    for j in claimed:
        sol = __import__("pathlib").Path(j["path"])
        mp4 = sol / "video/demo-reference.mp4"
        mp4.write_text("rendered")
        bs.update(sol, video=bs.video_receipt(sol, bs.video_inputs(sol), PROBE(None), mp4, "2026-12-06"))
    return {j["solution"]: {"status": "ok", "minutes": 60} for j in claimed}


def test_current_solution_is_left_alone(tmp_path, sandbox):
    sol = fresh(tmp_path)
    r = up.up(sol, ARGS(), tmp_path)
    assert (r["status"], r["tier"], r["youtube"]) == ("ok", "UP_TO_DATE", "unpublished")
    assert sandbox.ran == [] and sandbox.spawned == []


def test_authoring_gaps_come_back_with_recipes_and_nothing_renders(tmp_path, sandbox):
    sol = fresh(tmp_path)
    edit_json(sol / "sheet.json", lambda d: d.pop("ask"))
    edit_json(sol / "video/publish/meta.json", lambda d: d["linkedin"].update(document={"pdf": "x.pdf"}))
    r = up.up(sol, ARGS(), tmp_path)
    assert r["status"] == "needs_authoring" and [g["id"] for g in r["gaps"]] == ["C11_SHEET_V2_RECALL_OPS"]
    assert r["gaps"][0]["recipe"] and r["fixed"] and sandbox.spawned == []


def test_stale_video_is_queued_rendered_and_recorded(tmp_path, sandbox):
    sol = fresh(tmp_path)
    put(sol / "video/src/ch4.py", ch4().replace("line number 3 about", "line number three about"))
    r = up.up(sol, ARGS(), tmp_path)
    assert r["status"] == "rendering" and sandbox.spawned and set(rs.AUTHOR) <= set(sandbox.ran)
    up.up(sol, ARGS(), tmp_path)                                         # asking twice queues once
    assert [j["id"] for j in up.jobs("queue")] == ["SD-900"]
    up.worker(render_ok)
    assert up.jobs("queue") == up.jobs("running") == [] and up.jobs("done")[0]["status"] == "ok"
    assert "| 60 min |" in (tmp_path / "solutions/VIDEOS.md").read_text()
    after = up.up(sol, ARGS(wait=True), tmp_path)
    assert after["tier"] == "UP_TO_DATE" and after["render"]["minutes"] == 60


def test_failed_version_is_not_retried_by_itself(tmp_path, sandbox):
    sol = fresh(tmp_path)
    put(sol / "video/src/ch4.py", ch4(61))
    up.up(sol, ARGS(), tmp_path)
    up.worker(lambda claimed: {j["solution"]: {"status": "qa_failed", "remedy": "r"} for j in claimed})
    assert up.up(sol, ARGS(), tmp_path)["status"] == "render_failed" and up.jobs("queue") == []
    assert up.up(sol, ARGS(retry=True), tmp_path)["status"] == "rendering"
    up.worker(lambda claimed: 1 / 0)                                     # a crash still ends in done/
    assert up.jobs("done")[0]["status"] == "render_failed" and up.jobs("running") == []


def test_one_worker_and_a_busy_solution_is_not_touched(tmp_path, sandbox):
    sol = fresh(tmp_path)
    put(sol / "video/src/ch4.py", ch4(61))
    up.up(sol, ARGS(), tmp_path)
    with up.render_lock() as mine:
        assert mine and up.worker_alive()
        up.worker(lambda c: pytest.fail("a second worker must not render"))
        up.job("queue", sol.name).replace(up.job("running", sol.name))
        sandbox.ran.clear()
        r = up.up(sol, ARGS(), tmp_path)
        assert r["status"] == "rendering" and sandbox.ran == []
    up.worker(render_ok)                                                 # the dead worker's job is recovered
    assert up.jobs("done")[0]["status"] == "ok"


def test_no_video(tmp_path, sandbox):
    sol = fresh(tmp_path)
    put(sol / "video/src/ch4.py", ch4(61))
    r = up.up(sol, ARGS(no_video=True), tmp_path)
    assert r["status"] == "ok" and "not rendered" in r["video"] and sandbox.spawned == []


def test_only_a_real_retired_field_is_removed(tmp_path):
    sol = fresh(tmp_path)
    p = sol / "video/publish/meta.json"
    edit_json(p, lambda d: d["linkedin"].update(document=None))
    before = p.read_text()
    assert not up.drop_retired_document(sol) and p.read_text() == before
