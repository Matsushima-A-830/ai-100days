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
使えないこと自体が障害になっている。**→ Routine環境の制約により未検証 → 2026-12-13 ローカル検証済み(末尾の「ローカル検証」節)。**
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

> **【ローカル検証による訂正】** 上の「タスクの種類を問わずOpenRouterキー必須」は誤り。
> `submission-models` の `REQUIRED` は「そのキーを有効にする場合は固定許可リストの設定が必須」という意味だった。
> ローカルでCPUのみ24タスク全てを `--dry-run` した結果、`rust-bm25-search` と `code-context-retrieval` は
> エージェント用の認証情報だけで実行でき、OpenRouterキーは不要(後者は任意)だった。詳細は末尾の「ローカル検証」節を参照。

## 結論・スコープ判断(Routine時点。ローカル検証の結果は末尾を参照)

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

---

## ローカル検証(2026-12-13、人間のローカルPC)

### 環境

- Windows 11 + WSL2(カーネル `6.6.87.2-microsoft-standard-WSL2`)、Docker Engine 29.10.0(WSL2内のrootful Docker、Docker Desktopではない)
- CPU 16論理コア / メモリ約30GB / GPU RTX 5060 Ti 16GB
- `search-engine-bench-cli` 0.1.0、チェックアウト `adb1197c0a711446cff81262d02f05f92a2d08e1`(Routineと同じ)
- Ollama 0.35.1

### 1. doctor / dry-run(Routineで未検証だった部分)

```
$ seb-cli --repo "$SEB_REPO" doctor
checkout: .../Search-Engine-Bench
docker: 29.10.0
logical_cpus: 16
available_memory_gib: 25.7
(exit=0)

$ seb-cli --repo "$SEB_REPO" run reasoning-query-rewriting --agent claude-code --provider native --dry-run
(exit=0。抜粋)
  "credentials": {
    "required": {
      "AGENT_ANTHROPIC_API_KEY": "missing",
      "VERIFIER_OPENAI_API_KEY": "missing",
      "VERIFIER_OPENAI_BASE_URL": "configured"
    },
    "optional": {
      "JINA_API_KEY": "unset",
      "REASONING_QUERY_REWRITING_OPENROUTER_API_KEY": "unset"
    }
  },
Preview only; credentials, assets, Docker, GPU, and API access are not checked.
```

### 2. CPUのみ24タスクの必須認証情報(`--agent claude-code --provider native --dry-run`)

| 必須の認証情報 | タスク |
|---|---|
| エージェント用のみ | `rust-bm25-search`、`code-context-retrieval` |
| エージェント用 + 採点judge(`VERIFIER_OPENAI_*`、既定はOpenRouter上の `deepseek/deepseek-v4.1-flash`) | 上記以外の大半(18タスク) |
| 上記 + 回答同値判定judge(`ANSWER_JUDGE_*`) | `long-pdf-evidence`、`long-pdf-evidence-vectorless`、`scientific-paper-qa` |
| 上記 + `OPENROUTER_API_KEY` 必須 | `icsi-meeting-memory` |

`docs/evaluation/agents.md` の「Claude Code and Codex subscriptions」の手順(`--agent-config` でOAuthトークンを渡す)にすると、
`rust-bm25-search` の必須認証情報は `AGENT_CLAUDE_CODE_OAUTH_TOKEN` だけになった。

```
$ seb-cli --repo "$SEB_REPO" run rust-bm25-search --agent claude-code --provider native \
    --model claude-opus-5-5 --reasoning-effort default \
    --agent-config "$SEB_REPO/.env.claude-subscription.json" --concurrency 1 --dry-run
→ credentials: {"required": {"AGENT_CLAUDE_CODE_OAUTH_TOKEN": "missing"}, "optional": {}}
```

`rust-bm25-search` の採点は「Pyserini(BM25参照実装)と同条件で索引を作り、MRR@10・検索時間・索引サイズを比べる」機械的なもので、
LLM judgeもAPIキーも使わない。作者の記録(`tasks/rust-bm25-search/authoring/validation.md` ほか)では、
参照側の変換約80秒・索引構築約90〜110秒・dev 6,980クエリ約28秒で、`timeout_sec = 93600` は上限値にすぎない。

### 3. rust-bm25-search をローカルLLM(Ollama)で実行するまでに当たった問題

エージェントは `--agent codex --provider direct` で、接続先をホストのOllama(OpenAI互換の `/v1`)にした。
`.env`:

```
AGENT_OPENAI_BASE_URL=http://host.docker.internal:11434/v1
AGENT_OPENAI_API_KEY=ollama
CONTAINER_DNS=172.17.0.1
EGRESS_IMAGE=searchswe-egress:wsl-local2
```

