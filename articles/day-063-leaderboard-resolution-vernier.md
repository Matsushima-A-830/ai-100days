---
title: "時系列予測リーダーボードの順位、上位10件はどこまで統計的に差があるのか"
emoji: "📊"
type: "tech"
topics: ["ai", "machinelearning", "statistics", "python", "timeseries"]
published: false
---

ゼロショット時系列予測の公開リーダーボードGIFT-Evalは、97件の評価条件(28データセット×複数の集計)でモデルを細かく採点し、小数点以下まで並んだ順位表を公開している。NeurIPS 2026に採択された論文「What a Forecasting Leaderboard Can Establish」は、この順位表が実際には28データセット相当の「解像度」しか持たず、上位10件の隣接ペアには統計的に有意な差が1組も無いと主張する。筆者はこの論文が公開したツール「Vernier」を実際にインストールして動かし、この主張が自分の環境でも再現するか、そして他のリーダーボードでも同じことが言えるのかを検証した。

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

一方、論文は「上位10件の隣接差は平均0.91ランク」と書いているが、自分の実行結果の`gap to next`9件を単純平均すると1.225になり、0.91とは一致しなかった。ツールが出す「median gap」は0.9072で、むしろこちらが論文の数字に近い。つまり論文の「平均」という表現とツールの出力のどちらが実際に0.91という数字の由来なのかは、この検証だけでは確定できなかった。解像度とHolm補正後の有意差という論文の中核的主張は再現したが、この1点については「完全に再現した」とは言い切らない。

## 他のリーダーボードにも広げてみる

Vernierは5つのボードに対応している。GIFT-Eval以外の4つにも同じコマンドを適用した。

| ボード | per-unitスコア件数 / ソース数 | 解像度 | Holm補正後に有意な隣接ペア(/9) |
|---|---|---|---|
| GIFT-Eval | 97 / 28 | 6.80 | 0 |
| fev-bench | 100 / 39 | 7.51 | 0 |
| Chronos Benchmark II | 27 / 19 | 4.24 | 0 |
| TIME | 98 / 39 | 0.02 | 0 |
| BOOM | 6750 / 2554 | 0.20 | **9** |

GIFT-Eval・fev-bench・Chronos Benchmark II・TIMEの4ボードはいずれも隣接ペアを1組も区別できなかった。ところがBOOM(Datadogの時系列ベンチマーク)だけは、**上位10件の隣接ペア9組すべてがHolm補正後も統計的に有意**だった。違いはper-unitスコアの件数で、BOOMは6750件(2554ソース)と他の4ボードの数十〜100件程度に対して2桁多い。

この結果は「公開リーダーボードの順位は信頼できない」という一般論ではなく、**評価に使った独立な条件(per-unitスコア)の数が少ないボードほど、見た目の順位差が統計的な裏付けを欠きやすい**という、より具体的な論点を示している。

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

## まとめ

- Vernierのインストール・5ボードでのレポート生成・履歴の巻き戻しは、いずれも追加のAPIキーやGPU無しで、エラー無く実行できた。
- GIFT-Evalに関する論文の中核的主張(解像度≈6.8、Holm補正後は上位10件の隣接ペアに有意差が無い)は再現した。隣接差の「平均0.91」という1つの数値だけは自分の手計算(1.225)と一致せず、この点は再現したと言い切らなかった。
- GIFT-Eval・fev-bench・Chronos Benchmark II・TIMEの4ボードはいずれも上位10件の隣接ペアを区別できなかったが、per-unitスコアが6750件あるBOOMだけはすべて区別できた。リーダーボードの順位が信頼できるかどうかは、評価に使った条件の件数に依存する。
- GIFT-Evalの実際の更新履歴上で、自分のスコアが変わっていないのに他エントリの入れ替わりだけで上位10件の順位が変わった事例が29組見つかった。

出典:
- 論文: [What a Forecasting Leaderboard Can Establish: Resolution Reporting for Zero-Shot Time-Series Models](https://neurips.cc/virtual/2026/175015)(NeurIPS 2026)
- ツール: [github.com/therealram18/vernier](https://github.com/therealram18/vernier)(Apache-2.0)
