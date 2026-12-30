---
title: "MinerUでPDF→Markdown変換を検証したら、日本語フォント混植の英単語が勝手に分割された"
emoji: "📄"
type: "tech"
topics: ["ai", "llm", "python", "ocr", "pdf"]
published: false
---

## 要約

- GitHub Trending Pythonで89,000star超の [`opendatalab/MinerU`](https://github.com/opendatalab/MinerU)(ライセンスはApache License 2.0ベースの「MinerU Open Source License」。個人の技術検証用途では追加条件に抵触しない)を、GPU・有料APIキーなしのCPU推論で実際に動かした。
- 見出し・表・箇条書きの構造保持は良好だった一方、デフォルトの `auto` モード(PDFのテキストレイヤーを直接抽出する経路)では、日本語フォントで組んだ文章中に混在する英単語の中の文字「i」の前後に余分な空白が入り、`MinerU` が `M i nerU` のように壊れる現象を本文中9箇所で確認した。
- `--ocr-mode ocr`(ページを画像化して強制的にOCRにかけるモード)に切り替えるとこの分割は解消したが、代わりに大文字の `O` を数字の `0` に誤読する、似た形の漢字(罫→野)に誤読するといった別種の誤りが発生した。数式のLaTeX出力も両モード共通で文字間にスペースが入る癖があった。

## きっかけ

本チャレンジでは毎日、海外で話題になっているAI関連のOSS・論文を実際に動かして検証している。今日選んだ `opendatalab/MinerU` は、PDFやWord/PowerPointなどのOffice文書をOCR込みで解析し、LLMエージェントやRAG向けのMarkdown/JSON形式に変換するドキュメント解析エンジンだ。`mineru-kit parse` というCLIひとつでローカルCPU推論が可能で、GPUはオプションの高速化としてのみ使う設計になっている。本チャレンジの「有料APIキー不要」「6時間以内に検証できる」という方針にも合致する候補だった。

ただし採用前に確認しておく必要があったのは、ライセンスだ。2026年6月頃にAGPLv3から独自の「MinerU Open Source License」に変更されたとQiitaの紹介記事が報告していたため、実際のリポジトリの `LICENSE.md` を取得して読んだ。中身はApache License 2.0をベースに、月間アクティブユーザーが1億人を超えるか月商2000万ドルを超える場合のみ別途商用ライセンスが必要、という追加条件が付いたものだった。個人の技術検証・記事執筆という利用目的ではどちらの閾値にも触れないため、採用して問題ないと判断した。

## やったこと

```bash
# uv経由でmineruを導入(有料APIキー・GPU不要)
pip install uv
python3 -m venv .venv
.venv/bin/uv pip install --python .venv/bin/python "mineru[core]>=4.0,<5"
```

```
 + mineru==4.5.7
...
warning: The package `mineru==4.5.7` does not have an extra named `core`
```

`[core]` extraは存在しないという警告が出るが、本体のインストール自体は成功する。CLIのエントリーポイントを確認すると `mineru` 本体のほかに `mineru-kit` というバッチ処理用のサブコマンド群が登録されており、今回はこの `mineru-kit parse` を使う。

```bash
# CPU向けの軽量モデル(onnxベース)をHugging Face Hubから取得
.venv/bin/mineru-kit models download --tier basic -v
```

```
Fetching 15 files: 100%|██████████| 15/15 [00:01<00:00,  7.61it/s]
Downloaded models for tier basic.
```

認証なしで2秒足らずでダウンロードが完了した。ここまでAPIキーは一切不要である。

### 検証用PDFを自作する

複雑なレイアウト(見出し・表・数式・図版・箇条書き)を含む文書でどこまで正確に変換できるかを見たかったが、外部のPDFをそのまま使うとライセンス・著作権の問題が生じる。そこで、見出し・日本語本文・表・LaTeX数式を画像化したもの・matplotlib製の折れ線グラフ・箇条書き・改ページをすべて含む3ページのテストPDFを、reportlabとmatplotlibでゼロから自作した。

ここで一度手戻りがあった。最初に生成したPDFは、reportlabのデフォルトフォント(Helvetica)に日本語グリフが存在しないため、日本語部分がすべて四角い文字化け(tofu)として描画されていた。`pdftoppm` でPDFのページをPNG画像化して目視確認して初めて気づいた不備で、MinerU側の問題ではなく自分のテストPDF生成スクリプトの不備である。システムにプリインストールされていたIPAGothicフォントをreportlab・matplotlib双方に登録し直し、ページ画像を再度目視確認して日本語が正しく描画されることを確認してから検証を進めた。

### デフォルト(auto)モードでパース

```bash
.venv/bin/mineru-kit parse input/day093-test-doc.pdf -o output --tier basic -v
```

```
Layout Predict: 100%|██████████| 3/3 [00:01<00:00, 2.49it/s]
OCR-rec Predict: 100%|██████████| 1/1 [00:00<00:00, 52.40it/s]
model_list infer finished, file_suffix=pdf, pages=3, cost=4.751259s, speed=0.631 page/s
Parsed 1 input(s).
```

3ページを4.75秒で処理できた。OCR-recの処理件数が1件だけなのは、埋め込み画像内のテキストだけをOCRし、本文は画像化せずPDFのテキストレイヤーから直接抽出しているためだ。出力されたMarkdownを確認すると、見出し・表・箇条書きの構造はすべて正しく保たれていた。

```markdown
| Metric | CPU (onnx) | GPU (torch) | Unit |
| --- | --- | --- | --- |
| Avg. time / page | 12.3 | 3.2 | sec |
| Table detection F1 | 0.91 | 0.94 | - |
```

ところが本文を読み進めると、日本語の中に混在する英単語が軒並み壊れていた。

```markdown
## Day-093 M i nerU検証用テスト文書

M i nerUはPDFやOff i ce文書をLLM・RAG向けのMarkdown/JSON形式に変換するオープンソースの...
```

`MinerU` が `M i nerU` に、`Office` が `Off i ce` になっている。本文中を数えると、`Vaswani`→`Vaswan i`、`PaddleOCR`→`Padd leOCR`、`UniMERNet`→`Un i MERNet` も含めて9箇所でこの「文字『i』の前後に空白が入る」パターンが再現した。テーブルのセル内(こちらはHelveticaフォントで組んでいる)ではこの現象は起きていない。IPAGothicフォントで組んだ英数字特有の現象であり、フォントの文字送り幅データとMinerU側のテキストレイヤー抽出(語の境界をグリフ間の間隔から推定するロジック)のどちらが根本原因かまでは切り分けられなかったが、「日本語フォントで英数字を混植したPDFをautoモードで処理すると英単語が誤分割される」という現象自体は確かに再現した。

### 強制OCRモードでパース

同じPDFを、ページを画像化して完全にOCRにかける `--ocr-mode ocr` で処理し直した。

```bash
.venv/bin/mineru-kit parse input/day093-test-doc.pdf -o output_ocr --tier basic --ocr-mode ocr -v
```

```
OCR-rec Predict: 100%|██████████| 22/22 [00:00<00:00, 31.77it/s]
model_list infer finished, file_suffix=pdf, pages=3, cost=5.287289s, speed=0.567 page/s
```

今度はOCR-recが22件実行されており、本文もすべて画像として認識し直していることがわかる。結果、`MinerU` は正しく `MinerU` のまま出力され、`i` による単語分割は解消した。ただし別の誤読が発生した。

```markdown
MinerUはPDFや0ffice文書を...
・項目A:0CRエンジンの選択肢(Paddle0CR系・VLM系)
```

大文字の `O` がすべて数字の `0` に誤読されている。さらに、「罫線」という単語が形の似た「野線」という別の漢字に誤読される箇所もあった。半角括弧「)」が全角「）」に変わる、箇条書き記号「・」の一部が別のUnicode文字に置き換わるといった細かな表記ゆれも見られた。

