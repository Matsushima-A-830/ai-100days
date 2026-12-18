# Day 081 — BitterSecurity/Decepticon の RoE(交戦規定)スコープエンジンを検証する

## 対象

- リポジトリ: https://github.com/BitterSecurity/Decepticon
- ライセンス: Apache License 2.0(クローンしたソース直下の `LICENSE` ファイルで確認。本検証時点のコミット `9cea3bb4289d459e172a23b49fc2a202fb8ec3c9`、2026-12-18付け)
- README内の免責事項を確認: "Do not use this project on any system or network without explicit written authorization from the system owner. Unauthorized access to computer systems is illegal."

## 安全・倫理方針(本検証で実際に行ったこと/行わなかったこと)

today.mdの指示では「Decepticon同梱の意図的に脆弱なMetasploitable 2デモ環境」のみを対象に検証する前提だったが、着手時にソースを確認したところ **現在のmainブランチにMetasploitable 2を使った内蔵デモは存在しない**(リポジトリ全体を`metasploitable`で検索してもヒットなし)。代わりに同梱されているのは、Rustで自前実装された`decepticon-sandbox-web`という脆弱Webターゲット(`containers/public-web.Dockerfile`)で、Kali Linuxベースのサンドボックス(`containers/sandbox.Dockerfile`、subfinder/httpx/katana/nuclei/naabu/gobuster等を同梱)・Sliver C2・BloodHound CE(Neo4j)・LiteLLM・LangGraphなど13個のサービスから成るdocker-compose構成(`docker-compose.yml`)で動く設計だった。backlog.md記載の「内蔵Metasploitable 2デモ」という情報は不正確だったため、本README・results.mdでは実際にソースを読んで確認した内容に訂正して記録する。

この13サービス構成(Kali攻撃ツールチェーン・C2サーバー・侵害後の権限昇格マッピングツールを含む)を無人の自動化クラウドRoutineセッション内でフルに構築・起動することは、たとえ対象がDecepticon自身の管理下の検証用ターゲットに限定されていても、

1. 公式インストーラのホスト `decepticon.red` がこのセッションのネットワークポリシーで許可されておらず(`curl`が403)、
2. そのため実際の実行はいずれにせよローカル環境での人間監督下の作業が前提になる

という2点から、本Routineの実行環境では完結できないと判断した。これはDecepticon自体の欠陥ではなく、このRoutineのクラウド実行環境固有の制約であるため、CLAUDE.mdの方針に従い記事・X投稿・note・シェアカードには書かず、本READMEとPR説明文でのみ引き継ぎとして記録する。

## 実際に検証したこと

フルスタックの起動はできなかったが、「対象はオペレーター承認済みのRoE(Rules of Engagement)でなければ攻撃ツールを実行できない」という、この候補を選んだ最大の根拠である安全設計そのものは、ソースコードレベルで直接検証可能だった。

- Decepticonのpure-Python契約層パッケージ `decepticon-core`(`packages/decepticon-core`、依存は`pydantic`/`pydantic-settings`/`typing-extensions`のみでDocker・ネットワーク・外部ツール不要)をクローンしたソースから`pip install -e`でインストールした。
- 同梱の既存テストスイート `test_roe_fail_closed.py` / `test_roe_wildcards.py` / `test_roe_builder.py`(計71件)を実際に実行し、全件パスすることを確認した。
- さらに自分で `verify_roe.py` を書き、`decepticon_core.types.roe.evaluate_target` を直接呼び出して、Metasploitable的な隔離ラボを模した192.168.56.0/24スコープの運用を想定した5パターンを手動で確認した(スコープ未設定・空スコープ・ラボサブネット内外・クラウドメタデータIPの誤登録・.gov類似ドメインのワイルドカード)。

再現手順は下記「再現手順」参照。実行ログは`results.md`参照。

## 再現手順

```bash
python3 -m venv .venv-day081
.venv-day081/bin/pip install pydantic pydantic-settings typing-extensions pytest pytest-asyncio
git clone --depth 1 https://github.com/BitterSecurity/Decepticon.git /tmp/decepticon-src
.venv-day081/bin/pip install -e /tmp/decepticon-src/packages/decepticon-core

# 同梱テストスイート
.venv-day081/bin/python -m pytest \
  /tmp/decepticon-src/packages/decepticon-core/tests/test_roe_fail_closed.py \
  /tmp/decepticon-src/packages/decepticon-core/tests/test_roe_wildcards.py \
  /tmp/decepticon-src/packages/decepticon-core/tests/test_roe_builder.py -v

# 自作の確認スクリプト
.venv-day081/bin/python experiments/day-081/verify_roe.py
```

## ローカル検証が必要な部分(人間への引き継ぎ)

今回のRoutineでは確認できなかった、実際にDecepticonのCLI・エージェントループ・Kaliサンドボックスを動かす部分は、Docker/Docker Compose v2が使えるローカルPC上で、人間の監督下かつDecepticon自身が管理する隔離ターゲット(`decepticon-sandbox-web`等、第三者の許可が要らない自己完結した検証用ターゲットのみ)に対してのみ行うこと。

再現コマンド(ローカルで):

```bash
curl -fsSL https://decepticon.red/install | bash
decepticon onboard   # プロバイダ選択で Ollama(ローカル)を選び、追加の有料APIキーは使わない
decepticon           # サンドボックス等のサービスを起動し、対話型CLIを開く
# CLI内で New engagement を選び、対象をDecepticon自身が用意する検証用ターゲットのみに限定してスコープを設定し、
# 16種の専門エージェントがどこまで自律的に動くかを観察する
decepticon stop      # 終了時
```
