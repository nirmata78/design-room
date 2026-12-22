"""audit.py — which solutions are behind the skill, and by how much (issue #21). Stdlib only; read-only on solutions/.

Every capability in VERSION.json has exactly one detector here and one `### <ID>` recipe in MIGRATIONS.md
(tests/test_version_sync.py keeps the three in step). A detector returns None when the solution has the capability, else
one sentence saying what is missing. The worst failing tier wins:

    RECUT_AUTHOR  >  PATCH_AUTHOR  >  RENDER_ONLY (no AI: batch / refresh-assets)  >  UP_TO_DATE

R01–R03 compare the hashes in video/publish/build.json. Without a receipt they check that the outputs exist and, for the
MP4, that it is not older than the sources. "Older" uses the last commit time of a clean tracked file (a checkout resets
mtimes) and the mtime of a modified or untracked one.
"""
from __future__ import annotations

import ast, functools, json, pathlib, re, subprocess, time

import build_state as bs
import meta_check
import paths
import publish_kit
import sheet
import social_card

TIERS = ("UP_TO_DATE", "RENDER_ONLY", "PATCH_AUTHOR", "RECUT_AUTHOR")          # best to worst
TIER_OF = {"render": "RENDER_ONLY", "patch": "PATCH_AUTHOR", "recut": "RECUT_AUTHOR"}
ERA_ORDER = ("derivation-first", "6ch-c4", "10ch-legacy", "mock-legacy")
YOUTUBE = ("unpublished", "current", "stale_minor", "stale_major")
MAJOR_LINE_SHARE = 0.05
GIF_MAX = social_card.GIF_MAX
OUTLINE_SECTIONS = ("Causal chain", "3.1 Journeys", "3.2 Entities", "3.3 Physical", "Runner-ups")
DETECTORS: dict = {}


def detector(cid):
    def add(fn):
        DETECTORS[cid] = fn
        return fn
    return add


# ── file times ─────────────────────────────────────────────────────────────────────────────────────────────────────
class Times:
    def __init__(self, root: pathlib.Path):
        self.root, self.commit, self.dirty = root.resolve(), {}, set()
        if not (self.root / ".git").exists():
            return
        git = lambda *a: subprocess.run(["git", "--no-optional-locks", "-C", str(self.root), *a], capture_output=True,
                                        text=True).stdout
        stamp = 0
        for line in git("log", "--format=@%ct", "--name-only", "--no-renames", "--", "solutions").splitlines():
            if line.startswith("@"):
                stamp = int(line[1:])
            elif line:
                self.commit.setdefault(line, stamp)           # newest first
        entries = git("status", "--porcelain", "-z", "--untracked-files=all", "--no-renames", "--", "solutions").split("\0")
        self.dirty = {e[3:] for e in entries if len(e) > 3}

    def changed_at(self, p: pathlib.Path) -> float:
        try:
            r = p.resolve().relative_to(self.root).as_posix()
        except ValueError:
            return p.stat().st_mtime
        if r in self.commit and r not in self.dirty:
            return self.commit[r]
        return p.stat().st_mtime


