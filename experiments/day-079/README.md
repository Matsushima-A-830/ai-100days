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

# 4. 擬似劣化画像(回転・ぼかし・ノイズ・JPEG圧縮)での頑健性チェック(ローカル検証で追加)
#    劣化画像は第2引数のディレクトリに保存される
HF_HOME=/tmp/hf-cache-day079 .venv-day079/bin/python -I experiments/day-079/degrade_check.py \
    experiments/day-079/test_images /tmp/day079-degraded

# 5. CPUに限定して測る場合
CUDA_VISIBLE_DEVICES="" HF_HOME=/tmp/hf-cache-day079 .venv-day079/bin/python experiments/day-079/run_openocr.py

# 6. 比較用: Tesseract(jpn+eng)
sudo apt-get install -y tesseract-ocr tesseract-ocr-jpn
tesseract experiments/day-079/test_images/01_mixed_heading.png - -l jpn+eng
```

## ファイル構成

- `make_test_images.py` — 検証用の日本語混在テキスト画像を生成するスクリプト(PIL + IPAゴシック)
- `test_images/` — 生成された4枚のテスト画像
- `run_openocr.py` — OpenOCRv2のdet/rec_ctc/rec_arをロードし、各画像をOCRするスクリプト(モデルのリビジョンを固定)
- `degrade_check.py` — テスト画像に擬似劣化を加えてCTC/ARで推論するスクリプト(ローカル検証で追加)
- `local-runs/` — ローカル検証(2026-12-16)の実行ログ(CPU再現・GPU計測・文字集合の確認・擬似劣化)
- `tesseract_results/` — Tesseract(jpn+eng)での比較結果とメモ
- `results.md` — ライセンス確認・環境・実行ログ・比較結果のまとめ(検証の本体)

## 要点

- GPUなし(CPUのみ)の環境で、モデルカードが提示する「Windows CPU inference」向けの依存バージョンをそのままLinuxで使い、追加の調整なしに動作した。
- 自作の日本語混在テキスト画像4枚で検証した結果、OpenOCRv2(CTC/AR)はTesseract(jpn+eng)より明確に高精度だった。完全一致はCTCが4枚中3枚、ARが4枚中2枚。詳細は`results.md`参照。
- 名刺風画像の「〒」脱落は、認識器の文字集合(`config.json`の`characters`)に「〒」が含まれないためだった。
- GPU(RTX 5060 Ti)ではCTCが1画像あたり平均0.175秒、ARが0.443秒で、CTCが約60%速かった(CPUでは差は3〜9%)。

## ローカル検証(2026-12-16 実施済み)

同じ手順をローカルPC(Ubuntu 24.04 / WSL2、RTX 5060 Ti)で再現し、CPUでの認識結果がすべて一致することを確認した。
GPUでの推論時間、認識器の文字集合、擬似劣化画像20パターンでの頑健性を追加で検証した。結果は`results.md`の8.を参照。
Tesseractとの比較はローカルでは再現していない。
- 有料APIキーは不要(Hugging Faceからの重みダウンロードは匿名で可能)。
