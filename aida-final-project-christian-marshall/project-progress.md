# Final-project progress record

**Final project due date: December 7, 2026 (this file). Jomis's final feedback (2026-12-07) gives December 14; confirm on D2L.** Check the course assignment for the exact time and required package. The presentation schedule, peer-review schedule, and peer-review template will be posted in D2L.

Use this file to keep a short record of the evidence you have produced and the next task to complete. Update it at each feedback checkpoint. It is a planning aid, not an additional graded submission. The course rubric and D2L assignment determine the final assessment.

For each row, choose one status: **Not started**, **In progress**, **Ready for feedback**, **Feedback received**, or **Complete**. Link a file, folder, commit, or D2L item as evidence. A commit count alone does not show project quality; reviewers look for a working, checked, well-explained result.

| Week / checkpoint | Evidence to prepare | Status | Evidence path or commit | Feedback / next action |
|---|---|---|---|---|
| 6 — scope and feasibility | Approved or reviewed question; intended user/decision; scope boundary; course contribution; data source/permission; feasibility question. | In progress | `AIDA1141_ScopeProposal_Marshall_C.docx` (D2L proposal submission); `project-charter.md`; `scope-matrix.md`; `data/` | Proposal approved as submitted; charter and scope matrix filled in. Feasibility check done: the synthetic dataset has stock, minimum stock, MOQ, lead time and 182 days of sales, and the analysis runs on it. Next: Jomis confirms the synthetic data is permitted, then mark this row Complete. |
| 8 — data and evidence plan | Data inventory/sample; permission/provenance; method/pipeline plan; baseline; success and quality checks. | In progress | `Christian-data-sources.md`; `Christian-project-plan.md`; `data/`; `src/` | Data card, synthetic dataset, simplified method (4-week average, lead time, 30-day cover, MOQ check), store-rule baseline, MAE check comparing the 4-week average with a scikit-learn LinearRegression trend model, and 33 unit tests are in place; the run is saved. Next: confirm with Jomis that the synthetic data is acceptable, then mark this row Ready for feedback. |
| 10 — working prototype | One repeatable end-to-end run or spatial/vision/analysis workflow with an initial output and short run note. | In progress | `src/reorder_analysis.py`; `evidence/`; `RUN_NOTE.md`; `app/reorder-checker.html` | The end-to-end run works (generate data, run the analysis, seven tables and six figures in `evidence/`), and the run note and the simplified browser page are in place; the page and the script give the same results. Next: rerun on your own machine, save the evidence files there, and commit. Then mark this row Ready for feedback. |
| 12 — validation and revision | Validation/check results; sensitivity or changed-setting comparison; error/limitation; revisions and what changed. | In progress | `Christian-evaluation.md`; `evidence/tables/changed_setting_check.csv`; `evidence/figures/`; `Christian-decision-brief.md` | Changed-setting check (8 runs), seasonal failure case, limitations and revised recommendation written. Next: rerun on your own machine, then mark Ready for feedback at the Week 12 checkpoint. |
| 14 — release candidate | Organized course folders; evidence index; clean-run/release checks; peer review and response; presentation practice. | In progress | `manifest.json`; `RUN_NOTE.md`; `Christian-demo-plan.md`; `presentation/` | Folder organised to the final brief, manifest and slides done. Still to do: personal parts of `Christian-ai-use.md` and `Christian-retrospective.md`, peer review received 2026-12-01 (Review 1); Review 2 and presentation practice still to do. |
| 15 — final handoff | Final course packages; submission manifest; D2L submission evidence; in-class presentation; final limitation and next step. | In progress | `manifest.json`; `Christian-evaluation.md` (limits and next steps) | Final formative feedback received 2026-12-07 (not a grade). Next: confirm the due date on D2L; rerun checks after edits; rebuild the manifest; decide on repository sharing; practise the demonstration. |

## How to ask for feedback

Email the instructor before a scheduled checkpoint if you need guidance. Include the repository link, exact course folder and file or commit to review, what you have already tried, and one or two specific questions. Do not send credentials or restricted data.

## Completion rule

All final-project work ends by the end of Week 15. Present in class in Week 14 or Week 15. No project work or final exam is scheduled in Week 16.
