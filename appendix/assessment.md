---
title: "Appendix A. Assessment"
---

The assessment has four components. All written work must cite its sources using the course's author-year style, and all numbers must be reproducible: quantitative work is submitted with the notebook that produces it, executed from top to bottom.

## A.1 Crisis case study report (30%, individual)

Choose one crisis episode, either from the course or from the Laeven-Valencia table (`data/events/laeven_valencia_2026.csv`), and analyse it in a report of at most 3,000 words, excluding references, figures and tables. The report should address four questions. What were the vulnerabilities before the crisis, measured with data where possible (credit, asset prices, external position, bank funding)? What triggered the crisis, and through which mechanisms did it spread and amplify (use at least one model from Sessions 2, 3 or 7)? What did the authorities do, and how well did it work, judged against the evidence of Sessions 11 and 17? What were the costs, and how do they compare with the distributions of Session 1?

At least two figures must be produced from data with the course toolkit. Choosing an episode outside the advanced economies, or one that the chronologies classify differently, is encouraged.

| Criterion | Weight |
|---|---|
| Use of theory: mechanisms are identified precisely and linked to evidence | 30% |
| Use of evidence: data are appropriate, figures are clear, sources are cited | 30% |
| Evaluation of policy: claims are argued against counterfactuals and alternatives | 25% |
| Writing: structure, precision, concision | 15% |

## A.2 Early Warning Indicator Project (30%, groups of three or four)

The project extends Session 16. Starting from `project/ewi_starter.ipynb`, each group proposes at least one indicator not used in the session, justifies it with a mechanism from the course, and evaluates whether it improves the prediction of systemic crises in the JST data. The evaluation must include the AUROC of the indicator with a confidence interval, its performance in the signals approach at a threshold chosen and justified by the group, its contribution to a multivariate logit model evaluated with recursive out-of-sample forecasts and compared with the baseline using a DeLong test, and robustness checks for the horizon, the exclusion window and the chronology. The report concludes with a recommendation to a macroprudential authority.

Deliverables are a report of at most 4,000 words, the executed notebook, and a ten-minute presentation in week 17. Each member's contribution is described in a short statement appended to the report.

| Criterion | Weight |
|---|---|
| Economic motivation of the indicator | 20% |
| Correctness of the empirical design: no look-ahead, appropriate target and tests | 30% |
| Interpretation and robustness | 25% |
| Policy recommendation | 15% |
| Presentation | 10% |

## A.3 Policy memo (20%, individual)

In week 15 a crisis scenario is released: a fictional but realistic sequence of events in a named economy, with data. Students write a memo of at most 1,500 words to the head of the central bank or the finance ministry, recommending a course of action for the next 72 hours and the next six months. The memo must state the diagnosis (liquidity or solvency, which institutions and markets), the recommended measures with their expected effects and risks, and the alternatives considered and rejected. Marking emphasises the precision of the diagnosis, the use of evidence from past crises and the clarity of the recommendation.

## A.4 Participation and debates (20%)

Each student takes part in one of the five structured debates of Session 18, in a team of three, and submits a two-page brief in advance (Exercise 18.2). Debates follow a fixed format: opening statements (four minutes per side), rebuttals (three minutes), questions from the floor and closing statements (two minutes). Contributions to computer labs, such as presenting a solution to an exercise, also count towards this component.

## Use of generative AI

Students may use AI tools to help with code and language, provided they state how they used them in an appendix to each submission. All numbers, citations and arguments remain the responsibility of the student and must be verified; a fabricated citation is treated as academic misconduct.
