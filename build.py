#!/usr/bin/env python3
"""Build the Final Theory Test (FTT) study site.

Run from this folder:   python3 build.py
Check one lesson only:  python3 build.py --check src/lessons/l05.md   (writes nothing)

Reads   src/lessons/<key>.md     (one lesson per file: start, l01 ... l16)
        src/figs/<name>.svg      (diagrams, drawn for this site)
        src/cheatsheet.md
Writes  index.html, start.html, l01.html ..., pictures.html, mock.html,
        review.html, cheatsheet.html, assets/questions.js
Only the Python standard library is used. The output is plain static HTML.
Same engine and look as the LAW302 Conflict Lessons site.
"""
import hashlib
import html
import json
import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
FIG_DIR = os.path.join(SRC, "figs")
SITE_TITLE = "FTT Lessons"

# The official handbook online (printed page N is PDF page N + 1).
HANDBOOK_URL = "https://www.police.gov.sg/-/media/SPF/Knowledge-Hub/Traffic/FT-ENG-2126-Revised.pdf"
HANDBOOK_NAME = "Final Theory of Driving: The Official Handbook (Traffic Police, published 2 Jan 2026)"

# FTT format, used by the mock test page
MOCK_N, MOCK_MIN, MOCK_PASS = 50, 50, 45

LESSON_ORDER = ["start"] + [f"l{n:02d}" for n in range(1, 17)]
TRACKS = [
    ("The car", "Know the controls before you move", ["l01", "l02"]),
    ("Basic driving techniques", "What the circuit tests: clutch, gears, bends, junctions, slopes, parking", ["l03", "l04", "l05", "l06", "l07", "l08", "l09"]),
    ("Numbers", "Every distance, time and speed the FTT can ask", ["l10"]),
    ("Driving in traffic", "Defensive driving, other road users, expressways, emergencies", ["l11", "l12", "l13", "l14"]),
    ("Rules and penalties", "Licence, demerit points, maintenance and courtesy", ["l15"]),
    ("Official practice", "What the Traffic Police practice sets mark as correct, checked against the handbook", ["l16"]),
]


def plural(n, word):
    """'1 picture', '3 pictures' (keeps the case of the word)."""
    suffix = 'S' if word.isupper() else 's'
    return f"{n} {word}{'' if n == 1 else suffix}"


def code_of(key):
    return "▶" if key == "start" else str(int(key[1:]))


# ---------------------------------------------------------------- abbreviations
ABBR = {
    "FTT": "Final Theory Test",
    "BTT": "Basic Theory Test",
    "FTE": "Final Theory Evaluation (the driving school's internal check before the FTT)",
    "PDL": "Provisional Driving Licence",
    "DIPS": "Driver Improvement Points System (the demerit points system)",
    "ABS": "Anti-lock Braking System",
    "ERP": "Electronic Road Pricing",
    "PCAM": "Pedestrian Crossing Ahead Marking",
    "PCAMs": "Pedestrian Crossing Ahead Markings",
    "KPE": "Kallang-Paya Lebar Expressway",
    "BAC": "Blood Alcohol Concentration",
    "TP": "Traffic Police",
    "LTA": "Land Transport Authority",
    "HCA": "Handbrake, Clutch, Accelerator (moving off uphill)",
    "ACG": "Accelerator off, Clutch down, Gear change",
    "MSC": "Mobile Speed Camera",
}
ABBR_RE = re.compile(r"(?<![\w/#&-])(" + "|".join(re.escape(k) for k in sorted(ABBR, key=len, reverse=True)) + r")(?![\w-])")


# ---------------------------------------------------------------- helpers
def die(msg):
    sys.exit("BUILD ERROR: " + msg)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def strip_md(s):
    s = re.sub(r"\[\[L:([^\]|]+)\|([^\]]+)\]\]", r"\2", s)
    s = re.sub(r"\[\[L:([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"\{HB ([^}]+)\}", r"(Handbook p.\1)", s)
    return re.sub(r"[*_`]", "", s)


def parse_front(text):
    meta = {}
    body = text
    if text.startswith("---\n"):
        end = text.index("\n---\n", 4)
        for ln in text[4:end].split("\n"):
            if ":" in ln:
                k, v = ln.split(":", 1)
                v = v.strip()
                if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                    v = v[1:-1]
                meta[k.strip()] = v
        body = text[end + 5:]
    return meta, body


LESSONS = []
CHECK_ONLY = None
EXPORT = None  # python3 build.py --export file.json : also write every question as plain JSON
if len(sys.argv) >= 3 and sys.argv[1] == "--check":
    CHECK_ONLY = os.path.abspath(sys.argv[2])
if len(sys.argv) >= 3 and sys.argv[1] == "--export":
    EXPORT = os.path.abspath(sys.argv[2])

for _idx, _key in enumerate(LESSON_ORDER):
    _lp = os.path.join(SRC, "lessons", f"{_key}.md")
    if not os.path.exists(_lp):
        continue
    _meta, _body = parse_front(read(_lp))
    for _need in ("title", "short"):
        if _need not in _meta:
            die(f"{_key}.md: front matter needs '{_need}:'")
    _meta.update({"key": _key, "num": _idx, "code": code_of(_key), "file": f"{_key}.html", "body": _body, "path": _lp})
    LESSONS.append(_meta)
LESSON_BY_KEY = {l["key"]: l for l in LESSONS}


# ---------------------------------------------------------------- inline markup
def add_abbr(s):
    parts = re.split(r"(<[^>]+>)", s)
    for k, p in enumerate(parts):
        if not p.startswith("<"):
            parts[k] = ABBR_RE.sub(lambda m: f'<abbr title="{html.escape(ABBR[m.group(1)])}">{m.group(1)}</abbr>', p)
    return "".join(parts)


