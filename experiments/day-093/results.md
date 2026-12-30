# Day-093 results.md — opendatalab/MinerU 検証結果

## 検証環境

- 実行環境: Routineのクラウド実行コンテナ(Linux, CPU推論のみ、GPU無し)
- Python 3.13.18 / `mineru` 4.5.7 (PyPI, `uv pip install "mineru[core]>=4.0,<5"` で導入。
  `[core]` extraは存在せず warning が出たが本体のインストール自体は成功した)
- CLI: `mineru-kit`(パッケージの entry points には `mineru` / `mineru-kit` / `mineru-api` /
  `mineru-openai-server` などが登録されている。`mineru-kit parse` がtoday.mdメモにある
  「`mineru-kit parse`」コマンドに該当する)
- モデル取得元: Hugging Face Hub(`mineru-kit models download --tier basic` で
  `MinerU-4.5_models_onnx` を取得。初回ダウンロードは認証なしで成功)
- nproc=4, メモリ15GiB(コンテナのリソース上限)

## ライセンス確認

現行の `LICENSE.md`(2026-06頃にAGPLv3から変更されたもの)を実際に取得して読んだ。

> MinerU is licensed under Apache License 2.0 and is subject to the additional terms below.

追加条件の要点:

1. **商用利用自体は無償。** ただし「月間アクティブユーザー(MAU)が1億人超」または
   「月間売上高が2000万米ドル超」のいずれかに該当する場合のみ、別途商用ライセンスの取得が必要。
2. 第三者向けにMinerUを使ったオンラインサービスを提供する場合、サービス画面または公開ドキュメントに
   MinerU使用の明記が必要(attribution義務)。
3. 上記に違反した場合、ライセンスは自動的に終了する。

→ 個人の技術検証・記事執筆という本シリーズの利用目的では、上記いずれの閾値・義務にも抵触しない
(オンラインサービスとして第三者提供はしていない)。ライセンス面で採用に問題はないと判断した。

## 検証に使った文書

外部文書のライセンス問題を避けるため、見出し・本文(日本語)・表・LaTeX数式画像・matplotlib製の
折れ線グラフ図版・箇条書き・改ページをすべて含む3ページのPDFを自作した
(`make_test_pdf.py` → `input/day093-test-doc.pdf`)。

**重要な手戻り:** 1回目に生成したPDFでは、reportlabのデフォルトフォント(Helvetica)に
日本語グリフが無いため、日本語部分がすべて四角(tofu)として描画されてしまっていた
(`pdftoppm`でページをPNG化して目視確認し発覚)。これはMinerU側の問題ではなく、
こちらのテストPDF生成スクリプトの不備である。IPAGothic(`/usr/share/fonts/truetype/fonts-japanese-gothic.ttf`、
システムにプリインストール済み)をreportlab/matplotlib双方に登録し直し、ページ画像を目視確認した上で
日本語が正しく描画されることを確認してから検証を実施した。

## 実行コマンドと結果

### 1. インストール

```
$ pip install uv
Successfully installed uv-0.14.0

$ python3 -m venv .venv
$ .venv/bin/pip install -q uv
$ .venv/bin/uv pip install --python .venv/bin/python "mineru[core]>=4.0,<5"
...
 + mineru==4.5.7
...
warning: The package `mineru==4.5.7` does not have an extra named `core`
```
(warningは出るがインストール自体は成功。以降は `mineru[core]`ではなく`mineru` のみで同じ)

### 2. モデルダウンロード

```
$ .venv/bin/mineru-kit models download --tier basic -v
Fetching 15 files: 100%|██████████| 15/15 [00:01<00:00,  7.61it/s]
MinerU-4.5_models_onnx: /root/.mineru/models/MinerU-4.5_models_onnx
Downloaded models for tier basic.
```
(Hugging Face Hubから無認証でダウンロードでき、API キー不要。所要時間2秒未満)

### 3. パース実行(デフォルト `--ocr-mode auto`: PDFのテキストレイヤーを直接抽出するモード)

```
$ .venv/bin/mineru-kit parse input/day093-test-doc.pdf -o output --tier basic -v
...
Layout Predict: 100%|██████████| 3/3 [00:01<00:00, 2.49it/s]
MFR Predict: 100%|██████████| 1/1 [00:00<00:00, 2.10it/s]
OCR-det: 100%|██████████| 16/16 [00:00<00:00, 67.72it/s]
OCR-rec Predict: 100%|██████████| 1/1 [00:00<00:00, 52.40it/s]
model_list infer finished, file_suffix=pdf, pages=3, cost=4.751259s, speed=0.631 page/s
Parsed 1 input(s).
```

### 4. パース実行(`--ocr-mode ocr`: ページ画像化してOCRモデルに通す強制OCRモード)

```
$ .venv/bin/mineru-kit parse input/day093-test-doc.pdf -o output_ocr --tier basic --ocr-mode ocr -v
...
OCR-rec Predict: 100%|██████████| 22/22 [00:00<00:00, 31.77it/s]
model_list infer finished, file_suffix=pdf, pages=3, cost=5.287289s, speed=0.567 page/s
Parsed 1 input(s).
```

いずれもCPU推論・4コアで3ページ5秒前後(0.57〜0.63 page/s)。GPUなし・APIキーなしで完走した。

## 変換精度: うまくいった点

- 見出し(`#`〜`#####`相当)・本文段落・箇条書き・改ページをまたいだ段落は、auto/ocr両モードとも
  Markdownとして正しい構造を保って変換された。
