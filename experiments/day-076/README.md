# Day 076 — Search-Engine-Bench(seb-cli)の調査・再現手順

## 対象

- https://github.com/VectorSpaceLab/Search-Engine-Bench (Apache-2.0)
- 論文: https://huggingface.co/papers/2612.16984

## このRoutineで実際に行ったこと(Docker不要な範囲)

```bash
python3 -m venv .venv-seb
.venv-seb/bin/pip install search-engine-bench-cli

git clone https://github.com/VectorSpaceLab/Search-Engine-Bench.git
export SEB_REPO=$(pwd)/Search-Engine-Bench

.venv-seb/bin/seb-cli --repo "$SEB_REPO" info
.venv-seb/bin/seb-cli --repo "$SEB_REPO" list --hardware cpu --json
.venv-seb/bin/seb-cli --repo "$SEB_REPO" list --hardware gpu --json
.venv-seb/bin/seb-cli --repo "$SEB_REPO" doctor          # ここでDocker接続エラーになる
.venv-seb/bin/seb-cli agents
.venv-seb/bin/seb-cli submission-models
```

結果は `results.md` に実際の出力として記録済み。

## ローカル検証が必要な部分(Routine環境の制約)

このRoutine実行環境(クラウドコンテナ)には `docker` CLIはあるが、Dockerデーモンが
起動していない(`/var/run/docker.sock`が存在しない)。`seb-cli run`・`seb-cli doctor`は
rootfulなローカルDockerを前提としており、この環境では一切のタスク実行ができない。

ローカルPC(Docker Desktop等でDockerデーモンが動く環境)で再現する場合の手順:

```bash
python3 -m venv .venv-seb
.venv-seb/bin/pip install search-engine-bench-cli

git clone https://github.com/VectorSpaceLab/Search-Engine-Bench.git
export SEB_REPO=$(pwd)/Search-Engine-Bench

.venv-seb/bin/seb-cli --repo "$SEB_REPO" doctor    # Dockerが正しく見えるか確認

# CPUのみ・GPU不要なタスクの一覧を確認(例: reasoning-query-rewriting など)
.venv-seb/bin/seb-cli --repo "$SEB_REPO" list --hardware cpu

# Claude Codeの既存サブスクリプションをエージェント役にする場合は `native` ルートを使う
# (docs/evaluation/agents.md の "Claude Code and Codex subscriptions" 参照)
.venv-seb/bin/seb-cli --repo "$SEB_REPO" run reasoning-query-rewriting \
  --agent claude-code --provider native --dry-run

# 本番実行(要注意: 採点パイプラインはタスクを問わず
# OPENROUTER_API_KEY による固定47モデルの提出キー許可リストを要求する設計のため、
# 「有料APIキー必須の候補を選ばない」方針に抵触する。ローカルで試す場合も
# この制約自体は変わらないため、実行前に方針上許容できるかを確認すること)
.venv-seb/bin/seb-cli --repo "$SEB_REPO" run reasoning-query-rewriting \
  --agent claude-code --provider native --yes
```

`seb-cli doctor`がエラーなく通ることを確認した上で、まずは`--dry-run`で設定内容を確認してから
本番実行するのが安全。

## 再現したら

- `seb-cli doctor` / `run`の出力を `results.md` に追記し、「ローカル検証待ち」の行を更新する。
- 採点にOpenRouterキーが必須という制約上、本チャレンジの方針(有料APIキー必須の候補を選ばない)を
  踏まえて実行するかどうかを判断する。実行した場合はAPIキーをこのリポジトリのファイルには書き込まない。
