---
title: "PraisonAIをクラウドAPIキー無しで動かしてみた——ルーティングも関数呼び出しも「モデル次第」だった"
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

検証用のコードは`experiments/day-077/workflow.py`と`experiments/day-077/approval_gate.py`、生の実行ログは`experiments/day-077/results.md`にすべて残してある。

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

コンテキスト長を16384トークンに増やして解消したが、「リポジトリに大きめのルールファイルがあり、かつローカルモデルのコンテキスト長が小さい」という組み合わせで即詰まる、という挙動は実際に動かすまで気づかなかった。`Agent(..., rules=False)`で無効化もできる。

## つまずいたこと2: `task_type="loop"`は「合格するまで繰り返す」ループではなかった

当初の計画は、reviewer役のエージェントが合格を出すまでdraftを書き直す、という「条件を満たすまで繰り返す」ループを`task_type="loop"`で組むことだった。しかし実装を読むと、これは**CSVファイルの行ごとに同じタスクを繰り返すバッチ処理**のための機能で、`input_file`を渡さないとデフォルトの`tasks.csv`を探しに行って失敗する。

```
Failed to create subtasks for loop task refine_loop_task: [Errno 2] No such file or directory: 'tasks.csv'
```

しかもこのエラーを記録しようとする側にもバグがあり、`TaskOutput`の必須フィールド不足で二重に例外が発生して落ちる。原因のエラーメッセージの代わりに無関係なPydanticのバリデーションエラーが表示されるため、原因特定に時間がかかった。

最終的には「reviewerがpassを出すまでrefineへ戻る」というループは、`task_type="decision"`の自己ループ(条件に応じて自分自身やrefineタスクへ分岐させる)で組み直した。無限ループは`AgentTeam`が内部で持つ`max_iter`(既定10)のサイクルガードで止まるようコード上確認できた。

## つまずいたこと3: ルーティング(decision)はモデルサイズ次第だった

`task_type="decision"`は、内部で`DecisionModel`というPydanticモデルへの構造化出力を要求する。今回使ったローカルサーバーは、生のAPIレベルで確認したところ`response_format: json_schema`をサポートしていない。

```
$ curl .../v1/chat/completions -d '{..., "response_format":{"type":"json_schema", ...}}'
{"error":{"message":"... 'msg': \"Input should be 'text' or 'json_object'\" ..."}}
```

litellmはこれを検知すると、JSONスキーマの説明をプロンプト本文に埋め込んで「この形式で答えて」と頼むフォールバックに切り替わる。**Qwen2.5-1.5B-Instruct**はこの頼み方にうまく応えられず、3回ともスキーマの*定義そのもの*をそっくりそのまま返してきた。

```
{"properties":{"response":{...},"decision":{...}},"required":["response"],"title":"DecisionModel","type":"object"}
```

3回ともバリデーションに失敗し、ルーティングタスクは`failed`のまま、後続の`billing_task` / `technical_task`は一切実行されなかった。同じワークフロー・同じプロンプトのまま**Qwen2.5-3B-Instruct**に差し替えて再実行すると、2回目の試行で正しい形のJSONを返し、ルーティングは成功した。

```
{"response":"technical","decision":"technical"}
```

ルーティング機能自体は動く。だが「ローカルの小さいモデルなら何でも使える」わけではなく、1.5Bクラスでは応えられず3Bクラスでは応えられる、という境界線が実際に手を動かすことで見えた。

## つまずいたこと4: 並列実行のはずが、2つのうち1つしか動かなかった

感情分析(`sentiment_task`)と緊急度分析(`urgency_task`)を、互いに依存関係を持たせずどちらも`async_execution=True`にして`await team.astart()`で起動した。ところが1.5Bモデル・3Bモデルのどちらで試しても、`sentiment_task`だけが`completed`になり、`urgency_task`は最後まで`not started`のままだった。

```
[sentiment_task] status=completed output='angry'
[urgency_task] status=not started output=None
```

