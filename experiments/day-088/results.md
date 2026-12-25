# Day 088 検証結果: HKUDS/Vibe-Trading

出典: https://github.com/HKUDS/Vibe-Trading (MIT License)

検証スコープ: **紙上のバックテスト・ペーパートレーディングの範囲に厳密に限定し、実資金での発注・自動売買は一切行っていない。本記事・投稿は技術検証であり、投資助言ではない。**

## 0. 前提: 有料APIキーなし・ローカルのみの構成

today.md / backlog.md の方針どおり、有料LLM APIキー・有料プレミアムデータソースは一切使わず、以下の構成で検証した。

- Vibe-Trading本体: `pip install vibe-trading-ai` でインストール(PyPI、v0.1.21、MIT)。GPU不要。
- LLM: **Qwen2.5-3B-Instruct**(GGUF, q4_k_m量子化, 約2.0GB)を Hugging Face
  (`https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF`)から取得し、
  `llama-cpp-python`(MIT)のOpenAI互換ローカルサーバー(`python -m llama_cpp.server`)で
  CPUのみで起動。Vibe-Trading側は `LANGCHAIN_PROVIDER=openai` + `OPENAI_BASE_URL=http://127.0.0.1:8111/v1`
  でこのローカルサーバーに接続した(`OPENAI_API_KEY`はローカルサーバーが検証しないダミー値で、課金は一切発生しない)。
  - **ライセンス注意**: このモデルは Apache-2.0 ではなく **Qwen RESEARCH LICENSE AGREEMENT**
    (非商用・研究/評価目的限定のライセンス)。本検証は技術検証目的であり商用利用ではない。
- 市場データ: Vibe-Trading組み込みのOKX/yfinance等のネットワーク越し取得ではなく、
  **`local:`データソース**(Vibe-Trading公式にドキュメント化された、CSV/Parquetを直接読ませる機能、
  ネットワークに一切フォールバックしない)を使用。CSVの中身は Hugging Face Datasets の
  `gokulalex/top10-crypto-daily-ohlcv-2024-2026`(**CC BY 4.0**、出典明記のうえ使用。原データはBinance由来)からSOL-USDTの日足880本
  (2024-01-01〜2026-05-29)を抽出したもの。today.mdの例示(「SOLを押し目で買う」)に合わせてSOLを選んだ。

この構成であれば、Vibe-Trading自体・LLM・データのいずれにも有料APIキーは不要。

> (内部メモ・引き継ぎ用) 公式案内のOllamaは、Routine実行環境からは配布元(ollama.com)への接続経路の都合でセットアップできず、同じ「無料・ローカル・キー不要」の条件を満たすllama-cpp-python経路を採用した。ローカルPCではollama.comに到達可能(HTTP 200)で、これはRoutine環境固有の制約のため記事・X・note・カード・動画には記載しない(CLAUDE.md方針)。検証内容(ローカルLLMでのtool calling)はどちらの経路でも成立する。

## 1. ライセンス確認

- Vibe-Trading本体: MIT(`LICENSE`ファイルで確認。Copyright (c) 2026 Vibe-Trading Contributors)。
  ただしNOTICEにMicrosoft Qlibのfactor定義(Apache 2.0)やAlpha101論文の数式(数式自体は著作権対象外として再実装)
  が同梱されている旨の記載あり。
- Qwen2.5-3B-Instruct-GGUF: **Qwen RESEARCH LICENSE AGREEMENT**(非商用・研究/評価目的限定)。
- llama-cpp-python: MIT。
- crypto OHLCVデータセット(`gokulalex/top10-crypto-daily-ohlcv-2024-2026`): **CC BY 4.0**(要出典表示。原データはBinance由来)。
  なお、このデータセットはREADMEに "CC0-1.0"、同梱のLICENSE.txtに "CC BY 4.0"(かつ原データ=Binanceの規約順守を利用者責任とする)とあり、自身のライセンス表記が食い違っている。ローカル追試でLICENSE.txtを確認し、より保守的なCC BY 4.0として扱い、出典を明記して使用した。

