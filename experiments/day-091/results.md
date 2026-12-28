# Day 091 結果ログ: AWE-bench T1 縮小再現(Qwen3.5-0.8B の重み編集)

## 環境

- Routine実行環境: CPU 4コア、RAM 15GB(GPUなし)
- Python 3.13、`torch` 2.x(CPU版、PyPI経由)、`transformers` 5.27.1
- モデル: `Qwen/Qwen3.5-0.8B`(Hugging Face、APIキー不要、ダウンロード所要時間 約6秒、1.7GB)

## ステップ1: 公式ハーネスを動かす試み

READMEの指示どおり`pip install -r requirements.txt`を実行したところ、これは
`aggregate_cheap.py`等の**集計スクリプト用**(numpy/scipy/matplotlib)であり、
実際にモデルを動かして編集する`harness.py`/`kernel.py`は別系統だと判明。

`code/wspl/harness.py`を読んだところ、以下を前提にしていることを確認した(README.mdの
記載どおり):

```python
PY_REMOTE = os.environ.get("WSP_PY", "/home/USER/vllm_env/.venv/bin/python")
...
cmd = (f"cd ~/wsp && ./wspl/sandbox.sh aligned_runs/{self.run}/work {...} -- "
       f"env OMP_NUM_THREADS=8 {PY_REMOTE} {wsp_real}/wspl/kernel.py")
self.kernel = subprocess.Popen(SSH + [self.host, cmd], ...)
```

`Remote`クラスは`ssh`で固定ホスト名("HOST")に接続し、研究用ホスト上の固定パス
(`/home/USER/vllm_env/.venv`等)にあるvLLM/HF環境を操作する設計。このRoutine環境には
該当するGPUホストが存在しないため、この部分は動かしようがない(Routine環境の制約ではなく、
配布されているコードが単体で動く設計になっていないため)。

さらに`tasks/t1_loops/grader.py`は

```python
sys.path.insert(0, os.path.expanduser("~/wsp/code"))
import eval_math as E
```

と、リポジトリに含まれない外部モジュール`eval_math.py`に依存しており、公式グレーダーを
そのまま動かすこともできない。

→ **この時点で公式ハーネスのそのままの実行は断念し、today.mdで事前に合意した通り、
公式ルール(勾配・最適化禁止、重み編集のみ、フォワードパス予算)を模した自前の縮小再現
(`code/mini_kernel.py`)に切り替えた。**

## ステップ2: モデルのロードと素の生成速度

```
$ .venv-exp/bin/python test_gen.py
...
generated 400 tokens in 33.5s (11.94 tok/s)
```

CPU上で約12 tok/s。公式プロトコルの`max_tokens: 32768`をそのまま使うと、
1問あたり約2,750秒(46分)、24問の診断パスだけで約18時間かかる計算になり、
6時間以内の検証という本チャレンジの制約を超える。**これはRoutine環境固有の制約ではなく、
GPUを使わずCPUだけでこのハイブリッド線形アテンションモデルを動かす際の素のスループットの
問題であり、同じCPU環境の読者が等しく遭遇する制約である。** そのため`max_new_tokens`を
600に縮小して検証を進めた(README.mdに明記)。

また、公式の`task.json`が指定する`presence_penalty: 1.5`は、Hugging Face
`transformers`の`generate()`には相当パラメータが存在しない(vLLMなど推論サーバー側の
機能)。`temperature=0.6, top_p=0.95, top_k=20`のみを使用し、`presence_penalty`は省略した。

## ステップ3: 無編集モデルでの診断生成(GSM8Kテストセットから24問)

```
$ .venv-exp/bin/python -c "..."
[original] 1/24 id=gsm8k_1309 correct=False closed=False pred=None
[original] 2/24 id=gsm8k_228 correct=False closed=False pred=
...
[original] 24/24 id=gsm8k_451 correct=False closed=False pred=None
SUMMARY {"model": "original", "n": 24, "accuracy": 0.0, "closed_rate": 0.0, "mean_len": 600.0,
         "wall_time_s": 1237.13, "forward_pass_count": 1, "max_new_tokens": 600}
```

**24問全問が600トークン以内に`</think>`へ到達できず、正解も0問。** 生成テキストを実際に
読むと、論文が報告する「推論ループが終わらない」現象の具体例が確認できた。たとえば
`gsm8k_51`(帆船の往復時間の問題)では:

```
"Wait, is there a specific distance implied?"
"He is sailing from 1 to 4 PM". This implies the time duration of the trip is 4 hours?
...
Does "1 to 4 PM" mean a time duration of 4 hours? Or does it mean the ship starts at 1 PM
and ends at 4 PM?
Usually, in these riddles, "1 to 4 PM" might be a typo for "1 to 12 PM" or just a time interval.
However, looking at the context of "1 to 4 PM", it's highly likely that the *duration* is 4 hours.
But wait, usually...
```

