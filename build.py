#!/usr/bin/env python3
"""Build the thinking masters, tools and tool finder for every stage.

    python build.py                    # all stages in stages/
    python build.py early-stage-1      # one stage
    python build.py --pdf              # also make PDFs and thumbnails (needs Google Chrome,
                                       #   pdftoppm from poppler-utils, and pypdf)

For each stage this writes:
    output/<stage>/<stage>-print.html   every page, ready to print (A4, margins: none)
    output/<stage>/canvas/project/...   files for the Claude design canvas
and for the website (GitHub Pages, served from docs/):
    docs/index.html                     the tool finder (embed it in Google Sites)
    docs/pdf/<stage>/...                one PDF per page, plus <stage>-all.pdf   (--pdf)
    docs/thumbs/<stage>/...             a preview image per page                  (--pdf)
"""
import base64
import copy
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import yaml
from jinja2 import ChainableUndefined, Environment, FileSystemLoader

ROOT = Path(__file__).parent
DOCS = ROOT / "docs"
FONTS_URL = "https://fonts.googleapis.com/css2?family=Lato:wght@400;700;900&display=swap"
SITE = yaml.safe_load((ROOT / "site.yaml").read_text(encoding="utf-8"))
LOGO_DATA_URI = "data:image/png;base64," + base64.b64encode((ROOT / "assets" / "cedow-mark-black.png").read_bytes()).decode()

# Canvas layout: A4 artboards, 80px apart, 120px between rows.
W, H, GAP_X, GAP_Y, PER_ROW = 794, 1123, 80, 120, 4

# ChainableUndefined: a missing option (e.g. master.options.rows) falls back to the template default.
env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=False,
                  undefined=ChainableUndefined, keep_trailing_newline=True)
env.filters["sin"] = math.sin  # clock faces and spinners
env.filters["cos"] = math.cos


# Fractions are always shown stacked: numerator directly over denominator.
VULGAR = {"½": "1/2", "⅓": "1/3", "⅔": "2/3", "¼": "1/4", "¾": "3/4", "⅕": "1/5", "⅖": "2/5", "⅗": "3/5",
          "⅘": "4/5", "⅙": "1/6", "⅚": "5/6", "⅛": "1/8", "⅜": "3/8", "⅝": "5/8", "⅞": "7/8"}
FRACTION = re.compile(r"(?<![\w/.])(\d+)/(\d+)(?![\w/])")
NO_FRACTIONS = {"file", "template", "id", "from", "url", "logo_url", "created", "icon", "codes", "footer", "title"}


def stack(num, den):
    return ('<span style="display: inline-flex; flex-direction: column; align-items: center; vertical-align: middle; '
            'line-height: 1.05; font-size: 1em; margin: 0 0.15em">'
            f'<span style="padding: 0 0.25em 0.08em">{num}</span>'
            f'<span style="border-top: 1.5px solid currentColor; padding: 0.08em 0.25em 0">{den}</span></span>')


def stack_fractions(text):
    for char, plain in VULGAR.items():
        text = text.replace(char, plain)
    return FRACTION.sub(lambda m: stack(m.group(1), m.group(2)), text)


def fractions_in(data, key=None):
    """Stack the fractions in every piece of wording loaded from a stage or the tool library."""
    if isinstance(data, dict):
        return {k: fractions_in(v, k) for k, v in data.items()}
    if isinstance(data, list):
        return [fractions_in(v, key) for v in data]
    if isinstance(data, str) and key not in NO_FRACTIONS:
        return stack_fractions(data)
    return data


def render(template, **ctx):
    return env.get_template(template).render(fonts_url=FONTS_URL, **ctx).strip() + "\n"


