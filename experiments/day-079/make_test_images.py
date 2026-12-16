"""day-079の検証用サンプル画像を生成する。
著作権のある実写真・スクリーンショットは使わず、PILで自作した日本語混在のテキスト画像のみを使う。
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).parent / "test_images"
OUT_DIR.mkdir(exist_ok=True)

FONT_PATH = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"


def make_image(name: str, lines: list[str], size=(900, 500), font_size=36, bg="white", fg="black"):
    img = Image.new("RGB", size, color=bg)
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT_PATH, font_size)
    y = 40
    for line in lines:
        draw.text((40, y), line, font=font, fill=fg)
        bbox = draw.textbbox((40, y), line, font=font)
        y = bbox[3] + 20
    img.save(OUT_DIR / name)
    print(f"saved {OUT_DIR / name} ({size[0]}x{size[1]})")


# 1. 日本語+英数字混在(見出し風)
make_image(
    "01_mixed_heading.png",
    [
        "海外AIネタ100日チャレンジ",
        "Day 079: OpenOCRv2 を検証する",
        "GitHub: Topdu/OpenOCR",
        "License: Apache-2.0",
    ],
    font_size=40,
)

# 2. 本の帯/POP風(漢字・ひらがな・カタカナ・数字混在)
make_image(
    "02_pop_style.png",
    [
        "本日限り50%OFF!!",
        "人気No.1のAIツールを徹底レビュー",
        "軽量モデルなのに高精度を実現",
        "価格: ¥1,980(税込)",
        "在庫残りわずか3点",
    ],
    size=(900, 420),
    font_size=38,
)

# 3. 小さめフォント・名刺風(住所・電話番号など細かい文字)
make_image(
    "03_business_card.png",
    [
        "株式会社テックラボ",
        "営業部 山田 太郎",
        "〒100-0001 東京都千代田区千代田1-1-1",
        "TEL: 03-1234-5678  FAX: 03-1234-5679",
        "Email: yamada@techlab.example.co.jp",
    ],
    size=(900, 320),
    font_size=28,
)

# 4. 縦に長い・UI風(ボタンラベルなど短文の集合)
make_image(
    "04_ui_labels.png",
    [
        "設定 > アカウント情報",
        "ログアウトしますか?",
        "[ はい ]  [ キャンセル ]",
        "通知: 新着メッセージが3件あります",
        "最終更新: 2026年12月15日 05:27",
    ],
    size=(700, 420),
    font_size=32,
)
