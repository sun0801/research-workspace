# Figure Manifest

## Source

- 用途：[11/20 MTG 議事録](../../../meetings/2026-11-20-mtg.md)の「今週やったこと」（来週の振り返り用）
- 生成：2026-11-20、`python3 recap_figs.py`（matplotlib、Noto Sans CJK JP）。新しい計算はせず、既存のデータ・ログの値を描いただけ
- sha256：
  - 5751845084e1d70b1f8495807a101ddd831cdd925e935971d5288653df451fb8  01-state-contribution.png
  - 7a5bc5d999b356acbe774b714aa821ef6fddc681b500e85c72161a54faa0a2ab  02-correspondence-swap.png
  - cd861f8f121df50b4d26c0445ff4cf698f7ae3786b1a1d950fd0fe3547c85835  03-grad-ratio-by-clip-length.png

## Figures

| file | type | purpose | source | note |
|---|---|---|---|---|
| 01-state-contribution.png | recap | 持ち越したフレーム数ごとの、Mambaの出力のうち持ち越したstateから来る分（64段・128段） | [11/17 ログ](../../../experiments/2026-11-17-mamba-state-time-constants.md)、`experiments/figures/2026-11-17-mamba-state-time-constants/data/dt_probe_A.json`（`out_share_carry`） | V3（条件A、22 epoch）、tuningの最初の8動画・22対象、推論だけ。256段は最大2.1%と小さいので省いた |
| 02-correspondence-swap.png | recap | C1：学習済みA-bの重みのまま推論時だけ対応付けを差し替えたときの、動かさない場合とのJ&Fの差と95%区間 | `experiments/figures/2026-11-18-stage0-method/data/c1_summary.md` | tuning 125動画・313物体。基準案3×3は省いた |
| 03-grad-ratio-by-clip-length.png | recap | 区間の長さ（4・8・16フレーム）ごとの、‖A_logの勾配‖／‖in_projの勾配‖の区間ごとの中央値と bootstrap 95%区間 | [11/19 ログ](../../../experiments/2026-11-19-clip-length-grad-probe.md)の表 | RTX PRO 4500、64区間、重みは更新しない。256段は省いた |
