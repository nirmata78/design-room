"""Gates of the derivation-first format (issue #18): estimates as causal chains, contracts derived field by field, staged
ERDs (column units, since=, deltas), runner-ups before the pick — and an older-format deck that still builds.

    pdf-kit/.venv/bin/python -m pytest .claude/skills/reference-solution/tests
"""
import json, pathlib, sys

import pytest

SKILL = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "kit"))
import check_layout, dsl, erdsvg  # noqa: E402

BEATS = dict(calc="5 M ÷ 4 s = <b>1.25 M/s</b>", threshold="one primary: ~10–50 k writes/s", naive="a row per driver melts",
             forces="RAM, overwrite-only")


@pytest.fixture(autouse=True)
def fresh(monkeypatch, tmp_path):
    for name, val in dict(SL=[], _cur={"n": None}, ANCHORS={}, ESTIMATES={}, USED_IN=[], CRUX=[], MECH=[], RUNNERS=[],
                          FRS={}, CONSUMERS={}, API_FIELDS={}, APIS=[], PROPS={}, TRACES=[]).items():
        monkeypatch.setattr(dsl, name, val)
    svg = tmp_path / "svg"; svg.mkdir()
    monkeypatch.setattr(dsl, "META", dict(dsl.META, svg=str(svg), md=dict(title="SD-42 · Queues", question_id="SD-42")))
    return svg


def est(ref="E1", used=("C1",), kind=None, **kw):
    b = dict(BEATS, **kw)
    dsl.estimate("Estimates", f"Number {ref}", b["calc"], b["threshold"], b["naive"], b["forces"], list(used),
                 ["[+4]", "C: four beats.", "[+]", "C: used."], ref=ref, kind=kind)


# ── estimates ───────────────────────────────────────────────────────────────────────────────────────────────────────
def test_estimate_refuses_an_empty_beat():
    with pytest.raises(SystemExit, match="empty beat"):
        est(naive="  ")


def test_estimate_used_in_must_point_forward(tmp_path):
    dsl.chapter(2, "Estimates", 1, "sub", ["C: Numbers."])
    est(used=("C9",))
    with pytest.raises(SystemExit, match="'C9', which no slide defines"):
        dsl.write(tmp_path)


def test_estimate_used_in_resolves_to_a_later_challenge(tmp_path):
    dsl.chapter(2, "Estimates", 1, "sub", ["C: Numbers."])
    est(used=("C1",))
    dsl.chapter(4, "Design", 3, "sub", ["C: Design."])
    dsl.challenge(1, 1, "Race", "Two riders?")
    dsl.write(tmp_path)                                   # no SystemExit


# ── API derivation ──────────────────────────────────────────────────────────────────────────────────────────────────
def test_api_field_without_a_tag_fails():
    dsl.frs(FR2="Match")
    with pytest.raises(SystemExit, match="untagged field"):
        dsl.api_build("API", "Request", "POST /rides", [("POST /rides", ("FR2",)), ('{"dropoff": 1}', ())], [], lang="pseudo")


def test_api_tag_must_resolve():
    dsl.frs(FR2="Match")
    with pytest.raises(SystemExit, match="unknown tag"):
        dsl.api_build("API", "Request", "POST /rides", [("POST /rides", ("FR9",))], [], lang="pseudo")


def test_api_field_is_introduced_once_then_shown_as_old():
    dsl.frs(FR2="Match"); dsl.props(S1="one-trip")
    dsl.api_build("API", "Request", "Accept", [('{"ride_id": 1}', ("FR2",))], ["[+]", "C: id."], lang="pseudo")
    dsl.api_build("API", "Delta", "Accept", [('{"ride_id": 1}', (), "old"), ('{"version": 2}', ("S1",))], ["[+]", "C: v."],
                  lang="pseudo", delta=True)
    with pytest.raises(SystemExit, match="already introduced"):
        dsl.api_build("API", "Again", "Accept", [('{"ride_id": 1}', ("FR2",))], [], lang="pseudo")


def test_api_lines_are_reveal_units_and_old_lines_are_not(tmp_path):
    dsl.frs(FR2="Match")
    dsl.api_build("API", "Request", "POST /rides", [("POST /rides", (), "old"), ('{"pickup": 1}', ("FR2",)),
                                                    ("202 Accepted", ("FR2",))], ["C: Start.", "[+]", "C: pickup.", "[+]", "C: 202."],
                  lang="pseudo")
    _, units = dsl.tag_units(dsl.SL[-1]["html"], tmp_path)
    assert len(units) == 2


