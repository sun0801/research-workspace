---
date: 2026-11-20
project: kaggle-name-that-llm
tags: [continuation, handoff, host141, qwen3-14b, glm-w125]
---

# 2026-11-20 担当切り替えログ

## 切り替え

2026-11-20 22:25 JST、ユーザー指示によりKaggle担当をClaude Codeへ切り替える。Codexはgoalをpausedにし、2026-11-21 11:00 JSTまで再開しない。specの「担当エージェントの切り替え（2026-11-13）」を再読済み。実行中jobは止めず、重複起動もしない。Host142はKaggleに使わない。

## 実行中jobと再開位置（22:24 JST採取）

- **Host141 Qwen3-14B fold0**: PID `292226`（wrapper `292225`）稼働中。GPU0 UUID `GPU-c542e903-dac3-5541-ea10-2b66b06e5f61` 固定。run-dir `artifacts/gpu19-qwen3-14b-base-keep27-openpool-v15-host141-gpu0-fold0-resume-fix`、`--fold0 --resume`。最後に確認した保存済みstepは **9700**、`next_batch=174600`、mean loss `1.385558`、`stop_requested=false`。stage1の最新位置は `fold0/fold-0/stage1/latest.json`（run-dir内の`fold0` symlink経由）。直近25 updateは409秒（16.36秒/update）。残り約14,226 stage1 + 240 stage2 updateで、stage2を同速と仮定した15%余裕込みETAは約75.6時間（11/24 02:00 JST頃）。
- **Host141 Qwen3-14B full-fit**: PID `162831`（wrapper `162830`）稼働中。GPU1 UUID `GPU-51b57ca0-53ca-3266-7105-efc692a6c834` 固定。run-dir `artifacts/gpu19-qwen3-14b-base-keep27-openpool-v15-fullfit-host141-gpu1`、`--full-fit --long-fit-reported --parallel-full-fit-before-fold0`。最後に確認した保存済みstepは **5500**、`next_batch=99000`、mean loss `1.555383`、`stop_requested=false`。stage1のlatestは`final-fit/final-fit/stage1/latest.json`。直近25 updateは409秒（16.36秒/update）。残り約18,426 stage1 + 300 stage2 updateで、同じ仮定の15%余裕込みETAは約97.9時間（11/25 00:16 JST頃）。両ETAともstage2未実測の暫定値。
- **BA guard**: PID `163200`稼働中。fold0 summaryを監視し、BA `<.58`ならfull-fitへgraceful stopを要求する。fold0 run-dir内の`fold0` symlinkはguardの参照先`artifacts/gpu19-qwen3-14b-base-keep27-openpool-v15/fold0/summary.json`へつながる。fold0完了前のためBA結果はまだない。
- **資源**: 141-X9DAi。GPU0/1使用量は11,055/10,977 MiB、GPU2は15 MiB。pilot peak＋4,096 MiB gateはGPU0 14,718/16,376 MiB、GPU1 14,796/16,376 MiB。両run同時の`MemAvailable=112,516,492 kB`（約107.3 GiB）。
- **Kaggle W125全件runtime rehearsal**: `suntree0801/ntl-682-glm-likelihood-w125` status `RUNNING`（22:24 JST、Kaggle CLI）。これはofficial train全2,699行を使うprivate timing rehearsalで、LB検証ではない。terminal後に`kaggle kernels output suntree0801/ntl-682-glm-likelihood-w125 -p <tmp-dir>`でログ・execution contract・submission.parquetを取得して実測runtime/行数/schemaを記録する。出力をcompetition提出へ流用しない。途中statusは30分おきの軽い確認に限定。

## draft・提出状態

