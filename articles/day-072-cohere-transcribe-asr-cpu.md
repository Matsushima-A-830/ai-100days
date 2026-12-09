---
title: "Cohereの音声認識モデルをCPUとGPUで検証。短尺クリップの「空文字列」は無音を切っていただけだった"
emoji: "🎙️"
type: "tech"
topics: ["ai", "asr", "huggingface", "transformers", "python"]
published: false
---

Hugging FaceのModelsトレンディングに、Cohere Labsが公開した新しい音声認識(ASR)モデル[`CohereLabs/cohere-transcribe-2.0`](https://huggingface.co/CohereLabs/cohere-transcribe-2.0)(Apache-2.0)が載っていた。
筆者はこの100日チャレンジでLLMやエージェント系のツールを多く扱ってきたが、音声認識モデルを実際に動かすのは今回が初めてだった。
GPUの無いCPUだけのマシンと、手元のGPU付きPCの両方で、2Bパラメータのモデルがどう動くかを確認した。

結論を先に書く。

- **CPUのみでも問題なくロード・推論できた。** 10秒の音声で約3秒、25秒の音声で約5〜7秒。RTX 5060 Ti(bf16)なら同じ音声が約0.65秒・約1.4〜1.7秒で、VRAMピークは4,219 MiBだった。
- CPU・float32での文字起こしと単語タイムスタンプは、モデル公式リポジトリのreference出力と**4/4件・全時刻まで完全一致**し、2台のマシンで同じ結果になった。
- 逐語版(verbatim)とクリーン版(clean)は、**フィラー語の無い朗読音声では完全に同一の出力**になった。差が出るのはフィラー語や言い直しが実際に含まれる音声だけだった。
- モデルカードの「4秒未満は言語自動検出の精度が落ちる」を検証しようとして、**最初は音声の先頭から切り出したため無音を入力していた。** 発話の位置に揃えて測り直すと、1〜6秒の20クリップで自動検出と言語指定の差は文末の句読点程度しか無かった。

出典: https://huggingface.co/CohereLabs/cohere-transcribe-2.0 (Apache-2.0)
検証環境: (1) Intel(R) Xeon(R) Processor @ 2.10GHz、4 vCPU、RAM 15GiB、GPUなし (2) AMD Ryzen 7 7700、RAM 30GiB、RTX 5060 Ti 16GB(WSL2)

## モデルの概要

`cohere-transcribe-2.0`は、Cohere LabsとCohereが公開した2BパラメータのオープンウェイトASRモデルで、前バージョン`cohere-transcribe-03-2026`の後継にあたる。
Conformer型のエンコーダ・デコーダ構成で、14言語(英語・中国語・日本語・韓国語・ベトナム語・アラビア語など)に対応する。
単語レベルのタイムスタンプ付与、言語の自動検出、既存の文字起こしに対するフォースアラインメントが新機能として加わった。
文字起こしは、フィラー語("あの"、"uh"等)や言い直しをそのまま残す「逐語版(verbatim)」と、口述・ディクテーション向けにそれらを除いた「クリーン版(clean)」の2モードを選べる。
より小型の450Mパラメータ版(Cohere Transcribe 2 Nano)も同時に公開されている。

ライセンスはApache-2.0。
推論は`transformers`のmainブランチ(次回リリースにまだ入っていないコード)で行う前提になっており、今回のインストール時点では`transformers==5.28.0.dev0`、`torch==2.15.0+cu132`だった。
Cohereのホスト版API(`transcribe-2.0`)を使う場合はAPIキーが必要だが、今回はAPIキー不要で自分の重みをローカル実行する方法だけを使った。

## CPUだけでロード・推論できるか

モデルカードのQuick Startは`device_map="auto"`でGPUを前提にしている。
GPUの無いXeonマシンで`device_map`を外し、float32でCPUにロードしたところ、特別なエラーも無くロードできた。

```python
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor
import torch

processor = AutoProcessor.from_pretrained("CohereLabs/cohere-transcribe-2.0")
model = AutoModelForSpeechSeq2Seq.from_pretrained("CohereLabs/cohere-transcribe-2.0", dtype=torch.float32)
```

実測したパラメータ数は2.147B(モデルカードの「2B」と一致)、重み(約4.3GB)のダウンロード後のロード時間は26.4秒だった。

まず、モデルカードのQuick Start例(リモートURL上の音声をそのまま渡す)を、コードを一切変えずに実行した。

```
Their thermal behavior is not as steady as large caves on Earth that often maintain a fairly constant
temperature, but is consistent with these being deep holes in the ground, said Glenn Cushing of the
United States Geological Survey Astrogeology Team and of Northern Arizona University located in
Flagstaff, Arizona.
```

推論時間は6.80秒で、出力はモデルカード記載の例と完全に一致した。
GPUを前提にしたコード例が、CPU・float32という異なる条件でも同じ結果を返したことになる。

検証スクリプト一式(`run_asr.py`・`run_filler.py`)は、手元のRyzen 7 7700のPCでもREADMEのコマンドそのままでインストール・実行できた。
出力された`results_raw.json`を推論時間以外で比較すると、Xeonマシンでの結果と文字起こし・タイムスタンプ・短尺クリップの結果まで完全に一致した。

```
identical (excluding times): True
```

## 逐語版とクリーン版、本当に差が出るのか

モデル公式リポジトリに同梱されているテスト音声(FLEURSベンチマークの読み上げ音声、日本語・英語の短尺・長尺各1本)で、`transcript_mode="verbatim"`と`transcript_mode="clean"`の両方を実行した。

```python
inputs = processor.apply_transcription_request(
    "ja_jp-1744__row_000641.wav", language="ja", transcript_mode="verbatim"
).to(model.device, dtype=model.dtype)
outputs = model.generate(**inputs)
print(processor.decode(outputs, skip_special_tokens=True, audio_chunk_index=inputs["audio_chunk_index"])[0])
```

4本すべてで、verbatimとcleanの出力は**文字単位で完全に同一**だった。
日本語の短尺サンプルの出力はこうなる。

```
ロスビー数が小さいほど、磁気判定に関して星の活性が低下するわけです。
```

理由はすぐに分かった。
FLEURSのテスト音声はニュース記事のような書き言葉を読み上げたもので、そもそもフィラー語や言い直しが含まれていない。
フィラー語が無ければ、除去する対象が無いのでverbatim/cleanの出力は一致する。
「2つのモードを指定すれば必ず違う結果が返ってくる」という思い込みは誤りだった。

なお、この出力は元のFLEURS正解ラベル「ロスビー数が小さいほど**磁気反転**に関して星の活性が低下するわけです」の「磁気反転」(じきはんてん)を「**磁気判定**」(じきはんてい)と取り違えている。
この誤りはモデル公式リポジトリに収録されている公式のreference出力(`tests/samples.json`)にも同じ形で記録されており、モデル自身が持つ既知の弱点だと確認できた。
4本の文字起こしは公式reference出力と4/4件すべて完全一致した。

差が本当に出るところも見ておきたかったので、モデルカードのUsage例で使われている天気予報の音声サンプル(フィラー語"uh"入り)で同じ比較をやり直した。

```
verbatim: Yesterday it was, uh, 35 degrees in Barcelona, but today the temperature will go
          go down to minus, uh, 20 degrees.
clean:    Yesterday it was 35 degrees in Barcelona, but today the temperature will go down
          to minus 20 degrees.
```

ここでは明確に差が出た。
verbatimは2箇所の"uh"と言い直し("go go")をそのまま残し、cleanはそれらを全て取り除いた。
フィラー語の有無によって挙動が変わることは確認できたが、「どんな音声でも差が出る」わけではなく、入力の性質次第だということが、2種類の音声を試してようやく分かった。

## 単語タイムスタンプはどこまで正確か

`return_alignment_logits=True`を渡すと、単語レベルのタイムスタンプが取得できる。

```python
outputs = model.generate(**inputs, return_alignment_logits=True)
transcripts = processor.decode(outputs.sequences, skip_special_tokens=True)
timestamps = processor.align_word_timestamps(
    transcripts, outputs.alignment_logits, inputs["attention_mask"],
    language="ja", audio_chunk_index=inputs["audio_chunk_index"],
)
```

この時刻が実際の発話とどれだけズレているかを確かめるため、波形のRMSエネルギーから発話開始時刻を推定するコードを書き、モデルが返した最初の単語の開始時刻と比較した。

| サンプル | モデルの時刻 | エネルギー推定 | 差 |
|---|---|---|---|
| 日本語短尺(「ロ」) | 2.40s | 2.43s | 0.03s |
| 英語短尺(「Congress」) | 0.46s | 0.49s | 0.03s |
| 日本語長尺(「社」) | 4.00s | 4.07s | 0.07s |

差は0.03〜0.07秒で、モデルカードが主張する「10ms解像度」とおおむね整合する結果になった(エネルギー推定自体にも数十ms単位の誤差はあるため、これより細かい精度までは主張できない)。
さらに、日本語・英語短尺サンプルの単語タイムスタンプは、公式reference出力の`words`配列と全単語・全時刻が完全一致した。

この表の1行目は、次の節で筆者がつまずいた原因そのものでもある。
日本語短尺サンプルは、発話が**2.43秒目から**始まる。

## 短いクリップと言語自動検出: 最初の検証は無音を切っていた

モデルカードには「4秒未満のクリップでは言語自動検出(`language=None`)の精度が落ちる」と明記されている。
最初の検証では、日本語短尺サンプルを**先頭から**2.0秒・3.5秒・10.02秒(全体)に切り出し、`language=None`(自動検出)と`language="ja"`(明示指定)で比べた。

| 先頭からの切り出し | 自動検出 | 言語を明示 |
|---|---|---|
| 0〜2.0s | `""`(空文字列) | `""`(空文字列) |
| 0〜3.5s | `ロスビー数が小さい。` | `ロスビー数が小さい。` |
| 0〜10.02s(全体) | `ロスB数が小さいほど磁気判定に…` | `ロスビー数が小さいほど、磁気判定に…` |

この表だけを見ると、「2秒では何も出てこず、むしろ長い方で自動検出だけが誤記する」という、モデルカードとは違う形の弱点に見えた。
しかし、発話が始まるのは2.43秒目なので、0〜2.0秒のクリップには発話が入っていない。
タイムスタンプ検証と同じRMSの閾値で測ると、0〜2.0秒の区間はRMSの最大値すら閾値を下回っていた。

```
ja_short speech onset=2.43s threshold=0.03608
clip 0-2.0s: max_rms=0.03417 (thr 0.03608) frames_above_thr=0.00s speech_after_onset=0.00s
clip 0-3.5s: max_rms=0.37733 (thr 0.03608) frames_above_thr=1.03s speech_after_onset=1.07s
```

空文字列は、無音に対する正しい出力だった。
3.5秒のクリップも、中身は約1秒分の発話でしかない。

そこで、4サンプルそれぞれについて推定した発話開始の0.1秒手前から1・2・3・4・6秒を切り出し、自動検出と明示指定を比べ直した(計20クリップ)。

```
[ja_short start=2.33s dur=1.0s] same=True
  auto: ロスビー数が小さい。
  ja:   ロスビー数が小さい。
[en_short start=0.39s dur=1.0s] same=True
  auto: Congress began.
  en:   Congress began.
```

| 実行条件 | 出力が完全一致 | 差の中身 |
|---|---|---|
| CPU float32 | 17/20 | 文末の「。」「.」の有無が2件、明示指定側が「…わけ。」で切れたものが1件 |
| GPU bfloat16 | 19/20 | 文末の「。」の有無が1件 |

1秒のクリップでも、自動検出・明示指定のどちらも発話内容を文字起こしできた。
違いは文末の句読点か最後の1語だけで、言語を取り違えた例は1件も無かった。
今回の4サンプルの範囲では、「4秒未満で自動検出が弱くなる」傾向は観測できなかった。
ただし、試したのは日本語と英語のはっきりした朗読音声だけなので、モデルカードの注意書き自体を否定するものではない。

「ロスB」のほうも、自動検出に固有の誤りではなかった。

| 実行条件 | 入力 | language | 出力の先頭 |
|---|---|---|---|
| CPU float32 | 全体(10.02s) | None | ロス**B**数が… |
| CPU float32 | 全体(10.02s) | ja | ロス**ビー**数が… |
| CPU float32 | 2.33秒目から6秒 | ja | ロス**B**数が… |
| GPU bfloat16 | 全体(10.02s) | ja | ロス**B**数が… |

言語を明示していても、切り出し方や数値精度が変わるだけで「ロスB」が出た。
「ロスビー」と「ロスB」は、入力のわずかな差で入れ替わる境界上の揺れと見るのが妥当だった。

## GPUで動かすとどうなるか

手元のRTX 5060 Ti 16GBで、モデルカードのQuick Startと同じ`device_map="auto"`・`dtype=torch.bfloat16`でロードした。

```python
model = AutoModelForSpeechSeq2Seq.from_pretrained(
    "CohereLabs/cohere-transcribe-2.0", device_map="auto", dtype=torch.bfloat16
)
```

ウォームアップ1回の後、各音声を3回推論した平均を、同じPCのCPU(float32)と比べた。

| サンプル | 音声の長さ | CPU fp32 | GPU bf16 |
|---|---|---|---|
| 日本語短尺 | 10.02s | 2.95s | 0.64s |
| 日本語長尺 | 24.72s | 6.37s | 1.71s |
| 英語短尺 | 10.02s | 3.02s | 0.67s |
| 英語長尺 | 25.68s | 5.30s | 1.39s |

GPUはCPUの約4倍速く、25秒の音声を2秒かからずに文字起こしできた。
`torch.cuda.max_memory_allocated()`のピークは4,219 MiBで、16GBのVRAMには十分な余裕がある。

出力は、日本語短尺以外の4本(天気予報サンプルのverbatim/cleanを含む)でCPU float32と同一だった。
日本語短尺だけは、前の節の表のとおり「ロスB数が小さいほど磁気判定に…」(読点なし)となり、公式reference出力とも一致しなくなった。
公式referenceと完全一致したのはCPU・float32で動かしたときで、bf16では境界上の1語が揺れる。

## まとめ

本チャレンジで初めて扱った音声認識モデルだったが、GPUの無いCPU環境でも2Bパラメータのモデルが実用的な速度で動き、公式reference出力と全時刻まで一致する結果が2台のマシンで再現した。
GPUがあれば、VRAM 4GiB強で25秒の音声を2秒以内に文字起こしできる。

いちばんの反省は、短尺クリップの検証だった。
タイムスタンプの検証で「発話は2.43秒目から始まる」と自分で測っていたのに、短尺クリップを先頭から切り出し、無音に対する空文字列を「モデルの弱点」と読んでいた。
発話位置に揃えて測り直すと、自動検出と言語指定の差はほとんど消え、残った「ロスB」も言語指定とは関係なく揺れる誤りだった。
入力を短く切る検証では、切り出した区間に本当に音声が入っているかを先に確かめる必要がある。

---

- モデル: [CohereLabs/cohere-transcribe-2.0](https://huggingface.co/CohereLabs/cohere-transcribe-2.0)(Apache-2.0)
- `transformers`: GitHub `main`ブランチ(`5.28.0.dev0`、Apache-2.0)
- 検証コード・実行ログ全文: [experiments/day-072](https://github.com/Matsushima-A-830/ai-100days/tree/main/experiments/day-072)