# ── staged ERD ──────────────────────────────────────────────────────────────────────────────────────────────────────
def erd():
    d = erdsvg.ERD(1200, 600, stages=("3a", "3b", "C1"), check=True)
    d.entity("trip", 30, 30, 460, "trip", [("trip_id", "uuid", "PK"), ("rider_id", "uuid", "FK"), ("state", "text", "", "3b")])
    d.entity("drv", 600, 30, 460, "driver_state", [("driver_id", "uuid", "PK"), ("version", "bigint", "", "C1")], kind="focus")
    d.entity("lease", 600, d.below("drv"), 460, "city_lease", [("city_id", "int", "PK")], since="C1")
    return d


def test_erd_column_units_and_order(fresh):
    d = erd()
    d.save(fresh / "e3a.svg", upto="3a", order=["trip", "trip.rider_id", "drv"])
    plan = json.loads((fresh / "e3a.steps.json").read_text())
    assert plan[0] == ["t:trip"] and plan[1] == ["c:trip.rider_id"] and plan[2] == ["t:drv"]
    meta = json.loads((fresh / "e3a.meta.json").read_text())
    assert meta["full"] is False and meta["stage"] == "3a" and "c:trip.rider_id" in meta["introduces"]
    assert "c:trip.state" not in (fresh / "e3a.svg").read_text()   # a later column is not drawn


def test_erd_delta_reveals_only_its_stage(fresh):
    erd().save(fresh / "ec1.svg", upto="C1", reveal="new")
    plan = json.loads((fresh / "ec1.steps.json").read_text())
    flat = [k for st in plan for k in st]
    assert set(flat) == {"c:drv.version", "t:lease"}
    assert "NEW" in (fresh / "ec1.svg").read_text()


def test_erd_delta_that_adds_nothing_fails(fresh):
    d = erdsvg.ERD(1200, 600, stages=("3a", "C2"))
    d.entity("trip", 30, 30, 460, "trip", [("trip_id", "uuid", "PK")])
    with pytest.raises(SystemExit, match="adds nothing"):
        d.save(fresh / "x.svg", upto="C2", reveal="new")


def test_erd_merged_pseudo_column_fails_when_staged():
    d = erdsvg.ERD(1200, 600, stages=("3a", "C1"), check=True)
    d.entity("drv", 30, 30, 460, "driver_state", [("version, lease", "bigint, ts", "")])
    assert any("merges several columns" in p for p in d.gate())


def test_column_shown_before_its_stage_fails(fresh, tmp_path):
    erd().save(fresh / "ec1.svg", upto="C1", reveal="new")
    dsl.chapter(3, "API and data", 2, "sub", ["C: Data."])
    dsl.S(dsl.dia("Data", "Physical", "ec1"), ["[+*]", "C: all."])
    with pytest.raises(SystemExit, match="before the problem that needs it"):
        dsl.write(tmp_path)


def test_erd_delta_is_not_a_redraw(fresh):
    d = erd()
    d.save(fresh / "e3a.svg", upto="3a"); d.save(fresh / "ec1.svg", upto="C1", reveal="new"); d.save(fresh / "erec.svg", reveal="none")
    res = [dict(n=i, title="t", figs=[f], issues=[]) for i, f in enumerate(["e3a", "ec1", "erec"])]
    _, warns, lines = check_layout.verdict(res, check_layout.options(), fresh)
    assert warns == 0, lines


# ── runner-ups ──────────────────────────────────────────────────────────────────────────────────────────────────────
RU = dict(id="R1", name="Redis lock", view="ru-redis", how_seq="seq-ru1-how", breaks_seq="seq-ru1-breaks",
          breaks_at="Loses the lock", number_ref="E-contention", winner_keeps="the TTL", winner_adds="a fenced write")
SAY = dict(view=[], how=["C: set."], breaks=["C: fail.", "C: number."], keeps=["[+2]", "C: keep."])


def deck_with_crux(fresh, runner=True, mech_first=False):
    dsl.META["format"] = "derivation-first"
    dsl.chapter(2, "Estimates", 1, "sub", ["C: Numbers."])
    for i, k in enumerate(["budget", "contention", None, None, None]):
        est(ref=["E-budget", "E-contention", "E3", "E4", "E5"][i], used=("C1",), kind=k)
    dsl.frs(FR2="Match")
    dsl.api_build("API", "Request", "POST /rides", [("POST /rides", ("FR2",))], ["[+]", "C: post."], lang="pseudo")
    dsl.chapter(4, "Design", 3, "sub", ["C: Design."])
    dsl.challenge(1, 1, "Race", "Two riders?", crux=True, race=True)
    for f in ("ru-redis", "seq-ru1-how", "seq-ru1-breaks"): (fresh / f"{f}.steps.json").write_text("[]")
    mech = lambda: dsl.mech_slide(1, 1, "CAS", "the one-trip rule", "how", "rules", "costs", ["[+4]", "C: m."])
    if mech_first: mech()
    if runner: dsl.runner_up(1, RU, SAY)
    if not mech_first: mech()


