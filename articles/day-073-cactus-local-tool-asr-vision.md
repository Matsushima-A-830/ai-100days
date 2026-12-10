---
title: "ツール呼び出し・音声認識・画像説明が1つのpipパッケージでCPUだけで動くcactus-computeを試した"
emoji: "🌵"
type: "tech"
topics: ["ai", "llm", "python", "huggingface", "edgeai"]
published: false
---

GitHub TrendingのPythonで急上昇していた[`cactus-compute/cactus`](https://github.com/cactus-compute/cactus)(Apache-2.0)を試した。
`pip install cactus-compute`だけで、ツール呼び出し・構造化データ抽出用の小型LLM「Needle」、音声認識「Whistle」、画像説明「Mirage」という3つのモダリティをCPUだけでローカル実行できる、というライブラリだ。
筆者はエッジAI向けにこの手の「全部入り軽量パッケージ」を触るのは初めてだったので、実際にインストールして3モダリティすべてを動かし、README記載の「7言語対応」(英独仏西伊蘭波)に日本語が含まれない点を実際に試して確認した。

結論を先に書く。

- **3モダリティとも、CPUのみ・GPU無し・APIキー無しで実際に動いた。** モデル重みの合計ダウンロードサイズは約72MBと小さく、ロード時間は各0.1〜0.7秒、1回の推論はXeon 4 vCPUでも0.2〜1.5秒程度だった。
- **「初回ダウンロード後はオフラインで動く」という主張は実機で確認できた。** `HF_HUB_OFFLINE=1`を付けて再実行しても問題なく動いた。
- **日本語音声をWhistleに投げると、対応7言語のどれかに誤判定され、元の音声と無関係な文章をそれらしく生成してしまう。** 無音や記号化ではなく、流暢な文として出力されるのが紛らわしい。言語を明示指定すれば`RuntimeError`で安全に失敗することも確認した。
- Needle(ツール呼び出し)も日本語クエリでは正しく動かず、前回のツール呼び出し結果を繰り返すだけになったり、ツールが登録されているのに「ツールが無い」と誤判断したりする挙動が見られた。
- Mirage(画像説明)は図形の色・形を正しく検出し、画像内の文字列も`text`フィールドで読み取った。
- 手元のRyzen 7 7700のPCでも、日本語音声の誤訳の文面以外は同じ出力になり、推論は約2.5倍速かった。

出典: https://github.com/cactus-compute/cactus (Apache-2.0。2026-12-09のGitHub Trending Pythonで+73star/日、累計15,328star)
検証環境: (1) Intel(R) Xeon(R) Processor @ 2.10GHz、4 vCPU、RAM 15GiB、GPUなし (2) AMD Ryzen 7 7700、RAM 30GiB、WSL2(GPUは搭載しているがcactus-computeはCPUで実行)

## cactus-computeの概要

`cactus-compute`は、PyPIからインストールできる単一のPythonパッケージで、以下の3モダリティを提供する。

- **Needle**: ツール呼び出し(agentic tool-calling)・構造化データ抽出用の小型LLM(`needle3`)
- **Whistle**: 音声認識(英語・ドイツ語・フランス語・スペイン語・イタリア語・オランダ語・ポーランド語の7言語)
- **Mirage**: 画像説明・物体検出

いずれも初回実行時にHugging Face Hubからモデル重みを自動ダウンロードしてキャッシュし、以後はオフラインで動く。
パッケージ本体・各モデル重み(`Cactus-Compute/needle3`、`Cactus-Compute/whistle`)ともにApache-2.0ライセンスであることを、`pip show`とHugging Faceのモデルカードで確認した。
追加で`cactus-mlx`を入れるとApple Silicon上でのLLM実行にも対応するが、今回の検証環境にApple Siliconは無いため、コア機能(Needle/Whistle/Mirage)の検証を優先し未検証とした。

```
$ pip show cactus-compute
Name: cactus-compute
Version: 4.3.1
License: Apache-2.0
Requires: huggingface_hub, Pillow, pydantic
```

初回実行後のダウンロード容量を確認した。

```
$ du -shL ~/.cache/huggingface/hub/models--Cactus-Compute--*/
996K  models--Cactus-Compute--cactus/
21M   models--Cactus-Compute--mirage/
34M   models--Cactus-Compute--needle3/
17M   models--Cactus-Compute--whistle/
```

シンボリックリンクの先の実体を数えると、4モデル(ランタイム本体含む)で合計約72MBと、エッジ向けを名乗るだけあって軽量だった。

## Needle: ツール呼び出しを試す

READMEの例に沿って、天気を返すダミーツールを登録したエージェントを作った。

```python
import cactus

@cactus.tool
def get_weather(city: str):
    "Get the current weather for a city."
    return {"city": city, "temp_c": 27, "sky": "clear"}

with cactus.Cactus(tools=[get_weather]) as agent:
    print(agent.run("What's the weather in Lagos?")["results"])
```

実行結果は正しく`get_weather(city="Lagos")`が呼ばれ、`[{"city": "Lagos", "temp_c": 27, "sky": "clear"}]`が返った。
ロード時間は0.71秒、decode速度は609〜678 tok/s、peak RAMは124.7MBだった。

ここで同じエージェントインスタンスのまま、別のクエリを投げてみた。

```python
agent.run("東京の天気を教えてください。")
agent.run("Please just say hello in one short sentence.")
agent.run("こんにちはと一言だけ返してください。")
```

3つとも、**最初の"Lagos"のツール呼び出し結果がそのまま返ってきた。**
"東京の天気"と聞いても"Lagos"のまま、天気と無関係な「一言だけ返してください」という指示でも"Lagos"のままだった。
3つ目と4つ目の`reasoning`フィールドには"All three tasks completed. Respond with concrete values."のように、実際には存在しない複数タスクをこなしたかのような文言が入っていた。

文脈の持ち越しを疑い、クエリごとに新しい`Cactus`インスタンスを作って同じ4クエリを実行し直した。

| クエリ | type | reasoning | results |
|---|---|---|---|
| "What's the weather in Lagos?" | respond | "User asked a question, respond with the weather value." | `[{"city":"Lagos","temp_c":27,"sky":"clear"}]`(正しい) |
| "東京の天気を教えてください。" | call | "No tool available for weather queries." | `[]`(ツールは登録されているのに「無い」と誤認識) |
| "Please just say hello in one short sentence." | call | "No tool available for sending text." | `[]`(ツール不要の判断自体は妥当) |
| "こんにちはと一言だけ返してください。" | respond | "Result temp 27°C clear -> respond with that value" | `[{"city": "こんにちはと一言だけ返してください。", "temp_c": 27, "sky": "clear"}]` |

最後の例がもっとも分かりやすい。
日本語の指示文そのものが`city`引数に丸ごと渡され、ツールが実行され、その結果がそのまま返ってきている。
英語の天気クエリは新規インスタンスでも正しく動いているので、これは文脈持ち越しの問題だけではなく、**日本語の自然文をNeedleがうまくルーティングできていない**ことを示している。

もう一つわかったのは、`run()`はNeedleの出力を人間向けの自然文としては返さないという点だ。
ツールが不要な「say hello」のようなクエリには空の`results`が返るだけで、挨拶の文章そのものは生成されない。
READMEにも「ツール呼び出し・構造化抽出用」と書かれている通り、Needleは汎用チャットボットとして使うものではない、と実際に動かして確認できた。

## Whistle: 音声認識で日本語を試す

Whistleの対応言語は、パッケージ内の定数で確認できる。

```python
>>> import cactus.agent.whistle as w
>>> w.LANGUAGES
('en', 'de', 'fr', 'es', 'it', 'nl', 'pl')
```

日本語('ja')は含まれていない。
著作権的に問題のない音声サンプルとして、過去の検証(Day 072、Cohere Transcribe 2)で使った音声モデル公式リポジトリ同梱のFLEURSテスト音声(日本語2本・英語2本、16kHzモノラルWAV)を流用し、実際に日本語音声をどう処理するか試した。

```python
w = cactus.Whistle()
w.transcribe("ja_jp-1744__row_000641.wav")  # 日本語10秒、language未指定(auto-detect)
```

結果は以下の通り。

```json
{"text": "Non sono visto di qualsiasi ecologica, anche in Italia ci si deve fosse una cassetta e il cassetto è la chiesa.",
 "language": "it", "ttft_ms": 1029.1, "decode_tps": 276.0}
```

言語は"it"(イタリア語)と誤検出され、出力されたテキストも元の日本語音声の内容とは無関係なイタリア語の文章だった。
別の日本語音声(25秒)では"pl"(ポーランド語)と誤検出され、"Dziękuję bardzo."(どうもありがとう)という、やはり内容と無関係な短い文が出力された。
無音や記号の羅列ではなく、流暢な一文として出てくるため、文字起こしが成功したように見えてしまうのが実運用上は紛らわしい。

`language="ja"`を明示指定すると挙動が変わった。

```python
>>> w.transcribe("ja_jp-1744__row_000641.wav", language="ja")
RuntimeError: unknown language ja
```

対応外の言語コードを渡すと例外を投げて安全に止まる。
対応言語を事前にバリデーションしておけば、ハルシネーションした誤字幕を出す事故は防げるとわかった。
比較のため英語音声(10秒・26秒)も試すと、auto-detect・`language="en"`明示指定のいずれでも言語は"en"と正しく判定され、同じテキストが出た。
ただし文字起こしそのものは完璧ではなく、"Obscenity Initiative"が"Occinity Initiative"に、"students can define their positions"が"Supers can define their oppositions"になるなど、固有名詞や一部の単語に誤認識があった。
大意は取れるが、逐語的な正確さはDay 072で試した2BパラメータのCohere Transcribe 2に及ばない。
ロード時間は0.14秒、10秒クリップの文字起こしは1.19〜1.38秒だった。

## Mirage: 画像説明を試す

著作権的に問題のない自作画像(PILで生成した図形画像)を2枚用意し、`describe()`を試した。

1枚目は白背景に赤い円・青い四角・緑の三角形を置いた画像。

```json
{"scene": {"background": "white", "style": "graphic design"},
 "objects": [
   {"name": "red circle",     "score": 0.834},
   {"name": "blue square",    "score": 0.745},
   {"name": "green triangle", "score": 0.766}
 ]}
```

3つの図形すべてを正しい色・形で検出し、バウンディングボックスとセグメンテーションマスクまで出力した。

2枚目はベージュ背景に黄色い円、黒いバナーに白文字で"CACTUS DAY 073 TEST"と書き込んだ画像。

```json
{"scene": {"background": "beige", "style": "graphic design"},
 "objects": [
   {"name": "yellow circle", "description": {"color": "yellow", "shape": "circle"}},
   {"name": "black banner",  "description": {"color": "black", "shape": "rectangular"}},
   {"name": "text",          "description": {"color": "white"}}
 ],
 "text": [
   {"string": "CACTUS DAY073 TEST", "score": 0.387},
   {"string": "O73",                "score": 0.325}
 ]}
```

`objects`の中では、文字は"text"という名前の物体として検出されるだけだった。
筆者は最初この`objects`だけを見て「OCRはしない」と判断していたが、戻り値を見直すと`objects`とは別に`text`フィールドがあり、文字列が読み取られていた。
"DAY"と"073"の間のスペースが抜けている点と、"073"の部分を"O73"(先頭が英字のO)として重複検出した低スコアの候補が混ざる点を除けば、バナーの文字は読めている。
図形だけの1枚目では`text`は空配列で、`reasoning`フィールドにも"no text or numbers to read"と出ていた。
戻り値のキーが`scene`・`objects`・`text`・`relations`など複数に分かれているので、使う側はどのキーを見るかを意識する必要がある(フォームの値を抜き出す`extract()`メソッドは今回未検証)。
ロード時間は0.20秒、画像説明は1.27〜1.53秒だった。

## ローカルPCで同じスクリプトを実行する

手元のPC(AMD Ryzen 7 7700、RAM 30GiB、WSL2、Python 3.14.7)でも、READMEのコマンドどおりにインストールして5本の検証スクリプトをそのまま実行した。
RTX 5060 Tiを積んだPCだが、実行中に`nvidia-smi`でGPUを使うプロセスは見られず、cactus-computeはCPUで動いていた。

出力のJSONを、速度や`confidence`・`score`などの数値を除いてXeonマシンの結果と突き合わせると、差分は1か所だけだった。

```
== whistle_results.json
  DIFF .ja_short.None.result.text
    routine: Non sono visto di qualsiasi ecologica, anche in Italia ci si deve fosse una cassetta e il cassetto è la chiesa.
    local  : Non sono visto di qualsiasi ecologia che ha anche iniciato, se non casseva, telecaso dell'attivismo.
```

Needleの「Lagosの繰り返し」「No tool available」「日本語の指示文を`city`に渡す」、Whistleの言語誤判定(it/pl)と`RuntimeError`、Mirageの物体とOCR結果は、すべて同じだった。
変わったのは日本語10秒クリップの誤訳文面だけで、言語判定は同じ"it"のまま、別のイタリア語の文になった。
手元のPCで同じクリップを同一インスタンスで3回、新規インスタンスで2回文字起こしすると、5回とも同じ文面だった。
同じマシンなら毎回同じ誤訳が出て、マシンが変わると誤訳の中身が変わる。
誤訳の文面そのものには意味が無いことが、この差からもわかる。

速度は`run_timing.py`(各3回)で比べた。

| 指標 | Xeon 4 vCPU | Ryzen 7 7700 |
|---|---|---|
| Needle `run()` 1回 | 0.21〜0.24秒 | 0.09〜0.10秒 |
| Whistle 10秒音声 | 1.19〜1.38秒 | 0.47〜0.49秒 |
| Mirage `describe()` 1回 | 1.27〜1.53秒 | 0.49〜0.54秒 |

ロード時間はどちらも0.1〜0.7秒台で、推論はRyzen 7 7700の方が約2.5倍速かった。
Ryzen 7 7700ではNeedleのdecode速度が1,088〜1,286 tok/sだった。
`HF_HUB_OFFLINE=1`を付けた再実行もこちらで動いた。

## まとめ

`cactus-compute`は、1つのpipパッケージでツール呼び出し・音声認識・画像説明をCPUだけでローカル実行できるという主張を、3モダリティとも実際に動かして確認できた。
合計72MBという軽さと、0.1〜0.7秒のロード時間、オフライン動作も実機で確認できた点は素直に評価できる。
一方で、日本語の扱いには明確な限界があった。
Whistleは対応外言語の音声を流暢な誤訳文としてハルシネーションし、Needleも日本語クエリのルーティングに失敗した。
Whistleは言語を明示指定すれば対応外の言語を`RuntimeError`で弾けるし、Needleも英語で指示すれば正しく動いた。
「日本語非対応の軽量モデル」という前提を把握して使う分には実用に耐えると感じた。
Mirageについては、戻り値の一部のキーだけを見て「できない」と判断しかけた。
構造化された出力を返すツールは、結論を書く前に戻り値のキーを全部確認するべきだという教訓も残った。

## 参考

- リポジトリ: https://github.com/cactus-compute/cactus (Apache-2.0)
- Needle(モデル重み): https://huggingface.co/Cactus-Compute/needle3 (Apache-2.0)
- Whistle(モデル重み): https://huggingface.co/Cactus-Compute/whistle (Apache-2.0)
