# Tesseract (jpn+eng) 比較結果メモ

実行環境: Ubuntu 24.04(本Routine実行環境), tesseract 5.3.4, 言語データ `tesseract-ocr-jpn` (1:4.1.0-2)。
`sudo apt-get install -y tesseract-ocr tesseract-ocr-jpn` でインストール(追加APIキー不要)。

コマンド: `tesseract <image> - -l jpn+eng`

## 各画像の誤認識箇所

- `01_mixed_heading.png`: "OpenOCRv2" → "0penOCRv2"、"Topdu/OpenOCR" → "Topdu/0penOCR"(大文字Oを0と誤認識、2箇所)。
- `02_pop_style.png`: "50%OFF!!" → "50%OFFI!"、"人気No.1" → "ARNO. 1"(完全に文字化け)、"¥1,980" → "\1,.980"。
- `03_business_card.png`: "山田 太郎" → "山田 ABB"(人名を完全誤認識)、"〒100-0001" → "7100-0001"、"yamada@techlab.example.co.jp" のドットの前後にスペースが入る。
- `04_ui_labels.png`: "ログアウトしますか?" → "グアウトしますか?"(先頭の「ロ」が脱落)、"[ キャンセル ]" → "[ キャンセル |"(閉じ括弧が破損)。

処理時間: 4画像とも real 0.27〜0.32秒(CPU、GPU不使用)。
