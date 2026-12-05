"""build_state.py — the tracked build receipt of a solution, video/publish/build.json (issue #21). Stdlib only.

Each subsystem has a 12-hex SHA-256 over its exact inputs (the solution's sources plus the kit files that turn them into
output), so `audit` can say which deterministic stage is stale. The MP4 is gitignored, so the receipt of the last render
is what makes video freshness visible in git, on every machine.

    c4         workspace.dsl, views.json, the c4-diagrams renderer
    deck_md    c4 + video/diagrams.py, stack.json, video/src/*.py and the kit's slide / diagram / Markdown modules
    sheet      c4 + sheet.json, stack.json, video/diagrams.py, kit/sheet.py
    social     c4 + social.json, sheet.json, kit/social_card.py
    narration  spoken lines with their reveal and pause structure, chapter headings, META voices and say, the course say.py,
               the strings of stack.json — read from the sources with `ast`, so nothing is generated or written
    visual     the slide sources (deck_md) + the video and deck CSS, the slide renderer and the Google theme
    kit_video  the video builder and its pools + engine_version
"""
from __future__ import annotations

import ast, functools, hashlib, json, os, pathlib, re

import paths

VERSION_FILE = paths.SKILL / "VERSION.json"
SUBSYSTEMS = ("c4", "deck_md", "sheet", "social", "narration", "visual", "kit_video")
DECK_KIT = ("dsl.py", "stack.py", "seqsvg.py", "erdsvg.py", "statesvg.py", "figsvg.py", "gtheme.py", "textforms.py", "md_github.py")
VISUAL_KIT = ("video.css", "deck.css", "render_slides.py")
VIDEO_KIT = ("build_video.py", "tts_cached.py", "media_pool.py", "frames_pool.py")
SPOKEN = re.compile(r"^(?:\[\+[\d*]*\]\s*)*[A-Z]: ")
MARKER = re.compile(r"^\[(?:\+[\d*]*|pause:[^\]]*)\]$")


def versions() -> dict:
    return json.loads(VERSION_FILE.read_text(encoding="utf-8"))


def receipt_path(sol: pathlib.Path) -> pathlib.Path:
    return sol / "video" / "publish" / "build.json"


