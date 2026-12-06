# Day 069: DESIGN.mdの有無でAI生成UIのトンマナがどう変わるか

対象: https://github.com/VoltAgent/awesome-design-md (MIT)

詳しい経緯・結果は [results.md](results.md) を参照。ここでは手元で再現するためのコマンドだけをまとめる。

## 前提

- Node.js + Playwright(このリポジトリの実行環境にはChromiumがプリインストール済み)。
  `executablePath: '/opt/pw-browsers/chromium'` を指定して起動している。
- ネットワーク: `github.com`(リポジトリ取得)、`fonts.googleapis.com` / `fonts.gstatic.com`(Inter取得)への到達が必要。

## 1. 対象リポジトリの確認(任意、再クローンする場合)

```bash
git clone --depth 1 https://github.com/VoltAgent/awesome-design-md.git repo
cat repo/LICENSE                         # MIT
ls repo/design-md | wc -l                # 134
cat repo/design-md/stripe/DESIGN.md      # このディレクトリにある stripe-DESIGN.md と同じ内容
```

このリポジトリには`repo/`自体はコミットしていない(6.4MB、134ブランド分のため)。
使ったブランド1件分のトークンだけ `stripe-DESIGN.md` としてこのディレクトリに複製してある。

## 2. 2条件のHTMLを生成してスクリーンショット

```bash
node shoot.js
```

`login-A-no-designmd.html`(DESIGN.mdなしの既定デザイン)と`login-B-with-designmd.html`
(`stripe-DESIGN.md`のトークンに忠実なデザイン)をそれぞれChromiumで開き、
`screenshots/login-A-no-designmd.png` / `screenshots/login-B-with-designmd.png` に保存し、
主要なCSSプロパティ(`getComputedStyle`)をJSONで標準出力する。

## 3. Interフォントが実際に読み込まれたかの確認(任意)

```bash
node -e "
const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch({ executablePath: '/opt/pw-browsers/chromium', headless: true, args: ['--no-sandbox'] });
  const page = await browser.newPage();
  page.on('response', r => console.log(r.url(), '->', r.status()));
  await page.goto('file://' + require('path').resolve('login-B-with-designmd.html'));
  await page.waitForTimeout(2000);
  const fonts = await page.evaluate(async () => { await document.fonts.ready; const a=[]; document.fonts.forEach(f=>a.push(f.family+' '+f.weight+' '+f.status)); return a; });
  console.log(fonts);
  await browser.close();
})();
"
```