class Context:
    """What the detectors read about one solution, parsed at most once."""

    def __init__(self, sol: pathlib.Path, root: pathlib.Path, hasher: bs.Hasher, times: Times):
        self.sol, self.root, self.hasher, self.times = sol, root, hasher, times
        self.video = sol / "video"
        self.sid = bs.solution_id(sol)
        self.receipt = bs.read(sol)
        self._hashes: dict = {}

    def hash(self, name):
        if name not in self._hashes:
            self._hashes[name] = self.hasher.one(self.sol, name)
        return self._hashes[name]

    def text(self, rel):
        try:
            return (self.sol / rel).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return ""

    def json(self, rel):
        try:
            return json.loads(self.text(rel))
        except ValueError:
            return None

    @functools.cached_property
    def meta(self):
        return bs.meta_values(self.sol)

    @functools.cached_property
    def trees(self):
        return {p.name: t for p in sorted((self.video / "src").glob("*.py")) if (t := bs.parse_py(p))}

    @functools.cached_property
    def calls(self):
        return [(f, c) for f, t in self.trees.items() for c in bs.calls(t)]

    def called(self, name):
        return [c for _, c in self.calls if bs.call_name(c) == name]

    @functools.cached_property
    def diagrams(self):
        return self.text("video/diagrams.py")

    @functools.cached_property
    def src_strings(self):
        return {f: [n.value for n in bs.nodes(t)[ast.Constant] if isinstance(n.value, str)] for f, t in self.trees.items()}

    @functools.cached_property
    def views(self):
        v = self.json("views.json")
        return v.get("views", {}) if isinstance(v, dict) else {}

    @functools.cached_property
    def stem(self):
        m = re.search(r"stem=['\"]([^'\"]+)", self.text("video/src/gen.py"))
        if m:
            return m.group(1)
        meta = self.json("video/publish/meta.json")
        return str((meta or {}).get("mp4", "reference.mp4")).removesuffix(".mp4")

    @functools.cached_property
    def era(self):
        if not (self.video / "src/gen.py").exists():
            return "mock-legacy"
        if (self.video / "src/dsl.py").exists() or not (self.sol / "workspace.dsl").exists():
            return "10ch-legacy"
        return "derivation-first" if is_spec3(self.meta) else "6ch-c4"


def is_spec3(meta: dict) -> bool:
    v = meta.get("spec_version", "")
    return meta.get("format") == "derivation-first" or bool(v and tuple(map(int, re.findall(r"\d+", v)[:2])) >= (3, 0))


def kwarg(c: ast.Call, name):
    return next((k.value for k in c.keywords if k.arg == name), None)


def is_true(node):
    return isinstance(node, ast.Constant) and node.value is True


# ── C01–C14: authored capabilities ─────────────────────────────────────────────────────────────────────────────────
@detector("C01_SIX_CHAPTER_WORKSPACE")
def c01(x):
    need = ["workspace.dsl", "views.json", "stack.json", "video/OUTLINE.md", "video/src/gen.py"]
    missing = [r for r in need if not (x.sol / r).exists()]
    legacy = [r for r in ("video/src/dsl.py", "video/src/stack.py", "video/diagrams") if (x.sol / r).exists()]
    if missing or legacy:
        return "; ".join(p for p in (missing and "missing " + ", ".join(missing), legacy and "legacy " + ", ".join(legacy)) if p)
    if not re.search(r"^\s*import\b.*\bdsl\b|^\s*from dsl import", x.text("video/src/gen.py"), flags=re.M):
        return "video/src/gen.py does not import the kit's dsl.py"


@detector("C02_DERIVATION_SPEC_OPT_IN")
def c02(x):
    outline = x.text("video/OUTLINE.md")
    bad = []
    if not re.search(r"Format:\s*derivation-first", outline):
        bad.append("OUTLINE.md does not declare 'Format: derivation-first'")
    missing = [s for s in OUTLINE_SECTIONS if s.lower() not in outline.lower()]
    if missing:
        bad.append("OUTLINE.md lacks sections " + ", ".join(missing))
    if not is_spec3(x.meta):
        bad.append("gen.py sets neither spec_version >= 3.0 nor format='derivation-first'")
    return "; ".join(bad) or None


@detector("C03_CAUSAL_ESTIMATES")
def c03(x):
    est = x.called("estimate")
    rows = [c for c in x.called("dict") if kwarg(c, "kind") is not None]          # brief() rows: dict(number=…, kind=…)
    kinds = {bs.text_of(kwarg(c, "kind")) for c in est + rows if kwarg(c, "kind") is not None}
    bad = []
    if x.called("brief"):                                                          # spec 3.1: deciding numbers + brief (C15)
        if not 1 <= len(est) <= 3:
            bad.append(f"{len(est)} estimate() calls (spec 3.1: 1–2 deciding, at most one more)")
    elif not 5 <= len(est) <= 7:
        bad.append(f"{len(est)} estimate() calls (need 5–7, or the spec-3.1 form: derive() + estimate(deciding=True) + brief())")
    if "budget" not in kinds:
        bad.append("no estimate(kind='budget') or brief row with kind='budget'")
    if any(is_true(kwarg(c, "race")) for c in x.called("challenge")) and "contention" not in kinds:
        bad.append("a challenge has race=True but no estimate or brief row with kind='contention'")
    return "; ".join(bad) or None