def test_crux_without_runner_up_fails(fresh, tmp_path):
    deck_with_crux(fresh, runner=False)
    with pytest.raises(SystemExit, match="no runner-up deep dive"):
        dsl.write(tmp_path)


def test_runner_up_after_the_mechanism_fails(fresh, tmp_path):
    deck_with_crux(fresh, mech_first=True)
    with pytest.raises(SystemExit, match="before the runner-ups"):
        dsl.write(tmp_path)


def test_crux_with_runner_up_passes(fresh, tmp_path):
    deck_with_crux(fresh)
    dsl.write(tmp_path)


def test_runner_up_without_sequences_fails_in_derivation_first(fresh):
    dsl.META["format"] = "derivation-first"
    dsl.estimate("Estimates", "N", BEATS["calc"], BEATS["threshold"], BEATS["naive"], BEATS["forces"], ["C1"],
                 ["[+4]", "C: b."], ref="E-contention")
    (fresh / "ru-redis.steps.json").write_text("[]")
    ru = {k: v for k, v in RU.items() if k not in ("how_seq", "breaks_seq")}
    with pytest.raises(SystemExit, match="sequence diagrams"):
        dsl.runner_up(1, dict(ru, how=[("1", "SET")], breaks=[("t", "x")]), SAY)


def test_trace_table_fails_in_derivation_first_unless_justified(fresh, tmp_path):
    deck_with_crux(fresh)
    dsl.S(dsl.trace("K", "T", [("t0", "pod A reads"), ("t1", "pod B reads")]), ["[+2]", "C: rows."])
    with pytest.raises(SystemExit, match="is a sequence diagram"):
        dsl.write(tmp_path)


def test_trace_table_with_a_reason_passes(fresh, tmp_path):
    deck_with_crux(fresh)
    dsl.S(dsl.trace("K", "T", [("A", "cell A empty"), ("B", "cell B full")], why_table="pure geometry"), ["[+2]", "C: rows."])
    dsl.write(tmp_path)


def test_runner_up_view_must_be_drawn_on_the_existing_diagram(tmp_path):
    sys.path.insert(0, str(SKILL / "scripts"))
    import ref_solution
    v = tmp_path / "views.json"
    v.write_text(json.dumps({"views": {"containers": {"grid": ["a b"]}, "ru": {"grid": ["a c"], "runner_up": ["c"]}}}))
    with pytest.raises(ValueError, match="whiteboard"):
        ref_solution.runner_up_spec(v, tmp_path)
    v.write_text(json.dumps({"views": {"containers": {"grid": ["a b"]}, "ru": {"from": "containers", "runner_up": ["b"]}}}))
    spec, names = ref_solution.runner_up_spec(v, tmp_path)
    assert names == ["ru"] and json.loads(spec.read_text())["views"]["ru"]["alternate"] == ["b"]


def test_runner_up_number_ref_must_resolve(fresh):
    (fresh / "ru-redis.steps.json").write_text("[]")
    with pytest.raises(SystemExit, match="no chapter-2 estimate"):
        dsl.runner_up(1, dict(RU, number_ref="E-missing"), SAY)


def test_stack_reads_both_challenge_shapes(tmp_path):
    import stack
    (tmp_path / "stack.json").write_text(json.dumps({"stack": [], "challenges": {
        "1": {"rejected": ["Redis `SETNX`", "loses locks"], "runner_ups": [dict(RU, how=[["1", "SET"]], breaks=[["t", "x"]])]},
        "2": ["A timeout", "too long"]}}))
    st = stack.load(tmp_path)
    assert st.rej(1)[0] == "Redis <code>SETNX</code>" and st.rej(2)[0] == "A timeout"
    assert st.runner(1, "R1")["how"] == [("1", "SET")] and st.runners(2) == []


# ── older solutions keep building ───────────────────────────────────────────────────────────────────────────────────
def test_old_format_deck_still_builds(tmp_path):
    dsl.chapter(1, "Prompt", 0, "sub", ["C: Start."])
    dsl.S(dsl.plain("K", "T", dsl.table(["A", "B"], [["1", "2"]])), ["[+]", "C: row."])
    dsl.chapter(4, "Design", 3, "sub", ["C: Design."])
    dsl.challenge(1, 1, "Race", "Two riders?")
    dsl.write(tmp_path)
    assert (tmp_path / "video-slides.html").exists()


