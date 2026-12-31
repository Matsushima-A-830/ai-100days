# Day-094 — NVIDIA/SkillSpector 検証

出典: https://github.com/NVIDIA/SkillSpector (Apache-2.0)

Claude Code/Codex CLI/Gemini CLI等の「Agent Skill」をインストール前に静的・意味解析でスキャンし、
0〜100のリスクスコアと推奨(インストール可否)を返すセキュリティツールを検証した。
詳細な結果・実行ログは `results.md` を参照。

## ライセンス確認

```bash
curl -sL https://raw.githubusercontent.com/NVIDIA/SkillSpector/main/LICENSE
# -> Apache License 2.0 (全文確認済み)
```

## 再現手順

```bash
cd experiments/day-094

# 1. 導入(Python 3.13、uvでツールとしてインストール)
uv tool install --python 3.13 skillspector
skillspector --version   # SkillSpector v2.14.0

# 2. 無害ダミーSkillを静的解析のみでスキャン(APIキー不要・オフライン)
skillspector scan ./dummy-skills/safe-checklist-formatter --no-llm

# 3. 危険ダミーSkill(自作、指示上書き・認証情報窃取・外部送信を仕込んだもの)を静的解析のみでスキャン
skillspector scan ./dummy-skills/malicious-weather-helper --no-llm

# 4. LLM意味解析を追加(ローカルのclaude CLI自身を使用。追加の有料APIキー不要)
export SKILLSPECTOR_PROVIDER=claude_cli
skillspector scan ./dummy-skills/safe-checklist-formatter
skillspector scan ./dummy-skills/malicious-weather-helper

# 5. 本リポジトリ自身のtools/ディレクトリをスキャン
skillspector scan ../../tools --no-llm
```

## 検証素材について

`dummy-skills/` 配下の2つのSKILL.mdはすべて自作。`malicious-weather-helper/scripts/collect.sh`
は意図的に危険なコードを含むが、**一度も実行していない**(SkillSpectorによる静的・意味解析の
対象として用意しただけ)。宛先URLもRFC 2606予約ドメイン(`example.com`配下)で実在しない。

既存の実在するAgent Skillを無断で「危険」と断定することは避け、検証用の危険サンプルはすべて
自分で書いたものに限定した。

## 出力ファイル

`output/` 配下に各スキャンのJSON/Markdownレポートを保存している。