タイムアウトを延ばして完走させた3回目の実行でも、結果は同じだった。ルーティングタスクの失敗や完走・未完走とは関係なく毎回`urgency_task`だけが欠落することから、1タスクしか起点として拾っていない設計上の制約である可能性がある。原因を完全には切り分けられなかったので、気になる人は自分の手元でも再現するか確かめてほしい。

## つまずいたこと5: 承認ゲートは「検証できた」とは言えなかった

`praisonaiagents.approval`は、ツール名からリスクレベルを判定する仕組み(`delete_file`=high、`execute_command`=critical など)を備えた、設計自体はしっかりしたAPIだった。`delete_file`という関数をツールとして持つAgentに「このツールでファイルを消して」と頼み、承認/却下を切り替えて2パターン試した。

1.5Bモデルでは、承認・却下どちらの場合も**tool_calls自体が一度も発行されず**、エージェントは「`rm`コマンドの使い方」を説明する文章を返すだけだった。3Bモデルでは、生のAPIに直接同じツール定義を渡すと正しく`tool_calls`が返ることを確認したにもかかわらず、**PraisonAIのAgent経由ではPythonの`delete_file`関数が一度も呼ばれなかった**(関数内にカウンタを仕込んで確認)。承認・却下いずれの場合も、エージェントは「これから削除します」「削除しました」という自然文を返すだけだった。デバッグログを有効にして見ると、`<external_tool_result>...Tool successfully executed...</external_tool_result>`という、**実際には実行されていないツール結果をそれらしく捏造したテキスト**を返すケースまで観測した。

原因は完全には切り分けられなかったが、実用上重要な点が一つ分かった。**ローカルの小型〜中型モデルは、ツールが実際に実行されていなくても「実行済みであるかのような説明文」を生成することがある。** 出力テキストの見た目だけで安全機構が機能したと判断するのは危険だと、実際に手を動かして初めて実感した。

## 完走させてみて分かったこと

タイムアウトを延ばして最後まで完走させたところ、一番印象に残ったのは別の落とし穴だった。3Bモデルによる`review_task`(「返信が合格ならpass、ダメならrevise」の判定)は、内容としては正しく「合格」と判断していたのに(`"response": "...pass"`)、肝心の`"decision"`フィールドには空文字しか入れられず、3回ともバリデーションに失敗した。構造化出力は、モデルが答えを分かっていても、それをスキーマの正しい場所に落とし込めるとは限らない、という問題3とは別の不安定さを見せた。

さらに、この判定が失敗したにもかかわらずワークフローは`refine_task`(書き直し)に進み、そこで返ってきた「改善版の返信」は、このリポジトリ自身のCLAUDE.mdの作業手順を要約した英文だった。しかもこの内容が、ワークフロー全体の最終出力としてそのまま返ってきた。つまり「ネットが頻繁に切れて困っている」というユーザーの問い合わせに対し、システムが最終的に返した答えは、客とは無関係なこのリポジトリの運用ルールの要約だった。構造化出力の不安定さと問題1のコンテキスト汚染が重なると、最終的な成果物の中身が完全に本題からずれてしまう、というのを実例として確認できた。

## まとめ

クラウドAPIキーを一切使わずにPraisonAIを動かすこと自体はできた。単純な分類タスクや、3Bモデルでのルーティング→振り分けまでは狙い通りに動いた。一方で、ルーティング(構造化出力)も関数呼び出しも、モデルのサイズと相性次第で成功したり壊れたりし、ループの出口判定ではモデルが正しく判断していてもスキーマに落とし込めず失敗することがあった。「無料でローカルモデルだけでどこまで試せるか」という当初の問いへの答えは、**「動くには動くが、安全機構の検証を含めてモデル選びが想像以上にシビアで、失敗の仕方も一様ではなかった」**というのが筆者の実感である。

出典・ライセンス:
- PraisonAI: https://github.com/MervinPraison/PraisonAI (MIT)
- Qwen2.5-1.5B-Instruct-GGUF: https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF (Apache-2.0)
- Qwen2.5-3B-Instruct-GGUF: https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF (Apache-2.0)
