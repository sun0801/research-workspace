---
date: 2026-11-20
project: lab-study-quantization
type: distribution-log
status: completed
tags: [hands-on, checkpoint, git, distribution]
---

# 基準checkpointをGitHubで同梱配布

2026-11-20、ユーザーの「基準チェックポイントをgitにあげとくことってできないかな？」という依頼を受け、既存の基準重み2個を通常のGitで共有した。

## 配布先と変更

- リポジトリ: [tamaki-lab/2026_11_aburatani_quantization_handson](https://github.com/tamaki-lab/2026_11_aburatani_quantization_handson)（Private）。
- ローカル: `/mnt/HDD10TB-2/aburatani/quantization_handson`。
- commit: [`a0ae20b2533377d77fb1fada2382cf1fd3dc1be4`](https://github.com/tamaki-lab/2026_11_aburatani_quantization_handson/commit/a0ae20b2533377d77fb1fada2382cf1fd3dc1be4)、`配布(quant): 基準チェックポイントを同梱し再学習不要にする`。
- `origin/main`へpush済み。`git ls-remote`でリモートmainが上記commitと一致し、ハンズオン側の作業ツリーがcleanであることを確認。
- 変更は5ファイルのみ: `.gitignore`、`README.md`、`checkpoints/README.md`、下記checkpoint2個。
- `.gitignore`は2個だけを例外として追跡し、他の学習出力 `.pt` は引き続き除外。
- READMEを「同梱checkpoint・eval2000・calib512で、環境作成後に再学習・prepare.pyの実行なしで演習へ進める」手順に変更。元のデータ準備・学習手順は任意の再現手順として残した。NF4経路にはGPUが必要。
- 計算処理、既存の重み、スライド、ノートは変更していない。

## 同梱した重み

| ファイル | サイズ | 保存メタデータ |
|---|---|---|
| `checkpoints/resnet18_cifar10.pt` | 44,807,179 byte（42.73 MiB） | ImageNet `IMAGENET1K_V1` → CIFAR10、96px、5 epoch、batch 128、lr 0.02、seed 0 |
| `checkpoints/deit_tiny_cifar10.pt` | 22,053,051 byte（21.03 MiB） | timm `deit_tiny_patch16_224.fb_in1k` → CIFAR10、112px、5 epoch、batch 128、lr 0.0001、seed 0 |

どちらも `state_dict` と `meta` のみを保存。保存メタデータのtorchは `2.15.0+cu132`。モデル重み・BN統計などは有限値であることを確認した。

SHA-256:

```text
2c176ec44c053375ffc82dbce72f28848518a401890ecd1d042a7117a96495cb  resnet18_cifar10.pt
d6a099bec0e2c7525d304fa6139ed2c707b918ada53f94e6b67f7939a8bb7c21  deit_tiny_cifar10.pt
```

いずれも50 MiB未満。通常Gitのサイズ制限を[GitHub公式ドキュメント](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)で確認し、今回はLFSを使わず同梱した。

## 検証と範囲

- `torch.load(..., map_location="cpu", weights_only=True)`で2個の保存内容を確認。
- ステージ対象を上記5ファイルに限定し、`git diff --cached --check`を通過。
- Gitの共有候補treeを`git archive`で一時フォルダへ展開し、元ファイルとのSHA-256一致を確認。
- 展開したコード・データ・checkpointと既存venvを使い、各モデルを`load_fp32`で読み込み、eval2000の先頭2枚をCPUでforward。両方とも出力形状`[2,10]`、全値有限。
- `prepare.py`やfine-tuneを実行せず、同梱eval2000（2000枚）・calib512（512枚）を読み込めることを確認。
- 新規venvの構築や全2000枚の精度再評価は行っていない。従来の実測値・精度表は更新しない。

参加者は新規cloneで基準重みも取得できる。clone済みの場合は`git pull --ff-only`で更新する。Privateリポジトリの閲覧権限が必要。

ユーザー指定により、本プロジェクトのMTG資料エントリは作成しない。