def read(sol: pathlib.Path) -> dict | None:
    try:
        d = json.loads(receipt_path(sol).read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def solution_id(sol: pathlib.Path) -> str:
    m = re.match(r"SD-\d+", sol.name)
    return m.group(0) if m else sol.name


def update(sol: pathlib.Path, **sections) -> dict:
    """Merge sections into build.json and replace the file atomically; an unchanged receipt is not rewritten. "hashes" is
    merged key by key (a stage only vouches for what it built); every other section is replaced whole."""
    old = read(sol) or {}
    new = json.loads(json.dumps(old))
    v = versions()
    new.update(solution_id=solution_id(sol), spec_version=spec_version_of(sol), engine_version=v["engine_version"])
    for k, val in sections.items():
        if k == "hashes":
            new.setdefault("hashes", {}).update(val)
        elif val is not None:
            new[k] = val
    if new != old:
        p = receipt_path(sol)
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(f".build.{os.getpid()}.json")
        tmp.write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        tmp.replace(p)
    return new


# ── hashing ────────────────────────────────────────────────────────────────────────────────────────────────────────
def digest(items: list[tuple[str, bytes]]) -> str:
    h = hashlib.sha256()
    for tag, data in sorted(items):
        h.update(tag.encode() + b"\0" + str(len(data)).encode() + b"\0" + data)
    return h.hexdigest()[:12]


def norm(p: pathlib.Path) -> bytes:
    """Line endings and trailing blanks do not make a different build."""
    try:
        data = p.read_bytes()
    except OSError:
        return b"<missing>"
    return b"\n".join(l.rstrip() for l in data.replace(b"\r\n", b"\n").split(b"\n")).rstrip(b"\n")


def source_files(sol: pathlib.Path) -> list[pathlib.Path]:
    """The authored sources of the video: what a render must not be older than."""
    v = sol / "video"
    found = [sol / "workspace.dsl", sol / "views.json", sol / "stack.json", v / "diagrams.py", *sorted((v / "src").glob("*.py"))]
    if not (v / "src/gen.py").exists():                       # a pre-gen.py mock round: the script and the slides are sources
        found += sorted(v.glob("*.script.md")) + sorted(v.glob("video-slides.html"))
    return [p for p in found if p.is_file()]


class Hasher:
    """Hashes of one or many solutions; the kit files are read once."""

    def __init__(self):
        self._shared: dict = {}

    def shared(self, tag: str, p: pathlib.Path) -> tuple[str, bytes]:
        if tag not in self._shared:
            self._shared[tag] = norm(p)
        return tag, self._shared[tag]

    def kit(self, *names):
        return [self.shared(f"kit/{n}", paths.KIT / n) for n in names]

    def c4_items(self, sol):
        c4 = paths.c4_skill_dir() / "scripts"
        return [("workspace.dsl", norm(sol / "workspace.dsl")), ("views.json", norm(sol / "views.json")),
                self.shared("c4/c4draw.py", c4 / "c4draw.py"), self.shared("c4/render_c4.py", c4 / "render_c4.py")]

    def local(self, sol, *rels):
        return [(r, norm(sol / r)) for r in rels]

    def deck_items(self, sol):
        v = sol / "video"
        src = [(f"video/src/{p.name}", norm(p)) for p in sorted((v / "src").glob("*.py"))]
        if not (v / "src/gen.py").exists():
            src += [(f"video/{p.name}", norm(p)) for p in source_files(sol) if p.parent == v]
        return self.c4_items(sol) + self.local(sol, "video/diagrams.py", "stack.json") + src + self.kit(*DECK_KIT)

    def one(self, sol: pathlib.Path, name: str) -> str:
        if name == "c4":
            items = self.c4_items(sol)
        elif name == "deck_md":
            items = self.deck_items(sol)
        elif name == "sheet":
            items = self.c4_items(sol) + self.local(sol, "sheet.json", "stack.json", "video/diagrams.py") + self.kit("sheet.py")
        elif name == "social":
            items = self.c4_items(sol) + self.local(sol, "social.json", "sheet.json") + self.kit("social_card.py")
        elif name == "visual":
            items = self.deck_items(sol) + self.kit(*VISUAL_KIT) + [
                self.shared("pdf-kit/google-theme.css", paths.PDFKIT / "google-theme.css")]
        elif name == "kit_video":
            items = self.kit(*VIDEO_KIT) + [("engine_version", versions()["engine_version"].encode())]
        elif name == "narration":
            n = narration(sol)
            body = json.dumps([n["structure"], n["chapters"], n["voices"], n["say"]], ensure_ascii=False)
            items = [("narration", body.encode()), self.shared("theory/video/say.py", paths.THEORY_VIDEO / "say.py")]
        else:
            raise KeyError(name)
        return digest(items)

    def all(self, sol, names=SUBSYSTEMS) -> dict:
        return {n: self.one(sol, n) for n in names}


# ── the narration, read statically ─────────────────────────────────────────────────────────────────────────────────
@functools.lru_cache(maxsize=None)
def _parse(p: pathlib.Path, mtime_ns: int, size: int) -> ast.Module | None:
    try:
        return ast.parse(p.read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError):
        return None


def parse_py(p: pathlib.Path) -> ast.Module | None:
    try:
        st = p.stat()
    except OSError:
        return None
    return _parse(p, st.st_mtime_ns, st.st_size)


@functools.lru_cache(maxsize=None)
def nodes(tree) -> dict:
    """One walk per tree: its calls and its list or tuple literals, in source order."""
    found = {ast.Call: [], ast.List: [], ast.Constant: []}
    for n in ast.walk(tree):
        kind = ast.List if isinstance(n, ast.Tuple) else type(n)
        if kind in found:
            found[kind].append(n)
    for v in found.values():
        v.sort(key=lambda n: (n.lineno, n.col_offset))
    return found


def text_of(node, names=None) -> str | None:
    """The string a literal expression spells: constants, f-strings ({} for each hole), + chains, known module constants."""
    if isinstance(node, ast.Constant):
        return node.value if isinstance(node.value, str) else None
    if isinstance(node, ast.JoinedStr):
        return "".join(v.value if isinstance(v, ast.Constant) else "{}" for v in node.values)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = text_of(node.left, names), text_of(node.right, names)
        return None if a is None or b is None else a + b
    if isinstance(node, ast.Name) and names:
        return names.get(node.id)
    return None


def call_name(node: ast.Call) -> str:
    f = node.func
    return f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""


def calls(tree) -> list[ast.Call]:
    return nodes(tree)[ast.Call]


def meta_values(sol: pathlib.Path) -> dict:
    """The string keywords of every dsl.META.update(...) in gen.py."""
    tree, out = parse_py(sol / "video/src/gen.py"), {}
    if tree:
        for c in calls(tree):
            if call_name(c) == "update" and isinstance(c.func, ast.Attribute) and getattr(c.func.value, "attr", getattr(c.func.value, "id", "")) == "META":
                for k in c.keywords:
                    v = text_of(k.value)
                    if k.arg and v is not None:
                        out[k.arg] = v
    return out


def spec_version_of(sol: pathlib.Path) -> str:
    m = meta_values(sol)
    if m.get("spec_version"):
        return m["spec_version"]
    if m.get("format") == "derivation-first":
        return "3.0"
    if (sol / "workspace.dsl").exists() and (sol / "video/src/gen.py").exists():
        return "2.0"
    return "1.0" if (sol / "video/src/gen.py").exists() else "0.x"


def _stack_strings(v):
    """Every string of stack.json that a slide can narrate: notes ("_…") and the summary table are not spoken."""
    if isinstance(v, dict):
        for k, x in v.items():
            if not (k.startswith("_") or k == "summary"):
                yield from _stack_strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from _stack_strings(x)
    elif isinstance(v, str):
        yield v


def narration(sol: pathlib.Path) -> dict:
    files = [*sorted((sol / "video/src").glob("*.py")), *sorted((sol / "video").glob("*.script.md")), sol / "stack.json"]
    return _narration(sol, tuple((f.name, st.st_mtime_ns, st.st_size) for f in files if f.exists() for st in [f.stat()]))


@functools.lru_cache(maxsize=None)
def _narration(sol: pathlib.Path, _signature) -> dict:
    """lines: every spoken line and stack.json string; structure: the same with the reveal and pause markers around
    them; chapters: chapter, sub-chapter and challenge headings; voices, say: from gen.py."""
    lines, structure, chapters = [], [], []
    src = sol / "video/src"
    files = sorted(src.glob("*.py"))
    for p in files:
        tree = parse_py(p)
        if tree is None:
            structure.append(norm(p).decode("utf-8", "replace"))
            continue
        names = {t.id: n.value.value for n in tree.body if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant)
                 and isinstance(n.value.value, str) for t in n.targets if isinstance(t, ast.Name)}
        for node in nodes(tree)[ast.List]:
            texts = [text_of(x, names) for x in node.elts]
            if any(t and SPOKEN.match(t) for t in texts):
                for t in texts:
                    if t and SPOKEN.match(t):
                        lines.append(t); structure.append(t)
                    elif t and MARKER.match(t):
                        structure.append(t)
        for c in calls(tree):
            k = {"chapter": 1, "subchapter": 1, "challenge": 2}.get(call_name(c))
            if k is not None and len(c.args) > k:
                t = text_of(c.args[k], names)
                if t:
                    chapters.append(f"{call_name(c)}: {t}")
    if not files:                                             # a mock round: the tracked script is the narration
        for p in sorted((sol / "video").glob("*.script.md")):
            for l in norm(p).decode("utf-8", "replace").split("\n"):
                if SPOKEN.match(l):
                    lines.append(l); structure.append(l)
                elif l.startswith("## "):
                    chapters.append(l[3:])
    try:
        spoken = list(_stack_strings(json.loads((sol / "stack.json").read_text(encoding="utf-8"))))
    except (OSError, ValueError):
        spoken = []
    lines += spoken
    structure += spoken
    m = meta_values(sol)
    return dict(lines=lines, structure=structure, chapters=chapters, voices=m.get("voices", ""), say=m.get("say", ""))


