# saas-ab-test-onboarding

Product analytics portfolio project analyzing a 90-day A/B onboarding experiment for a B2B project management SaaS company.

## Project Overview

The project simulates a realistic analyst workflow:

- generate synthetic but believable B2B SaaS experiment data
- analyze the experiment in a single notebook
- use SQLite for SQL-based analysis
- decide on Tableau exports only after the analysis is complete

Primary question: does guided onboarding improve 7-day account activation?

## Project Structure

```text
saas-ab-test-onboarding/
├── data/
│   ├── accounts.csv
│   ├── users.csv
│   ├── events.csv
│   └── experiment_results.csv
├── scripts/
│   └── generate_data.py
├── notebook/
│   └── ab_test_analysis.ipynb
├── exports/
├── requirements.txt
└── README.md
```

## Data Generation

Generate the dataset with:

```bash
python scripts/generate_data.py
```

This writes four CSV files to `data/`:

- `accounts.csv`
- `users.csv`
- `events.csv`
- `experiment_results.csv`

## Analysis Approach

The analysis notebook should:

- treat the account as the unit of analysis
- investigate the experiment outcome without assuming the answer in advance
- use SQLite for SQL queries
- document findings in the style of a real product analyst

