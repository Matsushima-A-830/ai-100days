# 今日のネタ

人間が通勤中などにここを書き換えてコミットする。実装Routineはこのファイルを読んで作業する。

- Day: 080
- 選んだ候補(backlog.mdのタイトルかURL): AlexsJones/llmfit — 自分のPCのスペックに合うLLM/量子化形式を一発診断するターミナルツール — https://github.com/AlexsJones/llmfit
- 補足メモ(あれば):
  - 出典: https://github.com/AlexsJones/llmfit (MIT。2026-12-16時点のGitHub Trending Rustで約41,300star・当日+204star)
  - 概要: CPU/RAM/GPU(NVIDIA CUDA・Apple Silicon・AMD ROCm・Intel OneAPI)を検出し、GGUF/AWQ/GPTQ/EXL2等の量子化形式ごとにメモリ使用量とtokens/secをメモリ帯域モデルから推定して、数百種のオープンLLM・プロバイダの中から自分のマシンに合うものをランキングするCLI/TUIツール。`llmfit benchmark`で実際のtok/sを計測しコミュニティリーダーボードにPRとして投稿する機能もある。READMEには「明示的に使った機能(モデルダウンロード・リーダーボード等)の時だけ外部通信する」と明記。
  - 日本語記事件数: Zenn 0件 / Qiita 0件 / note 0件(2026-12-16分リサーチPR #276で確認済み。GIGAZINE・promptquorum.com等の日本語紹介記事はあるがZenn/Qiita/note上の記事は未検出。本today.md更新時点でPR #276はまだmainに未マージ)
  - ライセンスについての方針: リポジトリのLICENSEファイルがMITであることを実装の最初に`experiments/day-080/README.md`で確認・記録すること。
  - APIキー・前提条件についての方針: **本チャレンジの方針(有料APIキー必須の候補を選ばない)に従い、クラウドAPIキーは使わない。** llmfit自体はハードウェア検出・推定のみでAPIキー不要。推定結果を実機で検証する段階でOllama/llama.cpp等のローカル推論を使う場合も追加APIキーは不要。GPUも必須ではない(CPU環境として検出・推定される設計)。
  - 検証スコープ・手順(案):
    1. `experiments/day-080/`にライセンス確認結果(LICENSEファイルの内容)を記録する。
    2. llmfitを導入し(`uvx llmfit`等、追加の有料APIキー不要な方法を選ぶ)、検証に使うマシン(Routine環境またはローカルPC)のハードウェアを検出させ、`llmfit recommend`の推奨結果(推定tok/s・メモリ使用量含む)を`results.md`にそのまま記録する。
    3. 推奨されたモデルのうち実際にローカルで動かせるものを1〜数点選び、Ollama/llama.cpp等で実際に動かして実測のtok/sを測定する。コマンド・実行結果をそのまま`results.md`に記録する。
    4. ツールの推定値(手順2)と実測値(手順3)を比較し、どの程度合っていたか・外れていたかを正直に書く。外れていた場合も「検証に直接関係する失敗」として書く。
    5. 動かなかった部分は失敗として正直に書く。ただしRoutineのクラウド実行環境固有の制約(ブラウザ不足・ネットワーク制限等)による失敗は記事には書かず、CLAUDE.mdの方針に従いローカル検証にエスカレーションする。
  - 記事化の切り口: 「ツールが予測したtok/s・メモリ使用量が、実際にモデルを動かした実測値とどれだけ一致するか」を一人称で検証する。ツールの推定ロジック(メモリ帯域モデル)を鵜呑みにせず、自分の環境での実測結果を主役にする。
  - 注記1: この候補は2026-12-16分のリサーチPR(#276、backlog.mdへの追記)で発見・記録した。本today.md更新時点でPR #276はまだmainに未マージのため、backlog.md側の状態更新(未選択→採用済み(day-080))はPR #276のマージ後に別途行うか、実装PR内で反映する(Day 074〜079と同じ扱い)。
  - 注記2: 同じPR #276には`microsoft/FreeHand`も候補として記載されていたが、2026-12-02分の候補(day-066で採用・検証済み、`articles/day-066-freehand-local-model-tool-calling.md`として公開済み)と重複していたため見送った(重複エントリはPR #276内で取り下げ済み)。

状態: 設定済み
