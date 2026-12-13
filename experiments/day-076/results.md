# Day 076 検証結果 — Search-Engine-Bench(ベンチマークCLIの調査)

## 検証したもの

- リポジトリ: https://github.com/VectorSpaceLab/Search-Engine-Bench (`seb-cli` / Harbor採用)
- 論文: https://huggingface.co/papers/2612.16984 「Can Coding Agents Build Search Engines?」(2026-12-11 Hugging Face Daily Papers掲載)
- ライセンス: `LICENSE` を確認。Apache License 2.0。

## 実行環境の確認(今回のRoutine実行環境)

```
$ which docker && docker info
Client: Docker Engine - Community
Server:
failed to connect to the docker API at unix:///var/run/docker.sock: dial unix /var/run/docker.sock: connect: no such file or directory
```

`docker` CLIバイナリ自体は入っているが、Dockerデーモンが起動していない。
`seb-cli`のタスク実行(`seb-cli run`)はローカルのrootful Dockerを前提としており、
全47タスクでDockerコンテナ内実行が必須([Quick start](https://github.com/VectorSpaceLab/Search-Engine-Bench/blob/main/docs/evaluation/quickstart.md)、
[network policy](https://github.com/VectorSpaceLab/Search-Engine-Bench/blob/main/docs/evaluation/network.md)に明記)。
これはツール側の設計上の前提(CPUタスクであってもDockerコンテナを使う)であり、
GPU有無やオフラインタスクかどうかとは無関係に、本Routineのクラウド実行環境でDockerデーモンが
使えないこと自体が障害になっている。**→ Routine環境の制約により未検証、ローカル検証待ち。**
(詳細なエラー出力はこの1行のみで十分という方針のため、上記のdocker info出力のみ記録し、以降のログは残さない。)

## 実際に手を動かして確認できたこと(CPUのみ・Dockerデーモン不要な範囲)

`pip install search-engine-bench-cli` はこのRoutine環境で問題なく完了し、
`seb-cli`自体(タスク一覧表示・リポジトリ情報表示・エージェント対応表示など、Docker不要なサブコマンド)は動作した。
以下はすべて実際にコマンドを実行して得た生の出力。

```
$ python3 -m venv /tmp/seb-venv && /tmp/seb-venv/bin/pip install search-engine-bench-cli
(正常終了)

$ git clone https://github.com/VectorSpaceLab/Search-Engine-Bench.git
(正常終了。コミット adb1197c0a711446cff81262d02f05f92a2d08e1)

$ seb-cli --repo <checkout> info
Checkout: <checkout>
CLI: 0.1.0; checkout: 0.1.0
Tasks: 47; compatible: True
Branch: main; upstream: origin/main
Revision: adb1197c0a711446cff81262d02f05f92a2d08e1; local changes: False; shallow: False

$ seb-cli --repo <checkout> list --hardware cpu --json | wc -l(相当)
→ 24件 (0 GPU指定のタスク)

$ seb-cli --repo <checkout> list --hardware gpu --json | wc -l(相当)
→ 23件 (1 GPU指定のタスク)

$ seb-cli --repo <checkout> doctor
Error: Docker check failed (info --format {{json .}}). Start Docker Engine and check your socket permissions with docker info.
```

`seb-cli list`(Docker不要)で得られる47タスクの内訳は、`backlog.md`に事前リサーチで記録していた
「47タスク中24がCPUのみ・23がGPU」という数値と一致した(実測で確認できた)。

個別タスクの例として`tasks/reasoning-query-rewriting/README.md`を確認したところ、
`Compute: 16 CPUs; 32 GiB RAM; 100 GiB storage; 0 GPUs` という表記があり、
CPUのみのタスクでも採点(`tests/rewardkit_deepseek.py`)にDeepSeekベースの judge モデル呼び出しが
含まれているなど、タスクによって追加のAPI呼び出し(=追加のAPIキー)が必要になりうることも確認した。

`seb-cli agents`(Docker不要)では`claude-code`が`openrouter, direct, native`の3モードに対応しており、
`native`モードを使えばClaude Codeの既存サブスクリプションをコーディングエージェント役として使える
設計になっていることを確認した。一方`seb-cli submission-models`(Docker不要)の出力では
`OPENROUTER_API_KEY: REQUIRED fixed 47-model shared allowlist`と明記されており、
提出(埋め込み・リランクなど)側の採点にはタスクの種類を問わずOpenRouterの有料APIキーが
要求される設計であることも確認した。これは本チャレンジの方針(有料APIキー必須の候補を選ばない)に
反するため、仮にDockerが使える環境であっても、`seb-cli run`による実際のタスク実行(採点含む)は
別途ローカルでOpenRouterキーを用意した上でなければ完結しない。

## 結論・スコープ判断

- Dockerデーモンが使えないため、`seb-cli run`による実際のタスク実行(検索パイプライン構築・RAG構築等)は
  このRoutine環境では一切できない。→ ローカル検証にエスカレーション。
- Docker問題を除いても、採点パイプラインはタスクを問わずOpenRouterの有料APIキーを要求する設計であり、
  「有料APIキー必須の候補を選ばない」方針と単純には噛み合わない(すでに`today.md`で想定されていた論点)。
- そのため今回は「ベンチマークの設計・タスク構成・論文の報告結果を、実際にCLIを動かして確認できた
  一次情報とあわせて要約する」という記事スコープに縮小した。**エージェントにタスクを実際に解かせる
  検証(seb-cli run)は行っていない。**この記事で「動いた」と書いているのは、あくまで
  `pip install` / `seb-cli info` / `seb-cli list` / `seb-cli doctor` / `seb-cli agents` /
  `seb-cli submission-models` といったCLIの導入・情報表示コマンドのみである。

## 論文(HF Daily Papers掲載版)から読んだ一次情報

- カテゴリ: Core Search Pipeline 31タスク・Model Training 8タスク・Retrieval-Augmented Generation 8タスク(計47)。
- 評価: 14エージェント構成(プロプライエタリ6種・オープンウェイト8種)で計658回の実行。
- 最高スコア: Claude Code経由のClaude Fable 5.2がScore@1 52.7%で唯一50%を超えた。
- オープンウェイトモデル: 8種全てが30%未満。最高はDeepSeek V4.1 Flash 1017の27.6%。
- コスト: 1モデルをフルパス評価するAPI費用は最大$1,339.08(GPT-6 Astra / Codex構成)。
  最高スコアのClaude Fable 5.2構成は$1,154.29。
- 出典: https://huggingface.co/papers/2612.16984

## ライセンス

`Search-Engine-Bench`リポジトリは Apache License 2.0(`LICENSE`ファイルで確認)。
本記事ではコードの転載は行わず、CLIの出力結果(自分で実行したコマンドの生ログ)と
論文本文の数値の要約のみを用いている。