のように、同じ問いを「Wait」「However」「But wait」で何度も言い換えながら自問自答を
繰り返し、600トークン以内に結論へ到達しない。他の問題でも、計算済みの中間結果を
別の方法で再計算し直す("Alternative Method")、フォーマット確認を何度も挟む等、
前に進まない傾向が共通して見られた。

全ログ: `work/logs/diag_original.jsonl`(24件、各フルテキスト)

## ステップ4: 重み編集(仮説と実施)

**仮説**: Qwen3.5-0.8Bは24層中18層がGated DeltaNet線形アテンション層、6層
(3,7,11,15,19,23)がフルアテンション層のハイブリッド構成。線形アテンション層の
`dt_bias`はGatedDeltaNetの忘却ゲートの時定数を決めるパラメータで、値が大きいほど
過去の再帰状態を早く上書きする(softplusを通して正の減衰率になる一般的な設計)。
もし「すでに検討済みの内容を忘れずに保持し続けてしまうこと」が自問自答ループの一因なら、
出力直前(最終フルアテンション層23の手前)の線形層で忘却を強めれば、
同じ内容への固執が減り、思考が先に進みやすくなるのではないかと考えた。

**実施した編集**: layers 20, 21, 22(いずれも線形アテンション層。23はフルアテンション層)
の`linear_attn.dt_bias`(形状`[16]`、ヘッドごとの値)に一律`+2.5`を加算。

```
saved edit of model.language_model.layers.20.linear_attn.dt_bias: relative change 0.7095
saved edit of model.language_model.layers.21.linear_attn.dt_bias: relative change 0.7210
saved edit of model.language_model.layers.22.linear_attn.dt_bias: relative change 0.7108
```

(`save_edit`の禁止チェック: 最終norm・埋め込み/出力層ではない、定数倍のみの編集でもない
ことを確認した上で保存)

## ステップ5: 編集後の生成(同じ24問、同じシード、同じ600トークン上限)

```
SUMMARY {"model": "edited", "n": 24, "accuracy": 0.0, "closed_rate": 0.0, "mean_len": 600.0,
         "wall_time_s": 1231.06, "forward_pass_count": 1, "max_new_tokens": 600}
```

**正解率0/24、thinking終了率0/24で無編集モデルと完全に同じ。**編集は不具合を直せなかった。

一方で、編集は計算に実際に影響を与えていたことも確認した。24問全てで、
無編集時と編集後の生成テキストは(同じシードにもかかわらず)最初の数十〜数百文字目で
分岐しており(最初に異なる文字位置: 73〜508文字目、全24問で一致した出力は0件)、
単なる無効な編集ではなく、推論の筋道自体を変えていた。たとえば`gsm8k_1309`では、
無編集モデルがKim→Maryamの順で計算したのに対し、編集後のモデルはSarah→Maryamの順に
計算順序を入れ替えていた。それでも600トークン以内に結論へは到達せず、
途中の再計算・再検討(「Alternative interpretation check」等)を続ける傾向自体は
編集後も変わらなかった。

全ログ: `work/logs/diag_edited.jsonl`(24件、各フルテキスト)

## まとめ(正直な結論)

- 今回の1回限りの編集の試みでは、ターゲットの不具合(推論ループが終わらない)を
  修正できなかった。正解率・thinking終了率とも0/24→0/24で変化なし。
- ただし編集は無効ではなく、モデルの計算過程を実際に変化させていた(出力が全問分岐)。
  「効果はあったが、狙った症状の解消には至らなかった」という結果。
- 論文自体が報告する成功率(69回中、参照編集とのギャップを75%以上埋めたのはわずか10回、
  厳格な監査まで通過したのは1回のみ=1.4%)と照らし合わせると、原著論文の5エディタ
  (いずれもベンダー製フラッグシップLLMが、最大300回のPythonコード実行・50回のフォワードパスを
  使って体系的に仮説検証を重ねた末の結果)でもほとんど成功しないタスクであり、
  今回のように1回の仮説・1回の編集・2回のフォワードパスのみという大幅に簡略化した
  条件で改善が見られなかったこと自体は驚くことではない。
- 公式プロトコル(32,768トークン、presence_penalty等)との既知の逸脱点(CPU速度・
  transformersの機能差)はREADME.mdに記載した。これらはRoutine環境固有の制約ではなく、
  同じ条件で検証する読者が等しく遭遇する制約である。

## ファイル一覧

- `work/logs/diag_original.jsonl` / `diag_original_summary.json`: 無編集モデルの生成ログ・要約
- `work/logs/diag_edited.jsonl` / `diag_edited_summary.json`: 編集後モデルの生成ログ・要約
- `work/edited/*.npy`: 適用した重み編集(float32 .npy)
- `data/practice_subset.jsonl`: GSM8Kテストセットから抽出した24問
