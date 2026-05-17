# B2B SaaS Onboarding Experiment: Activation vs. Revenue Tradeoffs

**Product Analytics Case Study by Moses Koroma**

A full product experiment analysis examining a 90-day A/B test run by a B2B project management SaaS company. The experiment tested whether a guided onboarding checklist improved account activation. The answer was yes — but only for half the customer base.

---

## The Business Context

Every B2B SaaS company faces the same problem: accounts sign up, poke around, and disappear before ever reaching the moment where the product clicks. For a project management tool, that moment — the "aha moment" — is when a team creates their first project, invites their teammates, and actually completes something together.

The product team had a hypothesis: if we walk new accounts through that sequence step by step, more of them will reach it within their first week. A guided checklist versus a blank slate.

They ran the experiment for 90 days across 2,000 accounts. This is the analysis.

---

## The Headline Result

The guided checklist improved 7-day account activation from **32.0% to 36.7%** — a statistically significant +4.7 percentage point lift.

But the topline number wasn't the whole story.

---

## The Finding That Changed the Recommendation

Segment analysis revealed that the overall lift was masking two very different realities:

**Where the checklist worked:**
- Small self-serve accounts (under 20 users) — strong, consistent activation lift
- Free trial and pro trial plans — clear improvement in time-to-first-project and teammate invites
- Self-serve onboarding — treatment outperformed control significantly

**Where it didn't:**
- Enterprise accounts (100+ users) — treatment actually underperformed control
- Enterprise trial plans — checklist disrupted rather than guided
- Sales-assisted accounts — human onboarding already in place; the checklist added friction

The mechanism makes sense. Enterprise admins configuring a workspace for 200+ people don't need a four-step checklist — they need flexibility. The same experience that unlocks small teams locks up large ones.

Shipping the checklist to all accounts would have captured the small-team upside while quietly degrading enterprise activation.

---

## The Recommendation

**Roll out the guided checklist to self-serve accounts with fewer than 20 users.**

Keep enterprise and sales-assisted accounts on the existing flow. Monitor enterprise activation rates for 30 days post-rollout to confirm no degradation. Revisit enterprise onboarding as a separate workstream.

The segmented rollout captures the upside of the experiment while avoiding the downside.

---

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

---

## Data

The dataset is synthetic, designed to reflect realistic B2B SaaS onboarding behavior:

- `accounts.csv` — 2,000 customer accounts randomized 50/50 into control and treatment
- `users.csv` — account members with roles and departments
- `events.csv` — onboarding and product-usage events across the experiment window
- `experiment_results.csv` — account-level metrics: activation, conversion, engagement, revenue

Realistic messiness is built in — noisy behavior, incomplete funnels, immediate churn, missing events, and different response patterns by company size and onboarding motion.

---

## Notebook Scope

One notebook: [notebook/ab_test_analysis.ipynb](notebook/ab_test_analysis.ipynb)

1. Setup and SQLite loading
2. Table schemas and dataset shape
3. Data quality checks — randomization balance, event integrity, null handling
4. Exploratory analysis — account distribution, event funnel, user behavior
5. Primary metric analysis — 7-day activation with Wilson confidence intervals and power analysis
6. Secondary metrics — conversion, time-to-first-project, feature adoption, revenue
7. Segment analysis — company size, plan type, sales-assisted vs self-serve
8. Revenue impact model — three rollout scenarios with ARR estimates
9. Rollout recommendation memo
10. Tableau export decisions

---

## Tableau Exports

Four dashboard-ready CSVs written to [exports/](exports/):

| File | What it contains |
|---|---|
| `activation_overall.csv` | Headline KPI by group with confidence intervals |
| `activation_by_segment.csv` | Segment breakdown by company size, plan type, sales involvement |
| `funnel_by_group.csv` | Onboarding funnel comparison by experiment group |
| `revenue_scenarios.csv` | Three rollout scenarios with ARR impact |

---

## How to Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Generate synthetic dataset
python scripts/generate_data.py

# Open notebook
jupyter notebook notebook/ab_test_analysis.ipynb
```

---

## Statistical Methods

| Test | Used for |
|---|---|
| Two-proportion z-test | Activation rate and conversion rate comparisons |
| Wilson confidence intervals | Proportion CIs — more accurate than normal approximation for bounded rates |
| Mann-Whitney U test | Non-parametric test for time, engagement, and revenue distributions |
| Power analysis | Assessing whether sample size was sufficient to detect the observed effect |

---

## Limitations

This project uses synthetic data. The analytical methods and business reasoning reflect real product analyst work — but findings cannot be validated against production metrics.

What would strengthen this analysis with real data:
- Actual user session data to validate engagement signals
- Revenue data to verify ARR impact estimates
- Longer observation window to track 90-day retention
- Pre-experiment baseline to control for seasonal effects

---

*Built with Python, pandas, SQL (SQLite), SciPy, statsmodels, Plotly, and Faker.*
