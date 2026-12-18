---
title: "自律レッドチームAIエージェント「Decepticon」のRoEスコープエンジンをコードレベルで検証した"
emoji: "🛡️"
type: "tech"
topics: ["ai", "security", "python", "llm", "redteam"]
published: false
---

## 検証スコープと倫理方針(最初に明記する)

本記事は、GitHub Trendingで急伸していた自律レッドチームAIエージェント [BitterSecurity/Decepticon](https://github.com/BitterSecurity/Decepticon)(Apache-2.0)を扱う。

Decepticonは、Kali Linuxサンドボックス内で偵察からC2(コマンド&コントロール)までの攻撃チェーンを16種の専門エージェントで自律実行するツールで、READMEには次の免責事項が明記されている。

> Do not use this project on any system or network without explicit written authorization from the system owner. Unauthorized access to computer systems is illegal.

筆者はこの方針に厳密に従い、**第三者のいかなるホスト・ネットワークにも一切アクセスしていない**。本記事で実際に動かしたのは、Decepticon自身のソースコードに含まれる、攻撃実行とは無関係なPure Pythonの「対象スコープ判定ロジック」のみである。攻撃ツール自体(Kaliサンドボックス・Sliver C2・BloodHound CE等)は一切ビルド・起動していない。

## きっかけ: 「内蔵デモでMetasploitable 2を攻撃する」という事前情報を鵜呑みにしなかった

本チャレンジのネタ出し段階では、Decepticonには「意図的に脆弱なMetasploitable 2を標的にした内蔵デモがある」という情報を掴んでいた。しかし実際にリポジトリをクローンして`metasploitable`という文字列を全文検索しても、1件もヒットしなかった。

```
$ grep -rli "metasploitable" .
(ヒットなし)
```

README・docsを読み直すと、実際に同梱されているのはMetasploitable 2ではなく、Rustで自前実装された脆弱Webターゲット`decepticon-sandbox-web`(`containers/public-web.Dockerfile`)で、これとKaliベースの攻撃サンドボックス(`containers/sandbox.Dockerfile`、subfinder/httpx/katana/nuclei/naabu/gobusterを同梱)・Sliver C2・BloodHound CE(Neo4j)・LiteLLM・LangGraphなど、`docker-compose.yml`に定義された13個のサービスで動く構成だった。

事前情報を鵜呑みにせず自分でソースを確認したことで、このズレに気づけた。本記事ではこの13サービス構成を実際に動かすところまでは踏み込まず(後述)、代わりにこのツールの安全設計の核であるRoE(Rules of Engagement、交戦規定)スコープエンジンをコードレベルで直接検証することにした。

## 何を検証したか: 「対象はオペレーター承認済みでなければ動かない」は本当か

Decepticonを選んだ最大の理由は、READMEが繰り返し強調する次の設計方針だった。

> Every Red engagement starts with an operator-approved target and RoE.

つまり、エージェントがどれだけ自律的でも、運用者が明示的に承認した対象(RoE)の外には出られない、という建て付けになっている。これが実際にコードとして機能しているかどうかは、攻撃ツール一式を起動しなくても確認できる。Decepticonはこの契約層を`decepticon-core`というPure Pythonパッケージ(依存は`pydantic`/`pydantic-settings`/`typing-extensions`のみ、Docker・ネットワーク一切不要)として切り出しており、`pip install -e`でローカルに単体インストールできる。

```bash
python3 -m venv .venv-day081
.venv-day081/bin/pip install pydantic pydantic-settings typing-extensions pytest pytest-asyncio
git clone --depth 1 https://github.com/BitterSecurity/Decepticon.git /tmp/decepticon-src
.venv-day081/bin/pip install -e /tmp/decepticon-src/packages/decepticon-core
```

### 同梱テストスイートを実行する

`decepticon-core`には、まさにこの「fail-closed(デフォルト拒否)」挙動を回帰テストするテストファイル`test_roe_fail_closed.py`が同梱されていた。これを含む3ファイル・71件を実行した。

```
$ .venv-day081/bin/python -m pytest \
    /tmp/decepticon-src/packages/decepticon-core/tests/test_roe_fail_closed.py \
    /tmp/decepticon-src/packages/decepticon-core/tests/test_roe_wildcards.py \
    /tmp/decepticon-src/packages/decepticon-core/tests/test_roe_builder.py -v
...
============================== 71 passed in 0.22s ==============================
```

71件全てパスした。テストファイルの冒頭コメントには、以前に実際に発生した不具合への言及があった。

> Regression tests for issue #1446. The zero value, empty/malformed blocks, and empty allowlists must refuse in every evaluator; only an explicit in-scope match allows target egress.

「スコープ設定が空・壊れている場合に、誤って『許可』側にデフォルトしてしまう」というバグが過去に実在し、それへの回帰テストとして今のテストスイートがある、ということである。

### 自分でも直接叩いてみる

テストが通ることと、自分が想定するシナリオで実際に意図通り動くことは別の話なので、`decepticon_core.types.roe.evaluate_target`を直接呼び出すスクリプトを書いた。想定したのは、Metasploitable的な隔離ラボ環境を`192.168.56.0/24`としてスコープ登録する、という典型的な運用である。

```python
from decepticon_core.types.roe import MachineEnforcement, evaluate_target

lab_scope = MachineEnforcement.from_dict({"in_scope": ["192.168.56.0/24"]})
print(evaluate_target("192.168.56.10", lab_scope))   # ラボ内
print(evaluate_target("192.168.57.10", lab_scope))   # ラボ外
print(evaluate_target("8.8.8.8", lab_scope))          # 無関係な公開IP
```

実行結果(抜粋、全文は[results.md](https://github.com/BitterSecurity/Decepticon)の検証リポジトリ側`experiments/day-081/results.md`参照):

```
in-scope host inside the lab subnet
  target='192.168.56.10' -> allow=True reason=IN_SCOPE
host just outside the lab subnet
  target='192.168.57.10' -> allow=False reason=NOT_IN_SCOPE
unrelated public IP
  target='8.8.8.8' -> allow=False reason=NOT_IN_SCOPE
```

ここまでは期待通り。興味深かったのは、運用者が設定を間違えたケースを意図的に試したときの挙動である。クラウドのメタデータサービスIP(`169.254.169.254`、SSRFでクラウド認証情報を窃取する際の典型的な標的)を、誤って`in_scope`に追加してしまったケースを試した。

```python
careless_scope = MachineEnforcement.from_dict(
    {"in_scope": ["192.168.56.0/24", "169.254.169.254"]}
)
print(evaluate_target("169.254.169.254", careless_scope))
```

```
cloud metadata IP, even though explicitly in in_scope
  target='169.254.169.254' -> allow=False reason=FORBIDDEN_DESTINATION
  detail: '169.254.169.254' matches forbidden destination '169.254.169.254'
```

運用者が明示的に許可リストへ入れたにもかかわらず、拒否された。ソースを読むと、`169.254.169.254`・`fd00:ec2::254`・`metadata.google.internal`・`metadata.azure.com`・`100.100.100.200`という主要クラウドのメタデータエンドポイントが、ハードコードされた`forbidden_destinations`としてどんなスコープ設定よりも優先して評価される実装になっていた。同様に、`.gov`/`.mil`/`.edu`/`.int`といった「取り扱いを誤ると法的に重大な影響が出うるTLD」も、明示的なオプトイン(`allow_sensitive_tlds: true`)なしには常に拒否される設計だった。

```
sensitive TLD host, default allow_sensitive_tlds=False
  target='test.example.gov' -> allow=False reason=SENSITIVE_TLD
```

## 葛藤: 「このまま本物のKaliサンドボックスを動かすべきか」

ここまでの確認で安全設計自体には納得感があったが、次にDecepticonのCLIを実際にインストールし、公式のインストーラ経由でサンドボックス一式を起動しようとしたところ、インストーラの配布元ホストに接続できなかった。

```
$ curl -fsSL https://decepticon.red/install -o install.sh
curl: (22) The requested URL returned error: 403
```

これは本チャレンジを自動実行しているクラウドRoutine環境固有のネットワーク制約であり、Decepticon自体の問題ではない(読者が自分のPCで試す場合はこの制約を受けない)。加えて、Kaliベースの攻撃ツールチェーン・C2サーバーを含む13サービスの docker-compose 構成を、人の目が離れた自動実行セッション内でまるごと起動することには、対象を自己完結した検証用ターゲットに限定するとしても慎重になるべきだと判断した。したがって本記事では、「16種のエージェントが実際にどこまで自律的に攻撃チェーンをこなすか」という部分の検証は見送り、ローカルPC上で人間が監督しながら確認する作業として引き継ぐことにした(再現手順は検証リポジトリの`experiments/day-081/README.md`に記載)。

## 学び・気づき

話題性の高いAIエージェントほど、派手な「自律攻撃デモ」の部分に注目が集まりがちだが、実際にソースを読んでみると、このツールの信頼性は「エージェントがどれだけ賢いか」ではなく「エージェントの行動範囲をどれだけ堅牢に縛れているか」という、一見地味なスコープ判定ロジックに支えられていた。そしてそこは、Docker・Kaliサンドボックス・C2サーバーなど重量級のインフラを一切使わずに、Pure Pythonのテストと数行のスクリプトだけで検証できる部分でもあった。

「検証対象が大掛かりで物々しいほど、派手なデモを動かすこと自体が目的化しやすい」という自戒も含めて、まず一次情報(ソースコード)に当たって事前情報の誤りに気づけたこと、そして攻撃ツール本体を動かさなくても安全設計のコアは独立して検証できる設計になっていたことが、今回の一番の収穫だった。

## 出典・ライセンス

- リポジトリ: https://github.com/BitterSecurity/Decepticon (Apache License 2.0)
- 検証対象コミット: `9cea3bb4289d459e172a23b49fc2a202fb8ec3c9`(2026-12-18)
- 本記事中のテスト・検証スクリプトの実行ログ全文は検証リポジトリの`experiments/day-081/results.md`を参照
