# Day 068: Grounded Policy Learning (GPL) の反実仮想ペアを実データで確認する

対象: https://github.com/yanghyeonseo/GPL (MIT) / 論文 https://huggingface.co/papers/2612.04357

詳しい経緯・結果は [results.md](results.md) を参照。ここでは手元で再現するためのコマンドだけをまとめる。

## 前提

- Python 3.13 (検証時)
- ネットワーク: Hugging Face (`huggingface.co`) への到達が必要。GitHubからのコード取得も使用。

## 1. コードの取得と確認

```bash
git clone --depth 1 https://github.com/yanghyeonseo/GPL.git GPL-src
cat GPL-src/README.md
cat GPL-src/cuasense/run.py GPL-src/cuasense/score.py   # 評価プロトコルとSSIの計算式
```

## 2. データの取得(いずれもMIT、AgentNet/OpenCUA由来)

```bash
mkdir -p data/CUASense data/GPL-Data
curl -sSL -o data/CUASense/inputs.jsonl \
  "https://huggingface.co/datasets/yanghs1018/CUASense/resolve/main/inputs.jsonl"
curl -sSL -o data/GPL-Data/pairs.jsonl \
  "https://huggingface.co/datasets/yanghs1018/GPL-Data/resolve/main/pairs.jsonl"
curl -sSL -o data/GPL-Data/trajectories.jsonl \
  "https://huggingface.co/datasets/yanghs1018/GPL-Data/resolve/main/trajectories.jsonl"
```

CUASenseの `inputs.jsonl` 内の `image_original` / `image_swapped` が指すPNGは
`https://huggingface.co/datasets/yanghs1018/CUASense/resolve/main/<path>` から個別取得できる
(`samples/paths.txt` に今回使った12枚のパスを記録。`samples/picked.jsonl` にその6ペアのレコードを保存)。

## 3. 反実仮想ペアの具体例を見る

```bash
python3 -c "
import json
rows = [json.loads(l) for l in open('data/GPL-Data/pairs.jsonl')]
from collections import Counter
print(Counter(r['type'] for r in rows))
"
```

## 4. 推論のみの概念実証(学習・RLは行わない)

```bash
python3 -m venv .venv-poc
.venv-poc/bin/pip install torch transformers pillow accelerate num2words
HF_HOME=$(pwd)/.hf-cache .venv-poc/bin/python poc_screen_sensitivity.py
```

`samples/picked.jsonl` の6ペア(screen-level 3件・element-level 3件)それぞれについて、
オープンウェイトの軽量VLM `HuggingFaceTB/SmolVLM-256M-Instruct` (Apache-2.0, CPU推論)に
同じ質問(「次にクリック/入力すべきUI要素は何か」)を original / swapped 両方の画像で投げ、
回答が完全一致するかどうかを `samples/poc_results.jsonl` に記録する。CPU・256MパラメータでのCPU推論のため
1ペアあたり約17秒(生成2回分)。

## 実際には行っていないこと(GPUリソース制約、results.md参照)

- GPLの対象ポリシー(`Qwen/Qwen3.5-9B`, `inclusionAI/UI-Venus-2-9B`)をvLLMでサーブしてのフル
  CUASenseベンチマーク実行(`python -m cuasense.run` / `cuasense.score`)
- GPL-Dataを使ったpreference学習(RL)によるポリシーの再学習
