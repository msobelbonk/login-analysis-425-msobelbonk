COURSE = "425"
NETID = "msobelbonk"

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # write charts to files; no display needed
import matplotlib.patches  # noqa: F401  (legend swatches)
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent
LOGIN_FILE = ROOT / "data" / "login_log.csv.gz"
EMPLOYEE_FILE = ROOT / "data" / "employee_data.csv"
FACTS_FILE = ROOT / "FACTS.md"
CHART_DIR = ROOT / "charts"

DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def load_data():
    """Read both data files once; later parts reuse the returned tables."""
    logins = pd.read_csv(LOGIN_FILE, dtype={"UserName": str})
    logins["Date"] = pd.to_datetime(logins["Date"], format="%Y-%m-%d")

    employees = pd.read_csv(EMPLOYEE_FILE, dtype={"UserName": str})
    for col in ("StartDate", "EndDate"):
        # M/D/YYYY in the file; blanks stay NaT (blank EndDate = still employed)
        employees[col] = pd.to_datetime(employees[col], format="%m/%d/%Y")
    return logins, employees


def part2_login_overview(logins, employees):
    """Part 2: totals, failure rate, day-of-week counts + chart, attempts per active day."""
    # a. Total login attempts
    total = len(logins)

    # b. Percentage of all attempts that failed
    failures = (logins["LoginSuccess"] == "Failure").sum()
    pct_failed = round(failures / total * 100, 2)

    # c. Attempts by day of week (Monday..Sunday) and chart
    by_day = logins["Date"].dt.day_name().value_counts().reindex(DAY_ORDER, fill_value=0)

    CHART_DIR.mkdir(exist_ok=True)
    chart_path = CHART_DIR / "logins_by_day_of_week.png"
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(by_day.index, by_day.values, color="#4C72B0")
    ax.set_title("Login attempts by day of week")
    ax.set_ylabel("Login attempts")
    ax.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("{x:,.0f}"))
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    fig.savefig(chart_path, dpi=150)
    plt.close(fig)

    # d. Average attempts per user per day they were active.
    # Every username in the log counts (Admin included); failures included.
    active_days = logins.groupby(["UserName", "Date"]).size()
    avg_per_active_day = round(active_days.mean(), 2)

    lines = [
        "## Part 2 — Login overview",
        "",
        f"- **a. Total login attempts:** {total:,}",
        f"- **b. Failed attempts:** {failures:,} of {total:,} = **{pct_failed:.2f}%**",
        "- **c. Login attempts by day of week:**",
        "",
        "| Day | Attempts |",
        "|---|---:|",
    ]
    lines += [f"| {day} | {count:,} |" for day, count in by_day.items()]
    lines += [
        "",
        f"![Login attempts by day of week]({chart_path.relative_to(ROOT).as_posix()})",
        "",
        f"- **d. Average login attempts per employee per active day:** **{avg_per_active_day:.2f}**"
        f" ({total:,} attempts over {len(active_days):,} user-days with at least one attempt;"
        " all usernames in the log, including Admin; failures included)",
        "",
    ]
    return "\n".join(lines)


def part3_employee_logins(logins, employees):
    """Part 3: successful/failed login counts for every employee, plus log usernames not in the employee file."""
    # One row per username in the log with Success/Failure counts.
    counts = (
        pd.crosstab(logins["UserName"], logins["LoginSuccess"])
        .reindex(columns=["Success", "Failure"], fill_value=0)
        .rename(columns={"Success": "SuccessfulLogins", "Failure": "FailedLogins"})
        .reset_index()
    )

    # Full outer join: every employee (even with no log rows) and every username in
    # the log (even one with no employee record, e.g. Admin).
    merged = employees.merge(counts, on="UserName", how="outer", validate="1:1", indicator=True)

    # Employees with no log rows have a true count of 0. Fill only the two count
    # columns; every other missing field (names, dates) stays null.
    no_activity = merged["_merge"] == "left_only"
    for col in ("SuccessfulLogins", "FailedLogins"):
        merged.loc[no_activity, col] = 0
        merged[col] = merged[col].astype(int)

    # Null-safe: a missing first or last name (e.g. Admin, no employee record)
    # leaves EmployeeName null.
    merged["EmployeeName"] = merged["FirstName"] + " " + merged["LastName"]

    result = merged.sort_values(
        ["SuccessfulLogins", "UserName"], ascending=[False, True]
    )[["UserName", "EmployeeName", "SuccessfulLogins", "FailedLogins"]]
    out_path = ROOT / "employee_logins.csv"
    result.to_csv(out_path, index=False)

    total = len(logins)
    succ = int(result["SuccessfulLogins"].sum())
    fail = int(result["FailedLogins"].sum())
    assert succ + fail == total, "Part 3 counts do not reconcile to the log"

    unmatched = merged[merged["_merge"] == "right_only"]
    lines = [
        "## Part 3 — Logins per employee",
        "",
        f"- **Rows in `{out_path.name}`:** {len(result):,}"
        f" ({int((merged['_merge'] != 'right_only').sum()):,} employees from `employee_data.csv`"
        f" + {len(unmatched):,} username(s) from the log with no employee record)",
        f"  - Employees with at least one login attempt: {int((merged['_merge'] == 'both').sum()):,}",
        f"  - Employees with no login attempts (both counts set to 0): {int(no_activity.sum()):,}",
    ]
    for _, row in unmatched.iterrows():
        lines.append(
            f"  - Unmatched username included: **{row['UserName']}** — not in `employee_data.csv`,"
            f" so EmployeeName is left blank (null); {row['SuccessfulLogins']:,} successful,"
            f" {row['FailedLogins']:,} failed"
        )
    lines += [
        f"- **Reconciliation:** {succ:,} successful + {fail:,} failed = {succ + fail:,}"
        f" = all {total:,} login attempts in the log",
        "",
    ]
    return "\n".join(lines)


