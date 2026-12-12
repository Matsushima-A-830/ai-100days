# Day 075 検証結果: google-research/harness2

## 検証スコープ

today.mdの検証スコープ・手順(1)〜(6)のうち、今回実際に実行・確認できたのは

- (1) ライセンス確認 → 完了(`README.md`参照)
- (2) バンドル済みスクリプト版デモ(モデル呼び出し無し)の導入・実行 → 完了・成功
- (3) propose→probe→composeの各ステップで何が提案・採用・棄却されたかの確認 → 完了
- (4) Claude Code自身を「モデル」役としたループ試行 → **スコープ外として省略**(理由は後述)
- (5) ループ無し/ループ1回実行後のBefore/After比較 → 完了(ローカルデモの範囲で)
- (6) 実行結果の記録 → 本ファイル

## (2)(3)(5) ローカルデモの実行結果

### コマンドと結果

```
$ cd /tmp/harness2 && source .venv/bin/activate
$ uv pip install -e '.[render]'
Resolved 8 packages in 697ms
Building harness2 @ file:///.../repo
Downloading lxml (5.0MiB)
Downloading pillow (6.8MiB)
Built harness2 @ file:///.../repo
Installed 8 packages in 3ms

$ harness2-demo --output runs/demo --k 2
  [accounting] 1/2 ok           ledger-1
  [accounting] 2/2 ok           ledger-2
Local demo: 2 tasks completed; 0 failed. .../runs/demo/demo.json
```

実行時間: フルラン(タスク2件、`--k 2`で並列・直列両モード)で実測 **約1.76秒**
(`time`コマンドで計測、`real 0m1.759s`)。

`demo.json`の要約(`evidence/demo.json`):

```json
{
  "domain": "accounting",
  "n_tasks": 2,
  "done": 2,
  "failed": 0,
  "execution_count": 28,
  "editor_calls": 32
}
```

28回の実サブプロセス実行(`python scripts/summarize.py ledger.csv`を各候補ハーネスで実行)と
32回のエディタ呼び出し(提案・選択・経験抽出)が、本当にファイルを書き換えて本当に
Pythonスクリプトを実行する形で行われたことを`runs/demo/executions/`以下の
各`answer.txt`/`trajectory.md`で確認した。

### タスクの内容

デモのタスクは「符号付き金額が並ぶ`ledger.csv`の合計を出す」というもので、
ベースハーネスに**仕込まれたバグ**(`scripts/summarize.py`が正の値だけを合計する
`if amount > 0`フィルタを持つ)を、Harness²のpropose→probe→composeループが
実際に検出・修正できるかを試す構成になっている(`harness2/demo.py`のソースで確認)。

- ledger-1: `100.25, -20.10, 5.00` → 正しい符号付き合計は `85.15`
- ledger-2: `35.50, -10.25, -5.00` → 正しい符号付き合計は `20.25`

### Before/After比較(実際の出力)

| ハーネス | ledger-1 | ledger-2 | 備考 |
|---|---|---|---|
| ベース(ループ無し) `base1`/`base2` | **Total: 105.25**(誤り) | **Total: 35.50**(誤り) | `evidence/answers/*/base1.txt` |
| invariant候補 `inv1` | Total: 85.15 | Total: 20.25 | `if amount > 0`フィルタを削除する提案 |
| domain候補 `dom1` | Total: 85.15 | Total: 20.25 | |
| compose後(採用) `agg1`/`agg1` | **Total: 85.15**(正解) | **Total: 20.25**(正解) | `evidence/answers/*/agg1.txt` |

ベースハーネスは正の値(100.25・5.00、または35.50)だけを合計してしまい、
負の値(デビット)を無視した誤った合計を返す。
propose→probe→composeを1回(`--k 1`相当のステップ)通したあとのハーネスは、
`scripts/summarize.py`の`if amount > 0`フィルタを削除するエディタ提案が採用され、
正しい符号付き合計を返すようになった。実際の差分(`evidence/summarize-diff.patch`):

