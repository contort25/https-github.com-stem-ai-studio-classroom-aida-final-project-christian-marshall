# Retail Inventory Reordering and MOQ Analysis

AIDA 1141 Final Professional Project · Christian Marshall

## Purpose

A store manager has to decide which products to reorder, how many, and whether a supplier's minimum order quantity (MOQ) is reasonable. The store's current rule, "when stock drops below the minimum, order the MOQ", ignores how fast each product sells and how long delivery takes.

This project compares that rule with a simple data-driven rule based on the last 4 weeks of sales and the supplier's lead time, plus a scikit-learn regression estimate of demand. It uses synthetic data. The output is evidence for the manager's review; nothing is ordered automatically.

**Main result (synthetic data):** the data-driven rule flags 12 of 25 products for reorder, including 3 the store rule misses. It shows that ordering the MOQ would leave excess stock for 3 of them. In an 84-day replay it loses about 75% fewer sales (232 units against 947) while holding about 23% more stock. It is weakest for seasonal products at the end of a season, and when deliveries arrive later than planned.

## Course

**AIDA 1141** (Data Science and Introductory Machine Learning) only. Where each of the ten AIDA 1141 deliverables is: [Christian-course-contribution-map.md](Christian-course-contribution-map.md).

This repository uses its own layout: the project is at the repository root rather than in `courses/AIDA-1141/`. The course brief from the instructor is in `courses/AIDA-1141/README.md`.

## Folder guide

| Path | What it is |
|---|---|
| `Christian-project-plan.md` | Problem, user, decision, scope and exclusions, success criterion, alternatives, method fit, lead time, risks, changes |
| `Christian-course-contribution-map.md` | AIDA 1141 contribution and the ten deliverables, with locations |
| `Christian-functional-requirements.md` | 15 functional requirements, with tests, expected and actual results, and evidence |
| `Christian-data-sources.md` | Data source, permission, fields, preparation, exploratory analysis, limits |
| `Christian-evaluation.md` | Data check, baseline comparison, failure case, changed-setting check, limits, interpretation |
| `Christian-decision-brief.md` | Finding and recommendation for the store manager |
| `Christian-responsible-use.md` | Privacy, permission, bias, risks, human oversight, when not to use |
| `Christian-ai-use.md` | AI tools used, what they did, how the work was checked |
| `Christian-retrospective.md`, `Christian-demo-plan.md` | Reflection; what the presentation will show |
| `RUN_NOTE.md` | Detailed run guide and settings |
| `src/` | `reorder_analysis.py` (the analysis), `generate_synthetic_data.py`, `check_requirements.py`, `make_manifest.py` |
| `data/` | Synthetic `products.csv` and `daily_sales.csv` |
| `tests/` | 33 unit tests |
| `evidence/` | Run and test output, the requirements check, 7 tables and 6 figures |
| `app/reorder-checker.html` | Browser page: enter products and see the same reorder results |
| `presentation/` | Slides with the script in the speaker notes; demo notes |
| `project-charter.md`, `scope-matrix.md`, `project-progress.md` | Course planning and weekly progress record |
| `manifest.json` | Every file in the submission |

## Dependencies

Python 3.10 or newer, and the packages in `requirements.txt` (scikit-learn, numpy, matplotlib). Node.js is optional; it is used only to check the browser page automatically (FR-15).

## How to run

From this folder:

```
pip install -r requirements.txt
python src/reorder_analysis.py
python -m unittest discover -s tests -v
python src/check_requirements.py
```

1. `reorder_analysis.py` checks the data, prints the exploratory summary and the results, and writes `evidence/tables/` and `evidence/figures/`. It stops with a message if the data has blanks, bad values or missing days.
2. The tests should end with `OK`.
3. `check_requirements.py` tests the 15 functional requirements and writes `evidence/functional_requirements_check.txt`.

To inspect without running anything, read `Christian-evaluation.md` and open the files in `evidence/`. To try the rule, open `app/reorder-checker.html` in a browser. To regenerate the data, run `python src/generate_synthetic_data.py`; it produces identical files.

No keys, passwords or personal data are used anywhere in the project.