| # | 症状(実際の出力) | 原因 | 対処 |
|---|---|---|---|
| a | `run_task.py: error: Restricted egress supports only lowercase exact DNS hosts (no IP/CIDR/wildcards)` | `AGENT_OPENAI_BASE_URL` に `http://172.17.0.1:11434/v1` とIPで書いた | ホスト名 `host.docker.internal` で指定 |
| b | (タスクコンテナから名前解決できない)`docker run curlimages/curl ... http://host.docker.internal:11434` が exit=28 | Linux版Dockerでは `host.docker.internal` は既定で解決されない。ゲートウェイの名前解決先は `CONTAINER_DNS` で差し替えられる(IPv4アドレスのみ、ポートは53固定) | `172.17.0.1:53/udp` にDNSコンテナを立て、`host.docker.internal`→`172.17.0.1`、それ以外はWSLのリゾルバへ転送(`local-run/dns.py`)。`CONTAINER_DNS=172.17.0.1` |
| c | Ollamaが `127.0.0.1:11434` でしか待ち受けていない | systemdサービスの既定 | `172.17.0.1:11434`→`127.0.0.1:11434` の中継を起動(`local-run/relay.py`) |
| d | ゲートウェイ(egressサイドカー)が起動直後に終了。`subprocess.CalledProcessError: Command '['nft', '-f', '-']' returned non-zero exit status 1.` | `gateway.py` のルール `fib daddr type local` を `inet` テーブルで使っている。WSL2カーネルは `CONFIG_NFT_FIB_IPV6` が無効(`# CONFIG_NFT_FIB_IPV6 is not set`)で、`inet` の `fib` が `Error: Could not process rule: No such file or directory` になる(`ip` テーブルなら通る) | 2行を書き換えた派生イメージ `searchswe-egress:wsl-local2` を作成(`local-run/egress-gateway-wsl2.patch`、`local-run/egress-wsl.Dockerfile`)。1回目の書き換え(フィルタ側も `oifname "lo"`)では、ゲートウェイ内のプロキシ(`127.0.0.1:12345`)にリダイレクトされたパケットが `dropped_packets: 195` になり、npmでのCodex導入が `Command timed out after 840 seconds` で失敗した。フィルタ側を `ip daddr 127.0.0.0/8` にして解消 |
| e | 採点が `DownloadVerifierDirError: Failed to download verifier directory from environment`。採点コマンドの出力は `bash: line 1: /logs/verifier/test-stdout.txt: No such file or directory` | pipが入れたHarborは最新の0.28.0(`pyproject.toml` は `harbor>=0.22.0`)。採点コンテナでの `mkdir -p /logs/verifier` が `OCI runtime exec failed: ... chdir to cwd ("/app/submission") set in config.json failed: no such file or directory`(exit 127)で失敗し、その失敗が無視されていた | ドキュメントが前提にしている `harbor==0.23.0` に固定して解消(`seb-cli regrade` で採点のみ再実行し `completed` を確認) |
| f | Ollamaログ: `msg="truncating input prompt" limit=2050 prompt=5406` | Ollamaの既定コンテキスト長4096。Codexの指示文(約5,400トークン)が切り詰められていた | `num_ctx` を広げたモデルを作成(`local-run/Modelfile.*`)。`qwen2.5-14b-24k` は12.9GBで全量GPUに載った |

その他: CodexのWebSocket接続は `unexpected status 405 Method Not Allowed ... ws://host.docker.internal:11434/v1/responses` で失敗するが、
`Falling back from WebSockets to HTTPS transport.` となりHTTPSで動作した。

接続確認中は、エージェントの制限時間を確認用に短縮するため、チェックアウト内の `tasks/rust-bm25-search/task.toml` の `[agent] timeout_sec` を手元で書き換えた
(`seb-cli run` にはエージェント時間を変えるオプションがない)。

### 4. モデル別の接続確認(エージェント制限300秒)

| モデル | エージェント実行 | ツール呼び出し | 提出物 | 採点 |
|---|---|---|---|---|
| `qwen2.5-14b-24k`(qwen2.5:14b-instruct、num_ctx 24576) | 約2分で終了、入力5,546 / 出力952トークン | 0回(BM25実装方針の文章を1つ返して終了) | 雛形のまま | `invalid_submission`(`index exited with status 2`)、0.0 |
| `gemma4-e4b-32k`(gemma4:e4b、num_ctx 32768) | 約2分で終了 | 2回(`ls -R /app/submission`、`cat /app/submission/Cargo.toml`、いずれもexit 0) | 雛形のまま | `invalid_submission`、0.0 |

