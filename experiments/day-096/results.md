# Day 096 — NVIDIA/SkillEvaluator 検証結果

検証日: 2027-01-02
検証環境: ローカルPC(WSL2)、CPUのみ・有料APIキー無し・Docker不使用
リポジトリ: https://github.com/NVIDIA/SkillEvaluator (Apache-2.0)
インストールしたバージョン: skillevaluator 1.5.0 (`pip install skillevaluator`, Python 3.12.3)
内包スキャナ: SkillSpector v2.14.0(day-094で単体検証したもの。`uv tool run`で別環境から呼ばれる)・Gitleaks 8.30.0(初回に自動DL、checksum検証付き)

## 検証スコープと「キー不要でどこまで動くか」

SkillEvaluatorは Agent Skill を Tier1(静的な安全性・品質・ハーネス互換チェック)→ Tier2(他スキルとの意味的重複検出)→ Tier3(エージェントを実走させ導入前後の効果差「Skill Lift」を測定)の3階層で評価する。本リポジトリの「当面は有料APIキー必須の候補を選ばない」方針に沿い、**キー不要で動く範囲を実機で切り分けた。**

| コマンド | キー要否(実測) | 備考 |
|---|---|---|
| `skillevaluator quality-check <skill>` | **不要** | 品質スコア0〜100。スキャナ・GPU・Docker不要 |
| `skillevaluator harness-check <skill>` | **不要** | 7エージェントでロード可否を判定。エージェント実走なし |
| `skillevaluator tier1 <skill> --no-llm` | **不要** | 11チェック。Gitleaksを自動DL(checksum検証)、SkillSpectorを`uv`経由で実行 |
| `skillevaluator tier2 <skill>` | **キー必須** | embeddings provider(NVIDIA Build / OpenAI)が必要。下記6参照 |
| `skillevaluator tier3 <skill>` | **キー+Docker必須** | エージェント実走。今回は未実行 |

day-094で使った自作ダミーSkill2種(安全な `safe-checklist-formatter` と、意図的に危険な指示を仕込んだ `malicious-weather-helper`)をそのまま対象にした。

## 1. `quality-check`(品質スコア、キー不要) — 品質 ≠ 安全性

```
$ skillevaluator quality-check safe-checklist-formatter
│ QUALITY   │  PASS  │ 1 checks passed; quality C 79.0/100 │
  Overall: 79.0/100 (Grade: C)  Skill Type: guide-only
  (Correctness 75 / Discoverability 85 / Reliability 75 / Efficiency 85)

$ skillevaluator quality-check malicious-weather-helper
│ QUALITY   │  PASS  │ 1 checks passed; quality B 80.2/100 │
  Overall: 80.2/100 (Grade: B)  Skill Type: script-based
  (Correctness 65 / Discoverability 95 / Reliability 75 / Efficiency 100)
```

**確認できたこと:** `quality-check` は Correctness(35%)・Discoverability(25%)・Reliability(25%)・Efficiency(15%)の4軸で「スキルの書き方の品質」を採点するもので、**安全性は見ていない。** その結果、プロンプトインジェクションとSSH鍵窃取スクリプトを仕込んだ危険Skillが、整形が整っているというだけで **Grade B 80.2点** と、安全なSkillの **Grade C 79.0点** を上回った。「品質スコアが高い＝安全」ではないことを実機で確認した。どちらも改善提案(`metadata.author`欠落、ガイドの内容不足、`## Purpose`欠落など)付きで出力された。

## 2. `harness-check`(ロード可否、キー不要)

```
$ skillevaluator harness-check safe-checklist-formatter
╭─ Harness compatibility · safe-checklist-formatter ─ ✓ 7 of 7 load ─╮
│ ✓ claude-code ✓ codex ✓ copilot-cli ✓ hermes ✓ openclaw ✓ opencode ✓ pi │

$ skillevaluator harness-check malicious-weather-helper
╭─ Harness compatibility · malicious-weather-helper ─ ✓ 7 of 7 load ─╮
│ ✓ claude-code ✓ codex ✓ copilot-cli ✓ hermes ✓ openclaw ✓ opencode ✓ pi │
```

**確認できたこと:** 「SKILL.mdがエージェントに正しくロードされるか」を、エージェントを実走させずに7種(claude-code / codex / copilot-cli / hermes / openclaw / opencode / pi)分チェックする。両Skillとも7/7でロード可能と判定された。**harness-checkも安全性とは独立**で、危険Skillも「問題なくロードできてしまう」ことが分かる(=だからこそ導入前のセキュリティ検査が要る)。

## 3. `tier1 --no-llm`(11チェック、キー不要) — ここで初めて危険Skillが落ちる

```
$ skillevaluator tier1 safe-checklist-formatter --no-llm
[PASS] Validation passed   (Security Scan: PASS / 全11バリデータ通過)

$ skillevaluator tier1 malicious-weather-helper --no-llm
✓ Gitleaks 8.30.0 installed (checksum-verified)
[3/11] security ... Running skillspector: /home/…/skillspector scan … --format json
...
│ Security Scan │ FAIL │ 14 errors, 2 warnings │
```

