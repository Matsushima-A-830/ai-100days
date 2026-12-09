# Day 072: CohereLabs/cohere-transcribe-2.0 を実機(CPUのみ)で検証した結果

対象: https://huggingface.co/CohereLabs/cohere-transcribe-2.0 (Apache-2.0)
検証実行環境: Intel(R) Xeon(R) Processor @ 2.10GHz、4 vCPU、RAM 15GiB、GPUなし(CPUのみ)

## 1. ライセンス・環境確認

モデルカードが明記している通り、推論にはPython 3.11+と`transformers`のmainブランチ(リリース前のコード)が必要。
実際にインストールしたバージョンを記録する。

```bash
$ python3 -m venv .venv-asr
$ .venv-asr/bin/pip install "transformers[torch,audio] @ git+https://github.com/huggingface/transformers" soundfile
...
Successfully installed ... torch-2.15.0 ... transformers-5.28.0.dev0 ...
$ .venv-asr/bin/python -c "import transformers, torch; print(transformers.__version__, torch.__version__)"
5.28.0.dev0 2.15.0+cu132
```

- `transformers`: `5.28.0.dev0`(2026-12-08時点のGitHub `main`、コミット`6d5e3fe`付近。ライセンスはApache-2.0)。
- `torch`: PyPI配布の通常版`2.15.0+cu132`。CUDA同梱ビルドだが、このRoutine実行環境にGPUが無いため実際は全てCPUで実行した
  (`download.pytorch.org`のCPU専用ホイール配布元はこのセッションのネットワークポリシーで403 Forbiddenのため利用できず、
  PyPIの通常版torchを使った。CUDA関連の依存パッケージ(nvidia-*)は数GB分ダウンロードされるが、推論自体はCPUのみで行った)。
- モデル本体(`CohereLabs/cohere-transcribe-2.0`)のライセンスはHugging Face上で`apache-2.0`と明記。
  `model.safetensors`は約4.3GB(2.147Bパラメータ、BF16相当のサイズ)。

## 2. モデルのロード(CPU)

```python
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor
processor = AutoProcessor.from_pretrained("CohereLabs/cohere-transcribe-2.0")
model = AutoModelForSpeechSeq2Seq.from_pretrained("CohereLabs/cohere-transcribe-2.0", dtype=torch.float32)
```

- モデルカードのQuick Startは`device_map="auto"`でGPUを想定しているが、GPUが無い本環境では省略して
  CPU上にfloat32でロードした。エラーなくロードできた。
- パラメータ数(実測): `sum(p.numel() for p in model.parameters()) / 1e9` = **2.147B**(モデルカードの「2B」と一致)。
- ロード時間(CPU、重みダウンロード後・ディスクキャッシュあり): **26.4秒**。
- 重みのダウンロードサイズ: 約4.3GB(safetensors)。ダウンロード自体はHugging Face Hubから問題なく完了した。

## 3. 公式Quick Startの再現(サニティチェック)

モデルカード記載のQuick Start例(リモートURL上の音声ファイルをそのまま渡す)をそのまま実行した。

```python
audio = "https://huggingface.co/datasets/hf-internal-testing/dummy-audio-samples/resolve/main/fleurs_en_us_test_0346.wav"
inputs = processor.apply_transcription_request(audio, language="en").to(model.device, dtype=model.dtype)
outputs = model.generate(**inputs)
print(processor.decode(outputs, skip_special_tokens=True, audio_chunk_index=inputs["audio_chunk_index"])[0])
```

実際の出力(推論時間 6.80秒、CPU):

```
Their thermal behavior is not as steady as large caves on Earth that often maintain a fairly constant
temperature, but is consistent with these being deep holes in the ground, said Glenn Cushing of the
United States Geological Survey Astrogeology Team and of Northern Arizona University located in
Flagstaff, Arizona.
```

モデルカードに記載されている出力例と**完全に一致**した。CPUのみ・float32という、モデルカードが想定する
`device_map="auto"`(GPU)とは異なる実行条件でも、同じ出力が再現できることを確認した。

## 4. 逐語版(verbatim)とクリーン版(clean)の文字起こし比較

リポジトリに同梱されているテスト音声(`tests/audio/`、FLEURSベンチマークの読み上げ音声、日本語・英語の短尺/長尺
各1本)で、`transcript_mode="verbatim"`と`transcript_mode="clean"`の両方を実行した。

| サンプル | 言語 | 長さ | verbatim推論時間 | clean推論時間 |
|---|---|---|---|---|
| ja_short (`ja_jp-1744__row_000641.wav`) | ja | 10.02s | 2.90s | 2.98s |
| ja_long (`ja_jp-1961__row_000592.wav`) | ja | 24.72s | 6.12s | 6.78s |
| en_short (`en_us-1671__row_000110.wav`) | en | 10.02s | 2.98s | 3.21s |
| en_long (`en_us-1852__row_000300.wav`) | en | 25.68s | 5.30s | 5.71s |

