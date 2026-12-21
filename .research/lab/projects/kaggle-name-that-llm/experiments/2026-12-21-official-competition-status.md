---
date: 2026-12-21
project: kaggle-name-that-llm
tags: [official-status, leaderboard]
---

# Official Competition Status — 2026-12-21

確認時刻: 2026-12-21 00:01–00:04 JST。Kaggle公式MCPでCompetition metadataとPublic Leaderboardを取得。Leaderboardは順位529・675・1058を含むページまで読み、`sun`の順位はCompetition metadataの`user_rank`とも照合。

- Competition ID `170484`、10,575 teams、metricはBalanced Accuracy、Notebook-only。締切は2027-01-14 23:59 UTC、新規参加期限は2027-01-06 23:59 UTC。
- Public leaderboard首位は`.844`。自チーム`sun`は675位 / `.754`。Competition metadataの`user_rank`も675。上位5%境界の529位は`.754`、上位10%境界の1058位は`.752`。
- 採点済みPublic bestはref `60117685` の`.754`（12/20 status記録）。今回のLeaderboardで同じ`.754`を確認した。Public順位はPrivate最終順位を確定しない。
- Risk line: Public上は12/20の662位から675位へ移り、scoreは`.754`で維持。銀境界scoreは同点`.754`、銅境界は`.752`。Private medal outcomeは未確定。

Sources: [Competition metadata](https://www.kaggle.com/competitions/name-that-llm), [Public Leaderboard](https://www.kaggle.com/competitions/name-that-llm/leaderboard).

## 11:03 JST update

After ref `60176252` completed, Kaggle official MCP returned the Public Leaderboard pages covering ranks 1–1,200. `sun` is now rank 759 at `.754`; the leader remains `.844`, rank 515 and rank 759 both show `.754`, and rank 1,058 shows `.753`. Thus the medal-boundary score is unchanged for silver (`.754`) and up one thousandth for bronze (`.753`) relative to the 00:04 snapshot. The `.740` result did not replace the team's `.754` best. Public rank moved from 675 to 759; Private standing remains unknown.
