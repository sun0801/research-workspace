# Qwen3-14B own adapter (2026-11-18)

## 方針・ライセンス

- 承認spec: [Qwen3-14B own-adapter spec](../specs/2026-11-18-qwen3-14b-own-adapter-spec.md)。OQ4（`nuridudak/ntl-q14-lora-v4`）のweightsと学習dataは取得・使用しない。設定値を知るための公開meta/configだけ参照。
- Qwen3-14B-Base v1はKaggle ModelのREADMEでApache-2.0を確認。Open Pool v15とcompetition dataはCC BY-SA 4.0。自作コード・自前adapterはspec上CC BY-SA 4.0として扱う。
- 最終提出は、Notebookと全てのDataset/Model/Kernel由来部品について明示ライセンスを確認し、未記載部品を除外または明示ライセンスの代替にした構成だけを使う。候補Notebook `hcluo8888/ntl-0702-pure-repro` v1は自己申告Public 0.702だが、Notebook情報上、多数の追加Dataset・Kernel・Modelを依存元として列挙している。全依存のライセンス監査は未完了のため、現時点ではそのまま提出構成に使わない。

## 実装・loader互換

- 実装: `/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/src/gpu_qwen3_14b_openpool_qlora.py` と `configs/gpu19-qwen3-14b-base-keep27-openpool-v15.json`。OLMo runnerは変更せず、候補専用runner/configを追加。
- 4-bit NF4/BF16、先頭27層、pool層`[2,4,6,9,13,17,22,27]`、LoRA r16/alpha32、max length 447/EOS append、2段階CE、effective batch 18。triplet/groupの公開説明が確認できず、承認specどおりCE-onlyへフォールバック。
- `.70`系loaderの契約に合わせ、PEFT `adapter/`、`heads.safetensors`（8層normsとplain/centered各18-class linear head）、`meta.json`を出力する。OQ4 weightsなしで合成headのkey/shapeとsafetensors save/loadを確認。
- pilot中にpilot-batch shapeとmanifest pathの実装不具合を検出し、それぞれ修正。失敗runではcheckpoint・pilot結果は生成されず、終了後GPU解放を確認してから再試行。

## Pilot

- 2026-11-18 Host142 GPU1（RTX PRO 4500 Blackwell, GPU UUID `GPU-8a059266-7ede-0427-ff30-08ba7a9b5224`）。開始時の2 snapshot gate pass、空きVRAM約31.9 GiB、MemAvailable約209 GiB、他compute processなし、lock free。
- 447-token/microbatch1でmodel load、forward、backward、optimizer step成功。logits/loss/gradients finite。optimizer step 1.508 s、peak allocated 8,279 MiB、peak reserved 9,708 MiB、step後free 21,898 MiB、RAM余力206.75 GiB。4,096 MiB reserveを満たしresource gate pass。
- Hash検証: 一致。コマンド `sha256sum -c artifacts/gpu19-qwen3-14b-base-keep27-openpool-v15/pilot-SHA256SUMS`。config先頭8桁`bfe09dbf`、runner先頭8桁`92ac2be3`。
- pilot時点の保守的全件fit予測は23,926 optimizer steps、746,807秒（約207.45時間、15% overhead込み）で72時間超。fold0の漏洩除外poolは212,592行、official trainは2,159 train/540 validationで、pilot換算約206.89時間。これは447 tokensのstep時間を全rowへ適用した推定であり、実測run timeではない。全件fitはspecどおり事前報告まで開始しない。
- Open Pool v15の読込時点で212,623行、official trainとの正規化完全一致0行、creator risk flag除外0行。fold 0はrecovered prompt group 2件を除外。

## 再開位置

- 状態: pilot完了。fold 0 OOFは未開始。run artifactは実装repoの`artifacts/gpu19-qwen3-14b-base-keep27-openpool-v15/`（Git対象外）。
- 次: Host142 GPU1の2 snapshot、RAM/lock/free disk gateを再確認し、fold0 stage1→stage2を実行。BA `< .58`なら報告して終了。`>= .58`なら全件fit前に72時間予測を報告し、spec gateに従う。
