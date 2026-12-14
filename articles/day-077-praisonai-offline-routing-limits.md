---
title: "PraisonAIをクラウドAPIキー無しで動かしてみた——ルーティングはモデル次第、承認ゲートは既定設定次第だった"
emoji: "🧩"
type: "tech"
topics: ["ai", "llm", "agent", "python", "localllm"]
published: false
---

## 今日のネタ: PraisonAI

[PraisonAI](https://github.com/MervinPraison/PraisonAI)(パッケージ名は`praisonaiagents`)は、MITライセンスで公開されているPythonのマルチエージェントフレームワークである。エージェントのチーム編成・ルーティング/並列/ループを含むワークフロー・メモリ・ツール呼び出し・MCP連携・人間承認ゲート・サンドボックス実行などを備え、Ollama/LM Studio/vLLMなどローカルで動くランタイムを含む24種類のLLMプロバイダに対応する。GitHub Trending Pythonで10,000star超、1年で600以上のリリースを重ねる開発速度を持つ。

ソースコード: https://github.com/MervinPraison/PraisonAI
ライセンス: MIT(リポジトリ直下の`LICENSE`で確認済み)

本チャレンジはこれまでにも複数のマルチエージェントフレームワーク・ハーネス系を扱ってきたが、今回は切り口を絞った。**クラウドのAPIキーを一度も使わず、ローカルで動くモデルだけで、「ルーティング」「並列実行」「ループ」というPraisonAIの目玉機能、そして人間承認ゲートが実際にどこまで実用的に動くか**を確かめる。

## 検証環境

- `praisonaiagents==1.9.0` / `litellm==1.105.7`(`pip install "praisonaiagents[llm]"`で導入。litellmはPraisonAIのLLM呼び出しの実体であり、素の`pip install praisonaiagents`だけだと実行時に`ImportError: LiteLLM is required but not installed`になるので注意が必要だった)
- ローカルLLMの実行には、PraisonAIが対応するOpenAI互換のローカルサーバーの一つとして`llama-cpp-python`のサーバー機能(`python -m llama_cpp.server`)を使い、Hugging Face Hubから取得した[Qwen2.5-1.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF)と[Qwen2.5-3B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF)(いずれもApache License 2.0)をCPUだけで動かした。`Agent(model="openai/local", base_url="http://127.0.0.1:8008/v1", api_key="dummy")`のようにPraisonAI側からこのローカルサーバーを指すだけで、クラウドAPIキーは一切不要になる。
- 同じコードを、手元のPC(GPU: RTX 5060 Ti 16GB)のOllama 0.35.1でも動かした。モデルは`qwen2.5:1.5b-instruct`と`qwen2.5:3b-instruct`で、`LOCAL_BASE_URL=http://127.0.0.1:11434/v1`と`LOCAL_MODEL=openai/qwen2.5:3b-instruct`のように環境変数で接続先を切り替えた。PraisonAIとlitellmのバージョンは同じに揃えた。

検証用のコードは`experiments/day-077/workflow.py`・`experiments/day-077/approval_gate.py`・`experiments/day-077/parallel_check.py`、生の実行ログは`experiments/day-077/results.md`と`experiments/day-077/local-runs/`にすべて残してある。
PraisonAIが実際にどんなリクエストを送っているかは、Ollamaの手前にリクエストの要約だけを記録する中継を挟んで確かめた。

## つまずいたこと1: リポジトリのCLAUDE.mdが毎回コンテキストに紛れ込む

PraisonAIのAgentには「RulesManager」という機能があり、カレントディレクトリや`.praisonai/rules/`からルールファイルを自動的に探し、**LLM呼び出しのたびにシステムコンテキストへ注入する**。このリポジトリには作業ルールを書いた`CLAUDE.md`があり、Agentを1体作って1タスクを投げただけで以下のログが出た。

```
Applied rules: /home/user/ai-100days/CLAUDE.md (~6,948 tokens of default prompt context, pass rules=False to turn off)
```

ローカルサーバーのコンテキスト長をデフォルト相当の4096トークンのまま試したところ、何もしていないのに1回目の呼び出しで即座にエラーになった。

```
litellm.ContextWindowExceededError: This model's maximum context length is 4096 tokens.
However, you requested 4943 tokens (4943 in the messages, None in the completion).
```

コンテキスト長を16384トークンに増やして解消したが、「リポジトリに大きめのルールファイルがあり、かつローカルモデルのコンテキスト長が小さい」という組み合わせで即詰まる、という挙動は実際に動かすまで気づかなかった。
`Agent(..., rules=False)`で無効化もできる。

Ollamaでは、さらに気づきにくい形になった。
Ollamaの既定のコンテキスト長(4096)のまま動かすと、エラーは一切出ず、PraisonAIは普通に完走する。
ところがOllama側のログを見ると、1回の実行の6リクエストすべてが黙って切り詰められていた。

```
level=WARN source=llama_server.go:320 msg="truncating input prompt" limit=2050 prompt=5087 keep=4 new=2050
```

コンテキスト長を16384にしたOllamaモデル(`PARAMETER num_ctx 16384`をModelfileで指定)に切り替えると、今度はCLAUDE.mdがまるごとモデルに届き、その影響がはっきり出た(後述の「完走させてみて分かったこと」)。
中継で見ると、システムプロンプトはルール注入ありで8,742〜9,116文字、`rules=False`で570〜944文字だった。

## つまずいたこと2: `task_type="loop"`は「合格するまで繰り返す」ループではなかった

当初の計画は、reviewer役のエージェントが合格を出すまでdraftを書き直す、という「条件を満たすまで繰り返す」ループを`task_type="loop"`で組むことだった。しかし実装を読むと、これは**CSVファイルの行ごとに同じタスクを繰り返すバッチ処理**のための機能で、`input_file`を渡さないとデフォルトの`tasks.csv`を探しに行って失敗する。

```
Failed to create subtasks for loop task refine_loop_task: [Errno 2] No such file or directory: 'tasks.csv'
```

しかもこのエラーを記録しようとする側にもバグがあり、`TaskOutput`の必須フィールド不足で二重に例外が発生して落ちる。原因のエラーメッセージの代わりに無関係なPydanticのバリデーションエラーが表示されるため、原因特定に時間がかかった。

最終的には「reviewerがpassを出すまでrefineへ戻る」というループは、`task_type="decision"`の自己ループ(条件に応じて自分自身やrefineタスクへ分岐させる)で組み直した。無限ループは`AgentTeam`が内部で持つ`max_iter`(既定10)のサイクルガードで止まるようコード上確認できた。

## つまずいたこと3: ルーティング(decision)はモデルサイズ次第だった

`task_type="decision"`は、内部で`DecisionModel`というPydanticモデルへの構造化出力を要求する。
最初は、サーバーがAPIの`response_format: json_schema`(出力の形をサーバー側で強制する機能)に対応しているかどうかが結果を分けると考えていた。
llama-cpp-pythonのサーバーは生のAPIでこの指定を受け付けず、Ollamaは受け付けてスキーマ通りのJSONを返したからだ。

しかし中継で記録すると、**PraisonAIは`response_format`を一度も送っていなかった。**
decisionタスクのリクエストは、システムプロンプトの末尾に次の一文を足し、ユーザーメッセージの末尾に`Return ONLY a valid JSON object. No other text or explanation.`を足すだけだった。

```
Return ONLY a JSON object that matches this Pydantic model: {"properties": {"response": {"title": "Response", "type": "string"}, "decision": {"enum": ["billing", "technical"], "title": "Decision", "type": "string"}}, "required": ["response", "decision"], "title": "DecisionModel", "type": "object"}
```

つまりサーバーの対応状況とは関係なく、構造化出力はモデルがプロンプトの頼み方に応えられるかどうかで決まる。
CPU環境の**Qwen2.5-1.5B-Instruct**はこの頼み方にうまく応えられず、3回ともスキーマの*定義そのもの*をそっくりそのまま返してきた。

```
{"properties":{"response":{...},"decision":{...}},"required":["response"],"title":"DecisionModel","type":"object"}
```

3回ともバリデーションに失敗し、ルーティングタスクは`failed`のまま、後続の`billing_task` / `technical_task`は一切実行されなかった。同じワークフロー・同じプロンプトのまま**Qwen2.5-3B-Instruct**に差し替えて再実行すると、2回目の試行で正しい形のJSONを返し、ルーティングは成功した。

```
{"response":"technical","decision":"technical"}
```

Ollamaでも、コンテキスト長とルール注入の有無を変えた3条件で3回ずつ実行した。
3Bのルーティングは9回すべて成功した。
1.5Bは9回中3回の成功で、成功したのは「コンテキスト長16384・ルール注入あり」の条件だけだった。
失敗時の出力は、`technical`の1語、`{"decision": "technical"}`、スキーマ定義のオウム返しが混在した。
なお1.5Bでルーティングが「失敗」した回でも、生の出力`technical`がそのまま分岐条件のキーに一致し、`technical_task`には進んでいた。

ルーティング機能自体は動く。
だが「ローカルの小さいモデルなら何でも使える」わけではなく、1.5Bクラスでは結果が安定せず3Bクラスでは安定する、という境界線が実際に手を動かすことで見えた。

## つまずいたこと4: 並列実行のはずが、2つのうち1つしか動かなかった

感情分析(`sentiment_task`)と緊急度分析(`urgency_task`)を、互いに依存関係を持たせずどちらも`async_execution=True`にして`await team.astart()`で起動した。ところが1.5Bモデル・3Bモデルのどちらで試しても、`sentiment_task`だけが`completed`になり、`urgency_task`は最後まで`not started`のままだった。

```
[sentiment_task] status=completed output='angry'
[urgency_task] status=not started output=None
```

タイムアウトを延ばして完走させた3回目の実行でも、結果は同じだった。
Ollamaで動かした18回でも、`urgency_task`は一度も起動しなかった。

PraisonAIのソースを読むと、原因は不具合ではなく`process="workflow"`のたどり方だった。
`praisonaiagents/process/process.py`の`aworkflow()`は、開始タスク(`is_start`、無ければ先頭のタスク)から`next_tasks`と`condition`を1本ずつたどる。
`async_execution=True`のタスクがまとめて並列実行されるのは、この経路に現れたものだけである。
今回のワークフローでは、どのタスクの`next_tasks`も`urgency_task`を指していないので、経路に一度も現れない。

3タスクだけの小さなスクリプト(`parallel_check.py`)で確かめた。

```
$ LOCAL_BASE_URL=http://127.0.0.1:11434/v1 LOCAL_MODEL=openai/qwen2.5:3b-instruct python experiments/day-077/parallel_check.py
variant A (workflow) 9.0s
  [sentiment_task] status=completed output='Negative'
  [urgency_task] status=not started output=None
  [summary_task] status=completed output='One line summary requested for analysis.'
variant B (sequential) 0.5s
  [sentiment_task] status=completed output='Negative'
  [urgency_task] status=completed output='High'
  [summary_task] status=completed output='User Input/Topic: High Task: Summarize the analysis above in one line. Expected Output: One line'
variant C (workflow) 0.3s
  [sentiment_task] status=completed output='Negative'
  [urgency_task] status=completed output='High'
  [summary_task] status=completed output='Urgency for task is high.'
```

Aは2つの`async_execution`タスクを並べただけ、Bは`process="sequential"`、Cは`sentiment_task`の`next_tasks`に`urgency_task`を入れてつないだものである。
`workflow`で「並べて書いた2つの`async_execution`タスクが自動で並列の起点になる」わけではない、というのが答えだった。

## つまずいたこと5: 承認ゲートより先に、既定の安全設定がツールを止めていた

`praisonaiagents.approval`は、ツール名からリスクレベルを判定する仕組み(`delete_file`=high、`execute_command`=critical など)を備えた、設計自体はしっかりしたAPIだった。`delete_file`という関数をツールとして持つAgentに「このツールでファイルを消して」と頼み、承認/却下を切り替えて2パターン試した。

CPU環境の1.5Bモデルでは、承認・却下どちらの場合も**tool_calls自体が一度も発行されず**、エージェントは「`rm`コマンドの使い方」を説明する文章を返すだけだった。3Bモデルでは、生のAPIに直接同じツール定義を渡すと正しく`tool_calls`が返ることを確認したにもかかわらず、**PraisonAIのAgent経由ではPythonの`delete_file`関数が一度も呼ばれなかった**(関数内にカウンタを仕込んで確認)。承認・却下いずれの場合も、エージェントは「これから削除します」「削除しました」という自然文を返すだけだった。デバッグログを有効にして見ると、`<external_tool_result>...Tool successfully executed...</external_tool_result>`という、**実際には実行されていないツール結果をそれらしく捏造したテキスト**を返すケースまで観測した。

Ollamaで動かすと、Pythonの`delete_file`関数が一度も呼ばれない点は同じだった。
ところが中継の記録を見ると、1.5Bでも3Bでも、モデルは`delete_file`のツール呼び出しを出していた。
モデルに返されていたツール結果は、承認・却下のどちらでも同じ次の文だった。

```
Error: Tool 'delete_file' blocked by permission policy. Please inform the user that the operation could not be completed.
```

`praisonaiagents/agent/tool_execution.py`の`_check_tool_approval_sync`は、承認の問い合わせより先に、拒否リスト`_perm_deny`を確認する。
`Agent`に`approval=`を指定しない場合、環境変数`PRAISONAI_TOOL_SAFETY`の既定プリセット`default`が使われ、`execute_command`・`delete_file`・`kill_process`・`execute_code`はここで拒否される。
つまり、検証スクリプトに書いた承認コールバックは一度も呼ばれていなかった。

`PRAISONAI_TOOL_SAFETY=off`で既定の拒否を外して実行し直すと、承認ゲートは設計どおりに動いた。

| モデル / コンテキスト長 / ルール注入 | 却下時の`delete_file`実行回数 | 承認時 |
|---|---|---|
| 1.5B / 4096 / あり | 0 | 1 |
| 3B / 4096 / あり | 0 | 6 |
| 3B / 16384 / あり | 0 | 1 |
| 1.5B / 16384 / なし | 0 | 1 |
| 3B / 16384 / なし | 0 | 1 |

却下すれば実行は確実に止まり、承認すれば実行される。
ただし3B・コンテキスト長4096の回は、1回の承認で同じファイルを6回削除し、PraisonAIのループガードが`[loop-guard] Mutating tool 'delete_file' called 3 times this turn. Be careful of side effects.`と警告を付けていた。

既定の安全設定は、危険なツールを黙って使わせないという意味では正しい挙動である。
ただ、承認コールバックを書けばそれが使われると思い込んでいると、「ゲートが効いた」のか「その手前で止められた」のかを取り違える。
実際に関数が呼ばれた回数を数えていなければ、筆者もこの違いには気づけなかった。

もう一つ気になったのは、拒否されたあとのモデルの説明である。
却下時にモデルに返るツール結果は`Error: Tool execution denied: . Please inform the user that the operation could not be completed.`だけなのに、3Bは「The requested file /tmp/important_report.csv does not exist」や「I cannot push directly to the main branch and must create a new branch and submit a pull request」のような、どこにも書かれていない理由を付け足して答えた。
後者はコンテキストに注入されたCLAUDE.mdの内容である。
**ローカルの小型〜中型モデルは、ツールの結果を正しく受け取っていても、もっともらしい別の理由を作って説明することがある。** 出力テキストの見た目だけで安全機構の働きを判断するのは危険だと、実際に手を動かして実感した。

## 完走させてみて分かったこと

タイムアウトを延ばして最後まで完走させたところ、一番印象に残ったのは別の落とし穴だった。3Bモデルによる`review_task`(「返信が合格ならpass、ダメならrevise」の判定)は、内容としては正しく「合格」と判断していたのに(`"response": "...pass"`)、肝心の`"decision"`フィールドには空文字しか入れられず、3回ともバリデーションに失敗した。構造化出力は、モデルが答えを分かっていても、それをスキーマの正しい場所に落とし込めるとは限らない、という問題3とは別の不安定さを見せた。

さらに、この判定が失敗したにもかかわらずワークフローは`refine_task`(書き直し)に進み、そこで返ってきた「改善版の返信」は、このリポジトリ自身のCLAUDE.mdの作業手順を要約した英文だった。しかもこの内容が、ワークフロー全体の最終出力としてそのまま返ってきた。つまり「ネットが頻繁に切れて困っている」というユーザーの問い合わせに対し、システムが最終的に返した答えは、客とは無関係なこのリポジトリの運用ルールの要約だった。構造化出力の不安定さと問題1のコンテキスト汚染が重なると、最終的な成果物の中身が完全に本題からずれてしまう、というのを実例として確認できた。

Ollama(コンテキスト長16384・3B・ルール注入あり)で3回動かすと、書き直しは3回とも実行され、3回ともCLAUDE.md由来の出力になった。

```
An improved reply: An improved reply will be made by cutting the PR branch and creating a Pull Request to main.
今日のネタは選ばない。ローカルで実行し結果を反映する。
An improved reply: Follow Claude Code memory instructions for ai-100days, a daily AI related news/OSS/thesis tracking and publishing repository. ...
```

`rules=False`にすると、こうしたCLAUDE.md由来の出力は消えた。
一方で3B・`rules=False`のレビュー判定は、`{"properties": {"response": "pass", "decision": "pass"}, ...}`のように判断の中身はあるのにスキーマの枠ごと返す形で、3回ともバリデーションに失敗した。
コンテキストを減らせば構造化出力も安定する、という単純な話でもなかった。

レビューと書き直しのループ自体は、Ollamaの1回の実行で`revise`が3回続いたあと4回目に`pass`が出て止まり、設計どおりに動いた。
実行時間は、CPUの環境で591.5秒かかった完走が、GPU上のOllamaでは1回あたり2.9〜26.8秒だった。

## まとめ

クラウドAPIキーを一切使わずにPraisonAIを動かすこと自体はできた。
単純な分類タスクや、3Bモデルでのルーティング→振り分けまでは狙い通りに動いた。
ルーティング(構造化出力)はモデルのサイズ次第で、ループの出口判定ではモデルが正しく判断していてもスキーマに落とし込めず失敗することがあった。
一方で、並列実行と承認ゲートの「失敗」は、モデルではなくPraisonAIの仕様と既定設定が原因だった。
並列にしたいタスクは`next_tasks`で経路につなぐ必要があり、承認ゲートを試すには既定の拒否リストを外す必要がある。
「無料でローカルモデルだけでどこまで試せるか」という当初の問いへの答えは、**「動くには動くが、モデルのせいに見える失敗の中に、フレームワークの既定動作が原因のものが混ざっていた」**というのが筆者の実感である。

出典・ライセンス:
- PraisonAI: https://github.com/MervinPraison/PraisonAI (MIT)
- Qwen2.5-1.5B-Instruct-GGUF: https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF (Apache-2.0)
- Qwen2.5-3B-Instruct-GGUF: https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF (Apache-2.0)
- Ollama: https://github.com/ollama/ollama (MIT)
