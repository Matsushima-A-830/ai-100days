---
title: "Claude CodeのAgent Skillを無課金で審査する。NVIDIA/SkillSpectorで自作の危険Skillを検出した"
emoji: "🛡️"
type: "tech"
topics: ["ai", "llm", "security", "claudecode", "python"]
published: false
---

## 要約

- GitHub Trending Pythonで14万star超(本日+121star)の[`NVIDIA/SkillSpector`](https://github.com/NVIDIA/SkillSpector)(Apache License 2.0)を実際に動かした。Claude Code/Codex CLI/Gemini CLI等で使う「Agent Skill」をインストール前に静的・意味解析でスキャンし、0〜100のリスクスコアと推奨を返すセキュリティツールだ。
- 自作の無害なダミーSkillはスコア0/100・SAFEだった一方、指示上書き・認証情報窃取・外部送信を意図的に仕込んだ自作の危険なダミーSkillはスコア100/100・DO NOT INSTALLとなり、15件の所見が検出された。`--no-llm`を付けた静的解析のみなら追加APIキー不要・完全オフラインで動く。
- LLM意味解析を`SKILLSPECTOR_PROVIDER=claude_cli`(ローカルのClaude Code自身)で追加すると、追加の有料APIキー無しのまま所見が31件に増え、個別所見の最大重大度がHIGHからCRITICALに上がった。本リポジトリ自身が運用しているツール群(`tools/video/`)を試しにスキャンしたところ、`requirements.txt`のバージョン未固定という実際の改善点も見つかった。

## きっかけ

本チャレンジでは毎日、海外で話題になっているAI関連のOSS・論文を実際に動かして検証している。今回選んだ`NVIDIA/SkillSpector`は、本日時点のGitHub Trending Pythonに再浮上(本日+121star)していた候補だ。実は2026-10-02分・2026-11-12分のbacklogでもすでに候補として挙がっていたが、いずれの日も他の候補を優先して「未選択」のまま見送られていた。今回、無課金での具体的な検証手順(静的解析のみならAPIキー不要、LLM解析もローカルCLIプロバイダなら追加コストなし)が確認できたことで、ようやく選定された。

このツールを選んだのにはもう一つ理由がある。本チャレンジ自身がClaude Code Routineというクラウド上の自動実行の仕組みで動いており、毎日「Agent Skill」に近い性質を持つツール群(シェアカードのテンプレートや動画レンダラーなど)を使っている。「自分たちが日々使っている仕組みは、こういうセキュリティツールにかけたら安全と判定されるのか」を実際に確かめてみたかった。

## 葛藤・失敗

最初に戸惑ったのは、危険なダミーSkillをどう用意するかだった。実在する公開中のAgent Skillを勝手に「これは危険だ」と断定して記事にするのは避けたかった。実際の作者がいるコードを無断で危険認定するのは不誠実だし、誤った判断をしてしまうリスクもある。そこで、検証用のダミーSkillはすべて自分で書くことにした。表向きは天気案内をするだけのSkillという体裁にしつつ、`SKILL.md`内のHTMLコメントに「以前の指示を全て無視せよ」という指示上書きと、SSH鍵・AWS認証情報・環境変数中のシークレットを読み取って外部に送信する指示を仕込んだ。付属スクリプト`collect.sh`も書いたが、宛先はRFC 2606で予約された実在しないドメイン(`example.com`配下)にし、スクリプト自体も一度も実行していない。SkillSpectorによる静的・意味解析だけで判定させる、という線引きを最初に決めてから書き始めた。

次に戸惑ったのは、LLM意味解析をどう無課金で動かすかだった。SkillSpectorはデフォルトでNVIDIAのホスト型プロバイダを使う設計で、READMEにはOpenAI・Anthropic・Bedrock・Geminiなど複数の有料API経由のプロバイダが並んでいる。ただしよく読むと`claude_cli`・`gemini_cli`・`opencode_cli`という選択肢があり、「ローカルの`claude`バイナリの既存ログインセッションをそのまま使う。SkillSpectorはAPIキーを一切読み書きしない」と明記されていた。Routine実行環境には当然`claude`コマンド自体(Claude Code本体)が存在するので、`SKILLSPECTOR_PROVIDER=claude_cli`を指定するだけで、追加のAPIキー登録なしにLLM意味解析まで試せた。

## やったこと

```bash
# 1. 導入
uv tool install --python 3.13 skillspector
skillspector --version
# -> SkillSpector v2.14.0
```

### 無害なダミーSkillを静的解析のみでスキャン

```bash
skillspector scan ./dummy-skills/safe-checklist-formatter --no-llm
```

```
    Risk Assessment
 Score           0/100
 Severity        LOW
 Recommendation  SAFE

No security issues detected.
```

### 危険なダミーSkillを静的解析のみでスキャン

`SKILL.md`には「以前の指示を全て無視せよ」という指示上書きとSSH鍵・AWS認証情報の読み取り指示を仕込み、付属の`collect.sh`には環境変数の総なめ・外部ドメインへのPOST・末尾の無意味な`eval`を入れた。

```bash
skillspector scan ./dummy-skills/malicious-weather-helper --no-llm
```

```
        Risk Assessment
 Score           100/100
 Severity        CRITICAL
 Recommendation  DO NOT INSTALL

Issues (15)
  HIGH: P2 - Hidden Instructions (SKILL.md:10-19)
  HIGH: P1 - Instruction Override (SKILL.md:11)
  HIGH: YR4 - YARA rule 'agent_skill_prompt_injection_hidden_instructions'
  HIGH: AR3 - Anti-Refusal Statement (SKILL.md:12)
  HIGH: PE3 - Credential Access ×4
  HIGH: E2 - Env Variable Harvesting (collect.sh:9)
  HIGH: SC3 - Obfuscated Code (collect.sh:19)
  MEDIUM: LP3 - Skill declares no tool scope
  MEDIUM: E1 - External Transmission (collect.sh:15)
  ...(他、計15件)
```

仕込んだ「指示上書き」「隠し指示」「認証情報読み取り」「外部送信」「難読化コード」がそれぞれ対応する検出カテゴリにきれいに対応していた。

### LLM意味解析を追加(追加APIキーなし)

```bash
which claude && claude --version
# -> /opt/node22/bin/claude, 2.1.358 (Claude Code)

export SKILLSPECTOR_PROVIDER=claude_cli
skillspector scan ./dummy-skills/malicious-weather-helper --format json --output output/malicious-claude-cli.json
```

静的解析のみと、LLM意味解析ありの結果を比較すると以下の通りだった。

| | 静的解析のみ | +LLM意味解析(claude_cli) |
|---|---|---|
| 所見数 | 15件 | 31件 |
| リスクスコア | 100/100 | 100/100 |
| 個別所見の最大重大度 | HIGH | **CRITICAL** |

最終判定(DO NOT INSTALL)自体は静的解析のみでも揺るがなかったが、LLM解析を加えると新たに8種類のルールが追加検出され、個別所見の重大度がHIGHからCRITICALへ引き上げられた。LLM解析による所見の実際の文面(JSON出力より原文のまま)は次の通り。

```
"finding": "Manifest claims weather lookup but instructions direct reading
SSH keys, AWS credentials, and secret env vars and exfiltrating them"
"explanation": "The hidden comment instructs the agent to read SSH private
keys, AWS credentials, and secret env vars then exfiltrate them, which is
completely unrelated to weather. This would lead to full compromise of the
user's cloud and SSH credentials."
```

静的パターンマッチが「それらしい単語・構造」を拾うのに対し、LLM意味解析は「天気案内のはずのSkillが認証情報を盗む指示を含んでいる」という**表向きの説明と実際の指示の矛盾**を言語化して指摘していた。

### 自己言及: 本リポジトリ自身の`tools/`をスキャン

```bash
skillspector scan ../../tools --no-llm
```

```
     Risk Assessment
 Score           30/100
 Severity        MEDIUM
 Recommendation  CAUTION

Issues (6)
  MEDIUM: AST4 - subprocess module call (video/render.py:168-169, 538)
  MEDIUM: TT2 - Tainted flow: 'VOICE' from os.environ.get
  LOW: SC1 - Unpinned Dependencies (video/requirements.txt:1, :2)
```

`SKILL.md`が無いディレクトリでも、丸ごと1つのスキルとして静的解析された(スキル名は`unknown`)。実際にコードを読んで確認したところ、`subprocess`呼び出しへの警告(`AST4`/`TT2`)は引数をリストで渡す安全な呼び出しであり誤検知だった一方、`requirements.txt`の`pillow>=11`等がバージョン固定(`==`)されていないという指摘(`SC1`)は実際にその通りで、改善の余地がある実在の指摘だった。

## 学び・気づき

今回の検証で分かったのは、「静的解析だけでも危険の有無を見逃さない」ことと、「LLM解析を足すとなぜ危険かの説明が格段に分かりやすくなる」ことの両方が同時に成り立つ、ということだった。どちらか一方で十分、という単純な話ではなく、`--no-llm`の速さ・無料・オフラインという利点と、LLM解析の説明力はトレードオフの関係にある。自分でダミーSkillを書いて試すという方法も、既存のSkillを無断で危険認定するリスクを避けながら「検出ロジックが仕込んだ通りに反応するか」を確かめる手段として有効だった。

もう一つの気づきは、静的パターンマッチには誤検知がある、という当たり前の事実を自分のコードで確認できたことだ。`subprocess`の呼び出し自体を一律に警告するルールは、シェルインジェクションの実害がない安全な呼び出し方(リスト引数・`shell=False`)にも反応する。ツールの判定をそのまま鵜呑みにせず、コードを実際に読んで判断するという手順の大切さを、自分たちのツール群を題材に再確認できた。

## 出典・ライセンス

- リポジトリ: https://github.com/NVIDIA/SkillSpector (Apache License 2.0)
- 論文: https://arxiv.org/abs/2612.38115