- W125の実test専用private draft: `notebooks/name-that-llm-682-glm-likelihood-w125-test/`。`V1_REHEARSAL_BUILD_N=0`かつ`V1_REHEARSAL_N=0`、official test path、private/GPU/offline。実験用train出力とは別。Kaggleへは未push、未提出。Kaggle Git commit `20fe7c4`（pushなし）。
- 自前Q14依存の未push候補: `notebooks/name-that-llm-private-alex704-qwen14-own/`、`notebooks/name-that-llm-private-olmo-qwen14-own-addon/`、`notebooks/name-that-llm-private-publicbest-qwen14-own-addon/`。Qwen full-fit artifact待ちで、Kaggleへ未push・未提出。
- `.682`+Mistral NF4のpre-submit reportは11/20 18:17 JSTにユーザーへ提示済み。22:25 JST時点で応答なし。応答までcompetition提出しない。
- GLM候補もcompetition submission前に、実runtime gate・当日のquota/official gate・固定比較と不確実性を報告する。rehearsalだけでは提出可と判定しない。

## 再開後の順序

1. Claude Codeは作業前にこのspec、README「現在の状況」、本ログを読み、Codex/Claude利用枠を確認する。モデルはSonnet、必要な判断節目でFable advisor。Qwen jobとW125をstatus確認して二重起動を避ける。
2. 30分間隔でHost141/W125を軽量監視し、状態変化時だけ記録する。fold0 BA `<.58`でguardが止めた場合はcheckpointと停止確認を取り報告。`.58`以上ならfull-fitを継続。
3. W125がterminalなら出力を回収し、runtime・execution contract・outputを検証する。quotaは前回11/20 19:20 JST時点で21.83/30 GPU時間の記録なので、push前に必ず再取得する。公式情報もpush/提出直前に再確認する。
4. W125のhidden runtime gateが通れば、rehearsal出力を使わず、`w125-test` draftをprivate pushしてpreview/runtimeを確認する。competition submissionは候補・固定比較（現Public best `.682`、閾値`.687`）・残る不確実性の報告後。
5. Mistral NF4提出はユーザー応答待ち。応答前に進めない。

## 利用枠・記録

Codex rate guard（22:25 JST）: 5時間枠88%、週次17%、status `ok`。Kaggle GPU quotaの最新値は11/20 19:20 JSTの21.83/30 GPU時間で、以後未更新。workspaceの本ログはユーザー指定どおり未コミット。Kaggle実装repoでは今回のdraft関連のみをcommitし、pushしない。

## Claude Code引き継ぎ（2026-11-20 22:27 JST〜）

- 22:27 JST: Codexの「引き継ぎ完了」とgoal `paused` を確認して担当を受け取った。Claude rate guard 5h 91%・weekly 78%（reset 11/21 11:00 JST）。担当期間は11/21 11:00 JSTまで。
- ユーザー回答（22:28 JST）: (1) Host142のGPUもKaggleに使ってよい（11/19改訂の「Host142は使わない」を解除）。(2) `.682`+Mistral NF4の提出を許可。
- 22:29 JST: Kaggle GPU quota 11.26h used / 18.74h remaining、11/20 UTCの提出0件を確認後、`kaggle competitions submit name-that-llm --kernel suntree0801/ntl-public-682-matched-rerank-mistral-nf4 --version 1 --file submission.parquet` で提出。ref `58615208`、残り4件。公式確認は同日18:11 JSTのものを使用。結果は採点待ち。
- Qwen3-14B full-fitをHost141 GPU1からHost142 GPU1（RTX PRO 4500 32GB、11/18 fold0実測12.0 s/update vs A4000 約16.4）へ移した（承認spec 11/19改訂「途中での移動」）。
  - 22:24–22:31: Host141/142のdata 5ファイル・`gpu_openpool_qlora.py`・runner（`3e995d24`）・model cache 17ファイルのmd5一致を確認。configは`configs/gpu19-qwen3-14b-base-keep27-openpool-v15-host142-gpu1-fullfit.json`（host141-gpu1版から`pilot.gpu_uuid`・`resource.hostname`・`resource.global_lock`のみ変更、prefix `d2ea37ae`）。
  - 22:33: Host142 GPU1 pilot pass（finite logits/gradients、1 optimizer step 1.59 s、peak reserved 9,698 MiB + reserve 4,096 MiB / 32,623 MiB、MemAvailable 198 GiB）。run-dir `artifacts/gpu19-qwen3-14b-base-keep27-openpool-v15-fullfit-host142-gpu1`。
  - 22:33:41: Host141 PID `162831` にSIGTERM。step 5550（next_batch 99900、loss 1.552796）を保存して22:34:02に終了。旧guard PID `163200` は対象PID消滅で自然終了。
  - checkpoint `step-005550` と `latest.json` をrsyncし、sha256全6ファイル一致（`transfer-SHA256SUMS`）。
  - 22:34:32: tmux `qwen14b-fullfit-142-gpu1`（PID `3620532`）で`--full-fit --long-fit-reported --parallel-full-fit-before-fold0 --resume`。step 5575（loss 1.551132）へ連続して進んだ。使用VRAM 18,672 MiB（resume時に初期modelとcheckpoint modelが両方残る既知の挙動。fold0側だけ修正済み）。空き13,428 MiBでreserve 4,096 MiBは満たす。
  - BA guard: tmux `qwen14b-fold0-summary-sync` がHost141のfold0 `summary.json` を2分ごとに `fold0-mirror/` へ同期し、tmux `qwen14b-fold0-ba-guard-142` が既存`guard_qwen_fold0_ba.sh`で監視（BA `<.58`ならPID `3620532`へSIGTERM）。
