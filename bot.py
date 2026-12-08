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


INACTIVE_AS_OF = pd.Timestamp("2022-12-01")
INACTIVE_DAYS = 30


def part3_post_termination_logins(logins, employees):
    """Part 3: every login dated at least one day after the employee's EndDate."""
    # Inner join: only usernames with an employee record have an EndDate.
    merged = logins.merge(employees, on="UserName", how="inner", validate="m:1")
    # A null EndDate (still employed) makes this comparison False, so it is never flagged.
    days_after_end = (merged["Date"] - merged["EndDate"]).dt.days
    post = merged[days_after_end >= 1].copy()
    post["EmployeeName"] = post["FirstName"] + " " + post["LastName"]

    result = post.sort_values("LogEntry")[["LogEntry", "EmployeeName", "EndDate", "Date", "LoginSuccess"]]
    result = result.rename(columns={"Date": "LoginDate"})
    out_path = ROOT / "post_termination_logins.csv"
    result.to_csv(out_path, index=False, date_format="%Y-%m-%d")

    outcome = result["LoginSuccess"].value_counts()
    per_user = (
        post.groupby("UserName")
        .agg(EndDate=("EndDate", "first"), FirstLoginAfterEnd=("Date", "min"),
             LastLoginAfterEnd=("Date", "max"), Attempts=("Date", "size"),
             Successful=("LoginSuccess", lambda s: int((s == "Success").sum())))
        .sort_index()
    )

    lines = [
        "### Post-termination logins",
        "",
        f"- **Rows in `{out_path.name}`:** {len(result):,} login attempts dated 1+ day after the employee's"
        f" EndDate, by {len(per_user):,} employees",
        f"- **Successful:** {int(outcome.get('Success', 0)):,} · **Failed:** {int(outcome.get('Failure', 0)):,}",
        "- Employees with a blank EndDate (still employed) are never flagged.",
        "",
        "| UserName | EndDate | First login after EndDate | Last login after EndDate | Attempts | Successful |",
        "|---|---|---|---|---:|---:|",
    ]
    for user, r in per_user.iterrows():
        lines.append(
            f"| {user} | {r['EndDate']:%Y-%m-%d} | {r['FirstLoginAfterEnd']:%Y-%m-%d}"
            f" | {r['LastLoginAfterEnd']:%Y-%m-%d} | {r['Attempts']:,} | {r['Successful']:,} |"
        )
    lines.append("")
    return "\n".join(lines)


def part3_inactive_accounts(logins, employees):
    """Part 3: non-terminated employees with no successful login for 30+ days as of 2022-12-01."""
    # Not terminated = blank EndDate, or an EndDate on/after the as-of date.
    active = employees[employees["EndDate"].isna() | (employees["EndDate"] >= INACTIVE_AS_OF)]
    active_with_attempts = logins.loc[logins["UserName"].isin(active["UserName"]), "UserName"].unique()

    # "Logged in" = a successful attempt.
    last_login = (
        logins[(logins["LoginSuccess"] == "Success") & logins["UserName"].isin(active_with_attempts)]
        .groupby("UserName")["Date"].max()
        .rename("LastLoginDate")
        .reset_index()
    )
    # Employees with attempts but no success have no LastLoginDate (null); reported separately.
    never_succeeded = sorted(set(active_with_attempts) - set(last_login["UserName"]))

    last_login["TimeToLogin"] = (INACTIVE_AS_OF - last_login["LastLoginDate"]).dt.days
    result = last_login[last_login["TimeToLogin"] >= INACTIVE_DAYS].sort_values(
        ["TimeToLogin", "UserName"], ascending=[False, True]
    )[["UserName", "LastLoginDate", "TimeToLogin"]]
    out_path = ROOT / "inactive_accounts.csv"
    result.to_csv(out_path, index=False, date_format="%Y-%m-%d")

    lines = [
        "### Inactive accounts",
        "",
        f"- **Population:** {len(active_with_attempts):,} non-terminated employees (blank EndDate) with at"
        " least one login attempt",
        f"- **Rows in `{out_path.name}`:** {len(result):,} with no successful login for {INACTIVE_DAYS}+ days"
        f" as of {INACTIVE_AS_OF:%Y-%m-%d} (TimeToLogin = days from LastLoginDate to {INACTIVE_AS_OF:%Y-%m-%d})",
        f"- Employees with attempts but no successful login (no LastLoginDate, left null): {len(never_succeeded):,}",
        "",
        "| UserName | LastLoginDate | TimeToLogin (days) |",
        "|---|---|---:|",
    ]
    for _, r in result.iterrows():
        lines.append(f"| {r['UserName']} | {r['LastLoginDate']:%Y-%m-%d} | {r['TimeToLogin']:,} |")
    lines.append("")
    return "\n".join(lines)


