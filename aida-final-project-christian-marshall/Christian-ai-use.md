# AI Use Declaration

## Tools used

I used Claude (Anthropic) for some assistance during the project, mainly during a longer working session on 2 November 2026, as well as some earlier sessions when developing the original scope proposal.

## How AI was used

Claude was used as a support tool during different stages of the project. It helped with some of the planning, coding, testing and documentation. I provided the original proposal, project requirements and course materials to guide the work.

The main areas where I used assistance were:

| Project area | How AI assisted | My involvement |
|---|---|---|
| Scope proposal | Helped with wording and structure | Chose the topic, prepared the questions for Jomis and submitted the proposal |
| Project planning | Helped organise the charter, scope matrix and progress documents | Provided the approved proposal and reviewed the documents |
| Synthetic data | Assisted with creating the data generation script | Decided to use synthetic data for the project |
| Analysis and testing | Helped develop the analysis code, tests and figures | Reviewed the approach and requested changes where needed |
| Regression model | Suggested using a regression model to connect the project with Labs 2 and 3 | Agreed to include it as supporting evidence |
| Reorder checker | Helped create the HTML checker page | Requested a simpler layout, larger text and dropdown selections |
| Lab 7 integration | Helped incorporate a data quality check into the project | Chose which concept from Lab 7 was relevant |
| Further analysis | Helped with additional analysis following the instructor's feedback on 23 November | Reviewed the feedback and decided which improvements to make |
| Final documents | Assisted with preparing project notes, evaluation documents, presentation materials and supporting evidence | Reviewed and made changes to the submitted material |

## Checking the results

I did not rely on the generated results without checking them. Several checks were included to make sure the project worked as expected.

- **Testing:** The project includes 33 tests covering the reorder calculations, MOQ labels, regression model, data checks and other parts of the system.
- **Consistency:** The checker page was compared against the main analysis script using all 25 products. Both produced matching results.
- **Requirements:** All 15 functional requirements were checked and the results were saved as evidence.
- **Corrections:** During the additional analysis, an issue was identified where the starting stock was changing depending on the sales window. This was corrected and another test was added.
- **Data consistency:** The synthetic data can be regenerated using the same seed, producing the same results.
- **Reviewing findings:** Results and figures were checked against the actual data before being included in the project documents.
- **Avoiding unnecessary changes:** The original settings were kept even when an alternative setting produced better results, rather than changing the defaults simply to improve the findings.

## Decisions and changes I made

I made several decisions about the direction and features of the project during development.

The first version included more features than I wanted, so I asked for it to be simplified to better match my original proposal. This included removing features such as safety stock, service levels, CSV importing and exporting, and a more complicated settings panel.

I also agreed to include lead time as an additional input because it was relevant to the reorder calculations.

For the checker page, I requested dropdown selections for the product, category and supplier rather than requiring everything to be entered manually. I also asked for the layout to be made clearer and easier to use.

The regression model was kept as supporting evidence, while the four-week average remained the main method used to make reorder recommendations.

## Responsibility

I am responsible for the final submitted project. I made the main decisions about its direction, provided the requirements, reviewed the results and requested changes throughout development. I understand that AI assistance does not replace my responsibility for the accuracy and quality of the work I submit.