- 空きGPU: Host142 GPU0、Host141 GPU1・GPU2。承認済みspecの範囲で追加で回すjobはない。
- 23:14 JST poll: Claude guard 5h 100%（window reset直後）・weekly 75%。Mistral ref `58615208` は`PENDING`、W125 rehearsalは`RUNNING`。Host142 full-fit（PID `3620532`）はstep 5725（loss 1.5434）、5675→5725が603 s / 50 = **12.06 s/update**（Host141 A4000の約16.4から約1.36倍速）。残り17,901 stage1 + 300 stage2で、観測速度61.0 h、15%余裕込み70.1 h（11/23 21:20 JST頃。従来見込み11/25 00:16 JSTから約1日短縮）。VRAM空き13,420 MiBで安定。Host141 fold0（PID `292226`）はstep 9875（loss 1.3799）、ETAは従来どおり11/24 02時頃。full-fitがfold0より先に終わる見込みなので、fold0 BAが`.58`未満ならguardは効かず、完成したfull-fit adapterを使わない判断で対応する。
- 23:15 JST（注: 別セッションの監視ループによる23:14 pollとの重複記録。別ループは停止済みで、以後の担当はこのセッションのみ）: rate guard 5h 90%・weekly 72%。Host142 full-fit PID `3620532` はstep 5725（loss 1.543）、5600→5725の実測は約12.0 s/update（Host141 A4000は約16.4）。残り18,201 update（stage2 300込み）で基準60.7h、15%余裕込み69.8h（完了目安11/23 21:00 JST頃、移動前見込み11/25 00:16から約27h短縮）。GPU1使用18,680 MiB。Host141 fold0 PID `292226` はstep 9875で継続。Mistral ref `58615208` はPENDING、W125 rehearsalはRUNNING。
- 2026-11-21 00:00–00:25 JST: 別セッション経由の追加引き継ぎを処理。(1) [native Qwen3-Embedding-8B spec](../specs/2026-11-20-native-qwen3-embedding-8b-own-spec.md)をapprovedにし、runner実装・3 GPUのpilot・loader互換検査を実施。81 h見積もりをユーザーが承認し、Host141 GPU1+GPU2でStage 1を開始（詳細は[実験ログ](2026-11-20-native-qwen3-embedding-8b-own.md)）。Host141はGPU0がQwen14 fold0、GPU1/2がnative Stage 1で満杯。Host142はGPU0が空き（native Stage 2用に確保）、GPU1がQwen14 full-fit。(2) `.704`自前Q14候補の`deb`メンバーを復元: 添付22 Datasetのうち`deberta_v3_large/meta.json`を持つのは`nishantdahal/ntl-handwriting-blend`だけ（Kaggle CLI files一覧）で、そのlicenseは`CC-BY-SA-4.0`（Dataset metadata）、parentのPATHS inventoryも同Datasetへpin。11/16改訂の範囲として、ビルダーを`scripts/build_alexchilton_704_qwen14_own.py`（Kaggle repo `2169855`）で更新し、prefit除去で一緒に消えていたDEB設定行と`deb` member（w 1.0）を戻した。未push・未提出（自前Q14 artifact待ち）。(3) 23:14/23:15の重複poll記録に注記。
- 07:19 JST: Mistral ref `58615208` COMPLETE、Public `.676`（`.682`比 −.006）で不採用。README summary・現在の状況を更新。
- 2026-11-21 07:26 JST: Mistral NF4 add-on ref `58615208`が`COMPLETE`、Public **`.676`**（`.682`基準より−.006）で不採用（[Mistral log](2026-11-20-publicbest-mistral-nf4-addon.md)）。現Public bestは`.682`のまま。学習3本（Host142 Qwen14 full-fit、Host141 fold0、Host141 native Stage 1）は稼働中。
- 2026-11-21 07:45 JST（ユーザー依頼の確認）: 現Public best `.682`（kernel `suntree0801/name-that-llm-676-matched-prompt-rerank`、ref `58565764`）のnative Q8の出所を確認。Notebook sourceの`CONFIG['native_embedding']['assets']`は`/kaggle/input/ntl-olmo2-native24-final-inference-assets/ntl-native-q8-multidepth-fivefold-0679`で、`lightningv08/ntl-olmo2-native24-final-inference-assets`を添付。`.704`自前候補で「task重みの再利用条件が不明」として外したもの（CHEN Han、元`concyclics/ntl-native-q8-multidepth-fivefold-20261103`、aggregate license `Other`）と**同じ重み**。W125 rehearsalのexecution contractでも`native_embedding_share 0.4`・`native_folds 5`で実際に読まれていた。同じ`.682`は、`.704`候補で外したGSQ（`gsq_share 0.03`）とntl666 prefit cacheも使う。11/19改訂の「`.676`基準の使われる部品はMIT・Apache・CC BY・CC BY-SAと確認済み」はこれらの部品を確認から漏らしており、`.704`候補の扱いと食い違う。`deb`はどちらも`nishantdahal/ntl-handwriting-blend/deberta_v3_large`（CC BY-SA 4.0）で問題なし。ユーザー判断待ち（`.682`を提出の土台に残すか、native/GSQ/prefitを外した版を作るか、基準を揃えて`.704`側でも使うか）。
- 2026-11-21 08:25 JST: ユーザー指示で、Codexへの戻しを11:00から**13:30 JST**に変更（Codexの週間枠が6%で、リセットが13:19のため）。Claude Codeは13:00以降の確認で引き継ぎを書いて止める。並行中: Opus xhighの方針調査（brief `.research/secretary/notes/brainstorm/2026-11-21-kaggle-improvement-research-brief.md`）、strict `.626`+matched-prompt reranker候補の作成（未提出）、自前Q14 loader互換smoke（Host142 GPU0）。W125のhidden runtime見積もりは完了（[estimate](2026-11-21-w125-hidden-runtime-estimate.md)）。

