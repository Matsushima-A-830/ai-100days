# Day 090 results

対象: 0x0funky/agent-sprite-forge (MIT, commit `dfdb45086a2a660443215f5780d73c1b0bae401a`, tag `v1.0.2`)
検証日: 2026-12-27
検証環境: Linux, Python 3.13.18, numpy 2.5.5 / Pillow 13.0.0 / scipy 1.18.1 / resvg-py, ffmpeg 6.1.1。APIキー・GPU不使用。

## ライセンス確認

- リポジトリ本体(コード・ドキュメント): MIT License (Copyright (c) 2026 0x0funky)。
- README「Generated assets and licensing」: MITが covers するのはコード・ドキュメントのみで、生成した画像/動画は使用したプロバイダー(OpenAI/Gemini/xAI/BytePlus/fal.ai等)の利用規約に従う。コード描画(`codeart2d`)の出力は自分で書いたspecから生成されるため、特定の生成AIプロバイダーのToSは課されない。
- 第三者クレジット: `skills/generate2dsprite/scripts/fx_pixelfx.py`が使うpixelfx(別プロジェクト、MIT)は今回は未使用。

## 実行ログ

### 環境構築

```
$ python3 -m venv venv
$ venv/bin/pip install -q "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11" "resvg-py>=0.5,<0.6"
(成功。pipの新バージョン通知のみ)
$ venv/bin/python -c "import numpy, PIL, scipy; print(numpy.__version__, PIL.__version__, scipy.__version__)"
2.5.5 13.0.0 1.18.1
$ venv/bin/python -c "import resvg_py; print('resvg_py ok')"
resvg_py ok
```

### 1. PixelSpec → コード描画スプライト(`render_pixelspec.py`)

```
$ venv/bin/python skills/codeart2d/scripts/render_pixelspec.py \
    --spec skills/codeart2d/examples/walker16x24.pixelspec.json \
    --output-dir out-walker --preview-scale 8 --build-clips --strict-qc

warning: half_cycle_duplicates: walk_down 0/2 (IoU 1.00); walk_up 0/2 (IoU 1.00); walk_right 0/2 (IoU 1.00); walk_right 1/3 (IoU 0.99): half-cycle frames share a silhouette, so the stride rests on leg colours alone: give the near and far legs a clear value contrast, keep the arms or forelegs visible, look at the review sheet, and pass --allow-duplicate-half-cycle only once it reads
{"output": ".../out-walker", "metadata": ".../out-walker/codeart-meta.json", "qa": "warn", "variants": ["forest", "crimson", "sky"], "frames": 12, "files": 40, "failed_checks": [], "warned_checks": ["half_cycle_duplicates"], "bundles": [".../out-walker/forest/bundle", ".../out-walker/crimson/bundle", ".../out-walker/sky/bundle"]}
```

- `qa: "warn"`(failではない)。警告は同梱サンプル `walker16x24.pixelspec.json` 自体の脚色コントラスト不足によるもので、ツール本体のバグではない。`--strict-qc`を付けてもwarnでは出力を拒否しない(failのみ拒否)仕様通りの挙動。
- 出力: 3色バリエーション(forest/crimson/sky)×4方向×3フレーム(stand/step-a/step-b)=12フレーム、計40ファイル(frames/clips/contact-sheet/review/source-manifest含む)。
- `preview-x8.png`を目視確認(本リポジトリに `experiments/day-090/outputs/walker-spritesheet/preview-x8.png` としてコミット): 3色×4方向の一貫したドット絵スプライトが並んでおり、崩れなし。

### 2. SVGリグ → 歩行/アイドルアニメーション(`rig_animate.py`)

```
$ venv/bin/python skills/codeart2d/scripts/rig_animate.py \
    --rig skills/codeart2d/examples/hero.rig.svg \
    --anim skills/codeart2d/examples/hero.anim.json \
    --output-dir out-hero-rig --build-clips --strict-qc

{"status": "ok", "qa": "pass", "output": ".../out-hero-rig", "metadata": ".../out-hero-rig/codeart-meta.json", "report": ".../out-hero-rig/rig-report.json", "clips": ["walk", "idle"], "frames": 11, "route": "pixel", "failed_checks": []}
```

- `qa: "pass"`、failed_checksゼロ。walk(8フレーム)+idle(3フレーム)=11フレーム。
- `route: "pixel"` はSVGをresvg-py経由でラスタライズした経路を指す(ツールの用語で、画像生成AIではなくコード描画であることを示す)。
- `review/walk.png`(本リポジトリにコミット)を目視確認: 足の接地位置を揃えた(planted feet)8フレームの歩行サイクルが、x1/x2/x4の各解像度・light/dark/checker背景・オニオンスキン付きで並んでおり、破綻なし。

### 3. クリップ → ゲームエンジン形式エクスポート(`export_engine.py`)

```
$ venv/bin/python skills/generate2dsprite/scripts/export_engine.py \
    --clips out-walker/forest/bundle/animation-clips.json \
    --target all --output-dir export-walker-forest --name walker-forest

{"status": "pass", "output": ".../export-walker-forest", "metadata": ".../export-walker-forest/engine-export.json", "targets": ["aseprite-json", "godot-spriteframes", "godot-sprite3d"], "clips": 4, "frames": 12, "pages": 1}
```

- `status: "pass"`。4クリップ(walk_down/up/left/right)・12フレーム・1ページのatlasで、Aseprite JSON array atlas(`.json`+`.png`)、Godot4 SpriteFrames(`.tres`+`.tscn`)、Godot Sprite3Dバンドルの3形式を出力。
- 出力ファイルを個別に検証:
  - `walker-forest.json`(Aseprite形式)を`json.load`でパース: `frames`16件(x1/x2倍含む内訳)、`meta.frameTags`が`['walk_down', 'walk_up', 'walk_right', 'walk_left']`と期待通り。
  - `walker-forest.tres`: Godotの`SpriteFrames`リソース形式(`[gd_resource type="SpriteFrames" ...]`、`AtlasTexture`の`Rect2`座標など)として構文的に妥当。
  - `walker-forest.tscn`: `AnimatedSprite2D`ノードを持つGodotシーンとして構文的に妥当。
  - `walker-forest-atlas-00.png` / `aseprite/walker-forest.png`: 実際にPillowで開けるPNGで、4方向×3フレームのスプライトが規則正しく並んだatlasであることを目視確認(本リポジトリに `outputs/export-atlas/walker-forest-atlas.png` としてコミット)。

## 未確認・制約(Routine環境の制約ではなく、ツール自身が明記する既知の限界)

- README「Notes and limits」に明記の通り、**「Editor imports are not verified yet」**。今回も同様で、生成した `.tres`/`.tscn`/Asepriteの`.json`が構文的に妥当であること・再パースが通ることまでは確認したが、実際にGodotエディタやAsepriteにインポートして動くかどうかはGodot/Asepriteが本検証環境に存在しないため未確認。これはツール開発元自身が認めている限界であり、本検証固有の問題ではない。
- image-to-video生成を含む本来のフルパイプライン(1枚絵承認→image-to-video→gate/matte/register/loop/retime/finish→export)は、有料APIキーまたはサインイン済みCLIサブスク枠が前提のため、本リポジトリの方針(当面は有料APIキー必須の候補を選ばない)により実行していない。これは「検証に直接関係する失敗」としてライセンス・APIキー要件を記事に明記する。
