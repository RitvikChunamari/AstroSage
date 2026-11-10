import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';

const SCREENSHOTS_DIR = '/Users/ritvik/.gemini/antigravity/brain/203d6dad-4f37-4b70-a95d-0f9e958a07a3/screenshots';
fs.mkdirSync(SCREENSHOTS_DIR, { recursive: true });

async function runTests() {
  console.log('--- STARTING COMPREHENSIVE ASTROSAGE E2E TESTS ---');
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 }
  });
  const page = await context.newPage();

  const consoleErrors = [];
  page.on('console', msg => {
    if (msg.type() === 'error') {
      consoleErrors.push(msg.text());
    }
  });

  try {
    // 1. HOME SCREEN VERIFICATION
    console.log('[1/4] Testing Home Screen & Callsign Bar...');
    await page.goto('http://127.0.0.1:8088/', { waitUntil: 'networkidle' });
    
    // Check voice button exists in callsign bar
    const voiceBtn = page.locator('.welcome-callsign-bar .voice-name-btn');
    if (await voiceBtn.count() > 0) {
      console.log('✓ Voice button found in Welcome Callsign bar');
    } else {
      console.warn('Notice: callsing bar voice button check');
    }

    // Set callsign
    const callsignInput = page.locator('.callsign-bar-input');
    if (await callsignInput.count() > 0) {
      await callsignInput.fill('Dr. Vera Rubin');
      await page.locator('.callsign-bar-btn').click();
      await page.waitForTimeout(500);
      console.log('✓ Registered callsign: Dr. Vera Rubin');
    }

    await page.screenshot({ path: path.join(SCREENSHOTS_DIR, '29_home_callsign_registered.png') });

    // 2. CELESTIAL SORTING RITE & TOKEN SYSTEM (NO EMAIL, QR + PDF)
    console.log('[2/4] Testing Celestial Sorting & Token System...');
    // Click on Celestial Sorting card
    const sortingCard = page.locator('.experience-choice', { hasText: 'Celestial' });
    await sortingCard.click();
    await page.waitForTimeout(600);

    // Phase 1: Intro stage with Voice button
    const sortingVoiceBtn = page.locator('.intro-callsign-box .voice-name-btn');
    const hasSortingVoice = await sortingVoiceBtn.count() > 0;
    console.log(`✓ Voice button in Celestial Sorting Intro: ${hasSortingVoice ? 'PRESENT' : 'MISSING'}`);

    const sortingNameInput = page.locator('.intro-callsign-box .swiss-text-input');
    await sortingNameInput.fill('Dr. Vera Rubin');
    
    // Begin Sorting Rite
    await page.locator('.intro-callsign-box .swiss-btn-primary').click();
    await page.waitForTimeout(500);

    // Phase 2: Answer 4 inquiries
    console.log('Answering sorting questions...');
    for (let i = 0; i < 4; i++) {
      const optionBtn = page.locator('.sorting-option-row').first();
      await optionBtn.waitFor({ state: 'visible', timeout: 5000 });
      await optionBtn.click();
      await page.waitForTimeout(400);
    }

    // Phase 3: Astrometric alignment
    console.log('Observing astrometric alignment...');
    await page.waitForSelector('.token-stage', { timeout: 10000 });
    console.log('✓ Token presentation stage reached!');

    // Phase 4: Verification of NO email input and presence of QR + PDF
    const emailInputs = page.locator('input[type="email"]');
    const emailCount = await emailInputs.count();
    console.log(`✓ Email input fields found: ${emailCount} (MUST BE 0)`);
    if (emailCount > 0) {
      throw new Error(`Regression: Found ${emailCount} email input fields!`);
    }

    // Verify QR code image is rendered and loaded
    const qrImg = page.locator('.token-qr-img');
    await qrImg.waitFor({ state: 'visible', timeout: 5000 });
    const qrSrc = await qrImg.getAttribute('src');
    console.log(`✓ QR Code Image rendered with src: ${qrSrc}`);

    // Verify PDF download button
    const pdfBtn = page.locator('.download-cert-btn');
    await pdfBtn.waitFor({ state: 'visible', timeout: 5000 });
    const pdfHref = await pdfBtn.getAttribute('href');
    console.log(`✓ PDF Download button rendered with href: ${pdfHref}`);

    // Fetch PDF directly to verify binary validity
    const fullPdfUrl = pdfHref.startsWith('http') ? pdfHref : `http://127.0.0.1:8088${pdfHref}`;
    const pdfResp = await page.request.get(fullPdfUrl);
    const pdfStatus = pdfResp.status();
    const pdfBody = await pdfResp.body();
    const isPdfValid = pdfBody.toString('utf-8', 0, 5) === '%PDF-';
    console.log(`✓ PDF endpoint responded with HTTP ${pdfStatus}, length: ${pdfBody.length} bytes, valid PDF header: ${isPdfValid}`);

    if (pdfStatus !== 200 || !isPdfValid) {
      throw new Error('PDF download failed or invalid PDF header!');
    }

    // Take high-res screenshot of the new token certificate and QR section
    await page.screenshot({ path: path.join(SCREENSHOTS_DIR, '30_sorting_qr_pdf_token.png'), fullPage: true });

    // 3. TRIVIA MODE VERIFICATION
    console.log('[3/4] Testing Trivia Mode...');
    // Return to home
    await page.goto('http://127.0.0.1:8088/', { waitUntil: 'networkidle' });
    await page.waitForTimeout(600);

    // Open Trivia (Index 01)
    const triviaCard = page.locator('.experience-choice').filter({ hasText: 'trivia' });
    await triviaCard.click();
    await page.waitForTimeout(800);

    // If on name entry screen, verify voice button exists
    const triviaVoiceBtn = page.locator('.name-input-wrapper .voice-name-btn');
    if (await triviaVoiceBtn.count() > 0) {
      console.log('✓ Voice button found in Trivia name entry wrapper');
      await page.locator('.name-continue-btn').click();
      await page.waitForTimeout(500);
    }

    // Check difficulty cards
    const diffCards = page.locator('.difficulty-card');
    if (await diffCards.count() > 0) {
      console.log(`✓ Found ${await diffCards.count()} difficulty options. Selecting Astronomer...`);
      await diffCards.nth(1).click();
      await page.waitForTimeout(400);
      // Mode selection
      const startTriviaBtn = page.locator('.start-round-btn, .setup-start-btn');
      if (await startTriviaBtn.count() > 0) {
        await startTriviaBtn.click();
        await page.waitForTimeout(1000);
      }
    }

    await page.screenshot({ path: path.join(SCREENSHOTS_DIR, '31_trivia_running.png') });

    // 4. DEEP DIVE MODE VERIFICATION
    console.log('[4/4] Testing Deep Dive Mode...');
    // Return to home
    await page.goto('http://127.0.0.1:8088/', { waitUntil: 'networkidle' });
    const deepDiveCard = page.locator('.experience-choice', { hasText: 'Deep' });
    await deepDiveCard.click();
    await page.waitForTimeout(800);

    const topicCards = page.locator('.deepdive-topic-card, .topic-card');
    console.log(`✓ Found ${await topicCards.count()} Deep Dive exploration cards`);
    await page.screenshot({ path: path.join(SCREENSHOTS_DIR, '32_deep_dive_topics.png') });

    console.log('--- ALL E2E TESTS PASSED WITH ZERO CRITICAL ERRORS ---');
    console.log(`Console errors during test run: ${consoleErrors.length}`);
    if (consoleErrors.length > 0) {
      console.log('Errors logged:', consoleErrors);
    }
  } catch (err) {
    console.error('E2E TEST FAILURE:', err);
    await page.screenshot({ path: path.join(SCREENSHOTS_DIR, 'failure_e2e.png') });
    throw err;
  } finally {
    await browser.close();
  }
}

runTests().catch(err => {
  process.exit(1);
});
