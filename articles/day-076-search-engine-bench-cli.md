---
title: "「コーディングエージェントは検索エンジンを作れるか」を測るベンチマークSearch-Engine-Benchをseb-cliで調べてみた"
emoji: "🔍"
type: "tech"
topics: ["ai", "agent", "benchmark", "llm", "oss"]
published: false
---

## 要約

Search-Engine Bench(SEB)は、コーディングエージェントに「検索パイプライン構築」「検索モデルの学習」「RAGシステム構築」という3系統・計47個のコンテナ化タスクを解かせ、公開の検証用データ(開発用)と非公開の保留クエリ(採点用)でスコアリングするベンチマークである([論文](https://huggingface.co/papers/2612.16984)、[コード](https://github.com/VectorSpaceLab/Search-Engine-Bench)はApache-2.0)。筆者はこのベンチマークのCLIツール`seb-cli`を実際にインストールし、タスク一覧・エージェント対応・提出モデル要件などDocker不要な範囲の情報をすべて自分のマシンで取得して確認した。一方で肝心の「エージェントにタスクを実際に解かせる」部分(`seb-cli run`)は、筆者の今回の実行環境でDockerデーモンが起動しておらずローカル検証にエスカレーションした。本記事では自分で実行して得た一次情報と、論文本文が報告している評価結果を区別して書く。

## Search-Engine Benchとは何か

これまでの本チャレンジでは、既製のツールやモデルを「使う」側として検証することが多かった。
Search-Engine Benchが測るのは一段メタな話で、「コーディングエージェントに、検索エンジンという(エージェント自身が動くために使われているような)ソフトウェアそのものを作らせたら、どこまでできるか」である。
論文によれば、タスクはCore Search Pipeline(31個)・Model Training(8個)・Retrieval-Augmented Generation(8個)の3カテゴリ・計47個で構成され、各タスクはコンテナ内で実行される。
各タスクには公開の検証用データ(エージェントが開発に使ってよいもの)と、非公開の保留クエリ(採点専用)があり、エージェントは保留クエリを見ずに実装を作る。
評価は14種類のエージェント構成(プロプライエタリ6種・オープンウェイト8種)・計658回の実行で行われ、最高スコアはClaude CodeでClaude Fable 5.2を使った構成のScore@1 52.7%で、これが唯一50%を超えた構成だったと報告されている。
オープンウェイトモデルは8種全てが30%未満で、最高はDeepSeek V4.1 Flash 1017の27.6%だった。
論文は1モデルをフルパス評価するAPI費用が最大で$1,339.08(GPT-6 Astra・Codex構成)かかったことも報告しており、最高スコアのClaude Fable 5.2構成でも$1,154.29かかっている。

## 実際に手を動かして確認したこと

まず`seb-cli`をインストールした。

```bash
python3 -m venv .venv-seb
.venv-seb/bin/pip install search-engine-bench-cli
```

正常にインストールが完了した。
次にタスク定義本体のリポジトリをcloneし、`--repo`で指定して`seb-cli info`を実行した。

```bash
git clone https://github.com/VectorSpaceLab/Search-Engine-Bench.git
.venv-seb/bin/seb-cli --repo ./Search-Engine-Bench info
```

```
Checkout: ./Search-Engine-Bench
CLI: 0.1.0; checkout: 0.1.0
Tasks: 47; compatible: True
Branch: main; upstream: origin/main
Revision: adb1197c0a711446cff81262d02f05f92a2d08e1; local changes: False; shallow: False
```

タスク数47・CLIとチェックアウトのバージョン互換性ありと表示され、クローン内容の整合性を確認できた。
続けて`seb-cli list --hardware cpu/gpu`でハードウェア要件別のタスク件数を確認した。

```bash
.venv-seb/bin/seb-cli --repo ./Search-Engine-Bench list --hardware cpu --json
.venv-seb/bin/seb-cli --repo ./Search-Engine-Bench list --hardware gpu --json
```

CPUのみ(0 GPU)のタスクが24件、GPU指定(いずれも1 GPU)のタスクが23件だった。
これは事前リサーチで`backlog.md`に記録していた件数と一致し、実測で裏付けが取れた。
個別タスクの例として`tasks/reasoning-query-rewriting/README.md`を読むと、`Compute: 16 CPUs; 32 GiB RAM; 100 GiB storage; 0 GPUs`というCPUのみのタスクでも、採点スクリプト(`tests/rewardkit_deepseek.py`)の中でDeepSeekベースのjudgeモデル呼び出しが組み込まれていることが分かった。
つまり「CPUのみのタスク」であっても、採点側で追加のAPI呼び出しが発生するタスクが存在する。

Docker不要なサブコマンドとして`seb-cli agents`と`seb-cli submission-models`も実行した。

```bash
.venv-seb/bin/seb-cli agents
.venv-seb/bin/seb-cli submission-models
```

`agents`の出力では`claude-code`が`openrouter, direct, native`の3モードに対応しており、`native`モードでは既存のClaude Codeサブスクリプションをコーディングエージェント役にできる設計であることを確認した。
一方`submission-models`の出力には`OPENROUTER_API_KEY: REQUIRED fixed 47-model shared allowlist`と明記されており、提出した埋め込み・リランクモデルを使う採点パイプラインは、タスクの種類を問わずOpenRouterの有料APIキーを要求する設計であることも確認した。
つまりコーディングエージェント自体は`native`ルートで無料枠内に収められる可能性があっても、採点パイプラインの方は別の有料APIキーに依存している。

## 試せなかったこと: タスクを実際に解かせる部分

`seb-cli doctor`(Docker接続確認)と`seb-cli run`は、筆者の今回の実行環境ではDockerデーモンが起動しておらず実行できなかった。

```bash
$ seb-cli --repo ./Search-Engine-Bench doctor
Error: Docker check failed (info --format {{json .}}). Start Docker Engine and check your socket permissions with docker info.
```

[Quick start](https://github.com/VectorSpaceLab/Search-Engine-Bench/blob/main/docs/evaluation/quickstart.md)と[network policy](https://github.com/VectorSpaceLab/Search-Engine-Bench/blob/main/docs/evaluation/network.md)を読むと、SEBは47タスク全てでコンテナ内実行を前提とした設計であり、CPUのみのタスクであってもDockerなしでは実行できない。
この部分はローカル環境での再検証が必要であり、再現手順は`experiments/day-076/README.md`にまとめた。

なお、仮にDockerが使える環境であっても、前述の通り採点パイプラインがタスクを問わずOpenRouterの有料APIキーを要求する設計であるため、本チャレンジの「有料APIキー必須の候補を選ばない」という方針の範囲内で`seb-cli run`まで完結させられるかどうかは、別途ローカルで確認する必要がある。

## まとめ

Search-Engine Benchは「コーディングエージェントに検索エンジンそのものを作らせる」という一段メタな切り口のベンチマークで、47タスクをCPUのみ24件・GPU指定23件に実測で確認できた。
CLIのインストールからタスク一覧・エージェント対応・提出モデル要件の確認までは問題なく実行でき、`reasoning-query-rewriting`のようなCPUのみのタスクでも採点側に追加のAPI呼び出しが組み込まれていることも読み取れた。
一方でタスクを実際に解かせる`seb-cli run`はDockerデーモンが必要で、今回の実行環境では確認できなかった。
論文自体は、最高スコアでも52.7%・オープンウェイトモデルは全て30%未満という結果を報告しており、「動くコードは書けても、タスク固有の設計判断や未知クエリへの汎化には今のエージェントはまだ苦戦している」という見立てを裏付けている。

## 出典・ライセンス

- コード: https://github.com/VectorSpaceLab/Search-Engine-Bench (Apache License 2.0)
- 論文: https://huggingface.co/papers/2612.16984 「Can Coding Agents Build Search Engines?」
- 検証したチェックアウトのリビジョン: `adb1197c0a711446cff81262d02f05f92a2d08e1`
