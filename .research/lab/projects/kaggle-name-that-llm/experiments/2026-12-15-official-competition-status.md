---
date: 2026-12-15
project: kaggle-name-that-llm
tags: [official-status, leaderboard, rules]
---

# Official Competition Status — 2026-12-15

取得時刻: 2026-12-15 16:29 JST。公式Kaggle MCPから competition metadata・Rules・Public leaderboardを確認。

- Competition ID `170484`; team count `9,617`; current user rank `3,467`。
- 公式deadline: 2027-01-14 23:59 UTC（2027-01-15 08:59 JST）。新規参加deadline: 2027-01-06 23:59 UTC。
- Public Leaderboard首位はUC Berkeley、score`.842`。これはPublic値であり、Private順位ではない。
- Submission rules: 1日最大5件、final judgingに最大2件。CompetitionはNotebook submissions only。
- External Data Rule 6(a): 外部データは全参加者に無償かつ平等に利用可能、またはReasonableness criteriaを満たす必要がある。利用時もWinner obligationsは残る。Competition-Specific Rule 5 (Winner License)では、勝者の提出コードにOSI承認ライセンスを求め、非互換ライセンスの入力データ/事前学習モデルには別扱いがある。
- 2026-12-15 16:29 JSTのCLI submissions一覧では、ref`59904027`は`PENDING`。状態に変化がないため提出ログへの追記は行っていない。
- Kaggle quota: GPU `0.01h used / 29.99h remaining / 30h total`; weekly refresh 2026-12-19 00:00 UTC (09:00 JST)。
- Host142は現在GLM Stage1がGPU0/1を使用中。16:30 JST時点のGPU0/1使用量は約7,037/6,446 MiB、MemAvailable約206.2 GiB。詳細は[GLM pilot log](2026-12-14-glm-flash-synthetic-pilot.md)。

Sources: [Competition](https://www.kaggle.com/competitions/name-that-llm), [Rules](https://www.kaggle.com/competitions/name-that-llm/rules), [Public Leaderboard](https://www.kaggle.com/competitions/name-that-llm/leaderboard).

取得時刻: 2026-12-15 22:20 JST（private preview直前の再確認）。Official MCP returned team count `9,672`, deadline `2027-01-14 23:59 UTC`, new-entrant deadline `2027-01-06 23:59 UTC`, max daily submissions `5`; top Public remains`.842`. Rules original rechecked: Specific Rule 2(b) allows 5 submissions/day and 2 final selections; Rule 5(a)(1) requires an OSI-approved license for winning submission/source code, with 5(a)(3) exception for incompatible input data/pretrained models; Rule 6(a) allows external data when publicly and equally available at no cost (or meeting Reasonableness criteria). No prohibition relevant to the planned private offline preview was found.

- Submission list: ref`59904027` changed from `PENDING` to `COMPLETE`, Public`.726`; one submission appears for 2026-12-15, so 4/5 daily slots remain.
- Pre-push Kaggle quota at 22:19 JST: GPU `0.01h used / 29.99h remaining / 30h total`; rate guard 5h `100%`, weekly `90%`.
- For V51, all 13 Dataset refs were rechecked as `Ready` (versions listed in the local candidate metadata); all 20 pinned Model variations returned the requested version numbers. The old Areeb-cited slug/version `kozykappa/name-that-llm-5-post-processing-experiments#382762375` and explicit version `51` on the current V51 slug both returned `Not found`; the locally pulled source remains the current slug's `/51` artifact titled as the `.741` candidate. Source-version-to-score mapping is unresolved and will be recorded as residual risk.
- Risk/decision: Rules 6(a) accessibility is met for the attached public assets; some have `Unknown`/`Other` licensing/provenance, and the `.741` citation mapping is unverified. Under the 2026-12-15 delegation decision, proceed with a permissive private preview and do not claim `.741` as our result.

取得時刻: 2026-12-15 23:04 JST（V51 full-runtime submission直前）。Official MCP returned 9,678 teams, top Public`.842`, deadline 2027-01-14 23:59 UTC, new-entry deadline 2027-01-06 23:59 UTC, max 5 daily submissions. Rules 2(b), 5(a), 6(a) were re-read. Rate guard: 5h `97%`, weekly `90%`; Kaggle GPU quota `0.02h/29.98h/30h`. Ref`59904027` is COMPLETE Public`.726` (one previous submission today, 4/5 slots available). V51 preview schema passed and the kernel is `COMPLETE`; submission ref`59922433` was then accepted as the next permissive full-runtime gate, leaving 3/5 daily slots. No paid service or restricted access was used; `.741` source-version mapping and some asset licenses/provenance remain unresolved risks, recorded in the V51 experiment log.
