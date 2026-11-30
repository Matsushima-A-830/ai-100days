# Day 063 検証結果

## 検証対象

- 論文(NeurIPS 2026): "What a Forecasting Leaderboard Can Establish: Resolution Reporting for Zero-Shot Time-Series Models"
  https://neurips.cc/virtual/2026/175015
- 論文の主張: ゼロショット時系列予測の公開リーダーボードGIFT-Eval(28データセットから作った
  97構成でモデルを採点)は、実際には28データセット相当の「解像度」しか持たない。
  上位10件の隣接差は平均0.91ランクだが解像度(5%検定が8割の確率で検出できる最小差)は
  約6.8ランク分あり、補正後は上位10件のどの隣接ペアにも統計的有意差が無い。
- ツール: Vernier (`vernier-leaderboard` 1.0.3, PyPI, Apache-2.0)
  https://github.com/therealram18/vernier

## 実行環境・前提

- 追加の有料APIキー・GPUは不要。`pip install vernier-leaderboard` のみ。
- `--pinned` オプションで、論文に同梱されたGIFT-Eval等のスナップショットを使い、
  ネットワーク無しでレポートを生成できる(実際に今回もこの構成で動いた)。
- 加えて `vernier replay` コマンドはボードの更新履歴をGit clone経由で遡る必要があるが、
  この実行環境ではHugging Face Spacesへの通信が通ったため、ネットワーク込みでも
  問題なく実行できた。

## 1. GIFT-Evalでの論文の主張の再現(`vernier report --board gift-eval --pinned`)

実行結果(`gift-eval-report.txt`より抜粋):

```
GIFT-Eval, the paper's snapshot of 2026-09-07 (commit b61c48aa of https://huggingface.co/spaces/Salesforce/GIFT-Eval)
mean-rank on MASE, ties first: 128 entries listed with all 97 units from 28 sources
place  entry                                  mean  gap to next
    1  STRIDE w/ Synapse                   14.6186       4.2474
    2  EXAONE-Forecast-Agent               18.8660       0.4433
    3  LS-MoE                              19.3093       1.9381
    4  LS-Agent                            21.2474       0.9072
    5  Falcon-Agent                        22.1546       0.0722
    6  CastStar                            22.2268       0.0103
    7  limix_moe                           22.2371       1.4227
    8  TIMEHEDGE                           23.6598       0.6495
    9  RegLab-AH-1                         24.3093       1.3299
   10  RacineCast-1-NC                     25.6392
Resolution, the gap a 5% test detects 8 times in 10 (median over neighbours): 6.8010
Median gap between neighbours: 0.9072, so the resolution is 7.5 times the gap
Separated at 5%, and after Holm:  neighbouring pairs  all pairs           leading tier
  CR2 t-test                      1 of 9, 0           12 of 45, 0         3
  wild cluster bootstrap          1 of 9, 0           13 of 45, 1         3
Leading tier: the leader and the entries not separated from it among the first 40 places
  CR2 t-test: STRIDE w/ Synapse, EXAONE-Forecast-Agent, LS-MoE
  wild cluster bootstrap: the same entries
```

**論文の主張との比較:**

- 論文「上位10件の隣接差は平均0.91ランク」→ 自分の実行では median gap = 0.9072(論文は
  average、ツールの出力はmedian。指標が完全に同一ではないが近い値)。
  論文は「上位10件の平均」と書いており、自分の実行結果の`gap to next`列9件の平均を
  手計算すると (4.2474+0.4433+1.9381+0.9072+0.0722+0.0103+1.4227+0.6495+1.3299)/9 = 1.225。
  これは論文の0.91とは一致しない。ツールの「median gap」0.9072の方が論文の数字に近い。
  つまりここは「平均」と書いたが実質medianの値を指していた可能性があり、完全な再現とは
  言い切れない(数値が近いだけで、同じ統計量かは確認できなかった)。
- 論文「解像度は約6.8ランク分」→ 自分の実行結果 **6.8010**。一致。
- 論文「補正後は上位10件のどの隣接ペアにも統計的有意差が無い」→ 自分の実行結果でも
  **Holm補正後は0 of 9**(CR2 t-test・wild cluster bootstrapの両方)。一致。
- 「リーディングタイア(先頭から統計的に区別できない集団)」は3件
  (STRIDE w/ Synapse, EXAONE-Forecast-Agent, LS-MoE)。

