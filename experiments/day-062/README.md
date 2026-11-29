# Day 062: Solve Vision with Code (VBVR-Pro-Bench) の縮小再現

論文 https://arxiv.org/abs/2611.34813 が報告する
「動画生成モデル(ピクセルを生成) < コーディングエージェント(プログラムを書いて答えを計算)」
という視覚推論の性能差を、自作の小規模タスク(回転・反転・平行移動の座標変換、10問)で
手元で再現できるか検証した。

## 再現手順

```bash
cd experiments/day-062
python3 generate_tasks.py   # tasks.md(問題文)と answer_key.json(正解、非公開扱い)を生成
cat tasks.md                 # 問題を確認
python3 solve_program.py     # 条件B(プログラム合成)の回答を実行して生成
python3 grade.py             # 条件A・Bの回答を answer_key.json と採点
```

- `direct_answers.md` は条件A(直接回答・コード不使用)の回答と手計算過程。
  コードを書く前に、問題文(`tasks.md`)だけを見て作成した。
- `solve_program.py` は条件B(プログラム合成)。
- `grade.py` の実行結果は `results.md` と `grade_output.txt` に記録。

## 結果概要

条件A・条件Bともに10問全問正解(10/10)。論文が報告するような性能差はこの縮小版では
再現しなかった。詳しい分析と、なぜ再現しなかったと考えられるか(画像/ピクセル入出力か、
座標/シンボル入出力かという軸の違い)は `results.md` に記載。

## ローカル再現(人間のPC)

```bash
cd experiments/day-062
python3 local/check_answer_key.py                       # 正解を別の方法(複素数の回転)で検算
local/run_direct.sh local/runs claude-haiku-5-5 5         # 条件Aを、ツール無効の新しい claude -p で再実行
local/run_direct.sh local/runs claude-sonnet-5-5 5
local/run_direct.sh local/runs claude-opus-5-5 5
python3 local/grade_direct.py local/runs                # 採点
```

結果は `results.md` の「ローカル検証」節に記録(Haiku/Sonnet/Opus 各5回で149/150)。

## 出典

- 論文: https://arxiv.org/abs/2611.34813 (Hugging Face Daily Papers 2026-11-27掲載)
