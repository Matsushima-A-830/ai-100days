---
title: "検索エンジンを作らせるベンチマークSearch-Engine-Benchを、ローカルLLMで解かせてみた"
emoji: "🔍"
type: "tech"
topics: ["ai", "agent", "benchmark", "llm", "ollama"]
published: false
---

## 要約

Search-Engine Bench(SEB)は、コーディングエージェントに「検索パイプライン構築」「検索モデルの学習」「RAGシステム構築」という3系統・計47個のコンテナ化タスクを解かせて採点するベンチマークである([論文](https://huggingface.co/papers/2612.16984)、[コード](https://github.com/VectorSpaceLab/Search-Engine-Bench)はApache-2.0)。
筆者はCLIツール`seb-cli`を実際に動かし、CPUのみのタスク24件それぞれがどの認証情報を必要とするかを`--dry-run`で洗い出した。
その結果、RustでBM25検索エンジンを一から作らせる`rust-bm25-search`は、採点にLLMもAPIキーも使わず、有料APIキーなしで最後まで回せることが分かった。
そこでこのタスクを、手元のGPU(16GB)に載るローカルLLM(Ollamaのgemma4 e4b)をエージェントにして、WSL2上で実際に解かせた。
WSL2ではベンチマークの通信制御用ゲートウェイがそのままでは起動せず、Harborの最新版では採点が失敗するなど、動かすまでにいくつか回避が必要だった。
動かした結果、エージェントは2時間の枠のうち2分46秒で自分から作業を打ち切り、ファイルを一度も編集できないままスコア0.0で終わった。

## Search-Engine Benchとは何か

Search-Engine Benchが測るのは、「コーディングエージェントに検索エンジンというソフトウェアそのものを作らせたら、どこまでできるか」である。
論文によれば、タスクはCore Search Pipeline(31個)・Model Training(8個)・Retrieval-Augmented Generation(8個)の3カテゴリ・計47個で構成され、各タスクはコンテナ内で実行される。
各タスクには公開の検証用データ(エージェントが開発に使ってよいもの)と、非公開の保留クエリ(採点専用)があり、エージェントは保留クエリを見ずに実装を作る。
評価は14種類のエージェント構成(プロプライエタリ6種・オープンウェイト8種)・計658回の実行で行われ、最高スコアはClaude CodeでClaude Fable 5.2を使った構成のScore@1 52.7%で、これが唯一50%を超えた構成だったと報告されている。
オープンウェイトモデルは8種全てが30%未満で、最高はDeepSeek V4.1 Flash 1017の27.6%だった。
論文は1モデルをフルパス評価するAPI費用が最大で$1,339.08(GPT-6 Astra・Codex構成)かかったことも報告しており、最高スコアのClaude Fable 5.2構成でも$1,154.29かかっている。

## seb-cliでタスク構成を確認する

検証環境はWindows 11のWSL2(Docker Engine 29.10.0、16論理コア、メモリ約30GB、RTX 5060 Ti 16GB)である。
まず`seb-cli`をインストールし、タスク定義本体のリポジトリをcloneした。

```bash
python3 -m venv .venv-seb
.venv-seb/bin/pip install search-engine-bench-cli
git clone https://github.com/VectorSpaceLab/Search-Engine-Bench.git
export SEB_REPO=$(pwd)/Search-Engine-Bench
.venv-seb/bin/seb-cli --repo "$SEB_REPO" info
```

```
CLI: 0.1.0; checkout: 0.1.0
Tasks: 47; compatible: True
Branch: main; upstream: origin/main
Revision: adb1197c0a711446cff81262d02f05f92a2d08e1; local changes: False; shallow: False
```

`seb-cli list --hardware cpu`と`--hardware gpu`で数えると、CPUのみのタスクが24件、GPU指定のタスクが23件だった。
Docker環境のチェックも通った。

```bash
$ .venv-seb/bin/seb-cli --repo "$SEB_REPO" doctor
checkout: .../Search-Engine-Bench
docker: 29.10.0
logical_cpus: 16
available_memory_gib: 25.7
```

## どのタスクなら有料APIキーなしで回せるか

`seb-cli submission-models`を実行すると、次のような表示が出る。

```
OPENROUTER_API_KEY: REQUIRED fixed 47-model shared allowlist (4 generation, 35 embedding, 8 rerank).
```

一見すると「全タスクでOpenRouterの有料キーが必須」と読めるが、これは「このキーを使う場合は、固定の47モデル許可リストを設定することが必須」という意味だった。
実際にどの認証情報が必要かはタスクごとに違うので、CPUのみの24タスク全てについて`seb-cli run ... --dry-run`を実行し、出力の`credentials`欄を集計した。

| 必須の認証情報 | タスク数 |
|---|---|
| エージェント用のみ | 2(`rust-bm25-search`、`code-context-retrieval`) |
| エージェント用 + 採点用LLM judge(既定はOpenRouter上のDeepSeek) | 18 |
| 上記 + 回答の同値判定用judge | 3 |
| 上記 + `OPENROUTER_API_KEY` | 1(`icsi-meeting-memory`) |

24件中22件は、採点にLLM judgeを使うためOpenRouterなどのキーが要る。
一方`rust-bm25-search`は、エージェント用の認証情報だけで採点まで完結する。
Claude Codeのサブスクリプションをエージェントにする公式手順(`--agent-config`でOAuthトークンを渡す)でdry-runすると、必須の認証情報は`AGENT_CLAUDE_CODE_OAUTH_TOKEN`の1つだけになった。

`rust-bm25-search`は、MS MARCO Passage v1の884万件の文書から、Rustで転置インデックスとBM25検索を一から作らせるタスクである。
Tantivy・Luceneなどの既存の検索エンジンは使用禁止で、採点側はPyserini(BM25の参照実装)と同条件で索引を作り、6,980件のdevクエリでMRR@10・検索時間・索引サイズを比べる。
MRR@10がPyseriniの値(厳密に`3236243/17589600`)に届かなければ0点という厳しい条件だが、採点はすべて機械的に行われる。
作者が残している計測記録では、参照側の索引構築は約90〜110秒、dev 6,980クエリの検索は約28秒で、タスク定義の採点上限26時間は上限値にすぎない。

## ローカルLLMをエージェントにして動かすまで

エージェントには、OpenAI互換のエンドポイントを指定できるCodexの`direct`ルートを使い、接続先をホストで動いているOllamaにした。
モデルは16GBのGPUに載るものとして、手元にあったqwen2.5:14b-instructとgemma4:e4bを試した。
動かすまでに当たった問題と対処を順に書く。

### 接続先はIPアドレスではなくホスト名で書く

最初に`AGENT_OPENAI_BASE_URL=http://172.17.0.1:11434/v1`とIPアドレスで書くと、dry-runの時点で弾かれた。

```
run_task.py: error: Restricted egress supports only lowercase exact DNS hosts (no IP/CIDR/wildcards)
```

SEBはタスクコンテナの通信を専用のゲートウェイ経由に限定しており、許可先はホスト名で指定する必要がある。
ただしLinux版Dockerでは`host.docker.internal`は既定では名前解決されない。
ゲートウェイが使うDNSサーバーは`CONTAINER_DNS`で差し替えられるので、`host.docker.internal`だけを`172.17.0.1`と答え、それ以外は通常のリゾルバに転送する小さなDNSコンテナを`172.17.0.1:53`に立てた。
Ollamaはsystemdの既定で`127.0.0.1`でしか待ち受けていないため、`172.17.0.1:11434`から`127.0.0.1:11434`への中継も起動した。

```
AGENT_OPENAI_BASE_URL=http://host.docker.internal:11434/v1
AGENT_OPENAI_API_KEY=ollama
CONTAINER_DNS=172.17.0.1
```

### WSL2ではゲートウェイが起動しない

`seb-cli run`を実行すると、エージェントが動く前にゲートウェイのコンテナが終了した。

```
subprocess.CalledProcessError: Command '['nft', '-f', '-']' returned non-zero exit status 1.
```

ゲートウェイは起動時にnftablesのルールを入れており、その中の`fib daddr type local`という条件がIPv4/IPv6共通の`inet`テーブルに書かれている。
WSL2のカーネル設定を見ると`# CONFIG_NFT_FIB_IPV6 is not set`となっており、ゲートウェイのイメージ内で同じルールを試すと`inet`テーブルでは`Error: Could not process rule: No such file or directory`になり、IPv4専用の`ip`テーブルでは通った。
公式ドキュメントのサポート対象は「ネイティブのLinux」で、WSL2はそこに含まれていない。
ここでは該当の2行を、宛先がループバック(`oifname "lo"`と`ip daddr 127.0.0.0/8`)かどうかで判定する書き方に置き換えた派生イメージを作り、`EGRESS_IMAGE`で差し替えた。
ベンチマークの隔離の仕組みに手を入れているので、以降の結果は公式条件とは異なる非公式な実行である。

### Harborの最新版では採点が失敗する

ゲートウェイが動くと、今度は採点の段階で止まった。

```
harbor.verifier.verifier.DownloadVerifierDirError: Failed to download verifier directory from environment
```

採点コマンドの出力は`bash: line 1: /logs/verifier/test-stdout.txt: No such file or directory`だった。
pipが入れたタスク実行基盤Harborは最新の0.28.0で、採点コンテナで`/logs/verifier`を作るコマンドが、まだ存在しない作業ディレクトリ`/app/submission`に移動しようとして失敗していた。

```
OCI runtime exec failed: exec failed: unable to start container process: chdir to cwd ("/app/submission") set in config.json failed: no such file or directory
```

SEBの`pyproject.toml`は`harbor>=0.22.0`としか指定していないが、ドキュメントが前提にしているのは0.22と0.23である。
`harbor==0.23.0`に固定すると、採点が最後まで通った。

### Ollamaの既定コンテキスト長ではプロンプトが切れる

qwen2.5 14Bで最初に動かしたとき、Ollamaのログに次の警告が出ていた。

```
msg="truncating input prompt" limit=2050 prompt=5406 keep=4 new=2050
```

Ollamaの既定のコンテキスト長は4096で、Codexが送る約5,400トークンの指示文が切り詰められていた。
`num_ctx`を広げたモデル(qwen2.5 14Bは24,576、gemma4 e4bは32,768)を作り直し、qwen2.5 14Bの24k版はGPUに12.9GBで収まった。

## 小型モデルは作業を始められなかった

エージェントの制限時間を300秒に縮めた確認で、2つのモデルの挙動は次のようになった。

| モデル | ツール呼び出し | 終了までの時間 | 提出物 |
|---|---|---|---|
| qwen2.5 14B(num_ctx 24,576) | 0回 | 約2分 | 雛形のまま |
| gemma4 e4b(num_ctx 32,768) | 2回 | 約2分 | 雛形のまま |

qwen2.5 14Bは、BM25の実装方針を説明する文章を1つ返しただけで終了した。
`/v1/responses`にツールを1つだけ渡す単体の確認では、どちらのモデルも`function_call shell {"command":"ls"}`を返したので、ツール呼び出し自体はできる。
Codexの長い指示文と多数のツールを渡されたときに、作業に取りかかれるかどうかで差が出ていた。

ツールを使い始めたgemma4 e4bで、エージェントの制限時間を2時間(公式は3時間)にして本番を実行した。

```bash
$ .venv-seb/bin/seb-cli --repo "$SEB_REPO" run rust-bm25-search \
    --agent codex --provider direct --model gemma4-e4b-32k --reasoning-effort default --yes
...
rust-bm25-search: completed; output: .../jobs/main-gemma4-2h/rust-bm25-search
```

| 項目 | 値 |
|---|---|
| エージェントの実行時間 | 2分46秒(2時間の枠のうち) |
| 実行したコマンド | 17個 |
| トークン | 入力288,334 / 出力12,306 |
| 採点の所要時間 | 約40秒 |
| reward | 0.0 |

```json
{
  "status": "invalid_submission",
  "reward": 0.0,
  "error": "index exited with status 2"
}
```

エージェントのログを追うと、何が起きたかがはっきり分かる。
最初に`ls -F`・`cat Cargo.toml`・`cat src/main.rs`で状況を把握するところまでは正しかった。
その後ファイル編集のために`apply_patch`を8回呼んだが、引数の渡し方が誤っていて8回とも同じエラーで失敗した。

```
$ apply_patch --file src/main.rs --patch "@@ -1,7 +1,11 @@\nfn main() {\n ..."
Error: apply_patch accepts exactly one argument.
```

モデルは推論の中でこれを「環境が大きな変更を妨げている」と解釈し、書き方を変えないままパッチを小さくしたり大きくしたりして試し続けた。
途中で`gzip -dc /task/data/corpus.jsonl.gz | head -n 2`を実行してコーパスの形式(`docid`・`title`・`text`)は正しく確認している。
最後に`cargo build`を試したが、`cargo: command not found`(exit 127)で終わった。

```
$ cargo build --release --offline --locked --bin bm25-search -j 4
/bin/bash: line 1: cargo: command not found
```

タスク環境のイメージには`/opt/rust/bin/cargo`があり、環境説明のドキュメントにも「Rust 1.85.1 and Cargo are installed at `/opt/rust`」と書かれている。
Codexがコマンドを`bash -lc`(ログインシェル)で実行するため`PATH`が初期化されて`/opt/rust/bin`が外れており、フルパスで呼べば回避できる状況だった。
gemma4 e4bはそこに気づかず、「I have laid out the full implementation in `src/main.rs`」という最終メッセージを書いて作業を終えた。
実際には`src/main.rs`は雛形のままで、一度も変更されていなかった。

## まとめ

Search-Engine Benchは「コーディングエージェントに検索エンジンそのものを作らせる」ベンチマークで、47タスク中CPUのみのタスクが24件あった。
`submission-models`の表示とは裏腹に、24件中`rust-bm25-search`など2件はエージェント用の認証情報だけで回せ、特に`rust-bm25-search`の採点はLLMを使わない機械的なもので、今回の実行では約40秒で終わった。
WSL2で動かすには、ゲートウェイのnftルールの書き換えとHarbor 0.23.0への固定が必要だった。
16GBのGPUに載る小型のローカルLLMをCodex経由でエージェントにすると、ファイル編集ツールの使い方を誤ったまま立て直せず、2分46秒で「実装した」と報告して終了し、スコアは0.0だった。
論文が報告する「最高でも52.7%、オープンウェイトモデルは全て30%未満」という数字の手前に、そもそもツールを正しく使い続けられるかという段差があることを手元で確かめられた。

## 出典・ライセンス

- コード: https://github.com/VectorSpaceLab/Search-Engine-Bench (Apache License 2.0)
- 論文: https://huggingface.co/papers/2612.16984 「Can Coding Agents Build Search Engines?」
- 検証したチェックアウトのリビジョン: `adb1197c0a711446cff81262d02f05f92a2d08e1`
- 実行ログ・ゲートウェイの修正差分などは検証リポジトリの`experiments/day-076/`に置いた。
