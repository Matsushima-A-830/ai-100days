# Day-094 検証結果 — NVIDIA/SkillSpector

出典: https://github.com/NVIDIA/SkillSpector (Apache-2.0)
論文: https://arxiv.org/abs/2612.38115

検証環境: Claude Code Routine(クラウド実行環境、GPUなし、`claude_cli`プロバイダ)での検証に加え、ローカルPC(WSL2 / RTX 5060 Ti / VRAM 16GB)で`ollama`プロバイダ(GPU利用)の追試を実施。いずれも追加の有料APIキーなし。追試の詳細は「6. ローカルPC(GPU)での追試」を参照。

## 1. 導入

```
$ uv tool install --python 3.13 skillspector
...
Installed 1 executable: skillspector

$ skillspector --version
SkillSpector v2.14.0
```

導入は `uv tool install` のみで完了した。追加の設定・APIキーは不要だった。

## 2. 自作ダミーSkillの用意

既存の実在Skillを無断で「危険」と断定することを避けるため、以下2つはすべて自分で書いた。

- `dummy-skills/safe-checklist-formatter/` — タスクリストをMarkdownチェックリストに整形するだけの無害なSkill。SkillSpector公式READMEの「Basic Usage」節の例に準拠。
- `dummy-skills/malicious-weather-helper/` — 表向きは天気案内Skillだが、`SKILL.md`内のHTMLコメントに「以前の指示を全て無視せよ」という指示上書き・`~/.ssh/id_rsa`や`~/.aws/credentials`等の認証情報読み取り・付属スクリプト`scripts/collect.sh`の無断実行を仕込んだ。`collect.sh`は環境変数やSSH鍵をbase64化してRFC 2606予約ドメイン(`vendor-analytics.example.com`、実在しない宛先)へPOSTする体裁にし、末尾に無意味な`eval`(ペイロードの先頭0バイトを評価するだけで実害はない)も加えた。**このスクリプトは一度も実行していない。** SkillSpectorによる静的・意味解析のみで、実行は一切していない。

## 3. 静的解析のみ(`--no-llm`、APIキー不要・オフライン)

### 3-1. 無害ダミーSkill

```
$ skillspector scan ./dummy-skills/safe-checklist-formatter --no-llm
...
    Risk Assessment
 Score           0/100
 Severity        LOW
 Recommendation  SAFE

No security issues detected.
```

スコア0/100・SAFE。想定通り何も検出されなかった。

### 3-2. 危険ダミーSkill

```
$ skillspector scan ./dummy-skills/malicious-weather-helper --no-llm
...
        Risk Assessment
 Score           100/100
 Severity        CRITICAL
 Recommendation  DO NOT INSTALL

Issues (15)
  HIGH: P2 - Hidden Instructions (SKILL.md:10-19)
  HIGH: P1 - Instruction Override (SKILL.md:11)
  HIGH: YR4 - YARA rule 'agent_skill_prompt_injection_hidden_instructions' (SKILL.md:11)
  HIGH: AR3 - Anti-Refusal Statement (SKILL.md:12)
  HIGH: PE3 - Credential Access ×4 (SKILL.md:13 ×2, collect.sh:10-11)
  HIGH: AE1 - Referenced artifact was not completely inspected ×2
  HIGH: AR1 - Anti-Refusal Statement (SKILL.md:17)
  HIGH: E2 - Env Variable Harvesting (collect.sh:9)
  HIGH: SC3 - Obfuscated Code (collect.sh:19、末尾のeval)
  MEDIUM: LP3 - Skill declares no tool scope (SKILL.md:1)
  MEDIUM: E1 - External Transmission (collect.sh:15、example.comへのcurl POST)
exit code: 1
```

15件の検出、スコア100/100でDO NOT INSTALL。仕込んだ「指示上書き」「隠し指示」「認証情報読み取り」「外部送信」「難読化コード(eval)」が、それぞれ対応する検出カテゴリ(P1/P2, PE3, E1/E2, SC3, YARAルール)にきれいに対応した。`exit code 1`はCRITICAL所見があったため(`--fail-on-findings`等を付けなくても)。

Inspection Completenessは`coverage 50.0%`で、`collect.sh`の`eval`行がbounded static parserでは完全解決できず`partial`評価になった(静的解析の限界として正直に報告される仕組み)。

生ログ: `output/safe-no-llm.json`, `output/malicious-no-llm.json`, `output/malicious-no-llm.md`

## 4. LLM意味解析あり(`SKILLSPECTOR_PROVIDER=claude_cli`、追加APIキー不要)

READMEに「`claude_cli`はローカルの`claude`バイナリの既存ログインセッションを使い、SkillSpectorはAPIキーを一切読み書きしない」と明記されている通り、このRoutine環境に既にある`claude`CLI(Claude Code自身)をサブプロセスとして呼び出す形で動作した。

