# Findings and Interpretation

**Course/NetID:** [fill in, e.g. "ACC 625, jsmith22"]

This file is entirely yours — `bot.py` never reads or writes it. `FACTS.md`, the CSVs, and the charts are the computed half of this lab; this file is the judgment half. Replace every bracketed placeholder below with your actual answer. A few sentences per item is normally enough.

## Part 2 — Logins by day of week

**Does the day-of-week pattern make sense?** Yes — it matches a normal Monday–Friday workweek. Monday through Friday are all similar (about 232,000–252,000 attempts each), Saturday drops to about 60,000 (roughly a quarter of a typical weekday), and Sunday is lowest at about 22,000. Weekends account for only about 6% of all 1,292,180 attempts. The small differences between weekdays are partly calendar-driven: the May 1–November 30, 2022 window has 31 Mondays, Tuesdays, Wednesdays, and Sundays but only 30 Thursdays, Fridays, and Saturdays, so per occurrence the weekdays are even closer (about 7,600–8,100 attempts per day). Monday is slightly lower per day than Tuesday, Wednesday, and Friday; three holidays in this window fall on Mondays (Memorial Day, July 4, Labor Day), which could explain it, but that has not been tested yet (Part 5). The counts alone don't tell us whether the weekend logins are routine work or something unusual.

**Does the chart make anything easier to see than the numbers alone?** Yes. The chart shows the weekday/weekend split instantly — five tall bars of nearly equal height followed by a sharp drop on Saturday and an even smaller Sunday bar — whereas the table requires reading and comparing seven six-digit numbers. It also makes the proportions easy to judge (Saturday about a quarter of a weekday, Sunday a sliver) and shows that the weekday-to-weekday differences are minor compared with the weekend drop. The table is still better for exact values and for comparing close days such as Monday and Thursday.

## Part 3 — The failure-rate list

EJeanneau51's 82% failure rate is suspicious because 8,630 of the account's 10,526 login attempts failed — about four times the 19.85% failure rate across all logins and well above the next-highest employee (57%) — and that combination of very high volume and mostly failed attempts could indicate someone repeatedly trying to guess the account's password rather than an employee occasionally mistyping it.

**Post-termination logins:** There are 4,595 login attempts (3,413 successful, 1,182 failed) by 5 employees on dates at least one day after their EndDate. Four of them have EndDates in September–November 2022, while KMathwen54's EndDate is in 2013 but the account has logins throughout the May–November 2022 data.

**Inactive accounts (30+ days, not terminated):** Of the 466 employees with no EndDate who have at least one login, 2 had not logged in for 30 or more days as of December 1, 2022: AFilon70 (107 days) and EJeanneau51 (45 days).

**Non-employee logins:** 1,277 login attempts use a username that is not in the employee file, all of them under the username Admin; none succeeded and all 1,277 failed. The failures came from 42 countries, none of them the United States, led by China (220), Canada (168), Germany (159), and the United Kingdom (96).

## Part 4 — Who deleted the records

Your candidate and one-sentence reasoning:

ABovaird72 (Alena Bovaird) is the most likely candidate, because she is the only one of the 472 usernames in the log who logged in on every one of the 13 dates where the 439 missing LogEntry numbers occur — including Memorial Day (May 30, 2022), when she logged in once at 14:38 and the day's only missing entry falls shortly after. This is circumstantial evidence based on who was present, not proof: the log does not record who deleted anything, and several other users were active on 12 of the 13 dates, so the next step would be to check system audit logs and who has permission to delete log records.

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 5 — Holidays

Your baseline/expectation and what the bot found:

[What did you expect, and what did the bot compute?]

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 6 — Travel distance

Your threshold and what the bot flagged:

[What threshold or rule did you use, and how many pairs did it flag?]

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 7 — What we found on our own

[What did you look for? What (if anything) did you find? Do you think it's worth escalating? What's one additional check that would help you decide?]
