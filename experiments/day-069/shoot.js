const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const browser = await chromium.launch({ executablePath: '/opt/pw-browsers/chromium', headless: true, args: ['--no-sandbox'] });
  const results = {};
  for (const name of ['login-A-no-designmd', 'login-B-with-designmd']) {
    const page = await browser.newPage({ viewport: { width: 500, height: 500 }, deviceScaleFactor: 2 });
    const consoleErrors = [];
    page.on('console', msg => { if (msg.type() === 'error') consoleErrors.push(msg.text()); });
    const fileUrl = 'file://' + path.resolve(__dirname, name + '.html');
    await page.goto(fileUrl);
    await page.waitForTimeout(500);
    await page.screenshot({ path: path.resolve(__dirname, 'screenshots', name + '.png') });

    const styles = await page.evaluate(() => {
      const card = document.querySelector('.card');
      const h1 = document.querySelector('h1');
      const btn = document.querySelector('button');
      const input = document.querySelector('input[type="email"]');
      function cs(el, prop) { return getComputedStyle(el).getPropertyValue(prop); }
      return {
        bodyBg: cs(document.body, 'background-color'),
        cardBg: cs(card, 'background-color'),
        cardRadius: cs(card, 'border-radius'),
        h1Font: cs(h1, 'font-family'),
        h1Size: cs(h1, 'font-size'),
        h1Weight: cs(h1, 'font-weight'),
        h1LetterSpacing: cs(h1, 'letter-spacing'),
        btnBg: cs(btn, 'background-color'),
        btnRadius: cs(btn, 'border-radius'),
        btnPadding: cs(btn, 'padding'),
        btnFontSize: cs(btn, 'font-size'),
        inputRadius: cs(input, 'border-radius'),
        inputBorder: cs(input, 'border-color'),
      };
    });
    results[name] = { consoleErrors, styles };
    await page.close();
  }
  await browser.close();
  console.log(JSON.stringify(results, null, 2));
})();
