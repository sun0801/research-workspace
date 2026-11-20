---
date: 2026-11-21
project: kaggle-name-that-llm
type: source-audit-log
---

# Public source audit — 2026-11-21

- 07:58 JST | https://www.kaggle.com/code/alexchilton/name-that-llm-0-702-all-public-what-failed/24 (slugは旧`…-0-701-…`から改名。`kaggle kernels pull …/24`で取得) | v24の冒頭はomkarpattanaik123 V28を実行し、作者アカウントでPublic`.683`（2026-11-10提出）と記載。予測経路は`CONFIG['native_embedding']`で`lightningv08/ntl-olmo2-native24-final-inference-assets/ntl-native-q8-multidepth-fivefold-0679`を**share 0.4**で読み、GSQ（`gsq_share 0.07`）とntl666 prefit cacheも使う。OQ4は予測経路に無い（mountのみ）。`deb`はhandwriting-blend（CC BY-SA 4.0）。 | **strict: (b) 試さない／permissive: 候補** | 2026-11-21の2本立て方針で、native Q8・GSQ・prefitはstrict系で使えない。11/19の「(a) 試す」はstyle cacheだけを見た判定で、native等の確認が抜けていた。permissive系では`.682`と同系統で上回る根拠がないため、`.704` permissive forkを優先する。
