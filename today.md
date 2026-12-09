# 今日のネタ

人間が通勤中などにここを書き換えてコミットする。実装Routineはこのファイルを読んで作業する。

- Day: 073
- 選んだ候補(backlog.mdのタイトルかURL): cactus-compute/cactus — テキスト/音声/画像をワンパッケージでローカル実行するエッジAI向けPythonライブラリ — https://github.com/cactus-compute/cactus
- 補足メモ(あれば):
  - 出典: https://github.com/cactus-compute/cactus (Apache-2.0。2026-12-09のGitHub Trending Pythonで+73star/日、累計15,328star)
  - 概要: `pip install cactus-compute`だけで、ツール呼び出し・構造化データ抽出用の小型LLM「Needle」、7言語対応の音声認識「Whistle」、画像説明用の「Mirage」の3モダリティをローカルCPUで実行できるPythonライブラリ。追加で`cactus-mlx`を入れるとApple Silicon上でのLLM実行にも対応する。初回実行時にモデル重みを自動ダウンロード・キャッシュし、以後はオフラインで動く。
  - 日本語記事件数: Zenn 0件 / Qiita 0件(Whistleコンポーネントへの言及が1件あるがcactus-compute/cactus本体の検証記事ではない) / note 1件(画像認識コンポーネント「Mirage」単体の紹介記事のみ。cactus本体や音声・ツール呼び出しを含めた検証記事は未検出)(2026-12-09分リサーチPR #250で確認済み)
  - ライセンスについての方針: ルート・各コンポーネントともにApache-2.0(README記載)。実装の最初に実際にインストールされる`cactus-compute`パッケージとダウンロードされる各モデル重みのライセンス表記を`experiments/day-073/README.md`に記録すること。
  - APIキー・前提条件についての方針: APIキー不要。GPU不要(CPUで動作し、GPUが無いこと自体は検証を妨げない)。Python 3.9以降が前提(MLX機能を使う場合はPython 3.12以降かつApple Silicon必須だが、今回はコア機能の検証を優先しMLXは任意とする)。初回実行時のモデル重みダウンロードがRoutine実行環境のネットワーク制限等でブロックされた場合は、CLAUDE.mdの「Routine環境の制約」の分類に従いローカル検証にエスカレーションする。
  - 検証スコープ・手順(案):
    1. `experiments/day-073/` にライセンス確認結果(上記)を記録する。
    2. `pip install cactus-compute`で導入し、READMEのツール呼び出し例(`@cactus.tool`デコレータ+`Cactus(tools=[...]).run(...)`)を実際に動かし、日本語・英語それぞれの指示文に対する動作を`results.md`に記録する。
    3. 音声認識(Whistle)を`cactus.transcribe("clip.wav")`で試す。対応言語に日本語が含まれていない(英独仏西伊蘭波の7言語)とREADMEに明記されているため、著作権的に問題のない音声サンプル(自分の声の録音など)で日本語音声と対応言語内の音声の両方を試し、実際にどう劣化する/失敗するかを具体的に記録する。
    4. 画像説明(Mirage)を`cactus.Mirage().describe("photo.png")`で試す。著作権的に問題のない画像(自分で撮影した写真など)で複数枚試し、出力の精度・傾向を記録する。
    5. 3モダリティそれぞれの初回ロード時間・推論時間(CPU実測値)を記録する。
    6. 実行結果(コマンド・出力・エラーがあればそのまま)をすべて`results.md`に記録する。動かなかった場合も失敗として正直に書く。
  - 記事化の切り口: 「1つのpipパッケージでツール呼び出し・音声認識・画像説明がすべてローカルCPUで動く」という点を、各モダリティの入力/出力をそのまま並べてBefore/After的に見せる。Whistleの対応言語に日本語が含まれない点を実際に試した結果(失敗の具体的な出力)を検証に直接関係する失敗として記事の軸にする。
  - 注記: この候補は2026-12-09分のリサーチPR(#250、backlog.mdへの追記)で発見・記録した。本today.md更新時点でPR #250はまだmainに未マージのため、backlog.md側の状態更新(未選択→採用済み(day-073))はPR #250のマージ後に別途行うか、実装PR内で反映する。

状態: 設定済み
