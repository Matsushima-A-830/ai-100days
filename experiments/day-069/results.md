# Day 069 結果ログ

対象: VoltAgent/awesome-design-md — https://github.com/VoltAgent/awesome-design-md (MIT)

## やったこと

今日の候補は「ブランドごとの`DESIGN.md`(配色・タイポグラフィ・コンポーネントのトークン集)をAIコーディングエージェントに
読ませると、生成されるUIのトンマナがどう変わるか」というもの。筆者自身(Claude Code)を「コーディングエージェント」として使い、
**同一のプロンプト(「ログイン画面を作って」)に対して、(A) 何も渡さない場合と(B) `design-md/stripe/DESIGN.md`を
読んで厳密に従った場合**の2通りでHTML/CSSを実際に生成し、ブラウザでスクリーンショットして具体的に見比えた。

## 1. リポジトリの確認とライセンス

```bash
$ git clone --depth 1 https://github.com/VoltAgent/awesome-design-md.git repo
Cloning into 'repo'...
$ head -5 repo/LICENSE
MIT License

Copyright (c) 2026 VoltAgent
$ ls repo/design-md | wc -l
134
```

MITライセンス。`design-md/`配下に134ブランド分のディレクトリがあり、トップページのバッジ
(`DESIGN.md count-134`)とも一致した。各ディレクトリには`DESIGN.md`と`README.md`のみ入っている。

### today.md記載の前提との食い違い(訂正)

today.mdの検証計画メモには「各ブランドに`preview.html`/`preview-dark.html`も付属する」とあったが、
実際にクローンして確認したところ**リポジトリ内にはpreview.html等のファイルは存在しなかった**。
`design-md/stripe/README.md`を見ると

```
# Stripe Inspired Design System Analysis
Design system details have been moved to: https://getdesign.md/stripe/design-md
You can also view previews, dark mode examples, and download options on getdesign.md.
```

