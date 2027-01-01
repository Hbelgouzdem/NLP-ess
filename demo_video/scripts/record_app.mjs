// Real Playwright recording script for DocuFlow AI demonstration video (1920x1080).
// Credentials are read from .env at runtime and NEVER typed/shown on screen.
// Quality, Evaluation (/lab), and Workflow pages are strictly excluded.

import { chromium } from '../../frontend/node_modules/playwright/index.mjs';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const REPO = path.resolve(ROOT, '..');
const REC_DIR = path.join(ROOT, 'recordings');
const DOCS_DIR = path.join(ROOT, 'test_documents');
const BASE_URL = 'http://127.0.0.1:5173';
const API_URL = 'http://127.0.0.1:8000';

fs.mkdirSync(REC_DIR, { recursive: true });

function readEnv() {
  const env = {};
  const raw = fs.readFileSync(path.join(REPO, '.env'), 'utf-8');
  for (const line of raw.split(/\r?\n/)) {
    if (!line || line.startsWith('#') || !line.includes('=')) continue;
    const idx = line.indexOf('=');
    env[line.slice(0, idx).trim()] = line.slice(idx + 1).trim();
  }
  return env;
}

async function getToken(env) {
  const body = new URLSearchParams({
    username: env.ADMIN_USERNAME || 'admin',
    password: env.ADMIN_PASSWORD,
  });
  const res = await fetch(`${API_URL}/api/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body,
  });
  if (!res.ok) throw new Error(`Login failed: HTTP ${res.status}`);
  const data = await res.json();
  return data.access_token;
}

async function waitForDocReady(token, docId, timeoutMs = 120000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    const res = await fetch(`${API_URL}/api/documents/${docId}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (res.ok) {
      const doc = await res.json();
      if (!['queued', 'processing'].includes(doc.status)) return doc;
    }
    await new Promise(r => setTimeout(r, 1500));
  }
  throw new Error(`Timed out waiting for document ${docId}`);
}