@detector("C04_JOURNEY_API_BUILD")
def c04(x):
    missing = [f"{n}()" for n in ("api_build", "frs") if not x.called(n)]
    if missing:
        return "no " + " or ".join(missing) + " in video/src"


@detector("C05_CONCEPTUAL_AND_STAGED_ERD")
def c05(x):
    bad = [m for m, rx in (("a conceptual erdsvg.Chen model", r"\bChen\("), ("a staged erdsvg.ERD(stages=…)", r"\bstages\s*="))
           if not re.search(rx, x.diagrams)]
    if bad:
        return "video/diagrams.py lacks " + " and ".join(bad)


@detector("C06_CRUX_RUNNER_UPS")
def c06(x):
    bad = []
    if not any(is_true(kwarg(c, "crux")) for c in x.called("challenge")):
        bad.append("no challenge(crux=True)")
    if not x.called("runner_up"):
        bad.append("no runner_up() deep dive")
    ch = (x.json("stack.json") or {}).get("challenges") or {}
    ru = [r for v in (ch.values() if isinstance(ch, dict) else []) if isinstance(v, dict) for r in v.get("runner_ups") or []]
    if not ru:
        bad.append("stack.json has no runner_ups")
    for r in ru:
        lacking = [k for k in ("how_seq", "breaks_seq", "number_ref", "view") if not r.get(k)]
        if lacking:
            bad.append(f"runner-up {r.get('id')} lacks {', '.join(lacking)}")
        elif not (x.views.get(r["view"]) or {}).get("from"):
            bad.append(f"runner-up {r.get('id')}: views.json {r['view']!r} is not derived with 'from'")
    return "; ".join(bad) or None


@detector("C07_SEQUENCES_FOR_EXCHANGES")
def c07(x):
    if "seqsvg" not in x.diagrams:
        return "video/diagrams.py draws no seqsvg sequence"
    bare = [f"{f}:{c.lineno}" for f, c in x.calls if bs.call_name(c) == "trace" and not bs.text_of(kwarg(c, "why_table") or ast.Constant(""))]
    if bare:
        return "trace() without why_table at " + ", ".join(bare[:6])


@detector("C08_BEFORE_YOU_WATCH_PRIMER")
def c08(x):
    if not any("before you watch" in s.lower() for f, ss in x.src_strings.items() if f.startswith("ch") for s in ss):
        return "chapter 1 has no 'Before you watch' slide"


def component_views(x):
    return set(re.findall(r'^\s*component\s+\S+\s+"([\w-]+)"', x.text("workspace.dsl"), flags=re.M))


@detector("C09_RECAP_COMPONENT_BADGES")
def c09(x):
    comps = component_views(x)
    if not (x.sol / "workspace.dsl").exists() or not x.views:
        return "no C4 workspace and views.json to recap"
    source = lambda n: (x.views.get(n) or {}).get("from") or n
    used = {source(s) for f, ss in x.src_strings.items() if f.startswith("ch4") for s in ss if s in x.views or s in comps} & comps
    recap = {source(n) for n, v in x.views.items() if n.startswith("recap") and isinstance(v, dict) and v.get("badges")}
    missing = sorted(used - recap)
    if missing:
        return "no badged recap view for " + ", ".join(missing)


@functools.lru_cache(maxsize=None)
def _sheet(sol: pathlib.Path, mtime: int):
    return sheet.load(sol)


def sheet_report(x):
    f = x.sol / "sheet.json"
    return _sheet(x.sol, f.stat().st_mtime_ns if f.exists() else 0)


RECALL = re.compile(r"'ask'|'traps'|'back\.ops'|'crux'|crux\.")


@detector("C10_SHEET_CORE")
def c10(x):
    if not (x.sol / "sheet.json").exists():
        return "sheet.json is missing"
    errs = [e for e in sheet_report(x)[1] if not RECALL.search(e)]
    if errs:
        return "; ".join(errs[:4])


