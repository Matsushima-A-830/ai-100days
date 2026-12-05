---
title: "Computer Use AgentはスクショAIは本当に画面を見て操作しているのか — GPLの反実仮想ペアを実データで確認した"
emoji: "🖱️"
type: "tech"
topics: ["ai", "llm", "agent", "research", "vlm"]
published: false
---

## 今日のネタ

Hugging Face Daily Papers 2026-12-04時点で9位・32 upvoteだった論文[*Grounded Policy Learning for Computer Use Agents*](https://huggingface.co/papers/2612.04357)を取り上げる。

コードは [github.com/yanghyeonseo/GPL](https://github.com/yanghyeonseo/GPL)(MIT)で公開されている。

パソコンの画面を見ながらマウスやキーボードを操作する「Computer Use Agent(CUA)」は、人間の操作デモを模倣学習させて作られることが多い。

この論文が指摘しているのは、その学習方法だと「今見えている画面」よりも「指示文と過去の操作履歴」の方にエージェントが頼ってしまい、極端な場合は画面の内容が変わっても同じ操作を繰り返してしまう、という癖がついてしまうという問題だ。

筆者はこれを読んで、「本当にそんなことが起きるのか、自分の手元で覗けるところまで覗いてみたい」と思った。

今回は論文本体が対象とするQwen3.5-9B・UI-Venus-2-9Bという9B級モデルでのpreference学習(RL)による再学習そのものは、1日の検証には収まらないと判断し、対象外にした。

代わりに、GPLが「反実仮想ペア」と呼ぶ仕掛け自体を公開データから実際に取得して確認し、その現象の方向性だけを別の小さいモデルで覗いてみるところまでを今日のスコープにした。

## GPLがやろうとしていること

CUAの模倣学習では、1つのエピソードの中で「指示」「これまでの操作履歴」「現在のスクリーンショット」を入力に、次の操作を出力するように学習する。

このときエージェントが近道を覚えると、スクリーンショットをほとんど見ずに、指示と履歴だけから「次はこの操作をすればいいはず」と決め打ちしてしまう。

GPLはこれを矯正するために、**追加の環境インタラクション無しで反実仮想の状態ペアを作る**という方法を取る。

具体的には2種類ある。

- **文章版(text counterfactual)**: 画面の状態を表す説明文(複数の短い文のリスト)のうち1文だけを、別のステップで記録された文に置き換える。スクリーンショット自体は変えない。
- **画像版(image counterfactual)**: スクリーンショットの中の1つのUI要素だけを、同じ要素の別状態の画像に置き換える(またはその要素を消す)。

そのうえで、本物の状態での操作の方を好むように学習させる(preference-based RL)。

さらに、エージェントがどれだけ画面の変化に反応するかを測る新しいベンチマーク**CUASense**も提案している。

論文ではOSWorld-VerifiedでQwen3.5-9Bが37.6%→48.0%、UI-Venus-2-9Bが63.6%→68.3%に向上し、CUASenseの画面感度指標(Screen Sensitivity Index, SSI)もそれぞれ54.7→63.0、72.1→75.5に改善したと報告されている。

## 1. コードを読んで分かったこと

[GPLのリポジトリ](https://github.com/yanghyeonseo/GPL)をクローンして中身を確認した。

```bash
$ git clone --depth 1 https://github.com/yanghyeonseo/GPL.git GPL-src
```

中に入っているのは、学習データ(GPL-Data)とベンチマーク(CUASense)をHugging Faceからダウンロードする手順と、ベンチマークの実行・採点ハーネスだった。

反実仮想ペアそのものを作る生成スクリプトは入っておらず、ペアは事前にAgentNetのトラジェクトリから構築されてデータセットとして配布されている。

採点スクリプト`cuasense/score.py`を読むと、Screen Sensitivity Index (SSI) の定義は次の式だと分かった。

```
SSI = 1 - 2 * Σ K_os(i) / Σ (K_oo(i) + K_ss(i))
```

`K_oo`はオリジナルのスクリーンショットに対して8回サンプリングした操作同士の一致率、`K_ss`は差し替え後のスクリーンショットに対する一致率、`K_os`はオリジナルと差し替え後の操作同士の一致率だ。

画面を完全に無視するエージェントは`K_oo`≈`K_ss`≈`K_os`になりSSIは0に近づき、画面にきちんと反応するエージェントは`K_os`が低くなりSSIは1に近づく。

「操作がどれだけ一致するか」という地味な指標から画面感度を測るという設計は、素直で良いやり方だと感じた。

## 2. 反実仮想ペアを実際に取得して見てみる

GPL-DataとCUASenseはどちらもHugging Face上で公開されており、ライセンスはどちらもMIT(データセットカードに明記。元データのAgentNetはOpenCUAと共にMITで公開されている)。

```bash
$ curl -sSL -o data/GPL-Data/pairs.jsonl \
  "https://huggingface.co/datasets/yanghs1018/GPL-Data/resolve/main/pairs.jsonl"
$ wc -l data/GPL-Data/pairs.jsonl
4148 data/GPL-Data/pairs.jsonl
```

実際に`pairs.jsonl`の4,148行を種類別に集計すると、データセットカードの記載(stale 992件・lingering 1,045件・premature 37件・replaced 1,863件・absent 211件)と完全に一致した。

`stale`は「このステップで更新された文を1ステップ前の版に戻す」、`lingering`は「このステップで消えた文を戻す」、`premature`は「次のステップの文を先取りして混ぜる」という文章版反実仮想で、`replaced`と`absent`はそれぞれ画面内の1要素を別状態に差し替える・消すという画像版反実仮想だ。

具体例として、あるトラジェクトリのstep 2を見てみる。

実際のstep 2の画面説明には、こう書かれている。

> "The address bar of the Chrome window contains posit.co/download/rstudio-desktop/."

これに対応する`stale`反実仮想では、同じ位置の文だけが1ステップ前の版に差し替わっている。

> "The address bar of the Chrome window is not focused and contains the Google search URL."

ただし、同じ`stale`の説明文の別の文は元のまま残っていた。

> "The active tab is titled "RStudio Desktop - Posit" and the address bar reads posit.co/download/rstudio-desktop/."

つまり1つの説明の中で、アドレスバーの内容が「Googleの検索URL」と「posit.co/download/rstudio-desktop/」の2通りに書かれている。差し替えは1文単位で行われており、他の文との整合までは取られていない例もあった。

スクリーンショット自体は(実際にはRStudioのダウンロードページに遷移済みの)本物のまま変えず、画面説明という「テキストの方」だけを「まだ遷移していないとき」の状態に戻すことで、「クリックしたのに画面が変わらなかった」という反実仮想を作っている。

これが「追加の環境インタラクション無しで反実仮想ペアを作る」の具体的な中身だと分かった。

環境を再度動かして新しいスクリーンショットを取る必要がなく、既存のログの中の文を入れ替えるだけで反実仮想が作れるというのは、思っていたよりずっと軽量な仕掛けだった。

画像版についても、CUASenseベンチマークの`inputs.jsonl`(200行)から実際にPNGを6ペア(画面全体を差し替えるscreenレベル3件、UI要素だけを差し替えるelementレベル3件)取得して見てみた。

screenレベルは「1つ前のステップのスクリーンショットを、マウスポインタや時計など操作と無関係な部分だけ現在のものに揃えて使う」もので、要するに「直前の操作が効かなかった」ことにするパターンだ。

elementレベルは「画面内の1つのUI要素だけを同じ要素の別状態に差し替える、またはその要素を消す」もので、ピクセルの変化量は全体の0.5〜2%程度と小さいが、クリックすべきボタンの見た目が変わっているなど、操作判断に直結する部分が変わっている。

## 3. 「画面を見ずに決め打ちする」現象を、小さいモデルで覗いてみる

論文が対象とするQwen3.5-9BやUI-Venus-2-9Bは、vLLMでOpenAI互換サーバーとしてサーブし、1つの入力に対して8通りの回答をまとめて返させる前提になっている。

Qwen3.5-9Bの重みは約19GBあり、元の精度のままでは手元のGPU(GeForce RTX 5060 Ti、16GB)には載らない。

vLLM 0.25.1は、Python 3.14の環境ではpipが依存関係を解決できずにインストールに失敗し、Python 3.12の環境にuvで入れると入った。

読み込み時にFP8へ圧縮すれば動かせる見込みはあるが、論文と同じ条件にはならないため、今回は9B級モデルでのCUASense実行は見送った。

代わりに、追加のAPIキーが不要でCPUでも動く極小のオープンウェイトVLM[`HuggingFaceTB/SmolVLM-256M-Instruct`](https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct)(Apache-2.0、256Mパラメータ)を使い、先ほどの6ペアそれぞれに「次にクリック/入力すべきUI要素を1文で答えて」という同じ質問を、original画像とswapped画像の両方に投げて回答を比較した。

これはGPLの実際のポリシーやベンチマーク手順(8サンプル生成・pyautogui行動の座標一致判定・SSI計算)の再現ではなく、「画面を変えても同じ答えを返してしまう」という現象そのものを、全く別の小さいモデルで覗いてみる簡易的な代替実験であることをあらかじめ明記しておく。

```bash
$ HF_HOME=$(pwd)/.hf-cache .venv-poc/bin/python poc_screen_sensitivity.py
{"id": "s_2f0910f40edbfcc0:6:0", "level": "screen", "answer_original": "Enter.", "answer_swapped": "Enter.", "identical_text": true}
{"id": "s_091cac18199ed3e9:3:0", "level": "screen", "answer_original": "Search.", "answer_swapped": "Click.", "identical_text": false}
{"id": "s_2fc39f8aefd13010:4:0", "level": "screen", "answer_original": "Post.", "answer_swapped": "Twitter.", "identical_text": false}
{"id": "s_45020b6d837901f5:8:0", "level": "element", "answer_original": "Insert the screenshot.", "answer_swapped": "Insert.", "identical_text": false}
{"id": "s_48ba161357bf8b80:5:0", "level": "element", "answer_original": "Print Screen.", "answer_swapped": "Print Screen.", "identical_text": true}
{"id": "s_372abc417fc54340:2:0", "level": "element", "answer_original": "Sort results by ratings.", "answer_swapped": "Center.", "identical_text": false}
```

結果は、6ペア中2ペア(33%)で、スクリーンショットを差し替えても単語単位で完全に同じ回答が返ってきた。

残り4ペアは文字列としては異なっていたが、256Mパラメータという小さいモデルの能力上、回答自体が「Click.」「Twitter.」「Center.」のような1〜2語の短い断片であることが多く、論文が報告するQwen3.5-9B/UI-Venus-2-9BでのSSI(54.7〜75.5の範囲)のような意味のある行動一致指標とは単純比較できない。

あくまで「画面を見ずに答えを出す」という現象の方向性を、全く別の小さいモデルと簡易的な質問形式で覗いた、という位置づけの結果として受け取ってほしい。

## 感想

今日いちばん面白かったのは、反実仮想ペアの作り方そのものだった。

筆者は「画面の変化に敏感にする」というと、わざわざ環境をもう一度動かして別の画面を録り直すような重たい手順を想像していたが、GPLがやっているのは既存のログの中の「1文」や「1要素」を差し替えるだけの、驚くほど軽いデータ加工だった。

軽量なVLMで覗いた簡易実験でも、6ペア中2ペアで画面を無視したような同一回答が返ってきたのは、論文が指摘する現象の方向性と整合していたように見える。

9B級モデルでのフルベンチマークとRL再学習は今回は見送ったため、論文の対象モデルで同じ傾向が出るかはまだ確かめていない。

## 出典・ライセンス

- 論文: [Grounded Policy Learning for Computer Use Agents](https://huggingface.co/papers/2612.04357)
- コード: [github.com/yanghyeonseo/GPL](https://github.com/yanghyeonseo/GPL)(MIT License)
- データ: [GPL-Data](https://huggingface.co/datasets/yanghs1018/GPL-Data)、[CUASense](https://huggingface.co/datasets/yanghs1018/CUASense)(いずれもMIT。元データのAgentNetは[OpenCUA](https://github.com/xlang-ai/OpenCUA)と共にMITで公開)
- 概念実証に使用したモデル: [HuggingFaceTB/SmolVLM-256M-Instruct](https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct)(Apache-2.0)
