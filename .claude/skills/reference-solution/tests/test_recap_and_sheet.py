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
    _, errs, warn = sheet.load(tmp_path)
    text = "\n".join(errs)
    assert "'v1' is missing" in text and "'fr' has 2 rows" in text and "challenges[0] must be 4" in text
    assert "'back.erd' is missing" in text and "'back.contracts' has 1" in text


@pytest.mark.skipif(not (SD25 / "sheet.json").exists(), reason="SD-25 is the worked example")
def test_sd25_sheet_fits_one_page():
    d, errs, _ = sheet.load(SD25)
    assert not errs
    errs, info = sheet.render(SD25, d, check_only=True, level=sheet.LEVEL)
    assert not errs, errs
    assert info["diagram_min_pt"] >= sheet.MIN_DIAGRAM_PT


def test_sheet_recall_fields_are_validated(tmp_path):
    shutil.copytree(SD25 / "video" / "svg", tmp_path / "video" / "svg")
    shutil.copy(SD25 / "stack.json", tmp_path / "stack.json")
    d = json.loads((SD25 / "sheet.json").read_text())
    for k in ("ask", "traps", "crux", "flows"):
        d.pop(k, None)
    d["back"].pop("ops", None)
    (tmp_path / "sheet.json").write_text(json.dumps(d))
    _, errs, warn = sheet.load(tmp_path)
    assert not errs and len(warn) == 4                       # an older sheet still renders, without the recall parts
    d.update(ask=["one", "two"], traps=["a", "b"], crux={"estimates": [99], "challenges": [1]}, flows={"x-y": "sideways"})
    d["back"]["ops"] = {"sli": "s", "cost": "c", "rollout": "r"}
    d["back"]["contracts"][0][1] += "\n**unpaired"
    (tmp_path / "sheet.json").write_text(json.dumps(d))
    _, errs, _ = sheet.load(tmp_path)
    text = "\n".join(errs)
    assert "'ask' must be 3" in text and "crux.estimates 99" in text and "flows['x-y']" in text
    assert "'back.ops' needs the four keys" in text and "unpaired **" in text


def test_flows_contracts_and_erd_colours():
    assert sheet.flow_of("Outbox relay [Kafka]") == "async"
    assert sheet.flow_of("POST, DELETE [HTTPS]") == "write" and sheet.flow_of("Reads counts [SQL]") == "read"
    assert sheet.flow_of("Multi-gets 50 posts [Memcached]") == "read"
    svg = ('<defs><marker id="v--arrow"><path fill="#5F6368"/></marker></defs><g class="c4-rel" data-k="l:a-b">'
           '<path d="M0,0" stroke="#5F6368" stroke-dasharray="10 7" marker-end="url(#v--arrow)"/>'
           '<text fill="#3C4043">Writes rows</text><text fill="#5F6368" font-style="italic">[SQL]</text></g>')
    seen = {}
    out = sheet.color_c4(svg, {}, seen)
    assert seen == {"a-b": "write"} and 'stroke="#C2410C"' in out and "dasharray" not in out and "url(#v--arrow-write)" in out
    assert sheet.color_c4(svg, {"a-b": "async"}, {}).count("stroke-dasharray") == 1
    c = sheet.contract("if x:   # **500/s cap**\nurl = 'https://a//b'")
    assert '<span class="cm"># <b>500/s cap</b></span>' in c and "cm" not in c.split("\n")[1]
    head = ('<path d="M20,32 a8,8 0 0 1 8,-8 h324 a8,8 0 0 1 8,8 v38 h-340 z" fill="#ea4335"/>\n'
            '<text x="34" y="55" font-size="23" fill="#fff">post</text>')
    erd = sheet.color_erd(head)
    assert 'fill="#FEF2F2"' in erd and 'fill="#DC2626"' in erd and 'fill="#991B1B"' in erd and "#ea4335" not in erd


# ── version colours on the sheet's container view (2026-12-02) ──────────────────────────────────────────────────────
SD08 = paths.REPO / "solutions" / "SD-08-news-feed"


def test_versions_come_from_views_json():
    """A container belongs to the first vN view that shows it: SD-08 adds the fan-out in V2 and the post cache in V3."""
    v = sheet.versions(SD08, "recap")
    assert v["post"] == v["feed"] == v["postsdb"] == "V1"
    assert v["events"] == v["fanout"] == v["timelines"] == "V2"
    assert v["pcache"] == "V3"


def test_version_colours_chips_and_ramp():
    svg = sheet.svg_of(SD08, "recap")
    out = sheet.color_versions(svg, sheet.versions(SD08, "recap"))
    assert out.count('class="vchip"') == 4                         # events, fanout, timelines (V2) and pcache (V3)
    assert "V3</text>" in out and "V1</text>" not in out           # V1 boxes carry no chip
    v1, v2, v3 = (sheet.ver_style(f"V{n}", 3) for n in (1, 2, 3))
    assert v1[0] == "#FFFFFF" and v2[0] != v3[0]                   # V1 white; each later version its own green
    assert 'class="vers"' in sheet.ver_key(sheet.versions(SD08, "recap"))


# ── the social card (2026-12-02) ───────────────────────────────────────────────────────────────────────────────────
def test_social_card_data_and_legs(tmp_path):
    import social_card
    d, sh, errs = social_card.load(SD08)
    assert errs == []
    rels = {"author-post", "fanout-events"}
    errs = []
    legs = social_card.legs_of({"legs": ["author->post", "events->fanout", "a->b"]}, rels, set(), "paths.write", errs)
    assert [(l["edge"], l["rev"]) for l in legs] == [("author-post", False), ("fanout-events", True)]
    assert len(errs) == 1 and "'a->b'" in errs[0]
    bad = tmp_path / "SD-99-x"
    bad.mkdir()
    (bad / "social.json").write_text(json.dumps({"thesis": "x" * 130, "kpis": [["1", "a"]]}))
    _, _, errs = social_card.load(bad)
    assert any("'kpis' has 1 rows" in x for x in errs) and any("over 120" in x for x in errs)


@pytest.mark.skipif(not (paths.REPO / "pdf-kit" / ".venv").exists(), reason="needs the pdf-kit venv (Chromium)")
def test_sd08_social_card_passes_its_gate():
    import social_card
    r = social_card.render(SD08, check_only=True)
    assert r["status"] == "ok", r["errors"]
    assert r["min_px"] >= social_card.MIN_PX and r["seam_px"] <= 150