@detector("C11_SHEET_V2_RECALL_OPS")
def c11(x):
    if not (x.sol / "sheet.json").exists():
        return "sheet.json is missing"
    d, errs, warns = sheet_report(x)
    if d is None:
        return errs[0]
    bad = [m for m in errs + warns if RECALL.search(m)]
    if bad:
        keys = [k for k in ("ask", "traps", "crux") if k not in d] + ([] if (d.get("back") or {}).get("ops") else ["back.ops"])
        return "sheet.json missing: " + ", ".join(keys) if keys else "; ".join(bad[:3])


@detector("C12_SOCIAL_CARD_SPEC")
def c12(x):
    if not (x.sol / "social.json").exists():
        return "social.json is missing"
    try:
        d, _, errs = social_card.load(x.sol)
    except (ValueError, KeyError, TypeError, AttributeError) as ex:
        return f"social.json does not load: {ex}"
    schema = json.loads((paths.SKILL / "schemas/social-card.schema.json").read_text(encoding="utf-8"))
    errs += [f"social.json: '{k}' is missing" for k in schema.get("required", []) if k not in d and not any(f"'{k}'" in e for e in errs)]
    dsl_text = x.text("workspace.dsl")
    ids = set(re.findall(r"^\s*([\w]+)\s*=\s*\w+", dsl_text, flags=re.M))
    rels = set(re.findall(r"^\s*([\w.]+)\s*->\s*([\w.]+)", dsl_text, flags=re.M))
    pairs = {(a.split(".")[-1], b.split(".")[-1]) for a, b in rels}
    legs = [l for p in ("write", "read") for l in ((d.get("paths") or {}).get(p) or {}).get("legs", [])]
    crux = d.get("crux") or {}
    for leg in legs + list(crux.get("edges") or []):
        m = re.fullmatch(r"\s*([\w.]+)\s*->\s*([\w.]+)\s*", str(leg if not isinstance(leg, list) else leg[0]))
        ends = m and (m[1].split(".")[-1], m[2].split(".")[-1])
        if ends and ends not in pairs and ends[::-1] not in pairs:          # a leg runs the way the data moves
            errs.append(f"social.json: {m[1]}->{m[2]} is not a relationship in workspace.dsl")
    errs += [f"social.json: crux element {el!r} is not in workspace.dsl" for el in crux.get("elements") or []
             if str(el).split(".")[-1] not in ids]
    if errs:
        return "; ".join(errs[:4])


@detector("C13_PUBLISH_META_CLEAN")
def c13(x):
    p = x.video / "publish/meta.json"
    if not p.exists():
        return "video/publish/meta.json is missing"
    m = x.json("video/publish/meta.json")
    if not isinstance(m, dict):
        return "meta.json is not a JSON object"
    errs = meta_check.shape_errors(m)
    if not errs:
        if m["mp4"] != f"{x.stem}.mp4":
            errs.append(f"meta.json mp4 is {m['mp4']!r}, the build writes '{x.stem}.mp4'")
        try:                                                    # the description needs the real chapters: left to meta-check
            c = publish_kit.compose(m, [], meta_check.WORST_MINUTES * 60, 999)
            errs += [e for e in c["errors"] if not e.startswith("YouTube description:")]
        except (KeyError, TypeError, IndexError, AttributeError) as ex:
            errs.append(f"meta.json has the wrong shape: {ex}")
        errs += meta_check.published_errors(m)
        say = x.meta.get("say", "")
        if say:
            # without the generated script, any slide source string counts as use: the exact check is the meta-check gate
            corpus = [s for f, ss in x.src_strings.items() if f != "gen.py" for s in ss] + bs.narration(x.sol)["lines"]
            e, w, _ = meta_check.check_say(say.split(), corpus)
            errs += e + w
    if (m.get("linkedin") or {}).get("document") if isinstance(m.get("linkedin"), dict) else None:
        errs.append("retired linkedin.document.pdf is still in meta.json")
    if errs:
        return "; ".join(errs[:4])


INDEXES = ("Question-Bank.md", "solutions/README.md", "solutions/VIDEOS.md")


def index_text(root, rel):
    try:
        return (root / rel).read_text(encoding="utf-8")
    except OSError:
        return ""


