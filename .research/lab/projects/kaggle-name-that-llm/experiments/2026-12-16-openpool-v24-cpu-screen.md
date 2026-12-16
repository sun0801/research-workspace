# Open Pool v24 CPU screen

関連spec: [2026-12-16-openpool-v24-cpu-screen-spec.md](../specs/2026-12-16-openpool-v24-cpu-screen-spec.md)

## 結果

- Kaggle公開Dataset `crtproduction/name-that-llm-open-pool` version 24（CC BY-SA 4.0、478,404 rows、18 labels）を対象に、既存 `cpu-openpool-4view-svc-v15` と同じ4-view LinearSVC設定・2,500 rows/class・pool weight 0.35でCPU screenを実施。実装repoは変更せず、runner/config/outputと取得データは `/tmp/ntl-openpool-v24-cpu-screen/` に置いた。
- v24のprimary 5-fold OOFは各fold exit code 0。既存v15と2699件すべてでid・prompt・正解labelが一致した。
- BAはv15 `.433775789`、v24 `.440464827`、差 `+.006689038`。既存 `src/gpu_analyze.py::paired_prompt_bootstrap` を使ったprompt-paired bootstrap（2000 reps、seed 42）の95% CIは `[-.013328486, +.027120748]`。
- **判定: 不採用。** CI下限が0を超えずprimary gate不通過のため、specに従いconfirmation splitは実行しない。Kaggle Notebook作成・提出も行わない。
- 理由・リスク: 点推定は上がったがprompt間の不確実性が大きく、現行4-view分類器へのLB改善根拠にならない。Dataset説明の来歴選別がDiscussionで触れられた未知poolと同一とは確認できないため、その主張への追随ではなくv24自体の限定screenとして記録する。

## 実行条件

- CPU only、4 thread、GPU非表示。resource log 562 samplesでは最大process-tree RSS 5.10 GiB、最低MemAvailable 205.97 GiBで、16 GiB reserveを維持した。
- prompt matchはchar 88 groups、word 93 groupsで確認し、保存済みprimary GroupKFoldの5 foldsを使った。Test dataは読まず、test予測・Kaggle書き込みは行っていない。
- 元データ、OOF、ログは `/tmp` と既存artifactに保持。Gitには大容量データ・生成OOFを含めない。
