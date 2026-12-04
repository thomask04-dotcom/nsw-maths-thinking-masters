# NSW Maths Thinking Masters

Printable blackline masters that help students **show their mathematical thinking**, with teacher notes. They are built from the NSW Mathematics K–10 Syllabus (2022).

Each stage gets the same set of open templates:

| # | Master | What it is |
|---|--------|-----------|
| 1 | Number thinkboard | One number shown many ways |
| 2 | Part–part–whole thinkboard | A whole split into two parts |
| 3 | Blank thinkboard | Made it / drew it / said it / numbers and words, for any task |
| 4 | Who is correct? | Two friends’ answers, then decide and justify |
| 5 | Same and different | Compare any two things |
| 6 | Always, sometimes, never | Test an idea |
| 7 | Open it up | Find lots of ways |
| 8 | Convince me | Prove a claim |

Plus a teacher overview page and teacher notes (purpose, how to use it, questions to ask, ideas for each focus area, what to look for).

### Tools

Each stage also has a set of **tools**: the models and representations named in the NESA teaching advice, ready to print. Each stage includes the ones that suit it, and a **Tools guide** teacher page explains what each is for and what the teaching advice says about it.

| Group | Tools |
|---|---|
| Thinking and vocabulary | Frayer model · Examples and non-examples · Number talk recording sheet · Problem-solving scaffold |
| Number | Number charts (filled and blank) · Numeral track and number line · Bead string and empty number line · Rekenrek · Jump and split strategies · Array dot paper · Area model (multiplication: 1×2, 1×3, 2×2, 2×3 digits; division in 2–4 chunks) · Bar models (part–part–whole, comparison, equal parts, times as many, 10-part tape diagram) · Fraction strips · Fraction number lines |
| Measurement and space | Make, mark and move unit strip · Square grid paper · Isometric dot paper · Grid map · Coordinate plane · Clock faces · Calendar · Equal-arm balance |
| Statistics and probability | Tally sheet · Picture / column / line graph · Dot plot · Two-way table · Spinners |
| Visual supports | First–then board · Visual schedule |

The tool library is `stages/_tools.yaml` (one entry per tool: title, template, “use it for”, teaching-advice note, default options). A stage picks tools under `tools:` and can override anything:

```yaml
tools:
  - frayer
  - {id: number-chart-120, from: number-chart, title: "Number chart 1–120", codes: "MA1-RWN-01", options: {rows: 12}}
```

Tool options: `number-chart` start, rows, blank, bottom_up · `track-and-line` max · `bead-string` beads · `jump-split` show_split · `array-grid` dots, sentence · `area-model` rows, cols, problems · `area-model-division` parts, problems · `bar-model` kind (part-whole, compare, equal-parts, times), parts, problems · `fraction-strips` / `fraction-lines` denominators, labels · `unit-strip` units, unit_px, strips, numbered · `square-grid` cm · `grid-map` size · `coordinate-plane` quadrants (1 or 4), max · `clock-faces` numbers, minute_marks, digital · `calendar` days · `balance` sentences · `tally` rows · `graph` kind (picture, column, line), categories, levels · `dot-plot` max, start, step, labels · `spinners` parts · `visual-schedule` rows · `frayer` labels.

Stages: **Early Stage 1**, **Stage 1**, **Stage 2** and **Stage 3** (K–6).

---

## How it fits together

```
templates/         the LAYOUT, shared by every stage
  macros.html.j2     building blocks: ten frame, panels, task box, scribe box, icons…
  base_student.html.j2   Name/Date line, page size, footer on every student sheet
  students/          one file per master
  tools/             one file per tool
  teacher/           overview page and notes pages
stages/            the CONTENT, one file per stage
  early-stage-1.yaml   outcome codes, wording, options, teacher notes
  _new-stage-template.yaml   copy this to start a new stage
  _tools.yaml          the shared tool library
build.py           combines the two (python build.py --pdf also makes PDFs and previews)
site.yaml          tool finder settings (website address, title, groups)
assets/            Catholic Education Diocese of Wollongong logo files
docs/              the website: tool finder, PDFs, previews (GitHub Pages)
output/            what the build makes (don’t edit by hand)
  early-stage-1/early-stage-1-print.html   every page, ready to print
  early-stage-1/canvas/project/…           files for the Claude design canvas
```

- **To change something on every sheet for every stage** (e.g. a bigger Name line, a new “I know because I…” option, a different font), edit `templates/`.
- **To change one stage** (outcome codes, prompts, teacher notes, how many ten frames), edit that stage’s file in `stages/`.

## Editing on github.com (no software needed)

1. Open the file (e.g. `stages/early-stage-1.yaml`), click the pencil icon, edit and **Commit changes**.
2. The **Build** action runs automatically and updates everything in `output/` within a minute or two. Watch it under the **Actions** tab.
3. Download `output/<stage>/<stage>-print.html`, open it in Chrome or Edge, and choose **Print → Save as PDF** (paper: A4, margins: none, background graphics: on).

YAML tips: keep the indentation as it is (spaces, not tabs), and wrap text in `"double quotes"`. You can use `<b>bold</b>` and `<i>italic</i>` in the text.

## Building on your own computer

```
pip install -r requirements.txt
python build.py                  # every stage
python build.py early-stage-1    # one stage
```

