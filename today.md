# 今日のネタ

人間が通勤中などにここを書き換えてコミットする。実装Routineはこのファイルを読んで作業する。

- Day: 086
- 選んだ候補(backlog.mdのタイトルかURL): mvanhorn/last30days-skill — Reddit/HN/GitHub等を横断して「直近30日の話題」を調べるAIエージェント向けリサーチスキル — https://github.com/mvanhorn/last30days-skill
- 補足メモ(あれば):
  - 出典: https://github.com/mvanhorn/last30days-skill (MIT。2026-12-22分リサーチPR #297で発見・記録)
  - 概要: Claude Code/Codex/Cursor等50以上のコーディングエージェントに`/plugin marketplace add`または`npx skills add`で導入できるAIエージェント向けスキル。トピックを1つ与えると、関連するハンドル・subreddit・リポジトリを解決した上でReddit・Hacker News・Polymarket・GitHub(いずれもAPIキー不要)を並列検索し、重複する話題をマージして出典付きの要約を書く。X/TikTok/LinkedIn等キーが必要な任意ソースもあるが中核機能はキー不要で完結する。
  - 日本語記事件数: Zenn 0件 / Qiita 0件 / note 0件(2026-12-22分リサーチPR #297で確認。韓国語のwikidocs記事や使い方紹介の日本語ブログ記事〈knightli.com〉はあるが、Zenn/Qiita/noteでの日本語一次検証記事は無し)。
  - ライセンスについての方針: リポジトリのLICENSEがMITであることを`experiments/day-086/README.md`で確認・記録する。
  - APIキー・前提条件についての方針: 追加の有料APIキー・GPUは不要。中核ソース(Reddit/HN/Polymarket/GitHub)のみで動作確認するため、当面の方針(有料APIキー必須候補を選ばない)にも合致する。
  - 検証スコープ・手順(案):
    1. `experiments/day-086/`にライセンス確認・検証スコープを明記したREADMEを作る。
    2. `/plugin marketplace add mvanhorn/last30days-skill` → `/plugin install last30days` でClaude Codeにスキルを導入する。
    3. 本チャレンジに関係するトピック(例:「AI coding agent news」「LLM agent benchmark」等)で実際に`/last30days <topic>`を実行する。
    4. 出力されたレポート(出典・要約)をそのまま`results.md`に記録する。本リサーチRoutineが今朝(2026-12-22分PR #297)手作業のWebSearch/WebFetch巡回で見つけた候補・出典と突き合わせ、カバレッジ・出典の正確性・重複排除の質を比較する。動かなかった部分・キーが無く試せなかった任意ソースも正直に書く。
    5. 本Routine自身が毎朝行っている「情報源を1つずつ巡回してbacklog.mdに追記する」作業と、このスキル1つに任せた場合の質・速度の違いを自己言及的なBefore/After比較としてまとめる。
  - 記事化の切り口: 「AIニュースを毎日拾うリサーチRoutine」自身の仕事を、既製のリサーチスキルに任せたらどう変わるかという自己言及的な検証記事にする。
  - 注記: この候補は2026-12-22分のリサーチPR(#297、backlog.mdへの追記)で発見・記録した。本PR作成時点でPR #297はmainに未マージのため、backlog.md側の状態更新(未選択→採用済み(day-086))はPR #297のマージ後に別途行う(Day 074〜085と同じ扱い)。本PRではbacklog.mdを変更せず、#297との競合を避ける。

状態: 設定済み
