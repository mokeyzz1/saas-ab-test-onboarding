# saas-ab-test-onboarding

Product analytics portfolio project analyzing a 90-day A/B onboarding experiment for a B2B project management SaaS company.

## Overview

This project simulates a realistic product analytics workflow from raw event data through recommendation.

The experiment compares:

- `control`: the existing blank-slate onboarding flow
- `treatment`: a guided onboarding checklist

The primary question is whether the guided experience improves **7-day account activation**. Because this is a B2B product, the unit of analysis is the **account**, not the individual user.

The analysis is intentionally structured like real analyst work:

- inspect the data before assuming an outcome
- validate experiment quality and event integrity
- measure the primary metric
- test secondary metrics
- check whether the effect is consistent across account types
- translate the result into a business recommendation
- export only the summary tables needed for Tableau

## Headline Result

The checklist improved overall 7-day activation from `32.0%` in control to `36.7%` in treatment, a `+4.7 percentage-point` lift — statistically significant, but with meaningful uncertainty in the magnitude (the 95% CI runs from about +0.5pp to +8.9pp, and the test was underpowered for an effect this small).

That topline result was **not** the whole story.

Segment analysis showed that treatment helped:

- small accounts
- self-serve accounts
- `free_trial` and `pro_trial` plans

It underperformed for more enterprise-oriented onboarding motions, especially:

- enterprise accounts
- `enterprise_trial` plans
- sales-assisted accounts

Final recommendation: **roll out the checklist to self-serve accounts under 20 users, and do not ship it broadly across enterprise-style onboarding without further testing.**

## Repository Structure

```text
saas-ab-test-onboarding/
├── data/
│   ├── accounts.csv
│   ├── users.csv
│   ├── events.csv
│   └── experiment_results.csv
├── exports/
│   ├── activation_overall.csv
│   ├── activation_by_segment.csv
│   ├── funnel_by_group.csv
│   └── revenue_scenarios.csv
├── notebook/
│   └── ab_test_analysis.ipynb
├── scripts/
│   └── generate_data.py
├── requirements.txt
└── README.md
```

## Data

The dataset is synthetic, but designed to reflect realistic B2B SaaS behavior:

- `accounts.csv`: 2,000 customer accounts randomized 50/50 into control and treatment
- `users.csv`: account members with roles and departments
- `events.csv`: onboarding and product-usage events across the experiment window
- `experiment_results.csv`: account-level metrics such as activation, conversion, engagement, and revenue

The data generator also builds in realistic messiness:

- noisy behavior and incomplete funnels
- some immediate churn
- missing events for a small number of accounts
- different response patterns by company size and onboarding motion

## Notebook Scope

The full analysis lives in one notebook:

- [notebook/ab_test_analysis.ipynb](notebook/ab_test_analysis.ipynb)

The notebook covers:

1. setup and SQLite loading
2. table schemas and dataset shape
3. data-quality checks
4. exploratory analysis
5. primary metric analysis for 7-day activation
6. secondary metrics
7. segment analysis
8. revenue impact modeling
9. rollout recommendation
10. Tableau export decisions

## Tableau Exports

After the analysis is complete, the notebook writes four dashboard-ready exports to [exports/](exports):

- `activation_overall.csv`: headline KPI by group with confidence intervals
- `activation_by_segment.csv`: segment breakdown by company size, plan type, and sales involvement
- `funnel_by_group.csv`: onboarding funnel comparison by experiment group
- `revenue_scenarios.csv`: rollout scenario comparison for the recommendation

## Run Locally

Create a virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Generate the synthetic dataset (writes the four CSVs into `data/`):

```bash
python scripts/generate_data.py
```

Open the notebook:

```bash
jupyter notebook notebook/ab_test_analysis.ipynb
```

## Tools Used

- Python
- pandas / NumPy
- SQL (SQLite, queried in-notebook via `pd.read_sql`)
- SciPy / statsmodels (hypothesis tests, power analysis)
- Plotly (visualizations and dashboard-ready figures)
- Faker (synthetic data generation)
- Jupyter
