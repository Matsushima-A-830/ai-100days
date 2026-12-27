# Day 090: 0x0funky/agent-sprite-forge — コード描画(codeart2d)フォールバック経路の検証

出典: https://github.com/0x0funky/agent-sprite-forge (MIT。コード・ドキュメントのみ。生成物は利用した各プロバイダーのToSに従う)
検証時点のコミット: `dfdb45086a2a660443215f5780d73c1b0bae401a`(2026-12-26, タグ `v1.0.2`)

## 検証スコープ

このツールの本来の目玉は「1枚の承認済み静止画 → image-to-video生成(OpenAI/Gemini/xAI/BytePlus/fal.aiのAPIキー、またはサインイン済みCodex/Antigravity/Grok CLI)→ 決定的な後処理」というパイプラインだが、
本リポジトリの方針により有料APIキー・サブスクリプション枠は一切使用しない。

ツール自身が `route_media.py` に実装している経路順位は次の3段階:

1. API(設定済みキー)
2. ローカルCLI(サインイン済みCodex/Antigravity/Grok、サブスク枠消費)
3. **Code art(`codeart2d`スキル)**: 画像モデルを一切使わず、PixelSpec JSON・SVGリグ・FX specなどの「テキストで書いた絵」をnumpy/Pillow(・SVGラスタライズにはresvg-py)で決定的にレンダリングする経路。`route_media.py`が`no-route`(exit 3、キーもCLIサインインも無い)を返したときの正規の代替経路として公式に用意されている。

今回はこの3番目の経路を使い、画像/動画生成APIを一切呼ばずに、後処理パイプライン(QA・スプライトシート組版・エンジンエクスポート)が実際に動くかどうかを検証した。これは「代用のダミー画像を自作する」よりも、ツール自身が公式に用意している無料経路をそのまま使う方が検証として忠実だと判断したため。

## 環境構築

```bash
git clone https://github.com/0x0funky/agent-sprite-forge.git
cd agent-sprite-forge
python3 -m venv venv
venv/bin/pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11" "resvg-py>=0.5,<0.6"
```

ffmpeg(6.1.1)はOSに既存のものを使用。GPU・APIキーは一切不要。

## 再現手順

### 1. PixelSpecからコード描画スプライトを生成(歩行4方向・3色バリエーション)

```bash
venv/bin/python skills/codeart2d/scripts/render_pixelspec.py \
  --spec skills/codeart2d/examples/walker16x24.pixelspec.json \
  --output-dir out-walker --preview-scale 8 --build-clips --strict-qc
```

結果: `qa: "warn"`(`half_cycle_duplicates` — walker16x24のサンプル自体が持つ既知の脚配色コントラスト不足によるもの。ツール自身がこの警告の意味と直し方をメッセージで説明している)。失敗checksはゼロ。3色×4方向×3フレーム=40ファイル出力。

### 2. SVGリグによる歩行/アイドルアニメーション(planted feet)

```bash
venv/bin/python skills/codeart2d/scripts/rig_animate.py \
  --rig skills/codeart2d/examples/hero.rig.svg \
  --anim skills/codeart2d/examples/hero.anim.json \
  --output-dir out-hero-rig --build-clips --strict-qc
```

結果: `qa: "pass"`。walk(8フレーム)+idle(3フレーム)=11フレーム。SVGラスタライズはresvg-py経由(`route: "pixel"`)。

### 3. コード描画クリップをゲームエンジン形式へエクスポート

```bash
venv/bin/python skills/generate2dsprite/scripts/export_engine.py \
  --clips out-walker/forest/bundle/animation-clips.json \
  --target all --output-dir export-walker-forest --name walker-forest
```

結果: `status: "pass"`。Aseprite JSON配列atlas(PNG+JSON)、Godot4 SpriteFrames(`.tres`/`.tscn`)、Godot Sprite3Dバンドルの3形式が生成され、ツール内蔵の再パース検証(`verify`相当の処理)も通過した。

## 確認したこと・確認していないこと

- 確認した: 上記3ステップがいずれもエラーなく動き、QAステータス(pass/warn/fail)付きのJSON summaryとreview画像一式を出力すること。出力されたGodot `.tres`/`.tscn`・Asepriteの `.json` は構文的に妥当で、frameTags(`walk_down`等)やAtlasTextureのRect2座標など中身も整合している。
- 確認していない: 実際にGodotエディタ・Asepriteでこれらのファイルを開いて読み込めるか(Godot/Asepriteのインストール自体が本検証環境に無いため未確認)。README自身も「Editor imports are not verified yet」と明記しており、ツール開発元も同様の限界を認めている。
- 未実行: image-to-video生成を含む本来の「1枚絵→アニメーションスプライト一式」パイプライン全体(有料APIキー・CLIサブスク前提のため、本リポジトリの方針により実行しない)。

詳細は [results.md](./results.md) を参照。
