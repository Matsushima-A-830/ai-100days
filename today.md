# 今日のネタ

人間が通勤中などにここを書き換えてコミットする。実装Routineはこのファイルを読んで作業する。

- Day: 069
- 選んだ候補(backlog.mdのタイトルかURL): VoltAgent/awesome-design-md — 人気ブランドのデザインシステムを解析した`DESIGN.md`集、コーディングエージェントに読ませてUI生成を誘導する — https://github.com/VoltAgent/awesome-design-md
- 補足メモ(あれば):
  - 出典: https://github.com/VoltAgent/awesome-design-md (MIT。2026-12-05のGitHub Trendingで本日スター数1,682と最も伸びが大きい部類)
  - 概要: 約134ブランドのデザインシステム(配色・タイポグラフィ・コンポーネントの骨格など)を解析して1ブランド1ファイルの`DESIGN.md`としてまとめたコレクションで、各ブランドに`preview.html`/`preview-dark.html`も付属する。Claude Code等のコーディングエージェントにDESIGN.mdを読ませることで、既存ブランドのトンマナに似たUIを生成させる使い方を想定している。
  - 日本語記事件数: Zenn 0件 / Qiita 0件 / note 0件(2026-12-05分リサーチPR #236で確認済み。remio.aiに日本語の紹介ページはあるが対象3媒体の記事ではない)
  - APIキー・前提条件についての方針: MIT、GPU・APIキー不要。Claude Code自身(本リポジトリのRoutine含む)だけで検証できるため、本チャレンジの「6時間以内に一人で検証」「有料APIキー必須の候補を選ばない」という方針の両方に無理なく収まる。
  - 検証スコープ・手順(案):
    1. `experiments/day-069/` に `github.com/VoltAgent/awesome-design-md` をクローンし、収録ブランドの`DESIGN.md`をいくつか確認する(構成・記述粒度・preview.htmlとの対応)。ライセンス(MIT)を確認し明記する。
    2. 同じUIコンポーネント生成プロンプト(例: 「ログイン画面を作って」のような共通タスク)を、(a) DESIGN.mdを渡さない場合、(b) 特定ブランドのDESIGN.mdを渡した場合、の2条件でClaude Code自身に生成させ、出力(HTML/CSS)を`experiments/day-069/`に保存する。
    3. 生成結果をブラウザで開いてスクリーンショットし、配色・フォント・レイアウトがDESIGN.mdの指定にどこまで近づくか(あるいは外れるか)を具体的に比較し、`results.md`にそのまま記録する(上手くいかなかった点があれば正直に書く)。
    4. Before/After(DESIGN.md無し vs 有り)の比較画像を`posts/cards/day-069.html`のシェアカード用素材として使う。
  - 記事化の切り口: 「デザイン指示書を1ファイル渡すだけでAIが生成するUIのトンマナがどう変わるか」を、同一プロンプト・異なるDESIGN.mdでのBefore/After比較という具体的な形で見せる。
  - 注記: この候補は2026-12-05分のリサーチPR(#236、backlog.mdへの追記)で発見・記録した。本today.md更新時点でPR #236はまだmainに未マージのため、backlog.md側の状態更新(未選択→採用済み(day-069))はPR #236のマージ後に別途行うか、PR #236内で反映する。

状態: 設定済み
