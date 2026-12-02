// Renders a text file of real terminal output to PNG: node docs/img/capture.js session.txt docs/img/terminal-dry-run.png
// session.txt holds the output of the commands shown in the image, run on examples/ (see README).
const { chromium } = require('playwright');
const fs = require('fs');
const [txt, out] = process.argv.slice(2);
const esc = s => s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
const body = fs.readFileSync(txt, 'utf8').split('\n').map(l =>
  l.startsWith('$ ') ? `<span class="p">$</span> <span class="c">${esc(l.slice(2))}</span>` : esc(l)).join('\n');
const html = `<html><head><meta charset="utf-8"><style>
body{margin:0;background:#0d1117}
pre{margin:0;padding:22px 26px;font:14px/1.5 "DejaVu Sans Mono",monospace;color:#c9d1d9;white-space:pre-wrap;word-break:break-word;width:1000px}
.p{color:#7ee787}.c{color:#ffffff;font-weight:bold}</style></head><body><pre>${body}</pre></body></html>`;
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1052, height: 400 }, deviceScaleFactor: 2 });
  await p.setContent(html);
  await p.locator('pre').screenshot({ path: out });
  await b.close();
})();
