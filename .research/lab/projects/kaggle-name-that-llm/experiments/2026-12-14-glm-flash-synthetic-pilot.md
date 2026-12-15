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
- 理由・リスク: speed gate通過のため承認済み600件工程を開始。Q4_K_M量子化と推定promptによる文体差、512 token上限による一部の打ち切りは、段階2で実データ分布と比較する。
