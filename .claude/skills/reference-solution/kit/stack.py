"""stack.json — the single source of each container's technology, how it is built one level down, the rivals rejected and
why, and each challenge's fix-slide rejection. Read by the slides (tech cards in chapter 4, the matrix in chapter 6), by
diagrams through workspace.dsl's technology lines, and — via the slides — by the generated Markdown.

    import stack; S = stack.load(ROOT)           # ROOT = the solution folder (holds stack.json)
    tech(**S.tech("log"))                       # dsl.tech() arguments: kicker, title, pick, how, rejected, cite
    S.say("log")                                # narration for that card, one reveal marker per row
    S.summary()                                 # rows: Container · Choice · Rejected · The deciding reason
    S.rej(2)                                    # (tool, why) for challenge 2's fix slide
    S.runner(1, "R1")                           # a runner-up of challenge 1, for dsl.runner_up() (issue #18)
    S.topology("log")                           # a log's topics as a table, for a plain() slide (spec 3.1)

A log or queue container (Kafka, Kinesis, Pulsar, a queue service) carries "topology" (spec 3.1, GUIDELINES §4.4): how it is
configured, so "which topics, which key, how many partitions, who consumes" has an answer on screen:
    "topology": {"topics": [{"name", "producer", "key", "partitions", "retention", "consumers"}],
                 "key_why": "why this key (the order the design needs)", "partitions_why": "the arithmetic",
                 "keys_rejected": [[key, why], …]}

challenges.<n> is either [tool, why] (the older shape) or {"rejected": [tool, why], "runner_ups": [{id, name, view, how,
breaks, breaks_at, number_ref, winner_keeps, winner_adds}]}: how and breaks are [[step, text], …] rows, text Markdown-lite;
how_seq / breaks_seq name sequence diagrams (diagrams.py) that replace those rows, required under derivation-first.

Text is Markdown-lite: `code` and **bold**. Replaces the per-solution video/src/stack.py and its marker-region sync
(issue #5: the Markdown is generated, so no region is ever rewritten in place).
"""
import html as _h, json, pathlib, re


def html(s):
    s = _h.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)


def say_text(s):
    s = re.sub(r"[`*]", "", s)
    for a, b in (("→", " to "), ("≈", "about "), ("×", " times "), ("≥", " at least "), ("≤", " at most "), (" / ", " or "), ("&", " and ")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


class Stack:
    def __init__(self, root):
        self.root = pathlib.Path(root)
        self.data = json.loads((self.root / "stack.json").read_text(encoding="utf-8"))
        self.by_id = {s["id"]: s for s in self.data["stack"]}

    def tech(self, id_):
        s = self.by_id[id_]
        return dict(kicker=s["kicker"], title=html(s["title"]), pick=(html(s["pick"]), html(s["why"])), how=html(s["how"]),
                    rejected=[(html(n), html(w)) for n, w in s["rejected"]], cite=s.get("course"))

    def say(self, id_, P="[+]", full=False):
        """How it is built, why, then each rejected rival — the first clause of each unless full=True."""
        s = self.by_id[id_]
        cut = (lambda t: say_text(t)) if full else (lambda t: re.split(r"(?<=[.:;])\s", say_text(t))[0].rstrip(".:;") + ".")
        out = [P, "C: " + say_text(s["how"]), P, "C: Why: " + cut(s["why"])]
        for i, (n, w) in enumerate(s["rejected"]):
            out += [P, f"C: {'Rejected: ' if i == 0 else ''}{say_text(n)}. " + cut(w)]
        return out

    def summary(self):
        return [[html(c) for c in s["summary"]] for s in self.data["stack"] if s.get("summary")]

    def summary_say(self, P="[+]"):
        out = ["C: The stack on one slide, as I would leave it on the whiteboard."]
        for s in self.data["stack"]:
            if s.get("summary"):
                c, ch, rej, why = (say_text(x) for x in s["summary"])
                out += [P, f"C: {c}: {ch}. Not {rej}. {why[0].upper() + why[1:]}."]
        return out

    def rej(self, n):
        c = self.data["challenges"][str(n)]
        t, w = c["rejected"] if isinstance(c, dict) else c
        return html(t), html(w)

    def runners(self, n):
        c = self.data["challenges"].get(str(n))
        return [r["id"] for r in c.get("runner_ups", [])] if isinstance(c, dict) else []

    def runner(self, n, id_):
        c = self.data["challenges"][str(n)]
        r = next((r for r in (c.get("runner_ups", []) if isinstance(c, dict) else []) if r["id"] == id_), None)
        if r is None:
            raise SystemExit(f"stack.json: challenge {n} has no runner-up {id_!r} (challenges.{n}.runner_ups)")
        need = ["id", "name", "view", "breaks_at", "number_ref", "winner_keeps", "winner_adds"]
        need += [] if r.get("how_seq") else ["how"]          # how_seq / breaks_seq: sequence diagrams drawn in diagrams.py
        need += [] if r.get("breaks_seq") else ["breaks"]
        missing = [k for k in need if not r.get(k)]
        if missing:
            raise SystemExit(f"stack.json: runner-up {id_} of challenge {n} is missing {missing}")
        out = dict(r)
        for k in ("name", "breaks_at", "winner_keeps", "winner_adds", "how_title", "keeps_title", "number_text"):
            if k in out: out[k] = html(out[k])
        out["how"] = [(html(a), html(b)) for a, b in r.get("how", [])]
        out["breaks"] = [(html(a), html(b)) for a, b in r.get("breaks", [])]
        return out


    def topology(self, id_):
        """(table rows, header) of a log's topics: name · producer · key · partitions · retention · consumers."""
        tp = self.by_id[id_].get("topology")
        if not tp:
            raise SystemExit(f"stack.json: {id_!r} has no topology (topics, key_why, partitions_why) — GUIDELINES §4.4")
        need = [k for k in ("topics", "key_why", "partitions_why") if not tp.get(k)]
        if need:
            raise SystemExit(f"stack.json: {id_}.topology is missing {need}")
        head = ["Topic", "Producer", "Key", "Partitions", "Retention", "Consumers"]
        rows = [[f"<code>{_h.escape(t['name'])}</code>", html(t["producer"]), f"<code>{_h.escape(t['key'])}</code>",
                 html(str(t["partitions"])), html(t["retention"]), html(t["consumers"])] for t in tp["topics"]]
        return head, rows

    def topology_data(self, id_):
        return self.by_id[id_].get("topology") or {}


def load(root):
    return Stack(root)
