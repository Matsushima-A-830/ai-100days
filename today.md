# 今日のネタ

人間が通勤中などにここを書き換えてコミットする。実装Routineはこのファイルを読んで作業する。

- Day: 084
- 選んだ候補(backlog.mdのタイトルかURL): mistralai/mistral-vibe — Mistral AI公式の最小構成CLIコーディングエージェント — https://github.com/mistralai/mistral-vibe
- 補足メモ(あれば):
  - 出典: https://github.com/mistralai/mistral-vibe (Apache-2.0。Mistral AI公式。2026-12-20分リサーチPR #289で発見・記録)
  - 概要: Mistral AI自身が公開したOSSの最小構成CLIコーディングエージェント。ターミナルでタスクを記述すると、コードの読み書き・コマンド実行を行い、リスクのある操作の前には確認を挟む設計。PRは受け付けずIssueのみ対応。`uv tool install --python 3.14 mistral-vibe`または公式インストールスクリプトで導入し、Mistralアカウントまたは無料枠のAPIキーでサインインする。
  - 日本語記事件数: Zenn 0件 / Qiita 1件(Claude Code/Codexとの比較記事) / note 0件(2026-12-20分リサーチPR #289で確認)。
  - ライセンスについての方針: リポジトリのLICENSEがApache-2.0であることを`experiments/day-084/README.md`で確認・記録する。
  - APIキー・前提条件についての方針: Mistralの開発者向けAPI(La Plateforme)の無料枠(クレジットカード不要)を使う。**実装Routineの環境変数に`MISTRAL_API_KEY`がまだ登録されていない。実装Routineが動く前に人間が無料アカウントでAPIキーを発行し、Routine設定側の環境変数として登録する必要がある。** 登録が間に合わない場合、実装Routineはその時点でローカル検証にエスカレーションし(PRの説明文冒頭に「ローカル検証が必要」と明記)、今日はこの候補を見送って別候補に切り替えること。
  - 検証スコープ・手順(案):
    1. `experiments/day-084/`にライセンス確認・APIキー入手手順・検証スコープを明記したREADMEを作る。
    2. mistral-vibeを導入し(`uv tool install --python 3.14 mistral-vibe`)、`MISTRAL_API_KEY`でサインインする。
    3. このRoutine自身が使っているエージェント(Claude Code)に投げているのと同種の小さな実装タスク(例: サンプルリポジトリ1件に対する簡単なバグ修正・小機能追加)を、mistral-vibeとClaude Codeの両方に同一プロンプトで投げ、生成されたdiffの質・所要時間・ツール呼び出し回数・無料枠の消費量を比較する。
    4. 実行ログ・生成diff・エラーがあればそのまま`results.md`に記録する(動かなかった部分も正直に書く)。
    5. 無料枠の上限(月間トークン数・リクエスト/秒、具体的な数値は非公開)に収まるよう、投げるタスク数は小規模(1〜2件)に絞る。
  - 記事化の切り口: 本チャレンジ自体がClaude Code Routineという枠組みで動いているため、「同じ簡単なタスクをMistral公式のCLIエージェントに投げたら何が違ったか」という自己言及的なBefore/After比較記事にする。
  - 注記: この候補は2026-12-20分のリサーチPR(#289、backlog.mdへの追記)で発見・記録した。本PR作成時点でPR #289はmainに未マージのため、backlog.md側の状態更新(未選択→採用済み(day-084))はPR #289のマージ後に別途行う(Day 074〜083と同じ扱い)。本PRではbacklog.mdを変更せず、#289との競合を避ける。

状態: 設定済み(実装時に実際に検証した候補を変更。詳細は下記の追記を参照)

## 実装時の追記(実装Routine, 2026-12-21)

実装開始時点で`MISTRAL_API_KEY`が実装Routineの環境変数に登録されていなかったため、
上記メモの指示通り、本日はmistral-vibeの検証を見送り、backlog.mdから有料APIキー不要の
別候補 `Nanbeige4.3-3B`(2026-12-16分, Apache-2.0)に切り替えて検証した。
検証内容・結果は `experiments/day-084/`、記事は
`articles/day-084-nanbeige-looped-transformer-cpu.md` を参照。
mistral-vibe自体は候補として有効なままなので、`MISTRAL_API_KEY`を登録した上で
改めてtoday.mdに設定すれば、後日の検証候補として使える。
