#!/usr/bin/env python3
"""fsm_draw.py - state diagrams (NFA, DFA, LR automata) in the book's figure style.

understudy's us_draw.py draws flows, trees, layers, sequences and memory, but refuses
self-loops, so it cannot draw an automaton. This script lays a diagram out with Graphviz
(`dot`) and restyles the result with the same classes, colours, dark mode and alt text
as the book's other figures.

    python3 tools/fsm_draw.py --chapter compiler-design/chapters/02-lexical-analysis.md
    python3 tools/fsm_draw.py --all compiler-design/chapters

In a chapter, write the description as a comment; the image line under it is written
(or refreshed) by the script. Never edit the SVG or the image line by hand.

    <!-- fsm: id=dfa-abb
    title: Minimal DFA for (a|b)*abb
    dir: LR                 LR (default) or TB
    kind: state             state (default) or tree: only changes the alt text's first words
    ordering: out           keep each node's children in the order its edges are written (trees)
    shape: circle           circle (default) or box (for LR item sets; labels in monospace)
    start: A
    accept: E               space-separated; drawn as double circles (box: double border)
    hot: E                  highlighted states (yellow)
    shade: X                greyed, dashed states (e.g. a dead state)
    node I0: E' → ·E\nE → ·E + T     optional label; \\n breaks a line
    A -> B: a               an edge; several labels as "a, b"
    B -> B: a               self-loops are fine
    B => D: b               red edge (the path taken)
    D ..> A: b              dashed blue edge
    -->

    ![...](fig/02-lexical-analysis/dfa-abb.svg)
"""
import html
import os
import re
import subprocess
import sys

STYLE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fig-style.css")).read().strip()
BLOCK = re.compile(r"<!-- fsm: id=([a-z0-9-]+)\n(.*?)-->\n(\n?)(!\[[^\n]*\]\([^\n)]*\)\n)?\n?", re.S)
EDGE = re.compile(r"^(\S+)\s*(->|=>|\.\.>)\s*(\S+)\s*(?::\s*(.*))?$")


def parse(spec):
    d = {"title": "", "dir": "LR", "shape": "circle", "start": None, "accept": [], "hot": [],
         "shade": [], "labels": {}, "nodes": [], "edges": [], "ordering": "", "kind": "state"}

    def add(n):
        if n not in d["nodes"]:
            d["nodes"].append(n)

    for raw in spec.splitlines():
        line = raw.strip()
        if not line or line.startswith("# "):
            continue
        m = EDGE.match(line)
        if m and not line.startswith("node "):
            a, kind, b, lab = m.groups()
            add(a); add(b)
            d["edges"].append((a, kind, b, (lab or "").strip()))
            continue
        key, _, val = line.partition(":")
        key, val = key.strip(), val.strip()
        if key.startswith("node "):
            n = key[5:].strip()
            add(n)
            d["labels"][n] = val
        elif key in ("title", "dir", "shape", "ordering", "kind"):
            d[key] = val
        elif key == "start":
            d["start"] = val; add(val)
        elif key in ("accept", "hot", "shade"):
            d[key] = val.split()
            for n in d[key]:
                add(n)
        else:
            raise ValueError("unknown line: " + raw)
    return d