**この4本については、verbatim/cleanの出力テキストは文字単位で完全に同一だった。** 例えば ja_short:

```
ロスビー数が小さいほど、磁気判定に関して星の活性が低下するわけです。
```

これはFLEURSのテスト音声がニュース記事のような「書き言葉を読み上げた」朗読音声で、フィラー語
(「あの」「えー」等)や言い直しがそもそも含まれていないため。**「verbatim/cleanは必ず異なる出力を返す」という
思い込みは誤りで、フィラー語の無い音声では両モードの出力は一致する**、ということが実際に手を動かして分かった。

この4本の文字起こしは、いずれもモデル公式リポジトリの`tests/samples.json`に収録されている公式のreference出力
(同じ重みから生成された期待値)と**4/4件すべて完全一致**した。本検証環境の実行結果が公式の期待値と一致することを
確認でき、以降の単語タイムスタンプ等の結果も信頼できる実行環境で得られたものと判断できる。

なお、ja_shortの出力は元の参照テキスト(FLEURS正解ラベル)「ロスビー数が小さいほど**磁気反転**に関して星の活性が
低下するわけです」の「磁気反転」(じきはんてん)を「**磁気判定**」(じきはんてい)と誤変換していた。この誤りは
公式のreference出力にも同じ形で記録されており、モデル自身が持つ既知の誤りだと分かる
(発音の近い専門用語を聞き間違えている)。

### フィラー語入り音声での再検証

FLEURS音声にフィラー語が無かったため、モデルカードが例として使っている天気予報の音声サンプル
(`bcn_weather.mp3`、"uh"などのフィラー語入り)で同じ比較をやり直した。

```
verbatim (5.35s): Yesterday it was, uh, 35 degrees in Barcelona, but today the temperature will go
                   go down to minus, uh, 20 degrees.
clean    (2.38s): Yesterday it was 35 degrees in Barcelona, but today the temperature will go down
                   to minus 20 degrees.
```

ここでは明確に差が出た。verbatimは2箇所の"uh"と言い直し("go go")をそのまま残し、cleanはそれらを全て除去した。
この出力もモデルカードに記載されている例と完全一致した。**フィラー語の有無によってverbatim/cleanの振る舞いが
変わること自体は確認できたが、どちらのモードを選んでも違いが出るとは限らない**、という点がFLEURS音声の結果と
対比して分かる。

## 5. 単語レベルタイムスタンプの精度

`return_alignment_logits=True`で単語タイムスタンプを取得し、各音声の最初の単語の開始時刻を、波形のRMSエネルギーから
独自に推定した発話開始時刻(フレーム10ms単位、ノイズフロアの5倍または全体最大値の8%を閾値として最初に超えたフレーム)
と比較した。

| サンプル | モデルの最初の単語の開始時刻 | エネルギーから推定した発話開始時刻 | 差 |
|---|---|---|---|
| ja_short(「ロ」) | 2.40s | 2.43s | 0.03s |
| en_short(「Congress」) | 0.46s | 0.49s | 0.03s |
| ja_long(「社」) | 4.00s | 4.07s | 0.07s |

いずれも差は0.03〜0.07秒で、モデルカードが主張する「10ms解像度」のタイムスタンプと整合する結果だった
(このエネルギー推定自体にも数十ms単位の誤差があるため、これより細かい精度の主張はできない)。

また、ja_short・en_shortの単語タイムスタンプは、`tests/samples.json`収録の公式reference出力(`words`配列)と
**全単語・全時刻が完全一致**した(例: ja_shortの「ロ」は両方とも`(2.4, 2.57)`)。CPU・float32というモデルカードの
想定と異なる実行条件でも、GPU実行の公式reference値と数値まで一致する決定論的な出力が得られることを確認した。

## 6. 短い音声クリップでの言語自動検出(モデルカードの注意書きの検証)

> **訂正(ローカル追試、セクション8)**: 本節のクリップは音声の**先頭(0秒)から**切り出しているが、ja_shortの発話開始は2.43秒のため、2.0秒クリップは発話を含まない無音、3.5秒クリップも発話は約1.07秒分しか含まない。発話開始位置に揃えて切り出し直した結果と、「ロスB」が言語明示でも出る事実はセクション8.4〜8.5を参照。本節の結論(短尺より長尺で自動検出由来の誤記が出た)は成り立たない。

