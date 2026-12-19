# 今日のネタ

人間が通勤中などにここを書き換えてコミットする。実装Routineはこのファイルを読んで作業する。

- Day: 082
- 選んだ候補(backlog.mdのタイトルかURL): digitalsamba/agent-video-toolkit(旧claude-code-video-toolkit) — コーディングエージェントに動画制作一式をやらせるOSSツールキット — https://github.com/digitalsamba/agent-video-toolkit
- 補足メモ(あれば):
  - 出典: https://github.com/digitalsamba/agent-video-toolkit (本日GitHub Trending Pythonで+11star/日。v0.31.0〈2026-11-29〉でClaude Code Video ToolkitからAgent Video Toolkitに改称し、Codex/OpenCode/Kiro CLIにも対応)
  - 概要: Claude Code等のコーディングエージェントに、Remotionベースの動画テンプレート・音声合成/音楽/画像生成・字幕・ラウドネス調整・縦型書き出し・YouTube公開までを一通りやらせるMITライセンスのツールキット。スプリントレビューや製品デモ等の定型テンプレートを多数収録する。
  - 日本語記事件数: Zenn 0件 / Qiita 0件 / note 0件(2026-12-18分リサーチPR #282で確認済み。issoh.co.jp等の日本語技術ブログでの紹介記事はあるがZenn/Qiita/note上の記事は未検出。本today.md更新時点でPR #282はまだmainに未マージ)
  - ライセンスについての方針: リポジトリのLICENSEファイルがMITであることを実装の最初に`experiments/day-082/README.md`で確認・記録すること。
  - APIキー・前提条件についての方針: **本チャレンジの方針(有料APIキー必須の候補を選ばない)に従う。** `examples/hello-world`でのRemotionベースのMP4レンダリングはAPIキー・GPU不要で確認できるが、音声合成・画像/動画生成等のAI生成機能はModal等のクラウドGPUアカウントやElevenLabs等の有料API前提のため、**今回はAI生成機能部分は検証対象外とし、無料で完結する「素のテンプレートレンダリング」の範囲に限定する。** 有料API/GPUが必要な機能に触れる場合はbacklog.md同様その旨を明記するに留め、実際には課金・キー登録を行わない。
  - 検証スコープ・手順(案):
    1. `experiments/day-082/`にライセンス確認結果(LICENSEファイルの内容)と、上記のAPIキー方針(AI生成機能は検証対象外)を明記したREADMEを作成する。
    2. `tools/video/render.py`・`tools/video/README.md`を読み、本リポジトリ自身の動画生成設計(固定5シーン・Piper TTSによるローカル無料音声合成・ffmpeg出力)を整理する。
    3. agent-video-toolkitを導入し、`examples/hello-world`をAPIキー・GPU不要の範囲で実際にレンダリングし、コマンドと出力(生成されたMP4のパス・サイズ・尺等)をそのまま`results.md`に記録する。
    4. 2つの設計(Remotion+コンポーネント指向 vs 本リポジトリの固定シーン+Pythonスクリプト直接描画)を、「コーディングエージェントに動画を作らせる」という同じ目的に対するアプローチの違いとして比較する。どちらがエージェントにとって台本から動画までの往復がしやすいか、拡張性・再現性の観点で考察する。
    5. 動かなかった部分は正直に書く。ただしRoutine環境固有の制約(ブラウザ・ヘッドレスChromium等Remotionが前提とする環境が無い等)による失敗は記事に書かず、CLAUDE.mdの方針通りローカル検証にエスカレーションする(PR冒頭に「ローカル検証が必要」と再現手順を明記)。
  - 記事化の切り口: 本シリーズ自身が運用している動画生成パイプライン(`tools/video/render.py`)を「自分で作った解決策」として示しつつ、海外で話題の同種OSS(agent-video-toolkit)と設計思想・体験を一人称で比較する。有料AI生成機能には触れず、無料で完結するレンダリング部分の実測に絞る。
  - 注記1: この候補は2026-12-18分のリサーチPR(#282、backlog.mdへの追記)で発見・記録した。本today.md更新時点でPR #282はまだmainに未マージのため、backlog.md側の状態更新(未選択→採用済み(day-082))はPR #282のマージ後に別途行うか、実装PR内で反映する(Day 074〜081と同じ扱い)。

状態: 設定済み