def load_tools(stage):
    """Merge the stage's tool list with the shared library in stages/_tools.yaml."""
    library = fractions_in(yaml.safe_load((ROOT / "stages" / "_tools.yaml").read_text(encoding="utf-8"))["tools"])
    tools = []
    for n, entry in enumerate(stage.get("tools") or [], start=1):
        entry = {"id": entry} if isinstance(entry, str) else dict(entry)
        base = entry.get("from") or entry["id"]
        if base not in library:
            raise SystemExit(f"{stage['id']}: unknown tool '{base}' (see stages/_tools.yaml)")
        tool = copy.deepcopy(library[base])
        options = {**(tool.get("options") or {}), **(entry.pop("options", None) or {})}
        tool.update(entry)
        tool["options"] = options
        tool.setdefault("file", f"Tool-{tool['id']}.dc.html")
        tool["number"] = n
        tool["label"] = f"Tool {n}"
        tool["footer"] = f"{tool['title']} · {tool.get('codes') or 'Any focus area'}"
        tools.append(tool)
    return tools


def board(i, title, page, per_row):
    return {"x": (i % per_row) * (W + GAP_X), "y": (i // per_row) * (H + GAP_Y),
            "w": W, "h": H, "title": title, "page": page, "paper": "a4"}


def build_stage(path):
    stage = fractions_in(yaml.safe_load(path.read_text(encoding="utf-8")))
    sid = stage["id"]
    canvas = stage.get("canvas") or {}
    out = ROOT / "output" / sid
    project = out / "canvas" / "project"
    project.mkdir(parents=True, exist_ok=True)
    by_number = {m["number"]: m for m in stage["masters"]}
    tools = load_tools(stage)

    pages, boards, order = [], {}, []

    def add(kind, template, file, slug, title, board_title, board_index, per_row, ctx, meta):
        """Render one page twice: for the canvas (uploaded logo) and for print (embedded logo)."""
        on_canvas = render(template, stage=stage, logo_src=canvas.get("logo_url") or "", **ctx)
        on_paper = render(template, stage=stage, logo_src=LOGO_DATA_URI, **ctx)
        (project / file).write_text(render("wrapper.html.j2", title=title, page=on_canvas), encoding="utf-8")
        boards[file] = board(board_index, board_title, kind, per_row)
        order.append(file)
        pages.append({"kind": kind, "slug": slug, "title": title, "html": on_paper, **meta})

    # Student masters
    for i, m in enumerate(stage["masters"]):
        m.setdefault("options", {})
        add("student", f"students/{m['template']}.html.j2", m["file"], f"master-{m['number']}-{m['template']}",
            m["title"], f"{m['number']} · {m['title']}", i, PER_ROW, {"master": m},
            {"group": "Thinking masters", "use": m["notes"]["purpose"], "advice": "",
             "codes": m["notes"]["codes"], "label": f"Master {m['number']}"})

    # Tools
    for i, t in enumerate(tools):
        add("tools", f"tools/{t['template']}.html.j2", t["file"], f"tool-{t['id']}",
            t["title"], f"Tool {t['number']} · {t['title']}", i, PER_ROW, {"master": t},
            {"group": t.get("group") or "Tools", "use": t.get("use", ""), "advice": t.get("advice", ""),
             "codes": t.get("codes") or "Any focus area", "label": t["label"]})

    # Teacher overview, notes pages and tools guide
    teacher = [("T0", "How to use these masters", stage["overview"]["file"], "teacher/overview.html.j2", {})]
    for n, np in enumerate(stage["notes_pages"], start=1):
        sections = [{"number": k, "title": by_number[k]["title"], "notes": by_number[k]["notes"]} for k in np["masters"]]
        label = " + ".join(s["title"] for s in sections)
        teacher.append((f"T{n}", f"Notes: {label}", np["file"], "teacher/notes.html.j2", {"sections": sections}))
    rows_per_page = 11
    for k in range(0, len(tools), rows_per_page):
        n = k // rows_per_page + 1
        teacher.append((f"G{n}", "Tools guide" + (f" ({n})" if len(tools) > rows_per_page else ""),
                        f"TeacherTools{n}.dc.html", "teacher/tools-guide.html.j2",
                        {"rows": tools[k:k + rows_per_page], "first": k == 0}))
    for i, (tag, title, file, tpl, extra) in enumerate(teacher):
        add("teacher", tpl, file, f"teacher-{tag.lower()}", title, f"{tag} · {title}", i, len(teacher),
            {"page_tag": tag, **extra},
            {"group": "Teacher notes", "use": "", "advice": "", "codes": "", "label": f"Teacher page {tag}"})

    # Canvas index
    index = {
        "v": 3,
        "createdOnFiles": {"v": 1, "at": canvas.get("created") or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")},
        "title": canvas.get("title") or f"{stage['name']} Maths Thinking Masters",
        "launch": {"view": "canvas", "page": "student"},
        "pages": [{"id": "student", "name": "Student masters"}, {"id": "tools", "name": "Tools"},
                  {"id": "teacher", "name": "Teacher notes"}],
        "boards": boards,
        "order": order,
        "notes": {
            "studentTitle": {"x": 0, "y": -320, "text": f"{stage['name']} · Student blackline masters (A4)",
                             "kind": "title1", "maxW": PER_ROW * W + (PER_ROW - 1) * GAP_X, "page": "student"},
            "toolsTitle": {"x": 0, "y": -320, "text": f"{stage['name']} · Tools (A4)",
                           "kind": "title1", "maxW": PER_ROW * W + (PER_ROW - 1) * GAP_X, "page": "tools"},
            "teacherTitle": {"x": 0, "y": -320, "text": f"{stage['name']} · Teacher notes (A4)",
                             "kind": "title1", "maxW": len(teacher) * W + (len(teacher) - 1) * GAP_X, "page": "teacher"},
        },
        "designSystems": [],
    }
    (project / "canvas.json").write_text(json.dumps(index, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # One printable file with every page, in canvas order: student masters, tools, teacher pages
    print_file = out / f"{sid}-print.html"
    print_file.write_text(render("print.html.j2", stage=stage,
                                 student_pages=[p for p in pages if p["kind"] == "student"],
                                 tool_pages=[p for p in pages if p["kind"] == "tools"],
                                 teacher_pages=[p for p in pages if p["kind"] == "teacher"]), encoding="utf-8")
    counts = {k: sum(p["kind"] == k for p in pages) for k in ("student", "tools", "teacher")}
    print(f"built {sid}: {counts['student']} student masters, {counts['tools']} tools, "
          f"{counts['teacher']} teacher pages -> {out.relative_to(ROOT)}")
    return stage, pages, print_file


def find_chrome():
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        if shutil.which(name):
            return shutil.which(name)
    raise SystemExit("--pdf needs Google Chrome or Chromium on the PATH")


def make_pdfs(stage, pages, print_file):
    """Print the stage file to one PDF, then split it into a PDF and a thumbnail per page."""
    from pypdf import PdfReader, PdfWriter

    sid = stage["id"]
    pdf_dir, thumb_dir = DOCS / "pdf" / sid, DOCS / "thumbs" / sid
    for d in (pdf_dir, thumb_dir):
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
    all_pdf = pdf_dir / f"{sid}-all.pdf"
    subprocess.run([find_chrome(), "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                    "--virtual-time-budget=15000", f"--print-to-pdf={all_pdf}", print_file.resolve().as_uri()],
                   check=True, capture_output=True)
    reader = PdfReader(str(all_pdf))
    if len(reader.pages) != len(pages):
        raise SystemExit(f"{sid}: expected {len(pages)} PDF pages, got {len(reader.pages)}")
    with tempfile.TemporaryDirectory() as tmp:
        for page, pdf_page in zip(pages, reader.pages):
            writer = PdfWriter()
            writer.add_page(pdf_page)
            writer.add_metadata({"/Title": f"{page['title']} · {stage['name']}",
                                 "/Author": "Catholic Education Diocese of Wollongong"})
            one = pdf_dir / f"{page['slug']}.pdf"
            with open(one, "wb") as fh:
                writer.write(fh)
            subprocess.run(["pdftoppm", "-png", "-singlefile", "-scale-to", "360", str(one),
                            str(thumb_dir / page["slug"])], check=True)
    print(f"  pdfs {sid}: {len(pages)} pages -> {pdf_dir.relative_to(ROOT)}")


def build_finder(built):
    """docs/index.html: a searchable list of every page, grouped across stages."""
    base = (SITE.get("site_url") or "").rstrip("/")
    base = base + "/" if base else ""
    items = {}
    stages = []
    for stage, pages, _ in built:
        sid = stage["id"]
        stages.append({"id": sid, "name": stage["name"], "short": stage.get("short") or stage["name"],
                       "pack": f"{base}pdf/{sid}/{sid}-all.pdf", "canvas": (stage.get("canvas") or {}).get("url") or ""})
        for p in pages:
            key = f"{p['group']}|{p['title']}"
            item = items.setdefault(key, {"title": p["title"], "group": p["group"], "kind": p["kind"], "stages": []})
            item["stages"].append({"stage": sid, "use": p["use"], "advice": p["advice"], "codes": p["codes"],
                                   "label": p["label"], "pdf": f"{base}pdf/{sid}/{p['slug']}.pdf",
                                   "thumb": f"{base}thumbs/{sid}/{p['slug']}.png"})
    # Extras: ready-made PDFs from extras/, copied to the website as they are
    extra_dir, extra_thumbs = DOCS / "extras", DOCS / "thumbs" / "extras"
    extra_dir.mkdir(parents=True, exist_ok=True)
    extra_thumbs.mkdir(parents=True, exist_ok=True)
    for e in SITE.get("extras") or []:
        src = ROOT / "extras" / e["file"]
        shutil.copy(src, extra_dir / e["file"])
        slug = Path(e["file"]).stem
        thumb = extra_thumbs / f"{slug}.png"
        if shutil.which("pdftoppm") and (not thumb.exists() or thumb.stat().st_mtime < src.stat().st_mtime):
            subprocess.run(["pdftoppm", "-png", "-singlefile", "-scale-to", "360", str(src), str(extra_thumbs / slug)], check=True)
        item = items.setdefault(f"Extras|{e['title']}", {"title": e["title"], "group": "Extras", "kind": "extra", "stages": []})
        for sid in e["stages"]:
            item["stages"].append({"stage": sid, "use": e.get("use", ""), "advice": e.get("advice", ""),
                                   "codes": e.get("codes", ""), "label": "Extra",
                                   "pdf": f"{base}extras/{e['file']}", "thumb": f"{base}thumbs/extras/{slug}.png"})
    groups = SITE["finder"]["groups"]
    data = sorted(items.values(), key=lambda it: (groups.index(it["group"]) if it["group"] in groups else 99, it["title"]))
    DOCS.mkdir(exist_ok=True)
    (DOCS / ".nojekyll").write_text("")
    shutil.copy(ROOT / "assets" / "cedow-logo-white.png", DOCS / "cedow-logo-white.png")
    (DOCS / "index.html").write_text(render("finder.html.j2", site=SITE, stages=stages, groups=groups,
                                            data_json=json.dumps(data, ensure_ascii=False).replace("</", "<\\/"), base=base),
                                     encoding="utf-8")
    print(f"built tool finder: {len(data)} items -> docs/index.html")


def main(args):
    want_pdf = "--pdf" in args
    names = [a for a in args if not a.startswith("--")]
    stage_files = sorted(p for p in (ROOT / "stages").glob("*.yaml") if not p.name.startswith("_"))
    if names:
        stage_files = [ROOT / "stages" / f"{a.removesuffix('.yaml')}.yaml" for a in names]
    order = SITE["finder"]["stage_order"]
    built = [build_stage(p) for p in stage_files]
    built.sort(key=lambda b: order.index(b[0]["id"]) if b[0]["id"] in order else 99)
    if want_pdf:
        for b in built:
            make_pdfs(*b)
    if not names:
        build_finder(built)


if __name__ == "__main__":
    main(sys.argv[1:])
