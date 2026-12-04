# FTT Lessons (Singapore Final Theory Test study site)

A static study website for the Final Theory Test (Class 3 / 3A), in the same style as the LAW302 Conflict Lessons site: plain-English boxes, pictures, flowcharts, memory hooks and a large bank of multiple-choice questions with every option explained.

- **Start Here**, then **15 lessons** that follow the official handbook in order, and **Lesson 16** on what the 23 official Traffic Police practice sets mark as correct.
- **Pictures** page: every diagram and flowchart in one place.
- **Mock test**: pick the lessons (one, a few or all) and the length (10, 20, 30, 50 like the real test, or every question in those lessons). One minute per question, pass at 90% (45 of 50). Right or wrong can show straight after each answer, with the full explanation, or only at the end like the real test. Keys: A–D or 1–4 to answer, → or Enter for the next question, ← to go back.
- **Full explanations**: every question, wherever it is asked (lesson quizzes, Review, Mock test), shows a longer explanation once answered, a picture when one shows the point, and a link to the lesson section that teaches it.
- **Review**: drill the questions you missed, the ⚑ weak spots from your earlier practice tests, or a random 20.
- **Cheat sheet**: every number and rule on one page.

Open `index.html` in a browser. There is no build step for reading: the HTML files in this folder are the website. Progress is saved in that browser only.

## Where the content comes from

| Source | How it is used |
|---|---|
| *Final Theory of Driving: The Official Handbook* (Traffic Police, published 2 Jan 2026) | The authority for every rule. Lessons restate it in plain words and cite the printed page as a 📖 chip. Nothing is copied word for word and none of its pictures are reused. |
| Your FTE notes (6 pages) | Every point is worked into the matching lesson in a "From your FTE notes" box. Where a note disagrees with the handbook, a red "check this one" box says so. |
| Your earlier practice tests and saved wrong answers | Used only to see which topics and which wrong turns matter. Questions on those points are flagged ⚑. All questions here are newly written. |
| Online research | Test format and recent rule changes, checked against official pages. |
| The 23 official FTT practice sets (Traffic Police, on FormSG) | Read on 2 Dec 2026 and compared with every lesson. Lesson 16 links to each set and covers the answers that differ from the 2026 handbook or the law (two-second rule and one car length per 16 km/h against the handbook; child under 8 against the law, which goes by height). Nothing is copied from the sets. |

The diagrams are original drawings (SVG) made for this site.


## Folder layout