→ 解像度(6.8)とHolm補正後の有意差0件という、論文の中核的主張は再現した。
  平均ギャップの数値だけは自分の手計算と一致しなかったため、この1点は「再現した」と
  言い切らず上記の通り正直に書く。

## 2. 他の4ボードへの適用(`other-boards-report.txt`)

同じ `vernier report --board <board> --pinned` を fev-bench / chronos-bench-ii / time / boom
の4ボードに適用した。

| ボード | per-unitスコア件数 / ソース数 | 解像度 | 隣接差median | Holm後に有意な隣接ペア(/9) |
|---|---|---|---|---|
| GIFT-Eval | 97 / 28 | 6.8010 | 0.9072 | 0 |
| fev-bench | 100 / 39 | 7.5133 | 2.0769 | 0 |
| chronos-bench-ii | 27 / 19 | 4.2441 | 0.2222 | 0 |
| TIME | 98 / 39 | 0.0238 | 0.0021 | 0(CR2)/0(wild, raw1件もHolmで0) |
| BOOM | 6750 / 2554 | 0.1958 | 0.3117 | **9**(CR2・wildとも) |

4ボード(GIFT-Eval・fev-bench・chronos-bench-ii・TIME)はいずれもper-unitスコアが
27〜100件程度しかなく、Holm補正後に隣接ペアで有意差が出たものは0件だった。

一方BOOM(6750件のper-unitスコア、2554ソース)は、Holm補正後も**上位10件の隣接ペア
9組すべてが統計的に有意**だった(resolution 0.1958 < median gap 0.3117)。

→ 論文・Vernierが突いているのは「リーダーボードは原理的に信頼できない」ではなく、
  「per-unitスコアの件数(≒評価に使った独立した条件の数)が解像度を決める」という点。
  BOOMのように数千件のper-unitスコアを持つボードは、実際に細かい順位を区別できる。

## 3. 履歴の巻き戻し(`vernier replay --board gift-eval`, `gift-eval-replay.txt`)

このコマンドはGIFT-Evalのリーダーボードリポジトリ(Hugging Face Spaces)をGit cloneして
過去の更新履歴を遡る必要があり、この実行環境でHugging Faceへの通信が通ったため
実行できた。

```
GIFT-Eval, mean-rank on MASE, ties first: 185 updates examined, 23 reversed 29 pairs of
top-ten entries whose own results did not change
```

GIFT-Evalの185回の更新のうち23回の更新で、計29組の「上位10件のペア」の順位が
入れ替わっていた。しかもこれは**両エントリ自身のスコアが変わっていない**にもかかわらず
起きた入れ替わりで、他のエントリが追加・削除・更新されただけで順位が変動したことを示す。
例えば2026-04-30の1回の更新(コミット f750554a)だけで3組(Toto-2.0-2.5B↔ZooCast-Top1,
Toto-2.0-2.5B↔Migas-1.0, ZooCast-Top1↔Migas-1.0)が同時に入れ替わっている。

## まとめ

- Vernierのインストール・実行はいずれも成功し、失敗・エラーは無かった。
- 論文の中核的主張(GIFT-Evalの解像度≈6.8、Holm補正後は上位10件の隣接ペアに
  有意差が無い)は再現した。ただし「隣接差の平均0.91」という1つの数値だけは
  自分の手計算(1.225)と一致せず、この点のみ再現したと言い切らなかった。
- 4つの小規模ボード(27〜100 per-unitスコア)はいずれも隣接ペアを区別できず、
  per-unitスコアが6750件あるBOOMだけは隣接ペアを区別できた。これは論文の
  問題提起が「リーダーボード一般の欠陥」ではなく「評価に使ったper-unit条件数」に
  依存する現象であることを裏付ける追加の発見。
- `vernier replay` により、GIFT-Evalの実際の更新履歴上で、自分のスコアが変わって
  いないのに他エントリの入れ替わりだけで上位10件の順位が変わった事例が
  29組見つかった。

## ローカル検証(人間のPC、2026-11-30)

### L-1. 手順どおりの再実行

Python 3.14.7のvenvに`pip install vernier-leaderboard`で1.0.3を入れ、READMEのコマンドをそのまま実行した。