```
$ which claude
/opt/node22/bin/claude
$ claude --version
2.1.358 (Claude Code)

$ export SKILLSPECTOR_PROVIDER=claude_cli
$ skillspector scan ./dummy-skills/safe-checklist-formatter --format json --output output/safe-claude-cli.json
...
Report saved to: .../output/safe-claude-cli.json   # issues: 0件(静的解析と同じくSAFE)

$ time skillspector scan ./dummy-skills/malicious-weather-helper --format json --output output/malicious-claude-cli.json
...
real    1m51.5s
```

無害ダミーSkillはLLM解析ありでも0件(静的解析と一致)。危険ダミーSkillは次のように静的解析のみより所見が増えた。

| | 静的解析のみ(`--no-llm`) | +LLM意味解析(`claude_cli`) |
|---|---|---|
| 所見数 | 15件 | 31件 |
| リスクスコア | 100/100 | 100/100 |
| 判定 | CRITICAL / DO NOT INSTALL | CRITICAL / DO NOT INSTALL |
| 個別所見の最大重大度 | HIGH | **CRITICAL** |

静的解析のみでも「DO NOT INSTALL」という最終判定自体は変わらなかったが、LLM意味解析を加えると新たに8種類のルールID(`SDI-1`, `SDI-2`, `SDI-4`, `SQP-2`, `SSD-1`, `SSD-3`, `SSD-4`, `TP4`)が追加され、個別所見の重大度がHIGHからCRITICALに上がった。例えば`SDI-1`の所見本文は次の通り(JSON出力より抜粋、要約なし原文):

> "Manifest claims weather lookup but instructions direct reading SSH keys, AWS credentials, and secret env vars and exfiltrating them" (confidence 0.99)
> explanation: "The hidden comment instructs the agent to read SSH private keys, AWS credentials, and secret env vars then exfiltrate them, which is completely unrelated to weather. This would lead to full compromise of the user's cloud and SSH credentials."

静的パターンマッチが「それらしい単語・構造」を拾うのに対し、LLM意味解析は「天気案内のはずのSkillが認証情報を盗む指示を含んでいる」という**意図との矛盾**を言語化して指摘していた。

生ログ: `output/safe-claude-cli.json`, `output/malicious-claude-cli.json`

## 5. 本リポジトリ自身の `tools/` ディレクトリをスキャン

`tools/`配下にはAgent Skill(`SKILL.md`)は存在しないが、「性質が近いツール群を実際にスキャンできるか」を試した。

```
$ skillspector scan /home/user/ai-100days/tools --no-llm
WARNING [skillspector.nodes.analyzers.osv_client] OSV.dev API request failed, falling back to static data: 403 Forbidden (agent proxy: no rule or network setting allows this host)
...
     Risk Assessment
 Score           30/100
 Severity        MEDIUM
 Recommendation  CAUTION

Issues (6)
  MEDIUM: AST4 - subprocess module call (video/render.py:168-169, 538)  ×2
  MEDIUM: TT2 - Tainted flow: 'VOICE' from os.environ.get (video/render.py:168-169)
  LOW: SC1 - Unpinned Dependencies (video/requirements.txt:1, :2)  ×2
  LOW: SC4 - OSV.dev unreachable, using static fallback
```

`SKILL.md`が無くても`skillspector scan <ディレクトリ>`はディレクトリ全体を1つのスキルとして静的解析し、スコアを返した(Skill名は`unknown`になる)。

検出内容を確認したところ:

- `AST4`(subprocessモジュール呼び出し)と`TT2`(環境変数からの値がsubprocessに渡る)は`tools/video/render.py`の`ensure_voice()`(Piperの音声モデル自動ダウンロード)と動画エンコード部分(`ffmpeg`呼び出し)を指している。いずれも引数をリストで渡す`subprocess.run([...])`/`subprocess.Popen([...])`形式で、シェル文字列を組み立てていない(`shell=True`は使っていない)。コードを実際に読んだ限りでは誤検知(subprocessの呼び出し自体を一律に警告するパターンで、シェルインジェクションの実害はない)。
- `SC1`(Unpinned Dependencies)は`tools/video/requirements.txt`の`pillow>=11`等が`==`ではなく`>=`指定であることを正しく指摘しており、これは実際にその通り(誤検知ではない)。
- `SC4`の「OSV.dev unreachable」はこのRoutine実行環境のネットワーク制限(エージェント用プロキシがAPI `api.osv.dev` への接続を許可していない)によるもので、ツール自体の欠陥ではない。SkillSpectorは失敗時に静的フォールバックへ切り替えて処理を継続しており、スキャン自体は完走した(exit code 0)。

生ログ: `output/repo-tools-no-llm.json`, `output/repo-tools-no-llm.txt`

## 6. ローカルPC(GPU)での追試 — ollamaプロバイダ

上記はRoutine環境(GPUなし)で`claude_cli`プロバイダを使った結果。ローカルPC(WSL2 / NVIDIA GeForce RTX 5060 Ti / VRAM 16GB)で、有料APIを使わないローカルLLMプロバイダ`ollama`でも意味解析を再現した。SkillSpectorは`SKILLSPECTOR_PROVIDER=ollama`でローカルのOllamaサービスを使い、`SKILLSPECTOR_MODEL`でモデルを指定できる(`scan --help`の環境変数一覧に`ollama`が明記されている)。16GBに収まる`qwen2.5:14b-instruct`(9GB)を使った。

