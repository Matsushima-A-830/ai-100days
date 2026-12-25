# Day 088: HKUDS/Vibe-Trading

出典: https://github.com/HKUDS/Vibe-Trading (MIT License)

自然言語の取引アイデアをバックテスト・ルール・コードに変換するOSSトレーディングエージェント。
本検証は紙上のバックテストに限定し、実資金取引は一切行っていない。投資助言ではない。
詳しい結果は `results.md` を参照。

## ライセンス

- Vibe-Trading本体: MIT。
- 検証に使ったローカルLLM `Qwen2.5-3B-Instruct-GGUF` は **Qwen RESEARCH LICENSE AGREEMENT**
  (非商用・研究/評価目的限定)。本検証は技術検証目的であり商用利用ではない。
- `llama-cpp-python`: MIT。
- 検証用データセット `gokulalex/top10-crypto-daily-ohlcv-2024-2026`: CC BY 4.0(要出典表示。原データはBinance由来)。
  ※データセットのREADMEには "CC0-1.0" とあるが、同梱のLICENSE.txtは "CC BY 4.0"(かつ原データ提供元=Binanceの規約順守を利用者責任とする)と記載しており表記が食い違う。より保守的にCC BY 4.0として扱う。

## 再現手順

有料APIキーは一切不要(当面の方針どおり)。CPUのみで動作する(GPU不要)。

### 1. Vibe-Tradingのインストール

```bash
python3 -m venv .venv-vibe-trading
.venv-vibe-trading/bin/pip install vibe-trading-ai
```

### 2. ローカルLLM(無料・ローカル、有料APIキー不要)のセットアップ

Hugging FaceからQwen2.5-3B-Instructの量子化GGUFモデルを取得し、`llama-cpp-python`の
OpenAI互換サーバーで起動する。

```bash
.venv-vibe-trading/bin/pip install 'llama-cpp-python[server]'

mkdir -p models
curl -L -o models/qwen2.5-3b-instruct-q4_k_m.gguf \
  "https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/resolve/main/qwen2.5-3b-instruct-q4_k_m.gguf"

.venv-vibe-trading/bin/python3 -m llama_cpp.server \
  --model models/qwen2.5-3b-instruct-q4_k_m.gguf \
  --host 127.0.0.1 --port 8111 --n_ctx 16384 --chat_format qwen
```

n_ctx はVibe-Trading本体のシステムプロンプト+ツール定義(約9,500トークン)を収める必要があるため、
デフォルトの4096では `This model's maximum context length is 4096 tokens` エラーで即失敗する。
16384以上に設定すること。

### 3. Vibe-Trading側の設定(`~/.vibe-trading/.env`、非対話)

```dotenv
LANGCHAIN_PROVIDER=openai
LANGCHAIN_MODEL_NAME=qwen2.5-3b-instruct-local
OPENAI_API_KEY=local-no-key-needed
OPENAI_BASE_URL=http://127.0.0.1:8111/v1
LANGCHAIN_TEMPERATURE=0.0
TIMEOUT_SECONDS=600
MAX_RETRIES=1
```

### 4. ローカルの市場データ(無料、ネットワーク不要)

`gokulalex/top10-crypto-daily-ohlcv-2024-2026`(CC BY 4.0, Hugging Face Datasets)から
SOL-USDTの日足のみを抽出し、Vibe-Tradingの `local:` データソース用フォーマット
(`date,open,high,low,close,volume`)に変換したものを `data/sol_usdt_daily.csv` に同梱している。

```bash
curl -L -o ohlcv_daily.csv \
  "https://huggingface.co/datasets/gokulalex/top10-crypto-daily-ohlcv-2024-2026/resolve/main/ohlcv_daily.csv"
# asset列がSOL/USDTの行だけ抽出し、date,open,high,low,close,volume の列名に変換
```

`~/.vibe-trading/data-bridge/config.yaml`:

```yaml
sources:
  - symbol: "SOL-USDT"
    type: csv
    path: "<このリポジトリ>/experiments/day-088/data/sol_usdt_daily.csv"
    columns:
      date: "date"
      open: "open"
      high: "high"
      low: "low"
      close: "close"
      volume: "volume"
    date_format: "%Y-%m-%d"
```

### 5. 自然言語でバックテストを依頼する

```bash
.venv-vibe-trading/bin/vibe-trading run -p "Using local:SOL-USDT daily data, backtest a simple rule: buy when the 14-day RSI drops below 30, and sell when the position is up 15% from entry. Use the full available date range. Report total return, win rate, and max drawdown." --json
```

結果: `results.md` の「2. 自然言語→バックテストの実行」のとおり、2回試行したが
いずれも実際のツール呼び出し(バックテスト実行)には到達しなかった
(1回目は計画だけ述べて終了、2回目は明示的に指示してももっともらしい数値を創作した)。
スレッドの生ログは `llm_transcripts/` に保存している。

### 6. バックテストエンジン自体の直接検証(LLMを介さず手動で)

`strategy/config.json` と `strategy/code/signal_engine.py`(Vibe-Trading公式の
`SignalEngine`契約に沿って手書きしたもの、内容は上記と同じRSI14<30買い/+15%手仕舞いルール)を、
Vibe-Tradingの`backtest`ツールが内部で呼ぶのと同じエントリーポイントに対して直接実行する。

```bash
mkdir -p ~/.vibe-trading/runs/manual-sol-rsi/code
cp experiments/day-088/strategy/config.json ~/.vibe-trading/runs/manual-sol-rsi/config.json
cp experiments/day-088/strategy/code/signal_engine.py ~/.vibe-trading/runs/manual-sol-rsi/code/signal_engine.py

cd <vibe-trading-ai のインストール先 site-packages>
python backtest/runner.py ~/.vibe-trading/runs/manual-sol-rsi
```

出力は `manual_engine_run_output.json`、トレード明細は `manual_engine_trades.csv` に保存している。

## ディレクトリ内容

- `results.md` — 検証結果の詳細(本編)
- `manual_engine_run_output.json` — 手動実行したバックテストエンジンの生出力
- `manual_engine_trades.csv` — 同上のトレード明細
- `strategy/config.json`, `strategy/code/signal_engine.py` — 手書きした戦略コード
- `data/sol_usdt_daily.csv` — 検証に使った実データ(SOL-USDT日足, CC BY 4.0のデータセット由来)
- `llm_transcripts/` — ローカルLLMとのやり取りの生ログ(試行1・試行2)
