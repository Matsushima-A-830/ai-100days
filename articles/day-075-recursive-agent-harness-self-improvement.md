---
title: "モデルの重みを一切変えず「ハーネス」だけを自己改善させるOSS、Harness²を動かしてみた"
emoji: "🧩"
type: "tech"
topics: ["ai", "llm", "agent", "python", "oss"]
published: false
---

## 要約

Google Researchが公開した[harness2](https://github.com/google-research/harness2)(論文「Harness²: Recursive Agent Harnessing for an Open World」arXiv:2610.14224の公式コード、Apache-2.0)は、LLM本体の重みを一切更新せず、システムプロンプト・ガードレール・メモリ・ツール使用方針・サブエージェント・スキル・スクリプト・プラグインという「ハーネス」8要素だけをpropose(改善案を出す)→probe(小規模に試す)→compose(取り込む)のループで自己改善させるフレームワークである。筆者はREADME記載のモデル呼び出し無しのローカルデモを実際に動かし、ベースハーネスに仕込まれた「正の値だけを合計してしまう」バグを、このループが実際に検出・修正する過程をログで確認した。

:::message
ローカルデモの「編集を提案する」ロジックは決定的なスクリプト(固定の文字列置換)であり、実際のLLM推論ではない。READMEにも"The local demo runs both recursion modes with deterministic editors and real Python executions. It requires no model credentials."と明記されている。今回確認できたのは「配線(ファイルを書き換え、実際にPythonを実行し、結果で選ぶ)が本物として動くこと」であり、「LLMが自律的にバグを見つけたこと」の確認ではない。本記事ではこの区別を前提に書く。
:::

## Harness²とは何か

一般的な「AIエージェントを賢くする」というと、モデルのファインチューニングや強化学習を思い浮かべる人が多いと思う。Harness²が扱うのはそれとは別の層で、モデルの重みは完全に固定したまま、モデルの**周り**にある仕組み——システムプロンプト、ガードレール、メモリ、ツールの使い方の指針、サブエージェント構成、スキル、スクリプト、プラグイン——を自動で改善する。READMEはこれを次のように説明している。

> A **harness** is the system around a model that enables it to act as an agent:
> prompts, tools, memory, skills, orchestration, and more. **Harnessing** is the
> process of optimizing that system.

このハーネスの自己改善を、2段階の再帰ループで行う。

- **タスクレベルの再帰**: 今取り組んでいるタスクに対して、propose(編集案を出す)→probe(同じタスクで小規模に試す)→compose(実行結果の対比から改善版ハーネスを合成する)を行う。正解ラベルを使わず、複数の実行結果の違いだけから判断する。
- **ハーネシングレベルの再帰**: タスクが終わるごとに、採用されたハーネスと根拠付きの教訓を「改善ハーネス」という持続的な記録に蓄積し、次のタスクの改善の材料にする。

本チャレンジでこれまで扱ってきたponytailやcompound-engineering-pluginのような「Claude Codeの振る舞いを変えるプラグイン/スキルを人間が書く」系のツールとは一段違う切り口で、「振る舞いを変える仕組み自体を自動で探索・改善する」というメタな層を狙っている。

本リポジトリ自体もCLAUDE.mdという「ハーネス」でClaude Code Routineの振る舞いを規定しており、今回の検証対象と構造的に相似している自己言及的な話題だが、実際にCLAUDE.md自体を書き換える実験は(リポジトリ運用ルールの範囲外のため)行っていない。

## 検証したこと: モデル呼び出し無しのローカルデモ

[検証コミット](https://github.com/google-research/harness2/commit/6868817518876de8fd170c6a8354daca273b6191)でREADMEの指示通りに導入した。

```bash
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -e '.[render]'
harness2-demo --output runs/demo --k 2
```

```
Resolved 8 packages in 697ms
Building harness2 @ file:///.../repo
Downloading lxml (5.0MiB)
Downloading pillow (6.8MiB)
Built harness2 @ file:///.../repo
Installed 8 packages in 3ms

  [accounting] 1/2 ok           ledger-1
  [accounting] 2/2 ok           ledger-2
Local demo: 2 tasks completed; 0 failed. .../runs/demo/demo.json
```

実行時間は実測で約1.76秒。追加のAPIキー・GPUは不要で、READMEの主張どおりすんなり動いた。

このデモのタスクは「符号付き金額が並ぶ`ledger.csv`の合計を求める」というもので、ベースハーネスの集計スクリプトには最初から次のバグが仕込まれている(`harness2/demo.py`のソースで確認)。

```python
total = sum((amount for amount in amounts if amount > 0), Decimal(0))
```

`if amount > 0`で正の値(入金)だけを合計し、負の値(出金・デビット)を無視してしまう。

## Before/After: 実際に出力された数値

2つのタスクで、ベースハーネス(ループ無し)と、propose→probe→composeを1回通した後のハーネス(採用版)の出力を比べた。

| タスク | 符号付きの正解 | ベース(ループ無し)の出力 | ループ後(採用)の出力 |
|---|---|---|---|
| ledger-1 (`100.25, -20.10, 5.00`) | 85.15 | **105.25**(誤り) | **85.15**(正解) |
| ledger-2 (`35.50, -10.25, -5.00`) | 20.25 | **35.50**(誤り) | **20.25**(正解) |

ベースハーネスは両タスクで「正の値だけを合計した誤った答え」を返し、ループを1回通した後のハーネスは両タスクで正しい符号付き合計を返した。採用されたハーネスの実際の差分は次の1行だけだった。

```diff
-total = sum((amount for amount in amounts if amount > 0), Decimal(0))
+total = sum((amount for amount in amounts), Decimal(0))
```

## propose→probe→composeの中で何が起きていたか

`runs/demo/`以下のログを読むと、各タスクで次のことが起きていた。

1. **probe**: `if amount > 0`フィルタを削除した候補ハーネス(`inv1`/`inv2`等)を実際に実行し、`answer.txt`に`Total: 85.15`のような結果を書き出す。
2. **compose/選択**: 複数候補の中から、実行結果が元のCSVの符号付き合計と一致するものを選ぶ。
3. **experience(経験抽出)**: 「何を変えたか」「何が観測されたか」「どのcueでこの教訓が使えるか」を`EXPERIENCE.md`に記録する。

実際にledger-1の処理後に書き出された経験メモの一部を示す。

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
```

`demo.json`の`library_entries_before`を見ると、ledger-1処理前は`0`、ledger-2処理前は`1`で、ledger-1で蓄積した経験がledger-2の処理開始時には既にライブラリに乗っていることを確認した。一方で、ledger-2の「ベースハーネスのコピー(`base1`/`base2`)」自体は毎回バグ付きの状態から作られ直しており(結果は35.50のまま)、蓄積した経験はベースハーネスを自動で永久に書き換えるものではなく、「次のタスクの提案フェーズで参照できる材料」として渡される設計であることも合わせて確認した。

28回の実際のサブプロセス実行(`python scripts/summarize.py ledger.csv`)と32回のエディタ呼び出しが、本当にファイルを書き換えて本当にPythonを実行する形で行われていたことは、`runs/demo/executions/`以下の各`trajectory.md`・`answer.txt`で確認した。

## 試せなかったこと: 実際のLLMをモデル役にする経路

このローカルデモの「編集を提案する」ロジックは次の固定の文字列置換であり、実際のLLM推論ではない。

```python
script.write_text(script.read_text().replace(" if amount > 0", ""), encoding="utf-8")
```

実際のLLM(Vertex AI経由のGemini/Claude、またはCodex)をモデル役にしたフルベンチマーク(JobBench/LAB/WorkBuddy-Bench)を試すにはVertex AIの認証・プロジェクトとAPIコストが必要になる。

本チャレンジでは「Claude Code自身をモデル役にできないか」も検討したが、`harness2/core/proposer.py`を読むと、ローカルの`claude` CLIを呼ぶ`claude_cli`チャネルも次のように常にGoogle Cloud Vertex AI経由のClaudeを要求する設計になっていることをコードで確認した。

```python
e.update({
    "CLAUDE_CODE_USE_VERTEX": "1",
    "ANTHROPIC_VERTEX_PROJECT_ID": self.project,
    ...
})
```

これは本チャレンジの「有料APIキー必須の候補を選ばない」という方針に抵触するため、実行は見送った。つまり今回確認できたのは「パイプラインの配線が本物として機能すること」までであり、「実際のLLMが自律的にハーネスのバグを見つけて直したこと」ではない。

## まとめ

Harness²のローカルデモを実際に動かし、ベースハーネスに仕込まれた「正の値だけを合計する」バグが、propose→probe→composeのループを1回通すだけで実際に検出・修正され、2件のタスクで誤った合計(105.25・35.50)から正しい合計(85.15・20.25)に変わる過程をログで確認できた。デモのエディタ自体は決定的なスクリプトであり実際のLLM推論ではないが、「モデルの重みを一切変えずにエージェントの周りの仕組みだけを自動改善する」というHarness²のパイプライン自体は、実際にファイルを書き換え実際にコードを実行する形で動くことが確認できた。

## 出典・ライセンス

- https://github.com/google-research/harness2 (Apache-2.0)
- 論文: Harness²: Recursive Agent Harnessing for an Open World (arXiv:2610.14224)
- 検証コミット: `6868817518876de8fd170c6a8354daca273b6191`
