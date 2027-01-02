# 今日のネタ

人間が通勤中などにここを書き換えてコミットする。実装Routineはこのファイルを読んで作業する。

- Day: 096
- 選んだ候補(backlog.mdのタイトルかURL): NVIDIA/SkillEvaluator — Agent Skillを3階層で評価するNVIDIA公式OSS — https://github.com/NVIDIA/SkillEvaluator
- 補足メモ(あれば):
  - 出典: https://github.com/NVIDIA/SkillEvaluator (Apache-2.0)
  - 概要: Agent Skill(SKILL.md+スクリプト)を Tier1(静的な安全性・品質・ハーネス互換)→ Tier2(重複検出)→ Tier3(エージェント実走による効果測定)の3階層で評価するフレームワーク。day-094で単体検証した NVIDIA/SkillSpector を Tier1 のセキュリティスキャナとして内包している。
  - 検証スコープ: 有料APIキー無しで動く範囲(`quality-check`・`harness-check`・`tier1 --no-llm`)に絞り、day-094で作った自作の安全ダミーSkillと危険ダミーSkill(プロンプトインジェクション+秘密情報窃取スクリプト入り)の2つを比較検査する。
  - 記事化の切り口: 「品質スコアが高い＝安全、ではない」。品質採点では危険Skillが安全Skillを上回り、危険を拾ったのはTier1のセキュリティ検査(内包SkillSpector)だけ、という品質と安全性の切り分けを主役にする。day-094(スキャナ単体)→ day-096(それを内包する品質ゲート)の二段構えを実機で確かめる。

状態: 設定済み