def q(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def dot_source(d):
    box = d["shape"] == "box"
    out = ["digraph G {", f"rankdir={d['dir']}; nodesep=0.35; ranksep=0.45; bgcolor=white;" + (f" ordering={d['ordering']};" if d["ordering"] else ""),
           'node [fontname="DejaVu Sans Mono" fontsize=13 margin="0.12,0.06"];' if box else
           'node [fontname="DejaVu Sans Bold" fontsize=14];',
           'edge [fontname="DejaVu Sans Bold" fontsize=13 arrowsize=0.8];']
    for n in d["nodes"]:
        label = d["labels"].get(n, n)
        if box:
            lab = label.replace("\\n", "\\l") + "\\l"
            per = 2 if n in d["accept"] else 1
            out.append(f'{q(n)} [shape=box peripheries={per} label="{lab.replace(chr(34), chr(92) + chr(34))}"];')
        else:
            shp = "doublecircle" if n in d["accept"] else "circle"
            out.append(f"{q(n)} [shape={shp} label={q(label.replace(chr(92) + 'n', chr(10)))}];")
    if d["start"]:
        out.append('"__start" [shape=point width=0.08 label=""];')
        out.append(f'"__start" -> {q(d["start"])};')
    for a, kind, b, lab in d["edges"]:
        out.append(f"{q(a)} -> {q(b)} [label={q(' ' + lab + ' ' if lab else '')} comment={q(kind)}];")
    out.append("}")
    return "\n".join(out)


def describe(d):
    """Alt text: what a screen reader user needs to rebuild the diagram."""
    lab = lambda n: d["labels"].get(n, n).replace("\\n", "; ")
    parts = [("Tree, " if d["kind"] == "tree" else "State diagram, ") + ("left to right." if d["dir"] == "LR" else "top to bottom.")]
    if d["start"]:
        parts.append(f"Start state {lab(d['start'])}.")
    if d["accept"]:
        parts.append("Accepting: " + ", ".join(lab(n) for n in d["accept"]) + ".")
    if d["shape"] == "box":
        for n in d["nodes"]:
            if n in d["labels"]:
                parts.append(f"{n} holds {lab(n)}.")
    for a, kind, b, l in d["edges"]:
        on = f" on {l}" if l else ""
        parts.append(f"{a} goes to itself{on}." if a == b else f"{a} goes to {b}{on}.")
    if d["hot"]:
        parts.append(" ".join(d["hot"]) + (" is" if len(d["hot"]) == 1 else " are") + " highlighted.")
    if d["shade"]:
        parts.append(" ".join(d["shade"]) + (" is" if len(d["shade"]) == 1 else " are") + " greyed out.")
    return " ".join(parts)


def render(fid, d):
    svg = subprocess.run(["dot", "-Tsvg"], input=dot_source(d), capture_output=True, text=True, check=True).stdout
    svg = svg[svg.index("<svg"):]
    vb = re.search(r'viewBox="([\d.\- ]+)"', svg).group(1).split()
    w, h = float(vb[2]), float(vb[3])
    pad_top = 30 if d["title"] else 0
    W, H = round(w + 16), round(h + 16 + pad_top)
    body = svg[svg.index("<g id=\"graph0\""):svg.rindex("</svg>")]
    body = re.sub(r"<title>.*?</title>\n?", "", body)
    body = re.sub(r"<!--.*?-->\n?", "", body, flags=re.S)
    body = re.sub(r'<polygon fill="white" stroke="transparent"[^>]*/>\n?', "", body, count=1)

    def node(m):
        g = m.group(0)
        name = html.unescape(re.search(r'id="(node\d+)"', g).group(1))
        return g
    # classify per group
    out = []
    for g in re.split(r"(?=<g id=\"(?:node|edge)\d+\")", body):
        nm = re.search(r'<g id="node\d+" class="node">', g)
        em = re.search(r'<g id="edge\d+" class="edge">', g)
        if nm:
            title = re.search(r"<!-- (.*?) -->", g)
            # node name: recover from text order is unreliable; graphviz keeps <title> which we removed,
            # so we tag by order instead (see NODE_ORDER below)
            out.append(("node", g))
        elif em:
            out.append(("edge", g))
        else:
            out.append(("raw", g))
    # graphviz emits nodes in declaration order, then edges interleaved in declaration order;
    # recover names from the original svg's <title> elements instead
    titles = re.findall(r'<g id="(node\d+|edge\d+)" class="(?:node|edge)">\n<title>(.*?)</title>', svg)
    tmap = {k: html.unescape(v) for k, v in titles}
    kinds = {}
    for a, kind, b, lab in d["edges"]:
        kinds.setdefault(f"{a}->{b}", []).append(kind)
    res = []
    for typ, g in out:
        gid = re.search(r'<g id="((?:node|edge)\d+)"', g)
        name = tmap.get(gid.group(1)) if gid else None
        if typ == "node":
            if name == "__start":
                g = re.sub(r'<ellipse fill="black" stroke="black"', '<ellipse class="hk"', g)
            else:
                cls = "hot" if name in d["hot"] else "mut" if name in d["shade"] else "box"
                first = [True]

                def shape(m):
                    # an accepting state is two shapes, inner first; the outer ring must stay
                    # unfilled, or it paints over the inner ring and the state looks single
                    extra = "" if first[0] else ' style="fill:none;stroke-width:2"'
                    first[0] = False
                    return f'<{m.group(1)}{extra} class="{cls}"'
                g = re.sub(r'<(ellipse|polygon) fill="[^"]*" stroke="[^"]*"', shape, g)
                tcls = "ink m" if d["shape"] == "box" else "ink t"
                g = re.sub(r'<text ([^>]*?) font-family="[^"]*" font-size="[^"]*"', rf'<text class="{tcls}" \1', g)
        elif typ == "edge":
            k = "->"
            if name and name.startswith("__start"):
                k = "->"
            elif name:
                lst = kinds.get(name.replace("&gt;", ">"), ["->"])
                k = lst.pop(0) if len(lst) > 1 else lst[0]
            ecls, hcls = {"->": ("ek", "hk"), "=>": ("er", "hr"), "..>": ("eb", "hb")}[k]
            g = re.sub(r'<path fill="none" stroke="[^"]*"', f'<path class="{ecls}"', g)
            g = re.sub(r'<polygon fill="[^"]*" stroke="[^"]*"', f'<polygon class="{hcls}"', g)
            g = re.sub(r'<text ([^>]*?) font-family="[^"]*" font-size="[^"]*"', r'<text class="ink s m" \1', g)
        res.append(g)
    body = "".join(res)
    body = body.replace('transform="scale(1 1) rotate(0) translate(', f'transform="translate(8 {8 + pad_top}) translate(', 1)
    title = html.escape(d["title"] or fid)
    desc = html.escape(describe(d))
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
            f'aria-labelledby="{fid}-t {fid}-d" data-kind="fsm" data-count="{len(d["nodes"])}">\n'
            f'<title id="{fid}-t">{title}</title>\n<desc id="{fid}-d">{desc}</desc>\n<style>{STYLE}</style>\n'
            f'<rect class="bg" x="0" y="0" width="{W}" height="{H}" rx="6"/>\n')
    if d["title"]:
        head += f'<text class="ink tt" x="12" y="24">{title}</text>\n'
    warn = []
    if W > 760:
        warn.append(f"{fid}: {W}px wide (over 760); try dir: TB or fewer states")
    return head + body + "</svg>\n", warn


