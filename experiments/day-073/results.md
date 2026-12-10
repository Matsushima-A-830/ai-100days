# Day 073 検証結果: cactus-compute/cactus

実行環境: Routineクラウド実行環境、Intel(R) Xeon(R) Processor @ 2.10GHz、4コア、メモリ15GiB、GPU無し。
`cactus-compute` v4.3.1 (PyPI, Apache-2.0)。2026-12-10実行。

## 0. インストールとライセンス確認

```
$ .venv-day073/bin/pip install cactus-compute
(出力なし。pip show cactus-compute で確認)

$ .venv-day073/bin/pip show cactus-compute
Name: cactus-compute
Version: 4.3.1
Summary: Local voice, vision, agents and quantized language-model inference.
Home-page: https://cactuscompute.com
License: Apache-2.0
Requires: huggingface_hub, Pillow, pydantic
```

初回実行時、各モジュールは個別にHugging Face Hubからモデル重みを自動ダウンロードした。

```
~/.cache/huggingface/hub/models--Cactus-Compute--cactus    48K
~/.cache/huggingface/hub/models--Cactus-Compute--mirage    28K
~/.cache/huggingface/hub/models--Cactus-Compute--needle3   28K (メタデータのみ。実体は .cact バイナリ約34MB)
~/.cache/huggingface/hub/models--Cactus-Compute--whistle   28K
合計: 72M (du -sh ~/.cache/huggingface/hub)
```

needle3・whistleのモデルカードはいずれも`License: apache-2.0`。
`HF_HUB_OFFLINE=1`を付けて再実行しても問題なく動いたため、「初回ダウンロード後はオフラインで動く」
というREADMEの主張は実機でも確認できた。

```
$ HF_HUB_OFFLINE=1 python -c "import cactus; w=cactus.Whistle(); print(w.transcribe('...en_us-1671....wav')['text'][:80])"
offline whistle load ok 0.166198...
Congress began funding the Occinity Initiative in fiscal 2005 and specified that
```

## 1. Needle: ツール呼び出し(agentic tool-calling)

テスト用ツール:

```python
@cactus.tool
def get_weather(city: str):
    "Get the current weather for a city."
    return {"city": city, "temp_c": 27, "sky": "clear"}
```

### 1-A. 同一`Cactus`インスタンスを使い回した場合(`run_needle.py`)

4つのクエリを同じ`with cactus.Cactus(tools=[get_weather]) as agent:`ブロック内で連続実行した。

| クエリ | 結果 |
|---|---|
| "What's the weather in Lagos?" | 正しく`get_weather(city="Lagos")`を呼び、`{"city": "Lagos", "temp_c": 27, "sky": "clear"}`を返した |
| "東京の天気を教えてください。"(東京の天気) | **"Lagos"の結果をそのまま返した**(`results`が1回目と同一) |
| "Please just say hello in one short sentence."(天気と無関係な英語の指示) | **"Lagos"の結果をそのまま返した** |
| "こんにちはと一言だけ返してください。"(天気と無関係な日本語の指示) | **"Lagos"の結果をそのまま返した** |

生出力(`local/needle_results.json`より抜粋、`results`フィールドのみ):

```json
en_weather -> results: [{"city": "Lagos", "temp_c": 27, "sky": "clear"}]
ja_weather -> results: [{"city": "Lagos", "temp_c": 27, "sky": "clear"}]   // 東京の天気を聞いたのにLagosのまま
en_plain   -> results: [{"city": "Lagos", "temp_c": 27, "sky": "clear"}]  // 天気と無関係な指示でもLagosのまま
ja_plain   -> results: [{"city": "Lagos", "temp_c": 27, "sky": "clear"}]  // 同上
```

2回目以降の`reasoning`フィールドは "All three tasks completed. Respond with concrete values."
のように、実際には存在しない複数タスクをこなしたかのような文言になっていた。
つまり同一インスタンスを使い回すと、2問目以降のクエリ内容が実質無視され、
最初のツール呼び出し結果を繰り返し返すだけになった。

### 1-B. クエリごとに新規`Cactus`インスタンスを作った場合(`run_needle2.py`)

文脈の持ち越しを排除するため、クエリごとに新しい`with cactus.Cactus(...)`ブロックを作って実行し直した。

