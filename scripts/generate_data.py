# This script generates synthetic data to simulate a real B2B SaaS onboarding experiment.
# Data is designed to reflect realistic patterns in B2B product analytics.
# Run once: python scripts/generate_data.py
# Output: data/ folder with 4 CSV files

import os
import random
import uuid
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
from faker import Faker

SEED = 42
random.seed(SEED)
np.random.seed(SEED)
fake = Faker()
Faker.seed(SEED)

N_ACCOUNTS = 2000
EXPERIMENT_START = datetime(2024, 1, 1)
EXPERIMENT_DAYS = 90

INDUSTRIES = ["tech", "marketing", "consulting", "finance", "healthcare", "education"]
INDUSTRY_W = [0.30, 0.18, 0.15, 0.13, 0.14, 0.10]

COMPANY_SIZES = ["1-5", "6-20", "21-100", "101-500", "500+"]
COMPANY_SIZE_W = [0.28, 0.30, 0.24, 0.13, 0.05]

COUNTRIES = ["US", "UK", "Canada", "Australia", "Germany"]
COUNTRY_W = [0.55, 0.15, 0.12, 0.10, 0.08]

DEPARTMENTS = ["product", "engineering", "marketing", "operations", "sales"]

# Target 7-day activation rates by (group, size bucket).
# Enterprise on treatment activates less than enterprise control — the headline finding.
ACTIVATION_RATES = {
    ("control", "small"): 0.445,
    ("treatment", "small"): 0.63,
    ("control", "mid"): 0.45,
    ("treatment", "mid"): 0.52,
    ("control", "enterprise"): 0.475,
    ("treatment", "enterprise"): 0.392,
}

PLAN_ARPA = {
    "free_trial": 588.0,
    "pro_trial": 1788.0,
    "enterprise_trial": 24000.0,
}


def size_bucket(size: str) -> str:
    if size in ("1-5", "6-20"):
        return "small"
    if size == "21-100":
        return "mid"
    return "enterprise"


def pick_plan(size: str) -> str:
    if size in ("1-5", "6-20"):
        return np.random.choice(["free_trial", "pro_trial"], p=[0.72, 0.28])
    if size == "21-100":
        return np.random.choice(
            ["free_trial", "pro_trial", "enterprise_trial"], p=[0.25, 0.55, 0.20]
        )
    return np.random.choice(["pro_trial", "enterprise_trial"], p=[0.30, 0.70])


def n_users_for_size(size: str) -> int:
    if size == "1-5":
        return max(1, np.random.poisson(2.0))
    if size == "6-20":
        return max(1, np.random.poisson(3.1))
    if size == "21-100":
        return max(1, np.random.poisson(2.6))
    if size == "101-500":
        return max(1, np.random.poisson(2.1))
    return max(1, np.random.poisson(1.8))


