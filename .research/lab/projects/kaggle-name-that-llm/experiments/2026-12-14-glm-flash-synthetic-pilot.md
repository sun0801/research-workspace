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

## 同日並行作業: Kirill V27 mirror fork

- 承認範囲どおりcell 13とkernel metadataの3 Dataset参照だけをTBN mirror2へ差し替え、JSON diffでcell 13以外のNotebook cellと他metadataが不変であることを確認。
- mirror記述の出所連鎖、ファイル名、個々のGGUFサイズは元Datasetと一致。APIでcontent hashは得られず、byte単位一致までは未確認。現時点で明白な不一致なし。
- ただしNotebookは実推論経路で`nuridudak/ntl-q14-lora-v4`の`heads.safetensors`を読み込む。Dataset licenseは`Other (specified in description)`で説明欄が空。既存のUnknown出所・ライセンス部品を提出に使わない方針に抵触し、今回許可された差分範囲にもQ14経路の除去・置換は含まれない。したがってforkはローカル差分のまま保留し、private push・実行・提出をしていない。範囲変更の確認待ち。
