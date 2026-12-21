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

## 19:55 JST update

Kaggle official MCP returned 10,702 teams; `sun` is rank 899 at `.754`, while the leader is `.844`. The sampled score at the approximate top-5% cutoff (rank 535) and top-10% cutoff (rank 1,070) is `.754` at both positions, with ties in the leaderboard. The medal cutoffs are therefore score-based estimates, not unique-rank guarantees. Official Rules §2 allows five submissions per day and up to two final submissions; §6(a) permits external data that is publicly available and equally accessible at no cost or meets its reasonableness criteria. Code requirements retain the 9-hour notebook ceiling and offline execution requirement. Kaggle CLI quota reported 29.94/30 GPU hours remaining (refresh 2026-12-26 09:00 JST). Submission ref `60195595` was last observed at 19:48 JST as `PENDING`; no later status was checked in this update. V26 remains unpushed and unsubmitted pending V22's terminal status.

Sources: Kaggle MCP `get_competition`, `get_competition_leaderboard`, `list_competition_pages`; Kaggle CLI `kaggle quota`.

## 20:18 JST result and pre-push snapshot

Authenticated Kaggle CLI returned ref `60195595` as `COMPLETE`, Public `.756` (submission time 11:36:46.910 JST). This is the new team best, above ref `60117685` at `.754`; the daily submission list shows one 12/21 UTC submission and no other pending ref. Kaggle MCP `get_competition` returned 10,705 teams and `user_rank=357`; paginated Public Leaderboard independently found team `sun` at rank 357 with `.756`. The top score is `.844`; score at approximate top-5% rank 535 and top-10% rank 1,070 is `.754` (ties). Rules page confirms a five-submission daily maximum, up to two final submissions, and §6(a)'s public/equally accessible/no-cost or reasonableness condition. Kaggle GPU quota is 29.94/30h (refresh 2026-12-26 09:00 JST); rate guard passed at 20:18 JST with 28% 5h and 51% weekly remaining. V26 is eligible for its single private push; no submission has been made for V26.

Sources: Kaggle CLI `kaggle competitions submissions`, `kaggle quota`; Kaggle MCP `get_competition`, paginated `get_competition_leaderboard`, `list_competition_pages`.

## 23:04–23:05 JST pre-submit snapshot

Before V26 ref `60222825` was submitted, Kaggle CLI showed V22 ref `60195595` complete at `.756`, no other nonterminal submissions, and one prior submission for 12/21 UTC. The official competition metadata reported 10,731 teams and rank 404; the paginated leaderboard found `sun` at rank 406 / `.756` (top ties), the leader at `.844`, rank 535 at `.755`, and rank 1,070 at `.754`. Rules §2 allows five submissions/day and up to two final submissions; §6(a) allows external data publicly/equally available at no cost or meeting the reasonableness condition. Quota was 29.93/30 GPU hours. Rate guard after reset reported 5h 100% and weekly 46%. V26's private preview was `COMPLETE` with 3-row public-format output; full-scoring ref `60222825` was initially `PENDING` at 23:05 JST. Today's submission count is now 2/5.
