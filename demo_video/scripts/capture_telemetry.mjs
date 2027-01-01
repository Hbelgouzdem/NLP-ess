// Capture crisp 1920x1080 real app screenshots + dynamic Playwright bounding-box telemetry
// for both English and French interactive Remotion compositions.
// Strictly excludes /lab (Quality/Evaluation), /workflows, and /docs (Swagger).

import { chromium } from '../../frontend/node_modules/playwright/index.mjs';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const REPO = path.resolve(ROOT, '..');
const PUB = path.join(ROOT, 'remotion', 'public');
const BASE_URL = 'http://127.0.0.1:5173';
const API_URL = 'http://127.0.0.1:8000';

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
  if (!res.ok) throw new Error(`Login failed: ${res.status}`);
  return (await res.json()).access_token;
}

async function boxOf(locator) {
  try {
    await locator.waitFor({ state: 'visible', timeout: 5000 });
    const b = await locator.boundingBox();
    if (!b) return null;
    return { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height) };
  } catch {
    return null;
  }
}

async function findDocId(token, nameSubstr) {
  const res = await fetch(`${API_URL}/api/documents?limit=50`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  const docs = await res.json();
  const match = docs.find(d => d.name.toLowerCase().includes(nameSubstr.toLowerCase()) && ['review', 'approved'].includes(d.status));
  return match ? match.id : null;
}

async function captureForLang(browser, token, lang, docIds) {
  const shotDir = path.join(PUB, `shots_${lang}`);
  fs.rmSync(shotDir, { recursive: true, force: true });
  fs.mkdirSync(shotDir, { recursive: true });

  const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 } });
  const page = await ctx.newPage();
  await page.addInitScript(({ tok, lng }) => {
    sessionStorage.setItem('docuflow-token', tok);
    localStorage.setItem('docuflow-lang', lng);
    localStorage.setItem('docuflow-theme', 'dark');
  }, { tok: token, lng: lang });

  const telemetry = {};

  // 1. Dashboard Overview
  await page.goto(`${BASE_URL}/`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1800);
  await page.screenshot({ path: path.join(shotDir, 'dashboard.png') });
  telemetry.dashboard = {
    pipeline: await boxOf(page.locator('.operations-band').first()),
    metrics: await boxOf(page.locator('.metrics').first()),
    charts: await boxOf(page.locator('.dashboard-grid').first()),
    uploadBtn: await boxOf(page.locator('.heading-actions button, button.button-primary').first()),
  };

  // 2. Upload Dialog
  await page.goto(`${BASE_URL}/documents`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1000);
  await page.locator('button.button-primary').first().click();
  await page.waitForTimeout(700);
  await page.screenshot({ path: path.join(shotDir, 'upload.png') });
  telemetry.upload = {
    dialog: await boxOf(page.getByRole('dialog').first()),
    dropzone: await boxOf(page.locator('.dropzone').first()),
    modeSelect: await boxOf(page.getByRole('dialog').locator('select').first()),
  };
  await page.keyboard.press('Escape');
  await page.waitForTimeout(400);

  // 3. Batch View (shows real accepted + rejected error handling!)
  await page.goto(`${BASE_URL}/batches`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1500);
  await page.screenshot({ path: path.join(shotDir, 'batches.png') });
  telemetry.batches = {
    firstPanel: await boxOf(page.locator('.panel').first()),
    progress: await boxOf(page.locator('progress').first()),
    errorBox: await boxOf(page.locator('.error-box, [role="alert"]').first()),
  };

  // 4. Review Studio — Atlas Cloud Invoice with Source Evidence highlighted!
  if (docIds.atlas) {
    await page.goto(`${BASE_URL}/review/${docIds.atlas}`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(2200);
    const totalLabel = lang === 'fr' ? 'Total' : 'Total';
    const srcBtn = page.locator('.field').filter({ has: page.getByLabel(totalLabel, { exact: true }) }).locator('.evidence-link').first();
    if (await srcBtn.isVisible().catch(() => false)) {
      await srcBtn.click();
      await page.waitForTimeout(800);
    }
    await page.screenshot({ path: path.join(shotDir, 'review_invoice.png') });
    telemetry.review_invoice = {
      viewer: await boxOf(page.locator('#source-preview').first()),
      focusBox: await boxOf(page.locator('.focus-box').first()),
      fieldsPanel: await boxOf(page.locator('.review-fields').first()),
      totalField: await boxOf(page.locator('.field').filter({ has: page.getByLabel(totalLabel, { exact: true }) }).first()),
      ocrToggle: await boxOf(page.locator('.preview-panel .panel-head button').first()),
    };
  }

  // 5. Multi-document samples: Contract & Multilingual Arabic Invoice
  if (docIds.contract) {
    await page.goto(`${BASE_URL}/review/${docIds.contract}`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(1800);
    await page.screenshot({ path: path.join(shotDir, 'review_contract.png') });
    telemetry.review_contract = {
      viewer: await boxOf(page.locator('#source-preview').first()),
      fieldsPanel: await boxOf(page.locator('.review-fields').first()),
    };
  }
  if (docIds.multilingual) {
    await page.goto(`${BASE_URL}/review/${docIds.multilingual}`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(1800);
    await page.screenshot({ path: path.join(shotDir, 'review_arabic.png') });
    telemetry.review_arabic = {
      viewer: await boxOf(page.locator('#source-preview').first()),
      fieldsPanel: await boxOf(page.locator('.review-fields').first()),
    };
  }

  // 6. Documents list & Filters
  await page.goto(`${BASE_URL}/documents`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1400);
  await page.screenshot({ path: path.join(shotDir, 'documents.png') });
  telemetry.documents = {
    filters: await boxOf(page.locator('.filters').first()),
    table: await boxOf(page.locator('.table-wrap').first()),
  };

  // 7. AI Assistant with a real lexical/hybrid search result
  await page.goto(`${BASE_URL}/assistant`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1000);
  const searchTabName = lang === 'fr' ? 'Recherche' : 'Search';
  await page.getByRole('button', { name: searchTabName, exact: true }).click();
  await page.waitForTimeout(300);
  await page.locator('textarea').first().fill('INV-2026-408');
  await page.locator('button[type="submit"]').click();
  await page.waitForTimeout(2500);
  await page.screenshot({ path: path.join(shotDir, 'assistant.png') });
  telemetry.assistant = {
    queryPanel: await boxOf(page.locator('.panel').first()),
    resultPanel: await boxOf(page.locator('.panel').nth(1)),
    firstHit: await boxOf(page.locator('.hit').first()),
  };

  // 8. Model Center (shows Tesseract, PaddleOCR, LayoutLMv3, Ollama LLM & Embeddings ALL AVAILABLE!)
  await page.goto(`${BASE_URL}/models`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1800);
  await page.screenshot({ path: path.join(shotDir, 'models.png') });
  telemetry.models = {
    modelGrid: await boxOf(page.locator('.model-grid').first()),
    paddleCard: await boxOf(page.locator('.model-grid .panel').nth(1)),
    layoutCard: await boxOf(page.locator('.model-grid .panel').nth(2)),
    ollamaCard: await boxOf(page.locator('.model-grid .panel').nth(3)),
  };

  // 9. Audit Log & Settings
  await page.goto(`${BASE_URL}/logs`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1200);
  await page.screenshot({ path: path.join(shotDir, 'logs.png') });

  await page.goto(`${BASE_URL}/settings`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(1200);
  await page.screenshot({ path: path.join(shotDir, 'settings.png') });
  telemetry.settings = {
    prefs: await boxOf(page.locator('.panel').first()),
    privacy: await boxOf(page.locator('.panel').nth(1)),
  };

  fs.writeFileSync(path.join(PUB, `telemetry_${lang}.json`), JSON.stringify(telemetry, null, 2), 'utf-8');
  await ctx.close();
  console.log(`[${lang}] Captured all 11 real 1080p screenshots + dynamic bounding-box telemetry!`);
}

async function main() {
  const token = await getToken(readEnv());
  const docIds = {
    atlas: await findDocId(token, 'invoice_atlas_cloud'),
    contract: await findDocId(token, 'contract_saas_agreement'),
    multilingual: await findDocId(token, 'invoice_multilingual_ar_en'),
  };
  console.log('Target document IDs:', docIds);

  const browser = await chromium.launch({
    headless: true,
    executablePath: 'C:\\Users\\houss\\AppData\\Local\\ms-playwright\\chromium-1234\\chrome-win64\\chrome.exe',
  });
  await captureForLang(browser, token, 'en', docIds);
  await captureForLang(browser, token, 'fr', docIds);
  await browser.close();
}

main().catch(err => { console.error(err); process.exit(1); });