モデルカードは「4秒未満の短いクリップでは言語自動検出(`language=None`)の精度が落ちる」と明記している。
ja_shortの音声(「ロスビー数が小さいほど磁気判定に関して星の活性が低下するわけです」)を2.0秒・3.5秒・10.02秒
(全体)に切り出し、`language=None`(自動検出)と`language="ja"`(明示指定)の両方で文字起こしした。

| 切り出し長さ | auto(`language=None`) | explicit(`language="ja"`) |
|---|---|---|
| 2.0s | `""`(空文字列) | `""`(空文字列) |
| 3.5s | `ロスビー数が小さい。` | `ロスビー数が小さい。` |
| 10.02s(全体) | `ロス**B**数が小さいほど磁気判定に関して星の活性が低下するわけです。` | `ロス**ビー**数が小さいほど、磁気判定に関して星の活性が低下するわけです。` |

実際に試して分かったのは、モデルカードが想定していたのとは少し違う形の弱点だった。

- **2.0秒では、auto/explicitどちらのモードでも空文字列しか返ってこなかった。** 短すぎる音声では言語に関わらず
  何も文字起こしできないという、「精度が落ちる」よりさらに手前の失敗モードがあった。
- **3.5秒では、auto/explicitの出力に差は無かった。** どちらも音声に含まれる範囲を正しく文字起こしした。
- **むしろ10.02秒(全体・4秒以上)の方で、auto/explicitの間に実際の差が出た。** 自動検出モードは
  「ロスビー」(カタカナ)を「ロス**B**」(アルファベットの"B"が混入)と誤記したが、言語を明示したモードは
  正しく「ロスビー」と書いた。

モデルカードの主張自体(「4秒未満は要注意」)を2.0秒・3.5秒の2点だけで反証するものではないが、
**今回試した範囲では「4秒未満だとauto/explicitの差が顕著になる」という単純な図式は再現できず、
むしろ長い方のクリップで自動検出由来の表記ゆれが出た**という、予想と異なる結果が実際に得られた。

## 7. 制約・次に試すとよいこと

- GPUが無いため、モデルカードが報告するB200でのレイテンシ(60秒音声で0.14秒)との比較はできていない。
  今回のCPU実測(10〜26秒の音声に対し約3〜7秒)は参考値として記録した。
- 短い音声での言語自動検出の挙動は、今回試した1サンプル・3つの長さだけでは一般化できない。
  他の言語・他のクリップ長での追試が必要。
- 日本語の単語タイムスタンプは1文字単位(モデルカードの説明どおり、中国語・日本語は文字/トークン単位で
  タイミングが付く)。

## 8. ローカル追試(Ryzen 7 7700 + RTX 5060 Ti 16GB)

### 8.1 環境

- CPU: AMD Ryzen 7 7700(8コア16スレッド)、RAM 30GiB、GPU: NVIDIA GeForce RTX 5060 Ti 16GB(ドライバ 610.88)
- OS: WSL2(Linux 6.6.87.2-microsoft-standard-WSL2)、Python 3.14.7
- READMEの手順どおり `python3 -m venv` + `pip install "transformers[torch,audio] @ git+https://github.com/huggingface/transformers" soundfile` でインストールでき、
  `transformers 5.28.0.dev0`、`torch 2.15.0+cu132`、`torch.cuda.is_available() == True`(2026-12-09時点のmain、HEAD `06fbbf5`付近)。

### 8.2 `run_asr.py` / `run_filler.py` の再現(CPU、float32)

READMEのコマンドをそのまま実行した(ログ: `local/01-run_asr-cpu.log`、`local/02-run_filler-cpu.log`)。
`results_raw.json` を推論時間(`infer_time_s`)を除いて比較すると、このPRにコミットされている `results_raw.json` と**完全一致**した
(文字起こし・単語タイムスタンプ・エネルギー推定・短尺クリップ・Quick Start のすべて)。

```
identical (excluding times): True
```

`run_filler.py` の verbatim/clean 出力もセクション4と同一。CPUの推論時間も同程度だった(ja_short verbatim 2.93秒前後、bcn_weather clean 2.59秒)。

### 8.3 セクション6の2.0秒/3.5秒クリップに含まれる発話量

`local/run_local_extra.py` で、セクション5と同じRMS閾値式(ノイズフロア×5 または 最大値×8%)を使って、セクション6のクリップ(先頭0秒から切り出し)に含まれる発話を計測した(`local/03-extra-cpu.log`)。

```
ja_short speech onset=2.43s threshold=0.03608
clip 0-2.0s: max_rms=0.03417 (thr 0.03608) frames_above_thr=0.00s speech_after_onset=0.00s
clip 0-3.5s: max_rms=0.37733 (thr 0.03608) frames_above_thr=1.03s speech_after_onset=1.07s
```

