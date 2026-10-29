const { app, BrowserWindow } = require('electron');
const path = require('node:path');
const fs = require('node:fs');

const OUT_DIR = path.resolve(__dirname, '../../screenshots');
const ARTIFACT_DIR = '/Users/ritvik/.gemini/antigravity/brain/203d6dad-4f37-4b70-a95d-0f9e958a07a3/screenshots';
fs.mkdirSync(OUT_DIR, { recursive: true });
fs.mkdirSync(ARTIFACT_DIR, { recursive: true });

const sleep = ms => new Promise(r => setTimeout(r, ms));

function saveScreenshot(name, img) {
  const png = img.toPNG();
  fs.writeFileSync(path.join(OUT_DIR, name), png);
  fs.writeFileSync(path.join(ARTIFACT_DIR, name), png);
  console.log(`Saved ${name}`);
}

app.whenReady().then(async () => {
  const win = new BrowserWindow({
    width: 1440,
    height: 960,
    show: false,
    backgroundColor: '#101417',
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: true,
      autoplayPolicy: 'no-user-gesture-required'
    }
  });

  const origin = process.env.ASTROSAGE_ORIGIN || process.argv[2] || 'http://127.0.0.1:8000';
  console.log('Loading app at:', origin);
  await win.loadURL(origin);
  await sleep(2500);

  // Clear previous session so we start fresh at Round 1, Question 1 of 6
  await win.webContents.executeJavaScript(`
    localStorage.clear();
    document.documentElement.setAttribute('data-theme', 'night');
    localStorage.setItem('astrosage-planetarium-theme', 'night');
  `);
  await win.reload();
  await sleep(2500);

  // 1. Welcome Screen (Night Mode default) - fits 100vh
  console.log('Capturing 1: Welcome Screen (Night Mode)...');
  let img = await win.webContents.capturePage();
  saveScreenshot('01_welcome_screen.png', img);

  // 2. Interactive Trivia - Pre-Game Callsign / Name Entry Screen (Empty initial state)
  console.log('Navigating to Interactive Trivia (Registration Screen)...');
  await win.webContents.executeJavaScript(`
    const triviaChoice = Array.from(document.querySelectorAll('.experience-choice')).find(el => el.textContent.includes('trivia') || el.textContent.includes('Trivia'));
    if (triviaChoice) triviaChoice.click();
    else document.querySelector('.experience-choice')?.click();
  `);

  for (let i = 0; i < 50; i++) {
    await sleep(300);
    const hasNameScreen = await win.webContents.executeJavaScript(`
      !!document.querySelector('.name-entry-screen, .name-input-field')
    `).catch(() => false);
    if (hasNameScreen) break;
  }
  await sleep(1500);
  console.log('Capturing 2a: Name Entry Screen (Empty Input Field, No-Scroll)...');
  img = await win.webContents.capturePage();
  saveScreenshot('02a_user_name_entry.png', img);

  // Now enter name "Ritvik" using native value setter for React synthetic events
  console.log('Entering callsign "Ritvik" and submitting...');
  await win.webContents.executeJavaScript(`
    const input = document.querySelector('.name-input-field');
    if (input) {
      const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
      setter.call(input, 'Ritvik');
      input.dispatchEvent(new Event('input', { bubbles: true }));
      const form = document.querySelector('.name-entry-form');
      if (form) form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
    }
  `);

  // Wait for Difficulty Screen to appear
  for (let i = 0; i < 50; i++) {
    await sleep(300);
    const hasSetup = await win.webContents.executeJavaScript(`
      !!document.querySelector('.trivia-setup-screen, .difficulty-grid')
    `).catch(() => false);
    if (hasSetup) break;
  }
  await sleep(1500);
  console.log('Capturing 2b: Decluttered Difficulty Selection (Explorer: Ritvik, 100vh Fit, No-Scroll)...');
  img = await win.webContents.capturePage();
  saveScreenshot('02b_decluttered_difficulty.png', img);

  // 3. Start a Question by selecting a difficulty card (e.g. Astronomer)
  console.log('Selecting difficulty card (Astronomer) to start Question 1...');
  await win.webContents.executeJavaScript(`
    const medCard = Array.from(document.querySelectorAll('.difficulty-card')).find(c => c.textContent.includes('Astronomer'));
    if (medCard) medCard.click();
    else document.querySelector('.difficulty-card')?.click();
  `);

  for (let i = 0; i < 50; i++) {
    await sleep(300);
    const hasQuestion = await win.webContents.executeJavaScript(`
      document.querySelectorAll('.trivia-option').length > 0
    `).catch(() => false);
    if (hasQuestion) break;
  }
  await sleep(1500);
  console.log('Capturing 3: Trivia Question with 10s Timer & HUD Explorer Tag (Ritvik)...');
  img = await win.webContents.capturePage();
  saveScreenshot('03_interactive_trivia_question.png', img);

  // Loop through questions until round completion screen appears
  let foundCU = false;
  let reachedCompletion = false;

  for (let turn = 1; turn <= 12; turn++) {
    console.log(`Checking question/completion on turn ${turn}...`);
    // Check if completion screen already appeared
    const isCompleted = await win.webContents.executeJavaScript(`
      !!document.querySelector('.trivia-completion-screen, .leaderboard-card')
    `).catch(() => false);

    if (isCompleted) {
      console.log('Round complete screen detected!');
      reachedCompletion = true;
      break;
    }

    // Wait for options to render
    for (let i = 0; i < 40; i++) {
      await sleep(250);
      const hasQ = await win.webContents.executeJavaScript(`
        document.querySelectorAll('.trivia-option').length > 0 || !!document.querySelector('.trivia-completion-screen')
      `).catch(() => false);
      if (hasQ) break;
    }

    // Check if current question is CU Astrophysics
    const isCU = await win.webContents.executeJavaScript(`
      document.querySelector('.cu-tag') !== null || (document.querySelector('.meta-cat')?.textContent || '').includes('CU')
    `).catch(() => false);

    if (isCU && !foundCU) {
      foundCU = true;
      console.log('Capturing CU Astrophysics Question...');
      await sleep(1000);
      img = await win.webContents.capturePage();
      saveScreenshot('04_cu_astrophysics_question.png', img);
    }

    // Wait for answer option to be clickable (after reading narration)
    for (let i = 0; i < 60; i++) {
      await sleep(250);
      const canAnswer = await win.webContents.executeJavaScript(`
        document.querySelectorAll('.trivia-option:not(:disabled)').length > 0 || !!document.querySelector('.trivia-completion-screen')
      `).catch(() => false);
      if (canAnswer) break;
    }

    // Answer first option
    await win.webContents.executeJavaScript(`
      const opt = document.querySelector('.trivia-option:not(:disabled)');
      if (opt) opt.click();
    `).catch(() => {});
    await sleep(800);

    // Check if answer triggered round completion
    for (let i = 0; i < 20; i++) {
      await sleep(200);
      const done = await win.webContents.executeJavaScript(`
        !!document.querySelector('.trivia-completion-screen, .leaderboard-card')
      `).catch(() => false);
      if (done) {
        reachedCompletion = true;
        break;
      }
    }
    if (reachedCompletion) break;

    // Advance to next question
    for (let i = 0; i < 30; i++) {
      await sleep(200);
      const clicked = await win.webContents.executeJavaScript(`
        const nextBtn = Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Next question'));
        if (nextBtn) { nextBtn.click(); return true; }
        return false;
      `).catch(() => false);
      if (clicked) break;
    }
    await sleep(1000);
  }

  // Wait on completion screen to ensure animations settle
  await sleep(2500);
  console.log('Capturing 5: Exciting Milestone & Hall of Fame Leaderboard Screen (Ritvik Distinction)...');
  img = await win.webContents.capturePage();
  saveScreenshot('05_round_complete_leaderboard.png', img);

  // 6. Switch to Day Mode
  console.log('Switching to Day Mode...');
  await win.webContents.executeJavaScript(`
    const themeBtn = document.querySelector('.theme-button');
    if (themeBtn) themeBtn.click();
  `).catch(() => {});
  await sleep(1500);
  console.log('Capturing 6: Day Mode...');
  img = await win.webContents.capturePage();
  saveScreenshot('06_trivia_day_mode.png', img);

  // 7. Interactive AI - Visuals Verification (retained as requested)
  console.log('Navigating to Interactive AI to verify image display...');
  await win.webContents.executeJavaScript(`
    const aiNav = Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('Interactive AI'));
    if (aiNav) aiNav.click();
  `).catch(() => {});
  await sleep(2500);
  console.log('Capturing 7: Interactive AI with Observatory Visual...');
  img = await win.webContents.capturePage();
  saveScreenshot('07_interactive_ai_visual.png', img);

  console.log('Screenshots captured successfully!');
  app.quit();
});