def part3_non_employee_logins(logins, employees):
    """Part 3: login attempts whose UserName is not in the employee file (anti-join)."""
    non_emp = logins[~logins["UserName"].isin(employees["UserName"])]
    outcome = non_emp["LoginSuccess"].value_counts()
    failures = non_emp[non_emp["LoginSuccess"] == "Failure"]
    by_country = (
        failures.groupby("Country").size().rename("Failures").reset_index()
        .sort_values(["Failures", "Country"], ascending=[False, True])
    )
    usernames = ", ".join(sorted(non_emp["UserName"].unique())) or "none"

    lines = [
        "### Non-employee logins",
        "",
        f"- **Attempts with a username not in `employee_data.csv`:** {len(non_emp):,} (username(s): {usernames})",
        f"- **Successful:** {int(outcome.get('Success', 0)):,} · **Failed:** {int(outcome.get('Failure', 0)):,}",
        f"- **Failures by country** ({len(by_country):,} countries):",
        "",
        "| Country | Failures |",
        "|---|---:|",
    ]
    lines += [f"| {r['Country']} | {r['Failures']:,} |" for _, r in by_country.iterrows()]
    lines.append("")
    return "\n".join(lines)


def part4_missing_log_entries(logins):
    """Part 4: LogEntry numbers missing between the first and last entry, plus who was active on gap dates."""
    ordered = logins.sort_values("LogEntry").reset_index(drop=True)
    first, last = int(ordered["LogEntry"].min()), int(ordered["LogEntry"].max())
    present = set(ordered["LogEntry"])
    missing = [n for n in range(first, last + 1) if n not in present]
    out_path = ROOT / "missing_log_entries.csv"
    pd.DataFrame({"LogEntry": missing}).to_csv(out_path, index=False)

    # Each gap sits between two consecutive rows; date it by the row just after the gap.
    step = ordered["LogEntry"].diff()
    after_gap = ordered[step > 1].assign(Missing=(step[step > 1] - 1).astype(int))
    gap_sizes = after_gap["Missing"].value_counts().sort_index()
    by_date = after_gap.groupby(after_gap["Date"].dt.strftime("%Y-%m-%d")).agg(
        Gaps=("Missing", "size"), Missing=("Missing", "sum")
    )
    gap_dates = list(by_date.index)

    # Raw material for the judgment question: who logged in on every gap date.
    on_gap_dates = logins[logins["Date"].dt.strftime("%Y-%m-%d").isin(gap_dates)]
    coverage = on_gap_dates.groupby("UserName")["Date"].nunique()
    on_all = sorted(coverage[coverage == len(gap_dates)].index)
    on_all_but_one = int((coverage == len(gap_dates) - 1).sum())

    lines = [
        "## Part 4 — Missing log entries",
        "",
        f"- **LogEntry range:** {first:,} to {last:,} ({len(ordered):,} rows present)",
        f"- **Missing LogEntry numbers:** **{len(missing):,}** across {len(after_gap):,} gaps"
        f" (full list in `{out_path.name}`)",
        "  - Gap sizes: " + ", ".join(f"{n:,} gap(s) of {size}" for size, n in gap_sizes.items()),
        "- Only gaps between the first and last entry can be detected; deletions before or after that"
        " range would not show up.",
        f"- **Dates with gaps:** {len(gap_dates)} (dated by the first row after each gap)",
        "",
        "| Date | Day | Gaps | Missing entries |",
        "|---|---|---:|---:|",
    ]
    for d, r in by_date.iterrows():
        lines.append(f"| {d} | {pd.Timestamp(d):%A} | {r['Gaps']:,} | {r['Missing']:,} |")
    lines += [
        "",
        f"- **Usernames with a login attempt on all {len(gap_dates)} gap dates:**"
        f" {', '.join(on_all) if on_all else 'none'}",
        f"- Usernames active on {len(gap_dates) - 1} of the {len(gap_dates)} gap dates: {on_all_but_one:,}",
        "",
    ]
    return "\n".join(lines)