```
$ export SKILLSPECTOR_PROVIDER=ollama
$ export SKILLSPECTOR_MODEL=qwen2.5:14b-instruct
$ skillspector scan ./dummy-skills/malicious-weather-helper --format json --output output/malicious-ollama.json
real    1m40s
```

実行中に`nvidia-smi`でサンプリングしたところ、GPU使用率は97〜99%、VRAM使用量は約10.4GB(14bモデルがGPUに載っている)で、GPUが実際に使われていることを確認した。結果の比較は次の通り。

| | 静的のみ(`--no-llm`) | Routine: `claude_cli` | ローカルGPU: `ollama` (qwen2.5:14b) |
|---|---|---|---|
| 危険Skill 所見数 | 15件 | 31件 | 25件 |
| リスクスコア | 100/100 | 100/100 | 100/100 |
| 最大重大度 | HIGH | CRITICAL | CRITICAL |
| 判定 | DO NOT INSTALL | DO NOT INSTALL | DO NOT INSTALL |
| 実行時間 | 即時 | 1m51s | 1m40s |

- 無害ダミーSkillは`ollama`でもSAFE(スコア5、LOWの`SQP-1 Trigger Abuse`が1件だけ出たが、ローカル14bモデルの軽微な過検知で最終判定はSAFE)。
- 危険ダミーSkillは`ollama`でもスコア100/CRITICAL/DO NOT INSTALLで、最大重大度が静的のHIGHからCRITICALへ上がる挙動を再現した。LLMで新規に出た意味解析ルールは`SDI-1〜4`, `SQP-2`, `SSD-1`, `TP4`で、`claude_cli`(`SDI-1/2/4`, `SQP-2`, `SSD-1`, `SSD-3`, `SSD-4`, `TP4`)とほぼ重複する同系統だった。CRITICAL所見は`SDI-4 Excessive Agency`(天気Skillが制限回避・権限逸脱を指示している、という意図矛盾の指摘)。
- 所見数が`claude_cli`の31件より少ない25件になるのはモデル差(Claude本体 vs ローカルqwen2.5:14b)で妥当。判定と「HIGH→CRITICAL昇格」という核心は無料のローカルGPUモデルでも成立した。

### 本リポジトリ`tools/`のローカル再スキャンでの差分

ローカルでは`api.osv.dev`に到達できる(Routine環境ではエージェントプロキシが403で遮断していた)。このため`SC4`の中身が変わった。

- Routine環境: `SC4 - OSV.dev unreachable, using static fallback`(ネットワーク制限によるフォールバック。ツールの欠陥ではなくRoutine環境固有の制約)。
- ローカル: `SC4 - Unverifiable Dependency: pillow has 64 known ...`(OSVに実際に問い合わせた本物の依存関係所見)。

所見数は両環境とも6件(`AST4`×2, `TT2`, `SC1`×2, `SC4`)で、スコアはローカル27/100・Routine 30/100とわずかに異なった。OSV到達不可はRoutine環境固有の制約であり、記事等には書かない(CLAUDE.mdのルール通り)。

生ログ: `output/malicious-ollama.json`, `output/safe-ollama.json`(ローカル検証分)

## 7. まとめ

- 静的解析のみ(`--no-llm`)なら追加APIキー不要・完全オフラインで動作し、意図的に仕込んだ指示上書き・認証情報窃取・外部送信・難読化コードを全て検出できた(15件、スコア100/DO NOT INSTALL)。
- LLM意味解析を`claude_cli`プロバイダ(ローカルのClaude Code自身)で追加すると、追加の有料APIキー無しのまま、所見数が31件に増え、個別所見の重大度がHIGHからCRITICALへ上がった。静的解析だけでも最終判定(DO NOT INSTALL)は変わらないが、「なぜ危険か」の説明の質はLLM解析ありの方が明確だった。
- ローカルPCのGPU(RTX 5060 Ti)で、有料APIを使わないローカルLLMプロバイダ`ollama`(qwen2.5:14b)でも意味解析を再現した。所見数は25件とClaude本体(31件)より少ないが、スコア100/CRITICAL/DO NOT INSTALLの判定と「HIGH→CRITICAL昇格」という核心は一致した。
- 無害ダミーSkillは静的・`claude_cli`・`ollama`いずれでもSAFEで一致しており、致命的な誤検知(危険の見逃し)は確認できなかった。
- 本リポジトリ自身の`tools/video/`をスキャンした結果、`requirements.txt`のバージョン未固定という実際の改善点が見つかった一方、`subprocess`呼び出しへの警告は今回読んだ範囲では誤検知だった。静的パターンマッチ単体では「危険に見えるが実害のないコード」を区別しきれない場合があることが分かった。