@detector("C14_SHARED_INDEX_SYNC")
def c14(x):
    design = re.compile(re.escape(x.sol.name) + r"/" + x.sid + r"_\w+_Reference_Design\.md")
    stale = re.compile(r"\]\((?:solutions/)?(" + x.sid + r"-[\w-]+\.md)\)")
    bad = []
    for rel in INDEXES:
        t = index_text(x.root, rel)
        if not design.search(t):
            bad.append(f"{rel} has no link to {x.sol.name}/{x.sid}_…_Reference_Design.md")
        hits = sorted(set(stale.findall(t)))
        if hits:
            bad.append(f"{rel} still links {', '.join(hits)}")
    return "; ".join(bad) or None


# ── C15–C19: spec 3.1 (2026-12-21, SD-102 review) ─────────────────────────────────────────────────────────────────
@detector("C15_DECIDING_NUMBERS")
def c15(x):
    der, est, brief = x.called("derive"), x.called("estimate"), x.called("brief")
    deciding = [c for c in est if is_true(kwarg(c, "deciding"))]
    bad = []
    if not 1 <= len(der) <= 2:
        bad.append(f"{len(der)} derive() slides (need 1–2: the numbers that decide the design, with LaTeX equations)")
    if not 1 <= len(deciding) <= 2:
        bad.append(f"{len(deciding)} estimate(deciding=True) (need 1–2)")
    if not brief:
        bad.append("no brief() table for the other numbers")
    return "; ".join(bad) or None


@detector("C16_FORMAL_API_SPEC")
def c16(x):
    files = {f for f, c in x.calls if bs.call_name(c) == "spec"}
    bad = []
    if "ch3.py" not in files:
        bad.append("no spec() in ch3.py (OpenAPI / AsyncAPI / protobuf after the field-by-field build)")
    if not x.called("wire"):
        bad.append("no wire() request/response pair")
    return "; ".join(bad) or None


STATE_SAVE = re.compile(r"""\.save\(\s*OUT\s*/\s*f?["'](state-[\w-]+)\.svg""")
UNFINISHED = re.compile(r"not (?:the )?final|arrive[s]? (?:later|in)|isn't here|is not here|comes? later", re.I)


@detector("C17_LIFECYCLE_EVOLVES")
def c17(x):
    names = set(STATE_SAVE.findall(x.diagrams))
    if not names:
        return None
    staged = bool(re.search(r"States\((?:[^()]|\([^()]*\))*\bstages\s*=", x.diagrams))   # box=(…) nests one level
    ch3 = " ".join(x.src_strings.get("ch3.py", []))
    recap = " ".join(x.src_strings.get("ch5_6.py", []))
    shown3 = [n for n in names if n in ch3]
    if shown3 and UNFINISHED.search(ch3) and not staged:
        return ("chapter 3 says its lifecycle is not final, but no States(..., stages=…) shows it grow; stage it, show each "
                "addition as a delta, and the final machine in the recap")
    if staged and not any(n in recap for n in names):
        return "a staged lifecycle is never shown final in the recap (save(..., reveal='none') on a chapter-6 slide)"


@detector("C18_MATURE_V1_THREE_CHALLENGES")
def c18(x):
    totals = {bs.text_of(c.args[1]) for c in x.called("challenge") if len(c.args) > 1}
    n = len(x.called("challenge"))
    if not 3 <= n <= 4:
        return f"{n} challenges (spec 3.1: a mature V1 and 3–4 challenges)"
    if totals - {str(n), "T", None}:
        return f"challenge() totals {sorted(t for t in totals if t)} disagree with {n} challenges"


LOGISH = re.compile(r"\bKafka\b|Kinesis|Pub/?Sub|Pulsar|Event Hubs|\bqueue\b|change log|\bstream\b", re.I)


@detector("C19_LOG_TOPOLOGY")
def c19(x):
    st = x.json("stack.json") or {}
    logs = [s for s in st.get("stack", []) if isinstance(s, dict) and LOGISH.search(str(s.get("pick", "")) + " " + str(s.get("heading", "")))]
    bad = [s.get("id", "?") for s in logs if not all(k in (s.get("topology") or {}) for k in ("topics", "key_why", "partitions_why"))]
    if bad:
        return "stack.json: " + ", ".join(bad) + " has no topology (topics, key_why, partitions_why, keys_rejected)"
    if logs and not x.called("topology"):
        return "no slide from ST.topology(id): the log's topics, key, partitions and consumers"


