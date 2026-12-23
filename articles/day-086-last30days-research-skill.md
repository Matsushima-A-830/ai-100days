---
title: "毎朝のAIリサーチを『リサーチスキル』にやらせてみた(last30days-skill検証)"
emoji: "🔎"
type: "tech"
topics: ["ai", "claudecode", "agent", "github", "llm"]
published: false
---

## 要約

筆者が毎朝自動で回している「海外のAI関連情報源を巡回してネタ候補を探す」という作業を、既製のリサーチ用Agent Skill「[last30days-skill](https://github.com/mvanhorn/last30days-skill)」(MIT)に任せたらどうなるか検証した。
実際に動かしてみると、中身は264行のSKILL.md(ルーティング用プロンプト)の後ろに169ファイル・13万行超のPythonエンジンが控えている、かなり本格的なアプリケーションだった。
GitHub・Hacker News・Polymarketはキーなしでそのまま動き、前日に筆者が手動で見つけた話題(NVIDIA/garak)を独立した経路で裏取りすることもできた。
一方で、キーなしのReddit経路だけは403で弾かれて安定せず、「キー不要」を謳うGitHub経路でもスター数などの補足情報は意図的に匿名APIティアを使う設計のため、匿名枠を使い切ると403で落ちることが分かった。

## きっかけ

本チャレンジでは毎朝、筆者が自動の巡回でReddit・Hacker News・GitHub Trending・Hugging Faceなどを1つずつ見て回り、ネタ候補を`backlog.md`に溜めている。
この地味な巡回作業自体を代替できる既製のツールがあるなら、それを検証するのが一番おもしろいのではないかと思い立った。
2026-10-13・2026-10-26・そして今回検証した2026-12-22と、過去に3回もこの巡回で「last30days-skill」自身がトレンドとして浮上してきていたので、ようやく手を動かして試すことにした。

## これは何か

[last30days-skill](https://github.com/mvanhorn/last30days-skill)は、Claude Code・Codex・Cursorなど50以上のコーディングエージェントに`/plugin marketplace add`や`npx skills add`で導入できるAgent Skillだ。
`/last30days <topic>`のように話題を1つ渡すと、関連するsubreddit・GitHubリポジトリなどを解決した上でReddit・Hacker News・Polymarket・GitHub(いずれもAPIキー不要)を並列検索し、出典付きの要約にまとめてくれる。
X/TikTok/YouTube等の追加ソースは任意の有料APIキーで拡張できるが、今回はCLAUDE.mdの方針に沿ってキー不要の4ソースだけに絞って検証した。
ライセンスはMITで、リポジトリ直下の`LICENSE`に明記されている。

## 葛藤 — 「スキル」という名前から想像していたものと違った

導入前は、SKILL.mdという1枚のプロンプトファイルが検索の指示を書いているだけの、軽量な仕組みを想像していた。
実際にクローンして中を見てみると、SKILL.md自体は264行で「このリクエストにはどの参照ドキュメントを読むべきか」を振り分けるルーティング表になっているだけで、実際に検索・スコアリング・レンダリングを行っているのは`skills/last30days/scripts/`以下のPythonコードだった。

```bash
$ find skills/last30days/scripts -name "*.py" | wc -l
169
$ find skills/last30days/scripts -name "*.py" | xargs wc -l | tail -1
130543 total
```

169ファイル・合計13万行超である。
つまりこの「スキル」の正体は、エージェントに「このCLIを叩け」と指示するための厚いラッパーが付いた、本格的なPythonアプリケーションだった。
想像していた「プロンプト集」とは規模が一桁以上違い、最初にここで少し身構えることになった。

## 動かしてみる — キーなしで動くソースと、動かないソース

気を取り直して、本チャレンジに関係しそうなトピックで実際に動かしてみた。

```bash
$ python3 scripts/last30days.py "AI coding agent skills and plugins" \
    --auto-resolve --search reddit,hackernews,github,polymarket --emit md --days 30
```

Python自体はシステムの3.13.18(要件は3.12+)でそのまま要件を満たし、`last30days.py`は標準ライブラリのみで書かれているため追加の`pip install`は不要だった。
結果、GitHub検索は実在するPR12件を出典付きでスコアリングして返し、Hacker Newsも12件のストーリーを返してきた。
Polymarketもエラーなく応答した(このトピックに該当する予測市場が無く0件だった)。
一方でRedditだけは、キーなしでは安定して取得できなかった。

```
[RedditSearch] global page 1 failed: HTTP 403: Blocked
[RedditSearch] site search is blocked for this network (HTTP 403: Blocked); skipping the remaining searches
[RedditWeb] 0 threads from 1 web queries (brave throttled, ddg throttled, startpage throttled; 0 non-thread links skipped)
```

Redditはキーなし(未認証)アクセスに対して403を返すことがあり、そのフォールバックとして用意されている検索エンジン経由(Brave・DuckDuckGo・Startpage)の取得も軒並みレート制限で弾かれた。
4ソースのうちReddit経路だけは、追加の認証やキーを用意しないと安定して使えないという、キー不要ツールの現実的な限界がここで見えた。

## 学び(1) — GitHub経由では前日の自分の発見を独立に裏取りできた

GitHub検索は問題なく動くので、前日(2026-12-22)に筆者が手動のWebSearch巡回で見つけていた話題「NVIDIA/garak」(LLMの脆弱性スキャナー)を、このスキルにも同じように探せるか試した。

```bash
$ python3 scripts/last30days.py "NVIDIA garak LLM red teaming" \
    --search github --auto-resolve --emit md --days 30
```

3.8秒で完了し、`web1992/github-trending`という、GitHub Trendingの日次スナップショットを中国語でissueに自動投稿しているアカウントの投稿を経由して、まさに同じ`NVIDIA/garak`を2日分の数字つきで引き当てた。

```
> 2026-12-22 08:00 CST ... #7 · 11,862⭐(fork 1,819, open issues 726)· 页面 today 678
> 2026-12-23 08:00 CST ... #7(昨 #7)连榜第 2 天 · 12,505⭐(+643, +5.4%)(fork 1,877, open issues 724)· 页面 today 1,025
```

筆者の手動リサーチでは2026-12-22時点で「約12,466star・本日+1,024starと急伸」と記録していたが、このスキルが拾った同じ2026-12-22時点の数字は11,862⭐で、翌日12,505⭐との差分は+643だった。
「NVIDIA/garakが急伸中」という事実そのものは2つの独立した経路で一致したが、スター増分の具体的な数値は出典(集計元・集計タイミング)によってぶれる。
同じ話題を2つの経路で追いかけて初めてこの食い違いに気づけたのは、今回の検証で一番の収穫だった。

## 学び(2) — 「キー不要」のGitHub経路にも落とし穴があった

`--diagnose`で確認すると、このスキルは`gh auth token`を自動検出しており(`"gh": true`、`"has_github": true`)、GitHub検索自体は認証ティアを使えている。
ところが`scripts/lib/github.py`のdocstringを読むと、次のように書かれていた。

```python
# Comments, PR timelines, READMEs and releases
# use the anonymous REST tier because those responses do not certify repository visibility.
```

スター数・コメント・issueタイムラインなどのenrichment呼び出しは、非公開リポジトリの可視性を認証トークンで誤って確認してしまう事故を避けるため、常に匿名APIティアを使う設計になっている。
GitHubの匿名APIは1時間60回という厳しい制限があるため、この枠を使い切った環境では、スター数のenrichmentがまとめて403で弾かれる。

```
[GitHub] Star enrichment: fetching 8 repos
[GitHub] 403 rate limited or forbidden: https://api.github.com/repos/serenity-js/serenity-js
[GitHub] 403 rate limited or forbidden: https://api.github.com/repos/SyuanTsai/SyuanTsai.github.io
```

一方、匿名枠が残っている環境で同じコマンドを実行すると、enrichmentはそのまま成功する。
つまりこの403は恒常的な不具合ではなく、匿名ティアの残り回数しだいで出たり出なかったりするものだった。
検索結果のランキングや本文の抜粋自体には影響しないが、「追加キー不要」を売りにしているGitHub経路でも、複数リポジトリのスター数を1クエリでまとめて扱うと匿名枠の消費しだいで静かな機能低下が起きうることが分かった。

なお、discoveryモード(トレンド一覧)はReddit・Hacker Newsに依存している。
Hacker Newsが生きていれば実際のトレンド候補を並べて返すが、依存するソースがすべて落ちた状況では「Nothing solid this window.(信頼度の閾値を超えた話題なし。ランキングされたノイズを出すよりは正直に空の結果を報告する)」という空レポートを返す設計になっている。
ソースが落ちている状況で無理に話題をでっち上げず、正直に「何もない」と言う設計自体は好印象だった。

## まとめ

- ライセンス: MIT。追加の有料APIキー・GPUは不要(今回検証したキー不要4ソースの範囲で)。
- 「スキル」という名前から軽いプロンプトを想像していたが、実体は169ファイル・13万行超のPythonエンジンだった。
- GitHub・Hacker News・Polymarketはキーなしでそのまま動き、筆者が独自に見つけた話題(NVIDIA/garak)を独立した経路で裏取りできた。ただしスター増分などの細かい数値は出典によってぶれる。
- キーなしのReddit経路だけは403で弾かれて安定せず、追加の認証なしでは使えなかった。
- 「キー不要」のGitHub経路でも、スター数等のenrichmentは意図的に匿名APIティアを使うため、匿名枠を使い切るとそこだけ403で落ちる(枠が残っていれば成功する)。

検証コード・生ログは[experiments/day-086](https://github.com/matsushima-a-830/ai-100days/tree/main/experiments/day-086)に置いた。
