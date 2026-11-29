"""Regression tests for the deck defects of issue #11: table reveal bumping, the title screen and the slide count.

    pdf-kit/.venv/bin/python -m pytest .claude/skills/reference-solution/tests
"""
import json, pathlib, sys

import pytest

SKILL = pathlib.Path(__file__).resolve().parents[1]
KIT = SKILL / "kit"
sys.path.insert(0, str(KIT))
import check_layout, dsl, paths  # noqa: E402

sys.path.insert(0, str(paths.PDFKIT))
from build import inline_css  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_deck(monkeypatch):
    monkeypatch.setattr(dsl, "SL", [])
    monkeypatch.setattr(dsl, "_cur", {"n": None})
    monkeypatch.setattr(dsl, "META", dict(dsl.META, md=dict(title="SD-42 · Queues — reference design", question_id="SD-42",
                                                            level="Staff L6/L7")))


def table_deck(tmp_path):
    """One table revealed row by row; the later rows are wide enough to move every column if they stop taking space."""
    dsl.chapter(1, "Prompt", 0, "sub", ["C: Start."])
    rows = [["a", "short", "x"], ["b", "short", "y"],
            ["a much longer first cell", "and a second cell long enough to wrap the columns around it " * 2, "z"]]
    dsl.S(dsl.plain("Kicker", "Title", dsl.table(["Axis", "Weak", "Strong"], rows)),
          ["C: Empty.", "[+]", "C: One.", "[+]", "C: Two.", "[+]", "C: Three."])
    dsl.write(tmp_path)
    return (tmp_path / "video-slides.html").read_text(encoding="utf-8")


def shifts(html, tmp_path):
    sync_playwright = pytest.importorskip("playwright.sync_api").sync_playwright
    built = tmp_path / "built.html"
    built.write_text(inline_css(html, KIT), encoding="utf-8")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.emulate_media(media="print")
        page.goto(built.as_uri(), wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        lines = check_layout.check(page)[2]
        browser.close()
    return [line for line in lines if "reveal_shift" in line]


def test_table_reveal_moves_nothing(tmp_path):
    assert shifts(table_deck(tmp_path), tmp_path) == []


def test_gate_catches_rows_removed_from_layout(tmp_path):
    html = table_deck(tmp_path).replace("</head>", "<style>tr[data-u]{}</style></head>")
    broken = html.replace("{visibility:hidden}", "{display:none}")
    assert broken != html and shifts(broken, tmp_path)


def test_gate_measures_elements_no_selector_list_names(tmp_path):
    page = ('<div class="slide" data-n="1"><p style="display:none">grows</p><span>moves</span></div>'
            '<div class="slide" data-n="1"><p>grows</p><span>moves</span></div>')
    assert shifts(f"<html><head></head><body>{page}</body></html>", tmp_path)


def test_closing_rule_follows_the_last_row_on_screen(tmp_path):
    steps = table_deck(tmp_path).split('data-frame="')[3:]
    header_only, one_row, complete = steps[0], steps[1], steps[-1]
    assert "tr:first-child>th{box-shadow:inset 0 -1.6pt" in header_only
    assert 'tr[data-u="0"]>*{box-shadow:inset 0 -1.6pt' in one_row
    assert "-1.6pt" not in complete


def test_title_screen_is_added_from_meta(tmp_path):
    dsl.META["scale"] = ["1 M msg/s"]
    html = table_deck(tmp_path)
    first = html.split('data-frame="')[1]
    assert 'class="slide th chap title"' in html.split('data-frame="')[0]
    assert "SD-42 · Staff reference solution" in first and ">Queues<" in first and "1 M msg/s" in first
    assert 'data-n="0"' in html
    script = (tmp_path / "reference.script.md").read_text(encoding="utf-8")
    assert script.index("## 1 Prompt") < script.index("[slide: v-01]") < script.index("A reference solution at Staff level")


def test_own_title_screen_is_kept(tmp_path):
    dsl.title_slide("Badge", "Mine", [], "sub", ["N: Hello."])
    assert table_deck(tmp_path).count("slide th chap title") == 1


def test_slide_count_excludes_the_title_screen_and_reveal_steps(tmp_path):
    table_deck(tmp_path)
    assert json.loads((tmp_path / "publish/deck.json").read_text()) == {"slides": 2, "frames": 6}