| Path | What it is |
|---|---|
| `index.html`, `start.html`, `l01.html` … `l16.html`, `pictures.html`, `mock.html`, `review.html`, `cheatsheet.html` | The built website (generated; don't edit by hand) |
| `assets/style.css`, `assets/app.js` | Styling (light and dark) and the quiz / mock-test engine |
| `assets/questions.js` | Every MCQ (generated) |
| `src/lessons/*.md` | The lesson text, flowcharts and questions: edit these |
| `src/explain/*.json` | The full explanation, picture and section of every question, one file per lesson |
| `assets/figs.js` | The pictures used only in explanations (generated) |
| `src/figs/*.svg` | The diagrams |
| `src/cheatsheet.md` | The cheat sheet |
| `build.py` | Rebuilds the HTML (Python 3 standard library only) |

## Editing and rebuilding

```bash
python3 build.py
```

To check one lesson without writing anything:

```bash
python3 build.py --check src/lessons/l05.md
```

## Lesson markup (in `src/lessons/*.md`)

Front matter at the top of each file:

```
---
title: Slopes and hills
short: Slopes and hills
big: One or two sentences with the single most important idea of the lesson.
pages: 33, 60–61, 82–84
---
```

- `# Title` starts a numbered section (it appears in the side menu). `## Title` is a sub-heading.
- Ordinary markdown: paragraphs, `- ` bullets, `1. ` numbered lists, `| tables |`, `**bold**`, `*italic*`, `==highlight==`.
- `{HB 45}` or `{HB 45-47}` shows a 📖 chip for the **printed** page of the official handbook.
- `[[L:l08]]` links to a lesson (`[[L:l08|slopes]]` with your own label).
- `[label](https://…)` links to an outside page (opens in a new tab).
- Boxes, each closed by a line with only `:::`

| Box | Shown as | Use it for |
|---|---|---|
| `:::eli5` | ★ In plain English | An everyday analogy for the idea |
| `:::plain` | 📖 The handbook, in everyday words | The rules of the section as short bullets |
| `:::notes` | 📝 From your FTE notes | The matching points from the FTE notes |
| `:::check Title` | ⚑ Notes v handbook: check this one | A note that disagrees with the handbook |
| `:::weak Title` | ⚑ You missed this before | A point the user got wrong in earlier practice |
| `:::exam Title` | 🎯 How the FTT asks it | The typical wording and the wrong options that tempt |
| `:::trap Title` | ⚠ Trap | A common mix-up |
| `:::example Title` | ✎ On the road | A short concrete scenario |
| `:::memory Title` | 🧠 Memory hook | A mnemonic |
| `:::why Title` | ? Why it matters | The reason behind a rule |
| `:::words` | 📖 Words to know first | A two-column table of terms |
| `:::note Title` | ℹ Note | Anything else |
| `:::card Title \| source line` | A card; numbered lines become steps | A drill or sequence |

### Pictures

```
:::fig slope-parking | Parking on a slope | Wheels and gear, facing uphill and downhill
:::
```

inlines `src/figs/slope-parking.svg`. Optional lines inside the box are shown as extra caption text.

### Flowcharts

```
:::flow Title | caption
start Where the chart begins
ask A question?
  yes Text of the first box on the yes branch
    end What to do
  no stop What not to do
:::
```

Indent by two spaces per level. Node types: `start`, `step`, `ask`, `end` (green), `stop` (red), `goto`, `note`. Branches under an `ask` are `yes`, `no` or `[Any label]`.

### Questions

Inside `:::quiz Title` (a quick check after a section) or `:::test` (the end-of-lesson test):

```
? SLOPES · PARKING ⚑ | You park facing downhill. Which gear should you leave the car in?
! slope-parking
+ Reverse gear || Correct. Facing downhill, reverse gear holds the car against rolling forward.
- 1st gear || 1st gear is for a car parked facing uphill.
- Neutral || Neutral gives no holding effect at all.
> Think of the gear that pushes against the direction the car wants to roll.
```

- `? TAG | question` : the tag is shown as a small pill. Add `⚑` to the tag for a weak spot.
- `! figure-name` (optional) shows a picture with the question.
- Exactly one `+` option and two `-` options (the real FTT gives three choices). Every option needs ` || why`.
- `> hint` is optional.

### Full explanations (in `src/explain/<lesson>.json`)

```json
{"l04-f9e9821d": {"more": "**Down quickly, up slowly.** Pressing the clutch ...", "fig": "l04-acg", "sec": 3}}
```

- The key is the question id (`<lesson>-` + the first 8 hex digits of the SHA-1 of the question text, as written in the `.md`), so **rewording a question gives it a new id** and its explanation drops off: the build prints how many questions have one. `python3 build.py --export all.json` writes every question with its id, section and picture name.
- `more`: 45–90 words, only facts the lesson states; the same inline markup as lessons (`**bold**`, `{HB 29}`, `[[L:l08]]`).
- `fig`: a picture from `src/figs/` that shows the point, or `""`. `sec`: the section number (the `# ` headings, counted from 1) the link goes to.

## Drawing rules for `src/figs/*.svg`

- Start with `<svg viewBox="0 0 720 H" xmlns="http://www.w3.org/2000/svg">` (H between 180 and 420) and a `<title>`. No width/height attributes, no `<style>`, no scripts, no `<image>`, no external links.
- Use the shared classes in `assets/style.css` so the picture works in light and dark mode:
  - Text: default is 15px bold in the page ink colour. Sizes `t-s` (13px), `t-l` (18px), `t-xl` (26px). Colours `t-mut`, `t-teal`, `t-amber`, `t-green`, `t-red`, `t-inv` (white, for text on a dark road). Alignment `t-mid`, `t-end`. Never set text smaller than 13px.
  - Road scene: `road`, `road-l`, `kerb`, `pave`, `grass`, `water`, `lane` (dashed white line), `lane-solid`, `lane-y` (yellow), `zebra`.
  - Vehicles: `car` (teal: "you"), `car-b` (amber), `car-c` (red), `car-g` (grey: parked or other), `glass`, `tyre`.
  - Lines and arrows: `ln`, `ln-mut`, `ln-dash`, `ln-teal`, `ln-amber`, `ln-green`, `ln-red`.
  - Fills: `f-card` (panel), `f-grey-s`, `f-teal-s`, `f-amber-s`, `f-green-s`, `f-red-s` (soft panels), `f-ink`, `f-mut`, `f-teal`, `f-amber`, `f-green`, `f-red` (solid), `f-none`.
- Arrowheads: define a marker in `<defs>` and fill its path with one of the solid fill classes.
- Keep every label inside the 720-wide canvas and clear of other shapes; leave at least 8px around text.

## Check log

- **4 Dec 2026.** The whole site (lessons, questions, diagrams, cheat sheet) was checked again against the current handbook file, `ft-eng-2126-revised.pdf` (published 2 Jan 2026; the file the Traffic Police Online Learning Portal links to), and the 2026–27 rule changes were checked against Traffic Police, MHA and LTA pages. Fixed: road users cause *most* accidents, not "nearly all" (p.107); the learner prohibited area now lists all 16 boundary roads (p.110); the 2027 demerit table gives a new threshold for the first suspension only, as the Traffic Police table does; the 13-point bar on a PDL or test is described as not mentioned in the 2027 announcement, not as unchanged; the zone penalty now shows the $500 cap.
- **4 Dec 2026, page-by-page audit.** Every lesson, every question and the cheat sheet were checked page by page against the handbook: two auditors per lesson (site to handbook, and handbook to site), an adversarial check of each finding, then an editor and an independent reviewer. 114 findings were confirmed and fixed (wrong or unclear wording, a few answer explanations, page chips, missing points, pictures that disagreed with the handbook), 38 new diagrams were drawn and 16 existing ones corrected. The copy from before the audit is in `4 Driving/_backup/2026-12-04 FTT before handbook audit/`.

## Publishing

The site is plain HTML, so it can go on GitHub Pages like the other study sites. Nothing in it is copied from the handbook, but it is a personal study aid: check the current handbook on the Traffic Police website before the test.
