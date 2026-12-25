// Render headless frame-by-frame adegan three.js -> PNG per frame.
// Pakai: node render.mjs --timeline timeline.json --out frames
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const dir = path.dirname(fileURLToPath(import.meta.url));
const arg = (n, d) => { const i = process.argv.indexOf(n); return i >= 0 ? process.argv[i + 1] : d; };
const timeline = JSON.parse(fs.readFileSync(arg('--timeline', path.join(dir, 'timeline.json')), 'utf8'));
const outDir = arg('--out', path.join(dir, 'frames'));
fs.mkdirSync(outDir, { recursive: true });
const fps = timeline.fps || 24;
const totalFrames = Math.ceil(timeline.total * fps);

let puppeteer;
try { puppeteer = (await import('puppeteer')).default; }
catch { puppeteer = (await import('puppeteer-core')).default; }

// Server statis lokal agar modul three.js termuat tanpa CORS file://
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json' };
const server = http.createServer((req, res) => {
  const p = path.join(dir, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(dir) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const port = server.address().port;

const launchOpts = {
  headless: true,
  args: ['--no-sandbox', '--disable-dev-shm-usage', '--use-gl=angle',
    '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu-sandbox'],
};
if (process.env.CHROME_PATH) launchOpts.executablePath = process.env.CHROME_PATH;
const browser = await puppeteer.launch(launchOpts);
const page = await browser.newPage();
await page.setViewport({ width: timeline.lebar_tangkap || 540, height: timeline.tinggi_tangkap || 960, deviceScaleFactor: 1 });
page.on('pageerror', e => console.error('PAGEERROR', e.message));
page.on('console', m => { if (m.type() === 'error') console.error('CONSOLE', m.text()); });
await page.goto(`http://127.0.0.1:${port}/scene.html`, { waitUntil: 'load', timeout: 60000 });
await page.waitForFunction('window.__ready === true', { timeout: 60000 });
await page.evaluate((tl) => window.__setTimeline(tl), timeline);

const t0 = Date.now();
for (let f = 0; f < totalFrames; f++) {
  const t = f / fps;
  await page.evaluate((tt) => window.__setTime(tt), t);
  await page.screenshot({ path: path.join(outDir, `frame-${String(f).padStart(5, '0')}.png`) });
  if (f % 120 === 0) console.log(`frame ${f}/${totalFrames} ${(Date.now() - t0) / 1000}s`, { flush: true });
}
const detik = (Date.now() - t0) / 1000;
console.log(JSON.stringify({ frames: totalFrames, fps, render_detik: Math.round(detik * 10) / 10, detik_per_frame: Math.round(detik / totalFrames * 1000) / 1000 }));
await browser.close();
server.close();