## 引き継ぎ（2026-11-21 09:55 JST、このClaude Codeセッション → Claude CLI、13:30以降はCodex）

このセッションで11/20 22:27〜11/21 09:55に進めた内容の要約。次の担当は、作業前にこの節、spec本体（特に11/21「最終提出の2本立て」）、READMEの「現在の状況」を読む。

### 実行中（tmux、担当が変わっても止めない）

| job | 場所 | tmux / PID | 見込み | 監視 |
|---|---|---|---|---|
| 自前Qwen3-14B full-fit | Host142 GPU1（RTX PRO 4500） | `qwen14b-fullfit-142-gpu1` / PID `3620532` | step 8,400台/23,926、約12 s/update、11/23 21時頃 | `artifacts/gpu19-…-fullfit-host142-gpu1/fullfit.log` |
| 自前Qwen3-14B fold0 | Host141 GPU0 | `qwen14b-fold0-host141-gpu0-r2` / PID `292226` | step 12,000、11/24朝 | `artifacts/gpu19-…-v15/fold0/fold-0/stage1/latest.json`（Host141） |
| fold0 BA guard | Host142 | `qwen14b-fold0-summary-sync`・`qwen14b-fold0-ba-guard-142` | fold0 summaryを2分ごと同期し、BA<.58ならfull-fitをSIGTERM | full-fitがfold0より先に終わる見込み。その場合BA<.58ならadapterを使わない |
| native Qwen3-Embedding-8B Stage 1 | Host141 GPU1+GPU2（DDP） | `native-q8-stage1-141` | step 700/6,642、40〜49 s/update、11/24頃 → fold別Stage 2（各約1.6 h） | `artifacts/gpu20-native-…/stage1.log`（Host141） |
| GLM重みDL（約396 GB） | Host142 disk | `glm-download` | 約36 MB/s、3〜4 h | `artifacts/model-cache/glm53-iq3xxs-segs/download.log` |
| llama.cpp b12247＋ntl patch の自前build | Host142 CPU | `segrun-build` | 数十分 | `third_party/llama.cpp-b12247-ntl/build.log` |