def part3_failure_rates(logins, employees, top_n=15):
    """Part 3: failure rate (failed / total attempts) for every username in the log; top N table + chart."""
    # Every username in the log has at least one attempt, so total > 0 and the rate is defined.
    rates = (
        pd.crosstab(logins["UserName"], logins["LoginSuccess"])
        .reindex(columns=["Success", "Failure"], fill_value=0)
        .rename(columns={"Success": "Successful", "Failure": "Failed"})
    )
    rates["Total"] = logins.groupby("UserName").size()
    assert (rates["Failed"] + rates["Successful"] == rates["Total"]).all()
    rates["FailureRate"] = rates["Failed"] / rates["Total"]  # exact; rounded only for display
    rates["IsEmployee"] = rates.index.isin(employees["UserName"])
    rates = rates.reset_index()

    # Highest rate first; ties broken by more attempts, then UserName (repeatable cutoff).
    ranked = rates.sort_values(
        ["FailureRate", "Total", "UserName"], ascending=[False, False, True]
    ).reset_index(drop=True)
    top = ranked.head(top_n)

    overall_rate = (logins["LoginSuccess"] == "Failure").mean()
    no_attempt_employees = int((~employees["UserName"].isin(rates["UserName"])).sum())

    # Chart: horizontal bars, highest at top; non-employees in a bold color.
    EMP_COLOR, NON_EMP_COLOR = "#9AA5B1", "#C0392B"
    plot = top.iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 6.5))
    ax.barh(
        plot["UserName"], plot["FailureRate"] * 100,
        color=[EMP_COLOR if e else NON_EMP_COLOR for e in plot["IsEmployee"]],
    )
    for y, (_, row) in enumerate(plot.iterrows()):
        ax.text(
            row["FailureRate"] * 100 + 1, y,
            f"{row['FailureRate'] * 100:.1f}% · {row['Total']:,} attempts",
            va="center", fontsize=8.5,
        )
    ax.axvline(overall_rate * 100, color="#333333", linestyle="--", linewidth=1)
    ax.text(
        overall_rate * 100 + 0.8, len(plot) - 0.4,
        f"All logins: {overall_rate * 100:.2f}%", fontsize=8.5, va="bottom",
    )
    ax.set_xlim(0, 125)  # 0–100% scale plus room for labels
    ax.set_xticks(range(0, 101, 20))
    ax.set_xticklabels([f"{t}%" for t in range(0, 101, 20)])
    ax.set_xlabel("Failure rate (failed ÷ total attempts)")
    ax.set_ylim(-0.6, len(plot) + 0.2)
    ax.set_title(f"Top {top_n} usernames by login failure rate")
    ax.legend(
        handles=[
            matplotlib.patches.Patch(color=NON_EMP_COLOR, label="Not in employee_data.csv"),
            matplotlib.patches.Patch(color=EMP_COLOR, label="Employee"),
        ],
        loc="lower right", frameon=False, fontsize=8.5,
    )
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    CHART_DIR.mkdir(exist_ok=True)
    chart_path = CHART_DIR / "failure_rate_top15.png"
    fig.savefig(chart_path, dpi=150)
    plt.close(fig)

    lines = [
        "### Failure rate by username",
        "",
        f"- **Usernames ranked:** {len(rates):,} (every username in the log, employee or not)",
        f"- **Excluded:** {no_attempt_employees:,} employees with no login attempts — failure rate is"
        " undefined (0 ÷ 0), so it is left null rather than shown as 0%",
        f"- **Top {top_n} by failure rate** (ties broken by more attempts, then UserName):",
        "",
        "| Rank | UserName | Employee? | Total attempts | Failed | Successful | Failure rate |",
        "|---:|---|---|---:|---:|---:|---:|",
    ]
    for i, row in top.iterrows():
        lines.append(
            f"| {i + 1} | {row['UserName']} | {'Yes' if row['IsEmployee'] else 'No'} | {row['Total']:,}"
            f" | {row['Failed']:,} | {row['Successful']:,} | {row['FailureRate'] * 100:.2f}% |"
        )
    lines += [
        "",
        f"![Top {top_n} usernames by login failure rate]({chart_path.relative_to(ROOT).as_posix()})",
        "",
    ]
    return "\n".join(lines)


def main():
    logins, employees = load_data()
    sections = [
        "# FACTS",
        "",
        f"Course: {COURSE} · NetID: {NETID}",
        "",
        "_Generated by `bot.py` — do not edit by hand; rerun the script instead._",
        "",
        part2_login_overview(logins, employees),
        part3_employee_logins(logins, employees),
        part3_failure_rates(logins, employees),
    ]
    FACTS_FILE.write_text("\n".join(sections))


if __name__ == "__main__":
    main()