def hb_link(pages):
    """{HB 45} or {HB 45-47}: a chip naming the printed page of the official handbook (PDF page = printed + 1)."""
    first = re.match(r"\d+", pages)
    frag = f"#page={int(first.group(0)) + 1}" if first else ""
    return (f'<a class="hb" href="{HANDBOOK_URL}{frag}" target="_blank" rel="noopener" '
            f'title="{html.escape(HANDBOOK_NAME)}, printed page {html.escape(pages)}">📖 p.{html.escape(pages)}</a>')


def inline(s):
    s = html.escape(s, quote=False)

    def _ll(m):
        key, label = m.group(1), m.group(2)
        if key not in LESSON_ORDER:
            die(f"link to unknown lesson [[L:{key}]]")
        label = label or ("Start Here" if key == "start" else f"Lesson {code_of(key)}")
        return f'<a class="xref" href="{key}.html">{label}</a>'
    s = re.sub(r"\[\[L:(\w+)(?:\|([^\]]+))?\]\]", _ll, s)
    s = re.sub(r"\{HB ([0-9][0-9,\- –]*)\}", lambda m: hb_link(m.group(1).strip()), s)
    # [label](https://...) : a link to an outside page, opened in a new tab
    s = re.sub(r"\[([^\]]+)\]\((https://[^)\s]+)\)", r'<a class="ext" href="\2" target="_blank" rel="noopener">\1</a>', s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![A-Za-z0-9*])\*(?![\s*])(.+?)(?<![\s*])\*(?![A-Za-z0-9*])", r"<em>\1</em>", s)
    s = re.sub(r"==(.+?)==", r"<mark>\1</mark>", s)
    s = add_abbr(s)
    s = s.replace(" -- ", " – ")
    return s


# ---------------------------------------------------------------- figures (SVG diagrams)
FIG_CACHE = {}
FIG_USED = set()
FIGS = []  # (lesson key, anchor id, name, title, caption html)


def fig_svg(name, prefix):
    """Return the SVG for src/figs/<name>.svg with every id prefixed, so many figures can share a page."""
    if name not in FIG_CACHE:
        p = os.path.join(FIG_DIR, name + ".svg")
        if not os.path.exists(p):
            die(f"figure src/figs/{name}.svg not found")
        svg = read(p)
        svg = re.sub(r"<\?xml.*?\?>", "", svg, flags=re.S)
        svg = re.sub(r"<!DOCTYPE.*?>", "", svg, flags=re.S)
        svg = re.sub(r"<!--.*?-->", "", svg, flags=re.S).strip()
        if not svg.startswith("<svg") or "viewBox" not in svg.split(">", 1)[0]:
            die(f"figure {name}.svg must start with <svg ... viewBox=...>")
        if re.search(r"<script|on\w+\s*=|<foreignObject|<image|href\s*=\s*[\"']https?:", svg, flags=re.I):
            die(f"figure {name}.svg: scripts, event handlers, <image>, <foreignObject> and external links are not allowed")
        if re.search(r"<style", svg, flags=re.I):
            die(f"figure {name}.svg: no <style> blocks; use the shared classes in assets/style.css")
        head, rest = svg.split(">", 1)
        head = re.sub(r'\s(width|height)="[^"]*"', "", head)
        if "class=" in head:
            head = re.sub(r'class="([^"]*)"', r'class="fg \1"', head, count=1)
        else:
            head += ' class="fg"'
        if "role=" not in head:
            head += ' role="img"'
        FIG_CACHE[name] = head + ">" + rest
    FIG_USED.add(name)
    svg = FIG_CACHE[name]
    pre = re.sub(r"[^A-Za-z0-9_-]", "-", prefix)
    svg = re.sub(r'\bid="([^"]+)"', lambda m: f'id="{pre}-{m.group(1)}"', svg)
    svg = re.sub(r"url\(#([^)]+)\)", lambda m: f"url(#{pre}-{m.group(1)})", svg)
    svg = re.sub(r'href="#([^"]+)"', lambda m: f'href="#{pre}-{m.group(1)}"', svg)
    return svg


# ---------------------------------------------------------------- MCQs
QBANK = {}
QFIGNAME = {}  # question id -> name of its own figure (for --export)

# Long explanations shown after a question is answered: src/explain/<key>.json,
# {question id: {"more": text, "fig": figure name or "", "sec": section number}}
EXPL_DIR = os.path.join(SRC, "explain")
EXPL = {}
if os.path.isdir(EXPL_DIR):
    for _fn in sorted(os.listdir(EXPL_DIR)):
        if _fn.endswith(".json"):
            try:
                EXPL.update(json.loads(read(os.path.join(EXPL_DIR, _fn))))
            except ValueError as _e:
                die(f"src/explain/{_fn}: {_e}")
XFIG_USED = set()  # figures shown only inside explanations (written once to assets/figs.js)


def qid_for(key, text):
    return f"{key}-" + hashlib.sha1(text.encode()).hexdigest()[:8]


