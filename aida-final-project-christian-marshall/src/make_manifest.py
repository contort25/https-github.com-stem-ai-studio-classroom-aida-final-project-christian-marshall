"""Rebuild manifest.json: a list of every file in the project folder, for the D2L ZIP.

Run from the project folder (the repository root) just before zipping:
    python src/make_manifest.py

Skips Git, virtual-environment and cache folders. Files without a description below
are still listed; add a description here if you want one.
"""

import hashlib
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", ".ipynb_checkpoints", ".vscode"}
SKIP_SUFFIXES = {".zip", ".pyc"}

DESCRIPTIONS = {
    "README.md": "Project overview, folder guide, dependencies and how to run",
    "courses/AIDA-1141/README.md": "AIDA 1141 course brief (from the instructor)",
    "project-charter.md": "Project charter and dated plan updates",
    "scope-matrix.md": "Scope matrix and feedback log",
    "project-progress.md": "Checkpoint progress record",
    "Christian-project-plan.md": "Problem, user, decision, scope, success criterion, alternatives, method fit, lead time, risks, changes",
    "Christian-course-contribution-map.md": "AIDA 1141 contribution and the ten deliverables with locations",
    "Christian-functional-requirements.md": "15 functional requirements with tests, expected and actual results, evidence",
    "Christian-data-sources.md": "Data source, permission, fields, preparation, exploratory analysis, limits",
    "Christian-evaluation.md": "Data check, baseline comparison, failure case, changed-setting check, limits, interpretation",
    "Christian-decision-brief.md": "Finding, recommendation, uncertainty, when to pause or reject",
    "Christian-responsible-use.md": "Privacy, permission, bias, risks, human oversight, when not to use",
    "Christian-ai-use.md": "AI tools used, what they helped with, how results were checked, what was changed or rejected",
    "Christian-retrospective.md": "What I learned, one challenge and response",
    "Christian-demo-plan.md": "Presentation plan and the result traced to its evidence",
    "RUN_NOTE.md": "Detailed run guide and settings",
    "requirements.txt": "Python packages",
    "manifest.json": "This file",
    ".gitignore": "Files Git should ignore",
    "src/generate_synthetic_data.py": "Generates the synthetic dataset (seed 1141)",
    "src/reorder_analysis.py": "The analysis script",
    "src/check_requirements.py": "Tests the 15 functional requirements and records actual results",
    "src/make_manifest.py": "Rebuilds this manifest",
    "data/products.csv": "25 synthetic products",
    "data/daily_sales.csv": "4,550 rows of synthetic daily sales",
    "tests/test_reorder_logic.py": "33 unit tests",
    "evidence/run-output.txt": "Output of the last analysis run",
    "evidence/test-output.txt": "Output of the last test run",
    "evidence/functional_requirements_check.txt": "Output of the functional requirements check",
    "evidence/tables/data_quality_check.csv": "Data check on the raw files: blanks, bad values, duplicates, missing days",
    "evidence/tables/exploratory_summary.csv": "Per-product exploratory summary and unusual cases",
    "evidence/tables/reorder_recommendations.csv": "Recommendation for every product",
    "evidence/tables/demand_estimate_validation.csv": "Demand estimates vs held-back actuals",
    "evidence/tables/policy_backtest.csv": "84-day replay, store rule vs data-driven rule, per product",
    "evidence/tables/changed_setting_check.csv": "One-setting-at-a-time runs, including late deliveries",
    "evidence/tables/functional_requirements_check.csv": "Functional requirements check results",
    "evidence/figures/fig0_exploratory_sales_and_stock.png": "Weekly sales by demand pattern; days of stock on hand",
    "evidence/figures/fig1_moq_check.png": "MOQ check for flagged products",
    "evidence/figures/fig2_demand_error_by_pattern.png": "Demand estimate error by pattern",
    "evidence/figures/fig3_replay_comparison.png": "Replay: lost sales and stock held",
    "evidence/figures/fig4_changed_setting_check.png": "Changed-setting check",
    "evidence/figures/fig5_seasonal_failure_case.png": "Seasonal failure case",
    "app/reorder-checker.html": "Browser checker page (same rule as the script)",
    "presentation/AIDA1141_FinalProject_Presentation.pptx": "Presentation slides with speaker notes",
    "presentation/final-demo-notes.md": "Final presentation and demo notes",
    "presentation/presentation-outline.md": "Presentation outline",
    "data/README.md": "Note on the data folder",
    "src/README.md": "Note on the src folder",
    "evidence/README.md": "Note on the evidence folder",
}


def main():
    files = []
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT)
        if not p.is_file() or any(part in SKIP_DIRS for part in rel.parts) or p.suffix in SKIP_SUFFIXES:
            continue
        files.append(rel.as_posix())
    if "manifest.json" not in files:
        files.append("manifest.json")
    entries = []
    for f in sorted(files):
        entry = {"path": f, "description": DESCRIPTIONS.get(f, "")}
        if f != "manifest.json":
            data = (ROOT / f).read_bytes()
            entry["bytes"] = len(data)
            entry["sha256"] = hashlib.sha256(data).hexdigest()[:16]
        entries.append(entry)
    manifest = {
        "project": "Retail Inventory Reordering and Minimum Order Quantity Analysis",
        "course": "AIDA 1141 Final Professional Project",
        "author": "Christian Marshall",
        "generated": date.today().isoformat(),
        "files": entries,
    }
    (ROOT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    missing = [f for f in DESCRIPTIONS if f not in files and f != "manifest.json"]
    print(f"manifest.json written: {len(entries)} files")
    if missing:
        print("Expected but not found: " + ", ".join(missing))


if __name__ == "__main__":
    main()
