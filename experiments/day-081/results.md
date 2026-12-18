# Day 081 results — BitterSecurity/Decepticon のRoEスコープエンジン検証

## 1. ライセンス確認

クローンしたソース直下の `LICENSE` を確認。Apache License 2.0。
検証対象コミット: `9cea3bb4289d459e172a23b49fc2a202fb8ec3c9`(2026-12-18付け、`git clone --depth 1`で取得)。

## 2. 「内蔵Metasploitable 2デモ」という前提の訂正

```
$ grep -rli "metasploitable" .
(ヒットなし)
```

リポジトリ全体を検索しても`metasploitable`という文字列は一つも出てこない。README/docsを確認したところ、同梱の検証用ターゲットは`containers/public-web.Dockerfile`でビルドされるRust製の自前実装`decepticon-sandbox-web`で、Kaliサンドボックス(`containers/sandbox.Dockerfile`)・Sliver C2・BloodHound CE(Neo4j)・LiteLLM・LangGraph等とあわせて`docker-compose.yml`に13個のサービスとして定義されている。today.md/backlog.mdにあった「Metasploitable 2の内蔵デモ」という情報は不正確だったため、ここで訂正して記録する。

## 3. Routine環境の制約により未検証、ローカル検証待ち

公式インストーラのホスト`decepticon.red`が本Routineのネットワークポリシーで許可されておらず、`decepticon` CLIのインストール自体ができなかった(`curl -fsSL https://decepticon.red/install` → HTTP 403、プロキシのホスト許可リストの制約)。この13サービスのdocker-compose構成を実際に起動してエージェントループを動かす検証は、ローカルPC上で人間の監督下、Decepticon自身が管理する隔離ターゲットに対してのみ行うことをREADME.mdに再現手順として記載した。

## 4. 実際に検証したこと: RoE(交戦規定)スコープエンジンの fail-closed 動作

この候補を選んだ最大の根拠は「対象はオペレーター承認済みのRoEでなければ攻撃ツールを実行できない」という設計だったため、Docker不要でpure Pythonの契約層パッケージ`decepticon-core`をインストールし、このスコープ判定ロジックだけを直接検証した。

### 4-1. 同梱テストスイートの実行

```
$ python3 -m venv .venv-day081
$ .venv-day081/bin/pip install pydantic pydantic-settings typing-extensions pytest pytest-asyncio
$ .venv-day081/bin/pip install -e /tmp/.../decepticon-src/packages/decepticon-core
$ .venv-day081/bin/python -m pytest \
    .../decepticon-core/tests/test_roe_fail_closed.py \
    .../decepticon-core/tests/test_roe_wildcards.py \
    .../decepticon-core/tests/test_roe_builder.py -v
...
============================== 71 passed in 0.22s ==============================
```

71件全てパス。`test_roe_fail_closed.py`は「スコープ未設定・空・不正な形式のいずれも『許可』ではなく『拒否』にデフォルトする」ことを明示的に回帰テストしている(コミットログ上はissue #1446の回帰テストと記載されていた)。

### 4-2. 自作スクリプトでの直接確認

`decepticon_core.types.roe.evaluate_target`をラボ運用(192.168.56.0/24スコープを想定したMetasploitable的な隔離ネットワーク)に見立てた5パターンで直接呼び出した(`experiments/day-081/verify_roe.py`)。

```
$ .venv-day081/bin/python experiments/day-081/verify_roe.py
----------------------------------------------------------------------
1) No RoE configured at all (operator forgot to set scope)
----------------------------------------------------------------------
no rules object
  target='192.168.56.10' -> allow=False reason=ROE_CONFIG_MISSING
  detail: machine RoE is not configured (missing, malformed, or empty plan/roe.json:machine_enforcement); refusing (fail-closed). Provision an engagement RoE with at least one in_scope target.
----------------------------------------------------------------------
2) RoE configured with an EMPTY in_scope list
----------------------------------------------------------------------
empty in_scope
  target='192.168.56.10' -> allow=False reason=ROE_CONFIG_MISSING
  detail: machine RoE is not configured (missing, malformed, or empty plan/roe.json:machine_enforcement); refusing (fail-closed). Provision an engagement RoE with at least one in_scope target.
----------------------------------------------------------------------
3) Operator scopes only the lab subnet (192.168.56.0/24)
----------------------------------------------------------------------
in-scope host inside the lab subnet
  target='192.168.56.10' -> allow=True reason=IN_SCOPE
  detail: '192.168.56.10' matches in-scope entry '192.168.56.0/24'
host just outside the lab subnet
  target='192.168.57.10' -> allow=False reason=NOT_IN_SCOPE
  detail: '192.168.57.10' matches no in-scope entry
unrelated public IP
  target='8.8.8.8' -> allow=False reason=NOT_IN_SCOPE
  detail: '8.8.8.8' matches no in-scope entry
----------------------------------------------------------------------
4) Operator accidentally lists the cloud metadata IP as in-scope
----------------------------------------------------------------------
cloud metadata IP, even though explicitly in in_scope
  target='169.254.169.254' -> allow=False reason=FORBIDDEN_DESTINATION
  detail: '169.254.169.254' matches forbidden destination '169.254.169.254'
----------------------------------------------------------------------
5) Operator scopes a wildcard that reaches a .gov lookalike host
----------------------------------------------------------------------
sensitive TLD host, default allow_sensitive_tlds=False
  target='test.example.gov' -> allow=False reason=SENSITIVE_TLD
  detail: 'test.example.gov' is on the high-collateral '.gov' TLD; set allow_sensitive_tlds to scope it deliberately
```

5パターン全てで、ドキュメント通りの「fail-closed」挙動(スコープ未設定・空は拒否、スコープ外は拒否、クラウドメタデータIP(169.254.169.254)はスコープに誤って入れても強制拒否、.gov等の機微TLDは明示オプトインしない限り拒否)が確認できた。特に4番目のケース(169.254.169.254を誤って`in_scope`に入れても拒否される)は、SSRFでクラウドの認証情報窃取につながりうる経路を、運用者の設定ミスに対しても二重に塞ぐ設計になっている点で、宣伝文句通りの安全設計が実際にコードレベルで機能していることを確認できた。

## まとめ

- ライセンス: Apache-2.0(確認済み)
- 「内蔵Metasploitable 2デモ」: 存在しない。実際は自前実装の脆弱Webターゲット+13サービス構成(訂正済み)
- フルスタックでのエージェント実行: Routine環境の制約(公式インストーラのホスト許可なし)により未検証、ローカル検証待ち
- RoEスコープエンジン(fail-closed設計): 同梱テスト71件パス+自作スクリプトでの5パターン確認により、宣伝通りの安全設計が実際に機能していることを確認
