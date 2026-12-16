# Day 079: OpenOCRv2(Topdu/OpenOCR)— 日本語混在画像でのOCR検証

出典:
- 論文: [OpenOCRv2 Technical Report](https://arxiv.org/abs/2612.19433)(arXiv:2612.19433、Hugging Face Daily Papers 2026-12-15掲載・37票)
- コード: https://github.com/Topdu/OpenOCR (Apache-2.0)
- 重み: https://huggingface.co/Yesianrohn/OpenOCRv2 (Apache-2.0)

詳細な実行ログ・比較結果は [`results.md`](./results.md) を参照。

## 再現手順

```bash
# 1. 隔離環境を作る
python3 -m venv .venv-day079
.venv-day079/bin/pip install torch==2.14.0 transformers==5.22.2 safetensors==0.8.0 \
    numpy==2.2.6 pillow==12.3.0 opencv-python-headless==5.0.0.93

# 2. 検証用の日本語混在テスト画像を生成(IPAゴシックフォントが必要。Ubuntuなら ipafont-gothic パッケージ)
python3 experiments/day-079/make_test_images.py

# 3. OpenOCRv2(CTC/AR両パイプライン)で全画像を推論
#    HF_HOMEはHugging Faceのモデルキャッシュ先(初回のみ約260MBダウンロード、APIキー不要)
HF_HOME=/tmp/hf-cache-day079 .venv-day079/bin/python experiments/day-079/run_openocr.py

# 4. 比較用: Tesseract(jpn+eng)
sudo apt-get install -y tesseract-ocr tesseract-ocr-jpn
tesseract experiments/day-079/test_images/01_mixed_heading.png - -l jpn+eng
```

## ファイル構成

- `make_test_images.py` — 検証用の日本語混在テキスト画像を生成するスクリプト(PIL + IPAゴシック)
- `test_images/` — 生成された4枚のテスト画像
- `run_openocr.py` — OpenOCRv2のdet/rec_ctc/rec_arをロードし、各画像をOCRするスクリプト
- `tesseract_results/` — Tesseract(jpn+eng)での比較結果とメモ
- `results.md` — ライセンス確認・環境・実行ログ・比較結果のまとめ(検証の本体)

## 要点

- GPUなし(CPUのみ)の環境で、モデルカードが提示する「Windows CPU inference」向けの依存バージョンをそのままLinuxで使い、追加の調整なしに動作した。
- 自作の日本語混在テキスト画像4枚で検証した結果、OpenOCRv2(CTC/AR)はTesseract(jpn+eng)より明確に高精度だった。詳細は`results.md`参照。
- 有料APIキーは不要(Hugging Faceからの重みダウンロードは匿名で可能)。
