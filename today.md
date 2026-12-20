# 今日のネタ

人間が通勤中などにここを書き換えてコミットする。実装Routineはこのファイルを読んで作業する。

- Day: 083
- 選んだ候補(backlog.mdのタイトルかURL): FlashML-org/FreeToken — 消費者向けGPUで超大規模MoEモデルを動かすエッジネイティブ推論エンジン — https://github.com/FlashML-org/FreeToken
- 補足メモ(あれば):
  - 出典: https://github.com/FlashML-org/FreeToken (本日GitHub Trendingで+73star/日。論文 https://arxiv.org/abs/2608.16157)
  - 概要: GPU・CPU・ホストメモリを一つの弾力的な推論基盤として扱い、290B+級のフロンティアMoEを消費者向けGPUで動かすことを狙うエッジネイティブ推論エンジン。bandwidth-adaptiveなCPU-GPU協調実行・エキスパートのLRUオフロードキャッシュ・OpenAI/Anthropic互換API。Apache-2.0。
  - 日本語記事件数: Zenn 0件 / Qiita 0件 / note 0件(2026-12-19分リサーチPR #286で確認)。
  - ライセンスについての方針: リポジトリのLICENSEがApache-2.0であることを`experiments/day-083/README.md`で確認・記録する。
  - APIキー・前提条件についての方針: **GPUが必須のためローカルPCでの検証が前提**(Routineのクラウド環境では完結しない)。有料APIキー・クラウドGPUは使わず、ローカルのRTX 5060 Ti(16GB)と無料の公開重み(gpt-oss-20b等)のみで検証する。
  - 検証スコープ・手順(案):
    1. `experiments/day-083/`にライセンス確認とハードウェア・検証スコープを明記したREADMEを作る。
    2. FreeTokenをローカルにインストールし、`ft serve`で手元のGPUに載る最大規模のMoE(gpt-oss-20b, MXFP4)を起動する。
    3. OpenAI互換APIで応答を確認し、`ft bench serve`(gsm8k)でprefill/decode速度を実測する。VRAM/RAM使用量も記録する。
    4. 看板の290B級は手元のRAMに載らないため検証範囲外とし、その旨を正直に明記する。offload機構は手元で動く最大規模で確認する。
    5. 動かなかった部分・ハマりどころ(依存のyank・大物wheelのDL・Blackwellのarch検出など、読者が同じハードウェアで遭遇しうるもの)は正直に書く。
  - 記事化の切り口: 「290BをゲーミングPCで」の看板の手前にある中核(16GBのGPUに載り切らないMoEをRAMに逃がして動かすoffload機構)を、自分の16GBのGPUで実測して確かめる。看板の数字そのものではなく、手元で届く範囲の事実を積む。
  - 注記: この候補は2026-12-19分のリサーチPR(#286、backlog.mdへの追記)で発見・記録した。本実装PR作成時点でPR #286はmainに未マージのため、backlog.md側の状態更新(未選択→採用済み(day-083))はPR #286のマージ後に別途行う(Day 074〜082と同じ扱い)。本PRではbacklog.mdを変更せず、#286との競合を避ける。

状態: 設定済み
