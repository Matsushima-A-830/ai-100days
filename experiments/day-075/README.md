# Day 075: google-research/harness2

対象: https://github.com/google-research/harness2 (Apache-2.0)

モデル本体の重みは固定したまま、システムプロンプト・ガードレール・メモリ・ツール使用方針・
サブエージェント・スキル・スクリプト・プラグインという「ハーネス」8要素だけを
propose(改善案を出す)→probe(小規模に試す)→compose(取り込む)のループで自己改善させる
フレームワーク。論文「Harness²: Recursive Agent Harnessing for an Open World」
(arXiv:2610.14224)の公式コード。

今回検証したのは、README記載の**モデル呼び出し無しのローカルデモ**(`harness2-demo`)のみ。
実際のLLM(Vertex AI経由のGemini/Claude、またはCodex)を使ったフルベンチマーク(JobBench/LAB/
WorkBuddy-Bench)は行っていない。結果は`results.md`を参照。

## ライセンス

- 本体 `google-research/harness2`: Apache-2.0 (リポジトリ直下の`LICENSE`で確認)
- 検証したローカルデモ(`harness2-demo`)はサードパーティのベンチマークコード
  (`third_party/`配下のJob-Bench/harvey-labs/workbuddy-bench由来の各ランナー)を一切使わない
  ため、今回の検証範囲ではそれらの個別ライセンス〈Apache-2.0 / MIT / Tencent独自ライセンス〉は
  関係しない(未使用)。参考までに記載: `third_party/README.md` と `dependencies/README.md`。

## 前提条件

- 検証したコミット: `6868817518876de8fd170c6a8354daca273b6191` (2026-11-01)
- Python 3.12 (README推奨)、[uv](https://docs.astral.sh/uv/) でインストール
- APIキー不要・GPU不要。ローカルデモは「決定的(スクリプトで固定された)エディタ + 実際の
  Pythonサブプロセス実行」で動く設計(README: "The local demo runs both recursion modes with
  deterministic editors and real Python executions. It requires no model credentials.")。
- 実際のLLM(Vertex AI / Codex)を使うフルベンチマークは今回スコープ外
  (本チャレンジの方針: 有料APIキー必須の候補を選ばない。詳細は`results.md`参照)。

## セキュリティ上の注意

READMEの「Web access」節に「Executor network access is unrestricted, and Codex runs with its
sandbox disabled」との記載がある。これはCodex実行者を使うモデルバックエンドのベンチマーク実行に
関する注意であり、今回検証した`harness2-demo`は

- Codexを使わず、OpenCode系の決定的ローカルアダプタ(`DemoAdapter`/`DemoProposer`)のみを使用。
- 実行するサブプロセス(`scripts/summarize.py`)は`config.scrub_env()`でプロバイダの認証情報
  (`ANTHROPIC_API_KEY`等)を環境変数から除去した状態で呼ばれる(`harness2/config.py`)。
- 外部ネットワークへのアクセスを行うコードパスは無い(ローカルCSVを読んでローカルで合計するだけ)。

という理由で、今回の検証範囲ではネットワーク制限なしでも安全と判断して実行した。
フルベンチマーク(Codex実行者経由)を試す場合は、READMEの指示通りネットワーク制限を設定すること。

## 再現手順

```bash
cd /tmp  # 自分の作業ディレクトリ任意の場所
git clone https://github.com/google-research/harness2.git
cd harness2
git checkout 6868817518876de8fd170c6a8354daca273b6191  # 検証時点のコミット

uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -e '.[render]'

# ローカルデモ(モデル呼び出し無し、APIキー不要)
harness2-demo --output runs/demo --k 2
cat runs/demo/demo.json

# 同じコマンドを再実行するとレジューム(完了済みタスクはskip)されることも確認した
harness2-demo --output runs/demo --k 2
```

実行結果・Before/Afterの詳細・各候補の`answer.txt`は`results.md`と`evidence/`を参照。
`evidence/`には`runs/demo/`配下から抜き出した実際の出力ファイル
(demo.json(初回実行)・demo-resume.json(再実行時のレジューム出力)、base/composed後の`summarize.py`とその差分、各候補の`answer.txt`、
蓄積された改善メモ`EXPERIENCE.md`)を保存している。
ダウンロードしたリポジトリ本体(`google-research/harness2`のソース、約77MB)と
作成した仮想環境(`.venv`)は検証用の一時物のためコミットしていない。
上記コマンドで同じコミットから再現できる。