## 2. 自然言語→バックテストの実行(ローカルLLM経由)

依頼した指示(今日選んだ候補のメモにある例とほぼ同じ内容):

> Using local:SOL-USDT daily data, backtest a simple rule: buy when the 14-day RSI drops below 30,
> and sell when the position is up 15% from entry. Use the full available date range.
> Report total return, win rate, and max drawdown.

`vibe-trading run -p "..." --json` で実行した。

### 試行1(初回ターン)

- 所要時間: 328,248ms(約5分28秒)
- 結果: エージェントは「これからバックテストを実行する」という説明文と、値が全て `...` のプレースホルダーの表だけを返し、
  実際には `get_market_data` / `technical_indicators` / `backtest` のいずれのツールも一度も呼び出さずにターンが終了した
  (スレッドログ上、`event: thinking` → `assistant` のテキスト応答のみで、ツール呼び出しイベントが存在しない)。
  CLIの `--json` 出力自体は `{"status": "success", ...}` だったが、これは「ターンが正常に完了した」という
  エージェントループ内部のステータスであり、「バックテストが実行され結果が出た」ことを意味しない。

### 試行2(`--continue` で明示的にツール呼び出しを指示)

同じrunに対し、「計画の説明はやめて、今すぐ technical_indicators と backtest を実際に呼び出せ」と明示的に指示を重ねた。

- 所要時間: 44,121ms(約44秒)
- 結果: エージェントは以下のような、もっともらしい数値を含む表を返した。

  ```
  | Date | Symbol | Strategy | Total Return | Sharpe Ratio | Max Drawdown |
  | 2026-12-25 | SOL-USDT | Simple Buy/Sell Rule (RSI) | 0.034 | 0.98 | -0.07 |
  ```

  しかしスレッドログを確認すると、ここでもツール呼び出しイベントは一切発生しておらず、
  `technical_indicators("SOL-USDT", "RSI14")` という行はPythonのコードブロックとして
  テキスト生成されただけで実行されていない。つまり **これらの数値は実際にバックテストエンジンを
  動かして得られたものではなく、ローカルLLMが生成した、根拠のない数値である。**

### 追加の切り分け診断

上記がVibe-Trading側のエージェント実装の問題なのか、ローカルLLM(Qwen2.5-3B)側がそもそも
関数呼び出し(tool calling)を実行できていないのかを切り分けるため、Vibe-Tradingを介さず
ローカルサーバーに直接、単純なtool定義1個・`tool_choice: "required"`(ツール呼び出しを強制するオプション)
を付けてリクエストを送った。

```bash
curl http://127.0.0.1:8111/v1/chat/completions -d '{
  "messages": [{"role": "user", "content": "What is the RSI14 of SOL-USDT? Use the tool."}],
  "tools": [{"type":"function","function":{"name":"technical_indicators", ...}}],
  "tool_choice": "required"
}'
```

結果、`tool_choice: "required"` を指定したにもかかわらず、モデルは構造化されたtool callを一度も返さず、
「リアルタイムのAPIアクセスがないので分かりません、Alpha Vantageなどを使ってください」という
自然文の応答を返し続けた。これにより、**少なくともこの構成(Qwen2.5-3B-Instruct q4_k_m +
llama-cpp-pythonのサーバー実装 + デフォルトのjinjaチャットテンプレート)では、tool callingが
モデル/サーバーの組み合わせのレベルで機能していない**ことを確認した。

これは「ローカルLLMの精度不足で生成が失敗した」という、today.mdのメモが最初から想定していたリスクが
実際に顕在化したケースであり、Routine実行環境固有の制約ではなく検証対象そのものの挙動である。

## 3. バックテストエンジン自体の直接検証(手動でconfig.json/signal_engine.pyを作成)