| クエリ | type | reasoning | results |
|---|---|---|---|
| "What's the weather in Lagos?" | call→respond | "User asked a question, respond with the weather value." | `[{"city":"Lagos","temp_c":27,"sky":"clear"}]` (正しい) |
| "東京の天気を教えてください。" | call | "No tool available for weather queries." | `[]` (ツールはあるのに「ツールが無い」と誤認識し、呼ばなかった) |
| "Please just say hello in one short sentence." | call | "'one short sentence' -> short sentence. No tool available for sending text." | `[]` (ツール不要の判断自体は妥当だが、自然文の応答は生成されない) |
| "こんにちはと一言だけ返してください。" | respond | "Result temp 27°C clear -> respond with that value" | `[{"city": "こんにちはと一言だけ返してください。", "temp_c": 27, "sky": "clear"}]` (入力文そのものを`city`引数として`get_weather`に渡し、その結果を返した) |

生出力(`local/needle_results_fresh.json`より):

```json
ja_weather: {"type": "call", "reasoning": "No tool available for weather queries.",
             "results": [], "stop_reason": "done"}
ja_plain:   {"type": "respond",
             "results": [{"city": "こんにちはと一言だけ返してください。", "temp_c": 27, "sky": "clear"}]}
```

### 1-Aと1-Bからわかったこと

- 日本語クエリでの天気ツール呼び出しは、文脈持ち越しの有無に関わらず**どちらも失敗した**
  (1-Aでは前回結果の再掲、1-Bでは「ツールが無い」という誤った判断)。英語の同種クエリ
  ("What's the weather in Lagos?")は成功している。
- `run()`はNeedleの出力が自然文でなく`{"type", "results", "reasoning", ...}`という構造化
  データである。ツールが不要な自由対話的なクエリ(例: "say hello")には、空の`results`が返るのみで、
  人間向けの文章は生成されない。README記載通り、Needleは汎用チャットボットではなく
  ツール呼び出し・構造化抽出に特化したモデルだと確認できた。
- 1-Bの"ja_plain"の挙動(日本語の指示文そのものを`city`引数に突っ込んでツールを呼ぶ)は、
  小型モデルが日本語入力を正しくルーティングできずツール呼び出しの型だけを無理に当てはめた
  結果と見られる。

### 推論速度・リソース(`run_needle.py`実測値より)

| 指標 | 値 |
|---|---|
| ロード時間(初回、重みダウンロード後) | 0.71秒 |
| prefill速度 | 403〜602 tok/s |
| decode速度 | 609〜678 tok/s |
| peak RAM | 124.7MB |

## 2. Whistle: 音声認識(7言語、日本語非対応)

対応言語(パッケージ内の定数`cactus.agent.whistle.LANGUAGES`で確認):

```
('en', 'de', 'fr', 'es', 'it', 'nl', 'pl')
```

日本語('ja')は含まれない。`experiments/day-072/audio/`から流用した
FLEURSテスト音声(日本語2本・英語2本、16kHzモノラルWAV)で実際に試した。

| ファイル | `language`指定 | 結果 |
|---|---|---|
| `ja_jp-1744__row_000641.wav`(日本語10秒) | なし(auto-detect) | `language: "it"`と誤検出。出力テキストは `"Non sono visto di qualsiasi ecologica, anche in Italia ci si deve fosse una cassetta e il cassetto è la chiesa."` という、元の日本語音声の内容とは無関係なイタリア語の文章を生成した(ハルシネーション) |
| `ja_jp-1744__row_000641.wav` | `"ja"`明示 | `RuntimeError: unknown language ja` で例外 |
| `ja_jp-1961__row_000592.wav`(日本語25秒) | なし(auto-detect) | `language: "pl"`と誤検出。出力は `"Dziękuję bardzo."`(ポーランド語で「どうもありがとう」) |
| `ja_jp-1961__row_000592.wav` | `"ja"`明示 | `RuntimeError: unknown language ja` で例外 |
| `en_us-1671__row_000110.wav`(英語10秒) | なし(auto-detect) | `language: "en"`、`"Congress began funding the Occinity Initiative in fiscal 2005 and specified that the FBI must devote ten agents to adult pornography."`(正しく認識) |
| `en_us-1671__row_000110.wav` | `"en"`明示 | auto-detectと同一の結果 |
| `en_us-1852__row_000300.wav`(英語26秒) | なし/`"en"` | いずれも同一の正常なテキストを出力 |

