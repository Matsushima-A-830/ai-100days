# Day 065: LoopTitanの「重み共有の寄与は小さい」を、day-064のchain-followingタスクで確かめる

元ネタ: [LoopTitan: What Does Parameter Revisit Buy a Mixture-of-Experts?](https://arxiv.org/abs/2611.34821)(arXiv:2611.34821)

LoopTitanは、同じ層パラメータを何度も再利用(parameter revisit)してループさせるMoEの性能向上について、
同一パラメータ予算で層を共有しない対照モデル(non-revisit control)と比較すると、ゲインのほとんどは
「ネットワーク形状」「オプティマイザ(Muon採用)」「追加の計算量」で説明でき、**重み共有自体の寄与はわずか**
だと報告する論文。day-064で検証した「Looped Transformers」(同じ重みを繰り返し通すと深いモデルと同じ精度に
達する)という結果への、直後に出た反証的フォローアップとして位置づけて検証した。

本検証はMoEではなく、day-064で実装した密な(dense)1ブロックTransformerの「鎖をたどる
(chain-following)」タスクを再利用し、LoopTitanの核心的な比較手法 ―― **同じ深さ(計算量)・同じ
パラメータ予算のもとで、重みを共有する(looped)かしない(non-revisit control)かだけを変える** ―― を
小規模に再現したもの。

## 再利用したコード・拡張した部分

`chain_task.py` / `model.py` / `train.py` は `experiments/day-064/` のものをそのままコピーして使用。
`train.py` には以下を追加した:

- `d_model` / `n_heads` / `d_ff` を外から指定できるようにし、結果に `shape_name` タグを付与
  (パラメータ予算を揃えた「non-revisit control」を作るため)
- `--optimizer {adamw, muon_lite}` スイッチ(LoopTitanの「オプティマイザ」の交絡を確かめるため)

新規ファイル:

- `shape_search.py`: loopedモデル(d_model=64, n_heads=4, d_ff=128, 1ブロックをdepth=4回ループ、
  36,752パラメータ)と同程度のパラメータ数になる、重み非共有・depth=4の「幅が狭いdeepモデル」の
  形状を総当たりで探索する。
- `muon_lite.py`: Muonオプティマイザ(Keller Jordan氏ら, MIT License, https://github.com/KellerJordan/Muon )
  の核心(モーメンタム+Newton-Schulz直交化)を簡易再実装したもの。公式実装ではなく、チューニングも
  最小限(デフォルトのlr=0.02のみ)。
- `run_shape_control.py`: looped_wide / deep_wide(day-064と同じdeep) / deep_control(上記で探索した
  幅狭モデル)を、hops=4・8 × seed=0・1・2で学習・比較するスイープ。

## 再現手順

```bash
python3 -m venv .venv && .venv/bin/pip install torch numpy
cd experiments/day-065

# 1. パラメータ予算が一致する対照モデルの形状を探す
../../.venv/bin/python shape_search.py
# -> d_model=37, n_heads=1, d_ff=37 (36,239 params, target 36,752の1.4%差) を採用済み(run_shape_control.pyに反映)

# 2. 本体のスイープ(looped_wide / deep_wide / deep_control x hops{4,8} x seed{0,1,2}, 計18config)
../../.venv/bin/python run_shape_control.py
# 実測で合計約1442秒(約24分)。結果は results_shape_control.jsonl に追記される。
# (スイープ終了後の整形表の出力自体はコード上の些細なバグでクラッシュするが、
#  results_shape_control.jsonlへの書き込みは全18件完了している。train.pyで修正済み)

# 3. オプティマイザ(Muon)の交絡を見る追加実験(looped_wide / deep_control, hops=8, seed=0・1)
../../.venv/bin/python train.py --mode looped --depth 4 --hops 8 --steps 3000 --seed 0 \
  --optimizer muon_lite --d_model 64 --n_heads 4 --d_ff 128
../../.venv/bin/python train.py --mode deep   --depth 4 --hops 8 --steps 3000 --seed 0 \
  --optimizer muon_lite --d_model 37 --n_heads 1 --d_ff 37
# (seed=1も同様。ログは muon_ablation.log)
```

## 結果

実際の数値・解釈は [`results.md`](./results.md) を参照。
