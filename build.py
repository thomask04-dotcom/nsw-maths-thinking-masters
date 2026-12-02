#!/usr/bin/env python3
"""Build the thinking masters for every stage.

    python build.py                    # all stages in stages/
    python build.py early-stage-1      # one stage

For each stage this writes:
    output/<stage>/<stage>-print.html   open in a browser, Print > Save as PDF (A4, margins: none)
    output/<stage>/canvas/project/...   files for the Claude design canvas
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml
from jinja2 import ChainableUndefined, Environment, FileSystemLoader

ROOT = Path(__file__).parent
FONTS_URL = "https://fonts.googleapis.com/css2?family=Andika:wght@400;700&family=Inter:wght@400;600;700&display=swap"

# Canvas layout: A4 artboards, 80px apart, 120px between rows.
W, H, GAP_X, GAP_Y, PER_ROW = 794, 1123, 80, 120, 4

# ChainableUndefined: a missing option (e.g. master.options.rows) falls back to the template default.
env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=False,
                  undefined=ChainableUndefined, keep_trailing_newline=True)


def render(template, **ctx):
    return env.get_template(template).render(fonts_url=FONTS_URL, **ctx).strip() + "\n"


def board(i, title, page, per_row):
    return {"x": (i % per_row) * (W + GAP_X), "y": (i // per_row) * (H + GAP_Y),
            "w": W, "h": H, "title": title, "page": page, "paper": "a4"}


def build_stage(path):
    stage = yaml.safe_load(path.read_text(encoding="utf-8"))
    sid = stage["id"]
    out = ROOT / "output" / sid
    project = out / "canvas" / "project"
    project.mkdir(parents=True, exist_ok=True)
    by_number = {m["number"]: m for m in stage["masters"]}

    student_pages, teacher_pages, boards, order = [], [], {}, []

    # Student masters
    for i, m in enumerate(stage["masters"]):
        m.setdefault("options", {})
        page = render(f"students/{m['template']}.html.j2", stage=stage, master=m)
        student_pages.append({"title": m["title"], "html": page})
        (project / m["file"]).write_text(render("wrapper.html.j2", title=m["title"], page=page), encoding="utf-8")
        boards[m["file"]] = board(i, f"{m['number']} · {m['title']}", "student", PER_ROW)
        order.append(m["file"])

    # Teacher overview + notes pages
    teacher = [("T0", "How to use these masters", stage["overview"]["file"], "teacher/overview.html.j2", {})]
    for n, np in enumerate(stage["notes_pages"], start=1):
        sections = [{"number": k, "title": by_number[k]["title"], "notes": by_number[k]["notes"]} for k in np["masters"]]
        label = " + ".join(s["title"] for s in sections)
        teacher.append((f"T{n}", f"Notes: {label}", np["file"], "teacher/notes.html.j2", {"sections": sections}))
    for i, (tag, title, file, tpl, extra) in enumerate(teacher):
        page = render(tpl, stage=stage, page_tag=tag, **extra)
        teacher_pages.append({"title": title, "html": page})
        (project / file).write_text(render("wrapper.html.j2", title=title, page=page), encoding="utf-8")
        boards[file] = board(i, f"{tag} · {title}", "teacher", len(teacher))
        order.append(file)

    # Canvas index
    canvas = stage.get("canvas") or {}
    rows = -(-len(stage["masters"]) // PER_ROW)
    index = {
        "v": 3,
        "createdOnFiles": {"v": 1, "at": canvas.get("created") or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")},
        "title": canvas.get("title") or f"{stage['name']} Maths Thinking Masters",
        "launch": {"view": "canvas", "page": "student"},
        "pages": [{"id": "student", "name": "Student masters"}, {"id": "teacher", "name": "Teacher notes"}],
        "boards": boards,
        "order": order,
        "notes": {
            "studentTitle": {"x": 0, "y": -320, "text": f"{stage['name']} · Student blackline masters (A4)",
                             "kind": "title1", "maxW": PER_ROW * W + (PER_ROW - 1) * GAP_X, "page": "student"},
            "teacherTitle": {"x": 0, "y": -320, "text": f"{stage['name']} · Teacher notes (A4)",
                             "kind": "title1", "maxW": len(teacher) * W + (len(teacher) - 1) * GAP_X, "page": "teacher"},
        },
        "designSystems": [],
    }
    (project / "canvas.json").write_text(json.dumps(index, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # One printable file with every page
    (out / f"{sid}-print.html").write_text(
        render("print.html.j2", stage=stage, student_pages=student_pages, teacher_pages=teacher_pages), encoding="utf-8")
    print(f"built {sid}: {len(student_pages)} student masters, {len(teacher_pages)} teacher pages -> {out.relative_to(ROOT)}")


def main(args):
    stage_files = sorted(p for p in (ROOT / "stages").glob("*.yaml") if not p.name.startswith("_"))
    if args:
        stage_files = [ROOT / "stages" / f"{a.removesuffix('.yaml')}.yaml" for a in args]
    for p in stage_files:
        build_stage(p)


if __name__ == "__main__":
    main(sys.argv[1:])
