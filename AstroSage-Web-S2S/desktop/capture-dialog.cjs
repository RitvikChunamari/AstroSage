const { app, BrowserWindow } = require('electron');
const path = require('node:path');
const fs = require('node:fs');

const OUT_DIR = path.resolve(__dirname, '../../screenshots');
const ARTIFACT_DIR = '/Users/ritvik/.gemini/antigravity/brain/203d6dad-4f37-4b70-a95d-0f9e958a07a3/screenshots';

const sleep = ms => new Promise(r => setTimeout(r, ms));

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
  await win.loadURL(origin);
  await sleep(2000);

  // Navigate to trivia
  await win.webContents.executeJavaScript(`
    const triviaChoice = Array.from(document.querySelectorAll('.experience-choice')).find(el => el.textContent.includes('trivia') || el.textContent.includes('Trivia'));
    if (triviaChoice) triviaChoice.click();
    else document.querySelector('.experience-choice')?.click();
  `);
  await sleep(1500);

  // Start Astronomer difficulty
  await win.webContents.executeJavaScript(`
    const medCard = Array.from(document.querySelectorAll('.difficulty-card')).find(c => c.textContent.includes('Astronomer'));
    if (medCard) medCard.click();
    else document.querySelector('.difficulty-card')?.click();
  `);

  for (let i = 0; i < 40; i++) {
    await sleep(250);
    const hasArt = await win.webContents.executeJavaScript(`
      !!document.querySelector('.trivia-art img')
    `).catch(() => false);
    if (hasArt) break;
  }
  await sleep(1500);

  // Click .trivia-art or expand button to open dialog
  console.log('Opening image lightbox dialog...');
  await win.webContents.executeJavaScript(`
    const art = document.querySelector('.trivia-art');
    if (art) art.click();
  `);
  await sleep(1200);

  const img = await win.webContents.capturePage();
  const png = img.toPNG();
  fs.writeFileSync(path.join(OUT_DIR, '07_trivia_expanded_visual.png'), png);
  fs.writeFileSync(path.join(ARTIFACT_DIR, '07_trivia_expanded_visual.png'), png);
  console.log('Saved 07_trivia_expanded_visual.png');

  app.quit();
});
