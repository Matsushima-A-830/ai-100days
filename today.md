# 今日のネタ

人間が通勤中などにここを書き換えてコミットする。実装Routineはこのファイルを読んで作業する。

- Day: 089
- 選んだ候補(backlog.mdのタイトルかURL): future-agi/future-agi — LLM/エージェントアプリのトレース・評価・改善をワンループで回すセルフホスト型OSS基盤 — https://github.com/future-agi/future-agi
- 補足メモ(あれば):
  - 出典: https://github.com/future-agi/future-agi (コアはApache-2.0。`ee/`配下のみ別途Future AGI Enterprise License。2026-12-25分リサーチPR #309で発見・記録。本日2026-12-25時点のGitHub Trending Pythonで約5.8k star・本日+1,236starと急伸)
  - 概要: LLM/エージェントアプリの実行を記録する「Trace」(OpenTelemetryベースで多数のフレームワークに自動計装対応)・スコアリングする「Evaluate」・失敗ケースをシミュレートユーザーで再現する「Simulate」・修正案を探索し既存の合格ケースを壊さないものだけ採用する「Improve」・本番トラフィックをゲートウェイ/ガードレールで守る「Protect」という5段階ループを提供するセルフホスト可能なOSS基盤。Docker Composeで自前ホストでき、マルチプロバイダー対応のLLMゲートウェイやMCPサーバーも含む。
  - 日本語記事件数: Zenn 0件 / Qiita 0件 / note 0件(2026-12-25分リサーチPR #309で確認。英語の公式ブログ・海外ブログ記事はあるが日本語記事は未検出)。
  - ライセンスについての方針: リポジトリ本体のコアライセンスがApache-2.0であること、`ee/`配下のみ別ライセンス(Future AGI Enterprise License)であることを`experiments/day-089/README.md`で確認・記録する。検証はコア(Apache-2.0)部分のみに限定し、`ee/`配下のEnterprise限定機能(Error Feed・Insights・Instant eval・Epoch・Falcon AI等)やFuture AGI Cloud/managedモデルは使わない。
  - APIキー・前提条件についての方針: 公式クイックスタートはOpenAIキー前提だが、本リポジトリの「当面は有料APIキー必須の候補を選ばない」方針に沿って以下に限定する。
    - 評価対象の「エージェント」自体はローカルのOllama(無料・ローカルLLM)で動かす小さな自作スクリプトとし、OpenAI等の有料プロバイダーキーは使わない。
    - Future AGIのSDK(`fi-instrumentation-otel`)でこの自作エージェントをトレース計装し、Docker Composeでセルフホストしたコア(Apache-2.0)部分に送る。
    - Evalは「LLM-as-judge」型(自分の有料キーかFuture AGI managedモデルが必要)を避け、出力の長さ・キーワード有無・レイテンシなど**コードベースの決定的eval**のみを使う。これによりeval側でも有料APIキー・Future AGI Cloudアカウントを一切使わずに済む。
    - セルフホストは`./bin/install`のスタンドアロン構成(2vCPU/4GB目安)を想定。GPU不要(ローカルLLMの精度次第)。
    - デフォルトで自己診断用テレメトリ(所有者・管理者メールアドレス含む)が送信される仕様があるため、`--no-telemetry`で無効化してから検証する。
  - 検証スコープ・手順(案):
    1. `experiments/day-089/`にライセンス確認(コアApache-2.0 / `ee/`は別ライセンス)・検証スコープ(コア機能限定・LLM-as-judge不使用・有料APIキー不使用)を明記したREADMEを作る。
    2. `--no-telemetry`付きで`./bin/install`を実行し、Docker Composeでコアをセルフホストする(起動ログ・所要時間をそのまま記録)。
    3. ローカルのOllamaで動く小型モデルを呼ぶ自作の最小エージェント(数ステップのツール呼び出しを含む簡単なタスク)を書き、`fi-instrumentation-otel`で計装してトレースを送信する。
    4. セルフホストしたダッシュボードでトレースが実際に表示されるか確認し、コードベースの決定的evalを1〜2種類作成・実行して結果を記録する。
    5. インストール・計装・トレース表示・eval実行のどこかで有料キー要求やセルフホスト特有の制約にぶつかった場合も、失敗として`results.md`にそのまま記録する。
    6. 「エージェントの自己改善ループ(Trace→Evaluate→Simulate→Improve→Protect)」のうち、有料キーなしで検証できたのはどこまでかを明確に切り分けて記事化する。
  - 記事化の切り口: 「エージェント観測・評価基盤を、有料APIキーもクラウドアカウントも使わずにどこまでセルフホストで動かせるか」。本チャレンジで既出の「エージェントの自己改善ループ」系テーマ(day-084, day-086等)とも接続する。
  - 注記: この候補は2026-12-25分のリサーチPR(#309、backlog.mdへの追記)で発見・記録した。本PR作成時点でPR #309はmainに未マージのため、backlog.md側の状態更新(未選択→採用済み(day-089))はPR #309のマージ後に別途行う(Day 074〜088と同じ扱い)。本PRではbacklog.mdを変更せず、#309との競合を避ける。

状態: 設定済み