### 数式の変換

Attention機構の数式 `Attention(Q, K, V) = softmax(QK^T / √d_k)V` は、autoモード・ocrモードいずれでもLaTeXとして認識された。

```latex
$$
{ \mathsf { A t t e n t i o n } } ( Q , K , V ) = { \mathsf { s o f t m a x } } \left( { \frac { Q K ^ { T } } { \sqrt { d _ { k } } } } \right) V
$$
```

分数・平方根・上付き文字・丸括弧の入れ子構造自体は壊れずに認識できていたが、英単語の各文字の間にスペースが挿入されている。LaTeXとしてはレンダリング可能(スペースは無視される)だが、生テキストとして見ると単語が崩れて見える。この現象はautoモード・ocrモードの両方で同じ形で再現したため、数式認識モデル自体の出力形式の癖と考えられる。

### 図版の扱い

折れ線グラフの図版は、画像(WebP形式のBase64データURI)としてそのままMarkdown内に埋め込まれた。軸ラベルなどの画像内テキストをMarkdownテキストとして抽出することはせず、画像のまま保持する挙動で、先行するQiita記事が指摘していた「図表はテキストではなく画像として抽出される」という限界点を自分の目で確認できた。

## 学び・気づき

今回の検証で一番印象に残ったのは、「ツールが動くかどうか」だけでなく「どのモードを選ぶかでどんな種類の誤りが出るか」というトレードオフが明確に見えたことだ。autoモード(テキストレイヤー直接抽出)は構造保持も速度も良いが、日本語フォント特有の単語分割が起きる。ocrモードはその分割を解消する代わりに、文字レベルの誤読(O/0の混同、似た漢字への誤読)という別の種類の誤りを持ち込む。どちらが「正解」かは変換対象の文書の性質次第で、少なくとも日本語の技術文書(英単語混じりの文章が多い)をMinerUで変換する場合は、autoモードの出力をそのまま信用せず、英単語部分を目視確認するか、ocrモードとの差分を取るといった一手間が必要そうだ、という実用上の示唆が得られた。

ライセンス確認についても、「AGPLv3から独自ライセンスに変わった」という先行記事の情報を鵜呑みにせず、実際の `LICENSE.md` を自分で取得して読んだ。結果として商用利用自体は無償で、巨大規模のサービスだけが別ライセンスの対象になるという、個人の検証には影響しない条件だとわかった。情報源となる記事が正しくても、採用判断に関わる部分は一次情報を自分で確認する価値があると改めて感じた。

## 参考

- リポジトリ: https://github.com/opendatalab/MinerU
- ライセンス: https://github.com/opendatalab/MinerU/blob/master/LICENSE.md(MinerU Open Source License, Apache License 2.0ベース)
