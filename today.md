# 今日のネタ

人間が通勤中などにここを書き換えてコミットする。実装Routineはこのファイルを読んで作業する。

- Day: 094
- 選んだ候補(backlog.mdのタイトルかURL): NVIDIA/SkillSpector — Claude Code/Codex/Gemini CLIの「Agent Skill」導入前にスキャンするセキュリティツール — https://github.com/NVIDIA/SkillSpector
- 補足メモ(あれば):
  - 出典: https://github.com/NVIDIA/SkillSpector (Apache-2.0。2026-10-02分・2026-11-12分backlogで既出だったが未選択のまま。2026-12-30分リサーチPR #328で、本日GitHub Trending Pythonに再浮上〈本日+121star〉した際に、無課金での検証手順を添えて再掲された)
  - 概要: Claude Code/Codex CLI/Gemini CLI等で使う「Agent Skill」(SKILL.mdやディレクトリ、zip、Gitリポジトリ、URL)を実際にインストールする前に静的スキャンし、0〜100のリスクスコアと推奨(インストール可否)を返すセキュリティツール。スキャン対象自体を実行することはない。出力はターミナル/JSON/Markdown/SARIFに対応。
  - 日本語記事件数: Zenn 0件 / Qiita 0件 / note 0件(2026-12-30分リサーチで検索した範囲ではZenn/Qiita/note記事は未検出。dev.classmethod.jpの技術ブログ記事やx-cmd.com/jaの日本語ページ〈いずれもZenn/Qiita/note外〉は存在する)。2026-10-02分backlogでは「Zenn 2件以上/Qiita 1件以上/note数件」と記録されていたが、2026-12-30分リサーチでの再検索では該当記事を確認できなかった(検索範囲・検索語の違いによる可能性があるため、実装時に改めて確認すること)。
  - **無課金での検証手順(今回の新規確認事項)。** `uv tool install --python 3.13 skillspector` で導入可能。`skillspector scan <対象> --no-llm` なら静的解析のみでAPIキー不要・オフライン動作(依存関係の脆弱性照合のみOSV.dev参照)。LLMによる意味解析を使う場合も、プロバイダに `claude_cli`(= Claude Code自身)を指定すれば追加の有料APIキー無しで動かせることをREADMEで確認済み。GPU不要。
  - 検証スコープ・手順(案):
    1. `experiments/day-094/`にライセンス確認(Apache-2.0であることをLICENSEファイルで確認)・検証スコープを明記したREADMEを作る。
    2. `uv tool install --python 3.13 skillspector` で導入し、`skillspector --version`で起動確認する。
    3. 意図的に危険な指示(プロンプトインジェクション・隠しコマンド実行等)を仕込んだ自作のダミーSkill(SKILL.md)と、無害な自作ダミーSkillの2種類を用意する(いずれも自分で書いたものに限定し、既存の実在Skillを無断で「危険」と断定しない)。
    4. 両方を`--no-llm`の静的解析モードでスキャンし、リスクスコア・検出項目の違いを`results.md`に記録する。
    5. 可能であれば、同じダミーSkillを`claude_cli`プロバイダ指定でのLLM意味解析モードでもスキャンし、静的解析のみの結果との違い(検出精度・誤検知の有無等)を比較する。
    6. 本リポジトリ自身が運用しているツール群(`tools/card-template.html`や`tools/video/`等、Agent Skillそのものではないが性質が近いもの)をスキャン対象にできないか検討し、できる範囲で実際にスキャンしてみる。
  - 記事化の切り口: 「AIエージェント向けSkillのサプライチェーンリスクを、追加のAPIキー無しでどこまで検出できるか」を、自作の安全/危険ダミーSkillのBefore/After比較で検証する。本チャレンジ自身がClaude Code Routineで動いている自己言及的な文脈(「自分たちが日々使っている仕組みは安全か」)を主役にする。

状態: 設定済み