```diff
--- base-summarize.py
+++ adopted-summarize.py
@@ -4,5 +4,5 @@

 with open(sys.argv[1]) as source:
     amounts = [Decimal(row['amount']) for row in csv.DictReader(source)]
-total = sum((amount for amount in amounts if amount > 0), Decimal(0))
+total = sum((amount for amount in amounts), Decimal(0))
 print(f'Total: {total:.2f}')
```

### ハーネシングレベル再帰(タスク間の経験蓄積)の確認

ledger-1処理後に書き出された改善メモ(`evidence/EXPERIENCE-ledger-1-agg.md`)には、
何が提案され・何が選ばれ・なぜ選ばれたかが記録されていた:

```
## What each edit did
component: scripts/summarize.py
candidates: inv1
change: dropped the positive-only filter from the amount sum
observed: the probe total included the credits the base run omitted
verdict: helped

## Transferable lesson
- cue: When a ledger includes credits and debits
- lesson: Include both signs when summing in scripts/summarize.py.
- evidence: The scripts/summarize.py row -- removing the positive-only filter
  changed the probe total to include the credits omitted by the base trajectory.
- confidence: high for this observed arithmetic contrast
```

`demo.json`の`library_entries_before`はledger-1処理前が`0`、ledger-2処理前が`1`で、
ledger-1で蓄積した改善メモがledger-2の処理開始時に既にライブラリに1件存在していることを
確認した。ただしledger-2でも`base1`/`base2`(タスクごとに再生成されるベースハーネスのコピー)は
`if amount > 0`フィルタ付きのまま実行されており(結果35.50)、蓄積された経験は
「次のタスクの提案フェーズで参照可能な材料」として渡される設計であり、
ベースハーネス自体を自動で永続的に書き換えるものではないことも合わせて確認した。

### 重要な注意: エディタは決定的(スクリプト)であり、実際のLLM推論ではない

`harness2/demo.py`の`DemoProposer.call()`を読むと、「編集を提案する」ロジックは

```python
script.write_text(script.read_text().replace(" if amount > 0", ""), encoding="utf-8")
```

という**固定の文字列置換**であり、「選択する」ロジックも正解の合計値と一致する候補を
`next(...)`で選ぶだけの決定的なコードだった。README自身も
"The local demo runs both recursion modes with **deterministic editors** and real Python
executions. It requires no model credentials." と明記している。

つまり今回確認できたのは、

- propose→probe→compose、および経験抽出(experience)というパイプラインの**配線・ディスク上の
  入出力(実際にファイルを書き換え、実際にPythonを実行し、実際に結果で選ぶ)が本物として動く**こと
- そのパイプラインに載せれば「ベースハーネスに仕込まれた1行バグ」を実際に検出・修正できること

であり、「LLMが自律的にこのバグを見つけて直した」ことの確認では**ない**。
実際にLLM(Gemini/Claude on Vertex AI、またはCodex)が提案・選択を行う本来のユースケースの
検証ではないため、記事等でもその区別を明記する。

## (4) Claude Code自身を「モデル」役にする試みの結果: スコープ外として省略

today.mdの指示に従い、Claude Code自身を編集提案の「モデル」役として使う形でループを
試せないか確認した。`harness2/core/proposer.py`を読むと、モデルバックエンドの選択肢は

```python
CHANNELS = ("claude_cli", "opencode")
```

の2つで、`claude_cli`チャネル(ローカルの`claude` CLIを呼ぶ経路)であっても
`env()`メソッドが常に以下を強制することを確認した(`harness2/core/proposer.py`):

```python
e.update({
    "CLAUDE_CODE_USE_VERTEX": "1",
    "ANTHROPIC_VERTEX_PROJECT_ID": self.project,
    "CLOUD_ML_REGION": self.region,
    "ANTHROPIC_MODEL": self.spec.model,
})
```

