# 公開Notebook候補の日次監査 — 2026-11-19

- ローカル記録の判定補足 | https://www.kaggle.com/code/alexchilton/name-that-llm-0-701-all-public-what-failed/24 | 11/17監査ではPublic`.683`とactive data assetsのCC BY 4.0 / CC BY-SA 4.0 provenanceを確認し「(a) 試す」とした。一方、保存済みのexact v24 source/metadataは現在のworkspaceに残っておらず、Notebook code自体の明示licenseを確認できない。隣接versionの保存metadataもcode licenseの記載を含まないが、これはv24自身の証明にはならない。 | **(c) 保留** | unlicensed componentを使わない方針に照らし、Notebook codeの明示licenseがexact versionで確認できるまでprivate fork/提出に使わない。既存のデータprovenance確認は保持し、過去の(a)判定をこのfollow-upで保留へ更新する。
- 保存済み候補の追跡 | https://www.kaggle.com/code/lbjyang/ntl-684-ozertuu-mirror | 11/17記録は公開`.683`系統、MIT/Apache/CC BY/CC BY-SAのactive model/data provenance、T4/offlineを示す一方、score/ref/runtimeは版固定されていない。ローカルkernel metadataにはNotebook code licenseがなく、8件のupstream Kernel sourcesを含む。各kernel sourceのcode licenseもこの記録では立証されていない。 | **(c) 保留** | 明示licenseのないコード部品を使わない条件により、Notebook codeとactive upstream Kernel sourcesの利用条件、版固定scoreおよびhidden runtimeが確認されるまではfork/提出しない。

## 方針

Alex v24とlbjyang v4は、既知のdata/model licenseだけではNotebook/kernel codeの再利用条件が揃わないため、提出用系統に採用しない。現在の比較親はPublic`.626`のOLMo add-on（ref `58456880`）を維持し、承認済みQwen3-14B自前adapterを固定weightで追加する候補準備を続ける。