def parse_questions(lines, lesson, sec=0):
    qs, cur = [], None
    for ln in lines:
        ln = ln.rstrip()
        if not ln.strip():
            continue
        if ln.startswith("? "):
            if cur:
                qs.append(cur)
            body = ln[2:]
            level, _, q = body.partition(" | ")
            if not q:
                level, q = "", body
            cur = {"level": level.strip(), "q": q.strip(), "opts": [], "hint": "", "fig": ""}
        elif cur is None:
            die(f"Lesson {lesson['key']}: quiz line before any '? ' question: {ln[:60]!r}")
        elif ln.startswith("! "):
            cur["fig"] = ln[2:].strip()
        elif ln.startswith("+ ") or ln.startswith("- "):
            t, _, why = ln[2:].partition(" || ")
            cur["opts"].append({"t": t.strip(), "why": why.strip(), "ok": ln.startswith("+")})
        elif ln.startswith("> "):
            cur["hint"] = ln[2:].strip()
        elif cur["opts"]:
            cur["opts"][-1]["why"] += " " + ln.strip()
        else:
            cur["q"] += " " + ln.strip()
    if cur:
        qs.append(cur)
    ids = []
    for q in qs:
        where = f"Lesson {lesson['key']}: question {q['q'][:70]!r}"
        if sum(o["ok"] for o in q["opts"]) != 1:
            die(f"{where} needs exactly one + option")
        if not 3 <= len(q["opts"]) <= 4:
            die(f"{where} needs 3 or 4 options (has {len(q['opts'])})")
        if any(not o["why"] for o in q["opts"]):
            die(f"{where}: every option needs ' || why'")
        if len({o["t"].lower() for o in q["opts"]}) != len(q["opts"]):
            die(f"{where} has duplicate options")
        qid = qid_for(lesson["key"], q["q"])
        if qid in QBANK:
            die(f"{where} appears twice in the lesson (same wording)")
        rnd = random.Random(qid)
        opts = q["opts"][:]
        rnd.shuffle(opts)
        # "all/none of the above" style options stay last
        opts.sort(key=lambda o: 1 if re.search(r"\b(all|none|both) of the above\b|^(all|none) of these|^both ", o["t"], re.I) else 0)
        entry = {
            "id": qid, "lesson": lesson["num"], "level": q["level"].replace("⚑", "").strip(" ·"),
            "weak": "⚑" in q["level"],
            "q": inline(q["q"]), "hint": inline(q["hint"]),
            "opts": [{"t": inline(o["t"]), "why": inline(o["why"]), "ok": o["ok"]} for o in opts],
        }
        if q["fig"]:
            entry["fig"] = fig_svg(q["fig"], "q" + qid)
            QFIGNAME[qid] = q["fig"]
        entry["sec"] = sec
        x = EXPL.get(qid)
        if x:
            if x.get("more"):
                entry["more"] = inline(x["more"])
            xf = (x.get("fig") or "").strip()
            if xf and xf != q["fig"]:
                if not os.path.exists(os.path.join(FIG_DIR, xf + ".svg")):
                    die(f"src/explain: question {qid} names figure {xf!r}, which is not in src/figs")
                entry["xfig"] = xf
                XFIG_USED.add(xf)
            if x.get("sec"):
                entry["sec"] = int(x["sec"])
        QBANK[qid] = entry
        ids.append(qid)
    return ids


# ---------------------------------------------------------------- flowcharts
FLOWS = []  # (lesson key, anchor id, title, html, caption)
NODE_KW = {"start", "step", "ask", "end", "stop", "goto", "note"}
NODE_ICO = {"start": "▶", "ask": "?", "end": "✓", "stop": "✕", "goto": "→", "note": "ℹ", "step": ""}


