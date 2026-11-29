"""parse_dsl against the Structurizr CLI, without Docker. Each tests/golden/*/workspace.json is a frozen CLI export of the
workspace.dsl beside it; the parser must build the same Model, in the same order (the order is the SVG's draw order).

After editing a fixture .dsl, refresh its export (needs Docker; fails if the parser and the CLI disagree):
    C4_SAVE_JSON=$PWD/.claude/skills/c4-structurizr/tests/golden/grammar/workspace.json \\
      python3 .claude/skills/c4-structurizr/scripts/render_c4.py --use-structurizr-cli \\
      --dsl .claude/skills/c4-structurizr/tests/golden/grammar/workspace.dsl --out /tmp/grammar
(exit 3 is expected for the grammar fixture: it has no grids, so only the layout gate fails, after the comparison passed.)
"""
import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
from c4draw import DslError, Model, parse_dsl  # noqa: E402
from render_c4 import run_render  # noqa: E402


@pytest.mark.parametrize("name", ["sd03", "grammar"])
def test_same_model_as_the_structurizr_cli(name):
    folder = HERE / "golden" / name
    ours = Model(parse_dsl((folder / "workspace.dsl").read_text(encoding="utf-8")))
    theirs = Model(json.loads((folder / "workspace.json").read_text(encoding="utf-8")))
    for part in ("els", "rels", "views"):
        assert getattr(ours, part) == getattr(theirs, part), part
        assert list(getattr(ours, part)) == list(getattr(theirs, part)), f"order of {part}"


def workspace(model: str = "", views: str = 'systemContext s "k" {\n include *\n }') -> str:
    return f'''workspace "W" {{
    !identifiers hierarchical
    !impliedRelationships false
    model {{
        u = person "U"
        s = softwareSystem "S" {{
            a = container "A" {{
                x = component "X"
            }}
        }}
        {model}
    }}
    views {{
        {views}
    }}
}}
'''


MODEL_LINE = 11     # where `model` lands
VIEW_LINE = 14      # where `views` starts


@pytest.mark.parametrize("model, message", [
    ('u -> nope "Uses"', "unknown identifier 'nope'"),
    ('u -> s.b "Uses"', "did you mean"),
    ('u -> later\n later = softwareSystem "L"', "unknown identifier 'later'"),
    ('u -> s "Uses"\n u -> s "Uses"', "duplicate relationship"),
    ('s -> s.a.x "Has"', "parent or its child"),
    ('u = softwareSystem "Z"', "declared twice"),
    ('z = softwareSystem "S"', "already used"),
    ('z = softwareSystem "Z" {\n x = container "Q"\n }\n y = softwareSystem "Y" {\n a = container "R"\n }', "last segment"),
    ('u -> s "Uses', "unterminated"),
    ('u -> s "a" "b" "c" "d"', "too many values"),
    ('q = widget "Q"', "unexpected 'widget'"),
    ('c = container "C"', "belongs inside"),
    ('z = softwareSystem "Z" { }', "must end the line"),
    ('!include other.dsl', "unexpected '!include'"),
])
def test_model_errors_name_the_line(model, message):
    with pytest.raises(DslError, match=message) as e:
        parse_dsl(workspace(model))
    assert e.value.line >= MODEL_LINE


@pytest.mark.parametrize("views, message", [
    ('systemContext s "k" {\n include s.a\n }', "cannot be drawn"),
    ('container s "k" {\n include s\n }', "cannot be drawn"),
    ('container s "k" {\n include s.a.x\n }', "cannot be drawn"),
    ('component s.a "k" {\n include s.a\n }', "cannot be drawn"),
    ('container s.a "k" {\n include *\n }', "is a container"),
    ('systemContext s "k" {\n }\n systemContext s "k" {\n }', "used twice"),
    ('systemContext s {\n }', "views.json names views by key"),
    ('systemContext s "k" {\n animation\n }', "not supported in a view"),
    ('systemContext s "k" {\n exclude "element.tag==X"\n }', "unknown identifier"),
])
def test_view_errors_name_the_line(views, message):
    with pytest.raises(DslError, match=message) as e:
        parse_dsl(workspace(views=views))
    assert e.value.line >= VIEW_LINE


def test_implied_relationships_must_be_off():
    with pytest.raises(DslError, match="impliedRelationships false"):
        parse_dsl(workspace().replace("!impliedRelationships false", ""))


def test_unclosed_block_points_at_its_opening_line():
    with pytest.raises(DslError, match="never closed") as e:
        parse_dsl(workspace().rstrip().removesuffix("}"))
    assert e.value.line == 1


def test_style_blocks_and_themes_are_skipped():
    extra = 'theme default\n styles {\n element "Element" {\n width 400\n }\n }'
    plain = parse_dsl(workspace())
    styled = parse_dsl(workspace(views='systemContext s "k" {\n include *\n }\n ' + extra))
    assert styled == plain


def test_render_reports_a_dsl_error_and_writes_nothing(tmp_path, capsys):
    dsl = tmp_path / "workspace.dsl"
    dsl.write_text(workspace('u -> nope "Uses"'), encoding="utf-8")
    rc, metas = run_render(dsl, tmp_path / "svg")
    report = json.loads(capsys.readouterr().err)
    assert rc == 2 and not metas and not (tmp_path / "svg").exists()
    assert report["status"] == "dsl_error" and report["line"] == MODEL_LINE
    assert report["failures"][0]["remedy"].startswith("workspace.dsl line 11: unknown identifier")


def test_tags_are_trimmed_like_the_cli():
    # Checked against `structurizr export -f json`: "External ,  App" exports as "External,App".
    model = 'z = softwareSystem "Z" "" "External ,  App" {\n tags "One, Two" "Three"\n }\n u -> z "Uses" "" "Async, Hot"'
    out = parse_dsl(workspace(model))
    z = next(e for e in out["model"]["softwareSystems"] if e["name"] == "Z")
    assert z["tags"] == "Element,Software System,External,App,One,Two,Three"
    assert out["model"]["people"][0]["relationships"][0]["tags"] == "Relationship,Async,Hot"
    assert Model(out).els["z"].external
