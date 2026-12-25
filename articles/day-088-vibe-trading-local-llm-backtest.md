---
title: "無料ローカルLLMだけで『自然言語→バックテスト』は動くか、OSSトレーディングエージェントVibe-Tradingで試した"
emoji: "📉"
type: "tech"
topics: ["ai", "llm", "python", "oss", "backtest"]
published: false
---

## これは何の記事か

本記事は、OSSのAIトレーディングエージェント [Vibe-Trading](https://github.com/HKUDS/Vibe-Trading)(MIT License)を、**有料APIキーを一切使わず、ローカルの無料LLMだけ**で動かしてみた記録である。

先に結論を書いておく。

- 自然言語で「RSIが30を下回ったら買って、15%の利益で売って」と頼んだだけでは、**無料のローカル小型LLMは実際にバックテストを実行せず、それらしい数値を作文した**。
- 一方で、Vibe-Trading自体のバックテストエンジンは、同じルールを筆者が手で書いたコードに対して正しく動き、実データに基づく詳細な指標(損益・勝率・最大ドローダウンなど)を返した。

**重要な前提**: 本検証は紙上のバックテストのみであり、実資金での発注・自動売買は一切行っていない。以下に出てくる数値はすべて過去データに対するシミュレーションであり、投資助言ではない。

## Vibe-Tradingとは

香港大学のdata science lab(HKUDS)が公開しているOSSで、「1,200 USDTでSOLを押し目で買う」のような自然言語の指示を、設定ファイルと戦略コードに変換し、バックテストまで一気通貫で実行することを謳うエージェントである([GitHub](https://github.com/HKUDS/Vibe-Trading)、MIT License)。LLMはOpenAI・Anthropic・DeepSeekなど多数のプロバイダに対応するほか、**ローカルのOllama(無料・ローカルLLM、APIキー不要)**も公式にサポートしている。データソースも株式(yfinance)・暗号資産(OKXなど)を含む25種類に対応し、`local:`プレフィックスを付ければ自分で用意したCSV/Parquetをネットワークなしで読み込める。

本チャレンジでは「有料APIキーが必須の候補は選ばない」という方針があるため、この「ローカルLLM+ローカルデータ」の組み合わせで、どこまで無料で検証できるかを試した。

## 検証の構成

公式にはOllamaの利用が案内されているが、筆者の検証環境では配布元(ollama.com)への接続経路の都合でOllama自体のセットアップができなかったため、同じ「無料・ローカル・APIキー不要」という条件を満たす別経路として、Hugging Face上の [Qwen2.5-3B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF) を `llama-cpp-python`(MIT)のOpenAI互換ローカルサーバーで動かし、Vibe-Trading側は汎用の`OPENAI_BASE_URL`設定でこのローカルサーバーに繋いだ。課金が発生する実際のOpenAI APIキーは使っておらず、ローカルサーバーが受け取るだけのダミー文字列を渡しているだけである。

:::message
Qwen2.5-3B-Instruct-GGUFは Apache-2.0 ではなく **Qwen RESEARCH LICENSE AGREEMENT**(非商用・研究/評価目的限定)。本検証はあくまで技術検証目的であり、商用利用ではない。
:::

市場データは、Vibe-Trading組み込みのOKX/yfinanceではなく、Vibe-Trading公式ドキュメントに記載されている`local:`データソース(自分のCSVを読ませる機能、ネットワークに一切フォールバックしない)を使った。中身は Hugging Face Datasets の [`gokulalex/top10-crypto-daily-ohlcv-2024-2026`](https://huggingface.co/datasets/gokulalex/top10-crypto-daily-ohlcv-2024-2026)(**CC0-1.0**)から、SOL-USDTの日足880本(2024-01-01〜2026-05-29)を抽出したものである。

構成図にすると以下のようになる。

```
自然言語の指示
    │
    ▼
Vibe-Trading(エージェント, MIT)
    │  OPENAI_BASE_URL=http://127.0.0.1:8111/v1
    ▼
llama-cpp-pythonのローカルサーバー(MIT)
    │  推論
    ▼
Qwen2.5-3B-Instruct-GGUF(Qwen Research License, ローカル実行)
    │
    ▼  (期待する流れ: config.json + signal_engine.py を書く → backtestツールを呼ぶ)
バックテストエンジン(SOL-USDTの実データ, local:ソース)
```

## 試したこと: 自然言語でバックテストを依頼する

以下の指示をそのまま `vibe-trading run -p "..."` で投げた。

> Using local:SOL-USDT daily data, backtest a simple rule: buy when the 14-day RSI drops below 30, and sell when the position is up 15% from entry. Use the full available date range. Report total return, win rate, and max drawdown.

**1回目**: 約5分28秒かけて、エージェントは「これからバックテストを実行します」という説明文と、数値欄が全て `...` のプレースホルダーの表だけを返した。実行ログを確認すると、`get_market_data` や `backtest` といった実際のツールは一度も呼ばれていなかった。

**2回目**(同じセッションを継続し、「計画の説明はやめて今すぐツールを呼べ」と明示的に指示): 約44秒で、今度は以下のような、一見もっともらしい数値を含む表を返してきた。

```
| Date | Symbol | Strategy | Total Return | Sharpe Ratio | Max Drawdown |
| 2026-12-25 | SOL-USDT | Simple Buy/Sell Rule (RSI) | 0.034 | 0.98 | -0.07 |
```

しかし実行ログを見ると、ここでもバックテストツールの呼び出しは発生しておらず、`technical_indicators(...)` という行はPythonのコードブロックとしてテキスト生成されただけで、実際には一度も実行されていなかった。**この数値は実データに基づくものではなく、ローカルLLMが作文した、根拠のない数値である。**

これがVibe-Trading側のエージェント実装の問題なのか、それともローカルLLM自体が関数呼び出し(tool calling)を実行できていないのかを切り分けるため、Vibe-Tradingを介さず、同じローカルサーバーに直接、単純なツール定義1個と「ツール呼び出しを強制する」オプション(`tool_choice: "required"`)を付けてリクエストを送った。

```bash
curl http://127.0.0.1:8111/v1/chat/completions -d '{
  "messages": [{"role": "user", "content": "What is the RSI14 of SOL-USDT? Use the tool."}],
  "tools": [{"type":"function","function":{"name":"technical_indicators", "...": "..."}}],
  "tool_choice": "required"
}'
```

結果、「ツール呼び出しを強制する」オプションを指定したにもかかわらず、モデルは構造化されたtool callを一度も返さず、「リアルタイムのデータにはアクセスできないので、Alpha Vantageなどの外部サービスを使ってください」という自然文の回答を返し続けた。つまり、**少なくともこの組み合わせ(Qwen2.5-3B-Instruct q4_k_m量子化 + llama-cpp-pythonのサーバー実装)では、tool calling自体がモデル/サーバーのレベルで機能していない**ことが分かった。

## 試したこと: バックテストエンジン自体は動くのか

ここまでで、自然言語の指示からバックテスト実行まで到達できなかった。では「バックテストエンジン自体」は正しく動くのか、を切り分けるために、Vibe-Trading公式ドキュメント(`SignalEngine`契約)に従って、**LLMを介さず筆者が手で**同じルール(RSIが14日で30を下回ったら買い、+15%で手仕舞い)を実装したコードを書き、Vibe-Tradingの`backtest`ツールが内部で呼んでいるのと同じエントリーポイントに対して直接実行した。

```python
class SignalEngine:
    def generate(self, data_map):
        result = {}
        for code, df in data_map.items():
            close = df["close"]
            # RSI14を計算し、30を下回ったら買い、+15%で手仕舞う
            ...
        return result
```

```bash
$ python backtest/runner.py ~/.vibe-trading/runs/manual-sol-rsi
```

実行結果(抜粋):

```json
{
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

これは実際のSOL-USDT日足データ(880本)に対する計算結果であり、トレード明細は以下のとおりである。

| エントリー | イグジット | エントリー価格 | イグジット価格 | リターン | 備考 |
|---|---|---|---|---|---|
| 2024-01-16 | 2024-02-11 | 94.40 | 108.96 | +15.42% | ルール通りの利確 |
| 2025-02-25 | 2025-03-03 | 141.88 | 178.63 | +25.90% | ルール通りの利確 |
| 2025-11-05 | 2026-05-29 | 155.12 | 81.64 | -47.37% | RSIが再び30を下回らず新規買いシグナルが出ず、+15%にも届かないままデータ期間終了で強制決済 |

勝率は2/3だが、3件目の含み損が大きく、トータルでは買い持ち(バイ&ホールド)の-19.7%をさらに下回る-24.0%となった。バックテストエンジン自体は、この他にもSharpe/Sortino/Calmar/Omega比、risk X-ray(集中度やボラティリティ寄与の内訳)まで含む詳細な指標を正しく計算しており、ソフトウェアとしては機能することを確認できた。

## まとめ

| 項目 | 結果 |
|---|---|
| Vibe-Tradingのインストール(PyPI, MIT) | ○ 動いた |
| `local:`データソースでのCSV読み込み | ○ 動いた |
| バックテストエンジン本体(手動で駆動) | ○ 動いた。実データに基づく詳細な指標を算出 |
| 自然言語→エージェントが自分でコードを書く→バックテスト実行 | ✗ 無料・ローカルの3B級LLMでは2回とも到達できず |

Vibe-Trading自体のエンジンはしっかり作り込まれているが、**「自然言語で頼むだけで動く」という体験は、使うLLMの実力に強く依存する**ことが今回の検証で分かった。無料かつローカルで完結させようとすると、今回使ったような3B級の小型モデルでは、ツールを呼ばずに「それらしい数値」を返してしまうリスクがあり、その数値を鵜呑みにすると、実際には一度も実行されていないバックテスト結果を信じてしまうことになりかねない。有料APIや、より大きなローカルモデルを使った場合にどう変わるかは今回の検証スコープ外だが、「無料・ローカルだけで完結させる」という前提で使う場合は、エージェントの最終出力だけでなく、実行ログ(どのツールが実際に呼ばれたか)まで確認する習慣が要りそうだ。

## 出典・ライセンス

- Vibe-Trading: https://github.com/HKUDS/Vibe-Trading (MIT License)
- Qwen2.5-3B-Instruct-GGUF: https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF (Qwen RESEARCH LICENSE AGREEMENT、非商用・研究/評価目的限定)
- llama-cpp-python: https://github.com/abetlen/llama-cpp-python (MIT License)
- 検証用データセット: https://huggingface.co/datasets/gokulalex/top10-crypto-daily-ohlcv-2024-2026 (CC0-1.0)

本記事は紙上のバックテストのみを扱っており、実資金での売買は行っていない。投資助言ではない。
