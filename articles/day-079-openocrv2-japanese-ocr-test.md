---
title: "5000万パラメータ未満のOCR「OpenOCRv2」を日本語混在画像で試した"
emoji: "🔎"
type: "tech"
topics: ["ai", "ocr", "python", "pytorch", "huggingface"]
published: false
---

## 今日のネタ: OpenOCRv2

[Topdu/OpenOCR](https://github.com/Topdu/OpenOCR)チームが2026-12-15に発表した軽量汎用OCR「OpenOCRv2」を検証した。
論文は[arXiv:2612.19433](https://arxiv.org/abs/2612.19433)(Hugging Face Daily Papersに掲載、37票)、コードは[GitHubリポジトリ](https://github.com/Topdu/OpenOCR)(Apache-2.0)、重みは[Yesianrohn/OpenOCRv2](https://huggingface.co/Yesianrohn/OpenOCRv2)(同じくApache-2.0)として公開されている。

テキスト検出器(約9.4Mパラメータ)+自己回帰型認識器AR(約36.7M、高精度志向)+CTC型認識器(約22.0M、速度志向)の3モデル構成で、合計5000万パラメータ未満ながら35タスクの評価でAR/CTC両パイプラインが8種の専用OCRシステムに対して上位2位を独占したと論文は報告している。
ICDARで最強ベースライン比+8.44pt、CC-OCRで+6.52pt、OCRBench v2で+5.71ptの改善、RTX 3090上でCTCパイプラインは1枚あたり256.39msとARより43.4%高速、という数字が論文に並ぶ。

筆者はこうしたベンチマーク上の数字をそのまま信じず、自分で用意した日本語混在の画像を実際にOCRさせて確かめることにした。
本チャレンジの方針に従い、有料APIキーは使わない。Hugging Faceからの重みダウンロードは匿名で可能で、追加のクラウドAPIは一切呼び出していない。

## なぜ「OpenOCRv2」で日本語を試すのか

PyPIには`openocr-python`という同名プロジェクトのパッケージが公開されているが、こちらは中国語/英語限定のパイプラインで日本語には対応していない。
今回検証する論文本体のモデル`Yesianrohn/OpenOCRv2`はこれとは別物で、AR/CTC両認識器とも10スクリプト・229言語対応を謳い、日本語を含むとモデルカードに明記されている。
この2つを混同すると日本語で動かせず詰まるので、ここは明確に区別しておく。

## 環境とライセンス確認

実行環境はGPUなしのUbuntu 24.04(CPUのみ)。モデルカードの「Windows CPU inference」節に書かれた依存バージョンをそのままLinuxに適用した。

```bash
python3 -m venv .venv-day079
.venv-day079/bin/pip install torch==2.14.0 transformers==5.22.2 safetensors==0.8.0 \
    numpy==2.2.6 pillow==12.3.0 opencv-python-headless==5.0.0.93
```

インストールは特に追加の調整なく正常終了した。
ライセンスはGitHubリポジトリ直下の`LICENSE`(Apache License 2.0の標準全文)、Hugging Face側のモデルカードのfrontmatter(`license: apache-2.0`)の両方で確認した。
商用利用や改変に関する追加の制限記載はない。

GPUの有無についてはREADME上に明記がなかったため、着手時に実機で確認した。
結果、`torch.cuda.is_available()`が`False`の分岐(CPU)がそのまま通り、追加設定なしで動作した。

```python
import numpy as np
import torch
from PIL import Image
from transformers import AutoModel

REPO = "Yesianrohn/OpenOCRv2"
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")  # 今回は常に "cpu"

det = AutoModel.from_pretrained(REPO, subfolder="det", trust_remote_code=True).to(device).eval()
rec = AutoModel.from_pretrained(REPO, subfolder="rec_ctc", trust_remote_code=True).to(device).eval()

with Image.open("page.jpg") as source:
    image = np.asarray(source.convert("RGB"))

result = det.ocr(image, rec, reading_order="layout")
print("\n".join(result["text"]))
```

モデル重みはHugging Face Hubから匿名ダウンロードで取得でき(APIキー不要)、`det`+`rec_ctc`+`rec_ar`の合計は約260MBだった。

## 検証用画像を自分で作る

実在の書籍や看板の写真は著作権の扱いが曖昧になるため、PIL(IPAゴシックフォント)で日本語混在のテキスト画像を4枚自作した。
見出し風・POP(広告)風・名刺風・UIラベル風の4パターンで、漢字・ひらがな・カタカナ・英数字・記号(%・¥・〒など)を混在させている。
生成スクリプトは`experiments/day-079/make_test_images.py`、画像は`experiments/day-079/test_images/`にある。

## 結果: 4枚中3枚は完全一致、1枚は記号1文字の脱落のみ

CTC・AR両パイプラインで`det.ocr(image, rec, reading_order="layout")`を実行した。結果の全文は`experiments/day-079/results.md`に実行ログそのまま記録している。

POP風画像(「本日限り50%OFF!!」「人気No.1のAIツールを徹底レビュー」など5行)は、CTC・ARとも**5行すべて完全一致**した。
句読点・%・¥記号まで含めて誤りはゼロだった。

名刺風画像(「株式会社テックラボ」「営業部 山田 太郎」「〒100-0001 東京都千代田区千代田1-1-1」など)では、CTC・ARとも**郵便番号マーク「〒」だけが脱落**し「100-0001」になった。人名・住所・電話番号・メールアドレスは完全に正しく認識された。

見出し風画像(「Day 079: OpenOCRv2 を検証する」など)では、CTCは完全一致だったが、ARは「OpenOCRv2」を「0pen0CRv2」と誤認識した(大文字Oをゼロと取り違え、2箇所)。
論文ではARの方が精度志向のパイプラインとされているが、この4枚のサンプルではAR側のみに誤認識が出て、CTC側は誤認識ゼロだった(サンプル数4枚という条件下での結果であり、一般的な優劣の結論ではない)。

UIラベル風画像(「ログアウトしますか?」「[ はい ]  [ キャンセル ]」など)も、CTC・ARとも5行すべて完全一致だった。

## 比較: Tesseract(jpn+eng)との差

同じ4枚の画像をTesseract 5.3.4(`tesseract-ocr-jpn`言語データ)でも実行した。

```bash
sudo apt-get install -y tesseract-ocr tesseract-ocr-jpn
tesseract experiments/day-079/test_images/03_business_card.png - -l jpn+eng
```

```
株式会社テックラボ

営業部 山田 ABB

7100-0001 東京都千代田区千代田1-1-1
TEL: 03-1234-5678 FAX: 03-1234-5679

Email: yamada@techlab. example. co. jp
```

人名「山田 太郎」が「山田 ABB」とまったく異なる文字列に誤認識され、「〒100-0001」の「〒」が「7」に化けた。
見出し風画像でも「OpenOCRv2」が「0penOCRv2」に、POP風画像では「人気No.1」が「ARNO. 1」へと完全に破綻した。
一方で処理時間はTesseractが1画像あたり0.27〜0.32秒と、OpenOCRv2(CPUで2.6〜3.2秒)より一桁速かった。

| 画像 | OpenOCRv2 CTC | OpenOCRv2 AR | Tesseract(jpn+eng) |
| --- | --- | --- | --- |
| 見出し | 完全一致 | "OpenOCRv2"を誤認識 | "OpenOCRv2"・"Topdu/OpenOCR"とも誤認識 |
| POP | 完全一致 | 完全一致 | "人気No.1"が完全に破綻 |
| 名刺 | 「〒」脱落のみ | 「〒」脱落のみ | 人名を誤認識、「〒」も誤認識 |
| UIラベル | 完全一致 | 完全一致 | 「ロ」脱落、括弧が破損 |
| 推論時間(CPU) | 約2.6〜3.0秒 | 約2.7〜3.2秒 | 約0.27〜0.32秒 |

論文が報告する「CTCがARより43.4%高速」という傾向は、CPU環境でも方向としては再現した(CTCが常にARよりわずかに速い)。
ただし実測での差は3〜9%程度に留まり、論文のGPU計測(RTX 3090)ほどの差は出なかった。CPU実行自体の絶対速度がボトルネックになっているためだと考えられる。

## まとめ

5000万パラメータ未満という軽量な構成で、自作の日本語混在画像4枚のうち3枚を完全に正しく認識し、残り1枚も記号1文字の脱落のみだった。
同じ画像でのTesseract(jpn+eng)は人名の誤認識や記号の破損など、実用上読み取れないレベルの誤りが複数箇所に出ており、精度面での差は実測でも明確だった。
一方でCPU実行時の速度はTesseractが一桁速く、GPUなしでの大量処理にはまだ分が悪い。
今回は自作の合成テキスト画像のみでの検証であり、手ブレ・斜め・背景ノイズのある実写真でどこまで精度が保たれるかは今回の範囲では確認できていない。

## 出典・ライセンス

- 論文: [OpenOCRv2 Technical Report](https://arxiv.org/abs/2612.19433)(arXiv:2612.19433)
- コード: https://github.com/Topdu/OpenOCR (Apache-2.0)
- 重み: https://huggingface.co/Yesianrohn/OpenOCRv2 (Apache-2.0)
