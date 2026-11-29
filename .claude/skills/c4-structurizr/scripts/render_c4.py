#!/usr/bin/env python3
"""Main CLI for the c4-structurizr skill (Mode A: single master SVG + .steps.json):
  1. Reads and validates the Structurizr DSL in Python (c4draw.parse_dsl): no Java, no Docker, no temp files
  2. Draws every view with c4draw.py: c4model.com shapes in the Google palette, laid out on the view's "grid", sized to its slot
  3. Derives every extra view declared in views.json with "from": version cuts (hide), status overlays
     (new/breaks/fix/focus/alternate), badges, keep/crop zooms and numbered flows, all from the one source layout,
     with the same canvas as the source view so boxes never move between V1 … Vn
  4. Optionally renders @2x PNG previews via Playwright Chromium on the host
  5. Emits a structured JSON report; exits 0 (OK), 2 (DSL error), or 3 (legibility gate or unknown alias)

--use-structurizr-cli (or C4_VALIDATOR=docker) is an opt-in second opinion: the Structurizr CLI, in a throwaway container,
validates the workspace and exports it as JSON, and the render fails if its model differs from what the Python parser read.
C4_SAVE_JSON=<path> keeps that export (a parity-test fixture).

views.json:
  {"views": {
     "containers": {"slot": "stage"},                                   # an exported view, normalized as is
     "v1": {"from": "containers", "hide": ["stream", "live"]},          # a version cut of it, same pixel positions
     "v2": {"from": "containers", "new": ["stream", "live"]},           # carried boxes on frame 0, new ones revealed
     "ch1-break": {"from": "comp-stream", "keep": ["dedup", "comb"], "crop": true, "breaks": ["dedup"]},
     "flow-live": {"from": "containers", "flow": ["cli->col", "col->log"]},
     "comp-stream": {"video": false},                                   # Markdown only: no 1080p gate
     "c4-context": {"grid": ["  .   adv   .  ",                         # native renderer: rows of DSL identifiers,
                             " cli  ac  fraud",                         # "." = empty cell; derived views inherit
                             "  .  invo   .  "]}                        # their source's grid (nothing moves)
  }}
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
from typing import Any

from pydantic import BaseModel, Field

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

from c4draw import DslError, Model, Overlay, Slot, Spec, ViewMeta, parse_dsl, render_view  # noqa: E402

STRUCTURIZR_IMAGE = os.environ.get("C4_STRUCTURIZR_IMAGE", "structurizr/structurizr:preview")


class ViewSpec(Overlay):
    """One output SVG. Overlay fields (hide, new, breaks, fix, focus, alternate, badges, keep, crop, flow) come from Overlay."""
    model_config = {"populate_by_name": True}
    from_: str = Field("", alias="from")
    slot: Slot = "full"
    steps: list[Any] = Field(default_factory=list)
    canon: str = ""
    full: bool = True
    lock_viewbox_to: str = ""
    min_px: float = 18.0
    video: bool = True
    grid: list[str] = Field(default_factory=list)
    box: tuple[float, float] | None = None
    legend: bool = False

    def overlay(self) -> Overlay:
        return Overlay(**{k: getattr(self, k) for k in Overlay.model_fields})


class WorkspaceSpec(BaseModel):
    model_config = {"extra": "ignore"}
    views: dict[str, ViewSpec] = Field(default_factory=dict)


def _render_pngs(svg_paths: list[pathlib.Path], width: int = 1920) -> None:
    from playwright.sync_api import sync_playwright

    fonts_dir = SKILL_DIR / "resources" / "fonts"
    inter_uri = (fonts_dir / "Inter-Variable.ttf").resolve().as_uri()
    font_css = f"@font-face {{ font-family: 'Inter'; src: url('{inter_uri}') format('truetype'); font-weight: 100 900; }}"

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": 1080}, device_scale_factor=2)
        for sp in svg_paths:
            svg_txt = sp.read_text(encoding="utf-8")
            html_doc = f"""<!doctype html><html><head><style>
            {font_css}
            html, body {{ margin:0; padding:0; background:#fff; width:100%; height:100%; display:flex; align-items:center; justify-content:center; }}
            svg {{ max-width:100%; max-height:100%; width:100%; height:auto; }}
            </style></head><body>{svg_txt}</body></html>"""
            page.set_content(html_doc, wait_until="load")
            page.evaluate("document.fonts.ready.then(() => true)")
            page.locator("svg").first.screenshot(path=str(sp.with_suffix(".png")))
        browser.close()


def check_with_structurizr_cli(dsl_path: pathlib.Path, model: Model) -> dict | None:
    """Opt-in: validate and export with the Structurizr CLI, then compare models. None when they agree, else an error report.
    Each call is its own `docker run --rm` with its own temp folder, so parallel renders share nothing."""
    git_root = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=str(dsl_path.parent), capture_output=True, text=True)
    root = pathlib.Path(git_root.stdout.strip()).resolve() if git_root.returncode == 0 else dsl_path.parent
    rel = "/workspace/" + dsl_path.relative_to(root).as_posix()
    if not shutil.which("docker"):
        return {"status": "cli_error", "failures": [{"remedy": "--use-structurizr-cli needs Docker; drop the flag to render without it."}]}
    with tempfile.TemporaryDirectory(prefix="c4-cli-") as tmp:
        docker = ["docker", "run", "--rm", "--user", f"{os.getuid()}:{os.getgid()}", "-v", f"{root}:/workspace:ro",
                  "-v", f"{pathlib.Path(tmp).resolve()}:/out", STRUCTURIZR_IMAGE]
        for args in (["validate", "-w", rel], ["export", "-w", rel, "-f", "json", "-o", "/out"]):
            run = subprocess.run(docker + args, capture_output=True, text=True)
            if run.returncode >= 125:                          # docker itself failed (no daemon, no image), not the CLI
                return {"status": "cli_error", "stderr": run.stderr,
                        "failures": [{"remedy": "Docker could not run the Structurizr CLI (see stderr); drop --use-structurizr-cli."}]}
            if run.returncode != 0:
                return {"status": "dsl_error", "stderr": run.stderr, "stdout": run.stdout,
                        "failures": [{"remedy": f"The Structurizr CLI rejected '{args[0]}': see stdout/stderr."}]}
        exported = sorted(pathlib.Path(tmp).glob("*.json"))
        if not exported:
            return {"status": "export_error", "failures": [{"remedy": "The Structurizr CLI wrote no JSON."}]}
        if os.environ.get("C4_SAVE_JSON"):
            shutil.copyfile(exported[0], os.environ["C4_SAVE_JSON"])
        theirs = Model(json.loads(exported[0].read_text(encoding="utf-8")))
    differ = [part for part in ("els", "rels", "views") if getattr(model, part) != getattr(theirs, part)]
    if differ:
        return {"status": "parser_mismatch", "differ": differ,
                "failures": [{"remedy": f"c4draw.parse_dsl and the Structurizr CLI disagree on {differ}: fix the parser."}]}
    return None


def run_render(
    dsl_path: pathlib.Path,
    out_dir: pathlib.Path,
    spec_path: pathlib.Path | None = None,
    *,
    export_png: bool = False,
    use_structurizr_cli: bool = False,
) -> tuple[int, list[ViewMeta]]:
    dsl_path = dsl_path.resolve()
    out_dir = out_dir.resolve()

    spec = WorkspaceSpec()
    if spec_path and spec_path.exists():
        spec = WorkspaceSpec.model_validate_json(spec_path.read_text(encoding="utf-8"))

    def fail(report: dict) -> tuple[int, list[ViewMeta]]:
        print(json.dumps(report, indent=2), file=sys.stderr)
        return 2, []

    try:
        model = Model(parse_dsl(dsl_path.read_text(encoding="utf-8")))
    except FileNotFoundError:
        return fail({"status": "dsl_error", "failures": [{"remedy": f"No such file: {dsl_path}"}]})
    except DslError as e:
        return fail({"status": "dsl_error", "line": e.line, "failures": [{"remedy": f"{dsl_path.name} {e}"}]})
    if use_structurizr_cli or os.environ.get("C4_VALIDATOR") == "docker":
        report = check_with_structurizr_cli(dsl_path, model)
        if report:
            return fail(report)

    out_dir.mkdir(parents=True, exist_ok=True)
    metas: list[ViewMeta] = []
    overflow: dict[str, list[str]] = {}
    out_svgs: list[pathlib.Path] = []
    missing: list[dict] = []
    for key, vspec, sp in native_specs(model, spec, missing):
        m, ovf = render_view(model, sp, out_dir)
        metas.append(m)
        out_svgs.append(out_dir / f"{key}.svg")
        if ovf and vspec.video:
            overflow[key] = ovf
    if export_png and out_svgs:
        _render_pngs(out_svgs)
    failures = [m for m in metas if (not m.legibility_ok) or m.unknown_aliases]

    def _remedy(m: ViewMeta) -> str:
        if m.unknown_aliases:
            return (f"views.json names aliases or edges not in view '{m.source}': {m.unknown_aliases}. Use DSL identifiers (last "
                    "segment), 'a->b' for edges, and put every element of the view in its grid.")
        if m.key in overflow:
            return (f"Text does not fit inside {overflow[m.key]}: shorten the description in workspace.dsl, give the view fewer "
                    "columns or rows in its grid, or set \"box\": [width, height].")
        return (f"Smallest text renders at {m.min_rendered_1080p_px}px (< {m.min_px}px) in slot '{m.slot}': use slot 'stage', "
                "fewer columns in the grid, or crop fewer boxes. Mark Markdown-only views with \"video\": false.")

    summary = {
        "status": "ok" if not failures and not missing else ("gate_failed" if failures else "spec_error"),
        "renderer": "native",
        "views_rendered": len(metas),
        "missing_sources": [{**m, "remedy": "'from' must name a view key declared in workspace.dsl"} for m in missing],
        "failures": [{"key": m.key, "min_rendered_1080p_px": m.min_rendered_1080p_px, "unknown_aliases": m.unknown_aliases,
                      "overflow": overflow.get(m.key, []), "remedy": _remedy(m)} for m in failures],
        "views": [m.model_dump() for m in metas],
    }
    print(json.dumps(summary, indent=2))
    return (0 if not failures and not missing else 3), metas


def native_specs(model, spec: "WorkspaceSpec", missing: list | None = None):
    """(key, ViewSpec, c4draw.Spec) for every view the native renderer draws: the workspace's own views first, then the
    derived ones in declaration order, each inheriting its source's grid, box and canvas. The golden test uses this too."""

    def _sp(key: str, vspec: ViewSpec, source: str, src_spec: ViewSpec) -> Spec:
        return Spec(key=key, source=source, slot=vspec.slot, grid=vspec.grid or src_spec.grid, box=vspec.box or src_spec.box,
                    overlay=vspec.overlay(), steps=vspec.steps, min_px=vspec.min_px if vspec.video else 0.0,
                    canon=vspec.canon or f"c4:{source}", full=vspec.full, legend=vspec.legend, canvas=src_spec.slot)

    for key in model.views:
        vs = spec.views.get(key, ViewSpec())
        yield key, vs, _sp(key, vs, key, vs)
    for key, vspec in spec.views.items():
        if key in model.views:
            continue
        if vspec.from_ not in model.views:
            if missing is not None:
                missing.append({"key": key, "from": vspec.from_})
            continue
        yield key, vspec, _sp(key, vspec, vspec.from_, spec.views.get(vspec.from_, ViewSpec()))


def main() -> None:
    ap = argparse.ArgumentParser(description="C4 renderer: Structurizr DSL to 1080p-ready SVG (Mode A)")
    ap.add_argument("--dsl", type=pathlib.Path, required=True, help="Path to Structurizr workspace.dsl")
    ap.add_argument("--spec", type=pathlib.Path, help="Optional views.json spec")
    ap.add_argument("--out", type=pathlib.Path, required=True, help="Output directory for SVGs/PNGs")
    ap.add_argument("--png", action="store_true", help="Also render @2x PNG previews via Playwright")
    ap.add_argument("--use-structurizr-cli", action="store_true",
                    help="Also validate with the Structurizr CLI in Docker and check the Python parser against its JSON export")
    args = ap.parse_args()

    rc, _ = run_render(args.dsl, args.out, args.spec, export_png=args.png, use_structurizr_cli=args.use_structurizr_cli)
    sys.exit(rc)


if __name__ == "__main__":
    main()