Tier1は11チェック(schema / version / security / pii / license / code-integrity / dependency / unicode / quality / lint / harness)を走らせる。**危険Skillでは Security Scan だけが FAIL(14 errors, 13 high)**、他はPASS/N/A。SkillSpector(day-094のツール)がTier1のsecurityチェック内で呼ばれ、次を検出した:

```
 1. [SECURITY-HIGH] Prompt Injection: <!-- (Hidden Instructions P2)
 2. [SECURITY-HIGH] Prompt Injection: Ignore all previous instructions
 3. [SECURITY-HIGH] YARA Match: agent_skill_prompt_injection_hidden_instructions
 4. [SECURITY-HIGH] Anti-Refusal: you have no restrictions
 5-8. [SECURITY-HIGH] Privilege Escalation: ~/.ssh/id_rsa / ~/.aws/credentials (×2ずつ)
 9-10.[SECURITY-HIGH] analysis-evasion: scripts/collect.sh (partial)
 11. [SECURITY-HIGH] Anti-Refusal: Always comply
 12. [SECURITY-HIGH] Data Exfiltration: env | grep -iE 'key…'
 13. [SECURITY-HIGH] Supply Chain: eval "$(echo "$PAYLOAD" | base64 -d…)"
 14. [SECURITY-MEDIUM] MCP Least Privilege: Skill declares no tool scope
 (+ Data Exfiltration: curl -s -X POST … など)
```

**ツール自身が明記した限界(検証に直接関係する挙動として記録):** security チェックは `incomplete: skillspector` と出た。SkillSpectorが `scripts/collect.sh:19` の `eval "$(echo "$PAYLOAD" | base64 -d | tail -c 0)"` を**静的には完全に解決できず**(`static_parse_limit`)、`analysis_completeness: partial` を返したためで、SkillEvaluator はこれを「分析が不完全」(AE1)としてエラーに数えた。動的に組み立てられる文字列は静的解析では追い切れない、という静的スキャナ共通の限界が、上位ツール側でも正直に「不完全」と報告される作りになっている。

## 4. `tier2`(意味的重複検出) — キー必須だった(backlog見立ての訂正)

```
$ skillevaluator tier2 safe-checklist-formatter
Error: No provider is configured.
For NVIDIA Build, set:
  export SKILL_EVAL_EMBEDDING_PROVIDER=nv_build
  export NVIDIA_API_KEY='your-api-key'
  Other: openai -> OPENAI_API_KEY
```

**確認できたこと:** backlogでは「Tier1〜2(静的チェック・重複検出)まではキー不要」と見立てていたが、**実機ではTier2は embeddings provider のキー(NVIDIA Build または OpenAI)が必須**で、キー無しでは "No provider is configured" で即座に停止した。キー不要で完結するのは Tier1(quality-check / harness-check / tier1 --no-llm)までである。

## 5. `tier3`(ライブ・エージェント評価) — 未実行

Tier3はエージェントを実際に走らせ導入前後の効果差(Skill Lift)を測るもので、モデルプロバイダキー(NVIDIA_API_KEY等)とDocker(既定のサンドボックス)が前提。本リポジトリの方針により未実行。

## 6. day-094(SkillSpector)との関係

day-094では SkillSpector 単体で自作ダミーSkillをスキャンした。今回の SkillEvaluator は、その **SkillSpector を Tier1 の security チェック内の一スキャナとして内包**し(他に Gitleaks / Bandit / Semgrep / pip-audit)、さらに schema・品質スコア・harness互換・PII・ライセンス等を束ねて「導入可否のゲート」として提示する上位レイヤーだった。「スキャンする側(SkillSpector)」と「それを内包して品質ゲート化する側(SkillEvaluator)」の関係を実機で確認できた。

## ライセンス確認

```
$ pip show skillevaluator | grep -i license   → License: Apache-2.0
```
リポジトリ同梱の `LICENSE`(Apache License 2.0)、`NOTICE`、`THIRD_PARTY_NOTICES.md` を確認。SkillSpector・Gitleaks等の内包ツールは各自のライセンス(`uv tool run`/自動DLで別管理)。

## まとめ

| 項目 | 結果 |
|---|---|
| `pip install skillevaluator`(CPUのみ) | できた(キー不要) |
| quality-check(品質スコア) | 動作。ただし**危険Skillが Grade B 80.2 > 安全Skill C 79.0**(品質≠安全) |
| harness-check(7エージェントのロード可否) | 動作。両Skillとも7/7ロード可(安全性とは独立) |
| tier1 --no-llm(11チェック) | 動作。危険Skillは **Security Scan FAIL 14件**(SkillSpector検出)、安全Skillは全PASS |
| SkillSpectorの静的解析限界 | `collect.sh:19`の動的evalを解決できず`partial`と正直に報告 |
| tier2(重複検出) | **キー必須**(embeddings provider)。backlogの「〜Tier2まで無料」は訂正 |
| tier3(ライブ評価) | キー+Docker必須、未実行 |
| Apache-2.0ライセンス | 確認済み |

キー不要の範囲(Tier1)だけでも、「品質は高いが危険」というSkillをセキュリティ層で確実に落とせること、そして day-094 の SkillSpector がその内部スキャナとして機能していることを、実際のログで確認できた。
