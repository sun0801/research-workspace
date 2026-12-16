---
date: 2026-12-16
project: kaggle-name-that-llm
tags: [official-status, leaderboard, rules, quota]
---

# Official Competition Status — 2026-12-16

取得時刻: 2026-12-16 00:11 JST。Kaggle公式MCPのCompetition・Public Leaderboard・Rulesと、認証済みCLIのquota・submission一覧を確認。

- Competition ID `170484`; team count `9,692`; user rank `2,688`。
- Deadline `2027-01-14 23:59 UTC`（1/15 08:59 JST）、new-entrant deadline `2027-01-06 23:59 UTC`。Notebook submissions only、Balanced Accuracy、1日最大5件、Final Submission最大2件。
- Public leaderboard首位はUC Berkeleyの`.842`（Public値）。銅圏境界`.733`は12/14に記録した試算値で、公式順位値ではない。
- Rules 2(b): daily 5 submissions / final up to 2. Rule 5(a)(1): winning submission and generation code must be OSI-approved with no commercial-use restriction; 5(a)(3): incompatible input-data/pretrained-model licenses are excepted from that code license. Rule 6(a): External Data must be free and equally accessible or satisfy Reasonableness; other winner obligations remain. Rule 4(a)/(b) restrict competition-data use and unauthorized access; breach may lead to disqualification. Rule 8(a) requires winning code, reproducible documentation and resource/environment details. Original text read from the official Rules page.
- Kaggle GPU quota: `0.02h` used, `29.98h` remaining of `30h`; weekly refresh `2026-12-19 00:00 UTC` / `09:00 JST`. Codex rate guard at 00:11 JST: 5h `92%` remaining, weekly `89%`.
- Kaggle submission dates are UTC; at 00:06 JST the Dec 15 UTC bucket contained three submissions (`59904027`, `59922433`, `59923658`), so 2/5 remained until the 2026-12-16 00:00 UTC / 09:00 JST reset.
- Risk line for eventual final selection: any failure to deliver reproducible winning code or satisfy Rules 5(a)/6(a) access and license conditions can invalidate prize eligibility; unknown public asset terms remain a documented permissive risk, while data access and winner-code obligations still apply.

Sources: [Competition](https://www.kaggle.com/competitions/name-that-llm), [Rules](https://www.kaggle.com/competitions/name-that-llm/rules), [Public Leaderboard](https://www.kaggle.com/competitions/name-that-llm/leaderboard).

## 09:02 JST pre-submit refresh

- Official MCP readback: 9,774 teams; Public top`.842`; deadline 2027-01-14 23:59 UTC; new-entry deadline 2027-01-06 23:59 UTC; 5 submissions/day and up to 2 final submissions. Rules 2(b), 5(a), and 6(a) were read from the official Rules page.
- Authenticated CLI: GPU quota `0.27/30.00h` used, `29.73h` remaining, refresh 2026-12-19 09:00 JST. Before the new submission, the Dec 16 UTC bucket had no submissions; Dec 15 refs `59928823` and `59930735` remained PENDING.
- Dennis v42 private replay was accepted as ref`59940647` at 09:02 JST, leaving 4/5 slots. Immediate status was PENDING. Public/Private score and exact runtime remain unknown.

## 10:34 JST pre-submit refresh

- Official MCP: 9,784 teams; Public top`.842`; deadline 2027-01-14 23:59 UTC; new-entry deadline 2027-01-06 23:59 UTC; Notebook-only, max five daily submissions, up to two final submissions. Rules 2(b), 5(a), and 6(a) read from the official Rules page; External Data must be free/equally accessible or meet Reasonableness, and winner license/reproducibility obligations remain.
- Authenticated CLI: GPU quota 0.28/30h used, 29.72h remaining; refresh 2026-12-19 09:00 JST. Before Kozy v2 submission the Dec 16 UTC bucket had one submission (`59940647` PENDING), four slots left. Rate guard 5h 93%, weekly 81%.
- Kozy V51 offset v2 was a distinct candidate with no same-kernel full-scoring ref active. One slot was used while Dennis remained pending; risk: shared Kaggle queue/quota can delay the two independent runs.

## 11:23 JST pre-submit refresh

- Official MCP: 9,790 teams; Public top`.842`; deadline 2027-01-14 23:59 UTC; new-entry deadline 2027-01-06 23:59 UTC; Notebook-only, max five daily submissions and up to two final submissions. Rules 2(b), 5(a), and 6(a) reread. Rules 5(a) requires OSI-approved submission code without commercial restrictions, excepts incompatible input-data/pretrained-model licenses, and may require a reproducible methodology; Rule 6(a) permits external data when public/equally accessible at no cost or meeting Reasonableness.
- Before V65-refine submission, rate guard was 5h 90% / weekly 81%; Kaggle GPU quota `0.29/30h` used and `29.71h` remaining. The UTC daily bucket held refs `59940647` and `59943942`, both PENDING, leaving three slots. After ref`59945668`, two slots remained. Risk accepted: three separate full runs may queue, but the quota covers their 9h caps; no paid/private input or API.