def generate_accounts() -> pd.DataFrame:
    # 50/50 split is forced via shuffled assignment rather than per-row coin flips
    groups = np.array(["control"] * (N_ACCOUNTS // 2) + ["treatment"] * (N_ACCOUNTS // 2))
    np.random.shuffle(groups)

    rows = []
    for i in range(N_ACCOUNTS):
        size = np.random.choice(COMPANY_SIZES, p=COMPANY_SIZE_W)
        bucket = size_bucket(size)
        if bucket == "enterprise":
            sales_assisted = bool(np.random.random() < 0.70)
        elif bucket == "mid":
            sales_assisted = bool(np.random.random() < 0.25)
        else:
            sales_assisted = bool(np.random.random() < 0.05)
        signup_dt = EXPERIMENT_START + timedelta(
            days=int(np.random.randint(0, EXPERIMENT_DAYS)),
            hours=int(np.random.randint(7, 19)),
            minutes=int(np.random.randint(0, 60)),
        )
        rows.append(
            {
                "account_id": str(uuid.uuid4()),
                "company_name": fake.company(),
                "industry": np.random.choice(INDUSTRIES, p=INDUSTRY_W),
                "company_size": size,
                "plan_type": pick_plan(size),
                "sales_assisted": sales_assisted,
                "signup_date": signup_dt,
                "group": groups[i],
                "country": np.random.choice(COUNTRIES, p=COUNTRY_W),
            }
        )
    return pd.DataFrame(rows)


def generate_users(accounts_df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, a in accounts_df.iterrows():
        n = n_users_for_size(a["company_size"])
        for i in range(n):
            if i == 0:
                role = "admin"
                u_signup = a["signup_date"]
            else:
                role = np.random.choice(["member", "viewer"], p=[0.78, 0.22])
                u_signup = a["signup_date"] + timedelta(
                    hours=float(np.random.uniform(0.5, 120))
                )
            rows.append(
                {
                    "user_id": str(uuid.uuid4()),
                    "account_id": a["account_id"],
                    "role": role,
                    "signup_date": u_signup,
                    "department": np.random.choice(DEPARTMENTS),
                }
            )
    return pd.DataFrame(rows)


def decide_activation(group: str, bucket: str) -> bool:
    return np.random.random() < ACTIVATION_RATES[(group, bucket)]


def assign_activation_flags(accounts_df: pd.DataFrame, immediate_churn_ids: set[str]) -> dict[str, bool]:
    activation_flags = {account_id: False for account_id in accounts_df["account_id"]}

    eligible_accounts = accounts_df.loc[
        ~accounts_df["account_id"].isin(immediate_churn_ids)
    ].copy()
    eligible_accounts["company_size_bucket"] = eligible_accounts["company_size"].apply(size_bucket)

    for (group, bucket), segment_df in eligible_accounts.groupby(["group", "company_size_bucket"]):
        target_rate = ACTIVATION_RATES[(group, bucket)]
        target_activated = int(round(len(segment_df) * target_rate))
        activated_ids = np.random.choice(
            segment_df["account_id"].to_numpy(),
            size=target_activated,
            replace=False,
        )
        for account_id in activated_ids:
            activation_flags[str(account_id)] = True

    return activation_flags


def decide_conversion(activated: bool, group: str, bucket: str, plan: str, sales_assisted: bool) -> bool:
    if not activated:
        return np.random.random() < 0.025
    base = {"small": 0.18, "mid": 0.30, "enterprise": 0.42}[bucket]
    if group == "treatment" and bucket != "enterprise":
        base += 0.04
    if plan == "enterprise_trial":
        base += 0.08
    if sales_assisted:
        base += 0.06
    return np.random.random() < base


def gen_events(account, users, activated, converted, immediate_churn):
    events = []
    bucket = size_bucket(account["company_size"])
    group = account["group"]
    sales = account["sales_assisted"]
    signup = account["signup_date"]
    admin = next((u for u in users if u["role"] == "admin"), users[0])

    for u in users:
        events.append(
            {
                "user_id": u["user_id"],
                "account_id": account["account_id"],
                "event_name": "signed_up",
                "timestamp": u["signup_date"],
            }
        )

    if immediate_churn:
        events.append(
            {
                "user_id": admin["user_id"],
                "account_id": account["account_id"],
                "event_name": "churned",
                "timestamp": signup + timedelta(hours=float(np.random.uniform(1, 48))),
            }
        )
        return events

    p_view = 0.88 if group == "treatment" else 0.42
    if np.random.random() < p_view:
        events.append(
            {
                "user_id": admin["user_id"],
                "account_id": account["account_id"],
                "event_name": "viewed_checklist",
                "timestamp": signup + timedelta(hours=float(np.random.uniform(0.1, 36))),
            }
        )

    if activated:
        # First project is faster when sales-assisted
        gamma_scale = 5.0 if sales else 8.0
        n_projects = max(1, np.random.poisson(2))
        for i in range(n_projects):
            hrs = float(np.random.gamma(2.0, gamma_scale))
            if i == 0:
                hrs = min(hrs, 160.0)
            events.append(
                {
                    "user_id": admin["user_id"],
                    "account_id": account["account_id"],
                    "event_name": "created_project",
                    "timestamp": signup + timedelta(hours=hrs),
                }
            )

        invite_mu = {"small": 2.0, "mid": 3.5, "enterprise": 5.0}[bucket]
        if sales:
            invite_mu += 1.0
        for _ in range(np.random.poisson(invite_mu)):
            events.append(
                {
                    "user_id": admin["user_id"],
                    "account_id": account["account_id"],
                    "event_name": "invited_teammate",
                    "timestamp": signup + timedelta(hours=float(np.random.uniform(1, 168))),
                }
            )

        for _ in range(np.random.poisson(5)):
            events.append(
                {
                    "user_id": random.choice(users)["user_id"],
                    "account_id": account["account_id"],
                    "event_name": "set_deadline",
                    "timestamp": signup + timedelta(hours=float(np.random.uniform(2, 168))),
                }
            )

        task_mu = {"small": 10.0, "mid": 12.5, "enterprise": 11.0}[bucket]
        for _ in range(np.random.poisson(task_mu)):
            events.append(
                {
                    "user_id": random.choice(users)["user_id"],
                    "account_id": account["account_id"],
                    "event_name": "completed_task",
                    "timestamp": signup + timedelta(hours=float(np.random.uniform(2, 168))),
                }
            )

        session_mu = {"small": 11.0, "mid": 12.0, "enterprise": 10.5}[bucket]
        for _ in range(np.random.poisson(session_mu)):
            events.append(
                {
                    "user_id": random.choice(users)["user_id"],
                    "account_id": account["account_id"],
                    "event_name": "visited_dashboard",
                    "timestamp": signup + timedelta(hours=float(np.random.uniform(0.5, 168))),
                }
            )
        # ongoing dashboard visits beyond week 1
        days_room = max(0, EXPERIMENT_DAYS - (signup - EXPERIMENT_START).days)
        late_window = min(30, days_room)
        if late_window > 7:
            for _ in range(np.random.poisson(8)):
                events.append(
                    {
                        "user_id": random.choice(users)["user_id"],
                        "account_id": account["account_id"],
                        "event_name": "visited_dashboard",
                        "timestamp": signup
                        + timedelta(days=float(np.random.uniform(7, late_window))),
                    }
                )

        p_integration = 0.30 if bucket == "small" else 0.55
        if np.random.random() < p_integration:
            for _ in range(np.random.poisson(1.5)):
                events.append(
                    {
                        "user_id": admin["user_id"],
                        "account_id": account["account_id"],
                        "event_name": "used_integration",
                        "timestamp": signup
                        + timedelta(days=float(np.random.uniform(3, 28))),
                    }
                )
    else:
        # Non-activated: weak, late, fragmented engagement.
        # Deliberately avoid emitting both a within-7d project AND a within-7d task,
        # so this account won't accidentally look activated.
        if np.random.random() < 0.55:
            for _ in range(np.random.poisson(2)):
                events.append(
                    {
                        "user_id": admin["user_id"],
                        "account_id": account["account_id"],
                        "event_name": "visited_dashboard",
                        "timestamp": signup
                        + timedelta(hours=float(np.random.uniform(0.5, 240))),
                    }
                )
        # late project (after week 1) — common dropout pattern
        if np.random.random() < 0.22:
            events.append(
                {
                    "user_id": admin["user_id"],
                    "account_id": account["account_id"],
                    "event_name": "created_project",
                    "timestamp": signup
                    + timedelta(hours=float(np.random.uniform(180, 500))),
                }
            )
        if np.random.random() < 0.10:
            events.append(
                {
                    "user_id": admin["user_id"],
                    "account_id": account["account_id"],
                    "event_name": "set_deadline",
                    "timestamp": signup
                    + timedelta(hours=float(np.random.uniform(50, 300))),
                }
            )

    if converted:
        events.append(
            {
                "user_id": admin["user_id"],
                "account_id": account["account_id"],
                "event_name": "upgraded_plan",
                "timestamp": signup + timedelta(days=float(np.random.uniform(7, 30))),
            }
        )

    p_late_churn = 0.18 if not activated else 0.05
    if np.random.random() < p_late_churn:
        events.append(
            {
                "user_id": admin["user_id"],
                "account_id": account["account_id"],
                "event_name": "churned",
                "timestamp": signup + timedelta(days=float(np.random.uniform(7, 60))),
            }
        )

    return events


def build_experiment_results(accounts_df, events_df, decisions_df):
    accounts = accounts_df.copy()
    accounts["signup_date"] = pd.to_datetime(accounts["signup_date"])
    events = events_df.copy()
    events["timestamp"] = pd.to_datetime(events["timestamp"])

    merged = events.merge(
        accounts[["account_id", "signup_date"]], on="account_id", how="left"
    )
    merged["hours_since_signup"] = (
        merged["timestamp"] - merged["signup_date"]
    ).dt.total_seconds() / 3600.0
    w1 = merged[(merged["hours_since_signup"] >= 0) & (merged["hours_since_signup"] <= 168)]

    invites_w1 = w1[w1["event_name"] == "invited_teammate"].groupby("account_id").size()
    tasks_w1 = w1[w1["event_name"] == "completed_task"].groupby("account_id").size()
    sessions_w1 = w1[w1["event_name"] == "visited_dashboard"].groupby("account_id").size()
    feature_events = ["created_project", "invited_teammate", "set_deadline",
                      "completed_task", "used_integration"]
    features_w1 = (
        w1[w1["event_name"].isin(feature_events)]
        .groupby("account_id")["event_name"]
        .nunique()
    )
    first_proj = (
        merged[merged["event_name"] == "created_project"]
        .groupby("account_id")["hours_since_signup"]
        .min()
    )

    rows = []
    for _, a in accounts.iterrows():
        aid = a["account_id"]
        d = decisions_df.loc[aid] if aid in decisions_df.index else None
        activated = bool(d["activated"]) if d is not None else False
        converted = bool(d["converted"]) if d is not None else False
        rows.append(
            {
                "account_id": aid,
                "group": a["group"],
                "company_size_bucket": size_bucket(a["company_size"]),
                "plan_type": a["plan_type"],
                "sales_assisted": a["sales_assisted"],
                "activated_7day": activated,
                "converted_30day": converted,
                "time_to_first_project_hours": float(first_proj.get(aid, np.nan)),
                "teammates_invited_week1": int(invites_w1.get(aid, 0)),
                "tasks_completed_week1": int(tasks_w1.get(aid, 0)),
                "features_used_week1": int(features_w1.get(aid, 0)),
                "sessions_week1": int(sessions_w1.get(aid, 0)),
                "revenue_generated": 0.0,
            }
        )

    results = pd.DataFrame(rows)

    def revenue(row):
        if not row["converted_30day"]:
            return 0.0
        return round(PLAN_ARPA[row["plan_type"]] * float(np.random.uniform(0.7, 1.4)), 2)

    results["revenue_generated"] = results.apply(revenue, axis=1)
    return results


def main():
    out_dir = "data"
    os.makedirs(out_dir, exist_ok=True)

    print("Generating accounts...")
    accounts_df = generate_accounts()

    print("Generating users...")
    users_df = generate_users(accounts_df)

    print("Deciding activation/conversion per account...")
    immediate_churn_ids = set(
        accounts_df.loc[np.random.random(len(accounts_df)) < 0.03, "account_id"]
    )
    activation_flags = assign_activation_flags(accounts_df, immediate_churn_ids)
    decisions = []
    for _, a in accounts_df.iterrows():
        bucket = size_bucket(a["company_size"])
        immediate_churn = a["account_id"] in immediate_churn_ids
        if immediate_churn:
            activated = False
            converted = False
        else:
            activated = activation_flags[a["account_id"]]
            converted = decide_conversion(
                activated, a["group"], bucket, a["plan_type"], a["sales_assisted"]
            )
        decisions.append(
            {
                "account_id": a["account_id"],
                "activated": activated,
                "converted": converted,
                "immediate_churn": immediate_churn,
            }
        )
    decisions_df = pd.DataFrame(decisions).set_index("account_id")

    # ~2% of accounts have no events logged at all — simulates instrumentation gaps
    drop_mask = np.random.random(len(accounts_df)) < 0.02
    dropped_ids = set(accounts_df.loc[drop_mask, "account_id"])
    print(f"Simulating event-tracking gap for {len(dropped_ids)} accounts...")

    users_by_acct = {}
    for _, u in users_df.iterrows():
        users_by_acct.setdefault(u["account_id"], []).append(u.to_dict())

    print("Generating events...")
    all_events = []
    for _, a in accounts_df.iterrows():
        aid = a["account_id"]
        if aid in dropped_ids:
            continue
        users_list = users_by_acct.get(aid, [])
        if not users_list:
            continue
        d = decisions_df.loc[aid]
        all_events.extend(
            gen_events(a, users_list, d["activated"], d["converted"], d["immediate_churn"])
        )

    events_df = pd.DataFrame(all_events)
    events_df["event_id"] = [str(uuid.uuid4()) for _ in range(len(events_df))]
    events_df = events_df[["event_id", "user_id", "account_id", "event_name", "timestamp"]]
    events_df = events_df.sort_values("timestamp").reset_index(drop=True)

    print("Building experiment_results...")
    results_df = build_experiment_results(accounts_df, events_df, decisions_df)

    accounts_out = accounts_df[
        ["account_id", "company_name", "industry", "company_size", "plan_type",
         "sales_assisted", "signup_date", "group", "country"]
    ]
    users_out = users_df[["user_id", "account_id", "role", "signup_date", "department"]]

    accounts_out.to_csv(os.path.join(out_dir, "accounts.csv"), index=False)
    users_out.to_csv(os.path.join(out_dir, "users.csv"), index=False)
    events_df.to_csv(os.path.join(out_dir, "events.csv"), index=False)
    results_df.to_csv(os.path.join(out_dir, "experiment_results.csv"), index=False)

    print()
    print("=" * 60)
    print("Data generation complete")
    print("=" * 60)
    print(f"accounts.csv:           {len(accounts_out):>7,} rows")
    print(f"users.csv:              {len(users_out):>7,} rows")
    print(f"events.csv:             {len(events_df):>7,} rows")
    print(f"experiment_results.csv: {len(results_df):>7,} rows")
    print()

    gc = accounts_out["group"].value_counts()
    print(f"Group sizes:  control={gc['control']}, treatment={gc['treatment']}")
    print()

    by_group = results_df.groupby("group")["activated_7day"].mean()
    print("Overall 7-day activation:")
    print(f"  control:   {by_group['control']:.1%}")
    print(f"  treatment: {by_group['treatment']:.1%}")
    print(f"  lift:      {(by_group['treatment'] - by_group['control'])*100:+.1f}pp")
    print()

    pivot = (
        results_df.groupby(["company_size_bucket", "group"])["activated_7day"]
        .mean()
        .unstack()
    )
    print("7-day activation by size bucket × group:")
    for bucket in ["small", "mid", "enterprise"]:
        if bucket in pivot.index:
            c = pivot.loc[bucket, "control"]
            t = pivot.loc[bucket, "treatment"]
            print(f"  {bucket:<11} control: {c:.1%}  treatment: {t:.1%}  lift: {(t-c)*100:+.1f}pp")


if __name__ == "__main__":
    main()
