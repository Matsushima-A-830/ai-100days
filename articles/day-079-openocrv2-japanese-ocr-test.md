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

実行環境はUbuntu 24.04で、CPUのみでの推論とGPU(RTX 5060 Ti)での推論の両方を試した。モデルカードの「Windows CPU inference」節に書かれた依存バージョンをそのままLinuxに適用した。

```bash
python3 -m venv .venv-day079
.venv-day079/bin/pip install torch==2.14.0 transformers==5.22.2 safetensors==0.8.0 \
    numpy==2.2.6 pillow==12.3.0 opencv-python-headless==5.0.0.93
```

インストールは特に追加の調整なく正常終了した。
ライセンスはGitHubリポジトリ直下の`LICENSE`(Apache License 2.0の標準全文)、Hugging Face側のモデルカードのfrontmatter(`license: apache-2.0`)の両方で確認した。
商用利用や改変に関する追加の制限記載はない。

GPUが必須かどうかはREADME上に明記がなかったため、実機で確認した。
`CUDA_VISIBLE_DEVICES=""`でGPUを見えなくしても、`torch.cuda.is_available()`が`False`の分岐(CPU)がそのまま通り、追加設定なしで動作した。
`trust_remote_code=True`はHugging Face上のPythonコードを取得して実行するため、`revision`でコミットを固定しておくと安心できる。

