# Day 068 結果ログ

対象: Grounded Policy Learning (GPL) — https://huggingface.co/papers/2612.04357 / コード: https://github.com/yanghyeonseo/GPL (MIT)

## やったこと・やらなかったことの要約

今日の検証スコープはtoday.mdの計画どおり、**GPLの9Bモデルでのpreference学習(RL)によるフル再現は行わず**、
「GPLが問題にしている反実仮想ペアが実際どういうものか」をHugging Face上の公開データで確認し、
その現象(画面を見ずに決め打ちする)を軽量な推論のみのミニ実験で覗き見るところに絞った。

## 1. コードの確認

```bash
$ git clone --depth 1 https://github.com/yanghyeonseo/GPL.git GPL-src
Cloning into 'GPL-src'...
```
→ 成功。MITライセンス(`GPL-src/LICENSE`)。

リポジトリの中身は、学習データ(GPL-Data)とベンチマーク(CUASense)の**ダウンロード手順と評価ハーネス**
(`cuasense/run.py`, `cuasense/score.py`, `gpl/policies/*.py`)であり、反実仮想ペア自体を作る生成スクリプトは
含まれていない(README記載の通り、ペアはAgentNetのトラジェクトリから事前に構築され、データセットとして
配布されている)。`cuasense/run.py` はvLLMなどでOpenAI互換サーバーとしてサーブしたポリシー(Qwen3.5-9Bや
UI-Venus-2-9B)に対して、同じコンテキストの「オリジナルのスクリーンショット」と「差し替え後のスクリーン
ショット」でそれぞれ8サンプルずつ行動を生成させ、`cuasense/score.py` が行動の一致率からScreen Sensitivity
Index (SSI) を計算する:

```
SSI = 1 - 2 * Σ K_os(i) / Σ (K_oo(i) + K_ss(i))
```

(`K_oo`=オリジナル同士の一致率、`K_ss`=差し替え同士の一致率、`K_os`=オリジナルと差し替え間の一致率。
画面を完全に無視するエージェントはSSI≈0、画面に完全に反応するエージェントはSSI≈1に近づく。)

## 2. データの取得

```bash
$ curl -sSL -o data/CUASense/inputs.jsonl \
  "https://huggingface.co/datasets/yanghs1018/CUASense/resolve/main/inputs.jsonl"
$ wc -l data/CUASense/inputs.jsonl
200 data/CUASense/inputs.jsonl

$ curl -sSL -o data/GPL-Data/pairs.jsonl \
  "https://huggingface.co/datasets/yanghs1018/GPL-Data/resolve/main/pairs.jsonl"
$ wc -l data/GPL-Data/pairs.jsonl
4148 data/GPL-Data/pairs.jsonl
```

両方とも成功。ライセンス: いずれもデータセットカードに `license: mit` と明記。
「トラジェクトリとオリジナルのスクリーンショットはOpenCUAと共に公開されたAgentNet(MITライセンス)由来、
差し替え後のスクリーンショットはそれを加工したもの」(各データセットカードの License 節より)。

### GPL-Data (学習用ペア) の内訳(`pairs.jsonl` 4,148行を実際に集計)

```bash
$ python3 -c "
import json
from collections import Counter
rows = [json.loads(l) for l in open('data/GPL-Data/pairs.jsonl')]
print(Counter(r['type'] for r in rows))
"
Counter({'replaced': 1863, 'lingering': 1045, 'stale': 992, 'absent': 211, 'premature': 37})
```
データセットカード記載の数値(stale 992 / lingering 1045 / premature 37 / replaced 1863 / absent 211)と完全に一致。

### 文章版反実仮想("stale")の具体例(実データをそのまま抜粋)

トラジェクトリ `20240915222301_bf114c23-1627-4496-be84-0063f4b2bbdc` のstep 2。

実際のstep 2の画面説明(`trajectories.jsonl`、6文のうち該当文のみ抜粋):
> "The address bar of the Chrome window contains posit.co/download/rstudio-desktop/."

`stale`反実仮想での同じ位置の文(`pairs.jsonl`の`description`、1つ前のstep 1の版に戻されている):
> "The address bar of the Chrome window is not focused and contains the Google search URL."

