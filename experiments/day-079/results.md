# Day 079: OpenOCRv2(Topdu/OpenOCR)検証結果

対象: [Topdu/OpenOCR](https://github.com/Topdu/OpenOCR)(コード、Apache-2.0)が2026-12-15に発表した軽量汎用OCR「OpenOCRv2」。
論文: [arXiv:2612.19433](https://arxiv.org/abs/2612.19433)(Hugging Face Daily Papers掲載、37票)。
重み: [Yesianrohn/OpenOCRv2](https://huggingface.co/Yesianrohn/OpenOCRv2)。

## 0. ライセンス確認

- GitHubリポジトリ `Topdu/OpenOCR` 直下の `LICENSE`: Apache License 2.0の標準全文(例外記載なし)。
- Hugging Face `Yesianrohn/OpenOCRv2` のモデルカード(`README.md` frontmatter): `license: apache-2.0` と明記。
  Hugging Face API(`GET /api/models/Yesianrohn/OpenOCRv2`)の `cardData.license` でも `apache-2.0` を確認済み。
- → コード・重みとも Apache-2.0。商用・改変・再配布に関する追加制限の記載なし。

## 1. 実行環境

- OS: Ubuntu 24.04(本Routineのクラウド実行環境)
- GPU: なし(`nvidia-smi` が存在せず、CPUのみ)
- Python: 3.13.18(`python3 -m venv .venv-day079`で隔離)
- 依存パッケージ(Hugging Faceモデルカード「Windows CPU inference」節の指定バージョンをそのままLinuxで使用。問題なくインストール・動作した):

```
torch==2.14.0
transformers==5.22.2
safetensors==0.8.0
numpy==2.2.6
pillow==12.3.0
opencv-python-headless==5.0.0.93
```

```
$ python3 -m venv .venv-day079
$ .venv-day079/bin/pip install torch==2.14.0 transformers==5.22.2 safetensors==0.8.0 numpy==2.2.6 pillow==12.3.0 opencv-python-headless==5.0.0.93
(exit code 0, 正常終了。torchのダウンロードに数分かかった)
```

モデル重みはHugging Face Hubから匿名ダウンロード(APIキー不要)。合計約260MB(`det`36MB + `rec_ctc`85MB + `rec_ar`141MB、モデルカード記載のサイズとほぼ一致)。

## 2. CPUでの動作確認

モデルカードのサンプルコードどおり `AutoModel.from_pretrained(..., trust_remote_code=True).to("cpu").eval()` で読み込める。
GPUの有無をREADMEは明記していなかったが、**実機確認の結果、CPUのみで追加設定なしに動作した**(`torch.cuda.is_available()` が `False` の分岐がそのまま通る)。

```
$ HF_HOME=/tmp/hf-cache-day079 .venv-day079/bin/python experiments/day-079/run_openocr.py 01_mixed_heading.png
device = cpu
detector loaded in 7.8s   # 初回はダウンロード込み。2回目以降(キャッシュ済み)は1.5〜2.0s
ctc recognizer loaded in 3.9s   # 2回目以降は0.2s
ar recognizer loaded in 4.6s    # 2回目以降は0.2s
```

## 3. 検証用画像

著作権のある実写真・スクリーンショットは使わず、`experiments/day-079/make_test_images.py` でPIL(IPAゴシックフォント)により自作した
日本語混在のテキスト画像4枚を使用(`experiments/day-079/test_images/`)。

1. `01_mixed_heading.png` — 見出し風(日本語+英数字+記号混在)
2. `02_pop_style.png` — POP/広告風(漢字・ひらがな・カタカナ・%・¥・数字混在)
3. `03_business_card.png` — 名刺風(人名・住所・電話番号・メールアドレス、小さめフォント)
4. `04_ui_labels.png` — UIラベル風(短文の集合、括弧・記号混在)

## 4. OpenOCRv2 実行結果(CTC / AR 両パイプライン)

コマンド: `HF_HOME=/tmp/hf-cache-day079 .venv-day079/bin/python experiments/day-079/run_openocr.py <画像名>`
(内部で `det.ocr(image, rec, reading_order="layout")` を呼ぶ。スクリプト全文は `run_openocr.py`)

### 01_mixed_heading.png

原文:
```
海外AIネタ100日チャレンジ
Day 079: OpenOCRv2 を検証する
GitHub: Topdu/OpenOCR
License: Apache-2.0
```

CTC(2.621秒、推論のみ、CPU):
```
海外AIネタ100日チャレンジ            score=1.000
Day 079:OpenOCRv2を検証する         score=0.977
GitHub: Topdu/OpenOCR               score=0.978
License:Apache-2.0                  score=1.000
```

AR(2.742秒、推論のみ、CPU):
```
海外AIネタ100日チャレンジ            score=0.934
Day 079:0pen0CRv2 を検証する        score=0.885   ← "OpenOCRv2"を"0pen0CRv2"と誤認識(O→0×2回)
GitHub: Topdu/OpenOCR               score=0.910
License: Apache-2.0                 score=0.912
```

**この画像ではAR(精度重視と説明されるパイプライン)がCTC(速度重視)より誤認識し、スコアも低かった。**
CTCは完全一致(スペース・大文字小文字の違いを除く)。

### 02_pop_style.png

原文:
```
本日限り50%OFF!!
人気No.1のAIツールを徹底レビュー
軽量モデルなのに高精度を実現
価格: ¥1,980(税込)
在庫残りわずか3点
```

CTC(2.955秒)・AR(3.107秒)とも**5行すべて完全一致**(句読点・記号含む)。スコアはCTCが0.977〜1.000、ARが0.908〜0.953。

### 03_business_card.png

原文:
```
株式会社テックラボ
営業部 山田 太郎
〒100-0001 東京都千代田区千代田1-1-1
TEL: 03-1234-5678  FAX: 03-1234-5679
Email: yamada@techlab.example.co.jp
```

CTC(2.946秒)・AR(3.240秒)とも、**郵便番号マーク「〒」だけが両パイプラインで脱落**し「100-0001」になった。
それ以外(人名「山田太郎」・住所・電話番号・メールアドレス)は完全に正しく認識された。スコアはCTCが0.991〜1.000、ARが0.902〜0.952。

### 04_ui_labels.png

原文:
```
設定 > アカウント情報
ログアウトしますか?
[ はい ]  [ キャンセル ]
通知: 新着メッセージが3件あります
最終更新: 2026年12月15日 05:27
```

CTC(2.839秒)・AR(2.913秒)とも**5行すべて完全一致**(括弧内のスペースは詰まって認識されるが欠落なし)。
スコアはCTCが0.985〜1.000、ARが0.913〜0.950。

## 5. 比較のまとめ(OpenOCRv2 CTC vs AR vs Tesseract)

| 画像 | OpenOCRv2 CTC | OpenOCRv2 AR | Tesseract(jpn+eng) |
| --- | --- | --- | --- |
| 01 見出し | 完全一致 | "OpenOCRv2"誤認識 | "OpenOCRv2"→"0penOCRv2"、"Topdu/OpenOCR"も誤認識 |
| 02 POP | 完全一致 | 完全一致 | "人気No.1"→"ARNO. 1"(完全に破綻)、¥記号誤認識 |
| 03 名刺 | 「〒」脱落のみ | 「〒」脱落のみ | 人名「山田太郎」→「山田 ABB」(誤認識)、「〒」→「7」 |
| 04 UIラベル | 完全一致 | 完全一致 | 「ログアウト」の「ロ」が脱落、閉じ括弧が破損 |
| 推論時間(CPU, 1画像あたり) | 約2.6〜3.0秒 | 約2.7〜3.2秒(CTCよりやや遅い) | 約0.27〜0.32秒(大幅に高速) |

**所感(実測ベース)**: 4枚中3枚でOpenOCRv2は検出・認識とも完全に正しく、残り1枚も記号1文字(〒)の脱落のみだった。
Tesseract(jpn+eng)は同じ4枚で人名の誤認識や記号の破損など、実用上読み取れないレベルの誤りが複数箇所に出た。
一方でTesseractは1画像あたり0.3秒前後とOpenOCRv2(CPUで2.6〜3.2秒)より一桁速い。
論文が報告する「CTCがARより43.4%高速」という傾向はCPUでも方向としては再現した(CTCが常にARよりわずかに速い)が、
差は実測で3〜9%程度に留まり、論文のGPU計測(RTX 3090)ほど大きくは出なかった。
また「ARの方が高精度」という設計上の想定に反し、今回の4枚では**AR側のみが1箇所誤認識し、CTC側は誤認識ゼロ**だった
(サンプル数4枚・CPU推論という条件での結果であり、一般的な優劣を結論づけるものではない)。

## 6. PyPI版 `openocr-python` との違い

- `openocr-python`(PyPIパッケージ、CLI `openocr --task ocr`)は中国語/英語限定のパイプラインであり、今回の目的(日本語混在画像)には使えない。
  そのため本検証では使用していない(今回のtoday.mdの指示どおり未使用)。
- 論文本体のモデルである `Yesianrohn/OpenOCRv2`(Hugging Face `transformers` 経由、`AutoModel.from_pretrained(..., trust_remote_code=True)`)は
  AR/CTC両認識器とも10スクリプト・229言語対応をモデルカードに明記しており、日本語を含む。今回はこちらを使用した。

## 7. Routine環境の制約によりローカル検証が必要な点

- 今回の検証は上記のとおりCPUのみで完結し、GPUに関するRoutine環境固有の制約は発生しなかった。
- ただし「自作の合成テキスト画像」ではなく、実際の書籍の表紙・看板・スクリーンショットなど**手ブレ・斜め・背景ノイズのある実写真**でも
  同様の精度が出るかは未検証。人間のローカル環境で実写真を使った追加検証を推奨する(再現手順は`README.md`参照)。
