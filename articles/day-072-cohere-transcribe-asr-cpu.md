---
title: "Cohere謹製の新ASRモデルをGPU無しのCPUだけで動かしてみた"
emoji: "🎙️"
type: "tech"
topics: ["ai", "asr", "huggingface", "transformers", "python"]
published: false
---

Hugging FaceのModelsトレンディングに、Cohere Labsが公開した新しい音声認識(ASR)モデル[`CohereLabs/cohere-transcribe-2.0`](https://huggingface.co/CohereLabs/cohere-transcribe-2.0)(Apache-2.0)が載っていた。
筆者はこの100日チャレンジでLLMやエージェント系のツールを多く扱ってきたが、音声認識モデルを実際に動かすのは今回が初めてだった。
GPUの無いCPUだけの環境で、2Bパラメータのモデルがどこまで動くのかを実際に手を動かして確認した。

結論を先に書く。

- **CPUのみ(4 vCPU、GPUなし)でも問題なくロード・推論できた。** 10〜26秒の音声に対し推論時間は約3〜7秒。
- 逐語版(verbatim)とクリーン版(clean)の文字起こしは、**フィラー語の無い朗読音声では完全に同一の出力になった**。差が出るのはフィラー語や言い直しが実際に含まれる音声だけだった。
- 単語レベルタイムスタンプは、波形から独自に推定した発話開始時刻と0.03〜0.07秒差で一致し、公式のreference出力とも数値まで完全一致した。
- モデルカードは「4秒未満のクリップは言語自動検出の精度が落ちる」と書いているが、実際に試すと**2秒では自動検出も明示指定も両方が空文字列を返し、むしろ10秒の音声の方で自動検出特有の表記ミスが出た**。

出典: https://huggingface.co/CohereLabs/cohere-transcribe-2.0 (Apache-2.0)
検証環境: Intel(R) Xeon(R) Processor @ 2.10GHz、4 vCPU、RAM 15GiB、GPUなし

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

モデルカードのQuick Startは`device_map="auto"`でGPUを前提にしているが、今回の環境にGPUは無い。
`device_map`を外してfloat32でCPUにロードしたところ、特別なエラーも無くロードできた。

```python
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor
import torch

processor = AutoProcessor.from_pretrained("CohereLabs/cohere-transcribe-2.0")
model = AutoModelForSpeechSeq2Seq.from_pretrained("CohereLabs/cohere-transcribe-2.0", dtype=torch.float32)
```

実測したパラメータ数は2.147B（モデルカードの「2B」と一致）、重み(約4.3GB)のダウンロード後のロード時間は26.4秒だった。

まず、モデルカードのQuick Start例(リモートURL上の音声をそのまま渡す)を、コードを一切変えずに実行した。

```
Their thermal behavior is not as steady as large caves on Earth that often maintain a fairly constant
temperature, but is consistent with these being deep holes in the ground, said Glenn Cushing of the
United States Geological Survey Astrogeology Team and of Northern Arizona University located in
Flagstaff, Arizona.
```

推論時間は6.80秒で、出力はモデルカード記載の例と完全に一致した。
GPUを前提にしたコード例が、CPU・float32という異なる条件でも同じ結果を返したことになる。

## 逐語版とクリーン版、本当に差が出るのか

ここが今回いちばん意外だった点だ。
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
この誤りはモデル公式リポジトリに収録されている公式のreference出力にも同じ形で記録されており、モデル自身が持つ既知の弱点だと確認できた。
また、この4本の文字起こしは公式reference出力と4/4件すべて完全一致し、後述する単語タイムスタンプも数値まで一致した。
CPU・float32という、モデルカードの想定と異なる条件でも決定論的に同じ出力が得られることを、ここで確認できた。

差が本当に出るところも見ておきたかったので、モデルカードのUsage例で使われている天気予報の音声サンプル(フィラー語"uh"入り)で同じ比較をやり直した。

```
verbatim: Yesterday it was, uh, 35 degrees in Barcelona, but today the temperature will go
          go down to minus, uh, 20 degrees.
clean:    Yesterday it was 35 degrees in Barcelona, but today the temperature will go down
          to minus 20 degrees.
```

ここでは明確に差が出た。
verbatimは2箇所の"uh"と言い直し("go go")をそのまま残し、cleanはそれらを全て取り除いた。
フィラー語の有無によって挙動が変わることは確認できたが、「どんな音声でも差が出る」わけではなく、入力の性質次第だということが、実際に2種類の音声を試してようやく分かった。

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

この時刻が実際の発話とどれだけズレているかを確かめたかったが、筆者には音声を聴いて秒数を確認する手段が無い。
代わりに、波形のRMSエネルギーから発話開始時刻を自分で推定するコードを書き、モデルが返した最初の単語の開始時刻と比較した。

| サンプル | モデルの時刻 | エネルギー推定 | 差 |
|---|---|---|---|
| 日本語短尺(「ロ」) | 2.40s | 2.43s | 0.03s |
| 英語短尺(「Congress」) | 0.46s | 0.49s | 0.03s |
| 日本語長尺(「社」) | 4.00s | 4.07s | 0.07s |

差は0.03〜0.07秒で、モデルカードが主張する「10ms解像度」とおおむね整合する結果になった(エネルギー推定自体にも数十ms単位の誤差はあるため、これより細かい精度までは主張できない)。
さらに、日本語・英語短尺サンプルの単語タイムスタンプは、公式reference出力の`words`配列と全単語・全時刻が完全一致した。

## モデルカードの注意書きを検証する: 短いクリップと言語自動検出

モデルカードには「4秒未満のクリップでは言語自動検出(`language=None`)の精度が落ちる」と明記されている。
日本語短尺サンプルを2.0秒・3.5秒・10.02秒(全体)に切り出し、`language=None`(自動検出)と`language="ja"`(明示指定)の両方で文字起こしして比べた。

| 切り出し長さ | 自動検出 | 言語を明示 |
|---|---|---|
| 2.0s | `""`(空文字列) | `""`(空文字列) |
| 3.5s | `ロスビー数が小さい。` | `ロスビー数が小さい。` |
| 10.02s(全体) | `ロス**B**数が小さいほど磁気判定に関して星の活性が低下するわけです。` | `ロス**ビー**数が小さいほど、磁気判定に関して星の活性が低下するわけです。` |

想定していたのとは違う結果になった。
2.0秒では自動検出・明示指定のどちらも**何も文字起こしできず**、空文字列を返した。
「精度が落ちる」というより、その手前の「そもそも何も出てこない」という失敗モードがあった。
3.5秒では両モードの出力に差は無く、どちらも音声の範囲を正しく文字起こしした。
そして、4秒以上のはずの10.02秒(全体)の方で、自動検出モードだけが「ロスビー」を「ロス**B**」(アルファベットの"B"が混入)と誤記するという、モデルカードが説明する範囲とは異なる差が出た。
今回試した1サンプル・3つの長さだけでモデルカードの主張自体を否定することはできないが、単純に「短ければ自動検出が弱い」と決めつけると見落とす挙動があることが、実際に試してみて分かった。

## まとめ

本チャレンジで初めて扱った音声認識モデルだったが、GPUの無いCPU環境でも、2Bパラメータのモデルが実用的な速度で動くことが確認できた。
特に印象的だったのは、verbatim/cleanという「2つのモードがあれば必ず違いが出る」と思い込んでいた機能が、入力音声の性質によっては全く同じ出力を返すという点と、モデルカードの注意書きをそのまま検証しようとしたら、書かれている内容とは少し違う形の弱点(短すぎるクリップでの完全な無出力)に出会った点だった。
ドキュメントに書かれた主張も、実際に手元の音声で試してみると、思っていたのと違う角度から確認できることがある。

---

- モデル: [CohereLabs/cohere-transcribe-2.0](https://huggingface.co/CohereLabs/cohere-transcribe-2.0)(Apache-2.0)
- `transformers`: GitHub `main`ブランチ(`5.28.0.dev0`、Apache-2.0)
- 検証コード・実行ログ全文: [experiments/day-072](https://github.com/Matsushima-A-830/ai-100days/tree/main/experiments/day-072)