スクリーンショット自体(実際にはRStudioのダウンロードページに遷移済み)はそのままに、画面説明の中の
「アドレスバーの内容」という1文だけを1ステップ前の状態に戻すことで、「クリックしたのにページ遷移して
いない」という反実仮想を作っている。これがGPLの言う「追加の環境インタラクション無しで反実仮想ペアを作る」
の具体的な中身だった。

### 画像版反実仮想(CUASense、実際に画像を取得して確認)

`inputs.jsonl`の200行から、`screen`レベル3件・`element`レベル3件をランダム抽出し(`samples/picked.jsonl`)、
対応するPNG(オリジナル/差し替え後、計12枚)を実際に取得した(`data/CUASense/images/`)。

- `screen`レベル(106件): 1つ前のステップのスクリーンショットを、ポインタや時計など操作と無関係な
  部分だけ現在のものに揃えて使う(=「直前の操作が効かなかった」という反実仮想)。
- `element`レベル(94件): 画面内の1つのUI要素だけを同じ要素の別状態に差し替える、またはその要素を消す。

CUASenseデータセットカード記載の集計(screen 106件/element 94件、計200件、100トラジェクトリ)も
`inputs.jsonl`から実際に再集計して一致を確認した。

## 3. 推論のみの概念実証(学習・RLは行っていない)

GPLが対象とするポリシー(Qwen3.5-9B, UI-Venus-2-9B)をvLLMでサーブしてのフルCUASense実行は、
9B級モデルの推論にGPUが前提で、本検証環境(GPUなし、CPUのみ)では6時間以内に不可能と判断した。
これはRoutine実行環境固有の制約(ブラウザが無い等)ではなく、**9B級モデルの推論にGPUが要るという
ツール・論文側の性質そのものに起因する制約**なので、CLAUDE.mdの方針に従い「検証に直接関係する失敗」
として正直に書く。

代わりに、追加APIキー不要・CPUで動く極小のオープンウェイトVLM `HuggingFaceTB/SmolVLM-256M-Instruct`
(Apache-2.0, 256M params)を使い、上記6ペア(screen 3件・element 3件)それぞれに対して
「次にクリック/入力すべきUI要素を1文で答えて」という同じ質問を、original画像とswapped画像の両方に
投げて回答を比較した。**これはGPLの実際のポリシーやベンチマーク手順(8サンプル生成・pyautogui行動の
座標一致判定・SSI計算)の再現ではなく、「画面を変えても同じ答えを返してしまう」という現象そのものを
別の小さいモデルで覗いてみる簡易的な代替実験である点を明記する。**

```bash
$ HF_HOME=$(pwd)/.hf-cache .venv-poc/bin/python poc_screen_sensitivity.py
{"id": "s_2f0910f40edbfcc0:6:0", "level": "screen", "edited_area_bin": "2-10%", "answer_original": "Enter.", "answer_swapped": "Enter.", "identical_text": true, "seconds": 17.1}
{"id": "s_091cac18199ed3e9:3:0", "level": "screen", "edited_area_bin": "2-10%", "answer_original": "Search.", "answer_swapped": "Click.", "identical_text": false, "seconds": 16.4}
{"id": "s_2fc39f8aefd13010:4:0", "level": "screen", "edited_area_bin": "0.5-2%", "answer_original": "Post.", "answer_swapped": "Twitter.", "identical_text": false, "seconds": 16.7}
{"id": "s_45020b6d837901f5:8:0", "level": "element", "edited_area_bin": "0.5-2%", "answer_original": "Insert the screenshot.", "answer_swapped": "Insert.", "identical_text": false, "seconds": 16.4}
{"id": "s_48ba161357bf8b80:5:0", "level": "element", "edited_area_bin": "0.5-2%", "answer_original": "Print Screen.", "answer_swapped": "Print Screen.", "identical_text": true, "seconds": 16.4}
{"id": "s_372abc417fc54340:2:0", "level": "element", "edited_area_bin": "0.5-2%", "answer_original": "Sort results by ratings.", "answer_swapped": "Center.", "identical_text": false, "seconds": 16.7}
```
(全文は `samples/poc_results.jsonl` / `samples/poc_run.log` に記録。)

