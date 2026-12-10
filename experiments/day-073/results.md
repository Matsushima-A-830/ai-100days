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

3回目・4回目の`reasoning`フィールドは "All three tasks completed. Respond with concrete values." /
"All three tasks completed. Respond with summary." のように、実際には存在しない複数タスクをこなしたかのような文言になっていた
(2回目は "User asked a question, respond with the concrete values from the results.")。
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
| `en_us-1671__row_000110.wav`(英語10秒) | なし(auto-detect) | `language: "en"`、`"Congress began funding the Occinity Initiative in fiscal 2005 and specified that the FBI must devote ten agents to adult pornography."`(言語は正しく検出。大意は合っているが"Obscenity"を"Occinity"と誤認識) |
| `en_us-1671__row_000110.wav` | `"en"`明示 | auto-detectと同一の結果 |
| `en_us-1852__row_000300.wav`(英語26秒) | なし/`"en"` | いずれも同一のテキストを出力。`"A appropriate use of blogs ... Supers can define their oppositions ... or active 2,000 in two."` と、"students"→"Supers"、"positions"→"oppositions"、末尾の引用部分(Day 072のCohere出力では"(RockTiv, 2002)")→"active 2,000 in two"などの誤認識を含む |

**日本語音声を投げると、対応7言語のいずれかに誤判定され、元の音声内容と無関係な
文章をそれらしく生成してしまう**(無音や記号化ではなく流暢な文として出力される点が
特に紛らわしい)。`language="ja"`を明示指定すれば`RuntimeError`で即座に失敗するため、
対応言語を事前にチェックしていれば安全に弾けることもわかった。英語音声は
auto-detect・明示指定のいずれでも言語を正しく判定し、同一のテキストを出力した。ただし
Day 072でCohere Transcribe 2が同じ音声に出した文字起こし("Obscenity Initiative"、
"students can define their positions"など)と比べると、固有名詞や一部の単語に誤認識があり、
大意は取れるが逐語的に正確とは言えない。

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

> **訂正(ローカル追試、セクション5)**: 当初ここでは「文字列は出力に含まれず、`describe()`はOCRを行わない」と
> 書いていたが、これは`objects`フィールドだけを見た誤りだった。`local/mirage_results.json`の同じ実行結果の
> トップレベルには`text`フィールドがあり、文字列が読み取られていた(下記)。

`objects`では文字領域は"text"という物体として検出されるだけだが、`describe()`の戻り値には
`objects`とは別に`text`フィールド(OCR結果)があり、実際の文字列を読み取っていた。

```json
"text": [
  {"string": "CACTUS DAY073 TEST", "bbox": [94, 771, 800, 856], "score": 0.387},
  {"string": "O73", "bbox": [500, 782, 639, 848], "score": 0.325}
],
"reasoning": "lang: en | yellow circle, black banner, white text on beige | ... | text on banner is read as a label | cannot know the brand or message"
```

"CACTUS DAY 073 TEST"を、"DAY"と"073"の間のスペースが抜けた形で読み取れている。一方で、
"073"の部分を"O73"(先頭が英字のO)として重複検出した低スコア(0.325)の候補も含まれていた。
図形だけの`shapes.png`では`text`は空配列で、`reasoning`にも"no text or numbers to read"と出ていた。
(別メソッド`extract()`でのフォーム抽出は今回未検証)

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
- Mirage(画像説明)は図形の色・形・位置を正しく検出し、画像内の文字列も`text`フィールドで
  "CACTUS DAY073 TEST"と読み取った(スペース1つの欠落と、"O73"という重複候補あり)。
- 以上の出力は、Ryzen 7 7700のローカルPCでもWhistleの日本語10秒クリップの誤訳文面を除いて同じだった
  (セクション5)。

## 5. ローカル追試(AMD Ryzen 7 7700 / RAM 30GiB / WSL2)