## Adding a new stage

1. Copy `stages/_new-stage-template.yaml` to e.g. `stages/stage-1.yaml`.
2. Fill in the outcome codes, prompts and teacher notes from the syllabus and teaching advice for that stage.
3. Commit. The build makes `output/stage-1/`.

## Options each master understands

Set these under `options:` for a master in a stage file. Leave one out to use the default.

| Master | Option | Default | Example |
|---|---|---|---|
| number-thinkboard | `panels` | draw, tenframes, fingers, write | any four of: draw, tenframes, fingers, write, base10, partition, numberline, placevalue, properties, fdp |
| | `pv_columns` | Th, H, T, O | `["TTh", "Th", "H", "T", "O", ".", "t", "h"]` (`.` is the decimal point) |
| | `number_box_width` | 120 | `170` for long numbers |
| | `numberline_hint` | Mark your number… | any sentence |
| | `ten_frames` | 2 | `1` for numbers to 10 |
| | `show_neighbours` | true | `false` hides the One less / One more row |
| | `neighbour_labels` | One less, My number, One more | `["10 less", "My number", "10 more"]` |
| part-whole | `ten_frames` | 1 | `2` for wholes to 20 |
| | `sentences` | `[["and", "makes"]]` | `[["+", "="], ["−", "="]]` for related facts (Stage 1) |
| | `prompt` | Make the whole… | any sentence |
| | `model` | circles | `bar` for a bar model |
| | `bar_parts` | 2 | `4` for quarters, `5` for fifths |
| | `left_panel` | ten frame | `numberline` |
| | `story_heading` / `story_hint` | Tell a story / Draw a story… | Write a word problem / … |
| always-sometimes-never | `rows` | 3 | `2` for more room |
| open-it-up | `ways` | 6 | `4` or `8` |
| convince-me | `strategies` | counted, matched, moved them… | any list |

Every master also accepts `heading:` to change its big title.

### Stage-wide wording (`voice:`)

Set once at the top of a stage file to change the instructions on every sheet. Early Stage 1 uses the defaults (teacher scribes). Stage 1 asks students to write their own thinking:

| Key | Where it appears | Default |
|---|---|---|
| `scribe` | under the dashed “tell” boxes | Teacher scribes the student’s words. |
| `scribe_or_write` | Convince me, “My words” box | Student writes, or teacher scribes the student’s words. |
| `tell` | Same and different boxes | Draw, point or tell. Your teacher can write your words. |
| `said_it_heading` / `said_it` | Blank thinkboard, third panel | I said it / Tell your teacher what you did… |

## The Claude design canvas

`output/<stage>/canvas/` holds the same pages in the format used by Claude’s design canvas, where they can be viewed, edited and exported. These files only display inside the canvas. Opened straight from GitHub they won’t look right, so use the print file to view or print. To update a canvas after changes here, ask Claude to “publish output/early-stage-1/canvas to the canvas”. The canvas link for each stage is in its stage file. If you edit a page directly on the canvas, ask Claude to copy that change back into the templates, so the repository stays the source of truth.

## Tool finder (website) and Google Sites

`docs/index.html` is a searchable **tool finder**: every master, tool and teacher page, filterable by stage and type, with a preview and a PDF for each stage. GitHub Pages publishes the `docs/` folder as a website.

**One-time setup (turn on GitHub Pages):**
1. In this repository on github.com, open **Settings → Pages**.
2. Under **Build and deployment**, choose **Deploy from a branch**, branch **main**, folder **/docs**, then **Save**.
3. After a minute or two the finder is live at
   **https://thomask04-dotcom.github.io/nsw-maths-thinking-masters/**

**Add it to Google Sites:**
- **By URL (recommended):** in your Google Site, **Insert → Embed → By URL**, paste the address above, choose **Whole page**, then drag the box taller.
- **Embed code:** **Insert → Embed → Embed code**, and paste:

```html
<iframe src="https://thomask04-dotcom.github.io/nsw-maths-thinking-masters/" title="Maths Thinking Tools" style="width:100%;height:1800px;border:0"></iframe>
```

The finder, PDFs and previews update themselves whenever the Build action runs (any change to `templates/`, `stages/`, `assets/`, `site.yaml` or `build.py`). To rebuild them on your own computer: `python build.py --pdf` (needs Google Chrome and `poppler-utils`).

## Extras

Ready-made PDFs (such as the problem-solving placemats) go in `extras/` and are listed in `site.yaml` under `extras:` with a title, stages and description. They appear in the tool finder’s **Extras** group exactly as supplied.

## Font and fractions

Every page and the tool finder use **Lato** (Google Fonts). Fractions written anywhere in the stage files or tool library, as `3/4` or `¾`, are shown stacked, with the numerator directly over the denominator (`stack_fractions` in `build.py`). Fraction strips and labelled fraction number lines are drawn stacked too.

## Branding

Every page carries the Catholic Education Diocese of Wollongong mark and name in its footer (`brand_footer` in `templates/macros.html.j2`; logo files in `assets/`). The tool finder uses the white logo on navy. Change the footer once there and every page, for every stage, follows.

## Source

NESA, *Mathematics K–10 Syllabus (2022)*: outcomes, content and teaching advice. Outcome codes and teaching advice references are noted on each page.