```python
import numpy as np
import torch
from PIL import Image
from transformers import AutoModel

REPO = "Yesianrohn/OpenOCRv2"
REVISION = "e315659c76f611c02b1062e11cc95d4d71aab605"  # 検証に使ったコミット
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

det = AutoModel.from_pretrained(REPO, subfolder="det", revision=REVISION, trust_remote_code=True).to(device).eval()
rec = AutoModel.from_pretrained(REPO, subfolder="rec_ctc", revision=REVISION, trust_remote_code=True).to(device).eval()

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

## 結果: CTCは4枚中3枚が完全一致、残り1枚も「〒」1文字の脱落のみ

CTC・AR両パイプラインで`det.ocr(image, rec, reading_order="layout")`を実行した。結果の全文は`experiments/day-079/results.md`に実行ログそのまま記録している。
CTCは単語間のスペースを詰めて出力することが多いため、スペースの有無は無視して原文と比べた。
CPUのみの実行とGPUありの実行で、認識結果のテキストは同じだった。

POP風画像(「本日限り50%OFF!!」「人気No.1のAIツールを徹底レビュー」など5行)は、CTC・ARとも**5行すべて完全一致**した。
句読点・%・¥記号まで含めて誤りはゼロだった。

名刺風画像(「株式会社テックラボ」「営業部 山田 太郎」「〒100-0001 東京都千代田区千代田1-1-1」など)では、CTC・ARとも**郵便番号マーク「〒」だけが脱落**し「100-0001」になった。人名・住所・電話番号・メールアドレスは完全に正しく認識された。
認識器の`config.json`にある出力文字の一覧(`characters`、CTCは19,685字、ARは19,687字)を調べると、「〒」はどちらにも含まれていなかった。
つまりこれは読み間違いではなく、このモデルはそもそも「〒」を出力できない。

見出し風画像(「Day 079: OpenOCRv2 を検証する」など)では、CTCは完全一致だったが、ARは「OpenOCRv2」を「0pen0CRv2」と誤認識した(大文字Oをゼロと取り違え、2箇所)。
論文ではARの方が精度志向のパイプラインとされているが、この4枚のサンプルではAR側のみに誤認識が出て、CTC側は誤認識ゼロだった(サンプル数4枚という条件下での結果であり、一般的な優劣の結論ではない)。

UIラベル風画像(「ログアウトしますか?」「[ はい ]  [ キャンセル ]」など)も、CTC・ARとも5行すべて完全一致だった。

まとめると、完全一致はCTCが4枚中3枚(見出し・POP・UIラベル)、ARが4枚中2枚(POP・UIラベル)だった。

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
| 推論時間(CPU) | 約2.6〜3.0秒 | 約2.7〜3.3秒 | 約0.27〜0.32秒 |

## 速度: CPUでは差がわずか、GPUではCTCが約60%速い

論文が報告する「CTCがARより43.4%高速」という傾向は、CPUでは方向としては出たものの差は3〜9%程度に留まった。
GPU(RTX 5060 Ti)で同じスクリプトを3回実行すると、差ははっきり出た。

| 画像 | CTC(3回) | AR(3回) |
| --- | --- | --- |
| POP | 0.150 / 0.201 / 0.191秒 | 0.369 / 0.393 / 0.365秒 |
| 名刺 | 0.180 / 0.187 / 0.199秒 | 0.504 / 0.451 / 0.428秒 |
| UIラベル | 0.135 / 0.157 / 0.176秒 | 0.726 / 0.442 / 0.308秒 |

最初に処理する見出し風画像はCUDAの初期化を含んで1秒前後かかるため、表から除いた。
9回の平均はCTCが0.175秒、ARが0.443秒で、CTCの処理時間はARの約4割だった。
GPUの機種が論文(RTX 3090)と違うので数値そのものは比べられないが、CTCの方が明確に速いという論文の主張と同じ方向の結果になった。
GPUがあれば、1画像あたりの時間はCPUのTesseract(約0.3秒)と同程度まで縮まる。

## 擬似劣化を加えても崩れにくかった

自作画像はきれいすぎるので、4枚それぞれに5種類の劣化を加えた計20パターンでも試した。
劣化は、5度の回転・ガウスぼかし・灰色背景とノイズ・縮小してJPEG品質15で保存・その全部入りの5種類である(スクリプトは`experiments/day-079/degrade_check.py`)。

| 劣化 | CTC | AR |
| --- | --- | --- |
| 回転5度 | 誤りなし | 「0pen0CRv2」 |
| ぼかし | 誤りなし | 「0pen0CRv2」 |
| ノイズ | 誤りなし | 「0pen0CRv2」 |
| JPEG品質15 | 「Open0CRv2」 | 「0pen0CRv2」「50%0FF」 |
| 全部入り | 誤りなし | 「0pen0CRv2」「50%0FF」「テックラポ」「techiab」 |

「〒」の脱落とスペースの差は除いて数えた。
20パターン中、CTCが誤ったのは1パターンの1文字だけで、ARは8パターンで誤った。
劣化させても、今回の画像ではCTCの方が誤りが少ないという傾向は変わらなかった。
ただしこれは合成画像に劣化を加えたものであり、実写真での検証ではない。

## まとめ

5000万パラメータ未満という軽量な構成で、CTCパイプラインは自作の日本語混在画像4枚のうち3枚を完全に正しく認識し、残り1枚も文字集合に無い「〒」1文字の脱落のみだった。
「精度志向」とされるARの方が誤りが多く、擬似劣化を加えた20パターンでもこの傾向は変わらなかった。
同じ画像でのTesseract(jpn+eng)は人名の誤認識や記号の破損など、実用上読み取れないレベルの誤りが複数箇所に出ており、精度面での差は実測でも明確だった。
CPUのみでは1画像あたり約3秒とTesseractより一桁遅いが、GPUを使えばCTCで0.2秒前後になる。
擬似劣化には強かったものの、手ブレ・斜め・背景ノイズのある実写真でどこまで精度が保たれるかは今回の範囲では確認できていない。

## 出典・ライセンス

- 論文: [OpenOCRv2 Technical Report](https://arxiv.org/abs/2612.19433)(arXiv:2612.19433)
- コード: https://github.com/Topdu/OpenOCR (Apache-2.0)
- 重み: https://huggingface.co/Yesianrohn/OpenOCRv2 (Apache-2.0)