def do_chapter(path):
    text = open(path, encoding="utf-8").read()
    stem = os.path.splitext(os.path.basename(path))[0]
    figdir = os.path.join(os.path.dirname(path), "fig", stem)
    problems = []

    def repl(m):
        fid, spec = m.group(1), m.group(2)
        d = parse(spec)
        svg, warn = render(fid, d)
        problems.extend(warn)
        os.makedirs(figdir, exist_ok=True)
        with open(os.path.join(figdir, fid + ".svg"), "w", encoding="utf-8") as f:
            f.write(svg)
        alt = describe(d).replace("]", ")").replace("[", "(")
        return f"<!-- fsm: id={fid}\n{spec}-->\n\n![{alt}](fig/{stem}/{fid}.svg)\n\n"
    new = BLOCK.sub(repl, text)
    if new != text:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)
    n = len(BLOCK.findall(text))
    for p in problems:
        print("PROBLEM", p)
    print(f"{path}: {n} state diagram(s)")
    return not problems


def main(argv):
    if len(argv) >= 2 and argv[0] == "--chapter":
        ok = all([do_chapter(p) for p in argv[1:]])
    elif len(argv) == 2 and argv[0] == "--all":
        ok = True
        for root, _, files in os.walk(argv[1]):
            for f in sorted(files):
                if f.endswith(".md"):
                    ok = do_chapter(os.path.join(root, f)) and ok
    else:
        print(__doc__)
        return 2
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