def parse_flow(lines, where):
    items = []
    for ln in lines:
        if not ln.strip():
            continue
        sp = len(ln) - len(ln.lstrip(" "))
        if sp % 2:
            die(f"{where}: flow line indented by an odd number of spaces: {ln!r}")
        items.append((sp // 2, ln.strip()))

    def node_from(text):
        kw, _, rest = text.partition(" ")
        if kw in NODE_KW:
            return {"t": kw, "x": rest.strip(), "br": []}
        return {"t": "step", "x": text, "br": []}

    def seq(i, ind):
        nodes = []
        while i < len(items):
            d, text = items[i]
            if d < ind:
                break
            if d > ind:
                die(f"{where}: unexpected indent at flow line {text!r}")
            if is_branch(text):
                break
            node = node_from(text)
            i += 1
            if node["t"] == "ask":
                i = branches(node, i, ind + 1)
            nodes.append(node)
        return nodes, i

    def branches(node, i, bind):
        while i < len(items) and items[i][0] == bind and is_branch(items[i][1]):
            label, cls, rest = branch_parts(items[i][1])
            i += 1
            bnodes = []
            if rest:
                n0 = node_from(rest)
                if n0["t"] == "ask":
                    i = branches(n0, i, bind + 1)
                bnodes.append(n0)
            more, i = seq(i, bind + 1)
            node["br"].append({"label": label, "cls": cls, "nodes": bnodes + more})
        if not node["br"]:
            die(f"{where}: 'ask' with no branches: {node['x']!r}")
        return i

    nodes, i = seq(0, 0)
    if i != len(items):
        die(f"{where}: could not parse flow near {items[i][1]!r}")
    return nodes


def is_branch(text):
    return bool(re.match(r"^(yes|no)\b", text) or re.match(r"^\[[^\]]+\]", text))


def branch_parts(text):
    m = re.match(r"^(yes|no)\b\s*(.*)$", text)
    if m:
        return m.group(1).capitalize(), m.group(1), m.group(2)
    m = re.match(r"^\[([^\]]+)\]\s*(.*)$", text)
    return m.group(1), "alt", m.group(2)


TERMINAL = {"stop", "end", "goto", "note"}


def is_short(b):
    return len(b["nodes"]) == 1 and b["nodes"][0]["t"] in TERMINAL and not b["nodes"][0]["br"]


def node_html(n, extra=""):
    ico = NODE_ICO[n["t"]]
    ico_html = f'<span class="fl-ico">{ico}</span>' if ico else ""
    return f'<div class="fl-n fl-{n["t"]}">{ico_html}<span>{inline(n["x"])}{extra}</span></div>'


def render_flow_nodes(nodes, nested=False):
    parts = ['<div class="fl-seq">']
    queue = list(nodes)
    first = True
    while queue:
        n = queue.pop(0)
        if not first:
            parts.append('<div class="fl-arr"></div>')
        first = False
        br = n["br"]
        if len(br) == 2 and (is_short(br[0]) != is_short(br[1])):
            side, main = (br[0], br[1]) if is_short(br[0]) else (br[1], br[0])
            ex = side["nodes"][0]
            ix = (f'<span class="fl-ix fl-ix-{ex["t"]}"><span class="fl-lab {side["cls"]}">{inline(side["label"])}</span> '
                  f'<span class="fl-ix-arrow">→</span> {inline(ex["x"])}</span>')
            if nested:
                parts.append(node_html(n, ix))
            else:
                parts.append('<div class="fl-row"><div></div>' + node_html(n, ix) +
                             f'<div class="fl-side"><span class="fl-hl"></span><div class="fl-exit">'
                             f'<span class="fl-lab {side["cls"]}">{inline(side["label"])}</span>{node_html(ex)}</div></div></div>')
            parts.append(f'<div class="fl-arr fl-arr-lab"></div><div class="fl-lab {main["cls"]} fl-lab-main">{inline(main["label"])}</div>')
            if main["nodes"]:
                queue = list(main["nodes"]) + queue
            else:
                first = True
            continue
        parts.append(node_html(n))
        if br:
            parts.append('<div class="fl-line"></div>')
            parts.append(f'<div class="fl-br fl-br{len(br)}">')
            for b in br:
                parts.append(f'<div class="fl-b"><div class="fl-lab {b["cls"]}">{inline(b["label"])}</div>')
                if b["nodes"]:
                    parts.append('<div class="fl-arr"></div>')
                    parts.append(render_flow_nodes(b["nodes"], nested=True))
                parts.append("</div>")
            parts.append("</div>")
    parts.append("</div>")
    return "".join(parts)


# ---------------------------------------------------------------- lesson renderer
BOX_TYPES = {
    "eli5": ("eli5", "★ IN PLAIN ENGLISH"),
    "big": ("big", "⚡ BIG IDEA"),
    "example": ("example", "✎ ON THE ROAD"),
    "trap": ("trap", "⚠ TRAP"),
    "exam": ("model", "🎯 HOW THE FTT ASKS IT"),
    "note": ("note", "ℹ NOTE"),
    "notes": ("chong", "📝 FROM YOUR FTE NOTES"),
    "why": ("why", "? WHY IT MATTERS"),
    "plain": ("plain", "📖 THE HANDBOOK, IN EVERYDAY WORDS"),
    "words": ("words", "📖 WORDS TO KNOW FIRST"),
    "memory": ("memory", "🧠 MEMORY HOOK"),
    "check": ("trap", "⚑ NOTES v HANDBOOK: CHECK THIS ONE"),
    "weak": ("why", "⚑ YOU MISSED THIS BEFORE"),
}


class LessonRenderer:
    def __init__(self, lesson):
        self.l = lesson
        self.key = lesson["key"]
        self.sections = []
        self.sec_count = 0
        self.qcount = 0
        self.flow_count = 0
        self.fig_count = 0

    def md(self, lines):
        out, para, ul, ol, tbl = [], [], [], [], []

        def flush():
            nonlocal para, ul, ol, tbl
            if para:
                out.append(f"<p>{inline(' '.join(para))}</p>")
                para = []
            if ul:
                out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in ul) + "</ul>")
                ul = []
            if ol:
                out.append("<ol>" + "".join(f"<li>{inline(x)}</li>" for x in ol) + "</ol>")
                ol = []
            if tbl:
                out.append(render_table(tbl))
                tbl = []

        for ln in lines:
            ln = ln.rstrip()
            if not ln.strip():
                flush()
                continue
            if ln.startswith("|"):
                if para or ul or ol:
                    flush()
                tbl.append(ln)
                continue
            elif tbl:
                flush()
            if ln.startswith("- "):
                if para or ol:
                    flush()
                ul.append(ln[2:])
                continue
            m = re.match(r"^\d+\. (.*)$", ln)
            if m:
                if para or ul:
                    flush()
                ol.append(m.group(1))
                continue
            if ln.startswith("### "):
                flush()
                out.append(f"<h4>{inline(ln[4:])}</h4>")
                continue
            if ln.startswith("> "):
                flush()
                out.append(f"<blockquote>{inline(ln[2:])}</blockquote>")
                continue
            if (ul or ol) and ln.startswith("  "):
                (ul or ol)[-1] += " " + ln.strip()
                continue
            para.append(ln.strip())
        flush()
        return "\n".join(out)

    def card(self, title, lines):
        t, _, src = title.partition(" | ")
        items, rest = [], []
        for ln in lines:
            m = re.match(r"^(\d+)\. (.*)$", ln.strip())
            if m:
                items.append(m.group(2))
            else:
                rest.append(ln)
        h = [f'<div class="card"><div class="card-title">{inline(t)}</div>']
        if src:
            h.append(f'<div class="card-src">▤ {inline(src)}</div>')
        pre = self.md(rest) if any(x.strip() for x in rest) else ""
        if pre:
            h.append(pre)
        if items:
            h.append('<ol class="steps">' + "".join(f"<li><span class='n'>{k+1}</span><span>{inline(x)}</span></li>" for k, x in enumerate(items)) + "</ol>")
        h.append("</div>")
        return "".join(h)

    def flow(self, title, lines):
        self.flow_count += 1
        t, _, cap = title.partition(" | ")
        fid = f"f{self.flow_count}"
        nodes = parse_flow(lines, f"Lesson {self.key} flow {t!r}")
        body = render_flow_nodes(nodes)
        cap_html = f'<div class="flow-cap">{inline(cap)}</div>' if cap else ""
        h = (f'<figure class="flow" id="{fid}"><figcaption><span class="flow-kicker">⤵ FLOWCHART</span>'
             f'<span class="flow-title">{inline(t)}</span></figcaption>{cap_html}'
             f'<div class="flow-body">{body}</div>'
             f'<div class="flow-legend"><span class="lg lg-ask">? question</span><span class="lg lg-end">✓ do this</span>'
             f'<span class="lg lg-stop">✕ do not</span><span class="lg lg-goto">→ go to</span></div></figure>')
        FLOWS.append((self.key, fid, t, body, cap_html))
        return h

    def fig(self, head, lines):
        """:::fig name | Title | optional caption   (body lines, if any, are extra caption text)"""
        parts = [p.strip() for p in head.split(" | ")]
        name = parts[0]
        title = parts[1] if len(parts) > 1 else ""
        cap = parts[2] if len(parts) > 2 else ""
        extra = self.md(lines) if any(x.strip() for x in lines) else ""
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", name):
            die(f"Lesson {self.key}: bad figure name {name!r} (use lowercase letters, digits, - and _)")
        if not title:
            die(f"Lesson {self.key}: figure {name} needs a title:  :::fig {name} | Title | caption")
        self.fig_count += 1
        gid = f"g{self.fig_count}"
        svg = fig_svg(name, f"{self.key}{gid}")
        cap_html = f'<div class="flow-cap">{inline(cap)}</div>' if cap else ""
        FIGS.append((self.key, gid, name, title, cap_html + extra))
        return (f'<figure class="pic" id="{gid}"><figcaption><span class="pic-kicker">🖼 PICTURE</span>'
                f'<span class="flow-title">{inline(title)}</span></figcaption>{cap_html}'
                f'<div class="pic-body">{svg}</div>{extra}</figure>')

    def quiz(self, kind, title, lines):
        ids = parse_questions(lines, self.l, self.sec_count if kind == "quiz" else 0)
        if not ids:
            die(f"Lesson {self.key}: empty :::{kind}")
        self.qcount += len(ids)
        label = title or ("End-of-lesson test" if kind == "test" else "Quick check")
        return (f'<div class="quiz" data-kind="{kind}" data-title="{html.escape(label)}" '
                f'data-ids="{",".join(ids)}"><noscript>Turn on JavaScript to use the quiz.</noscript></div>')

    def render(self):
        body = self.l["body"].split("\n")
        out, buf = [], []
        i = 0

        def flush_buf():
            nonlocal buf
            if any(x.strip() for x in buf):
                out.append(self.md(buf))
            buf = []

        while i < len(body):
            ln = body[i]
            i += 1
            s = ln.strip()
            if s.startswith(":::") and s != ":::":
                flush_buf()
                head = s[3:].strip()
                kind, _, title = head.partition(" ")
                inner = []
                while i < len(body) and body[i].strip() != ":::":
                    if body[i].strip().startswith(":::"):
                        die(f"Lesson {self.key}: ':::{kind} {title[:40]}' is not closed before the next ':::' box")
                    inner.append(body[i])
                    i += 1
                if i >= len(body):
                    die(f"Lesson {self.key}: unclosed ::: {kind} box")
                i += 1
                if kind in ("quiz", "test"):
                    out.append(self.quiz(kind, title.strip(), inner))
                elif kind == "card":
                    out.append(self.card(title.strip(), inner))
                elif kind == "flow":
                    out.append(self.flow(title.strip(), inner))
                elif kind == "fig":
                    out.append(self.fig(title.strip(), inner))
                elif kind in BOX_TYPES:
                    cls, label = BOX_TYPES[kind]
                    ttl = f'<div class="box-title">{inline(title.strip())}</div>' if title.strip() else ""
                    out.append(f'<div class="box {cls}"><div class="box-label">{label}</div>{ttl}{self.md(inner)}</div>')
                else:
                    die(f"Lesson {self.key}: unknown box type {kind}")
                continue
            if s.startswith("# "):
                flush_buf()
                self.sec_count += 1
                title = s[2:]
                sid = f"s{self.sec_count}"
                self.sections.append((sid, strip_md(title)))
                out.append(f'<h2 class="sec" id="{sid}"><span class="secnum">{self.sec_count}</span><span class="sectitle">{inline(title)}</span></h2>')
                continue
            if s.startswith("## "):
                flush_buf()
                out.append(f"<h3>{inline(s[3:])}</h3>")
                continue
            buf.append(ln)
        flush_buf()
        return "\n".join(out)


