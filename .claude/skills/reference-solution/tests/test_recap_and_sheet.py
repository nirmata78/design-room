"""Regression tests for the 2026-11-29 review of SD-25: the ERD readability gate, the recap that must show every component
view the design opened, and the one-page recap sheet.

    pdf-kit/.venv/bin/python -m pytest .claude/skills/reference-solution/tests
"""
import json, pathlib, shutil, sys

import pytest

SKILL = pathlib.Path(__file__).resolve().parents[1]
KIT = SKILL / "kit"
sys.path.insert(0, str(KIT))
import dsl, erdsvg, paths, sheet  # noqa: E402

SD25 = paths.REPO / "solutions" / "SD-25-rate-limiter"


# ── ERD gate ────────────────────────────────────────────────────────────────────────────────────────────────────────
def two_tables(y2):
    d = erdsvg.ERD(1200, 700, size=24, check=True)
    d.entity("a", 30, 30, 450, "a", [("id", "int", "PK"), ("b_id", "int", "FK")], caption="a caption")
    d.entity("b", 600, y2, 450, "b", [("id", "int", "PK"), ("name", "text", "")])
    return d


def test_chen_links_still_draw(tmp_path):
    """Chen.link records its path like ERD.rel does: ten older solutions draw Chen diagrams."""
    c = erdsvg.Chen(900, 500)
    c.entity("u", 200, 250, "User"); c.rel("r", 450, 250, "owns"); c.entity("k", 700, 250, "Key")
    c.link("u", "r", "1"); c.link("r", "k", "N")
    c.save(tmp_path / "chen.svg")
    assert (tmp_path / "chen.svg").exists() and len(c.paths) == 2


def test_erd_rows_that_touch_are_refused(tmp_path):
    d = erdsvg.ERD(1200, 900, size=24, check=True)
    d.entity("a", 30, 30, 450, "a", [("id", "int", "PK")] * 6)
    d.entity("c", 30, 200, 450, "c", [("id", "int", "PK")])          # a guessed y, inside a's box
    with pytest.raises(SystemExit, match="'a' and 'c'.*below"):
        d.save(tmp_path / "erd.svg")


def test_erd_below_places_a_row_clear_of_the_tallest_table(tmp_path):
    d = erdsvg.ERD(1200, 900, size=24, check=True)
    d.entity("a", 30, 30, 450, "a", [("id", "int", "PK")] * 6)
    d.entity("c", 30, d.below("a"), 450, "c", [("id", "int", "PK")])
    d.save(tmp_path / "erd.svg")                                       # passes


def test_erd_relation_lands_on_its_column_and_never_crosses_a_table(tmp_path):
    d = two_tables(30)
    d.rel("a", "b", "N", "1", src="r:@b_id", dst="l:@id", via="elbow")
    d.save(tmp_path / "erd.svg")
    path = (tmp_path / "erd.svg").read_text()
    row_b_id = 30 + round(24 * 2.1) + round(24 * 1.75) * 1.5        # the FK row's centre
    assert f",{row_b_id:.1f}" in path
    d = two_tables(30)
    d.entity("mid", 520, 30, 60, "m", [("x", "", "")])                 # a table in the way
    d.rel("a", "b", src="r:@b_id", dst="l:@id")
    with pytest.raises(SystemExit, match="crosses table 'mid'"):
        d.save(tmp_path / "erd.svg")


def test_erd_unknown_column_and_long_caption():
    d = two_tables(30)
    d.rel("a", "b", src="r:@nope", dst="l:@id")
    assert any("no column 'nope'" in p for p in d.gate())
    d = erdsvg.ERD(1200, 700, size=24)
    d.entity("a", 30, 30, 300, "a", [("id", "int", "PK")], caption="a caption much too long for one line of this narrow table")
    assert d.ents["a"][3] > erdsvg.ERD(1200, 700, size=24).size * 2.1 + 24 * 1.75 + 24 * 1.5 + 6   # wrapped: the box grew


# ── the recap must show every component view the design opened ──────────────────────────────────────────────────────
def recap_deck(tmp_path, recap_views):
    svg = tmp_path / "video" / "svg"; svg.mkdir(parents=True)
    (tmp_path / "workspace.dsl").write_text('component s.a "comp-a" "A" {\n}\n')
    for name, src, badges in [("comp-a", "comp-a", False), ("a-fix", "comp-a", False), ("recap", "containers", True),
                              ("recap-a", "comp-a", True)]:
        (svg / f"{name}.meta.json").write_text(json.dumps({"source": src}))
        (svg / f"{name}.steps.json").write_text(json.dumps([["p:badge:x"]] if badges else [["e:x"]]))
    dsl.SL.clear()
    dsl._cur["n"] = (4, "Design")
    dsl.S(dsl.fig("a-fix"), ["C: a fix"])
    dsl._cur["n"] = (6, "Recap")
    for v in recap_views:
        dsl.S(dsl.fig(v), ["C: recap"])
    return svg


def test_recap_without_the_component_view_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(dsl, "SL", [])
    svg = recap_deck(tmp_path, ["recap"])
    with pytest.raises(SystemExit, match="comp-a.*recap-a"):
        dsl.lint_recap(svg)


def test_recap_with_a_badged_component_view_passes(tmp_path, monkeypatch):
    monkeypatch.setattr(dsl, "SL", [])
    dsl.lint_recap(recap_deck(tmp_path, ["recap", "recap-a"]))


# ── the recap sheet ──────────────────────────────────────────────────────────────────────────────────────────────────
def test_sheet_data_is_validated(tmp_path):
    shutil.copytree(SD25 / "video" / "svg", tmp_path / "video" / "svg")
    d = json.loads((SD25 / "sheet.json").read_text())
    d["fr"] = d["fr"][:2]; d["challenges"][0] = ["only two", "fields"]; del d["v1"]
    d["back"]["contracts"] = d["back"]["contracts"][:1]; del d["back"]["erd"]
    (tmp_path / "sheet.json").write_text(json.dumps(d))
    _, errs = sheet.load(tmp_path)
    text = "\n".join(errs)
    assert "'v1' is missing" in text and "'fr' has 2 rows" in text and "challenges[0] must be 4" in text
    assert "'back.erd' is missing" in text and "'back.contracts' has 1" in text


@pytest.mark.skipif(not (SD25 / "sheet.json").exists(), reason="SD-25 is the worked example")
def test_sd25_sheet_fits_one_page():
    d, errs = sheet.load(SD25)
    assert not errs
    errs, info = sheet.render(SD25, d, check_only=True)
    assert not errs, errs
    assert info["diagram_min_pt"] >= sheet.MIN_DIAGRAM_PT