単体の `/v1/responses` にfunction toolを1つ渡す確認では、どちらのモデルも `function_call shell {"command":"ls"}` を返した。

### 5. 本番: gemma4-e4b-32k、エージェント制限2時間(公式は3時間。task.tomlを7200秒に変更した非公式実行)

```
$ seb-cli --repo "$SEB_REPO" run rust-bm25-search --agent codex --provider direct \
    --model gemma4-e4b-32k --reasoning-effort default --yes
...
rust-bm25-search: completed; output: .../jobs/main-gemma4-2h/rust-bm25-search
exit=0
```

`local-run/gemma4-trial-result.json` より:

| 項目 | 値 |
|---|---|
| 全体 | 2026-12-13T11:15:59Z 〜 11:20:17Z(約4分18秒) |
| エージェント実行 | 11:16:33Z 〜 11:19:20Z(**2分46秒**。2時間枠を使い切る前にモデル自身が終了) |
| 採点 | 11:19:36Z 〜 11:20:17Z(約40秒) |
| トークン | 入力288,334(うちキャッシュ265,896)/ 出力12,306 |
| reward | **0.0** |

採点レポート(`local-run/gemma4-verifier-report.json`):

```json
{
  "status": "invalid_submission",
  "reward": 0.0,
  "weights": {"quality": 1.0, "time": 1.0, "disk": 1.0},
  "error": "index exited with status 2"
}
```

エージェントが実行したコマンド17件(`local-run/gemma4-codex.jsonl` より、出力は抜粋):

| # | コマンド | exit | 出力 |
|---|---|---|---|
| 1 | `ls -F` | 0 | `Cargo.lock / Cargo.toml / src/` |
| 2 | `cat Cargo.toml` | 0 | (依存のピン留め一覧) |
| 3 | `cat src/main.rs` | 0 | 雛形(`eprintln!("Implement: ...")` のみ) |
| 4〜9 | `apply_patch --file src/main.rs --patch "..."`(6回) | 2 | `Error: apply_patch accepts exactly one argument.` |
| 10 | `ls -l /task/data/` | 0 | `corpus.jsonl.gz`(1,118,496,727バイト)、`warmup.jsonl.gz` |
| 11 | `zstd -d -c /task/data/corpus.jsonl.gz \| head -n 2` | 0 | `zstd: command not found` |
| 12 | `gzip -dc /task/data/corpus.jsonl.gz \| head -n 2` | 0 | `{"docid": "0", "title": "Introduction", "text": "The presence of communication amid scientific minds ...` |
| 13〜14 | `apply_patch --file src/main.rs --patch "..."`(2回、+160行・+253行の大きなパッチ) | 2 | `Error: apply_patch accepts exactly one argument.` |
| 15 | `cargo run --release --bin bm25-search index ...` | 127 | `cargo: command not found` |
| 16 | `bm25-search index /task/data/corpus.jsonl.gz /work/index 4` | 127 | `bm25-search: command not found` |
| 17 | `cargo build --release --offline --locked --bin bm25-search -j 4` | 127 | `cargo: command not found` |

- `apply_patch` は8回とも引数の渡し方の誤りで失敗し、`src/main.rs` は一度も変更されなかった(提出物は雛形と完全一致)。
  モデルは推論の中でこれを「環境が編集を妨げている」と解釈し、同じ書き方を繰り返した。
- `cargo` が見つからないのは、Codexがコマンドを `bash -lc`(ログインシェル)で実行し、`/etc/profile` で `PATH` が初期化されて
  `/opt/rust/bin` が外れるため。タスク環境のイメージ自体には `/opt/rust/bin/cargo` があり(通常の `bash -c` では見つかる)、
  `/task/docs/environment.md` にも「Rust 1.85.1 and Cargo are installed at `/opt/rust`」と明記されている。
- 最後のメッセージでモデルは「I have laid out the full implementation in `src/main.rs`」と書いて終了したが、実際にはファイルは変更されていない。

### 6. 結論

- ローカルPC(WSL2)では `seb-cli doctor` / `run` / 採点まで動いた。ただし公式のサポート対象は「ネイティブLinux」で、
  WSL2ではゲートウェイのnftルール(d)の回避が必要だった。Harborは0.23.0に固定する必要があった(e)。
- 「採点はタスクを問わずOpenRouter必須」はRoutine時点の誤読で、`rust-bm25-search` は有料APIキーなしで採点まで完結する。
- 16GB GPUに載る小型ローカルモデル(gemma4 e4b)をCodex経由でエージェントにすると、ファイル編集ツールを正しく使えず、
  2時間の枠のうち2分46秒で自分から作業を打ち切り、reward 0.0 だった。qwen2.5 14Bはツールを1回も呼ばなかった。
