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

## ローカル検証(2026-12-13 実施済み)

結果は `results.md` の「ローカル検証」節、ログと補助ファイルは `local-run/` にある。
以下はWSL2(Docker Engine、Docker Desktopではない)で `rust-bm25-search` をOllamaのモデルで動かした手順。
公式のサポート対象はネイティブLinuxで、WSL2ではゲートウェイの修正が必要になる(非公式な実行になる)。

```bash
python3 -m venv .venv-seb
.venv-seb/bin/pip install search-engine-bench-cli "harbor==0.23.0"   # 0.28.0では採点が失敗する
git clone https://github.com/VectorSpaceLab/Search-Engine-Bench.git
export SEB_REPO=$(pwd)/Search-Engine-Bench
.venv-seb/bin/seb-cli --repo "$SEB_REPO" doctor

# (WSL2のみ) ゲートウェイのnftルールを修正した派生イメージを作る
cd "$SEB_REPO" && git apply /path/to/experiments/day-076/local-run/egress-gateway-wsl2.patch && cd -
mkdir egress-wsl && cp "$SEB_REPO/environments/egress/gateway.py" egress-wsl/
SHA=$(sha256sum egress-wsl/gateway.py | cut -d' ' -f1)
sed "s/<sha256 of patched gateway.py>/$SHA/" experiments/day-076/local-run/egress-wsl.Dockerfile > egress-wsl/Dockerfile
docker build -t searchswe-egress:wsl-local2 egress-wsl

# Ollamaへの経路: host.docker.internal を返すDNSと、docker0 -> 127.0.0.1 の中継
docker create --name seb-ollama-dns -p 172.17.0.1:53:53/udp python:3.12-slim python -u /dns.py
docker cp experiments/day-076/local-run/dns.py seb-ollama-dns:/dns.py && docker start seb-ollama-dns
python3 experiments/day-076/local-run/relay.py &     # 172.17.0.1:11434 -> 127.0.0.1:11434

# コンテキスト長を広げたモデル(既定4096ではCodexの指示文が切り詰められる)
ollama create gemma4-e4b-32k -f experiments/day-076/local-run/Modelfile.gemma4-e4b-32k

cat > "$SEB_REPO/.env" <<'ENV'
AGENT_OPENAI_BASE_URL=http://host.docker.internal:11434/v1
AGENT_OPENAI_API_KEY=ollama
CONTAINER_DNS=172.17.0.1
EGRESS_IMAGE=searchswe-egress:wsl-local2
ENV

# エージェント時間を2時間にする場合(公式は10800秒。seb-cliにオプションが無いためtask.tomlを手元で変更)
sed -i '0,/^timeout_sec = 10800.0/s//timeout_sec = 7200.0/' "$SEB_REPO/tasks/rust-bm25-search/task.toml"

.venv-seb/bin/seb-cli --repo "$SEB_REPO" run rust-bm25-search \
  --agent codex --provider direct --model gemma4-e4b-32k --reasoning-effort default --yes
```

Claude Codeのサブスクリプションをエージェントにする場合は `docs/evaluation/agents.md` の
「Claude Code and Codex subscriptions」の手順に従う(`rust-bm25-search` はこの場合も有料APIキー不要)。

片付け: `docker rm -f seb-ollama-dns`、中継プロセスの停止、`ollama rm gemma4-e4b-32k`。