**日本語音声を投げると、対応7言語のいずれかに誤判定され、元の音声内容と無関係な
文章をそれらしく生成してしまう**(無音や記号化ではなく流暢な文として出力される点が
特に紛らわしい)。`language="ja"`を明示指定すれば`RuntimeError`で即座に失敗するため、
対応言語を事前にチェックしていれば安全に弾けることもわかった。英語音声は
auto-detect・明示指定のいずれでも正しく文字起こしできた。

### 推論速度(`run_timing.py`実測値、10秒クリップ×3トライアル)

| 指標 | 値 |
|---|---|
| ロード時間 | 0.14秒 |
| 文字起こし時間(10秒音声) | 1.19〜1.38秒 |

## 3. Mirage: 画像説明

自作の合成画像2枚(`experiments/day-073/images/`、PILで生成した図形画像、著作権的な懸念なし)で検証した。

### 3-A. `shapes.png`(白背景に赤い円・青い四角・緑の三角形)

```json
{"scene": {"background": "white", "style": "graphic design"},
 "objects": [
   {"id": 1, "name": "red circle",     "score": 0.834, "bbox": [95, 137, 410, 536]},
   {"id": 2, "name": "blue square",    "score": 0.745, "bbox": [509, 151, 849, 523]},
   {"id": 3, "name": "green triangle", "score": 0.766, "bbox": [478, 635, 780, 958]}
 ]}
```

3つの図形すべてを正しい色・形で検出し、バウンディングボックス・セグメンテーション
マスク(`mask`フィールド、座標列。上記では省略)まで出力した。

### 3-B. `text_scene.png`(ベージュ背景、黄色い円、黒いバナーに白文字"CACTUS DAY 073 TEST")

```json
{"scene": {"background": "beige", "style": "graphic design"},
 "objects": [
   {"id": 1, "name": "yellow circle", "score": 0.731, "position": "center", "description": {"color": "yellow", "shape": "circle"}},
   {"id": 2, "name": "black banner",  "score": 0.327, "position": "bottom", "description": {"color": "black", "shape": "rectangular"}},
   {"id": 3, "name": "text",          "score": 0.586, "position": "bottom", "description": {"color": "white"}}
 ]}
```

黄色い円・黒いバナー・文字領域の存在そのものは検出できたが、**文字領域を"text"
としてしか検出せず、実際の文字列("CACTUS DAY 073 TEST")は出力に含まれなかった**。
`describe()`は物体検出+属性記述(色・形・位置)であり、OCR(文字認識)は行わないと
確認できた(別メソッド`extract()`でのフォーム抽出は今回未検証)。

### 推論速度(`run_timing.py`実測値、`shapes.png`×3トライアル)

| 指標 | 値 |
|---|---|
| ロード時間 | 0.20秒 |
| 画像説明時間 | 1.27〜1.53秒 |

## 4. まとめ

- 3モダリティ(Needle/Whistle/Mirage)とも、CPUのみ・GPU無し・APIキー無しで実際に動いた。
  合計ダウンロードサイズは約72MBと小さく、ロード時間は各0.1〜0.7秒、推論時間も1〜2秒台だった。
- README記載の「初回ダウンロード後はオフラインで動く」という主張は`HF_HUB_OFFLINE=1`での
  再実行で確認できた。
- **日本語は3モダリティのうちWhistle(音声認識)で明確に非対応であり、実際に試すと
  対応7言語のいずれかに誤判定された上でその音声内容と無関係な文章をハルシネーションする**、
  という具体的な劣化のしかたを確認できた。言語を明示指定すれば`RuntimeError`で安全に
  失敗することも確認した。
- Needle(ツール呼び出し)も日本語クエリで正しく動かず、文脈を使い回すと前回の
  ツール呼び出し結果を繰り返すだけになったり、ツールがあるのに「ツールが無い」と
  誤判断したりする挙動が見られた。英語クエリでは同じ構成で正しく動いた。
- Mirage(画像説明)は図形の色・形・位置を正しく検出できたが、画像内の文字列は
  "text"という領域検出のみで、実際の文字内容(OCR)は出力しなかった。
