# Day 065 結果: LoopTitanの「重み共有の寄与は小さい」は、chain-followingのトイ設定で再現するか

検証対象: [LoopTitan: What Does Parameter Revisit Buy a Mixture-of-Experts?](https://arxiv.org/abs/2611.34821)(arXiv:2611.34821、
Hugging Face Daily Papers 2026-12-01時点2位・89 upvote)

day-064では、「鎖をたどる(chain-following)」タスクで、1個のTransformerブロックを**同じ重みで4回ループ
させたモデル(looped、36,752パラメータ)**が、**別々の重みを持つ4層モデル(deep、137,168パラメータ)**と
ほぼ同じ精度(hops=4で100.00% vs 99.95%)に達することを確認した。
LoopTitanはこの種の「重み共有によるループ」の効果について、MoEを対象に、同一パラメータ予算の
「重みを共有しない対照モデル(non-revisit control)」と比較すると、ゲインのほとんどは
「ネットワーク形状」「オプティマイザ(Muon)」「追加の計算量」で説明でき、**重み共有自体の寄与は
わずか**だと報告している。
day-064のdeep/looped比較は、depth(計算量)は揃っているがパラメータ数は揃っていない(deepの方が
常に多い)比較だったため、LoopTitanが本当に問いたい「パラメータ予算を揃えた場合」の比較になっていなかった。
本検証ではこの欠けていた比較 ―― **同じ深さ(計算量)・同じパラメータ予算で、重みを共有するかしないか
だけを変える** ―― をday-064のタスク・モデル実装を再利用して追加した。

## 作った「パラメータ予算が一致する非共有対照モデル」

looped(d_model=64, n_heads=4, d_ff=128の1ブロックを4回ループ、36,752パラメータ)と同程度の
パラメータ数になる、**重みを共有しない(4つの独立したブロックを持つ)depth=4のモデル**の形状を
`shape_search.py`で探索した。

```
$ python shape_search.py
target (looped, d_model=64/n_heads=4/d_ff=128, 1 shared block): 36752 params

closest candidates (diff, d_model, n_heads, d_ff, params):
(513, 37, 1, 37, 36239)
(677, 35, 1, 52, 37429)
...

chosen shape-matched control: d_model=37, n_heads=1, d_ff=37, params=36239 (target 36752, diff 513)
```

`d_model=37, n_heads=1, d_ff=37`(目標との差1.4%)を採用した。
これを**deep_control**と呼ぶ。day-064と同じ`deep_wide`(d_model=64、137,168パラメータ)・`looped_wide`
(d_model=64、36,752パラメータ、=day-064のlooped)と合わせて3形状を比較する。

| 形状 | 重み共有 | パラメータ数 | 備考 |
|---|---|---|---|
| `looped_wide` | あり | 36,752 | day-064のlooped。1ブロック(d_model=64)を4回ループ |
| `deep_wide` | なし | 137,168 | day-064のdeep。4ブロック(d_model=64)、別々の重み |
| `deep_control` | なし | 36,239 | 4ブロック(d_model=37、幅が狭い)、別々の重み。loopedと同程度のパラメータ数 |

depth(block適用回数)はすべて4で揃っている。つまりlooped_wideとdeep_controlは
**計算量(depth)とパラメータ数の両方が揃った**、重み共有の有無だけが違う比較になっている。

## 実験1: AdamW、hops=4・8 × 3 seed(day-064と同条件)

`run_shape_control.py`を実行(3形状 × hops{4,8} × seed{0,1,2} = 18config、AdamW、学習率3e-4、
バッチ256、3000ステップ、実測で合計1442.3秒 ≒ 24分)。生ログは
[`results_shape_control.jsonl`](./results_shape_control.jsonl)。

### hops=4(day-064と同じ、ほぼ天井に達する設定)

| 形状 | パラメータ数 | test_acc (seed 0/1/2) | 平均 |
|---|---|---|---|
| looped_wide | 36,752 | 1.0000 / 0.9995 / 1.0000 | 0.9998 |
| deep_wide | 137,168 | 0.9995 / 1.0000 / 0.9998 | 0.9998 |
| deep_control | 36,239 | 0.9990 / 0.9993 / 0.9995 | 0.9993 |

looped_wide/deep_wideの数値はday-064のローカル再学習結果と完全に一致した(再現性の確認)。
hops=4では3形状とも精度がほぼ天井(99.9%超)に達してしまい、重み共有の有無・パラメータ数の差は
ほとんど見えない。

### hops=8(より難しい設定。ここで差が見える)

| 形状 | パラメータ数 | test_acc (seed 0/1/2) | 平均 |
|---|---|---|---|
| looped_wide | 36,752 | 0.8015 / 0.6804 / 0.8691 | **0.7837** |
| deep_wide | 137,168 | 0.8728 / 0.8313 / 0.9451 | **0.8831** |
| deep_control | 36,239 | 0.6750 / 0.6409 / 0.6135 | **0.6431** |

looped_wide/deep_wideの数値もday-064のローカル再学習結果と完全に一致した。

**AdamWでは、パラメータ数・計算量(depth)が同じでも、重みを共有するloopedの方が、共有しない
deep_controlより明確に良い(0.7837 対 0.6431、14.06ポイント差)。この差は3 seedすべてで同じ方向
(looped > deep_control)だった(seed別の差: +0.1265 / +0.0395 / +0.2556)。**
これはLoopTitanの「重み共有自体の寄与はわずか」という主張とは逆方向の結果であり、この密な
Transformerのトイタスクでは、同じ形に細く絞った非共有モデルに対して、重み共有そのものが
確かに精度を上げていることになる。

