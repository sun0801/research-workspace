# GLM-5.3-Flash 自前生成データ pilot

関連spec: [2026-12-14-glm-flash-synthetic-pilot-spec.md](../specs/2026-12-14-glm-flash-synthetic-pilot-spec.md)

## 2026-12-15 JST — 段階0 gate

- **Rules:** 公式Rules 6(a)/(b)を確認。無償で公開されたMIT重みからローカル生成した回答を学習用外部データに使う条件を満たす見込みで、公開・Discussion開示は同条項の必須条件ではなかった。勝者条件2.8の再現性・ソース説明義務は別途残る。出典: Kaggle Name That LLM Rules（2026-12-15確認）。
- **重み:** `vultr/GLM-5.3-Flash-GGUF` の `GLM-5.3-Flash-Q4_K_M` 2 shardを取得。model cardは基底を`zai-org/GLM-5.3-Flash`、license MITと記載。HF cache metadataのsha256一覧を `sha256sum -c /tmp/glm-flash-vultr-q4.sha256` で照合し、両shard「一致」（先頭8桁: `52845702`, `1d32b677`）。一時manifestは検証後に削除。
- **build:** 既存source `third_party/llama.cpp-b12247-ntl` (`c1a4feb`)から別ディレクトリ`build-gen/`をCUDA 13.5、arch 86/120で構成し、`llama` app build成功。既存`build/`と`ntl-segrun`は変更なし。`llama-server`のGLM5対応・reasoning offを確認。
- **資源gate:** Host142で開始直前にGPU0/1が空き、RAMも安全域。最初の6 GPU-layer配置はGPU0 free 3,206 MiBとなり4 GiB reserveを割ったため、生成要求前に自分のserverを停止しGPU解放を確認。2回目は4 GPU layers、split `0.25,0.75`、parallel 1で開始し、GPU0/1 free 8,170/19,938 MiB、MemAvailable約208.9 GiBを確認。`CUDA_DEVICE_ORDER=PCI_BUS_ID`を指定。
- **速度gate:** 固定5 promptで確認を開始したが、最初の回答は約194秒後も生成中で、server logでは415 token、約2.14 token/s。specの目安約140秒/回答を超過。測定clientを中断し、続いて自分のserverだけをSIGINTで終了。回答は回収・保存せず、600件生成には進んでいない。
- **停止後の確認:** 2026-12-15 14:39 JST、`nvidia-smi --query-gpu=index,name,memory.used,memory.free --format=csv`でGPU0 15 MiB / 15,960 MiB free、GPU1 172 MiB / 31,929 MiB free。MemAvailable 219,993,440 kB。自分の`llama serve` / measurement processは残っていない。
- **判断:** 見送り。段階0の速度gate不合格のため段階1（600件）へ進まない。低品質なGPU配置・件数変更案の実施も行わず、次の判断をユーザーに報告する。
- **記録物:** `artifacts/gpu-glm-flash-synth-pilot-v1/stage0-server.log`、`stage0-server-attempt2.log`、`stage0-speed-gate.jsonl`。一時測定ファイルに有効な完了recordはなく、生成文を実験ログやGitへ保存していない。

## 2026-12-15 JST — 速度gateの1回限りの再測定

- **設定:** Host142 `142-X10DAi`、llama.cpp `c1a4feb` の `build-gen/bin/llama serve`。`CUDA_DEVICE_ORDER=PCI_BUS_ID`, `CUDA_VISIBLE_DEVICES=0,1`; GPU UUIDは0=`GPU-135ac6e4-8006-058e-ae74-0bb708d0f143`、1=`GPU-8a059266-7ede-0427-ff30-08ba7a9b5224`。`--gpu-layers all --cpu-moe --split-mode layer --tensor-split 1,2`, context 4096、batch/ubatch 512/128、16 CPU threads、`--reasoning off --reasoning-budget 0 --no-reasoning-preserve`, parallel 1。リクエストはtemperature 0.7、top_p 0.95、max_tokens 350。
- **資源gate:** 起動前 GPU0/1 使用15/172 MiB、空き15,960/31,929 MiB、MemAvailable 209.4 GiB。load後 GPU使用7,013/6,336 MiB、空き8,962/25,764 MiB。測定中の最低観測MemAvailableは約207.3 GiB。GPUごとの予約余裕とRAM 16 GiB reserveを維持。
- **測定:** 固定prompt `p081,p073,p120,p097,p065` の順で5件。所要時間は41.59、77.50、40.22、46.31、45.96秒（平均50.32秒、最大77.50秒）。completion tokensは141、350、139、147、144。`p073`のみ350 token上限でfinish_reason=`length`、他4件は`stop`。全件が約140秒以下。
- **thinking確認:** 1件目`p081`は141 token・41.59秒、応答本文は最終回答のみでthinkingタグや推論出力なし。推論無効化を確認した。
- **判定:** 速度gate通過。承認済み改訂に従い段階1へ進む。測定入力・応答・設定はKaggle側artifact `artifacts/gpu-glm-flash-synth-pilot-v1/retest1/` に保存。