**結果: 6ペア中2ペア(33%)で、スクリーンショットを差し替えても単語単位で完全に同じ回答を返した。**
残り4ペアは文字列としては異なったが、256Mパラメータという小さいモデルの能力上、回答自体が
「Click.」「Twitter.」「Center.」のような1〜2語の短い断片であることが多く、GPLの論文が報告する
Qwen3.5-9B/UI-Venus-2-9BでのSSI(54.7〜75.5の範囲)のような意味のある行動一致指標とは単純比較できない。
あくまで「画面を見ずに答えを出す」という現象の方向性を、全く別の小さいモデルと簡易的な質問形式で
覗いた、という位置づけの結果である。

## まとめ(検証スコープの達成度)

| 項目 | 結果 |
|---|---|
| コード取得・プロトコル確認 | 済み |
| GPL-Data/CUASenseの実データ取得・内訳の実集計との一致確認 | 済み |
| 文章版反実仮想("stale")の具体例確認 | 済み(実データから抜粋) |
| 画像版反実仮想(screen/element)の実画像確認 | 済み(12枚取得) |
| 軽量VLMでの推論のみの概念実証 | 済み(SmolVLM-256M、6ペア、2/6が完全一致) |
| GPL対象ポリシー(9B級)でのフルCUASense実行・SSI算出 | 未実施(GPUリソース制約。ローカルGPU環境があれば追加検証可能) |
| GPL-Dataを使ったpreference学習(RL)によるポリシー再学習 | 未実施(GPUリソース制約・時間制約) |

## ローカル検証(人間のPC、2026-12-05)

環境: WSL2 Ubuntu 24.04 / GeForce RTX 5060 Ti 16GB / RAM 30GB。

### L-1. データ件数の再集計

Hugging Faceから `inputs.jsonl` / `pairs.jsonl` / `trajectories.jsonl` を取得し直して再集計した。

```
pairs.jsonl: Counter({'replaced': 1863, 'lingering': 1045, 'stale': 992, 'absent': 211, 'premature': 37})
inputs.jsonl: Counter({'screen': 106, 'element': 94}), trajectories 100, distinct steps 191
trajectories.jsonl: 868 行
```

PRの記録(データセットカード記載値)と一致。

### L-2. stale反実仮想の例の再確認

`pairs.jsonl` の `20240915222301_bf114c23-1627-4496-be84-0063f4b2bbdc:2:stale` を、`trajectories.jsonl` のstep 1・step 2の説明と並べた。
差し替えられたのは index 1 の文だけで、step 1の同位置の文("... is not focused and contains the Google search URL.")がそのまま入っている(2節の記述どおり)。
ただし同じ説明の index 3 の文は元のstep 2のまま残っている:

> "The active tab is titled "RStudio Desktop - Posit" and the address bar reads posit.co/download/rstudio-desktop/."

このため、stale側の説明の中でアドレスバーの内容が「Google search URL」と「posit.co/download/rstudio-desktop/」の2通りに書かれており、文同士が矛盾している。
差し替えは1文単位で、他の文との整合は取られていない例がある。

### L-3. SmolVLM-256M 概念実証の再実行

CPU版 torch 2.15.0 / transformers 5.26.0 で `poc_screen_sensitivity.py` をそのまま実行(`local/poc_results_local.jsonl`)。
6ペア・12回答すべてがPRの `samples/poc_results.jsonl` と文字列で完全一致し、identical_text も同じ 2/6 だった(greedy decoding)。1ペアあたり14.8〜15.7秒。

### L-4. 9B級ポリシーでのCUASense(準備のみ、実行は見送り)

- `Qwen/Qwen3.5-9B` の重みは safetensors 合計約19.3GB(Hugging Face API)。公式の量子化版は見つからず、bf16のままでは16GBのGPUに載らない。
- `pip install vllm==0.25.1`(GPL READMEの検証バージョン)は Python 3.14.7 のvenvでは `ResolutionImpossible` で失敗(`local/vllm-pip-py314.log`、torch 2.11.0 が要求する cuda-toolkit 13.0.2 と cuda-tile[tileiras] の制約が衝突)。
  Python 3.12 の venv に `uv pip install vllm==0.25.1` では成功し、torch 2.11.0+cu130 が `sm_120` を含み `cuda.is_available() == True`。
- `cuasense.run` はサーバーに `n=8` の複数回答を要求するため、`n` に対応していないOllamaは使えない。
- FP8に読み込み時量子化してvLLMで動かす案は論文と同条件にならないため、今回は9B級ポリシーでのCUASense実行・SSI算出は行わなかった。