def test_old_erd_plan_is_unchanged(fresh):
    d = erdsvg.ERD(1200, 600)
    d.entity("a", 30, 30, 400, "a", [("id", "int", "PK")]); d.entity("b", 600, 30, 400, "b", [("a_id", "int", "FK")])
    d.rel("b", "a", "N", "1", src="l:@a_id", dst="r:@id"); d.legend()
    d.save(fresh / "old.svg")
    assert json.loads((fresh / "old.steps.json").read_text()) == [["legend", "t:a"], ["t:b", "r:0"]]
    assert json.loads((fresh / "old.meta.json").read_text()) == {"canon": "erd-physical", "full": True}


def test_chen_note_is_drawn(fresh):
    c = erdsvg.Chen(800, 400)
    c.entity("a", 200, 200, "A"); c.note(20, 320, 700, "a note under the model")
    c.save(fresh / "chen.svg")
    assert "a note under the model" in (fresh / "chen.svg").read_text()


# ── pronunciation: a per-script respelling beats a shorter shared key ──────────────────────────────────────────────
def test_longer_respelling_wins_over_a_shared_prefix(tmp_path, monkeypatch):
    monkeypatch.setenv("KOKORO_REEXEC", "1")                # build_video re-execs into the Kokoro venv unless told not to
    try:
        import build_video as bv
    except ImportError as e:                                # the audio modules live with the audio-version skill
        pytest.skip(f"build_video not importable here: {e}")
    bv.SAY = {**bv.SAY, "MB": "megabytes"}
    text = "# T\n<!-- say: MB/s=megabytes_a_second -->\nC: 125 MB/s of history.\n"
    *_, items, say = bv.parse(text, tmp_path)
    assert bv.spoken(items[0][2], say) == "125 megabytes a second of history."


# ── spec 3.1 (2026-12-21, SD-102 review) ──────────────────────────────────────────────────────────────────────────
def test_strip_accepts_colour_aliases_and_refuses_unknown_kinds():
    html = dsl.strip(("amb", "The honest limit", "x"), ("grn", "Mechanism", "y"))
    assert '<div class="hedge">' in html and '<div class="fixb">' in html          # amb was unstyled on SD-102's slide 83
    with pytest.raises(SystemExit, match="not styled"):
        dsl.strip(("purple", "t", "x"))


def test_derive_renders_numbered_equations_and_deciding_needs_it():
    dsl.chapter(2, "Estimates", 1, "s", ["C: Numbers."])
    with pytest.raises(SystemExit):
        dsl.estimate("k", "t", "c", "th", "n", "f", ["ch2"], ["[+4]", "C: a.", "[+]", "C: b."], ref="E9", deciding=True)
    dsl.derive("k", "Fits?", [(r"N", "5 M", "scale line")], [(r"S = N\,s", "the size"), (r"t = S/B", "the time")],
               ["C: Givens.", "[+]", "C: N.", "[+]", "C: one.", "[+]", "C: two."], ref="E9")
    html = dsl.SL[-1]["html"]
    assert html.count('class="fx') >= 2 and "res" in html and "data-tex" in html
    md = dsl._body_md(dsl._tree(html), "svg/")
    assert r"S = N\,s \qquad (1)" in md and r"\\quad" not in md      # a doubled backslash is a line break, then the word "quad"


def test_staged_state_machine_saves_deltas_and_the_final_machine(tmp_path):
    import statesvg
    m = statesvg.States(800, 400, box=(200, 100), size=24, stages=("3", "V1"), name="copy")
    m.state("a", 20, 40, "A", "first"); m.start("a")
    m.state("b", 500, 40, "B", "second")
    m.go("a", "b", "go")
    m.go("b", "b", "again", since="V1")
    m.save(tmp_path / "s3.svg", upto="3")
    m.save(tmp_path / "sv1.svg", upto="V1", reveal="new")
    m.save(tmp_path / "s.svg", reveal="none")
    meta = json.loads((tmp_path / "sv1.meta.json").read_text())
    assert meta["canon"] == "state:copy" and meta["stage"] == "V1" and meta["reveal"] == "new"
    assert json.loads((tmp_path / "s.meta.json").read_text())["reveal"] == "none"
    assert "NEW" in (tmp_path / "sv1.svg").read_text() or "#b06000" in (tmp_path / "sv1.svg").read_text()