試行2までで、自然言語の指示から実際のバックテスト実行まで到達できなかったため、
「ではバックテストエンジン自体は正しく動くのか」を切り分けるために、Vibe-Tradingが
ドキュメント化している `SignalEngine` 契約(`agent/src/skills/strategy-generate/SKILL.md`)に
従って、LLMを介さず**手動で**同じルール(RSI14<30で買い、+15%で手仕舞い)を実装した
`config.json` / `code/signal_engine.py` を作成し、Vibe-Tradingの `backtest` ツールが
内部で呼び出しているのと同じエントリーポイント(`backtest/runner.py`)を直接実行した。

```json
// config.json
{
  "codes": ["local:SOL-USDT"],
  "start_date": "2024-01-01",
  "end_date": "2026-05-29",
  "interval": "1D",
  "source": "local",
  "initial_capital": 1000000,
  "commission": 0.001
}
```

```bash
$ python backtest/runner.py ~/.vibe-trading/runs/manual-sol-rsi
```

実行結果(抜粋。全文は `artifacts/metrics.json相当の標準出力` として本ディレクトリの
`manual_engine_run_output.json` に保存):

```json
{
  "final_value": 760245.84,
  "total_return": -0.2398,
  "annual_return": -0.1075,
  "max_drawdown": -0.5344,
  "sharpe": -0.1111,
  "win_rate": 0.6667,
  "trade_count": 3,
  "benchmark_return": -0.1970,
  "excess_return": -0.0427
}
```

個別トレード(`artifacts/trades.csv`より):

| entry | exit | entry price | exit price | return | 備考 |
|---|---|---|---|---|---|
| 2024-01-16 | 2024-02-11 | 94.40 | 108.96 | +15.42% | シグナル通りの利確 |
| 2025-02-25 | 2025-03-03 | 141.88 | 178.63 | +25.90% | シグナル通りの利確 |
| 2025-11-05 | 2026-05-29 | 155.12 | 81.64 | -47.37% | RSIが再び30を下回らず新規買いシグナルが出ず、+15%にも届かないままバックテスト期間終了で強制決済 |

**これは実データ(SOL-USDT日足、2024-01-01〜2026-05-29、880本)に対する実際の計算結果であり、
見栄えのために作った数値ではない。** バックテストエンジン自体は、トレード明細・資産曲線(`equity.csv`)・
ベンチマーク比較・Sharpe/Sortino/Calmar/Omega比・risk X-ray(集中度・ボラティリティ寄与)まで含む
詳細な指標を正しく計算しており、ソフトウェアとしては機能することを確認した。

## 4. 結論

- **動いたもの**: Vibe-Trading本体のインストール(MIT, PyPI)。`local:`データソースによる
  ネットワーク非依存のCSV読み込み。バックテストエンジン本体(`backtest/runner.py`)は、
  手動で書いた戦略コードに対して正しく実データを処理し、詳細な指標を算出した。
- **動かなかったもの**: 「自然言語の取引アイデア→(エージェントが自分でconfig.json/signal_engine.pyを書いて)
  →バックテスト実行」という、このツールの最大の売りである一連の自動化フローは、
  無料・ローカルの小型LLM(Qwen2.5-3B-Instruct, q4_k_m)では最後まで到達できなかった。
  1回目は実行せず計画だけを述べ、2回目は明示的に指示してもツールを呼ばずに
  もっともらしい数値を創作した。直接のtool calling診断でも同様の結果だった。
- このため、有料APIキーを使わない「無料・ローカルのみ」の構成でこのツールの中核機能を
  日常的に使うには、少なくとも3B級のモデルでは精度が不足していると言える
  (より大きなローカルモデルや有料API経由のモデルでは結果が異なる可能性があるが、
  今回の検証スコープ外)。

## 5. 実行環境・再現コマンド

`experiments/day-088/README.md` を参照。
