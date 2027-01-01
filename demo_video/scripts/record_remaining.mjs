// Record remaining scenes (8, 9, 10) without re-recording scenes 4, 5, 6.
import { chromium } from '../../frontend/node_modules/playwright/index.mjs';
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const REPO = path.resolve(ROOT, '..');
const REC_DIR = path.join(ROOT, 'recordings');
const BASE_URL = 'http://127.0.0.1:5173';
const API_URL = 'http://127.0.0.1:8000';

const py = path.join(ROOT, '.venv', 'Scripts', 'python.exe');
const FFMPEG = spawnSync(py, ['-c', 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())'], { encoding: 'utf-8' }).stdout.trim();

function readEnv() {
  const env = {};
  for (const line of fs.readFileSync(path.join(REPO, '.env'), 'utf-8').split(/\r?\n/)) {
    if (!line || line.startsWith('#') || !line.includes('=')) continue;
    const i = line.indexOf('=');
    env[line.slice(0, i).trim()] = line.slice(i + 1).trim();
  }
  return env;
}

async function getToken(env) {
  const res = await fetch(`${API_URL}/api/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({ username: env.ADMIN_USERNAME || 'admin', password: env.ADMIN_PASSWORD }),
  });
  if (!res.ok) throw new Error(`Login failed: HTTP ${res.status}`);
  return (await res.json()).access_token;
}

async function injectVisualPointer(page) {
  await page.addInitScript(() => {
    const style = document.createElement('style');
    style.textContent = `
      #df-cursor {
        position: fixed; width: 20px; height: 20px; border-radius: 50%;
        background: rgba(45, 212, 191, 0.35); border: 2px solid #2dd4bf;
        pointer-events: none; z-index: 999999; transform: translate(-50%, -50%);
        transition: transform 0.08s ease-out; box-shadow: 0 0 12px rgba(45, 212, 191, 0.65);
      }
      .df-ripple {
        position: fixed; width: 18px; height: 18px; border-radius: 50%;
        border: 3px solid #2dd4bf; pointer-events: none; z-index: 999998;
        transform: translate(-50%, -50%); animation: dfRipple 0.55s ease-out forwards;
      }
      @keyframes dfRipple {
        0% { width: 14px; height: 14px; opacity: 1; }
        100% { width: 64px; height: 64px; opacity: 0; }
      }
    `;
    document.addEventListener('DOMContentLoaded', () => {
      document.head.appendChild(style);
      const cursor = document.createElement('div');
      cursor.id = 'df-cursor';
      document.body.appendChild(cursor);
      window.addEventListener('mousemove', e => { cursor.style.left = `${e.clientX}px`; cursor.style.top = `${e.clientY}px`; });
      window.addEventListener('mousedown', e => {
        const r = document.createElement('div'); r.className = 'df-ripple';
        r.style.left = `${e.clientX}px`; r.style.top = `${e.clientY}px`;
        document.body.appendChild(r); setTimeout(() => r.remove(), 600);
      });
    });
  });
}

async function smoothClick(page, locator, pause = 700) {
  await locator.waitFor({ state: 'visible', timeout: 15000 });
  const box = await locator.boundingBox();
  if (box) {
    await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2, { steps: 16 });
    await page.waitForTimeout(200);
  }
  await locator.click();
  await page.waitForTimeout(pause);
}

async function newSceneContext(browser, token, sceneName) {
  const framesDir = path.join(REC_DIR, `_frames_${sceneName}`);
  fs.rmSync(framesDir, { recursive: true, force: true });
  fs.mkdirSync(framesDir, { recursive: true });
  const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 } });
  const page = await ctx.newPage();
  await injectVisualPointer(page);
  await page.addInitScript((tok) => {
    sessionStorage.setItem('docuflow-token', tok);
    localStorage.setItem('docuflow-lang', 'en');
    localStorage.setItem('docuflow-theme', 'dark');
  }, token);
  const cdp = await ctx.newCDPSession(page);
  const frames = [];
  let frameIdx = 0;
  cdp.on('Page.screencastFrame', async ({ data, metadata, sessionId }) => {
    try {
      const fName = `f_${String(frameIdx++).padStart(5, '0')}.jpg`;
      fs.writeFileSync(path.join(framesDir, fName), Buffer.from(data, 'base64'));
      frames.push({ file: fName, ts: metadata.timestamp || Date.now() / 1000 });
      await cdp.send('Page.screencastFrameAck', { sessionId });
    } catch {}
  });
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 88, everyNthFrame: 1 });
  return {
    page,
    finish: async () => {
      try { await cdp.send('Page.stopScreencast'); } catch {}
      await page.waitForTimeout(250);
      await ctx.close();
      const concatPath = path.join(framesDir, 'list.txt');
      const lines = [];
      for (let i = 0; i < frames.length; i++) {
        const cur = frames[i], next = frames[i + 1];
        const dur = next ? Math.min(2.0, Math.max(0.03, next.ts - cur.ts)) : 0.4;
        lines.push(`file '${path.join(framesDir, cur.file).replace(/\\/g, '/')}'`);
        lines.push(`duration ${dur.toFixed(4)}`);
      }
      if (frames.length) lines.push(`file '${path.join(framesDir, frames[frames.length - 1].file).replace(/\\/g, '/')}'`);
      fs.writeFileSync(concatPath, lines.join('\n'), 'utf-8');
      const target = path.join(REC_DIR, `${sceneName}.mp4`);
      if (fs.existsSync(target)) fs.unlinkSync(target);
      const enc = spawnSync(FFMPEG, [
        '-y', '-f', 'concat', '-safe', '0', '-i', concatPath,
        '-vf', 'scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=#0a0f1c,fps=30,format=yuv420p',
        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', target,
      ], { encoding: 'utf-8' });
      if (enc.status !== 0) throw new Error(`ffmpeg failed for ${sceneName}: ${enc.stderr.slice(-800)}`);
      fs.rmSync(framesDir, { recursive: true, force: true });
      console.log(`Saved recording: ${target} (${frames.length} real frames)`);
    },
  };
}

async function main() {
  const token = await getToken(readEnv());
  const browser = await chromium.launch({
    headless: true,
    executablePath: 'C:\\Users\\houss\\AppData\\Local\\ms-playwright\\chromium-1234\\chrome-win64\\chrome.exe',
  });

  // Scene 8: Document Management & AI Assistant
  {
    const s = await newSceneContext(browser, token, 'scene_08_management');
    await s.page.goto(`${BASE_URL}/documents`, { waitUntil: 'networkidle' });
    await s.page.waitForTimeout(2500);
    const searchInput = s.page.getByLabel('Document name');
    await searchInput.fill('atlas');
    await s.page.waitForTimeout(2000);
    await searchInput.fill('');
    await s.page.waitForTimeout(1500);
    await s.page.getByLabel('Type', { exact: true }).selectOption('invoice');
    await s.page.waitForTimeout(2000);
    await s.page.getByLabel('Type', { exact: true }).selectOption('');
    await s.page.waitForTimeout(1200);
    await s.page.reload({ waitUntil: 'networkidle' });
    await s.page.waitForTimeout(2000);

    // Open AI Assistant & run hybrid Search (fast + reliable + shows real citations!)
    await smoothClick(s.page, s.page.getByRole('link', { name: 'AI assistant' }), 1800);
    await smoothClick(s.page, s.page.getByRole('button', { name: 'Search', exact: true }), 900);
    await s.page.locator('textarea').first().fill('INV-2026-408');
    await s.page.waitForTimeout(800);
    await Promise.all([
      s.page.waitForResponse(r => r.url().includes('/api/search'), { timeout: 30000 }).catch(() => null),
      smoothClick(s.page, s.page.getByRole('button', { name: 'Submit' }), 3500),
    ]);
    await s.page.waitForTimeout(2500);

    // Switch to Ask tab and ask a natural language question (wait for response up to 60s)
    await smoothClick(s.page, s.page.getByRole('button', { name: 'Ask', exact: true }), 900);
    await s.page.locator('textarea').first().fill('What is the invoice number for Atlas Cloud?');
    await s.page.waitForTimeout(700);
    await Promise.all([
      s.page.waitForResponse(r => r.url().includes('/api/ask'), { timeout: 60000 }).catch(() => null),
      smoothClick(s.page, s.page.getByRole('button', { name: 'Submit' }), 4000),
    ]);
    await s.page.waitForTimeout(2500);
    await s.finish();
  }

  // Scene 9: Backend & REST API (Swagger UI)
  {
    const s = await newSceneContext(browser, token, 'scene_09_api');
    await s.page.goto(`${API_URL}/docs`, { waitUntil: 'networkidle' });
    await s.page.waitForTimeout(3000);
    await s.page.evaluate(() => window.scrollTo({ top: 480, behavior: 'smooth' }));
    await s.page.waitForTimeout(3000);
    await s.page.evaluate(() => window.scrollTo({ top: 1100, behavior: 'smooth' }));
    await s.page.waitForTimeout(3000);
    const readyOp = s.page.locator('#operations-default-ready_ready_get .opblock-summary');
    if (await readyOp.isVisible().catch(() => false)) {
      await readyOp.scrollIntoViewIfNeeded();
      await smoothClick(s.page, readyOp, 1500);
      await smoothClick(s.page, s.page.locator('#operations-default-ready_ready_get .try-out__btn'), 1000);
      await smoothClick(s.page, s.page.locator('#operations-default-ready_ready_get .execute'), 3500);
    }
    await s.finish();
  }

  // Scene 10: Additional Functionalities (Models, Audit, Notifications, Settings)
  {
    const s = await newSceneContext(browser, token, 'scene_10_features');
    await s.page.goto(`${BASE_URL}/models`, { waitUntil: 'networkidle' });
    await s.page.waitForTimeout(3500);
    await s.page.evaluate(() => window.scrollTo({ top: 420, behavior: 'smooth' }));
    await s.page.waitForTimeout(3500);
    await s.page.evaluate(() => window.scrollTo({ top: 0, behavior: 'smooth' }));
    await s.page.waitForTimeout(1000);

    await smoothClick(s.page, s.page.getByRole('link', { name: 'Audit log' }), 3500);
    await smoothClick(s.page, s.page.getByRole('button', { name: 'Notifications' }), 3000);
    await s.page.keyboard.press('Escape');
    await s.page.waitForTimeout(900);
    await smoothClick(s.page, s.page.getByRole('link', { name: 'Settings' }), 3500);
    await s.finish();
  }

  await browser.close();
  console.log('Remaining scenes recorded successfully!');
}

main().catch(err => { console.error(err); process.exit(1); });
