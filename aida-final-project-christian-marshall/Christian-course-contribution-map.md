# Course contribution map

AIDA 1141 Final Professional Project · Christian Marshall · last updated 2026-11-23

I am enrolled in **AIDA 1141 only**, so there is one contribution. This repository uses its own layout: the project files are at the repository root, not in `courses/AIDA-1141/`. Every path below is from the repository root, and the folder guide is in `README.md`.

## Contribution

| Course | What this part accomplishes | What I did | Evidence and outputs | Location |
|---|---|---|---|---|
| AIDA 1141 | Identify which retail products need reordering, and whether the supplier's MOQ fits expected demand, so a store manager can decide what to order | Compared the store's current rule with a recent-sales and lead-time rule, and a scikit-learn regression demand estimate, on synthetic data; checked and explored the data first; evaluated with held-back sales, an 84-day replay, a changed-setting check and a seasonal failure case | Baseline, working analysis, exploratory summary, evaluation tables and figures, decision brief, checker page, functional requirements check | `src/`, `data/`, `evidence/`, `app/`, and the `Christian-*.md` documents at the root |

## AIDA 1141 deliverables

| # | Deliverable | Status | Location | Remaining work |
|---|---|---|---|---|
| 1 | Decision and analysis plan | Complete | `Christian-project-plan.md` (problem, user, decision, question, scope, success criterion, alternatives) | None |
| 2 | Prepared data | Complete | `data/`, `src/generate_synthetic_data.py`, `Christian-data-sources.md`, data check in `evidence/tables/data_quality_check.csv` | None |
| 3 | Exploratory analysis | Complete | `Christian-data-sources.md` (Exploratory analysis), `evidence/tables/exploratory_summary.csv`, `evidence/figures/fig0_exploratory_sales_and_stock.png` | None |
| 4 | Baseline | Complete | Store rule and full-history average: `Christian-project-plan.md` §6, `src/reorder_analysis.py` (`simulate_policy` baseline, `baseline_daily_demand`) | None |
| 5 | Working analysis or model | Complete | `src/reorder_analysis.py`, `app/reorder-checker.html`, outputs in `evidence/` | None |
| 6 | Method explanation | Complete | `Christian-project-plan.md` §7 (method and fit per demand pattern) and §8 (lead time) | None |
| 7 | Evaluation and comparison | Complete | `Christian-evaluation.md`, `evidence/tables/demand_estimate_validation.csv`, `evidence/tables/policy_backtest.csv`, figures 1–3 | None |
| 8 | Error or changed-setting check | Complete | `Christian-evaluation.md` (seasonal failure case; changed-setting check including late deliveries), `evidence/tables/changed_setting_check.csv`, figures 4–5 | None |
| 9 | Decision brief | Complete | `Christian-decision-brief.md`, with `Christian-responsible-use.md` | None |
| 10 | Run and demonstration package | In progress | `README.md`, `RUN_NOTE.md`, `requirements.txt`, `manifest.json`, `Christian-demo-plan.md`, `presentation/` | Rerun on my own machine before submission; rebuild the manifest; practise the demonstration |

## Course-specific checks

| Check from the course requirements | Where it is |
|---|---|
| Alternatives and scope: compare options, explain the selected scope | `Christian-project-plan.md` §4 (exclusions with reasons) and §6 (alternatives) |
| Evaluation: checks, baseline comparison, error or changed setting, and what they mean for the decision | `Christian-evaluation.md` (data check, comparison, failure case, changed settings, limits, interpretation) |
| Handoff: file list or manifest | `manifest.json` (rebuild with `python src/make_manifest.py`) |
| Handoff: retrospective | `Christian-retrospective.md` |
| Handoff: demonstration plan | `Christian-demo-plan.md` |
| Handoff: responsible-use discussion | `Christian-responsible-use.md` |
| Handoff: AI-use statement | `Christian-ai-use.md` |
| Functional requirements (overall solution, separate from deliverables) | `Christian-functional-requirements.md`; results in `evidence/functional_requirements_check.txt` |

## How the work connects

The data check and exploratory summary (deliverables 2–3) show what the data looks like before any method is used. That explains why the method fits steady and trending products but not intermittent or seasonal ones (deliverable 6). The baseline and selected method (4–5) are compared on the same products and period (7). The changed-setting check and failure case (8) show where the result is fragile, especially late deliveries and seasonal products. The decision brief (9) turns that into a recommendation a manager can act on, with the conditions for human review.
