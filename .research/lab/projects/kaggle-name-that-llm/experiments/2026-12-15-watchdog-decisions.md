---
date: 2026-12-15
project: kaggle-name-that-llm
tags: [operations, watchdog]
---

# 監視と自動再開の判断ログ

[spec](../specs/2026-12-15-watchdog-auto-resume-spec.md)。見張り（`.agents/skills/kaggle-workflow/scripts/kaggle_watchdog.py`）が異常を見つけたときの判断を、末尾の表に1行ずつ書く（スクリプトが追記する）。

## 実装と検証（2026-12-15、Claude Code）

- 実装：`kaggle_watchdog.py`（見張り・判断役の起動・tmux 操作・通知）、`.agents/skills/kaggle-workflow/references/watchdog-decision-guide.md`（判断役への指示）、設定 `~/.config/kaggle-watchdog/config`、状態 `~/.local/state/kaggle-watchdog/`。
- 検出（`--dry-run`、goal の DB はコピーを書き換えて使用）：blocked → `goal:blocked`、tmux なし → `tmux:missing`、tmux はあるが Codex が動いていない → `codex:not-running`、進捗が4時間止まった → `stalled`、実物 → 異常なし。すべて期待どおり。
- 提出の確認：`kaggle competitions submissions` の読み取りで、状態の変化（例：ref `59850510` が PENDING から COMPLETE、Public `.652`）を検出できた。初回は記録だけで通知しない。
- 判断（`--no-act`、過去の停止を再現した入力、Claude Code ヘッドレス）：11/26 guard の失敗 → resume（サンドボックスの外で guard）、11/27 再起動 → repair_resume、12/14 mirror の承認待ち → resume、有料 API の承認待ち（架空の例）→ escalate。4件とも期待どおり。ただし再起動の例では、判断役の出した JSON にカンマが抜けていて読めなかったので、項目ごとに拾う処理を足して、同じ出力で読めることを確かめた。
- 起動し直しの操作（偽の Codex を使った tmux で確認）：「Resume paused goal?」に Leave paused で答え、指示文を送れた。本物の Codex には送っていない。
- 通知：サーバーの postfix は設定されておらず動いていないため、`mail` では学外に送れない。通知の経路はユーザーと決め直す（spec の検証1）。それまでの通知は `~/.local/state/kaggle-watchdog/notifications.log` に残る。
- 2026-12-15 12:46 JST：ユーザーの承認で crontab に15分ごとの見張りを1行追加し、有効にした（通知はログだけ）。初回の手動実行で、提出15件の状態を記録した（異常なし）。締切後に crontab の行を消す。

## 判断の記録

| 日時 | 検出 | 判断 | 理由 | Codex への指示 |
|---|---|---|---|---|
| 2026-12-16 17:00 JST | goal:usage_limited | wait | goal の状態は usage_limited で、Codex の画面にも利用枠の上限と『6:03 PM に再試行可』が出ています。異常ではなく利用枠切れによる停止なので、枠が戻るまで待ちます。 |  |
| 2026-12-16 19:15 JST | goal:usage_limited | escalate | Claude の利用枠の guard を通らず、判断役を起動できなかった（5h remaining: 0% (used 100%, resets 2026-12-16 20:20 JST) weekly remaining: 67% (resets 2026-12-19 11:00 JST) recorded 2026-12-16 19:00:38 JST (14.4 m） |  |
