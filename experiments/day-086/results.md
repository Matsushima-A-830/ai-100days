# Day 086 results — mvanhorn/last30days-skill

- 出典: https://github.com/mvanhorn/last30days-skill (MIT, v5.1.2)
- 検証日: 2026-12-23(実装Routine, クラウド実行環境)
- 検証対象: `/last30days <topic>` として導入するリサーチ用Agent Skill本体(`skills/last30days/`)

全ログの生出力は [`logs/`](./logs/) にそのまま置いた(`run1-broad-topic.log` / `run2-diagnose.log` /
`run3-discover.log` / `run4-garak-comparison.log`)。以下は要点の抜粋。

## 1. ライセンス確認

```
MIT License
Copyright (c) 2026 Matt Van Horn
```

[`logs/LICENSE-upstream.txt`](./logs/LICENSE-upstream.txt) にリポジトリ直下の `LICENSE` をそのまま保存した。

## 2. 正体は「164kトークンのSKILL.mdプロンプト」ではなく13万行のPythonエンジン

SKILL.md自体は264行(フロントマター込み)だが、実際に検索・ランキング・レンダリングを行うのは
`skills/last30days/scripts/` 以下のPythonコードで、`.py`ファイルだけで169個・合計130,543行あった。

```
$ find skills/last30days/scripts -name "*.py" | wc -l
169
$ find skills/last30days/scripts -name "*.py" | xargs wc -l | tail -1
130543 total
```

SKILL.mdは「どの参照ドキュメントを読むか」を分岐させるルーティング表で、実体はエージェントが
`python3 scripts/last30days.py <topic>` を叩くための厚いCLIラッパーだった。「スキル」という名前から
連想する軽量なプロンプト集ではなく、本格的なPythonアプリケーションである点が最初の発見。

## 3. 動作確認(1) — キー不要ソースでの実トピック検索

Pythonはシステムの3.13.18(要件は3.12+)でそのまま要件を満たし、追加の`pip install`は不要
(`last30days.py`自体はPython標準ライブラリのみで書かれている)。`--auto-resolve`で未設定キーを
前提にキーなしモードを明示し、本チャレンジに関係するトピックで実行した。

```
$ python3 scripts/last30days.py "AI coding agent skills and plugins" \
    --auto-resolve --search reddit,hackernews,github,polymarket --emit md --days 30
```

結果(`logs/run1-broad-topic.log`): GitHub検索は成功し、実在するPR 12件(スコア付きランキング済み)を
返した。一方でReddit・Hacker News・Polymarketは以下のエラーで全滅した。

```
[HN] Search failed: URL Error: Tunnel connection failed: 403 Forbidden (agent proxy: no rule or network setting allows this host)
...
Reddit unreachable: no path served; search down; brave down; ddg down; startpage down (run doctor for fixes)
Polymarket auth-failed: URL Error: Tunnel connection failed: 403 Forbidden (agent proxy: no rule or network setting allows this host)
```

エラー文に「agent proxy: no rule or network setting allows this host」と明記されている通り、これは
ツール自体の不具合ではなく本Routineのクラウド実行環境のネットワーク許可リスト(`www.reddit.com` /
`hn.algolia.com` / `gamma-api.polymarket.com` が未許可)による制約。CLAUDE.mdの「Routine環境の制約」に
該当するため、この3ソース自体の評価は本記事では扱わない(ローカル検証時にこの3ソースも含めて
再実行することを推奨)。

## 4. 動作確認(2) — 今朝の手動リサーチ(PR #297)と同じ話題で突き合わせ

本Routineの朝リサーチが2026-12-22に手動のWebSearch巡回で見つけた候補のひとつ「NVIDIA/garak」
(backlog.md記載: 2026-12-22時点で約12,466star・本日+1,024starと急伸)について、GitHub検索ソースだけで
同じ話題を拾えるか確認した。

```
$ python3 scripts/last30days.py "NVIDIA garak LLM red teaming" --search github --auto-resolve --emit md --days 30
```