つまり`claude_cli`チャネルは「ローカルのClaude Code CLIを素のAnthropic API/本Routineの
セッション認証で動かす」経路ではなく、**常にGoogle Cloud Vertex AI経由のClaude**を要求する
設計だった(`ANTHROPIC_VERTEX_PROJECT_ID`必須)。これは本チャレンジの方針
「有料APIキー必須の候補は選ばない/当面は有料APIキーが必須の候補を選ばない」に抵触するため、
Vertex AIプロジェクト・認証を用意しての実行は行わなかった。

今回のRoutine実行環境にVertex AI向けの認証情報・プロジェクトは設定されていないため、
この経路は実行不可能であることをコードレベルで確認した上でスコープ外と判断し、
today.mdが許容する「難しい場合はスコープ外として明記して省略する」に従った。

## 結論

- バンドル済みローカルデモ(`harness2-demo`)は、READMEの手順どおり**追加のAPIキー・GPU無しで
  問題なく動いた**。28回の実サブプロセス実行・32回のエディタ呼び出しを伴う
  propose→probe→composeの配線が実際に機能し、ベースハーネスに仕込まれた
  「正の値だけを合計する」バグを実際に検出・修正して、2件のタスク両方で
  誤った合計(105.25 / 35.50)から正しい合計(85.15 / 20.25)への改善を確認した。
- ただし、このデモの「編集を提案する」ロジックは決定的な文字列置換であり、実際のLLM推論では
  ない。実際のLLMをモデルバックエンドにしたフルベンチマーク、および
  Claude Code自身をモデル役にする試みは、いずれもVertex AI認証を要求するコード上の制約により
  本チャレンジの「有料APIキー不要」方針の範囲外と判断し、実施しなかった。
- Routine環境固有の制約による失敗は無かった(ネットワーク制限・ブラウザ不在等の問題には
  遭遇しなかった)。

## ローカル検証(人間のPC: WSL2 / Linux 6.6、Python 3.12、uv)

READMEの再現手順どおり、同じコミット`6868817`をcloneして`uv pip install -e '.[render]'`で導入した。
`harness2-demo`はネットワークを切った状態(`unshare -rn`)で実行した。

```
$ time unshare -rn harness2-demo --output runs/demo --k 2
  [accounting] 1/2 ok           ledger-1
  [accounting] 2/2 ok           ledger-2
Local demo: 2 tasks completed; 0 failed. .../runs/demo/demo.json

real	0m2.121s
```

- `demo.json`: `done 2 / failed 0 / execution_count 28 / editor_calls 32`、`library_entries_before`は ledger-1 が`0`、ledger-2 が`1`。Routineでの結果と同じだった。
- `answer.txt`はすべて一致した。base は 105.25 / 35.50、inv・dom・agg(並列モード)と c(直列モード)は 85.15 / 20.25。
- `EXPERIENCE.md`(ledger-1/2)、base・採用後の`summarize.py`は、`evidence/`のファイルとバイト単位で一致した。
- オフラインでも完走したので、ネットワークへのアクセスが無いことも確認できた。
- `proposer.py`の`claude_cli`チャネルが`CLAUDE_CODE_USE_VERTEX=1`と`ANTHROPIC_VERTEX_PROJECT_ID`を設定すること(95〜105行目)は、ソースを読んで確認した。`demo.py`の固定文字列置換(161行目)と、READMEの"deterministic editors"(93行目)も同様に確認した。
- 同じコマンドを再実行すると、両タスクとも`skipped`になり`execution_count 0 / editor_calls 0`になった。レジュームの動作もRoutineの結果と一致した。

訂正: これまでの`evidence/demo.json`は、この再実行(レジューム)時の出力(`skipped`、`0 / 0`)だった。本文中の「28回 / 32回」とは食い違っていたため、初回実行の出力に差し替えた。レジューム時の出力は`evidence/demo-resume.json`として別に残した。
