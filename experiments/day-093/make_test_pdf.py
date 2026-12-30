"""day-093検証用の自作テストPDFを生成する。
複雑なレイアウト(見出し・本文・表・数式・図版)を1つのPDFに含め、
MinerUがどこまで正しくMarkdown/JSONに変換できるかを検証するための素材にする。
外部文書のライセンス・著作権を回避するため、内容はすべてこのスクリプトで自作する。
"""
import io
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak,
)

JP_FONT_PATH = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
pdfmetrics.registerFont(TTFont("IPAGothic", JP_FONT_PATH))
jp_font_prop = fm.FontProperties(fname=JP_FONT_PATH)
matplotlib.rcParams["font.family"] = jp_font_prop.get_name()

OUT_PDF = "input/day093-test-doc.pdf"

styles = getSampleStyleSheet()
h1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=18, spaceAfter=12, fontName="IPAGothic")
h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=14, spaceAfter=8, fontName="IPAGothic")
body = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=10.5, leading=15, fontName="IPAGothic")

# --- 図版(折れ線グラフ)をPNGとして生成 ---
fig, ax = plt.subplots(figsize=(5, 3))
x = list(range(1, 8))
y_cpu = [12.1, 11.8, 13.4, 10.9, 14.2, 12.7, 11.3]
y_gpu = [3.2, 3.0, 3.5, 2.9, 3.6, 3.1, 2.8]
ax.plot(x, y_cpu, marker="o", label="CPU inference (sec/page)")
ax.plot(x, y_gpu, marker="s", label="GPU inference (sec/page)")
ax.set_xlabel("Sample page #")
ax.set_ylabel("Processing time (sec)")
ax.set_title("Day-093 synthetic benchmark figure")
ax.legend()
fig.tight_layout()
chart_buf = io.BytesIO()
fig.savefig(chart_buf, format="png", dpi=150)
plt.close(fig)
chart_buf.seek(0)
with open("input/_chart.png", "wb") as f:
    f.write(chart_buf.read())

# --- 数式をmatplotlibのmathtextでPNGとして生成(LaTeX本体は不要) ---
fig2 = plt.figure(figsize=(5, 1.2))
fig2.text(
    0.5, 0.5,
    r"$\mathrm{Attention}(Q,K,V) = \mathrm{softmax}\left(\dfrac{QK^{T}}{\sqrt{d_k}}\right)V$",
    fontsize=16, ha="center", va="center",
)
fig2.savefig("input/_formula.png", dpi=150, bbox_inches="tight")
plt.close(fig2)

doc = SimpleDocTemplate("input/day093-test-doc.pdf", pagesize=A4,
                         topMargin=20 * mm, bottomMargin=20 * mm,
                         leftMargin=20 * mm, rightMargin=20 * mm)

story = []
story.append(Paragraph("Day-093 MinerU検証用テスト文書", h1))
story.append(Paragraph(
    "本文書はMinerUの文書解析精度を検証するために自作したテストPDFである。"
    "見出し・本文段落・表・数式画像・折れ線グラフ図版を1つの文書に含める。", body))
story.append(Spacer(1, 6 * mm))

story.append(Paragraph("1. はじめに", h2))
story.append(Paragraph(
    "MinerUはPDFやOffice文書をLLM・RAG向けのMarkdown/JSON形式に変換するオープンソースの"
    "ドキュメント解析エンジンである。本検証では、見出し構造・表組み・数式・図版が混在する"
    "文書に対して、どこまで正確に構造を保ったまま変換できるかを確認する。", body))
story.append(Spacer(1, 4 * mm))

story.append(Paragraph("2. 実験結果の表", h2))
table_data = [
    ["Metric", "CPU (onnx)", "GPU (torch)", "Unit"],
    ["Avg. time / page", "12.3", "3.2", "sec"],
    ["Table detection F1", "0.91", "0.94", "-"],
    ["Formula detection F1", "0.88", "0.92", "-"],
    ["Memory peak", "1.8", "4.1", "GB"],
]
tbl = Table(table_data, colWidths=[55 * mm, 35 * mm, 35 * mm, 25 * mm])
tbl.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2b3a55")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTSIZE", (0, 0), (-1, -1), 9.5),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ("ALIGN", (1, 0), (-1, -1), "CENTER"),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f4f8")]),
]))
story.append(tbl)
story.append(Spacer(1, 4 * mm))
story.append(Paragraph(
    "表1: 架空のベンチマーク数値。表の罫線・セル結合が正しくMarkdownテーブルへ変換されるかを確認する目的のサンプルデータであり、"
    "実際のMinerU性能評価値ではない。", body))
story.append(Spacer(1, 6 * mm))

story.append(Paragraph("3. 数式の例", h2))
story.append(Paragraph(
    "Transformerのスケールドドット積注意機構は以下の式で定義される(Vaswani et al., 2017の定義に基づく一般的な数式表記):", body))
story.append(Image("input/_formula.png", width=110 * mm, height=26.4 * mm))
story.append(Spacer(1, 6 * mm))

story.append(Paragraph("4. 図版の例", h2))
story.append(Paragraph("以下は本検証のために生成した架空のベンチマークグラフである。", body))
story.append(Image("input/_chart.png", width=110 * mm, height=66 * mm))

story.append(PageBreak())
story.append(Paragraph("5. 2ページ目: ネストした箇条書きと長文段落", h2))
story.append(Paragraph(
    "MinerUの変換精度を多角的に確認するため、2ページ目には箇条書きと長めの段落を配置する。"
    "見出し検出だけでなく、改ページをまたいだ際にMarkdownの構造がどう扱われるかも確認する。", body))
story.append(Paragraph("・項目A: OCRエンジンの選択肢(PaddleOCR系・VLM系)", body))
story.append(Paragraph("・項目B: 表構造認識モデルの精度", body))
story.append(Paragraph("・項目C: 数式認識モデル(UniMERNet系)の出力形式", body))

doc.build(story)
print("Generated:", OUT_PDF)