結果(`logs/run4-garak-comparison.log`): 3.8秒で完了し、GitHub検索(`web1992/github-trending`という
中国語のGitHub Trendingスナップショット自動投稿issueアカウント経由)から、まさに同じ`NVIDIA/garak`を
2日分(2026-12-22・2026-12-23)のスター数・ページビュー推移つきで引き当てた。

```
> 2026-12-22 08:00 CST ... #7 · 11,862⭐(fork 1,819, open issues 726)· 页面 today 678
> 2026-12-23 08:00 CST ... #7(昨 #7)连榜第 2 天 · 12,505⭐(+643, +5.4%)(fork 1,877, open issues 724)· 页面 today 1,025
```

手動リサーチ(2026-12-22時点、約12,466star・+1,024star/日)と、このスキルが拾った同日分の
GitHub Trendingボット由来の数値(11,862⭐、翌日12,505⭐で差分+643)は、同じ「NVIDIA/garakが急伸中」
という事実自体は一致したが、具体的なスター増分の数値は食い違った。出典(集計元・集計タイミング)が
違えば同じ指標でも数値がぶれることが、2つの独立した経路で同じ話題を追って初めて実感できた。

## 5. 動作確認(3) — enrichmentだけ故意に匿名tierを使う設計

GitHub検索の本体(`api.github.com/search/issues`)は`gh auth token`を検出して認証tierを使うが
(`--diagnose`出力で`"gh": true`、`"has_github": true`を確認)、スター数・コメント・issueタイムラインの
enrichment呼び出しは常に匿名tierを使う設計になっている。これは`scripts/lib/github.py`のdocstringに
明記されている意図的な仕様。

```python
# scripts/lib/github.py 冒頭
# Comments, PR timelines, READMEs and releases
# use the anonymous REST tier because those responses do not certify repository visibility.
```

実際、run1・run4のどちらでも検索結果の取得自体は成功した一方、スター数enrichmentやissueコメント
enrichmentは以下のように403で軒並み失敗した。

```
[GitHub] Star enrichment: fetching 8 repos
[GitHub] 403 rate limited or forbidden: https://api.github.com/repos/serenity-js/serenity-js
[GitHub] 403 rate limited or forbidden: https://api.github.com/repos/SyuanTsai/SyuanTsai.github.io
...(6件中5件が403)
```

GitHub非公開リポジトリの可視性を誤って認証済みトークンで確認してしまうことを避けるための意図的な
設計トレードオフだが、結果として「追加キーなしでも動く」と謳われているGitHub経路でも、1クエリで
複数リポジトリのスター数を集めようとするとすぐ匿名レート制限(60回/時)に当たることが分かった。
検索結果のランキング自体(スコア・抜粋)には影響しないが、出力中のスター数などの補足情報が
欠落する形で表面化する。

## 6. 動作確認(4) — discovery(トレンド一覧)モードの誠実な失敗

```
$ python3 scripts/last30days.py --discover --auto-resolve --emit md
```

結果(`logs/run3-discover.log`): discoveryモードはReddit/Hacker Newsのみに依存しており、両方が
ネットワーク制約で落ちているこの環境では「Nothing solid this window.(信頼度の閾値を超えた話題なし。
ランキングされたノイズを出すよりは、正直に空の結果を報告する)」という空レポートを返した。ソースが
落ちているときに適当な話題をでっち上げず正直に「何もない」と言う設計は、検証対象として好印象だった。

## 7. まとめ

- ライセンス: MIT、追加の有料APIキー・GPU不要で確認完了。
- GitHub検索を使う経路は実際に動き、本Routineが独自に見つけた話題(NVIDIA/garak)を独立した経路
  (GitHub Trendingボットのissue)で裏取りできた。
- 一方で「キー不要」を謳うGitHub経路も、スター数などのenrichmentは意図的に匿名tierを使うため
  複数リポジトリを1クエリで扱うとすぐ匿名レート制限に当たる。
- Reddit/Hacker News/Polymarketは本Routine環境のネットワーク制約で未検証。ローカル検証待ち。
