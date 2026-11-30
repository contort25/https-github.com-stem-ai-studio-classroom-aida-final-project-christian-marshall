# Demo plan

In-class presentation, December 1–11 (schedule from the instructor). About 8 minutes, then questions.

## Following the course's six presentation steps

| Step | What I will show | Evidence on screen | Slides | Time |
|---|---|---|---|---|
| 1. Introduce the project | Problem, user (store or purchasing staff), decision owner (store manager), the solution, scope and exclusions, success criterion | `Christian-project-plan.md` §1–5 | 1–2 | 1 min |
| 2. Demonstrate the work | **Live:** the checker page with the example products, then one live change (Granola Bars stock 35 → 5 flips it to reorder, order 120, MOQ enough). Then run `python src/reorder_analysis.py` and show section 0 (data check) and section 1 | `app/reorder-checker.html`; terminal (slide 5 screenshot as backup) | 3–5 | 2 min |
| 3. Explain the course contribution | AIDA 1141 only: the ten deliverables and where each is | `Christian-course-contribution-map.md` | 12 | 30 sec |
| 4. Show evidence | **Trace one result** (Hand Soap, below); baseline comparison (MAE, replay); changed-setting check including late deliveries; where the evidence is | `Christian-evaluation.md`; `evidence/tables/reorder_recommendations.csv`; figures 1–4 | 6–10 | 2.5 min |
| 5. Limitations and responsible use | Seasonal failure case; late deliveries; synthetic data; stock vs service; the manager decides | `Christian-evaluation.md` (limits); `Christian-responsible-use.md`; figure 5 | 11 | 45 sec |
| 6. Answer questions | Choices, a challenge, what I learned, how I checked AI-assisted work | `Christian-retrospective.md`; `Christian-ai-use.md`; `Christian-functional-requirements.md` | 13 | — |

## Tracing one result to its evidence: Hand Soap

1. **On the page:** Hand Soap is marked *Reorder*, needs 186, the MOQ is 900, and the order would last about 141 days, so it gets *MOQ likely creates excess*.
2. **The same row in `evidence/tables/reorder_recommendations.csv`:** P018, stock 60, reorder point 60.0, needed 186, order 900, cover 140.7.
3. **By hand from `data/`:** 191 units sold in the last 28 days gives 6.8 a day. Multiplied by 6 days' lead time, that's about 41, below the minimum of 60, so the reorder point is 60. Stock is 60, which is at the reorder point, so it reorders. The order needs 6.8 × (6 + 30) ≈ 246 units, minus 60 in stock, so about 186 are needed. Ordering the MOQ gives (60 + 900) ÷ 6.8 ≈ 141 days.
4. **Checked automatically:** FR-04 to FR-07 in `evidence/functional_requirements_check.txt` test these same numbers.