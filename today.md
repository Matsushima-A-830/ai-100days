# 今日のネタ

人間が通勤中などにここを書き換えてコミットする。実装Routineはこのファイルを読んで作業する。

- Day: 093
- 選んだ候補(backlog.mdのタイトルかURL): opendatalab/MinerU — PDF/Office文書をLLM・RAG向けのMarkdown/JSONに変換するドキュメント解析エンジン — https://github.com/opendatalab/MinerU
- 補足メモ(あれば):
  - 出典: https://github.com/opendatalab/MinerU (2026-12-29分リサーチPR #325で記録。同日時点でGitHub Trending Pythonで89,009star・本日+1,150star)
  - 概要: PDF・Word/PowerPoint等のOffice文書・WPS・LaTeX・EPUB等をOCR込みで解析し、LLMエージェント向けのMarkdown/JSON形式に変換するドキュメントパーサー。`mineru-kit parse`というCLIのみでローカルCPU推論が可能(GPUはIntel/AMD/NVIDIA/Apple Siliconでオプションの高速化として利用可能)。初回実行時にモデルを自動ダウンロードする。
  - 日本語記事件数: Zenn 0件 / Qiita 2件(OpenDataLab発であることの紹介とCLI/MCPサーバーの無料範囲比較、4ページPDFでの他OCRツールとの速度比較) / note 0件。
  - **ライセンス要確認。** 2026年6月頃にAGPLv3からApache-2.0ベースの独自ライセンス「MinerU Open Source License」(追加条件付き)に変更されたとQiita記事が報告している。検証開始前に現行リポジトリのLICENSEファイルを実際に読み、追加条件(商用利用・再配布・派生物の扱い等)に問題がないことを確認し、`experiments/day-093/README.md`に確認結果を明記すること。
  - 検証難易度: 低。`pip install uv` → `uv pip install "mineru>=4.0,<5"` のみで導入でき、ローカルCPU推論のため追加の有料APIキー・GPU不要。
  - 検証スコープ・手順(案):
    1. `experiments/day-093/`にライセンス確認結果(MinerU Open Source Licenseの追加条件を読んだ上での判断)・検証対象文書・検証スコープを明記したREADMEを作る。
    2. `uv`で`mineru`を導入し、`mineru-kit parse`コマンドが起動することを確認する。
    3. 複雑なレイアウトを含む文書(図表・数式混在の論文PDFなど、ライセンス上問題のない自作または公開ライセンスの文書)を用意し、Markdown/JSONへの変換を実行する。
    4. 生成されたMarkdown/JSONを確認し、見出し・表・数式・図版がどこまで正しく変換されるか、崩れた箇所も含めて`results.md`に正直に記録する(Qiita記事が指摘する「図表はテキストではなく画像として抽出される」という限界点も実際に確認できれば書く)。
    5. 元のPDF(Before)と生成されたMarkdown/JSON(After)を並べて比較できる形でログ・スクリーンショットを残す。
  - 記事化の切り口: 「ドキュメントの無いAPIではなく、複雑なレイアウトのPDFをどこまで正確にLLM向けMarkdown/JSONへ変換できるか」を、APIキー・GPUなしのローカルCPU推論で検証する。既存のQiita記事が触れていない複数文書での横断比較や、崩れたケースの具体的な記録を差別化点にする。ライセンス変更の経緯(AGPLv3→独自ライセンス)にも触れ、採用判断の根拠を明記する。

状態: 設定済み
