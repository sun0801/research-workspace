---
date: 2026-12-20
project: kaggle-name-that-llm
tags: [official-status, leaderboard, rules, quota, gpu]
---

# Official Competition Status — 2026-12-20

確認時刻: 2026-12-20 18:18–18:35 JST。Kaggle公式MCPのCompetition・Public Leaderboard・Rules、認証済みCLIのsubmission一覧とGPU quota、rate guard、Host142ローカル状態およびHost141 SSH状態を確認。

- Competition ID `170484`。10,533 teams、metricはBalanced Accuracy、Notebook-only。締切は2027-01-14 23:59 UTC（1/15 08:59 JST）、new-entrant deadlineは2027-01-06 23:59 UTC。公式設定は1日5件、Final Submissionsは最大2件。
- Public leaderboard: top `.844`、team `sun` はrank 662 / `.754`。順位515のscoreは`.754`（銀圏境界）、順位1,031は`.752`（銅圏境界）。自チームのPublic bestはref `60117685` の`.754`で、ref `60095525` は`.747`。
- 認証済みCLIでは12/20 UTCの提出なし。日次枠は5/5利用可能。直近提出はref `60117685`（12/19 14:19:37 UTC）。
- Kaggle GPU quotaは`0.03/30.00h` used、`29.97h` remaining、refreshは2026-12-26 00:00 UTC / 09:00 JST。rate guardは5h remaining 98%、weekly remaining 94%、status `ok`（18:18 JST）。
- Host142 (`142-X10DAi`): GPU0 A4000は15 MiB使用・15,960 MiB空き、GPU1 RTX PRO 4500 Blackwellは174 MiB使用・31,927 MiB空き。`MemAvailable` 221,479,632 kB。`user.slice` は209,896,869,888 / 212,831,432,704 bytesで上限に近い（約2.7 GiB headroom）。Kimi pilotは終了しておりGPUは解放済み。再利用可能なcacheかを確認しないまま追加GPU jobを重ねない。
- Host141 (`141-X9DAi`): GPU0/1/2は各174/15/15 MiB使用、各15,799/15,960/15,960 MiB空き。`MemAvailable` 127,477,804 kB。確認時点で実行中GPU jobは見えない。
- Rules pageを再確認。Competition-specific Sections 2.2(a,b) は1日最大5件と最終2件、4(a,b)はCompetition Dataの利用・保護、5(a)はwinner codeのOSI licenseとincompatible input-data/pretrained-modelの例外、6(a,b)は外部データの公開・等アクセス性またはReasonablenessと費用・制限の考慮、winner obligationsは別途維持と記載。最終2件を選ぶ時点でwinner条件と失格条件の原文を改めて確認する。
- Risk line: current leaderboard shows a `.754` public reference already above the `.746` planning threshold, but Public rank does not establish Private medal placement; exact final selection and Private standing remain open.

Sources: [Competition](https://www.kaggle.com/competitions/name-that-llm), [Rules](https://www.kaggle.com/competitions/name-that-llm/rules), [Public Leaderboard](https://www.kaggle.com/competitions/name-that-llm/leaderboard).
