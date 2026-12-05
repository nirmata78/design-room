#!/usr/bin/env python3
"""meta_check.py — everything publish_kit.py and the video build would reject in the publish data, found before the MP4 exists
(issue #13). Reads video/publish/meta.json, video/publish/deck.json and the narration script gen.py wrote; renders nothing.

    meta_check.py <solution dir> --stem <video stem>      prints one JSON object: {"errors": [...], "warnings": [...], ...}

Errors: meta.json missing, not JSON or missing a field; `mp4` not the file the build will write; a YouTube or LinkedIn limit
(the same code as publish_kit.py, with the chapter titles from the script and the longest likely timestamps); fewer than 3
chapters; a teaser chapter that does not exist; a META["say"] entry that is not Word=Respelling (the video build would crash
on it after the frames were rendered) or a word given twice.
Warnings: a pronunciation key that no spoken line contains (a typo, or a leftover from a rewrite).
Chapter timing (first at 0:00, each at least 10 s) needs the MP4: publish_kit.py checks it.
"""
import argparse, json, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import publish_kit
from textforms import written

REQUIRED = {"": ["mp4", "youtube", "linkedin", "thumbnail"],
            "youtube": ["title", "tags", "description_top", "description_bottom", "playlist"],
            "linkedin": ["post", "first_comment"], "thumbnail": ["kicker", "title", "sub"]}
PUBLISHED_STRINGS = ("url", "video_id", "uploaded_at", "spec_version", "engine_version", "narration_hash", "visual_hash")
WORST_SECONDS, WORST_MINUTES = 59 * 60 + 59, 60      # timestamp "59:59" on every chapter line, a two-digit {DURATION}


def parse_script(text):
    """(say tokens, chapter titles, spoken lines) from the narration script, read the way build_video.parse reads it."""
    m = re.search(r"<!--\s*say:(.*?)-->", text, flags=re.S)
    tokens = m.group(1).split() if m else []
    body = [l.strip() for l in re.sub(r"<!--.*?-->", "", text, flags=re.S).splitlines()]
    chapters = [written(l[3:]) for l in body if l.startswith("## ")]
    spoken = [x.group(1) for x in (re.match(r"^[A-Z]:\s*(.+)$", l) for l in body) if x]
    return tokens, chapters, spoken


def check_say(tokens, spoken):
    errs, warns, seen = [], [], {}
    for tok in tokens:
        parts = tok.split("=")
        if len(parts) != 2 or not all(p.strip("_") for p in parts):
            errs.append(f"META['say'] entry {tok!r} is not Word=Respelling (use _ for a space; no spaces around =)")
            continue
        word, spelled = (p.replace("_", " ") for p in parts)
        if word in seen:
            errs.append(f"META['say'] gives {word!r} twice ({seen[word]!r} and {spelled!r}): the last one silently wins")
        seen[word] = spelled
    text = "\n".join(spoken)
    unused = [w for w in seen if w not in text or not re.search(rf"\b{re.escape(w)}\b", text)]
    if unused:
        warns.append(f"META['say'] keys no spoken line contains: {', '.join(unused)}")
    return errs, warns, len(seen)


def shape_errors(m) -> list:
    missing = [f"{sec}.{k}".lstrip(".") for sec, keys in REQUIRED.items() for k in keys
               if not isinstance(m.get(sec, {}) if sec else m, dict) or k not in (m.get(sec, {}) if sec else m)]
    return [f"meta.json is missing: {', '.join(missing)}"] if missing else []


def published_errors(m) -> list:
    """youtube.published, written by `ref_solution.py record-upload` (issue #21), when present."""
    y = m.get("youtube") if isinstance(m.get("youtube"), dict) else {}
    p = y.get("published")
    if not p:
        return []
    if not isinstance(p, dict):
        return ["youtube.published must be an object"]
    errs = [f"youtube.published.{k} must be a non-empty string" for k in PUBLISHED_STRINGS
            if not isinstance(p.get(k), str) or not p[k]]
    if isinstance(p.get("uploaded_at"), str) and not re.fullmatch(r"\d{4}-\d\d-\d\d", p["uploaded_at"]):
        errs.append("youtube.published.uploaded_at must be YYYY-MM-DD")
    if not isinstance(p.get("content_rev"), int):
        errs.append("youtube.published.content_rev must be a number")
    if not isinstance(p.get("previous", []), list) or not all(isinstance(x, dict) and x.get("url") for x in p.get("previous", [])):
        errs.append("youtube.published.previous must be a list of earlier uploads, each with a url")
    if m.get("youtube_url") and p.get("url") and m["youtube_url"] != p["url"]:
        errs.append("youtube_url and youtube.published.url differ")
    return errs


def check(sol: pathlib.Path, stem: str):
    errs, warns, info = [], [], {}
    v = sol / "video"
    script = v / f"{stem}.script.md"
    if not script.exists():
        return [f"{script.name} is missing: run the deck or markdown stage first (gen.py writes it)"], warns, info
    tokens, chapters, spoken = parse_script(script.read_text(encoding="utf-8"))
    e, w, info["say_keys"] = check_say(tokens, spoken)
    errs += e; warns += w; info["chapters"] = len(chapters)
    meta = v / "publish" / "meta.json"
    if not meta.exists():
        return errs + ["video/publish/meta.json is missing"], warns, info
    try:
        m = json.loads(meta.read_text(encoding="utf-8"))
    except json.JSONDecodeError as ex:
        return errs + [f"meta.json is not valid JSON: {ex}"], warns, info
    if shape := shape_errors(m):
        return errs + shape, warns, info
    errs += published_errors(m)
    if isinstance(m["linkedin"], dict) and m["linkedin"].get("document"):
        warns.append("linkedin.document is retired (the written design is Markdown only): remove it from meta.json")
    if m["mp4"] != f"{stem}.mp4":
        errs.append(f"meta.json mp4 is {m['mp4']!r}; the video stage writes '{stem}.mp4'")
    deck = v / "publish" / "deck.json"
    slides = json.loads(deck.read_text())["slides"] if deck.exists() else 0
    if "{SLIDES}" in json.dumps(m) and not slides:
        errs.append("publish/deck.json is missing or says 0 slides: run the deck stage first")
    if len(chapters) < 3:
        errs.append("YouTube needs at least 3 chapters")
    ch = [(WORST_SECONDS, WORST_SECONDS, t) for t in chapters]
    try:
        c = publish_kit.compose(m, ch, WORST_MINUTES * 60, slides)
    except (KeyError, TypeError, IndexError) as ex:
        return errs + [f"meta.json has the wrong shape: {type(ex).__name__}: {ex}"], warns, info
    errs += c["errors"]
    if m.get("teaser_chapter") and m["teaser_chapter"] not in chapters:
        errs.append(f"teaser_chapter {m['teaser_chapter']!r} is not a chapter; chapters are {chapters}")
    info["lengths"] = {k: len(c[k]) for k in ("title", "description", "tags", "post", "comment", "hook")}
    return errs, warns, info


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("solution"); ap.add_argument("--stem", required=True)
    a = ap.parse_args()
    errs, warns, info = check(pathlib.Path(a.solution).resolve(), a.stem)
    print(json.dumps(dict(errors=errs, warnings=warns, **info), indent=2, ensure_ascii=False))
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