async function injectVisualPointer(page) {
  await page.addInitScript(() => {
    const style = document.createElement('style');
    style.textContent = `
      #df-cursor {
        position: fixed; width: 20px; height: 20px; border-radius: 50%;
        background: rgba(45, 212, 191, 0.35); border: 2px solid #2dd4bf;
        pointer-events: none; z-index: 999999; transform: translate(-50%, -50%);
        transition: transform 0.08s ease-out;
        box-shadow: 0 0 12px rgba(45, 212, 191, 0.65);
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
      window.addEventListener('mousemove', e => {
        cursor.style.left = `${e.clientX}px`;
        cursor.style.top = `${e.clientY}px`;
      });
      window.addEventListener('mousedown', e => {
        const r = document.createElement('div');
        r.className = 'df-ripple';
        r.style.left = `${e.clientX}px`;
        r.style.top = `${e.clientY}px`;
        document.body.appendChild(r);
        setTimeout(() => r.remove(), 600);
      });
    });
  });
}

async function smoothClick(page, locator, pause = 700) {
  await locator.waitFor({ state: 'visible', timeout: 15000 });
  const box = await locator.boundingBox();
  if (box) {
    await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2, { steps: 18 });
    await page.waitForTimeout(250);
  }
  await locator.click();
  await page.waitForTimeout(pause);
}

import { spawnSync } from 'node:child_process';

function getFfmpegExe() {
  const py = path.join(ROOT, '.venv', 'Scripts', 'python.exe');
  const res = spawnSync(py, ['-c', 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())'], { encoding: 'utf-8' });
  if (res.status !== 0) throw new Error('Could not resolve ffmpeg path');
  return res.stdout.trim();
}
const FFMPEG = getFfmpegExe();

async function newSceneContext(browser, token, sceneName) {
  const framesDir = path.join(REC_DIR, `_frames_${sceneName}`);
  fs.rmSync(framesDir, { recursive: true, force: true });
  fs.mkdirSync(framesDir, { recursive: true });

  const ctx = await browser.newContext({
    viewport: { width: 1920, height: 1080 },
  });
  const page = await ctx.newPage();
  await injectVisualPointer(page);
  // Pre-seed English locale & JWT cleanly without showing login credentials
  await page.addInitScript((tok) => {
    sessionStorage.setItem('docuflow-token', tok);
    localStorage.setItem('docuflow-lang', 'en');
    localStorage.setItem('docuflow-theme', 'dark');
  }, token);

  // Use native CDP screencast to capture real frames cleanly with zero version mismatch
  const cdp = await ctx.newCDPSession(page);
  const frames = [];
  let frameIdx = 0;
  cdp.on('Page.screencastFrame', async ({ data, metadata, sessionId }) => {
    try {
      const fName = `f_${String(frameIdx++).padStart(5, '0')}.jpg`;
      fs.writeFileSync(path.join(framesDir, fName), Buffer.from(data, 'base64'));
      frames.push({ file: fName, ts: metadata.timestamp || Date.now() / 1000 });
      await cdp.send('Page.screencastFrameAck', { sessionId });
    } catch { /* ignore late ack after close */ }
  });
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 88, everyNthFrame: 1 });

  return {
    ctx,
    page,
    finish: async () => {
      try { await cdp.send('Page.stopScreencast'); } catch {}
      await page.waitForTimeout(250);
      await ctx.close();

      // Build ffmpeg concat file preserving real wall-clock frame timing
      const concatPath = path.join(framesDir, 'list.txt');
      const lines = [];
      for (let i = 0; i < frames.length; i++) {
        const cur = frames[i];
        const next = frames[i + 1];
        const dur = next ? Math.min(2.0, Math.max(0.03, next.ts - cur.ts)) : 0.4;
        const fp = path.join(framesDir, cur.file).replace(/\\/g, '/');
        lines.push(`file '${fp}'`);
        lines.push(`duration ${dur.toFixed(4)}`);
      }
      if (frames.length > 0) {
        const lastFp = path.join(framesDir, frames[frames.length - 1].file).replace(/\\/g, '/');
        lines.push(`file '${lastFp}'`);
      }
      fs.writeFileSync(concatPath, lines.join('\n'), 'utf-8');

      const target = path.join(REC_DIR, `${sceneName}.mp4`);
      if (fs.existsSync(target)) fs.unlinkSync(target);
      const enc = spawnSync(FFMPEG, [
        '-y', '-f', 'concat', '-safe', '0', '-i', concatPath,
        '-vf', 'scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=#0a0f1c,fps=30,format=yuv420p',
        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
        target,
      ], { encoding: 'utf-8' });
      if (enc.status !== 0) {
        console.error(enc.stderr.slice(-1500));
        throw new Error(`ffmpeg encode failed for ${sceneName}`);
      }
      fs.rmSync(framesDir, { recursive: true, force: true });
      console.log(`Saved recording: ${target} (${frames.length} real frames)`);
    },
  };
}

async function main() {
  const env = readEnv();
  const token = await getToken(env);
  console.log('Authenticated successfully via API (credentials kept hidden).');

  const browser = await chromium.launch({
    headless: true,
    executablePath: 'C:\\Users\\houss\\AppData\\Local\\ms-playwright\\chromium-1234\\chrome-win64\\chrome.exe',
  });

  // ── Scene 4: Application Overview (Dashboard) ─────────────────────────────
  {
    const s = await newSceneContext(browser, token, 'scene_04_overview');
    await s.page.goto(`${BASE_URL}/`, { waitUntil: 'networkidle' });
    await s.page.waitForTimeout(4000);
    // Gentle scroll down and back up to showcase charts & recent documents
    await s.page.mouse.move(300, 300, { steps: 15 });
    await s.page.waitForTimeout(2500);
    await s.page.evaluate(() => window.scrollTo({ top: 380, behavior: 'smooth' }));
    await s.page.waitForTimeout(4500);
    await s.page.evaluate(() => window.scrollTo({ top: 0, behavior: 'smooth' }));
    await s.page.waitForTimeout(3000);
    // Briefly open Analytics view (operational stats — NOT Quality/Evaluation /lab!)
    const navAnalytics = s.page.getByRole('link', { name: 'Analytics' });
    await smoothClick(s.page, navAnalytics, 4500);
    await s.page.evaluate(() => window.scrollTo({ top: 300, behavior: 'smooth' }));
    await s.page.waitForTimeout(4000);
    await s.page.evaluate(() => window.scrollTo({ top: 0, behavior: 'smooth' }));
    await s.page.waitForTimeout(1500);
    await s.finish();
  }

  // ── Scene 5: Complete Invoice Pipeline ────────────────────────────────────
  let atlasDocId = '';
  {
    const s = await newSceneContext(browser, token, 'scene_05_invoice_pipeline');
    await s.page.goto(`${BASE_URL}/documents`, { waitUntil: 'networkidle' });
    await s.page.waitForTimeout(1500);

    // Open Upload modal
    await smoothClick(s.page, s.page.getByRole('button', { name: /Upload/i }).first(), 900);
    const dialog = s.page.getByRole('dialog');
    const fileInput = dialog.locator('input[type=file]');
    await fileInput.setInputFiles(path.join(DOCS_DIR, 'invoice_atlas_cloud.pdf'));
    await s.page.waitForTimeout(1200);
    // Select full AI mode
    await dialog.locator('select').selectOption('full');
    await s.page.waitForTimeout(700);
    await dialog.getByRole('checkbox').check();
    await s.page.waitForTimeout(600);
    await dialog.locator('input[placeholder]').fill('demo-video');
    await s.page.waitForTimeout(700);

    // Intercept batch response to know exact doc ID
    const [batchRes] = await Promise.all([
      s.page.waitForResponse(r => r.url().includes('/api/batches') && r.request().method() === 'POST'),
      smoothClick(s.page, dialog.getByRole('button', { name: /Upload \(1\)/i }), 1200),
    ]);
    const batchData = await batchRes.json();
    atlasDocId = batchData.documents[0].id;
    await s.page.waitForTimeout(2000);

    // Navigate to Batches and wait for real processing completion
    await smoothClick(s.page, dialog.getByRole('link', { name: /View batch progress/i }), 2500);
    console.log(`Waiting for invoice_atlas_cloud.pdf (${atlasDocId}) to finish processing...`);
    await waitForDocReady(token, atlasDocId, 120000);
    await s.page.waitForTimeout(2500);

    // Open the processed invoice in Review Studio
    await s.page.goto(`${BASE_URL}/review/${atlasDocId}`, { waitUntil: 'networkidle' });
    await s.page.waitForTimeout(3500);

    // Click Source on Total field to highlight bounding box
    const totalSource = s.page.locator('.field').filter({ has: s.page.getByLabel('Total', { exact: true }) }).getByRole('button', { name: /Source/i }).first();
    if (await totalSource.isVisible().catch(() => false)) {
      await smoothClick(s.page, totalSource, 3500);
    }

    // Toggle OCR overlay off and back on
    const ocrBtn = s.page.getByRole('button', { name: /Show OCR boxes/i });
    await smoothClick(s.page, ocrBtn, 1600);
    await smoothClick(s.page, ocrBtn, 2000);

    // Show OCR text tab
    await smoothClick(s.page, s.page.getByRole('button', { name: 'OCR text' }), 3500);

    // Back to Fields tab and Approve
    await smoothClick(s.page, s.page.getByRole('button', { name: 'Fields' }), 1800);
    await s.page.evaluate(() => window.scrollTo({ top: 380, behavior: 'smooth' }));
    await s.page.waitForTimeout(2000);
    const approveBtn = s.page.getByRole('button', { name: 'Approve' });
    if (await approveBtn.isVisible().catch(() => false)) {
      await smoothClick(s.page, approveBtn, 2500);
    }
    await s.page.evaluate(() => window.scrollTo({ top: 0, behavior: 'smooth' }));
    await s.page.waitForTimeout(2500);
    await s.finish();
  }

  // ── Scene 6: Multiple Document Types & Error Handling ─────────────────────
  {
    const s = await newSceneContext(browser, token, 'scene_06_multi_docs');
    await s.page.goto(`${BASE_URL}/batches`, { waitUntil: 'networkidle' });
    await s.page.waitForTimeout(1500);

    await smoothClick(s.page, s.page.getByRole('button', { name: /Upload batch/i }), 900);
    const dialog = s.page.getByRole('dialog');
    const batchFiles = [
      'invoice_scanned_nordic.pdf',
      'receipt_cafe_maroc.png',
      'contract_saas_agreement.pdf',
      'administrative_certificate.pdf',
      'form_access_request.jpg',
      'invoice_multilingual_ar_en.pdf',
      'cv_sample_engineer.pdf',
      'invalid_empty.pdf',
      'invalid_corrupt.png',
      'unsupported_notes.txt',
    ].map(f => path.join(DOCS_DIR, f));

    await dialog.locator('input[type=file]').setInputFiles(batchFiles);
    await s.page.waitForTimeout(1800);
    await dialog.getByRole('checkbox').check();
    await dialog.locator('input[placeholder]').fill('demo-multi');

    const [batchRes] = await Promise.all([
      s.page.waitForResponse(r => r.url().includes('/api/batches') && r.request().method() === 'POST'),
      smoothClick(s.page, dialog.getByRole('button', { name: /Upload \(10\)/i }), 2000),
    ]);
    const batchData = await batchRes.json();
    console.log(`Multi batch: ${batchData.documents.length} accepted, ${batchData.errors.length} rejected`);
    // Pause to clearly show the accepted vs rejected error boxes!
    await s.page.waitForTimeout(6000);

    await smoothClick(s.page, dialog.getByRole('link', { name: /View batch progress/i }), 2000);
    // Wait for all valid docs to finish processing (quick mode by default = super fast!)
    for (const d of batchData.documents) {
      await waitForDocReady(token, d.id, 120000);
    }
    await s.page.waitForTimeout(3500);

    // Showcase a few distinct document types in Review Studio
    const byName = Object.fromEntries(batchData.documents.map(d => [d.name, d.id]));
    for (const sampleName of [
      'contract_saas_agreement.pdf',
      'receipt_cafe_maroc.png',
      'invoice_multilingual_ar_en.pdf',
    ]) {
      if (byName[sampleName]) {
        await s.page.goto(`${BASE_URL}/review/${byName[sampleName]}`, { waitUntil: 'networkidle' });
        await s.page.waitForTimeout(4500);
      }
    }
    await s.finish();
  }

  // ── Scene 8: Document Management & AI Assistant ───────────────────────────
  {
    const s = await newSceneContext(browser, token, 'scene_08_management');
    await s.page.goto(`${BASE_URL}/documents`, { waitUntil: 'networkidle' });
    await s.page.waitForTimeout(2500);

    // Filter by document name
    const searchInput = s.page.getByLabel('Document name');
    await searchInput.fill('atlas');
    await s.page.waitForTimeout(2200);
    await searchInput.fill('');
    await s.page.waitForTimeout(1500);

    // Filter by type: invoice
    await s.page.getByLabel('Type', { exact: true }).selectOption('invoice');
    await s.page.waitForTimeout(2200);
    await s.page.getByLabel('Type', { exact: true }).selectOption('');
    await s.page.waitForTimeout(1500);

    // Reload browser to demonstrate persistence
    await s.page.reload({ waitUntil: 'networkidle' });
    await s.page.waitForTimeout(2200);

    // Open AI Assistant & ask a real question
    await smoothClick(s.page, s.page.getByRole('link', { name: 'AI assistant' }), 1800);
    const qBox = s.page.locator('textarea').first();
    await qBox.fill('What is the invoice number for Atlas Cloud?');
    await s.page.waitForTimeout(1000);
    await smoothClick(s.page, s.page.getByRole('button', { name: 'Submit' }), 8000);

    // Also show Search tab
    await smoothClick(s.page, s.page.getByRole('button', { name: 'Search', exact: true }), 1000);
    await s.page.locator('textarea').first().fill('INV-2026-408');
    await s.page.waitForTimeout(700);
    await smoothClick(s.page, s.page.getByRole('button', { name: 'Submit' }), 4500);
    await s.finish();
  }

  // ── Scene 9: Backend & REST API (Swagger UI) ──────────────────────────────
  {
    const s = await newSceneContext(browser, token, 'scene_09_api');
    await s.page.goto(`${API_URL}/docs`, { waitUntil: 'networkidle' });
    await s.page.waitForTimeout(3000);
    // Scroll down gently to show grouped endpoints
    await s.page.evaluate(() => window.scrollTo({ top: 450, behavior: 'smooth' }));
    await s.page.waitForTimeout(3000);
    await s.page.evaluate(() => window.scrollTo({ top: 1050, behavior: 'smooth' }));
    await s.page.waitForTimeout(3000);
    // Expand /ready endpoint and execute it!
    const readyOp = s.page.locator('#operations-default-ready_ready_get .opblock-summary');
    if (await readyOp.isVisible().catch(() => false)) {
      await readyOp.scrollIntoViewIfNeeded();
      await smoothClick(s.page, readyOp, 1500);
      await smoothClick(s.page, s.page.locator('#operations-default-ready_ready_get .try-out__btn'), 1000);
      await smoothClick(s.page, s.page.locator('#operations-default-ready_ready_get .execute'), 3500);
    }
    await s.finish();
  }

  // ── Scene 10: Additional Functionalities (Models, Audit, Notifications, Settings) ─
  {
    const s = await newSceneContext(browser, token, 'scene_10_features');
    await s.page.goto(`${BASE_URL}/models`, { waitUntil: 'networkidle' });
    await s.page.waitForTimeout(3500);
    await s.page.evaluate(() => window.scrollTo({ top: 420, behavior: 'smooth' }));
    await s.page.waitForTimeout(3500);
    await s.page.evaluate(() => window.scrollTo({ top: 0, behavior: 'smooth' }));
    await s.page.waitForTimeout(1000);

    // Audit Log
    await smoothClick(s.page, s.page.getByRole('link', { name: 'Audit log' }), 3500);

    // Notifications drawer
    await smoothClick(s.page, s.page.getByRole('button', { name: 'Notifications' }), 3000);
    await s.page.keyboard.press('Escape');
    await s.page.waitForTimeout(900);

    // Settings (theme toggle preview)
    await smoothClick(s.page, s.page.getByRole('link', { name: 'Settings' }), 3000);
    await s.page.waitForTimeout(2000);
    await s.finish();
  }

  await browser.close();
  console.log('All real application scenes recorded successfully!');
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});