# ── R01–R03: tracked outputs and the render ────────────────────────────────────────────────────────────────────────
def r01_stale(x) -> dict:
    """{stage: why} for the tracked Phase-1 outputs."""
    out = {}
    hashes = (x.receipt or {}).get("hashes", {})
    checks = [("diagrams", "c4", bool(list((x.video / "svg").glob("*.svg"))), "video/svg/ is empty"),
              ("markdown", "deck_md", bool(list(x.sol.glob("SD-*_Reference_Design.md"))), "SD-*_Reference_Design.md is missing"),
              ("sheet", "sheet", not (x.sol / "sheet.json").exists() or all(
                  (x.video / "publish" / f).exists() for f in ("recap-sheet.png", "recap-sheet-back.png")), "recap sheet PNGs are missing")]
    for stage, key, exists, why in checks:
        if not exists:
            out[stage] = why
        elif key in hashes and hashes[key] != x.hash(key):
            out[stage] = f"sources or kit changed since it was built ({key} hash)"
    return out


@detector("R01_PHASE1_ARTIFACTS_FRESH")
def r01(x):
    s = r01_stale(x)
    if s:
        return "; ".join(f"{k}: {v}" for k, v in s.items())


@detector("R02_SOCIAL_GIF_FRESH")
def r02(x):
    if not (x.sol / "social.json").exists():
        return None                                             # nothing to render yet: C12 reports it
    gif = x.video / "publish/social-card.gif"
    if not gif.exists():
        return "video/publish/social-card.gif is missing"
    if gif.stat().st_size >= GIF_MAX:
        return f"social-card.gif is {gif.stat().st_size / 1e6:.1f} MB (limit 8 MB)"
    r = (x.receipt or {}).get("social_gif")
    if r and (r.get("social_hash") != x.hash("social") or r.get("engine_version") != bs.versions()["engine_version"]):
        return "social-card.gif is older than social.json, the views or social_card.py"


def mp4_files(x):
    return x.video / f"{x.stem}.mp4", sorted(p for p in x.video.glob("*.mp4") if p.name != f"{x.stem}.mp4")


def mp4_older_than_sources(x, mp4):
    newer = [p for p in bs.source_files(x.sol) if x.times.changed_at(p) > mp4.stat().st_mtime]
    if newer:
        return f"{mp4.name} is older than {', '.join(p.relative_to(x.sol).as_posix() for p in newer[:3])}"


@detector("R03_VIDEO_RENDER_FRESH")
def r03(x):
    mp4, stray = mp4_files(x)
    v = (x.receipt or {}).get("video")
    bad = []
    if v:
        for key, name in (("narration_hash", "narration"), ("visual_hash", "visual"), ("kit_video_hash", "kit_video")):
            if v.get(key) != x.hash(name):
                bad.append(f"{name} changed since the render of {v.get('rendered_at')}")
    elif not mp4.exists():
        bad.append(f"no render receipt and no local {mp4.name}")
    elif why := mp4_older_than_sources(x, mp4):
        bad.append(why + " (no render receipt)")
    if mp4.exists() and stray:
        bad.append("stray MP4 beside it: " + ", ".join(p.name for p in stray))
    return "; ".join(bad) or None


# ── YouTube lifecycle ──────────────────────────────────────────────────────────────────────────────────────────────
def copy_hash(meta: dict) -> str:
    """The text and thumbnail a viewer sees on the page: a change is an in-place edit in YouTube Studio."""
    y = meta.get("youtube") or {}
    seen = {k: y.get(k) for k in ("title", "description_top", "description_bottom", "tags")}
    seen["thumbnail"] = meta.get("thumbnail")
    return bs.digest([("copy", json.dumps(seen, sort_keys=True, ensure_ascii=False).encode())])


def published_of(meta) -> dict | None:
    if not isinstance(meta, dict):
        return None
    p = (meta.get("youtube") or {}).get("published") if isinstance(meta.get("youtube"), dict) else None
    if isinstance(p, dict) and p.get("url"):
        return p
    return {"url": meta["youtube_url"], "unrecorded": True} if meta.get("youtube_url") else None