- 2.0秒クリップはRMSの最大値すら閾値を超えない**無音区間**で、空文字列はモデルの失敗ではなく正しい出力と解釈できる。
- 3.5秒クリップに含まれる発話は約1.07秒(「ロスビー数が小さい」まで)。

### 8.4 発話開始位置に揃えた短尺クリップでの auto / 明示指定 比較

4サンプルそれぞれ、推定した発話開始の0.1秒手前から 1/2/3/4/6 秒を切り出し、`language=None` と明示指定(ja/en)で文字起こしした(計20クリップ)。

| 実行条件 | 出力が完全一致 | 差があったクリップ |
|---|---|---|
| CPU float32 | 17/20 | ja_short 4.0s(明示側が「…わけ。」で終わる)、ja_long 1.0s(明示側だけ末尾に「。」)、en_short 6.0s(明示側だけ末尾に「.」) |
| GPU bfloat16 | 19/20 | ja_long 1.0s(明示側だけ末尾に「。」) |

差はいずれも文末の句読点か最後の1語のみで、自動検出が言語を取り違えた例・別の文字種が混入した例は無かった。
1秒のクリップでも auto/明示とも発話内容(「ロスビー数が小さい。」「Congress began.」等)を文字起こしできた。
今回の4サンプル・5長さの範囲では、「4秒未満で自動検出の精度が落ちる」傾向は観測されなかった
(モデルカードの注意書きを否定するには、他言語・言語の紛らわしい音声での追試が必要)。

### 8.5 「ロスB」は言語を明示しても出る

| 条件 | 入力 | language | 出力の先頭 |
|---|---|---|---|
| CPU float32 | ja_short 全体(10.02s) | None | ロス**B**数が小さいほど磁気判定… |
| CPU float32 | ja_short 全体(10.02s) | ja | ロス**ビー**数が小さいほど、磁気判定… |
| CPU float32 | ja_short 2.33s〜6.0秒 | None | ロス**B**数が小さいほど、磁気判定… |
| CPU float32 | ja_short 2.33s〜6.0秒 | ja | ロス**B**数が小さいほど、磁気判定… |
| GPU bfloat16 | ja_short 全体(10.02s) | ja | ロス**B**数が小さいほど磁気判定… |

言語を明示した場合でも、切り出し方(CPU)や数値精度(GPU bf16)が変わるだけで「ロスB」が出た。
「ロスビー」/「ロスB」は入力や数値のわずかな差で入れ替わる境界的な揺れで、自動検出モード固有の弱点とは言えない。

### 8.6 GPU(bfloat16, `device_map="auto"`)での推論

モデルカードのQuick Startと同じく `device_map="auto"`, `dtype=torch.bfloat16` でロードした(`local/04-extra-cuda.log`)。
ウォームアップ1回の後、各音声を3回推論した平均(verbatim、言語明示)。CPU列は同じスクリプトをCPU・float32で実行した値(`local/03-extra-cpu.log`)。

| サンプル | 長さ | CPU fp32(秒) | GPU bf16(秒) |
|---|---|---|---|
| ja_short | 10.02s | 2.95 | 0.64 |
| ja_long | 24.72s | 6.37 | 1.71 |
| en_short | 10.02s | 3.02 | 0.67 |
| en_long | 25.68s | 5.30 | 1.39 |

- `torch.cuda.max_memory_allocated()` のピークは **4,219 MiB**。
- ロード時間は 6.4秒(重みキャッシュ済み)。
- GPU bf16 の出力は ja_long・en_short・en_long・bcn_weather(verbatim/clean)でCPU fp32と同一。
  **ja_shortのみ**「ロスB数が小さいほど磁気判定に…」(読点なし)となり、公式reference(`tests/samples.json`)とも一致しなくなった。
  セクション4・5の「公式referenceと4/4完全一致」はCPU float32での結果。
- 初回計測で `time.time()` 差分が負値(-1.90秒)になったため、`time.perf_counter()` に変更して取り直した(上表は取り直した値)。

## 9. まとめ(ローカル追試後)

- CPUのみで動作し、文字起こし・単語タイムスタンプが公式referenceと完全一致する点は、別マシン(Ryzen 7 7700)でも再現した。
- セクション6の「2.0秒で空文字列」は、先頭0〜2.0秒が無音だったための正しい出力だった。発話位置に揃えると1秒でも文字起こしできた。
- auto/明示指定の差は20クリップ中 CPU 3件・GPU 1件で、いずれも文末の句読点・最後の1語のみ。
- 「ロスB」は言語明示でも出る境界的な揺れで、自動検出固有ではない。
- GPU(RTX 5060 Ti、bf16)では10秒の音声を約0.65秒、25秒の音声を約1.4〜1.7秒で文字起こしでき、VRAMピークは4,219 MiB。
