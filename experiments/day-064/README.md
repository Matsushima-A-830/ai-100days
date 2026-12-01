# Day 064: Looped Transformers — 鎖をたどるタスクで「深さ」と「サイズ」を切り離す

元ネタ: [Looped Transformers: Thinking twice with the same weights](https://huggingface.co/spaces/dlouapre/looped-transformers)
(David Louapre, Hugging Face, CC BY 4.0)

元記事は「鎖をたどる(chain-following)」タスクで、同じ重みのブロックを何度も通す
looped transformer が、重みを増やして層を増やす deep transformer の代わりになるかを
トイモデルで検証している。元記事自身のトイモデル学習コード(`loopexp.py`)は記事内の
アコーディオンに同梱されていたが、GPU(Hugging Face Jobs の A10G)前提のコードであり、
このリポジトリの検証はそれを実行するのではなく、同じ考え方に基づいて**自分で
タスクとモデルを一から実装**し、CPU 上で学習・比較したもの。

## タスク(自作): ポインタ配列のチェイシング

- ノード数 N=16。各ノード i にランダムな `next[i]` (0〜15) を割り当てたテーブル。
- 入力トークン列 = `next[0..15]` の16個 + クエリノード s の1個(長さ17)。
- ラベル = s から `next` を T 回(hops)たどった先のノード。

`chain_task.py` にデータ生成器、`model.py` にモデル定義(`ChainTransformer`)、
`train.py` に1configの学習、`run_all.py` に config のスイープを実装した。

## モデル

1個の pre-norm Transformer ブロック(d_model=64, 4 heads, d_ff=128)を:

- **deep**: L個、別々の重みとして用意し1回ずつ通す(パラメータ数は L に比例して増える)
- **looped**: 1個だけ用意し、同じ重みを R 回繰り返し通す(パラメータ数は一定)

最終位置(クエリノード)の表現を線形層でノード数ぶんのロジットに変換し、クロスエントロピーで学習。
データは毎ステップその場で乱数生成するため、学習後の新規バッチへの精度がそのまま汎化性能になる。

## 再現手順

```bash
python3 -m venv .venv && .venv/bin/pip install torch numpy
cd experiments/day-064
# 1configだけ試す
../../.venv/bin/python train.py --mode looped --depth 4 --hops 4 --steps 3000
# 全config(mode x depth x hops)のスイープ(詳細はresults.mdを参照)
../../.venv/bin/python run_all.py
```

`chain_task.py` 単体では、データ生成とホップ適用が正しいか手計算で検証できる
(`python chain_task.py` で自己チェック付きのサンプル出力が確認できる)。

## ローカル検証(seedを変えた再学習)

```bash
cd experiments/day-064
PYTHONPATH=. ../../.venv/bin/python local/seed_run.py 1 > local/seeds_1.jsonl
PYTHONPATH=. ../../.venv/bin/python local/seed_run.py 2 > local/seeds_2.jsonl
```

`local/seed_run.py` は `train.py` の `train_one` を depth=4・8 × hops=4・8 × deep/looped の8通り、指定seedで呼ぶ。
実行時は `experiments/day-064` をカレントディレクトリにし、`PYTHONPATH=.` を付ける(`train.py` を import するため)。
結果は [`local/seeds_1_2.jsonl`](./local/seeds_1_2.jsonl) と `results.md` の「ローカル検証」を参照。

## 結果

実際の数値・ログは [`results.md`](./results.md) を参照。
