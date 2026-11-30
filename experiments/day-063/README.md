# Day 063 — Vernier: リーダーボードの順位はどこまで信頼できるか

## 検証対象

- 論文(NeurIPS 2026): "What a Forecasting Leaderboard Can Establish: Resolution Reporting for Zero-Shot Time-Series Models"
  https://neurips.cc/virtual/2026/175015
- ツール: Vernier (vernier-leaderboard, PyPI) https://github.com/therealram18/vernier
  ライセンス: Apache-2.0(`pip`パッケージに同梱の `LICENSE` ファイルで確認)

## 再現手順

```bash
cd experiments/day-063
python3 -m venv .venv
.venv/bin/pip install vernier-leaderboard   # 1.0.3 が入る。APIキー・GPU不要

# 論文に同梱されたGIFT-Evalのスナップショット(2026-09-07時点)で、追加のネットワーク
# アクセス無しにレポートを生成する
.venv/bin/vernier report --board gift-eval --pinned

# 他の4つのボードでも同じ検証
.venv/bin/vernier report --board fev-bench --pinned
.venv/bin/vernier report --board chronos-bench-ii --pinned
.venv/bin/vernier report --board time --pinned
.venv/bin/vernier report --board boom --pinned

# ボードの更新履歴を遡り、「自分の結果が変わっていないのに他エントリの出入りで
# 順位が入れ替わった」件数を数える(この日はHugging Face / GitHubへの通信が
# 通ったため、ネットワーク込みで実行できた)
.venv/bin/vernier replay --board gift-eval
```

`.venv/` はコミットしていない。上記コマンドを実行すれば誰でも同じ結果を再現できる。

## 出力ファイル

- `gift-eval-report.txt`: `vernier report --board gift-eval --pinned` の実行結果(論文の主張の再現対象)
- `other-boards-report.txt`: fev-bench / chronos-bench-ii / time / boom の4ボードでの同コマンドの実行結果
- `gift-eval-replay.txt`: `vernier replay --board gift-eval` の実行結果
- `results.md`: 上記の実行結果から読み取った内容のまとめ

## 検証メモ

- GIFT-Eval・fev-bench・chronos-bench-ii・TIMEの4ボード(いずれも27〜100件の
  per-unitスコアしか持たない)では、上位10件の隣接ペアはHolm補正後に
  1組も統計的に有意な差が無かった。
- 一方BOOM(6750件のper-unitスコア、2554ソース)では上位10件の隣接ペア
  9組すべてがHolm補正後も有意だった。per-unitスコアの件数が桁違いに多い
  ボードは、実際に細かい順位を区別できる解像度を持つ。
- この対比(「リーダーボードは信頼できない」ではなく「スコアの元データの量に
  依存する」)が本検証の見せ場。

## ローカル再現(人間のPC、2026-11-30)

上記のコマンドをすべて実行し、`gift-eval-report.txt`・`gift-eval-replay.txt`と完全に一致する出力を得た。
`other-boards-report.txt`は各ボード末尾の行が欠けていたため、ローカルの完全な出力で差し替えた。
追加で、BOOMのソースの数え方を変えたレポートを `local/boom-sources-report.txt` に保存した。

```bash
.venv/bin/vernier report --board boom --pinned --sources domain-type
.venv/bin/vernier report --board boom --pinned --sources domain
```

詳細と、PRの記述の訂正(「平均0.91」は中央値、BOOMの9/9は独立ソースの前提つき)は `results.md` の「ローカル検証」節を参照。