def youtube_status(x, tier: str) -> tuple[str, str]:
    meta = x.json("video/publish/meta.json")
    p = published_of(meta)
    if not p:
        return "unpublished", ""
    if p.get("unrecorded"):
        return "stale_minor", "uploaded before record-upload existed: run record-upload with this URL to start tracking it"
    if p.get("reupload_needed"):
        return "stale_major", "meta.json says reupload_needed"
    if tier == "RECUT_AUTHOR":
        return "stale_major", "the solution needs a re-cut"
    minor = []
    if p.get("narration_hash") != x.hash("narration"):
        snap = (x.receipt or {}).get("uploaded") or {}
        if snap.get("narration_hash") != p.get("narration_hash"):
            return "stale_major", "the narration changed and there is no snapshot of the uploaded script to measure how much"
        n = bs.narration(x.sol)
        old, new = set(snap.get("narration_lines", [])), set(bs.line_hashes(n["lines"]))
        share = max(len(old - new), len(new - old)) / max(len(old), 1)
        if snap.get("narration_chapters") != n["chapters"]:
            return "stale_major", "chapters changed since the upload"
        if share > MAJOR_LINE_SHARE:
            return "stale_major", f"{share:.0%} of the spoken lines changed since the upload"
        minor.append(f"a small narration or pronunciation change ({share:.1%} of lines)")
    if p.get("visual_hash") != x.hash("visual"):
        minor.append("the slides or theme changed")
    if p.get("engine_version") != bs.versions()["engine_version"]:
        minor.append("the engine version changed")
    if p.get("copy_hash") and p["copy_hash"] != copy_hash(meta):
        minor.append("title, description, tags or thumbnail changed")
    return ("stale_minor", "; ".join(minor)) if minor else ("current", "")


def youtube_action(sid, status, ready) -> str:
    if status == "unpublished":
        return (("" if ready else "Render the MP4 first (batch), then ") +
                f"upload the MP4 + .srt + thumbnail.png to the playlist, then run record-upload {sid} --youtube-url <URL>")
    if status == "stale_major":
        return ("Re-render, upload as a new video with a clean title (no v1/v2), put it in the old video's playlist slot and "
                "remove the old one, set the old one Unlisted with 'Updated walkthrough: <NEW_URL> · Playlist: <PLAYLIST_URL>', "
                f"then record-upload {sid} --youtube-url <NEW_URL> --disposition unlisted_redirect")
    if status == "stale_minor":
        return "Keep the live URL; do not re-upload. Update .srt, thumbnail or description in YouTube Studio if they changed"
    return ""


# ── recipes ────────────────────────────────────────────────────────────────────────────────────────────────────────
def recipes() -> dict:
    text = (paths.SKILL / "MIGRATIONS.md").read_text(encoding="utf-8")
    found = {}
    for m in re.finditer(r"^### ([CR]\d\d_[A-Z0-9_]+)\s*\n(.*?)(?=^##\s|^### |\Z)", text, flags=re.M | re.S):
        found[m.group(1)] = m.group(2).strip()
    return found


# ── the audit ──────────────────────────────────────────────────────────────────────────────────────────────────────
def solution_dirs(root: pathlib.Path) -> list[pathlib.Path]:
    key = lambda p: (int(re.search(r"\d+", p.name).group()), p.name)
    return sorted((p.resolve() for p in (root / "solutions").glob("SD-*") if p.is_dir()), key=key)