とあり、プレビューは外部サイト(getdesign.md)側の機能で、GitHubリポジトリ自体には含まれていない。
backlog.md記載時点(2026-12-05のリサーチPR #236)の認識が誤っていたということなので、ここで訂正しておく。
今回の検証はリポジトリに実際に入っている`DESIGN.md`(プレーンテキストのトークン集)だけを使って行った。

### 興味深い発見: ブランド名の意図的な難読化

`design-md/stripe/DESIGN.md`のfrontmatter・本文を読むと、ディレクトリ名・README.mdでは
"Stripe"と書かれているにもかかわらず、`DESIGN.md`本文中では一貫して **"Stripi"** という綴りに
変えられている(`name: Stripi-Inspired-design-analysis`、`Stripi's design language opens with...`等)。
商標名をそのまま使うことを避けるための意図的な処理と見られる。中身のトークン自体(色のHEX値や
フォント名など)はそのまま実在のブランドの値を指しているため、この難読化は見た目上の体裁に留まり、
AIエージェントが読んでUIを生成する上での実質的な情報には影響しない。

## 2. 選んだブランドとトークンの中身

`design-md/stripe/DESIGN.md`(487行)を使用。YAML frontmatterに`colors`/`typography`/`rounded`/
`spacing`/`components`が定義され、本文で各トークンの使いどころ・原則(例:「Thin weight is the brand.
Display tiers always render at weight 300.」)まで言語化されている。フォントは**プロプライエタリな
Sohne**が指定されているが、DESIGN.md自身が「オープンソース代替としてInter(weight 300、
`font-feature-settings: ss01`)を使うこと」と明記しており、フォントはその指示に従った。

ただし字間(letter-spacing)はDESIGN.md内に2つの値がある。代替フォントの説明(本文301行目・330行目)では
「display sizesでは`letter-spacing: -1.4px`」とされている一方、YAMLの`typography.display-md`トークンでは
26pxの見出しに`-0.26px`が定義されている。今回の見出しは26pxで`display-md`に当たるため、トークン側の
`-0.26px`を採用した(下の`getComputedStyle`実測値`h1LetterSpacing: -0.26px`もこの値)。
本文の`-1.4px`は使っていない。(ローカル検証時に、記述と実装の食い違いとして指摘を受けて訂正した。)

使用した主なトークン(`stripe-DESIGN.md`より抜粋、実際にそのままコピーした値):

| トークン | 値 |
|---|---|
| `colors.primary` | `#533afd` |
| `colors.ink` | `#0d253d` |
| `colors.canvas` / `canvas-soft` | `#ffffff` / `#f6f9fc` |
| `colors.hairline-input` | `#a8c3de` |
| `rounded.pill` / `rounded.lg` / `rounded.sm` | `9999px` / `12px` / `6px` |
| `spacing.sm/md/lg/xl` | `8px` / `12px` / `16px` / `24px` |
| `typography.display-md` | 26px / weight 300 / line-height 1.12 / letter-spacing -0.26px |
| `typography.body-md` | 15px / weight 300 / line-height 1.4 |
| `typography.button-md` | 16px / weight 400 / line-height 1.0 |
| `components.button-primary-pill` | bg `primary`, rounded `pill`, padding `8px 16px` |
| `components.text-input` | bg `canvas`, rounded `sm`, padding `8px 12px` |
| `components.card-feature-light` | bg `canvas`, rounded `lg`, padding `32px` |

## 3. 2条件でのHTML生成とスクリーンショット

同じ「ログイン画面(メール・パスワード・ログインボタン・サインアップ導線)」というタスクを、

- `login-A-no-designmd.html`: DESIGN.mdを渡さない場合に筆者が普段書く、ごく一般的なデフォルトの
  スタイル(システムフォント、角丸8px、青系のボタン)。
- `login-B-with-designmd.html`: `stripe-DESIGN.md`のトークンをコメントで出典を示しながら
  忠実に当てはめたスタイル(Inter 300、indigo #533afd のピル型ボタン、角丸6/12/9999px、spacing値)。

の2通りで実際に書き、Playwright(このRoutine実行環境にプリインストール済みのChromium)で
500x500のビューポート・devicePixelRatio 2でスクリーンショットを撮った。

```bash
$ node shoot.js
{
  "login-A-no-designmd": {
    "consoleErrors": [],
    "styles": {
      "bodyBg": "rgb(245, 245, 247)", "cardRadius": "8px",
      "h1Font": "-apple-system, BlinkMacSystemFont, \"Segoe UI\", Roboto, Helvetica, Arial, sans-serif",
      "h1Size": "22px", "h1Weight": "600", "h1LetterSpacing": "normal",
      "btnBg": "rgb(37, 99, 235)", "btnRadius": "8px", "btnPadding": "12px",
      "inputRadius": "8px", "inputBorder": "rgb(204, 204, 204)"
    }
  },
  "login-B-with-designmd": {
    "consoleErrors": [],
    "styles": {
      "bodyBg": "rgb(246, 249, 252)", "cardRadius": "12px",
      "h1Font": "Inter, \"SF Pro Display\", system-ui, sans-serif",
      "h1Size": "26px", "h1Weight": "300", "h1LetterSpacing": "-0.26px",
      "btnBg": "rgb(83, 58, 253)", "btnRadius": "9999px", "btnPadding": "8px 16px",
      "inputRadius": "6px", "inputBorder": "rgb(168, 195, 222)"
    }
  }
}
```

計算済みスタイル(`getComputedStyle`)の実測値は、上の表で挙げたDESIGN.mdのトークン値と
(RGB変換・px変換を除いて)完全に一致した。例えば`btnBg: rgb(83, 58, 253)`は`#533afd`そのもの、
`btnRadius: 9999px`・`btnPadding: 8px 16px`は`components.button-primary-pill`の定義どおり。

### フォント(Inter)が実際に読み込まれたかの確認

DESIGN.mdのフォント代替指示(Inter)を見た目だけでなく実際に反映できているかを、
`document.fonts`(FontFaceSet API)で確認した。

```bash
$ node -e "... document.fonts.ready; document.fonts.forEach(...) ..."
NETWORK: [
  "...login-B-with-designmd.html -> 200",
  "https://fonts.googleapis.com/css2?family=Inter:wght@300;400&display=swap -> 200",
  "https://fonts.gstatic.com/s/inter/v20/....woff2 -> 200"
]
FONTS: [
  "Inter 300 status=loaded",
  "Inter 400 status=loaded",
  ...
]
```

Google FontsのInter(weight 300/400)は実際にネットワーク取得でき(`status=loaded`)、
スクリーンショットは本当にInterでレンダリングされたものである。これはこのRoutine実行環境で
外部ネットワークへのアクセスが許可されていたために成立した話で、もし今日の検証が
「Routine環境ではGoogle Fontsに到達できずシステムフォントにフォールバックした」という結果だった場合は
Routine環境固有の制約として記事には書かない方針だったが、今回はそれに該当せず実際にInterで検証できた。

## 4. 見た目の比較(スクリーンショット)

`screenshots/login-A-no-designmd.png` / `screenshots/login-B-with-designmd.png` を参照。

- **条件A(DESIGN.mdなし)**: システムフォント(San Francisco/Segoe UI系)、太字(600)の見出し、
  角丸8pxの四角いボタン、彩度の高い青(`#2563eb`)。よくあるSaaSの既定デザインそのもの。
- **条件B(DESIGN.mdあり)**: Inter 300の細字でトラッキングが詰まった見出し(DESIGN.mdが
  「brandの編集的な空気感」と説明している通りの見た目)、indigo(`#533afd`)のピル型(角丸9999px)
  ボタン、入力欄の角丸が控えめな6px。一見して「Stripe系のトンマナに寄っている」と分かる違いが出た。

数値・コードレベルで見ても、条件Bは「角丸8px均一」から「ピル(9999px)/lg(12px)/sm(6px)という
3段階の使い分け」に変わり、ボタンpaddingも`12px`均一から`8px 16px`という非対称な値に変わっている。
これはDESIGN.mdの`components`セクションを読まなければ再現できない、具体性の高い指示だった。

## 5. 正直な限界・留保

- 今回の「AIコーディングエージェント」役は筆者自身(Claude Code)であり、他のコーディングエージェント
  (Cursor, GitHub Copilot等)やGoogle Stitch(README内で言及されている想定利用先)で同じ結果になるかは
  未検証。DESIGN.mdというフォーマット自体がエージェントに依らず機能するかはこの検証だけでは分からない。
- 比較したのは「ログイン画面」という1種類のUIのみ。README記載通りの使い方(既存プロジェクトに
  DESIGN.mdを置いて大規模なUI生成に使う)の効果を1画面の比較で代表させている点は規模としては小さい。
  ただし今回のtoday.mdの検証スコープ(「同じUI生成プロンプトをDESIGN.mdの有無で2条件比較する」)自体は
  計画通り完了している。
  - 実際に生成したHTMLの数値をそのまま`posts/cards/day-069.html`のBefore/After比較に使った(数値は
    `getComputedStyle`の実測値そのもの)。
  - DESIGN.md自体の品質(134ブランド分それぞれの解析精度)は検証していない。stripeの1件のみを確認した。
- Routine実行環境の制約による未検証項目は無し(ブラウザ・ネットワークとも問題なく使えた)。