- Host142 GPU0はユーザーの研究用。Kaggleでは使わない。

### 採点待ちの提出（UTC 11/20枠、残り2件で09:00 JSTにリセット済み）

- ref `58639694` **strict** `.626`＋matched-prompt reranker（[log](2026-11-21-strict626-matched-rerank.md)）。採用条件: Public ≥ `.631`。
- ref `58638747` **permissive** `.704`無改変fork（[log](2026-11-21-alex704-permissive-fork.md)）。採点に8〜9 hかかる見込み。
- 結果はそれぞれのログ・READMEに記録する。

### このセッションで決まったこと・作ったもの

- spec改訂「最終提出の2本立て」（strict系＝主、permissive系＝保険。`.682`系はnative Q8・GSQ・prefitを使うのでstrict不可）。現在のstrict best `.626`、permissive best `.682`。
- Mistral NF4 add-on（`.682`基準）はPublic `.676`で不採用、Mistral add-onは繰り返さない。
- 新spec: [native Qwen3-Embedding-8B自前学習](../specs/2026-11-20-native-qwen3-embedding-8b-own-spec.md)（承認済み・Stage 1実行中）、[cut-k OOF評価器](../specs/2026-11-21-cutk-oof-evaluator-spec.md)（実装・検証済み、判定はk=2,3）、[GLM尤度の全行化](../specs/2026-11-21-glm-likelihood-full-coverage-spec.md)（段階(a)準備中、計算はGPU空き待ち）。
- `.704`自前Q14候補: `deb`（handwriting-blend、CC BY-SA）を戻した（builder `scripts/build_alexchilton_704_qwen14_own.py`）。自前Q14 checkpointが`.704` loaderで読めることを確認（[Q14 log](2026-11-18-qwen3-14b-own-adapter.md) 11/21節）。
- W125はhidden約8 hで終わるがGLM・rerankerの効果がほぼ消える見込み → 続行しない（[estimate](2026-11-21-w125-hidden-runtime-estimate.md)）。
- 方針調査: [brief](../../../../secretary/notes/brainstorm/2026-11-21-kaggle-improvement-research-brief.md)・[findings](../../../../secretary/notes/brainstorm/2026-11-21-kaggle-improvement-research-findings.md)。提案1（strict `.704`再構成）が本線、提案2（GLM全行化）・3（cut-k）は着手済み。

### 次にやること（順）