def line_hashes(lines: list[str]) -> list[str]:
    return [hashlib.sha256(" ".join(l.split()).encode()).hexdigest()[:8] for l in lines]


# ── receipts written by the stages ─────────────────────────────────────────────────────────────────────────────────
def phase1(sol: pathlib.Path) -> dict:
    v = sol / "video"
    info = {}
    try:
        info.update(json.loads((v / "publish/deck.json").read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass
    svgs = list((v / "svg").glob("*.svg"))
    info["svgs"] = len(svgs)
    info["words"] = sum(max(len(l.split()) - 1, 0) for l in narration(sol)["lines"] if SPOKEN.match(l))
    return info


def social_receipt(sol: pathlib.Path, h: Hasher | None = None) -> dict | None:
    gif = sol / "video/publish/social-card.gif"
    if not gif.exists():
        return None
    return dict(social_hash=(h or Hasher()).one(sol, "social"), engine_version=versions()["engine_version"], bytes=gif.stat().st_size)


def video_inputs(sol: pathlib.Path) -> dict:
    """Taken BEFORE a render starts: sources edited while it runs must show as stale afterwards."""
    h = Hasher()
    n = narration(sol)
    return dict(narration_hash=h.one(sol, "narration"), visual_hash=h.one(sol, "visual"), kit_video_hash=h.one(sol, "kit_video"),
                narration_lines=line_hashes(n["lines"]), narration_chapters=n["chapters"])


def clock(s: float) -> str:
    s = int(s)
    h, m, s = s // 3600, s // 60 % 60, s % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def video_receipt(sol: pathlib.Path, inputs: dict, probe: dict, mp4: pathlib.Path, rendered_at: str) -> dict:
    """probe: ffprobe's -show_format -show_chapters JSON."""
    dur = float(probe["format"]["duration"])
    marks = [[clock(float(c["start_time"])), c.get("tags", {}).get("title", "")] for c in probe.get("chapters", [])]
    deck = phase1(sol)
    return dict(rendered_at=rendered_at, engine_version=versions()["engine_version"], **inputs, duration_s=round(dur, 1),
                minutes=round(dur / 60, 1), bytes=mp4.stat().st_size, chapters=len(marks), slides=deck.get("slides", 0),
                frames=deck.get("frames", 0), chapter_marks=marks)