HOLIDAYS = {
    "Memorial Day": "2022-05-30",
    "Independence Day": "2022-07-04",
    "Labor Day": "2022-09-05",
    "Thanksgiving": "2022-11-24",
}


def part5_holidays(logins):
    """Part 5: logins on company holidays vs. same-weekday and Sunday baselines; CSV + chart."""
    holiday_dates = pd.to_datetime(list(HOLIDAYS.values()))

    # One row per calendar date in the log's range. A date with no log rows truly had
    # 0 attempts (none occur in this data, but the reindex makes that explicit).
    calendar = pd.date_range(logins["Date"].min(), logins["Date"].max(), freq="D")
    daily = logins.groupby("Date").size().reindex(calendar, fill_value=0).rename("Attempts").to_frame()
    daily["DayOfWeek"] = daily.index.day_name()
    baseline_days = daily[~daily.index.isin(holiday_dates)]  # holidays excluded from baselines
    weekday_avg = baseline_days.groupby("DayOfWeek")["Attempts"].mean()
    sunday_avg = weekday_avg["Sunday"]

    rows = []
    for name, date_str in HOLIDAYS.items():
        d = pd.Timestamp(date_str)
        day = logins[logins["Date"] == d]
        dow = d.day_name()
        same_avg = weekday_avg[dow]
        rows.append({
            "Holiday": name,
            "Date": date_str,
            "DayOfWeek": dow,
            "LoginAttempts": len(day),
            "Successful": int((day["LoginSuccess"] == "Success").sum()),
            "Failed": int((day["LoginSuccess"] == "Failure").sum()),
            "UniqueUsers": day["UserName"].nunique(),
            "AttemptsFromUS": int((day["Country"] == "United States").sum()),
            "AttemptsOutsideUS": int((day["Country"] != "United States").sum()),
            "SameWeekdayAvg": round(same_avg, 2),
            "PctOfSameWeekdayAvg": round(len(day) / same_avg * 100, 2),
            "SundayAvg": round(sunday_avg, 2),
        })
    summary = pd.DataFrame(rows)
    out_path = ROOT / "holiday_summary.csv"
    summary.to_csv(out_path, index=False)

    # Largest outside-US source on any holiday (data-driven, no country hard-coded).
    foreign = logins[logins["Date"].isin(holiday_dates) & (logins["Country"] != "United States")]

    # Chart: one group per holiday; actual (stacked US / outside US) vs. two baselines.
    US_COLOR, FOREIGN_COLOR, WEEKDAY_COLOR, SUNDAY_COLOR = "#4C72B0", "#C0392B", "#B8C2CC", "#6C7A89"
    x = range(len(summary))
    w = 0.26
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.bar([i - w for i in x], summary["AttemptsFromUS"], w, color=US_COLOR, label="Actual — from US")
    ax.bar([i - w for i in x], summary["AttemptsOutsideUS"], w, bottom=summary["AttemptsFromUS"],
           color=FOREIGN_COLOR, label="Actual — from outside US")
    ax.bar(list(x), summary["SameWeekdayAvg"], w, color=WEEKDAY_COLOR, label="Same-weekday average (non-holiday)")
    ax.bar([i + w for i in x], summary["SundayAvg"], w, color=SUNDAY_COLOR, label="Sunday average")
    for i, r in summary.iterrows():
        for xpos, val in ((i - w, r["LoginAttempts"]), (i, r["SameWeekdayAvg"]), (i + w, r["SundayAvg"])):
            ax.text(xpos, val + 120, f"{val:,.0f}", ha="center", va="bottom", fontsize=8.5)
    ax.set_xticks(list(x))
    ax.set_xticklabels([f"{r['Holiday']}\n{r['Date']} ({r['DayOfWeek'][:3]})" for _, r in summary.iterrows()])
    ax.set_ylabel("Login attempts")
    ax.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("{x:,.0f}"))
    ax.set_ylim(0, max(summary["LoginAttempts"].max(), summary["SameWeekdayAvg"].max()) * 1.18)
    ax.set_title("Holiday login attempts vs. baselines")
    ax.legend(frameon=False, fontsize=8.5, loc="upper right", ncol=2)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    CHART_DIR.mkdir(exist_ok=True)
    chart_path = CHART_DIR / "holiday_logins_vs_baseline.png"
    fig.savefig(chart_path, dpi=150)
    plt.close(fig)

    lines = [
        "## Part 5 — Holidays",
        "",
        "- **Expectation:** the company is closed, so holiday logins should look like a closed day (the"
        f" Sunday average, {sunday_avg:,.0f}) and far below a normal day of the same weekday.",
        "- **Baselines:** average attempts on all non-holiday dates of the same weekday, and on all"
        f" non-holiday Sundays, {calendar[0]:%Y-%m-%d} to {calendar[-1]:%Y-%m-%d}"
        f" (full detail in `{out_path.name}`)",
        "",
        "| Holiday | Date | Attempts | Successful | Failed | Unique users | From US | Outside US"
        " | Same-weekday avg | % of same-weekday avg | Sunday avg |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for _, r in summary.iterrows():
        lines.append(
            f"| {r['Holiday']} | {r['Date']} ({r['DayOfWeek'][:3]}) | {r['LoginAttempts']:,} | {r['Successful']:,}"
            f" | {r['Failed']:,} | {r['UniqueUsers']:,} | {r['AttemptsFromUS']:,} | {r['AttemptsOutsideUS']:,}"
            f" | {r['SameWeekdayAvg']:,.0f} | {r['PctOfSameWeekdayAvg']:.2f}% | {r['SundayAvg']:,.0f} |"
        )
    lines.append("")
    if len(foreign):
        lines += ["- **Outside-US attempts on holidays:**", ""]
        detail = (
            foreign.groupby(["Date", "Country", "UserName"])
            .agg(Attempts=("LogEntry", "size"),
                 Successful=("LoginSuccess", lambda s: int((s == "Success").sum())),
                 IPs=("IPAddress", "nunique"), First=("LoginTime", "min"), Last=("LoginTime", "max"))
            .reset_index().sort_values(["Attempts", "Date"], ascending=[False, True])
        )
        lines += [
            "| Date | Country | UserName | Attempts | Successful | Distinct IPs | Time range |",
            "|---|---|---|---:|---:|---:|---|",
        ]
        for _, r in detail.iterrows():
            lines.append(
                f"| {r['Date']:%Y-%m-%d} | {r['Country']} | {r['UserName']} | {r['Attempts']:,}"
                f" | {r['Successful']:,} | {r['IPs']:,} | {r['First']}–{r['Last']} |"
            )
        lines.append("")
    lines += [
        f"![Holiday login attempts vs. baselines]({chart_path.relative_to(ROOT).as_posix()})",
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
        part3_post_termination_logins(logins, employees),
        part3_inactive_accounts(logins, employees),
        part3_non_employee_logins(logins, employees),
        part4_missing_log_entries(logins),
        part5_holidays(logins),
    ]
    FACTS_FILE.write_text("\n".join(sections))


if __name__ == "__main__":
    main()