1. 提出2件の結果を回収・記録（strictが`.631`以上ならstrict bestを更新）。
2. GLM: DL・build完了を確認し、`ntl-segrun --help`などCPU側の確認まで。GPU計算は11/23夜以降、Host142 GPU1かHost141が空いてから、specの段階(a)（pilot→本計算→cut-k判定）。
3. 11/23夜: Q14 full-fit完了 → `final-model`をprivate Dataset化（CC BY-SA 4.0）→ strict `.704`候補A（自前Q14＋deb＋GLM、native 0）をprivate preview → runtime確認 → 提出（ユーザーへ報告後）。
4. 11/24〜: native Stage 1完了 → Stage 2（fold別、空きGPUで並行可）→ cut-kで足切り → 候補B（Aに自前native）。native用`base/`のtokenizerはEOS post-processor付きの公式版が必要（[native log](2026-11-20-native-qwen3-embedding-8b-own.md)）。

### ユーザー判断待ち

- 有料APIでのデータ生成（Host基準では約$5kまで可、specの対象外）。
- permissive系を最終候補にする前の、入賞者ライセンス条項（OSI・CC BY 4.0）との関係確認。

### 担当

- 〜13:00頃: Claude CLI（ユーザー指定）。このセッションの監視ループはこの引き継ぎで止める。
- 13:30〜: Codex（週間枠リセット13:19後）。
- 2026-11-21 10:05 JST: ユーザー判断「有料APIでのデータ生成は使わない（お金をかけない）」。spec「最終提出の2本立て」節に追記。判断待ちは「permissive系を最終候補にする前の入賞者ライセンス条項の確認」のみ。
- 2026-11-21 11:21 JST（Claude CLI）: strict `.626`＋reranker ref `58639694`はPublic `.625`で不採用（[log](2026-11-21-strict626-matched-rerank.md)）。permissive `.704` fork ref `58638747`は採点待ち。GLM DLは2本目（135 GB）の24%、`segrun-build`は`EXIT=0`。学習3本・ガード2本は稼働中。

### 13:00追記（2026-11-21 13:02 JST、Claude CLI）

- 提出: strict `.626`＋reranker ref `58639694`はPublic **`.625`**で不採用（strict bestは`.626`のまま）。permissive `.704`無改変fork ref `58638747`は**採点待ち**（11/21 00:44頃の提出から約12 h、`PENDING`）。結果は[permissive log](2026-11-21-alex704-permissive-fork.md)とREADMEに記録すること。
- Mistral NF4 add-on（`.682`基準）ref `58615208`はPublic `.676`で不採用（07:26記録済み）。
- GLM重みDL（tmux `glm-download`）: 3本目（124 GB）の20%、累計270 GB / 約396 GB、約37 MB/s（残り約1 h）。完了後に`ntl-segrun --help`などCPU側の確認をする。
- llama.cpp b12247＋ntl patchの自前build: `third_party/llama.cpp-b12247-ntl/build.log`末尾が`EXIT=0`（296/296）。tmux `segrun-build`は終了済み。
- 学習: Qwen14 full-fit（Host142 GPU1）step 9,525 / 23,926、loss 1.393。fold0（Host141 GPU0）step 12,900。native Q8 Stage 1（Host141 GPU1+2）step 1,000 / 6,642、loss 1.829。fold0 BA guard（2本）稼働中。すべて止めない。
- Claude利用枠: 5h 34%、weekly 98%（11/21 11:00にリセット済み）。
- **13:25 Codexへ引き継ぎ完了**（Claude CLI）: 13:22にCodex週間枠のリセット（13:19、guard `status=ok`）とcodex-workerの入力待ちを確認し、引き継ぎ本文を送信。Codexは引き継ぎ節とspecを読み、提出状況とrate guard（weekly 100%）を確認して応答。13:25に`/goal resume`を送り、画面下が`Pursuing goal`になったことを確認。Claude側の監視ループはここで終了。実行中のtmux jobはすべて継続。