実行環境: AMD Ryzen 7 7700 8-Core(16スレッド)、RAM 30GiB、WSL2(Linux 6.6)、Python 3.14.7、
`cactus-compute` v4.3.1。RTX 5060 Tiを搭載しているが、実行中に`nvidia-smi`でGPUを使うプロセスは
見られず、cactus-computeはCPUで動いていた。README記載のコマンドどおりにvenvを作ってインストールし、
5本のスクリプトをそのまま実行した。出力は`local/ryzen7700/`に保存した。

### 5.1 Routine環境の出力との比較

速度・`confidence`・`score`などの数値を除いて、JSONの中身を突き合わせた。

```
== needle_results.json        (差分: confidence 0.001〜0.004程度、peak_ram_mbのみ)
== needle_results_fresh.json  (差分: confidence 0.002〜0.018程度、peak_ram_mbのみ)
== whistle_results.json
  DIFF .ja_short.None.result.text
    routine: Non sono visto di qualsiasi ecologica, anche in Italia ci si deve fosse una cassetta e il cassetto è la chiesa.
    local  : Non sono visto di qualsiasi ecologia che ha anche iniciato, se non casseva, telecaso dell'attivismo.
== mirage_results.json        (差分: score 0.001〜0.003、bbox 1px程度のみ)
```

- Needle: 1-A・1-Bとも、`type`・`reasoning`・`results`が全クエリで完全一致した。
  同一インスタンスでの「Lagos結果の繰り返し」、新規インスタンスでの「No tool available」「日本語の指示文を`city`に渡す」も再現した。
- Whistle: 言語判定(ja_short→`it`、ja_long→`pl`)、`RuntimeError: unknown language ja`、ja_longの"Dziękuję bardzo."、
  英語2本の出力は完全一致した。**ja_shortの誤訳文面だけが変わり、別のイタリア語の文になった。**
  ローカルで同じクリップを同一インスタンス3回・新規インスタンス2回文字起こしすると、5回とも同じ文面だったため、
  同じマシンでは決定的で、マシン(CPU)が変わると文面が変わる、ということになる。
- Mirage: 物体・色・形・`text`(OCR結果)の文字列は完全一致した。

### 5.2 速度

`run_timing.py`(各3トライアル)の結果。

| 指標 | Routine環境 (Xeon 4コア) | ローカル (Ryzen 7 7700) |
|---|---|---|
| Needle ロード | 0.72秒 | 0.40秒 |
| Needle `run()` 1回 | 0.21〜0.24秒 | 0.09〜0.10秒 |
| Whistle ロード | 0.14秒 | 0.21秒 |
| Whistle 10秒音声 | 1.19〜1.38秒 | 0.47〜0.49秒 |
| Mirage ロード | 0.20秒 | 0.26秒 |
| Mirage `describe()` 1回 | 1.27〜1.53秒 | 0.49〜0.54秒 |

`run_needle.py`(1-A)でのNeedleはprefill 1,581〜1,979 tok/s、decode 1,088〜1,286 tok/s、peak RAM 147.9MB
(1-Bは125.8MB)だった。

### 5.3 ダウンロードサイズとオフライン動作

`~/.cache/huggingface/hub`の各モデルディレクトリはシンボリックリンクを辿らないと28K程度に見えるが、
`du -shL`で実体を数えると以下のとおりで、合計約72MBになり、Routine環境の計測と一致した。

```
$ du -shL ~/.cache/huggingface/hub/models--Cactus-Compute--*/
996K  models--Cactus-Compute--cactus/
21M   models--Cactus-Compute--mirage/
34M   models--Cactus-Compute--needle3/
17M   models--Cactus-Compute--whistle/
```

`HF_HUB_OFFLINE=1`でもWhistleがロード(0.17秒)・文字起こしできた。

```
$ HF_HUB_OFFLINE=1 CACTUS_TELEMETRY=0 python -c "import cactus,time; t=time.time(); w=cactus.Whistle(); print('offline load',time.time()-t); print(w.transcribe('experiments/day-073/audio/en_us-1671__row_000110.wav')['text'][:80])"
offline load 0.17129826545715332
Congress began funding the Occinity Initiative in fiscal 2005 and specified that
```
