"""VERSION.json, kit/audit.py and MIGRATIONS.md are one registry in three files (issue #21): drift fails here."""
import json, pathlib, re, sys

SKILL = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "kit"))
import audit, build_state  # noqa: E402,E401

VERSION = build_state.versions()


def test_capabilities_detectors_and_recipes_match_one_to_one():
    headings = re.findall(r"^### ([CR]\d\d_[A-Z0-9_]+)\s*$", (SKILL / "MIGRATIONS.md").read_text(encoding="utf-8"), flags=re.M)
    assert len(headings) == len(set(headings))
    assert set(VERSION["capabilities"]) == set(audit.DETECTORS) == set(headings)
    assert all(audit.recipes()[c] for c in VERSION["capabilities"])


def test_capability_fields():
    for cid, c in VERSION["capabilities"].items():
        assert c["tier"] in audit.TIER_OF, cid
        assert c["since_spec"] in VERSION["epochs"], cid
        assert c["affects"] and c["files_touched"] and c["summary"], cid


def test_docs_name_the_current_spec():
    for name in ("SKILL.md", "GUIDELINES.md"):
        assert f"Spec version: {VERSION['spec_version']}" in (SKILL / name).read_text(encoding="utf-8"), name


def test_tool_definitions():
    tools = {t["function"]["name"]: t["function"] for t in json.loads((SKILL / "schemas/tool-definition.json").read_text(encoding="utf-8"))}
    assert {"ref_solution_audit", "ref_solution_upgrade_plan", "ref_solution_refresh_assets", "ref_solution_record_upload"} <= set(tools)
    assert "stale_render" in tools["ref_solution_batch_render"]["parameters"]["properties"]


def test_spec_version_implies_derivation_first(monkeypatch):
    import dsl
    monkeypatch.setattr(dsl, "META", dict(dsl.META, spec_version="3.0"))
    assert dsl.derivation_first() and dsl.META["format"] == "derivation-first"
    monkeypatch.setattr(dsl, "META", {k: v for k, v in dsl.META.items() if k not in ("format", "spec_version")})
    assert not dsl.derivation_first()
    monkeypatch.setattr(dsl, "META", dict(dsl.META, format="derivation-first"))
    assert dsl.derivation_first()
