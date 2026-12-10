# Day 073: cactus-compute/cactus

対象: https://github.com/cactus-compute/cactus (Apache-2.0)

`pip install cactus-compute`1本で、ツール呼び出し用の小型LLM「Needle(needle3)」、
音声認識「Whistle」、画像説明「Mirage」の3モダリティをCPUだけで動かせると主張する
エッジAI向けPythonライブラリ。実際にインストールして3モダリティすべてを動かし、
README記載の7言語(英独仏西伊蘭波)に日本語が含まれない点を実機で確認した。
結果は`results.md`を参照。

## ライセンス

- パッケージ本体 `cactus-compute` (PyPI, v4.3.1): Apache-2.0 (`pip show cactus-compute`で確認)
- モデル重み(Hugging Face, いずれも初回実行時に自動ダウンロード):
  - `Cactus-Compute/needle3`: Apache-2.0 (モデルカードの `License: apache-2.0`)
  - `Cactus-Compute/whistle`: Apache-2.0 (モデルカードの `License: apache-2.0`)
  - `Cactus-Compute/mirage`: 同リポジトリ配下、READMEの記載に基づきApache-2.0扱い(個別モデルカード未確認)
  - `Cactus-Compute/cactus` (ランタイム本体, manylinux wheel): Apache-2.0

## 前提条件

- APIキー不要。GPU不要(今回はCPUのみの環境で検証)。
- Python 3.13 (Routine実行環境。README上の要件は3.9以降)。
- `cactus-mlx`(Apple Silicon専用)は今回未検証(環境になし、コア機能の検証を優先)。

## 再現手順

```bash
cd ai-100days
python3 -m venv .venv-day073
.venv-day073/bin/pip install --upgrade pip
.venv-day073/bin/pip install cactus-compute

# 1) Needle: ツール呼び出し(agentic loop)
.venv-day073/bin/python experiments/day-073/run_needle.py    # 共有インスタンスでの文脈持ち越し確認
.venv-day073/bin/python experiments/day-073/run_needle2.py   # クエリごとに新規インスタンス

# 2) Whistle: 音声認識(日本語・英語)
.venv-day073/bin/python experiments/day-073/run_whistle.py

# 3) Mirage: 画像説明
.venv-day073/bin/python experiments/day-073/run_mirage.py

# 4) 3モダリティのロード時間・推論時間(各3回)
.venv-day073/bin/python experiments/day-073/run_timing.py
```

- 初回実行時にHugging Face Hubから各モデル重みが自動ダウンロードされる
  (合計約72MB、`du -sh ~/.cache/huggingface/hub`で確認)。2回目以降は
  `HF_HUB_OFFLINE=1`を付けても動くことを確認済み(オフライン動作の主張どおり)。
- `.venv-day073/`はコミットしない(`.gitignore`の`.venv*/`で除外済み)。
- 音声サンプルは`experiments/day-072/audio/`からコピーした、
  `CohereLabs/cohere-transcribe-2.0`(Apache-2.0)公式リポジトリ同梱のFLEURSテスト音声
  (`experiments/day-073/audio/`、16kHzモノラルWAV)。日本語2本・英語2本。
- 画像は著作権的に問題のない自作画像(PILで生成した図形・テキストの合成画像、
  `experiments/day-073/images/`)を使用した。

## 出力ファイル

- `local/needle_results.json`: 同一エージェントインスタンスを使い回した場合の挙動
- `local/needle_results_fresh.json`: クエリごとに新規インスタンスを作った場合の挙動
- `local/whistle_results.json`: 日本語・英語音声の文字起こし結果(auto-detect/明示指定)
- `local/mirage_results.json`: 画像説明結果
- `local/timing_results.json`: 3モダリティのロード時間・推論時間(各3トライアル)
- `local/ryzen7700/`: 上記5本をローカルPC(AMD Ryzen 7 7700、WSL2、Python 3.14.7)で再実行した出力(`results.md`セクション5)