一方、deep_wide(パラメータ数3.78倍・非共有)はlooped_wideをさらに上回った(0.8831 対 0.7837、
9.94ポイント差)。つまりこの実験だけで見ると、「パラメータ予算を揃えた場合の重み共有の効果
(+14.06pt)」の方が「パラメータ予算を3.78倍に増やす効果(+9.94pt)」より大きい、という
LoopTitanの結論とは正反対の順序になっている。

## 実験2: オプティマイザ(Muon)を変えると、この「重み共有の効果」はどうなるか

LoopTitanはMuonオプティマイザの採用が looped の見かけの優位性の多くを説明すると主張している。
これを確かめるため、Muonの核心(モーメンタム+Newton-Schulz直交化)を簡易再実装した
`muon_lite.py`(公式実装ではなく、チューニングもlr=0.02のデフォルトのみ)に替えて、
looped_wideとdeep_controlをhops=8・depth=4で再学習した(seed 0・1、各3000ステップ)。
ログは[`muon_ablation.log`](./muon_ablation.log)。

| 形状 | パラメータ数 | AdamW test_acc (seed0/1 平均) | muon_lite test_acc (seed0/1) | muon_lite 平均 |
|---|---|---|---|---|
| looped_wide | 36,752 | (0.8015+0.6804)/2 = 0.7410 | 0.9990 / 0.9993 | **0.9992** |
| deep_control | 36,239 | (0.6750+0.6409)/2 = 0.6580 | 0.9995 / 0.9990 | **0.9993** |

**オプティマイザをAdamWからmuon_liteに替えるだけで、looped_wideとdeep_controlの差
(AdamWでは0.7410 対 0.6580、8.3ポイント)はほぼ消え、両方とも0.999台まで上がって
事実上区別できなくなった。**
実験1で見た「重み共有の方が優れている」という結果は、少なくともこの2 seed分については、
AdamWでは両モデルとも最適化がうまくいっていなかった(特にdeep_controlの方がより)ことが
主な原因だった可能性が高い。
Muonに替えた途端、重みを共有していないdeep_controlもloopedと同じ精度に届いたことは、
LoopTitanの主張(「オプティマイザの違いが、重み共有の見かけの効果の多くを説明する」)と
同じ方向の結果である。

## まとめ: 2つの実験で逆の結論が出た

- **実験1(AdamW)**: パラメータ予算・計算量を揃えると、重み共有(looped)は非共有の対照
  (deep_control)より明確に優れていた(+14.06pt)。LoopTitanの主張とは逆。
- **実験2(muon_lite)**: オプティマイザをMuon系に替えると、その差はほぼ消えた。
  LoopTitanの主張と同じ方向。

つまり本検証は、「day-064で見た重み共有の効果は、実はオプティマイザの違いで説明できてしまう
部分が大きい」というLoopTitanの核心的な主張を、小さなトイ設定でも支持する結果になった。
AdamWだけを見ていたら「重み共有そのものが効いている」という誤った結論に達していたところだった。

## 検証の限界(正直に)

- **元論文はMoE(エキスパート混合)の大規模事前学習が対象で、本検証は密な(dense)Transformer
  ブロック・数万パラメータのトイモデルでの縮小再現である。** スケールも設計も大きく異なり、
  元論文の数値を再現したわけではない。
- **deep_controlの形状(d_model=37, n_heads=1, d_ff=37)は、パラメータ数を揃えることだけを
  基準に`shape_search.py`で機械的に選んだもので、LoopTitan自身が使う「深く細かいエキスパート」
  のような、性能を引き出すために設計された形状ではない。** 実験1で非共有モデルが劣っていたのは、
  「重み共有が無いこと」自体ではなく「たまたま選んだ形状(d_ff=d_model比率1.0など)が学習しにくい
  形だった」可能性も排除できない。この点は実験2で部分的に裏付けられている(形状を変えずオプティマイザ
  だけ変えても性能が大きく変わったため、形状そのものが絶望的に悪いわけではなさそうである)。
- **muon_lite(`muon_lite.py`)はMuonオプティマイザ(Keller Jordan氏ら、MIT License)の核心を
  簡易再実装したものであり、公式実装ではない。** チューニングはデフォルトのlr=0.02のみで、
  他のハイパーパラメータ探索は行っていない。
- **実験2(muon_lite)はseed 0・1の2つのみで、実験1(AdamW)のseed 0・1・2より少ない。**
  ただし効果の大きさ(両形状とも0.65〜0.80台から0.999台まで上昇)が非常に大きいため、
  2 seedでも方向性の判断としては十分な差だと考えている。
- 実験1のhops=4は全形状が天井(99.9%超)に達してしまい、重み共有の効果を判定する材料にならなかった。
- カリキュラム学習は使っていない(day-064と同じ制約)。

## 出典・ライセンス

- [LoopTitan: What Does Parameter Revisit Buy a Mixture-of-Experts?](https://arxiv.org/abs/2611.34821)(arXiv:2611.34821)
- day-064で検証した元ネタ: [Looped Transformers: Thinking twice with the same weights](https://huggingface.co/spaces/dlouapre/looped-transformers)(David Louapre, Hugging Face, CC BY 4.0)
- Muonオプティマイザ: [KellerJordan/Muon](https://github.com/KellerJordan/Muon)(MIT License)。本検証の`muon_lite.py`はこれを参考にした簡易再実装で、公式コードのコピーではない。
- 本検証のコード: `experiments/day-065/`(`chain_task.py`/`model.py`/`train.py`は`experiments/day-064/`から再利用、他は新規)