- 表(4行×4列、ヘッダー色付き)は罫線・セル内容ともにMarkdownテーブル記法へ正確に変換された
  (両モードで完全一致)。
- 折れ線グラフの図版は、画像(WebP形式のBase64データURI)としてMarkdown内に埋め込まれた。
  画像内のテキスト(軸ラベル等)をMarkdownテキストとして抽出することはせず、画像として保持する
  挙動だった(Qiita記事が指摘する「図表は画像として抽出される」という限界点と一致する実例を
  自分の目で確認できた)。
- 数式はLaTeXとして認識され、`$$ ... $$` のブロック数式として出力された(後述の文字間隔の問題を除けば、
  Attention機構の数式構造自体(分数・平方根・上付き文字・丸括弧の入れ子)は壊れずに認識できていた)。

## 変換精度: 問題が見つかった点(検証に直接関係する失敗 — Routine環境の制約ではない)

### (A) autoモード固有: IPAGothicフォントで組んだ英数字の "i" の前後に余分な空白が入る

`--ocr-mode auto`(PDFのテキストレイヤーを直接抽出するデフォルトモード)で、日本語本文中に
混在する英単語の中で、文字 "i" を含むものが軒並み単語途中で分割された。

| 原文 | auto モードの出力 |
| --- | --- |
| MinerU | M i nerU |
| Office | Off i ce |
| Vaswani | Vaswan i |
| PaddleOCR | Padd leOCR |
| UniMERNet | Un i MERNet |

本文中で9箇所、この「"i"の前後に空白が入る」パターンが再現した(該当行: 1, 3, 7, 7, 18, 22, 38, 40, 44行目)。
テーブルのセル内(Helveticaフォントで組んだ"CPU (onnx)"等)ではこの現象は発生しておらず、
IPAGothicフォントで組んだテキスト特有の現象だった。原因はテストPDF生成側(IPAGothicフォントの
文字送り幅データ)にある可能性と、MinerU側のPDFテキストレイヤー抽出(語の境界をグリフ間の
間隔から推定するロジック)にある可能性の両方が考えられ、どちらが根本原因かは本検証だけでは
切り分けられなかった。ただし結果として「日本語フォントで英数字を混植したPDFをautoモードで
処理すると、英単語が誤って分割される」という再現可能な現象自体は実際に確認できた。

### (B) ocrモード固有: 文字認識の誤読

`--ocr-mode ocr`(ページを画像化してOCRにかける強制OCRモード)では上記(A)の単語分割は解消したが、
別の誤読が発生した。

| 原文 | ocr モードの出力 |
| --- | --- |
| Office | 0ffice (大文字Oがゼロに) |
| OCRエンジン | 0CRエンジン (同上) |
| PaddleOCR系 | Paddle0CR系 (同上) |
| 罫線(けいせん) | 野線 (形の似た別の漢字に誤読) |

さらに、半角括弧「)」が全角「）」に、本文中の箇条書き記号「・」の一部が別のUnicodeの中点
「·」に置き換わる、箇条書き3項目目の先頭記号が脱落する、といった細かな表記ゆれも発生した。

### (C) 両モード共通: 数式LaTeX出力の文字間にスペースが入る

`Attention(Q, K, V) = softmax(...)V` という数式が、autoモード・ocrモードいずれでも

```
{ \mathsf { A t t e n t i o n } } ( Q , K , V ) = { \mathsf { s o f t m a x } } \left( { \frac { Q K ^ { T } } { \sqrt { d _ { k } } } } \right) V
```

のように、英単語の各文字の間にスペースが入った状態で出力された。LaTeXとしてはレンダリング可能
(スペースは無視される)だが、生のテキストとして扱うと単語が壊れて見える。数式認識モデル(MFR)の
後処理に起因すると見られ、autoモード・ocrモードの両方で同じ形で再現したため、テキストレイヤー抽出
経路の問題ではなく数式認識モデル自体の出力形式の癖と考えられる。

## 速度・リソース

| 項目 | auto モード | ocr モード |
| --- | --- | --- |
| 総処理時間(3ページ) | 4.75秒 | 5.29秒 |
| 処理速度 | 0.631 page/s | 0.567 page/s |
| OCR-rec 処理件数 | 1件(画像内のみ) | 22件(全テキスト) |
| 実行環境 | CPU 4コア / GPU無し |同左|

※ これは「架空のベンチマーク数値」ではなく、本検証で実際に計測した実行ログの値そのものである
(記事中の表1はテストPDF内に埋め込んだ**サンプルデータ**であり、本物のベンチマーク値ではないことに注意。
上記の速度表こそが実際にこの検証で計測した値)。

## 結論

- ライセンス(MinerU Open Source License)は個人の技術検証・記事執筆の範囲では問題にならない。
- GPU・有料APIキーなしで、CPU推論のみで3ページのPDFを5秒程度で変換でき、見出し・本文・表・箇条書きの
  構造保持は良好だった。
- 日本語フォントで英数字を混植したテキストを `auto` モード(デフォルト)で処理すると、英単語中に
  スペースが混入する現象を確認した。`--ocr-mode ocr` に切り替えるとこの現象は解消するが、
  代わりに文字認識レベルの誤読(O/0の混同、似た漢字への誤読)が発生するというトレードオフがあった。
- 数式はLaTeXとして構造自体は保たれるが、文字間にスペースが入る出力形式の癖があった。
- 図表は期待どおり画像として埋め込まれ、テキストとしては抽出されなかった(Qiita記事の指摘と一致)。

Routine環境の制約による未検証項目は無し(本検証はすべてこのRoutine環境内で完結した)。
