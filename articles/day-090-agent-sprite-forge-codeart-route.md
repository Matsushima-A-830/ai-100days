---
title: "有料APIキー無しで2Dゲームアセット生成ツールをどこまで検証できるか: agent-sprite-forgeのコード描画経路を試す"
emoji: "🕹️"
type: "tech"
topics: ["ai", "gamedev", "python", "oss", "pixelart"]
published: false
---

## 要約

GitHub Trendingで急上昇していた [0x0funky/agent-sprite-forge](https://github.com/0x0funky/agent-sprite-forge)(MIT)を試した。
このツールの本来の目玉は「1枚の承認済み静止画からimage-to-video生成を経て、ゲーム用スプライトシート一式を決定的なPythonスクリプト群が自動で組み立てる」というパイプラインだが、画像/動画生成の部分はOpenAI・Google Gemini・xAI・BytePlus・fal.aiいずれかの有料APIキー、またはサインイン済みCodex/Antigravity/Grok CLIのサブスクリプション枠が前提になっている。
筆者は有料APIキーを使わない方針で検証しているため、今回は生成パートを素通りし、ツール自身が「画像モデルが使えないときの正規の代替経路」として用意している`codeart2d`というコード描画経路を使い、後処理パイプライン(QAチェック・スプライトシート組版・ゲームエンジン向けエクスポート)が実際に動くかどうかを確かめた。

## agent-sprite-forgeとは

Claude Code・Codex・Grok・Antigravity向けのAgent Skillsとして配布されているツールで、自然言語の指示から2Dゲーム用のキャラクタースプライト・マップ・単一HTMLのブラウザゲームまで生成できることを謳っている。
中核のワークフローは次の通り。

1. エージェントが画像生成ルート(API/ローカルCLI)で1枚のキャラクター立ち絵を作る。
2. 人間がそれを承認すると、アクションごとに1本のimage-to-videoクリップを生成する。
3. `gate_frames`的なゲーティング・ソフトマットキー処理・フレーム登録・ループ選定・リタイム・仕上げという決定的なPythonツール群(numpy/Pillow/scipy)が自動でスプライトシートに変換する。
4. Godot・Aseprite・Webゲーム向けにエクスポートする。

README自身が明記する通り、この画像/動画生成の部分には必ず有料APIキーかサブスクリプション枠が必要で、無料で完結する経路は無い。
筆者のこのチャレンジでは当面有料APIキー必須の候補を選ばない方針にしているため、生成パートそのものは今回検証しない。

## 検証方針: ツールが公式に持つ「コード描画」フォールバック経路を使う

ツールのソースを読むと、画像・動画生成のたびに`route_media.py`というスクリプトが次の順位で経路を解決していることが分かった。

1. **API**: 設定済みのAPIキー。
2. **ローカルCLI**: サインイン済みのCodex・Antigravity・Grokのサブスクリプション枠。
3. **Code art(`codeart2d`)**: 画像モデルを一切使わず、PixelSpec(JSON)やSVGリグなど「テキストで書いた絵」をnumpy/Pillow(SVGのラスタライズにはresvg-py)で決定的にレンダリングする経路。

3番目のコード描画経路は、APIキーもCLIサインインも無いときに`route_media.py`が`no-route`(終了コード3)を返した際の正規の代替手段として、ツール自身のドキュメントに明記されている。
筆者はこの位置づけを見て、自分でダミー画像を作って代用するよりも、ツールが公式に用意しているこの無料経路をそのまま使う方が検証として誠実だと判断した。
以降はこの前提で、生成AIのAPIキーやGPUを一切使わずに後処理パイプラインを動かした記録を書く。

## やったこと

検証対象は2026-12-26付のコミット(`dfdb450`、タグ`v1.0.2`)。
検証環境はPython 3.13、numpy 2.5.5・Pillow 13.0.0・scipy 1.18.1・resvg-pyをvenvにインストールしただけで、GPUもAPIキーも使っていない。

```bash
git clone https://github.com/0x0funky/agent-sprite-forge.git
cd agent-sprite-forge
python3 -m venv venv
venv/bin/pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11" "resvg-py>=0.5,<0.6"
```

### 1. PixelSpecからコード描画スプライトを生成する

同梱のサンプル`walker16x24.pixelspec.json`(16x24pxのキャラクターを、色・ポーズをJSONで宣言的に記述したスペック)を、クリップ組立て付きで実際にレンダリングした。

```bash
venv/bin/python skills/codeart2d/scripts/render_pixelspec.py \
  --spec skills/codeart2d/examples/walker16x24.pixelspec.json \
  --output-dir out-walker --preview-scale 8 --build-clips --strict-qc
```

```text
warning: half_cycle_duplicates: walk_down 0/2 (IoU 1.00); walk_up 0/2 (IoU 1.00); ...
{"qa": "warn", "variants": ["forest", "crimson", "sky"], "frames": 12, "files": 40, "failed_checks": [], "warned_checks": ["half_cycle_duplicates"]}
```

結果は`qa: "warn"`で、failした項目はゼロだった。
警告の`half_cycle_duplicates`は、歩行サイクルの半周期(左右の脚)で輪郭(シルエット)が一致してしまい、脚の色だけで見分けている状態を指すもので、ツール自身がメッセージの中で「近い脚と遠い脚の明度差をはっきりさせ、レビューシートを見てから`--allow-duplicate-half-cycle`を使うように」と直し方まで説明している。
これは同梱サンプル自体が持つ既知の作例上の課題であり、ツールのバグではない。
出力は3色バリエーション(forest/crimson/sky)×4方向×3フレームの計40ファイルで、`preview-x8.png`を実際に開いて見ると、崩れのない一貫したドット絵の4方向歩行スプライトが並んでいた。

![walker16x24のプレビュー: 3色×4方向の歩行スプライト](../experiments/day-090/outputs/walker-spritesheet/preview-x8.png)

### 2. SVGリグでplanted feetの歩行アニメーションを作る

ピクセルスプライトとは別に、SVGで描いた関節付きリグ(`hero.rig.svg`)とアニメーション定義(`hero.anim.json`)から、足の接地位置を揃えた(planted feet)歩行・アイドルアニメーションを生成するコマンドも試した。

```bash
venv/bin/python skills/codeart2d/scripts/rig_animate.py \
  --rig skills/codeart2d/examples/hero.rig.svg \
  --anim skills/codeart2d/examples/hero.anim.json \
  --output-dir out-hero-rig --build-clips --strict-qc
```

```text
{"status": "ok", "qa": "pass", "clips": ["walk", "idle"], "frames": 11, "route": "pixel", "failed_checks": []}
```

今度は`qa: "pass"`でfailed_checksもゼロだった。
出力されたレビューシートには、x1/x2/x4の各解像度・明背景/暗背景/市松模様背景・オニオンスキン付きの8フレーム歩行サイクルが並んでおり、足が滑らず接地している様子を目視で確認できた。

### 3. 生成したクリップをゲームエンジン向けにエクスポートする

最後に、ステップ1で作ったクリップを実際にGodot・Aseprite向けの形式へエクスポートする`export_engine.py`を動かした。

```bash
venv/bin/python skills/generate2dsprite/scripts/export_engine.py \
  --clips out-walker/forest/bundle/animation-clips.json \
  --target all --output-dir export-walker-forest --name walker-forest
```

```text
{"status": "pass", "targets": ["aseprite-json", "godot-spriteframes", "godot-sprite3d"], "clips": 4, "frames": 12, "pages": 1}
```

`status: "pass"`で、Aseprite JSON array atlas(PNG+JSON)・Godot4のSpriteFrames(`.tres`+`.tscn`)・Godot Sprite3Dバンドルの3形式が出力された。
出力ファイルを個別に検証すると、AsepriteのJSONは`frameTags`が`walk_down`/`walk_up`/`walk_right`/`walk_left`と期待通りに入っており、Godotの`.tres`は`SpriteFrames`リソースとして、`.tscn`は`AnimatedSprite2D`ノードを持つシーンとして、それぞれ構文的に妥当な中身になっていた。
atlas画像(PNG)も実際にPillowで開けて、4方向×3フレームが規則正しく並んだスプライトシートになっていることを確認した。

![エクスポートされたスプライトアトラス](../experiments/day-090/outputs/export-atlas/walker-forest-atlas.png)

## 確認できなかったこと

README自身の「Notes and limits」に「Editor imports are not verified yet(エディタへのインポートはまだ検証されていない)」と明記されている通り、今回も同じ限界がある。
筆者が確認したのは、生成された`.tres`/`.tscn`/AsepriteのJSONが構文的に妥当で、ツール内蔵の再パース検証を通過することまでで、実際にGodotエディタやAsepriteにこれらのファイルを読み込ませて動かせるかどうかまでは確認していない。
これは本検証環境にGodot・Asepriteそのものが入っていないためで、ツール開発元自身が認めている既知の限界であり、筆者固有の問題ではない。
また、このツールの本来の価値である「1枚絵からimage-to-videoでアニメーションを生成する」パート自体は、有料APIキーまたはサインイン済みCLIのサブスクリプション枠が前提のため、今回は実行していない。
これは本チャレンジの「当面は有料APIキー必須の候補を選ばない」という方針による制約であり、ツール側のドキュメントにも明記されている既知の前提条件である。

## ライセンスについて

リポジトリのコード・ドキュメントはMIT Licenseで公開されている。
README「Generated assets and licensing」には、MITが対象とするのはコード・ドキュメントのみで、生成した画像・動画は使用したプロバイダー(OpenAI・Gemini・xAI・BytePlus・fal.ai等)の利用規約に従うと明記されている。
今回検証したコード描画(`codeart2d`)の出力は、自分で書いたスペック(JSON/SVG)から生成されるため、特定の生成AIプロバイダーのToSは課されない。

## まとめ

agent-sprite-forgeは「1枚絵からゲーム用アニメーションスプライト一式を自動生成する」という見栄えの良いデモを掲げたツールだが、その核心部分は有料APIキーまたはCLIサブスクリプションが前提になっている。
今回は生成パートを使わず、ツール自身が公式に用意している「コード描画」フォールバック経路を使って、QAチェック・スプライトシート組版・ゲームエンジン向けエクスポートという決定的な後処理パイプラインが実際に動くことを確認した。
PixelSpecからの歩行スプライト生成、SVGリグからのplanted feetアニメーション生成、Godot/Asepriteへのエクスポートの3段階はいずれもエラー無く完走し、出力ファイルの中身も構文的に妥当だった。
一方で、エディタへの実インポート確認と、本来の生成AIパイプラインの検証は、それぞれツール側の既知の限界と本チャレンジの方針により持ち越しとなる。

## 出典

- リポジトリ: https://github.com/0x0funky/agent-sprite-forge (MIT, commit `dfdb450`, tag `v1.0.2`)
