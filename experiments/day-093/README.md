# Day-093 — opendatalab/MinerU 検証

出典: https://github.com/opendatalab/MinerU

PDF/Office文書をLLM・RAG向けのMarkdown/JSONに変換するドキュメント解析エンジンMinerUを、
GPU・有料APIキーなしのローカルCPU推論で検証した。詳細な結果・ログは `results.md` を参照。

## 再現手順

```bash
cd experiments/day-093

# 1. venv作成とmineru導入
python3 -m venv .venv
.venv/bin/pip install -q uv
.venv/bin/uv pip install --python .venv/bin/python "mineru[core]>=4.0,<5"

# 2. モデルダウンロード(CPU向けonnxモデル、Hugging Face Hubから無認証取得)
.venv/bin/mineru-kit models download --tier basic -v

# 3. 検証用テストPDFを生成(IPAGothicフォントで日本語を正しく埋め込む)
.venv/bin/pip install -q reportlab matplotlib
.venv/bin/python make_test_pdf.py
# -> input/day093-test-doc.pdf が生成される

# 4a. デフォルト(auto)モードでパース: PDFのテキストレイヤーを直接抽出
.venv/bin/mineru-kit parse input/day093-test-doc.pdf -o output --tier basic -v

# 4b. 強制OCRモードでパース: ページを画像化してOCRモデルに通す
.venv/bin/mineru-kit parse input/day093-test-doc.pdf -o output_ocr --tier basic --ocr-mode ocr -v
```

`output/day093-test-doc.md` と `output_ocr/day093-test-doc.md` を見比べると、
`results.md` に記載した「"i"の前後に余分な空白が入る(autoモード)」「O/0の誤読(ocrモード)」
が再現する。

## ライセンス確認の再現

```bash
curl -sL https://raw.githubusercontent.com/opendatalab/MinerU/master/LICENSE.md
```

Apache License 2.0 + 追加条件(MAU 1億人超または月商2000万ドル超で商用ライセンス必要、
オンラインサービス提供時はattribution義務)。個人の技術検証目的では問題なし。

## 検証に使った素材

`make_test_pdf.py` が生成する3ページのPDF(見出し・日本語本文・表・LaTeX数式画像・
matplotlib製の折れ線グラフ・箇条書き・改ページを含む)。外部文書のライセンス問題を避けるため
すべて自作。初回生成時にreportlabのデフォルトフォントで日本語が描画できていなかった手戻りと、
その修正方法も `results.md` に記録している。