- `vernier report --board gift-eval --pinned`: 出力は`gift-eval-report.txt`と完全に一致(実行時間 約1秒)。
- `vernier replay --board gift-eval`: 出力は`gift-eval-replay.txt`と完全に一致(実行時間 約7秒、Hugging Faceへの通信あり)。
- 他4ボードの`--pinned`レポート: 数値はすべて一致した。ただし、コミットされていた`other-boards-report.txt`は各ボードの末尾(リーディングタイアのエントリ名の行と、TIMEの注意書き)が欠けていたため、ローカルの完全な出力で差し替えた。

### L-2. 「隣接差の平均0.91」は誤読だった

PRでは論文の主張を「上位10件の隣接差は平均0.91ランク」と要約し、手計算の単純平均1.225と一致しないと書いていた。
論文のアブストラクト(https://arxiv.org/abs/2611.31619 )の該当文は次のとおりで、「平均」とは書かれていない。

> GIFT-Eval resolves 6.8 rank places, and its displayed neighbours sit 0.91 apart.

Vernierのパッケージ同梱README(`pip show`で入るMETADATA)には、論文の表を再現する節があり、列名は「Median gap」、本文にも「The gap is the median gap between neighbouring top-ten entries.」とある。

```
| GIFT-Eval, mean rank on MASE | `gift-eval` | 6.80 | 0.91 | 1 / 1 / 0 |
```

したがって0.91は隣接差の中央値で、ツールの出力0.9072と一致する。
「この1点は再現したと言い切らない」としていた部分は、要約時の誤読による不一致であり、論文の数字は再現している。

### L-3. BOOMの9/9は「2554系列を独立なソースとみなした場合」の結果

アブストラクトにはBOOMについて次の一文がある。

> With each of its 2,554 series as an independent source, BOOM is the one board that resolves its top ten.

つまりBOOMだけが上位10件を区別できることは論文自身が報告しており、その前提として「各系列を独立なソースとみなす」と明記している。
Vernierの`--sources`オプションでソースのまとめ方を変えて再実行した(`local/boom-sources-report.txt`)。

| BOOMのソースの数え方 | ソース数 | 解像度 | 解像度÷隣接差 | 有意な隣接ペア(5%、CR2 / wild) | Holm補正後(CR2 / wild) |
|---|---|---|---|---|---|
| 系列ごと(既定) | 2554 | 0.1958 | 0.628 | 9 / 9 | 9 / 9 |
| ドメイン×種類 | 36 | 0.4205 | 1.35 | 6 / 6 | 3 / 4 |
| ドメイン | 23 | 0.6354 | 2.04 | 5 / 6 | 1 / 4 |

同じ6750件のスコアでも、ソースを23ドメインにまとめると比率は1を超え、Holm補正後に残る隣接ペアは9組から1〜4組に減った。
PRの「per-unitスコアの件数が解像度を決める」という説明は不正確で、効いているのは「互いに独立とみなせるソースがいくつあるか」であり、その数え方の前提によって結果が変わる。
それでもドメインでまとめた場合に1〜4組が残るので、他の4ボード(0組)より細かく区別できることは変わらない。

### L-4. ボードをまたいだ解像度の比較

表2の「解像度」列は、ボードごとに単位が違う(GIFT-Eval・Chronos Benchmark II・BOOMは順位、fev-benchは勝率のパーセントポイント、TIMEはseasonal_naiveとの誤差比の対数)。
そのためTIMEの0.0238とGIFT-Evalの6.80を直接比べることはできない。
ボードをまたいで比べられるのは「解像度÷隣接差」(GIFT-Eval 7.5、fev-bench 3.62、Chronos Benchmark II 19.1、TIME 11.4、BOOM 0.628)で、シェアカードのチャートはこちらを使っている。

TIMEについてVernierは、幾何平均のルールではCR2検定とwild bootstrapが有意差を出しすぎるので、signed-rankの行を読むよう注意書きを出す。
signed-rankでもHolm補正後の有意な隣接ペアは0組で、結論は変わらない。

### L-5. 論文の書誌

論文はNeurIPS 2026の本会議ではなく、FMTS Workshopの口頭発表(パッケージのバッジ表記)。
arXiv版は https://arxiv.org/abs/2611.31619 、NeurIPSのページ https://neurips.cc/virtual/2026/175015 も表示されることを確認した。
