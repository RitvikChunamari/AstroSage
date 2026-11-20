import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const TRIVIA_DIR = path.resolve(__dirname, '../src/trivia');

test('TriviaView splits active question into bounded viewport shell, scrollable stage, and pinned bottom dock', () => {
  const jsx = fs.readFileSync(path.join(TRIVIA_DIR, 'TriviaView.jsx'), 'utf8');
  assert.ok(jsx.includes('app-shell trivia-shell'));
  assert.ok(jsx.includes('is-question-active'));
  assert.ok(jsx.includes('is-stage-scroll'));
  assert.ok(jsx.includes('trivia-question-scroll'));
  assert.ok(jsx.includes('question-stage-grid'));
  assert.ok(jsx.includes('trivia-bottom-dock'));
});

test('trivia.css and index.css constrain viewport height, enable internal scrolling, and protect bottom actions', () => {
  const css = fs.readFileSync(path.join(TRIVIA_DIR, 'trivia.css'), 'utf8');
  const indexCss = fs.readFileSync(path.resolve(TRIVIA_DIR, '../index.css'), 'utf8');

  assert.match(indexCss, /#root\s*\{[^}]*height:\s*100%/);
  assert.match(css, /\.trivia-shell\s*\{[^}]*width:\s*100%/);

  const stageRule = css.match(/\.trivia-play\.is-stage-scroll\s*\{([^}]+)\}/);
  assert.ok(stageRule, 'Expected .trivia-play.is-stage-scroll rule');
  assert.match(stageRule[1], /overflow-y:\s*auto/);

  const qScrollRule = css.match(/\.trivia-question-scroll\s*\{([^}]+)\}/);
  assert.ok(qScrollRule, 'Expected .trivia-question-scroll rule');
  assert.match(qScrollRule[1], /overflow-y:\s*auto/);
  assert.match(qScrollRule[1], /min-height:\s*0/);

  const dockRule = css.match(/\.trivia-bottom-dock\s*\{([^}]+)\}/);
  assert.ok(dockRule, 'Expected .trivia-bottom-dock rule');
  assert.match(dockRule[1], /flex-shrink:\s*0/);

  const compRule = css.match(/\.completion-actions\s*\{([^}]+)\}/);
  assert.ok(compRule, 'Expected .completion-actions rule');
  assert.match(compRule[1], /flex-wrap:\s*wrap/);
});

test('useTrivia waits for question narration playback before opening answering countdown window', () => {
  const hookSrc = fs.readFileSync(path.join(TRIVIA_DIR, 'useTrivia.js'), 'utf8');
  assert.match(hookSrc, /const waitForNarration = data\.read_questions !== false;/);
  assert.match(hookSrc, /phase:\s*waitForNarration \? 'reading' : 'answering'/);
  assert.match(hookSrc, /deadline:\s*waitForNarration \? 0 : performance\.now\(\) \+ sec \* 1000/);
  assert.match(hookSrc, /case 'answer_window':\s*update\(\{\s*phase:\s*'answering'/);
});
