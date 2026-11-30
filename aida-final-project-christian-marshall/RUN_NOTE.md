# Run note: how to reproduce the analysis

AIDA 1141 Final Professional Project · Retail Inventory Reordering and MOQ Analysis

## Folder contents

| Path | What it is |
|---|---|
| `README.md` | Project overview, folder guide and quick start |
| `Christian-project-plan.md` | Problem, user, decision, scope and exclusions, success criterion, alternatives, method fit, lead time, risks, changes |
| `Christian-course-contribution-map.md` | AIDA 1141 contribution and the ten deliverables with their locations |
| `Christian-functional-requirements.md` | 15 functional requirements with tests, expected and actual results |
| `Christian-data-sources.md` | Data source, permission, row meaning, fields, exploratory analysis, limits |
| `Christian-evaluation.md` | Baseline, method, results, failure case, changed-setting check |
| `Christian-decision-brief.md` | Finding and recommendation for a store manager |
| `Christian-responsible-use.md` | Privacy, bias, risks, oversight, when not to use |
| `Christian-ai-use.md` | AI tools used and how results were checked |
| `Christian-retrospective.md`, `Christian-demo-plan.md` | Reflection and presentation plan |
| `manifest.json` | List of every file in the submission |
| `requirements.txt` | Python packages: scikit-learn, numpy, matplotlib |
| `src/generate_synthetic_data.py` | Creates the synthetic dataset in `data/` (seed 1141) |
| `src/reorder_analysis.py` | The analysis: data check, exploratory summary, recommendations, demand check, replay, changed-setting check, figures |
| `src/check_requirements.py` | Runs a test for each functional requirement and saves the actual results |
| `data/` | `products.csv` (25 rows), `daily_sales.csv` (4,550 rows) |
| `tests/test_reorder_logic.py` | 33 unit tests |
| `evidence/run-output.txt`, `evidence/test-output.txt` | Saved output of the last run and test run |
| `evidence/functional_requirements_check.txt` | Output of the functional requirements check |
| `evidence/tables/` | 7 tables (CSV): data check, exploratory summary, 4 result tables, functional requirements check |
| `evidence/figures/` | 6 figures (PNG) used in `Christian-data-sources.md` and `Christian-evaluation.md` |
| `app/reorder-checker.html` | Browser page applying the same rule to products entered by hand |
| `presentation/` | Slides (`AIDA1141_FinalProject_Presentation.pptx`), demo notes (`final-demo-notes.md`) and outline (`presentation-outline.md`) |
| `project-charter.md`, `scope-matrix.md`, `project-progress.md` | Course planning and progress record |
| `README.md`, `courses/AIDA-1141/README.md` | Workspace README and the course brief (from the instructor) |
| `src/make_manifest.py` | Rebuilds `manifest.json` from the files actually in the folder |

## How to run

From the project folder (the repository root), with Python 3.10 or newer:

```
pip install -r requirements.txt
python src/generate_synthetic_data.py
python src/reorder_analysis.py
python -m unittest discover -s tests -v
python src/check_requirements.py
```

- **The generator** is only needed if `data/` is missing. With the same seed it rewrites identical files.
- **The analysis** first checks the raw data (section 0). If it finds a blank, a negative or non-numeric value, a duplicate, a missing sales day, or a zero MOQ or lead time, it stops with a message and analyses nothing. Otherwise it prints the exploratory summary (0b) and sections 1–4, and writes `evidence/tables/` and `evidence/figures/`. A run takes a few seconds.
- **To save the evidence files** in Windows PowerShell, use UTF-8:
  `python src/reorder_analysis.py | Out-File -Encoding utf8 evidence\run-output.txt` and
  `python -m unittest discover -s tests -v 2>&1 | Out-File -Encoding utf8 evidence\test-output.txt`.
- **The requirements check** runs each functional requirement's test after the analysis and writes `evidence/functional_requirements_check.txt`. FR-15 (the checker page) runs automatically only if Node.js is installed; otherwise it reports "In progress" with manual steps.
- **The checker page** opens in any browser (`app/reorder-checker.html`). It needs no server.
- **Before zipping for D2L**, run `python src/make_manifest.py` so `manifest.json` lists exactly the files in the folder.

## Settings

All settings are at the top of `src/reorder_analysis.py`:

| Setting | Default | Meaning |
|---|---|---|
| `RECENT_WINDOW_DAYS` | 28 | Days of sales used for the average |
| `HOLDOUT_DAYS` | 28 | Last days held back for the demand check |
| `COVER_DAYS` | 30 | An order covers the lead time plus this many days |
| `EXCESS_COVER_DAYS` | 60 | More stock than this after ordering = likely excess |
| `BACKTEST_DAYS` | 84 | Days replayed in the store-rule comparison |
| `START_COVER_DAYS` | 14 | Assumed starting stock for the replay, in days of demand |
| `TREND_FIT_DAYS` | 56 | Days the regression model is trained on |
| `DELIVERY_DELAY_DAYS` | 0 | Replay only: days each delivery arrives after the planned lead time |
| `START_ESTIMATE_DAYS` | 28 | Days used to size the replay's starting stock; fixed so every changed-setting run starts the same |
| `SENSITIVITY_RUNS` | 7 changes | The one-change-at-a-time runs in the changed-setting check, including deliveries 3 days late |

The checker page uses the same fixed rule (28 days, 30 days of cover, 60-day excess limit). On all 25 products (FR-15 in the requirements check), the page and the script give identical results.