## 2026-12-15 JST — 段階1（600件）開始

- `train-prompts-reconstructed-v1` の150 promptそれぞれに4回答を生成。`inferred_prompt`へ`length_instruction`を追加し、長さ指定が不定のpromptは`words_median`付近を指定する。
- 固定設定: temperature 0.7、top_p 0.95、max_tokens 512、thinking off、seed `2026121501 + 4*prompt_index + replicate`（replicateは0–3）。prompt-groupごとに4件を逐次生成する。
- 後処理は全件共通: 前後空白を除き、`Sure/Certainly/Of course, here is...`型の導入句を先頭で除去し、見出し・箇条書き記号を除き、改行を空白へ置換する。train内のGLM-5.3-Flash 150件はMarkdown見出し・箇条書き・同導入句が各0件、改行を含む行も0件だったための整形。本文の言い換えや内容削除はしない。
- 再開可能なrunner `artifacts/gpu-glm-flash-synth-pilot-v1/retest1/run-stage1.py` は成功した(prompt_id, replicate)をJSONLから読み飛ばし、各完了行を`stage1-20261215/generations.jsonl`へflushする。完了時に`.venv`のpandas/pyarrowで`generations.parquet`を作成する。
- 2026-12-15 16:25 JSTにHost142 tmux `glm-stage1-generation-20261215`で起動。16:27 JST時点で3/600行が保存済み。serverは`glm-speedgate-retest-20261215`で維持中。RAM/GPUと進捗は30分間隔で軽く監視する。
- 2026-12-15 16:48 JST checkpoint: runner・serverとも生存、39/600行を保存。直近の生成は正常完了。GPU使用量は約7,037/6,446 MiB、空き8,938/25,654 MiB、MemAvailable 202.6 GiB。V27 baseline ref`59904027`は16:48時点も`PENDING`のため、新しいKaggle hidden runは保留。
- 2026-12-15 16:58 JST 中間品質確認: JSONL 57/600行を読み取り検査し、JSON不正・重複(prompt_id, replicate)・空回答・完全重複文・拒否文markerはいずれも0。`status=ok` 57件、finish reasonは`stop` 56件・max_tokens 512での`length` 1件。最初の速度gate回答でthinking offを確認済みで、全57行のrunner設定欄もreasoning=`off`。
- 2026-12-15 17:00 JST 長さの早期 sanity check: 生成61件・16 promptの段階。全生成回答の語数中央値106、同promptの実GLM-5.3-Flash回答の中央値117.5。promptごとの生成中央値/実GLM語数比の中央値は1.014、16件中7件が0.80–1.25内、語数の絶対差中央値40語。再構成promptの`words_median`との差は中央値9.2語。少数promptでばらつきがあるため、設定変更はせず段階2で600件全体を比較する。
- 段階2の分類器候補を準備: 既存のtext-only `05-function-view` LogisticRegressionは`predict_proba`対応。OOF BA .3845、GLM-5.3-Flash recall .2133（150行）で、似ているかの判定閾値（半分）は.1067。保存済み`2026-11-06-cpu-cycle/folds.parquet`の同一prompt foldを使い、各foldのtrainだけでfitしてそのfoldの合成行を予測する（prompt漏洩を避ける）。分類器fit・合成回答への予測はStage1終了後に行い、現時点では実行しない。
- 2026-12-15 17:13 JST: 上記Stage2の処理を`artifacts/gpu-glm-flash-synth-pilot-v1/evaluate_stage2.py`に準備。600件完了・一意性・fold対応を検証し、fold別の確率分類、OOF recall比較、GLM予測率、prompt別語数比較を出す。静的な入出力確認のみで、Stage1中のため未実行。低BAのtext-only基準なので、判定結果は現行specの半recall gateに限定して解釈する。
- 2026-12-15 17:26 JST: Stage2 scriptの静的レビューで、生成parquetが`status`列を含まないことを反映し、600行に加えて150 prompt×replicate 0–3の完全性を確認するgateを追加。参照OOFとtrainのID・prompt・真のlabelの整合確認も追加。Stage1未完了のため未実行。
- 2026-12-15 17:27 JST Stage2 fold入力監査: trainは2,699行・150 prompts、5 foldsに各30 prompts（行数540/540/540/540/539）。既存OOFのID・prompt・true label・foldはtrainとすべて一致し、GLM-Flash OOF recallは.213333（150行）。fold割当照合もStage2 scriptへ追加した。
- 2026-12-15 17:24 JST checkpoint: 前回と同じrunner PID `2290825`・tmux `glm-stage1-generation-20261215`、server `glm-speedgate-retest-20261215`が生存。59分経過で88/600行、tailの86–88は成功。30分で+37行。GPU使用7,037/6,446 MiB、空き8,938/25,654 MiB、MemAvailable 212,746,524 kB。rate guard 5h 98%、weekly 94%。直近区間速度から残り約7時間と見積もる（24時間以内の生成gateを満たす見込み）。
- 2026-12-15 17:54 JST checkpoint: runner PID `2290825`が生存し、JSONLは133/600行（前回から30分で+45件、直近区間換算で残り約5.2時間）。末尾は成功した1件。Host142 GPU0/1は使用7,037/6,446 MiB・空き8,938/25,654 MiB、MemAvailable 213,140,652 kB。GPU/RAM安全条件を維持。
- 2026-12-15 18:24 JST checkpoint: runner PID `2290825`が生存し、JSONLは166/600行（前回から30分で+33件、直近区間換算で残り約6.6時間）。末尾は成功した1件。Host142 GPU0/1は使用7,037/6,446 MiB・空き8,938/25,654 MiB、MemAvailable 213,138,100 kB。GPU/RAM安全条件を維持。
- 2026-12-15 18:28 JST 中間品質確認: JSONL 172行を検査し、不正JSON・重複(prompt_id, replicate)・空回答・完全重複文・拒否markerはいずれも0。全172行が`status=ok`、finish reasonは`stop` 163件・512 token上限の`length` 9件。reasoning=`off`、max_tokens=512、temperature=0.7、top_p=0.95の固定設定を確認。
- 2026-12-15 18:30 JST 長さの中間sanity check: JSONL 175件・44 prompts（うち43 promptで4 replicate完了）。生成語数の全体中央値112、同promptの実GLM-5.3-Flashは111.5語。prompt別生成中央値/実GLM語数比は中央値1.097で、0.80–1.25範囲は13/44。prompt別の絶対語数差中央値47.8語、再構成promptの`words_median`との差中央値9.2語。全体中央値は近いがprompt単位のばらつきが残る。specに従い生成設定は変えず、600件後のStage2で最終比較する。
- 理由・リスク: speed gate通過のため承認済み600件工程を開始。Q4_K_M量子化と推定promptによる文体差、512 token上限による一部の打ち切りは、段階2で実データ分布と比較する。
- 2026-12-15 18:35 JST Stage2分類器選択を既存OOFで静的再確認: `2026-11-06 CPU cycle`の保存済み候補中、`predict_proba`対応の`05-function-view` LogisticRegressionが最高OOF BA .384504（`04-shape-view` .372289）。SVC候補はLinearSVCで`predict_proba`非対応、OOF BA .330773。従ってStage2は最良の保存済み確率分類器として`05-function-view`をprompt-group cross-fitで使う。学習・合成データ評価は未実施。
- 2026-12-15 18:53 JST checkpoint: runner PID `2290825`とllama server PID `2281661`が生存。JSONLは206/600件で、18:24から29分間に+40件。Host142 GPU0/1使用量7,037/6,446 MiB・空き8,938/25,654 MiB、MemAvailable 213,058,132 kB。GPU/RAM安全条件を維持。直近区間換算で残り約4.8時間（約23:39 JST完了見込み、速度依存）。
- 2026-12-15 19:23 JST checkpoint: runner PID `2290825`とllama server PID `2281661`が生存。JSONLは247/600件で、18:53から30分間に+41件。Host142 GPU0/1使用量7,037/6,446 MiB・空き8,938/25,654 MiB、MemAvailable 214,637,284 kB。GPU/RAM安全条件を維持。直近区間換算で残り約4.3時間（約23:41 JST完了見込み、速度依存）。hash-check v2も`RUNNING`を維持。
- 2026-12-15 19:53 JST checkpoint: runner PID `2290825`とllama server PID `2281661`が生存。JSONLは290/600件で、19:23から30分間に+43件。tailの最終recordは`status=ok`。Host142 GPU0/1使用量7,037/6,446 MiB・空き8,938/25,654 MiB、MemAvailable 214,643,972 kB。GPU/RAM安全条件を維持。直近区間換算で残り約3.6時間（約23:29 JST完了見込み、速度依存）。hash-check v2は引き続き`RUNNING`。rate guard 5h 78%、weekly 91%。
- 2026-12-15 19:58 JST 中間品質確認: JSONL 294件。JSON不正・重複(prompt_id, replicate)・空回答・完全重複回答・拒否marker・`status!=ok`はいずれも0。reasoning=`off`、max_tokens=512、temperature=0.7、top_p=0.95を維持。
- 2026-12-15 20:23 JST checkpoint: runner PID `2290825`とllama server PID `2281661`が生存。JSONLは336/600件で、19:53から30分間に+46件。tailの2件はいずれも`status=ok`。Host142 GPU0/1使用量7,037/6,446 MiB・空き8,938/25,654 MiB、MemAvailable 214,675,876 kB。GPU/RAM安全条件を維持。直近区間換算で残り約2.9時間（約23:12 JST完了見込み、速度依存）。
- 2026-12-15 20:53 JST checkpoint: runner PID `2290825`とllama server PID `2281661`が生存。JSONLは367/600件で、20:23から30分間に+31件。367件の中間QAでJSON不正・重複(prompt_id, replicate)・空回答・完全重複文・拒否marker・`status!=ok`はいずれも0。reasoning=`off`、max_tokens=512、temperature=0.7、top_p=0.95を維持。Host142 GPU0/1使用量7,037/6,446 MiB・空き8,938/25,654 MiB、MemAvailable 214,898,584 kB。安全条件内。直近区間換算で残り約3.8時間（約00:38 JST完了見込み、速度依存）。
- 2026-12-15 21:23 JST checkpoint: runner PID `2290825`とllama server PID `2281661`が生存。JSONLは426/600件で、20:53から30分間に+59件。426件の中間QAでJSON不正・重複(prompt_id, replicate)・空回答・完全重複文・拒否marker・`status!=ok`はいずれも0。reasoning=`off`、max_tokens=512、temperature=0.7、top_p=0.95を維持。Host142 GPU0/1使用量7,037/6,446 MiB・空き8,938/25,654 MiB、MemAvailable 214,658,564 kB。安全条件内。直近区間換算で残り約1.5時間（約22:51 JST完了見込み、速度依存）。
- 2026-12-15 21:53 JST checkpoint: runner PID `2290825`とllama server PID `2281661`が生存。JSONLは465/600件で、21:23から30分間に+39件。465件の中間QAでJSON不正・重複(prompt_id, replicate)・空回答・完全重複文・拒否marker・`status!=ok`はいずれも0。reasoning=`off`、max_tokens=512、temperature=0.7、top_p=0.95を維持。Host142 GPU0/1使用量7,037/6,446 MiB・空き8,938/25,654 MiB、MemAvailable 214,858,752 kB。安全条件内。直近区間換算で残り約1.7時間（約23:37 JST完了見込み、速度依存）。
- 2026-12-15 22:27 JST checkpoint: runner PID `2290825`とllama server PID `2281661`が生存。JSONLは515/600件で、21:53から約34分間に+50件。Host142 GPU0/1使用量7,037/6,446 MiB・空き8,938/25,654 MiB、MemAvailable 215,079,404 kB。GPU/RAM安全条件を維持。直近区間換算で残り約58分（約23:29 JST完了見込み、速度依存）。
- 2026-12-15 22:53 JST checkpoint: runner PID `2290825`とllama server PID `2281661`が生存。JSONLは546/600件で、22:23から30分間に+34件。546件の中間QAでJSON不正・重複(prompt_id, replicate)・空回答・完全重複文・拒否marker・`status!=ok`はいずれも0。reasoning=`off`、max_tokens=512、temperature=0.7、top_p=0.95を維持。Host142 GPU0/1使用量7,037/6,446 MiB・空き8,938/25,654 MiB、MemAvailable 215,014,700 kB。安全条件内。直近区間換算で残り約45分（約23:38 JST完了見込み、速度依存）。
