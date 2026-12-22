"""unpublished → record-upload → current → stale_minor (keep the video) → stale_major (re-upload) (issue #21)."""
import json

from fleet_fixtures import SID, ch4, edit_json, fleet, fresh, put, run, PROBE

URL, URL2 = "https://youtu.be/abc123XYZ89", "https://www.youtube.com/watch?v=new456XYZ00"


def meta(sol):
    return json.loads((sol / "video/publish/meta.json").read_text())


def test_lifecycle(tmp_path):
    sol = fresh(tmp_path)
    assert run(sol)["youtube_status"] == "unpublished"

    r = fleet.record_upload(sol, URL, uploaded_at="2026-12-06")
    assert r["status"] == "ok", r
    assert meta(sol)["youtube_url"] == URL and meta(sol)["youtube"]["published"]["video_id"] == "abc123XYZ89"
    assert f"[YouTube]({URL})" in (tmp_path / "solutions/VIDEOS.md").read_text()
    assert "| 60 min |" in (tmp_path / "solutions/VIDEOS.md").read_text()
    a = run(sol)
    assert (a["youtube_status"], a["tier"]) == ("current", "UP_TO_DATE"), a

    edit_json(sol / "video/publish/meta.json", lambda d: d["youtube"].update(title="A new title"))
    assert run(sol)["youtube_status"] == "stale_minor"

    put(sol / "video/src/ch4.py", ch4().replace("line number 3 about", "line number three about"))    # one line of ~66
    a = run(sol)
    assert a["youtube_status"] == "stale_minor" and "do not re-upload" in a["youtube_action"]

    put(sol / "video/src/ch4.py", ch4().replace("about the API", "on the API"))                        # most lines
    a = run(sol)
    assert a["youtube_status"] == "stale_major" and "re-upload" not in a["youtube_detail"]
    assert "playlist slot" in a["youtube_action"]

    (sol / "video/demo-reference.mp4").write_text("a second render")
    from fleet_fixtures import bs
    bs.update(sol, video=bs.video_receipt(sol, bs.video_inputs(sol), PROBE(None), sol / "video/demo-reference.mp4", "2026-12-07"))
    r = fleet.record_upload(sol, URL2, uploaded_at="2026-12-07")
    assert r["status"] == "ok", r
    pub = r["published"]
    assert pub["content_rev"] == 2 and pub["previous"] == [dict(url=URL, uploaded_at="2026-12-06", spec_version=bs.versions()["spec_version"],
                                                               replaced_at="2026-12-07", disposition="unlisted_redirect")]
    assert run(sol)["youtube_status"] == "current"


def test_chapter_change_and_flag_are_major(tmp_path):
    sol = fresh(tmp_path)
    fleet.record_upload(sol, URL)
    put(sol / "video/src/ch2.py", (sol / "video/src/ch2.py").read_text().replace('"Estimates"', '"Numbers"'))
    assert run(sol)["youtube_status"] == "stale_major"
    sol2 = fresh(tmp_path / "two")
    fleet.record_upload(sol2, URL)
    edit_json(sol2 / "video/publish/meta.json", lambda d: d["youtube"]["published"].update(reupload_needed=True))
    assert run(sol2)["youtube_status"] == "stale_major"


def test_record_upload_refusals(tmp_path):
    sol = fresh(tmp_path)
    assert fleet.record_upload(sol, "https://example.com/x")["status"] == "publish_failed"
    (sol / "video/publish/build.json").unlink()
    assert "no video receipt" in fleet.record_upload(sol, URL)["remedy"]
