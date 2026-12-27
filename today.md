# 今日のネタ

人間が通勤中などにここを書き換えてコミットする。実装Routineはこのファイルを読んで作業する。

- Day: 090
- 選んだ候補(backlog.mdのタイトルかURL): 0x0funky/agent-sprite-forge — 自然言語から2Dゲーム用スプライト・マップ・ブラウザゲームを生成するAgent Skills — https://github.com/0x0funky/agent-sprite-forge
- 補足メモ(あれば):
  - 出典: https://github.com/0x0funky/agent-sprite-forge (MIT。コード・ドキュメントのみ。生成物自体は利用した各画像/動画生成プロバイダーの利用規約に従う。2026-12-26分リサーチPR #312で発見・記録。本日2026-12-26時点のGitHub Trending Pythonで+519star/日)
  - 概要: Claude Code/Codex/Grok/Antigravity向けのAgent Skillsで、自然言語の指示から2Dゲーム用アセット(アニメーション付きキャラクタースプライト、衝突判定付きマップ、ブラウザで遊べる単一HTMLゲーム)を生成するパイプライン。人間が1枚の静止画を承認した後は、image-to-video生成→ゲート/マット処理→フレーム整列→ループ選定→仕上げという決定的なPythonスクリプト群(numpy/Pillow/scipy、ffmpeg)が自動でスプライトシートに変換し、Godot/Aseprite/Tiled/LDtk等にエクスポートする。
  - 日本語記事件数: Zenn 0件 / Qiita 0件 / note 0件(2026-12-26分リサーチPR #312で確認。検索した範囲では日本語記事は未検出。中国語のHackMDレビュー記事はある)。
  - **APIキー・前提条件についての重要な注意**: このツールの画像1枚生成・image-to-video生成の部分は、公式にOpenAI/Gemini/xAI/BytePlus/fal.aiいずれかの有料APIキー、またはサインアップ済みCodex/Antigravity/Grok CLIのサブスクリプション枠消費が前提になっている。ただし本リポジトリ自身にも、APIキー・CLIサインインのどちらも無い場合に使う**`codeart2d`という組み込みのコード描画フォールバック経路**があり(`rig_animate.py`で歩行サイクル等をコードから生成、`fx_build.py`でFXセット、`autotile_build.py`/`layout_build.py`でタイルセット・レイアウトを生成。画像生成モデル・APIクォータ不要)、本リポジトリの「当面は有料APIキー必須の候補を選ばない」方針に沿ってこちらを使う。自作のダミー画像を代用するのではなく、ツール公式のこのフォールバック経路をそのまま検証対象にすること。
    - ルーティングは`route_media.py`が担い、設定済みAPIキー→サインイン済みCLI→コード描画、の順で解決する。`forge_doctor.py`でどのキー・CLIが設定されているかを確認し、有料キー・CLIサインインを一切設定しない状態で`route_media.py resolve --kind image`等を実行し、実際に`codeart2d`経路に落ちることを確認する(README上は「no-route」扱いになるかコード描画が自動選択されるか明記がやや曖昧なため、`--route`相当のオプションでコード描画を明示的に指定できるかもコードを読んで確認する)。
    - `codeart2d`経由で生成したスプライト・FX・タイルセットが、ツール本来の決定的な後処理パイプライン(ゲーティング・ソフトマットキー処理・フレーム整列・ループ選定・仕上げ・Godot/Aseprite/Tiled/LDtk向けエクスポート)にそのまま乗るのか、それとも生成AI出力専用の経路なのかはREADMEだけでは未確定(`requirements-codeart.txt`や`skills/generate2dmedia/references/cli-routes.md`等を確認する必要がある)。乗らない場合は、`codeart2d`単体(画像生成モデル不要)で完結する範囲に検証を絞り、後処理パイプラインは生成AI出力前提の別経路であるという事実を正直に記事に書く。
    - それでもなお有料キー必須でしか検証できない部分が残る場合は、その旨とコード上の該当箇所を`results.md`に正直に記録する(CLAUDE.mdの「ライセンス・APIキー必須で試せなかった」に該当する、検証に直接関係する正直な制約として記事に書いてよい)。
  - 検証スコープ・手順(案):
    1. `experiments/day-090/`にライセンス確認(MIT。生成物は各プロバイダーのToS)・検証スコープ(有料APIキー・CLIサインインは一切使わず、組み込みの`codeart2d`コード描画フォールバックのみを使う)を明記したREADMEを作る。
    2. リポジトリをセットアップし(`pip install -r requirements.txt`、`requirements-codeart.txt`があれば併せて、ffmpeg導入)、`forge_doctor.py`でAPIキー・CLIサインインが未設定であることを確認する。
    3. `route_media.py`のルーティングロジックを読み、有料キー・CLI不在時に`codeart2d`へフォールバックする条件・明示的に指定する方法を把握した上で、`rig_animate.py`(歩行サイクル等)・`fx_build.py`・`autotile_build.py`/`layout_build.py`を実際に実行し、生成されたスプライト・FX・タイルセットを確認する。
    4. `codeart2d`の出力が後処理パイプライン(ゲート/マット/フレーム整列/ループ選定/仕上げ/エンジン向けエクスポート)に乗るかどうかをコード・ドキュメントで確認し、乗るなら実際に通して最終成果物(Godot/Aseprite/Tiled/LDtk向け等)を得る。乗らない場合はその旨を明記し、`codeart2d`単体の出力で検証を完結させる。
    5. 有料キー必須の生成AI経路(image-to-video等)は実行せず、それがツールの「本来の見栄え」とどう違うかを`results.md`に正直に記録する。
  - 記事化の切り口: 「2Dゲームアセット生成ツールに、有料APIキーなしで使える組み込みのコード描画フォールバック(`codeart2d`)がどこまで実用的に動くか」を正直に検証する。生成AI依存のツールを有料キーなしでどこまで検証できるかという本チャレンジ共通の切り口(day-089 future-agi等)とも接続する。
  - 注記: この候補は2026-11-14分・2026-12-26分(リサーチPR #312)の両方のリサーチでbacklog.mdに記録されていた(同一リポジトリ)。PR #312は既にmainにマージ済みのため、backlog.md側の該当2件の状態は本PRと同じブランチで「未選択→採用済み(day-090)」に更新済み。

状態: 設定済み
