---
title: "重み共有は本当に効くのか: LoopTitanの反証をトイ実験で確かめる"
emoji: "🧪"
type: "tech"
topics: ["ai", "transformer", "deeplearning", "pytorch", "optimizer"]
published: false
---

day-064では、「鎖をたどる(chain-following)」タスクで、1個のTransformerブロックを**同じ重みで4回ループさせたモデル(looped、36,752パラメータ)**が、**別々の重みを持つ4層モデル(deep、137,168パラメータ)**とほぼ同じ精度(hops=4で100.00% vs 99.95%)に達することを確認した。
パラメータ数1/3.7で同じ精度に届くという、[Looped Transformers](https://huggingface.co/spaces/dlouapre/looped-transformers)(David Louapre氏, Hugging Face, CC BY 4.0)の核心的な主張を、小さな自作タスクでも再現できた形だった。

ところがその直後、[LoopTitan: What Does Parameter Revisit Buy a Mixture-of-Experts?](https://arxiv.org/abs/2611.34821)という論文が、まさにこの種の「重み共有によるループ」に反証する内容でHugging Face Daily Papersに上がってきた。
MoE(エキスパート混合)を対象に、同じパラメータ予算の「重みを共有しない対照モデル」と比較すると、ゲインのほとんどは「ネットワーク形状」「オプティマイザ(Muon)」「追加の計算量」で説明できてしまい、**重み共有自体の寄与はわずか**だと報告している。
筆者はday-064で見た「重み共有が効く」という結果が、実はこれらの交絡要因で説明できてしまうものだったのか、day-064と同じ実装を使って確かめることにした。

## day-064の比較には、実は足りないものがあった

day-064のdeep/looped比較をよく見ると、**depth(計算量)は揃っているが、パラメータ数は揃っていない**。
deepは常にloopedより多くのパラメータを持つ。
つまりday-064で確認できたのは「パラメータを減らしても精度を落とさずに済む」という効率の良さであって、LoopTitanが問いたい「パラメータ予算を揃えたときに、重み共有そのものに意味があるか」という比較にはなっていなかった。

これを確かめるには、**同じ深さ(計算量)・同じパラメータ予算で、重みを共有するかしないかだけを変えたモデル**が必要になる。
looped(d_model=64・4ヘッド・d_ff=128の1ブロックを4回ループ、36,752パラメータ)と同程度のパラメータ数になる、重みを共有しない(4つの独立したブロックを持つ)depth=4のモデルの形状を、総当たりで探して作った。

```
$ python shape_search.py
target (looped, d_model=64/n_heads=4/d_ff=128, 1 shared block): 36752 params
chosen shape-matched control: d_model=37, n_heads=1, d_ff=37, params=36239 (target 36752, diff 513)
```

d_model=37・n_heads=1・d_ff=37(目標との差1.4%)の、幅が狭い4ブロックモデルを**deep_control**と呼ぶ。
day-064の`deep`(d_model=64、137,168パラメータ、以下`deep_wide`)・`looped`(以下`looped_wide`)と合わせて3形状を比較する。

| 形状 | 重み共有 | パラメータ数 |
|---|---|---|
| looped_wide | あり | 36,752 |
| deep_wide | なし | 137,168 |
| deep_control | なし | 36,239(loopedと同程度) |

depth(block適用回数)は3形状とも4で揃っている。
looped_wideとdeep_controlは、計算量とパラメータ数の両方が揃った、**重み共有の有無だけが違う比較**になる。

## 実験1: AdamWで比較すると、重み共有の方が明確に勝った

day-064と同じ設定(AdamW、学習率3e-4、バッチ256、3000ステップ)で、3形状×hops{4, 8}×seed{0, 1, 2}の計18通りを学習した(実測で合計1442.3秒 ≒ 24分)。
hops=4では3形状とも精度が天井(99.9%超)に達してしまい差が見えなかったため、より難しいhops=8の結果を見る。

| 形状 | パラメータ数 | test_acc(seed 0 / 1 / 2) | 平均 |
|---|---|---|---|
| looped_wide | 36,752 | 0.8015 / 0.6804 / 0.8691 | **0.7837** |
| deep_wide | 137,168 | 0.8728 / 0.8313 / 0.9451 | **0.8831** |
| deep_control | 36,239 | 0.6750 / 0.6409 / 0.6135 | **0.6431** |

(looped_wide・deep_wideの数値はday-064のローカル再学習結果と完全に一致しており、再現性は確認できている。)

**パラメータ数・計算量が同じでも、重みを共有するlooped_wideの方が、共有しないdeep_controlより明確に良い結果になった(0.7837 対 0.6431、14.06ポイント差)。この差は3 seedすべてで同じ方向(looped_wide > deep_control)だった。**
これはLoopTitanの「重み共有自体の寄与はわずか」という主張とは逆方向の結果である。
さらに、パラメータ数を3.78倍に増やしたdeep_wideはlooped_wideをさらに上回った(+9.94ポイント)が、その差は「パラメータ予算を揃えた場合の重み共有の効果(+14.06ポイント)」より小さい。
この実験だけを見ると、LoopTitanの結論とは正反対の順序になっている。

## 実験2: オプティマイザをMuon系に替えると、その差はほぼ消えた

LoopTitanはMuonオプティマイザの採用が、looped型モデルの見かけの優位性の多くを説明すると主張している。
これを確かめるため、Muonオプティマイザ([KellerJordan/Muon](https://github.com/KellerJordan/Muon)、MIT License)の核心(モーメンタム+Newton-Schulz直交化)を簡易再実装した`muon_lite.py`(公式実装ではなく、チューニングも学習率0.02のデフォルトのみ)に替えて、looped_wideとdeep_controlをhops=8・depth=4で再学習した(seed 0・1、各3000ステップ)。

| 形状 | パラメータ数 | AdamW(seed0/1平均) | muon_lite(seed0/1) | muon_lite平均 |
|---|---|---|---|---|
| looped_wide | 36,752 | 0.7410 | 0.9990 / 0.9993 | **0.9992** |
| deep_control | 36,239 | 0.6580 | 0.9995 / 0.9990 | **0.9993** |

**オプティマイザをAdamWからmuon_liteに替えるだけで、looped_wideとdeep_controlの差(AdamWでは0.7410対0.6580、8.3ポイント差)はほぼ消え、両方とも0.999台まで上がって事実上区別できなくなった。**
実験1で見た「重み共有の方が優れている」という結果は、少なくともこの2 seed分については、AdamWでは両モデル(特にdeep_controlの方がより大きく)がうまく最適化されていなかったことが主な原因だった可能性が高い。
重みを共有していないdeep_controlも、オプティマイザを変えただけでloopedと同じ精度に届いたことは、LoopTitanの主張と同じ方向の結果である。

## 2つの実験から見えたこと

- **AdamWで比較すると**: 重み共有(looped_wide)は、パラメータ予算を揃えた非共有の対照(deep_control)より明確に優れていた。LoopTitanの主張とは逆の結果だった。
- **muon_lite(簡易Muon)で比較すると**: その差はほぼ消えた。LoopTitanの主張と同じ方向の結果になった。

つまり、AdamWだけで実験1を見ていたら「重み共有そのものが効いている」という結論に達していたところだったが、実験2を加えることで「その効果の少なくとも一部はオプティマイザの違いで説明できる」という、LoopTitanの核心的な主張を裏付ける方向の結果が出た。
day-064で確認した「同じ重みを繰り返すだけで深いモデルに近づける」という結果自体は今回のパラメータ予算一致比較でも崩れていないが、「その効果がどこまで重み共有そのものによるものか」という問いへの答えは、使うオプティマイザによって見え方が変わる、という一段階深い話になった。

## 検証の限界(正直に)

- **元論文はMoEの大規模事前学習が対象で、本検証は密な(dense)Transformerブロック・数万パラメータのトイモデルでの縮小再現である。** スケールも設計も大きく異なり、元論文の数値を再現したわけではない。
- **deep_controlの形状(d_model=37, n_heads=1, d_ff=37)は、パラメータ数を揃えることだけを基準に機械的に選んだもので、LoopTitan自身が使う「深く細かいエキスパート」のような、性能を引き出すために設計された形状ではない。** 実験1で非共有モデルが劣っていたのが「重み共有が無いこと」自体によるものか、「たまたま選んだ形状が学習しにくい形だった」ことによるものかは、完全には切り分けられていない。
- **muon_lite(`muon_lite.py`)はMuonオプティマイザの核心を簡易再実装したものであり、公式実装ではない。** チューニングはデフォルトの学習率0.02のみ。
- **実験2(muon_lite)はseed 0・1の2つのみで、実験1(AdamW)のseed 0・1・2より少ない。** ただし効果の大きさ(両形状とも0.65〜0.80台から0.999台まで上昇)が非常に大きいため、2 seedでも方向性の判断としては十分な差だと考えている。
- hops=4は全形状が天井(99.9%超)に達してしまい、重み共有の効果を判定する材料にならなかった。
- カリキュラム学習は使っていない(day-064と同じ制約)。

## 出典・ライセンス

- [LoopTitan: What Does Parameter Revisit Buy a Mixture-of-Experts?](https://arxiv.org/abs/2611.34821)(arXiv:2611.34821)
- day-064の元ネタ: [Looped Transformers: Thinking twice with the same weights](https://huggingface.co/spaces/dlouapre/looped-transformers)(David Louapre, Hugging Face Space, CC BY 4.0)
- Muonオプティマイザ: [KellerJordan/Muon](https://github.com/KellerJordan/Muon)(MIT License)。`muon_lite.py`はこれを参考にした簡易再実装で、公式コードのコピーではない。
- 本検証のコード: `experiments/day-065/`(`chain_task.py`/`model.py`/`train.py`は`experiments/day-064/`から再利用、他は新規)
