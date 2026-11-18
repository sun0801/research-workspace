# Qwen3-14B own adapter (2026-11-18)

## 方針・ライセンス

- 承認spec: [Qwen3-14B own-adapter spec](../specs/2026-11-18-qwen3-14b-own-adapter-spec.md)。OQ4（`nuridudak/ntl-q14-lora-v4`）のweightsと学習dataは取得・使用しない。設定値を知るための公開meta/configだけ参照。
- Qwen3-14B-Base v1はKaggle ModelのREADMEでApache-2.0を確認。Open Pool v15とcompetition dataはCC BY-SA 4.0。自作コード・自前adapterはspec上CC BY-SA 4.0として扱う。
- 最終提出は、Notebookと全てのDataset/Model/Kernel由来部品について明示ライセンスを確認し、未記載部品を除外または明示ライセンスの代替にした構成だけを使う。候補Notebook `hcluo8888/ntl-0702-pure-repro` v1は自己申告Public 0.702だが、Notebook情報上、多数の追加Dataset・Kernel・Modelを依存元として列挙している。全依存のライセンス監査は未完了のため、現時点ではそのまま提出構成に使わない。
- 2026-11-18 Kaggle公式MCPで候補Notebookに添付された26 Datasetのlicense metadataを確認。明記例はOpen Pool v15（CC BY-SA 4.0）、追加生成data（複数CC BY 4.0）、`ntl-two-stage-lora`/`ntl-handwriting-blend`（CC BY-SA 4.0）、`nlm-l24-adapters`（MIT）、`ntl-two-stage-encoders`（Apache 2.0）。descriptionに「upstream licenses apply」とある`nlm-matched-clean`はMIT欄だけで全行provenanceを許諾済みとは扱わない。
- 添付中の`nuridudak/ntl-q14-lora`（OQ1）とOQ4はいずれもlicense欄Otherだがdescriptionが空。`kirilltym/ntl-spectral-style-heads-paired-4404`と`bbucxi/qwen35-9b-safetensors`はUnknown。`dhruvtibarewal/nlm-offline-wheels`と`nlm-enc-v5`はOtherでdescriptionなし。これらは提出に使わない。GLM segment mirrorはOther欄だがdescriptionでZ.AI GLM-5.3 MIT-style licenseと同梱LICENSEを明記。ATLAS datasetはweights CC BY-SA 4.0・code Apache 2.0を明記。aggregate inference-assets Datasetはdescriptionのcomponent/license tableと実際の使用pathを突合してから採否する。
- `.702` Notebook v1のmetadataには26 Dataset、9 Kernel、9 Modelが添付され、Public 0.702はNotebook内の作者記載で独立したversion固定score証拠ではない。OQ4だけ置換して残り全依存を使う方法は、ライセンス条件を満たす確認が済むまで保留。
- 添付source Kernel 9件はKaggle notebook metadataにlicense fieldがなかったため、コードを再利用しない。Qwen系の添付Model v1はApache 2.0、Llama 3.1-8BはOther（description指定）で個別条件未確認。対象Notebook自身にも明示license fieldがなく、sourceコードをそのままforkして使う根拠がない。このため`.702` Notebookは現状、提出用の出発点としても保留し、明示licenseを持つassetと自作コードだけで構成できるかを別途確認する。

## 実装・loader互換

- 実装: `/mnt/HDD10TB-2/aburatani/kaggle/name-that-llm/src/gpu_qwen3_14b_openpool_qlora.py` と `configs/gpu19-qwen3-14b-base-keep27-openpool-v15.json`。OLMo runnerは変更せず、候補専用runner/configを追加。
- 4-bit NF4/BF16、先頭27層、pool層`[2,4,6,9,13,17,22,27]`、LoRA r16/alpha32、max length 447/EOS append、2段階CE、effective batch 18。triplet/groupの公開説明が確認できず、承認specどおりCE-onlyへフォールバック。
- `.70`系loaderの契約に合わせ、PEFT `adapter/`、`heads.safetensors`（8層normsとplain/centered各18-class linear head）、`meta.json`を出力する。OQ4 weightsなしで合成headのkey/shapeとsafetensors save/loadを確認。
- loader sourceが`no_final_norm=True`を指定することを確認し、configでQwen backboneの最終normをIdentityにする。batch shape、manifest pathの実装不具合もpilotで検出し修正。

## Pilot

- 2026-11-18 Host142 GPU1（RTX PRO 4500 Blackwell, GPU UUID `GPU-8a059266-7ede-0427-ff30-08ba7a9b5224`）。開始時の2 snapshot gate pass、空きVRAM約31.9 GiB、MemAvailable約209 GiB、他compute processなし、lock free。
- 1回目のpilotは有限出力・reserveを通過したが、loaderのno_final_normと不一致だったため無効扱い。fold0 stage1はstep 56でSIGTERM checkpoint stopし、該当pilot/checkpointを`artifacts/.../pre-finalnorm-aborted/`へ保全。再利用しない。
- 修正後pilotはHost142 GPU1で447-token/microbatch1のmodel load、forward、backward、optimizer step成功。logits/loss/gradients finite。optimizer step 1.520 s、peak allocated 8,279 MiB、peak reserved 9,698 MiB、step後free 21,908 MiB、RAM余力206.75 GiB。4,096 MiB reserveを満たしresource gate pass。
- Hash検証: 一致。コマンド `sha256sum -c artifacts/gpu19-qwen3-14b-base-keep27-openpool-v15/pilot-SHA256SUMS`。config先頭8桁`ff402c06`、runner先頭8桁`af2cb475`。
- 修正後pilotの保守的全件fit予測は23,926 optimizer steps、752,662秒（約209.07時間、15% overhead込み）で72時間超。fold0の漏洩除外poolは212,592行、official trainは2,159 train/540 validationで、pilot換算約208.51時間。447 tokensのstep時間を全rowへ適用した推定であり、実測run timeではない。全件fitの前にこの見積もりを報告する。
- Open Pool v15の読込時点で212,623行、official trainとの正規化完全一致0行、creator risk flag除外0行。fold 0はrecovered prompt group 2件を除外。

## 再開位置

- 状態: loader互換を直したpilot完了。fold 0 OOF再実行前。誤設定runは`pre-finalnorm-aborted/`に保全済み。run artifactは実装repoの`artifacts/gpu19-qwen3-14b-base-keep27-openpool-v15/`（Git対象外）。
- 次: Host142 GPU1の2 snapshot、RAM/lock/free disk gateを再確認し、fold0 stage1→stage2を実行。BA `< .58`なら報告して終了。`>= .58`なら全件fit前に72時間予測を報告し、spec gateに従う。
