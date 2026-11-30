---
title: "時系列予測リーダーボードの順位、上位10件はどこまで統計的に差があるのか"
emoji: "📊"
type: "tech"
topics: ["ai", "machinelearning", "statistics", "python", "timeseries"]
published: false
---

ゼロショット時系列予測の公開リーダーボードGIFT-Evalは、97件の評価条件(28データセット×複数の集計)でモデルを細かく採点し、小数点以下まで並んだ順位表を公開している。NeurIPS 2026のワークショップ(FMTS Workshop)で口頭発表される論文「What a Forecasting Leaderboard Can Establish」は、この順位表が区別できる差(解像度)は約6.8ランクで、隣接する順位の差0.91ランクよりずっと大きく、上位10件の隣接ペアには補正後に統計的に有意な差が1組も無いと主張する。筆者はこの論文が公開したツール「Vernier」を実際にインストールして動かし、この主張が自分の環境でも再現するか、そして他のリーダーボードでも同じことが言えるのかを検証した。

## Vernierとは何か

[Vernier](https://github.com/therealram18/vernier)(`vernier-leaderboard`、Apache-2.0、PyPI公開)は、公開リーダーボードが既に出している生データ(エントリごとのper-unitスコア)から、以下を計算するコマンドラインツールである。

- **解像度**: その検定が5%の有意水準・検出力80%で区別できる最小のランク差
- **補正後の有意差**: 隣接するランクの間で、Holm補正を入れた多重比較検定(CR2 t-test・wild cluster bootstrap)をかけたときに差が残るか
- **リーディングタイア**: 1位から統計的に区別できないエントリの集まり
- **履歴の巻き戻し**: ボードの過去の更新を遡り、あるエントリ自身のスコアが変わっていないのに他エントリの入れ替わりだけで順位が変わった事例を数える

論文には主要5ボード(GIFT-Eval、fev-bench、Chronos Benchmark II、TIME、BOOM)の時点スナップショットが同梱されており、`--pinned`オプションを使えばネットワークアクセス無しでそのスナップショットに対してレポートを生成できる。追加のAPIキーやGPUは不要で、`pip install vernier-leaderboard`だけで導入できた。

## GIFT-Evalで論文の主張を再現する

```bash
pip install vernier-leaderboard
vernier report --board gift-eval --pinned
```

```
GIFT-Eval, the paper's snapshot of 2026-09-07, mean-rank on MASE
place  entry                                  mean  gap to next
    1  STRIDE w/ Synapse                   14.6186       4.2474
    2  EXAONE-Forecast-Agent               18.8660       0.4433
    3  LS-MoE                              19.3093       1.9381
    4  LS-Agent                            21.2474       0.9072
    ...
   10  RacineCast-1-NC                     25.6392
Resolution, the gap a 5% test detects 8 times in 10 (median over neighbours): 6.8010
Separated at 5%, and after Holm:  neighbouring pairs  all pairs   leading tier
  CR2 t-test                      1 of 9, 0           12 of 45, 0   3
  wild cluster bootstrap          1 of 9, 0           13 of 45, 1   3
```

論文の主張とこの実行結果を比較すると、**解像度は6.8010で論文の「約6.8ランク分」と一致**し、**Holm補正後は上位10件の隣接ペア9組のうち有意差が残ったのは0組**という点も論文と一致した。1位から統計的に区別できない「リーディングタイア」もSTRIDE w/ Synapse・EXAONE-Forecast-Agent・LS-MoEの3件で一致した。

論文が隣接する順位の差として挙げる0.91ランクは、ツールが出す隣接差の中央値(`Median gap between neighbours: 0.9072`)と一致する。
Vernierのパッケージに同梱されたREADMEでも、論文の表のこの列は「Median gap」と書かれている。

## 他のリーダーボードにも広げてみる

Vernierは5つのボードに対応している。GIFT-Eval以外の4つにも同じコマンドを適用した。

| ボード | per-unitスコア件数 / ソース数 | 順位の付け方(解像度の単位) | 解像度 | 隣接差(中央値) | 解像度÷隣接差 | Holm補正後に有意な隣接ペア(/9) |
|---|---|---|---|---|---|---|
| GIFT-Eval | 97 / 28 | 平均順位(順位) | 6.80 | 0.91 | 7.5 | 0 |
| fev-bench | 100 / 39 | 勝率(パーセントポイント) | 7.51 | 2.08 | 3.62 | 0 |
| Chronos Benchmark II | 27 / 19 | 平均順位(順位) | 4.24 | 0.22 | 19.1 | 0 |
| TIME | 98 / 39 | 幾何平均(誤差比の対数) | 0.0238 | 0.0021 | 11.4 | 0 |
| BOOM | 6750 / 2554 | 平均順位(順位) | 0.196 | 0.312 | 0.628 | **9** |

解像度の単位はボードごとに違うので、ボードをまたいで比べるときは「解像度÷隣接差」を見る。
この値が1を超えると、隣り合う順位の差は、そのボードのデータで検出できる差より小さいことになる。
TIMEについてはVernier自身が、幾何平均のルールではCR2検定とwild bootstrapが有意差を出しすぎるのでsigned-rank検定の行を読むよう注意書きを出すが、signed-rankでもHolm補正後は0組だった。

GIFT-Eval・fev-bench・Chronos Benchmark II・TIMEの4ボードはいずれも隣接ペアを1組も区別できなかった。
ところがBOOM(Datadogの時系列ベンチマーク)だけは、**上位10件の隣接ペア9組すべてがHolm補正後も統計的に有意**だった。
これは論文のアブストラクトにも「2,554系列それぞれを独立なソースとみなせば、BOOMは上位10件を区別できる唯一のボード」と書かれている結果である。

この「独立なソースとみなせば」という前提が気になったので、Vernierの`--sources`オプションでソースのまとめ方を変えて再実行した。

```bash
vernier report --board boom --pinned --sources domain-type
vernier report --board boom --pinned --sources domain
```

| BOOMのソースの数え方 | ソース数 | 解像度 | 解像度÷隣接差 | Holm補正後に有意な隣接ペア(CR2 / wild) |
|---|---|---|---|---|
| 系列ごと(既定) | 2554 | 0.196 | 0.628 | 9 / 9 |
| ドメイン×種類 | 36 | 0.421 | 1.35 | 3 / 4 |
| ドメイン | 23 | 0.635 | 2.04 | 1 / 4 |

同じ6750件のスコアでも、似た系列をドメインごとにまとめて23ソースとして扱うと、比率は1を超え、Holm補正後に残る隣接ペアは1〜4組に減った。
効いているのはスコアの件数そのものではなく、「互いに独立とみなせるソースがいくつあるか」であり、その数え方の前提によって結論の強さが変わる。
それでもドメインでまとめた場合に1〜4組が残るので、BOOMが他の4ボードより細かく順位を区別できることは変わらない。

この結果は「公開リーダーボードの順位は信頼できない」という一般論ではなく、**独立とみなせる評価ソースの数が少ないボードほど、見た目の順位差が統計的な裏付けを欠きやすい**という、より具体的な論点を示している。

## 履歴を遡ると、自分のスコアが変わらないのに順位が変わる

Vernierにはもう一つ、ボードの更新履歴(Gitのコミット履歴)を遡って、あるエントリの順位が変わった理由が「自分の結果が変わったから」か「他のエントリが出入りしただけ」かを区別するコマンドがある。

```bash
vernier replay --board gift-eval
```

```
GIFT-Eval, mean-rank on MASE: 185 updates examined, 23 reversed 29 pairs of
top-ten entries whose own results did not change
```

GIFT-Evalの185回の更新のうち23回で、計29組の「上位10件のペア」の順位が、**両方のエントリ自身のスコアが1つも変わっていないのに**入れ替わっていた。例えば2026-04-30の1回の更新だけで、Toto-2.0-2.5B・ZooCast-Top1・Migas-1.0の3者間で3組の順位が同時に入れ替わっている。これは「自分が何もしていないのに、他の誰かが提出しただけで自分の順位が動く」という、リーダーボードという仕組みそのものが持つ性質を具体的な数字で示している。

## ローカルPCでの再実行

ローカルPC(Python 3.14.7)のvenvに同じ1.0.3を入れて、上のコマンドをすべて実行し直した。
`vernier report`の5ボード分と`vernier replay --board gift-eval`の出力は、数値も表も一字一句同じだった。
`--pinned`のレポートは1ボード約1秒、`replay`はHugging Faceからの取得を含めて約7秒で終わった。

## まとめ

- Vernierのインストール・5ボードでのレポート生成・履歴の巻き戻しは、いずれも追加のAPIキーやGPU無しで、エラー無く実行できた。
- GIFT-Evalに関する論文の主張(解像度≈6.8、隣接差の中央値0.91、Holm補正後は上位10件の隣接ペアに有意差が無い)は、すべて同じ数字で再現した。
- GIFT-Eval・fev-bench・Chronos Benchmark II・TIMEの4ボードはいずれも上位10件の隣接ペアを区別できなかったが、BOOMだけは2554系列を独立なソースとみなすとすべて区別できた。ドメインごとにまとめると区別できるのは1〜4組に減り、結論の強さは独立なソースの数え方に依存する。
- GIFT-Evalの実際の更新履歴上で、自分のスコアが変わっていないのに他エントリの入れ替わりだけで上位10件の順位が変わった事例が29組見つかった。

出典:
- 論文: [What a Forecasting Leaderboard Can Establish: Resolution Reporting for Zero-Shot Time-Series Models](https://arxiv.org/abs/2611.31619)(arXiv:2611.31619、[NeurIPS 2026 FMTS Workshop](https://neurips.cc/virtual/2026/175015))
- ツール: [github.com/therealram18/vernier](https://github.com/therealram18/vernier)(Apache-2.0)
