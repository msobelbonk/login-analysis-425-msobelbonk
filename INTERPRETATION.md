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
- Agent's answer: The 439 missing LogEntry numbers fall on only 13 dates between May 28 and August 9, 2022, and ABovaird72 is the only one of the 472 usernames in the log with a login attempt on every one of those dates — including Memorial Day, when she logged in once at 14:38 and the day's only missing entry follows about 35 minutes later. Because she logs in on 143 days, frequent logins alone mean nothing under the company's policy, so this establishes only that she had the opportunity on every affected date; it doesn't show she had the access rights or performed the deletions, and 23 other users were present on 12 of the 13 dates.
- Do you agree? Yes. The agent reaches the same candidate I did, and its facts match what the bot computed in FACTS.md (439 missing entries, 13 gap dates, ABovaird72 the only username active on all 13, 23 users active on 12). I also agree with its limits: being present on every affected date shows opportunity, not that she had permission to delete records or actually did, so I would not conclude anything until the database audit trail and delete permissions are checked. One point I would add is that a gap shows where a deleted record sat in the sequence, not when it was deleted, so the "35 minutes later" timing on Memorial Day supports the pattern but is weaker evidence than it sounds.

## Part 5 — Holidays

Your baseline/expectation and what the bot found:

[What did you expect, and what did the bot compute?]

The agent's take:
- Agent's answer: Independence Day (Monday, July 4, 2022) doesn't match the expectation. Memorial Day (164 attempts), Labor Day (169), and Thanksgiving (180) each had only 2.03–2.25% of a normal same-weekday average (about 8,000) and were below even the Sunday average of 717, with mostly successful attempts from about 115–125 users, all from the US. July 4 had 8,533 attempts — 105.41% of a normal Monday (8,095) — on a day the company was closed, but 8,458 of those attempts failed (only 75 succeeded) and 8,444 came from outside the US (only 89 from the US, in line with the other holidays), while unique users (73) were the lowest of the four holidays. Take away the outside-US attempts and July 4 looks like a normal holiday; the extra volume is a burst of failed, foreign attempts by few users. To find out why, I would investigate: (1) the source of the outside-US attempts — which countries, IP addresses, and usernames, and whether they were spread across many accounts or aimed at one; (2) the timing — when the attempts started and stopped and how fast they came, since thousands of attempts in a short window points to automated password guessing; (3) whether any of the attacking IPs or targeted accounts ever logged in successfully, on July 4 or later; (4) what the targeted accounts did afterward, such as logins from new locations or unusual times, or a sudden stop in activity; and (5) whether the company's controls worked — account lockout or IP blocking after repeated failures, alerts, and whether the attack was noticed and reported at the time.
- Do you agree? Yes. The agent correctly identifies July 4 as the only holiday that doesn't fit, and its numbers match holiday_summary.csv exactly. I agree with its reasoning that the spike is not employees working on a closed day: the 89 US attempts and 73 unique users are in line with the other holidays, so the excess comes entirely from failed outside-US attempts. The bot's detail in FACTS.md already answers the agent's first three questions — all 8,444 outside-US attempts came from North Korea against one account, EJeanneau51, from 100 IP addresses between 04:11 and 06:31, and none succeeded — so I agree the most important open items are what happened to that account afterward and whether lockout or alerting controls responded. One thing I would add is that a single 8,000-attempt holiday is large enough to distort any average that includes it, which is why excluding holidays from the baselines matters.

## Part 6 — Travel distance

Your threshold and what the bot flagged:

[What threshold or rule did you use, and how many pairs did it flag?]

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 7 — What we found on our own

[What did you look for? What (if anything) did you find? Do you think it's worth escalating? What's one additional check that would help you decide?]