def render_table(rows):
    cells = [[c.strip() for c in re.split(r"(?<!\\)\|", r.strip().strip("|"))] for r in rows]
    cells = [r for r in cells if not all(re.match(r"^:?-{2,}:?$", c) for c in r if c)]
    if not cells:
        return ""
    out = ['<div class="tablewrap"><table>']
    out.append("<thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in cells[0]) + "</tr></thead><tbody>")
    for r in cells[1:]:
        out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


# ---------------------------------------------------------------- page shell
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700;800&display=swap" rel="stylesheet">')
ASSET_V = "0"


def page(title, body, active="", desc=""):
    nav = [("index.html", "Lessons", "lessons"), ("pictures.html", "Pictures", "pics"),
           ("mock.html", "Mock test", "mock"), ("review.html", "Review", "review"),
           ("cheatsheet.html", "Cheat sheet", "cheat")]
    links = "".join(f'<a href="{h}" class="{"on" if k == active else ""}">{t}</a>' for h, t, k in nav)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
{FONTS}
<link rel="stylesheet" href="assets/style.css?v={ASSET_V}">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🚗</text></svg>">
</head>
<body>
<header class="top"><div class="top-in"><a class="brand" href="index.html"><span class="logo">🚗</span> FTT <span class="brand-sub">Final Theory Lessons</span></a><nav>{links}</nav></div></header>
{body}
<footer class="foot"><div>Personal study notes built from the official handbook (<i>Final Theory of Driving</i>, Traffic Police) and your FTE notes, written in plain words with original diagrams and questions. Always check the latest handbook before the test. Progress is saved in this browser only.</div></footer>
<script src="assets/questions.js?v={ASSET_V}"></script>
<script src="assets/figs.js?v={ASSET_V}"></script>
<script src="assets/app.js?v={ASSET_V}"></script>
</body>
</html>
"""


def words(s):
    return len(re.findall(r"\w+", re.sub(r"<[^>]+>", " ", s)))


def track_of(key):
    for name, _, keys in TRACKS:
        if key in keys:
            return name
    return ""


def kicker_for(l):
    if l["key"] == "start":
        return "START HERE"
    return f"LESSON {l['code']} · {track_of(l['key']).upper()}"


def build_lessons():
    pages = {}
    for idx, l in enumerate(LESSONS):
        r = LessonRenderer(l)
        content = r.render()
        toc = "".join(f'<a href="#{sid}">{html.escape(t)}</a>' for sid, t in r.sections)
        reading = re.sub(r"<svg.*?</svg>", " ", content, flags=re.S)
        mins = max(5, round(words(reading) / 200) + r.qcount // 3)
        prev_l = LESSONS[idx - 1] if idx > 0 else None
        next_l = LESSONS[idx + 1] if idx + 1 < len(LESSONS) else None

        def lab(x):
            return ("Start" if x["key"] == "start" else x["code"]) + ": " + html.escape(x["short"])
        pn = '<div class="pn">'
        pn += f'<a class="pn-prev" href="{prev_l["file"]}">← {lab(prev_l)}</a>' if prev_l else "<span></span>"
        pn += f'<a class="pn-next" href="{next_l["file"]}">{lab(next_l)} →</a>' if next_l else '<a class="pn-next" href="mock.html">Take a mock test →</a>'
        pn += "</div>"
        big = f'<div class="box big"><div class="box-label">⚡ BIG IDEA</div><p><strong>{inline(l["big"])}</strong></p></div>' if l.get("big") else ""
        src = f'<div class="lesson-src">Official handbook pages: {inline(l["pages"])}</div>' if l.get("pages") else ""
        body = f"""
<div class="layout">
<aside class="toc"><div class="toc-in"><div class="toc-h">In this lesson</div>{toc}<div class="toc-prog" data-lesson="{l['num']}"></div></div></aside>
<main class="lesson" data-lesson="{l['num']}">
<div class="kicker">{kicker_for(l)} · ABOUT {mins} MIN · {plural(r.fig_count, 'PICTURE')} · {plural(r.flow_count, 'FLOWCHART')} · {plural(r.qcount, 'QUESTION')}</div>
<h1>{inline(l['title'])}</h1>
{src}
{big}
{content}
{pn}
</main>
</div>"""
        pages[l["file"]] = page(f"{l['code']}. {strip_md(l['title'])} · {SITE_TITLE}", body, "lessons", strip_md(l.get("big", "")))
        l["qcount"], l["mins"], l["flows"], l["figs"] = r.qcount, mins, r.flow_count, r.fig_count
        l["secs"] = [t for _, t in r.sections]
    return pages


def lcard(l):
    tag = "START HERE" if l["key"] == "start" else f"LESSON {l['code']}"
    return f"""<a class="lcard" href="{l['file']}" data-lesson="{l['num']}">
<div class="lc-top"><span class="lc-num">{l['code']}</span><span class="lc-tag">{tag}</span></div>
<div class="lc-title">{inline(l['title'])}</div>
<div class="lc-big">{inline(l.get('big', ''))}</div>
<div class="lc-meta">{l['mins']} min · {plural(l['figs'], 'picture')} · {plural(l['flows'], 'flowchart')} · {plural(l['qcount'], 'question')}</div>
<div class="lc-bar"><span></span></div><div class="lc-prog"></div></a>"""


def build_index():
    total = sum(l["qcount"] for l in LESSONS)
    nflows = sum(l["flows"] for l in LESSONS)
    nfigs = sum(l["figs"] for l in LESSONS)
    weak = sum(1 for q in QBANK.values() if q.get("weak"))
    start = [l for l in LESSONS if l["key"] == "start"]
    tracks = []
    for name, sub, keys in TRACKS:
        ls = [LESSON_BY_KEY[k] for k in keys if k in LESSON_BY_KEY]
        if ls:
            tracks.append(f'<h2 class="track">{html.escape(name)} <span class="track-sub">{html.escape(sub)}</span></h2><div class="grid">{"".join(lcard(l) for l in ls)}</div>')
    weak_li = (f'<li><b>{weak} questions are flagged ⚑</b>: they cover the points you got wrong in your earlier practice tests. '
               f'Drill them on the <a href="review.html">Review</a> page (set: “My weak spots”).</li>') if weak else ""
    body = f"""<main class="home">
<div class="hero">
<div class="kicker">SINGAPORE FINAL THEORY TEST · CLASS 3 / 3A</div>
<h1>Final Theory, one topic at a time</h1>
<p>The official handbook and your FTE notes, rebuilt as {len(LESSONS) - len(start)} short lessons: plain-English boxes, <strong>{nfigs} pictures</strong>, <strong>{nflows} flowcharts</strong>, memory hooks, and <strong>{total} multiple-choice questions</strong> with every option explained. The real test is {MOCK_N} questions in {MOCK_MIN} minutes and you need {MOCK_PASS} to pass, so the mock test uses the same numbers.</p>
<div class="hero-actions"><a class="btn" href="start.html">Start Here →</a><a class="btn ghost" href="mock.html">Mock test ({MOCK_N} questions)</a><a class="btn ghost" href="review.html">Review missed questions</a><a class="btn ghost" href="cheatsheet.html">Cheat sheet</a></div>
</div>
<div class="grid">{''.join(lcard(l) for l in start)}</div>
{''.join(tracks)}
<div class="box note"><div class="box-label">ℹ HOW TO USE THIS SITE</div>
<ul><li>Work down the lessons in order, or jump to the topic you are weakest at. Each section ends with a quick check; each lesson ends with a longer test.</li>
<li>Wrong answers are remembered in this browser and collected on the <a href="review.html">Review</a> page. Drill them until none are left.</li>
{weak_li}
<li>When most lesson bars are green, take a <a href="mock.html">mock test</a>: {MOCK_N} random questions, {MOCK_MIN} minutes, pass at {MOCK_PASS}.</li>
<li>The <a href="cheatsheet.html">cheat sheet</a> has every number on one page for the night before. The <a href="pictures.html">Pictures</a> page gathers every diagram and flowchart.</li>
<li>📖 chips such as <span class="hb">📖 p.45</span> give the page of the official handbook where the rule comes from.</li></ul></div>
</main>"""
    return page(SITE_TITLE, body, "lessons", "Lessons, pictures and MCQs for the Singapore Final Theory Test.")


def build_pictures():
    parts, toc = [], []
    for l in LESSONS:
        figs = [f for f in FIGS if f[0] == l["key"]]
        flows = [f for f in FLOWS if f[0] == l["key"]]
        if not figs and not flows:
            continue
        toc.append(f'<a href="#pc-{l["key"]}">{l["code"]} {html.escape(l["short"])}</a>')
        parts.append(f'<h2 class="sec" id="pc-{l["key"]}"><span class="secnum">{l["code"]}</span><span class="sectitle">{inline(l["title"])}</span></h2>')
        for n, (key, gid, name, title, cap) in enumerate(figs):
            parts.append(f'<figure class="pic"><figcaption><span class="pic-kicker">🖼 PICTURE · <a href="{key}.html#{gid}">open in the lesson →</a></span>'
                         f'<span class="flow-title">{inline(title)}</span></figcaption><div class="pic-body">{fig_svg(name, f"pp{key}{n}")}</div>{cap}</figure>')
        for key, fid, t, body, cap in flows:
            parts.append(f'<figure class="flow"><figcaption><span class="flow-kicker">⤵ FLOWCHART · <a href="{key}.html#{fid}">open in the lesson →</a></span>'
                         f'<span class="flow-title">{inline(t)}</span></figcaption>{cap}<div class="flow-body">{body}</div></figure>')
    page_body = f"""<div class="layout">
<aside class="toc"><div class="toc-in"><div class="toc-h">By lesson</div>{''.join(toc)}</div></aside>
<main class="lesson">
<div class="kicker">REVISION · EVERY PICTURE AND FLOWCHART</div>
<h1>All the pictures</h1>
<p>Every diagram and flowchart from every lesson, in order. Cover the caption and say what the picture shows; the FTT uses picture questions for exactly these situations.</p>
{''.join(parts)}
</main></div>"""
    return page(f"Pictures · {SITE_TITLE}", page_body, "pics", "Every diagram and flowchart from the FTT lessons.")


def build_cheatsheet():
    p = os.path.join(SRC, "cheatsheet.md")
    content = ""
    if os.path.exists(p):
        _, body = parse_front(read(p))
        r = LessonRenderer({"key": "cheatsheet", "num": -1, "code": "", "body": body})
        content = r.render()
        if r.qcount:
            die("cheatsheet.md cannot contain quizzes")
    abbr_rows = "".join(f"<tr><td><b>{k}</b></td><td>{html.escape(v)}</td></tr>" for k, v in sorted(ABBR.items()))
    page_body = f"""<main class="lesson solo">
<div class="kicker">REFERENCE · THE NIGHT BEFORE</div>
<h1>Cheat sheet: every number and rule on one page</h1>
{content}
<h2 class="sec" id="abbr"><span class="secnum">A</span><span class="sectitle">Short forms</span></h2>
<div class="tablewrap"><table><thead><tr><th>Short form</th><th>Meaning</th></tr></thead><tbody>{abbr_rows}</tbody></table></div>
</main>"""
    return page(f"Cheat sheet · {SITE_TITLE}", page_body, "cheat", "Every FTT number and rule on one page.")


def lesson_options():
    return "".join(f'<option value="{l["num"]}">{"Start" if l["key"] == "start" else l["code"]}: {html.escape(l["short"])}</option>' for l in LESSONS if l["qcount"])


def build_review():
    weak = any(q.get("weak") for q in QBANK.values())
    weak_opt = '<option value="weak">My weak spots (⚑ from past practice tests)</option>' if weak else ""
    body = f"""<main class="lesson solo">
<div class="kicker">PRACTICE</div>
<h1>Review</h1>
<p>Questions you got wrong are saved in this browser. Drill them until they stick, or take a random mixed set. Every option is explained after you answer.</p>
<div class="review-controls">
<label>From <select id="rv-lesson"><option value="all">All lessons</option>{lesson_options()}</select></label>
<label>Set <select id="rv-mode"><option value="missed">Questions I have missed</option>{weak_opt}<option value="random">Random 20</option><option value="unseen">Not yet answered</option><option value="all">Every question</option></select></label>
<button class="btn" id="rv-go" type="button">Start</button>
<button class="btn ghost" id="rv-reset" type="button">Reset my progress</button>
</div>
<div id="rv-stats" class="muted"></div>
<div id="rv-area"></div>
</main>"""
    return page(f"Review · {SITE_TITLE}", body, "review", "Drill missed FTT questions.")


def build_mock():
    body = f"""<main class="lesson solo">
<div class="kicker">TEST CONDITIONS</div>
<h1>Mock test</h1>
<p>The real FTT is <strong>{MOCK_N} questions in {MOCK_MIN} minutes, {MOCK_PASS} or more to pass</strong>. Pick the lessons you want (one lesson, a few, or all of them) and how many questions. You can see right or wrong straight after each answer, with a full explanation and a picture where one helps, or keep the marking to the end like the real test. Shorter tests keep one minute per question and the same pass rate.</p>
<div id="mock" data-n="{MOCK_N}" data-min="{MOCK_MIN}" data-pass="{MOCK_PASS}"><noscript>Turn on JavaScript to take the mock test.</noscript></div>
</main>"""
    return page(f"Mock test · {SITE_TITLE}", body, "mock", "A timed mock Final Theory Test, by lesson or across all lessons.")


def answer_balance():
    """Share of correct answers by position; warn if one position dominates."""
    pos = [0, 0, 0, 0]
    for q in QBANK.values():
        pos[[o["ok"] for o in q["opts"]].index(True)] += 1
    return pos


PINNED_LAST = re.compile(r"\b(all|none|both) of the above\b|^(all|none) of these|^both ", re.I)


def balance_answers():
    """Spread the correct answer evenly over A/B/C(/D), keeping 'all of the above' style options last."""
    counts = {}
    for qid in sorted(QBANK, key=lambda x: hashlib.sha1(x.encode()).hexdigest()):
        q = QBANK[qid]
        opts = q["opts"]
        n = len(opts)
        if any(PINNED_LAST.search(re.sub(r"<[^>]+>", "", o["t"])) for o in opts):
            continue
        c = counts.setdefault(n, [0] * n)
        target = min(range(n), key=lambda k: (c[k], hashlib.sha1((qid + str(k)).encode()).hexdigest()))
        cur = [o["ok"] for o in opts].index(True)
        opts[cur], opts[target] = opts[target], opts[cur]
        c[target] += 1


def main():
    global ASSET_V
    if CHECK_ONLY:
        mine = [l for l in LESSONS if l["path"] == CHECK_ONLY]
        if not mine:
            die(f"{CHECK_ONLY} is not one of src/lessons/{{{', '.join(LESSON_ORDER)}}}.md")
        r = LessonRenderer(mine[0])
        r.render()
        print(f"OK {mine[0]['key']}: {r.sec_count} sections, {r.fig_count} pictures, {r.flow_count} flowcharts, {r.qcount} questions")
        return
    h = hashlib.sha1()
    for fp in ["assets/style.css", "assets/app.js"]:
        with open(os.path.join(ROOT, fp), "rb") as fh:
            h.update(fh.read())
    for l in LESSONS:
        h.update(l["body"].encode())
    if os.path.isdir(FIG_DIR):
        for fn in sorted(os.listdir(FIG_DIR)):
            with open(os.path.join(FIG_DIR, fn), "rb") as fh:
                h.update(fh.read())
    h.update(json.dumps(EXPL, sort_keys=True).encode())
    ASSET_V = h.hexdigest()[:8]
    pages = build_lessons()
    pages["index.html"] = build_index()
    pages["pictures.html"] = build_pictures()
    pages["cheatsheet.html"] = build_cheatsheet()
    pages["review.html"] = build_review()
    pages["mock.html"] = build_mock()
    for name, content in pages.items():
        with open(os.path.join(ROOT, name), "w", encoding="utf-8") as f:
            f.write(content)
    balance_answers()
    by_num = {l["num"]: l for l in LESSONS}
    for q in QBANK.values():
        secs = by_num[q["lesson"]]["secs"]
        if q["sec"] > len(secs):
            die(f"question {q['id']}: section {q['sec']} does not exist in {by_num[q['lesson']]['key']}.md")
        if q["sec"] and secs[q["sec"] - 1].lower().startswith("end-of-lesson"):
            q["sec"] = 0  # no point sending the reader to the test itself
    if EXPORT:
        out = [dict(q, fig=QFIGNAME.get(q["id"], ""), key=by_num[q["lesson"]]["key"]) for q in QBANK.values()]
        with open(EXPORT, "w", encoding="utf-8") as f:
            json.dump({"questions": out, "lessons": {l["key"]: l["secs"] for l in LESSONS},
                       "figs": [{"lesson": k, "name": n, "title": strip_md(t), "caption": re.sub(r"<[^>]+>", "", c).strip()} for k, _, n, t, c in FIGS]},
                      f, ensure_ascii=False, indent=1)
        print(f"Exported {len(out)} questions to {EXPORT}")
    meta = {l["num"]: {"title": strip_md(l["title"]), "short": l["short"], "file": l["file"], "code": l["code"], "secs": l["secs"]} for l in LESSONS}
    with open(os.path.join(ROOT, "assets", "questions.js"), "w", encoding="utf-8") as f:
        f.write("window.QBANK=" + json.dumps(QBANK, ensure_ascii=False) + ";\n")
        f.write("window.LESSONS=" + json.dumps(meta, ensure_ascii=False) + ";\n")
    with open(os.path.join(ROOT, "assets", "figs.js"), "w", encoding="utf-8") as f:
        f.write("window.QFIGS=" + json.dumps({n: fig_svg(n, "xQx") for n in sorted(XFIG_USED)}, ensure_ascii=False) + ";\n")
    unused = sorted(fn[:-4] for fn in os.listdir(FIG_DIR) if fn.endswith(".svg") and fn[:-4] not in FIG_USED) if os.path.isdir(FIG_DIR) else []
    weak = sum(1 for q in QBANK.values() if q.get("weak"))
    nmore = sum(1 for q in QBANK.values() if q.get("more"))
    print(f"Long explanations: {nmore} of {len(QBANK)} questions, {sum(1 for q in QBANK.values() if q.get('xfig'))} with an extra picture.")
    print(f"Built {len(pages)} pages, {len(QBANK)} questions ({weak} flagged weak spots), {len(FIGS)} pictures, {len(FLOWS)} flowcharts.")
    for l in LESSONS:
        print(f"  {l['code']:>3}: {l['qcount']:>3} questions, {l['figs']:>2} pictures, {l['flows']:>2} flowcharts, ~{l['mins']} min  {strip_md(l['title'])}")
    print("  correct answer position A/B/C/D:", answer_balance())
    if unused:
        print("  figures not used by any lesson:", ", ".join(unused))


if __name__ == "__main__":
    main()