def audit_solution(sol: pathlib.Path, root: pathlib.Path | None = None, hasher=None, times=None, isolated=False,
                   with_recipes=False) -> dict:
    root = (root or sol.parents[1]).resolve()
    sol = sol.resolve()
    x = Context(sol, root, hasher or bs.Hasher(), times or Times(root))
    registry = bs.versions()["capabilities"]
    book = recipes() if with_recipes else {}
    passed, failing = [], []
    for cid, cap in registry.items():
        if isolated and cid == "C14_SHARED_INDEX_SYNC":
            continue
        detail = DETECTORS[cid](x)
        if detail is None:
            passed.append(cid)
            continue
        f = dict(id=cid, tier=cap["tier"], affects=cap["affects"], files_touched=cap["files_touched"], detail=detail)
        if with_recipes:
            f["recipe"] = book.get(cid, "")
        failing.append(f)
    tier = max((TIER_OF[f["tier"]] for f in failing), key=TIERS.index, default="UP_TO_DATE")
    ids = {f["id"] for f in failing}
    stale = (list(r01_stale(x)) if "R01_PHASE1_ARTIFACTS_FRESH" in ids else []) + \
            (["social"] if "R02_SOCIAL_GIF_FRESH" in ids else []) + (["video"] if "R03_VIDEO_RENDER_FRESH" in ids else [])
    status, why = youtube_status(x, tier)
    mp4, _ = mp4_files(x)
    v = (x.receipt or {}).get("video")
    ready = mp4.exists() and "R03_VIDEO_RENDER_FRESH" not in ids and (not v or v.get("bytes") == mp4.stat().st_size)
    if tier in ("PATCH_AUTHOR", "RECUT_AUTHOR"):
        nxt = f"/reference-solution upgrade {x.sid}"
    elif tier == "RENDER_ONLY":
        r = "python3 .claude/skills/reference-solution/scripts/ref_solution.py"
        nxt = " && ".join(([f"{r} refresh-assets {x.sid}"] if set(stale) - {"video"} else []) +
                          ([f"{r} batch {x.sid}"] if "video" in stale else []))
    else:
        nxt = ""
    return dict(id=x.sid, solution=sol.name, era=x.era, stamped_spec_version=(x.receipt or {}).get("spec_version"), tier=tier,
                passed_capabilities=passed, failing_capabilities=failing, stale_render_targets=stale,
                receipt_missing=x.receipt is None, youtube_status=status, youtube_detail=why, ready_to_upload=ready,
                youtube_action=youtube_action(x.sid, status, ready), next_command=nxt)


def audit(sols: list[pathlib.Path] | None = None, root: pathlib.Path | None = None, isolated=False, with_recipes=False) -> dict:
    root = (root or paths.REPO).resolve()
    t0, h, times = time.time(), bs.Hasher(), Times(root)
    rows = [audit_solution(s, root, h, times, isolated, with_recipes) for s in (sols or solution_dirs(root))]
    v = bs.versions()
    return dict(status="ok", stage="audit", target_spec_version=v["spec_version"], target_engine_version=v["engine_version"],
                counts=counts(rows), youtube_actions=[dict(id=r["id"], youtube_status=r["youtube_status"],
                                                           ready_to_upload=r["ready_to_upload"], action=r["youtube_action"])
                                                      for r in rows if r["youtube_action"]],
                solutions=rows, seconds=round(time.time() - t0, 2))


def counts(rows):
    return dict(total=len(rows), by_tier={t: sum(r["tier"] == t for r in rows) for t in TIERS},
                by_youtube={s: sum(r["youtube_status"] == s for r in rows) for s in YOUTUBE})


def table(report: dict, youtube=False) -> str:
    head = ["id", "era", "tier", "youtube"] + (["ready", "why / action"] if youtube else ["failing", "stale", "receipt"])
    body = []
    for r in report["solutions"]:
        row = [r["id"], r["era"], r["tier"], r["youtube_status"]]
        if youtube:
            row += ["yes" if r["ready_to_upload"] else "no", (r["youtube_detail"] or r["youtube_action"])[:70]]
        else:
            f = [c["id"].split("_")[0] for c in r["failing_capabilities"]]
            row += [" ".join(f) if len(f) <= 7 else f"{' '.join(f[:6])} +{len(f) - 6}", " ".join(r["stale_render_targets"]),
                    "none" if r["receipt_missing"] else "yes"]
        body.append(row)
    w = [max(len(str(x[i])) for x in [head, *body]) for i in range(len(head))]
    fmt = lambda c: "  ".join(str(v).ljust(w[i]) for i, v in enumerate(c)).rstrip()
    c = report["counts"]
    tail = " · ".join(f"{k} {v}" for k, v in c["by_tier"].items()) + "\nYouTube: " + " · ".join(f"{k} {v}" for k, v in c["by_youtube"].items())
    return "\n".join([fmt(head), fmt(["-" * n for n in w]), *map(fmt, body), "", f"{c['total']} solutions · {tail}"])
