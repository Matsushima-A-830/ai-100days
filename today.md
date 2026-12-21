# 今日のネタ

人間が通勤中などにここを書き換えてコミットする。実装Routineはこのファイルを読んで作業する。

- Day: 085
- 選んだ候補(backlog.mdのタイトルかURL): Leonxlnx/cinetic — コーディングエージェントが演出するコード駆動の動画生成スキル「Cinetic Studio」 — https://github.com/Leonxlnx/cinetic
- 補足メモ(あれば):
  - 出典: https://github.com/Leonxlnx/cinetic (MIT。2026-12-21分リサーチPR #293で発見・記録)
  - 概要: Claude Code/Codex等のコーディングエージェントに組み込むスキルとして、ブリーフ(短い指示文)を渡すと台本作成・アートワークのアニメーション化・音楽への尺合わせ・書き出し確認までをエージェントが行い、レンダリング済み動画と編集可能なソースコードの両方を得られるツール(Cinetic v3「Cinetic Studio」)。ローカル描画にはPython 3.10+とFFmpeg(libx264・ffprobe)が必要で、APIキー・GPUは不要。8種のトランジション効果、台本のタイミング確認用のドライラン・コンタクトシート出力(`fx_preview.py`・`tempo.py`)、テストスイート(`evals/studio.py`)等を備える。
  - 日本語記事件数: Zenn 0件 / Qiita 0件(GitHubトレンド日報まとめでの言及のみ) / note 0件(2026-12-21分リサーチPR #293で確認)。
  - ライセンスについての方針: リポジトリのLICENSEがMITであることを`experiments/day-085/README.md`で確認・記録する。同梱の音源カタログは別ライセンスのため、使用する場合はクレジット表記の要否を個別に確認する。
  - APIキー・前提条件についての方針: 追加の有料APIキー・GPUは不要。Python 3.10+とFFmpegのみでローカル完結するため、当面の方針(有料APIキー必須候補を選ばない)にも合致する。
  - 検証スコープ・手順(案):
    1. `experiments/day-085/`にライセンス確認・検証スコープを明記したREADMEを作る。
    2. `npx skills add Leonxlnx/cinetic --skill cinetic-studio`等でClaude Codeにスキルを導入する。
    3. 簡単なブリーフ(例: 本チャレンジ自体の紹介)を与え、Cinetic Studioに台本作成からレンダリングまでを一通り実行させる。
    4. 生成された動画・ソースコード・実行ログ(ドライラン/コンタクトシート含む)をそのまま`results.md`に記録する。動かなかった部分も正直に書く。
    5. 本リポジトリ自身が使っている固定デザインテンプレート方式の`tools/video/render.py`(台本JSONを渡す自作パイプライン)と、エージェントに演出自体を委ねるCinetic Studioとの設計思想(自由度・再現性・保守性のトレードオフ)を比較する。
  - 記事化の切り口: 本チャレンジが毎回`tools/video/render.py`で解説動画を自作しているため、「固定テンプレート駆動 vs エージェント演出駆動」という自己言及的なBefore/After比較記事にする(day-082のagent-video-toolkit比較と同系統)。
  - 注記: この候補は2026-12-21分のリサーチPR(#293、backlog.mdへの追記)で発見・記録した。本PR作成時点でPR #293はmainに未マージのため、backlog.md側の状態更新(未選択→採用済み(day-085))はPR #293のマージ後に別途行う(Day 074〜084と同じ扱い)。本PRではbacklog.mdを変更せず、#293との競合を避ける。

状態: 設定済み
