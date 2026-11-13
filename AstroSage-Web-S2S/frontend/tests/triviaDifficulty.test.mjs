import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { DIFFICULTY_OPTIONS, formatDifficultyLabel, getDifficultyOption } from '../src/trivia/difficultyMeta.js';

test('all 5 difficulty tiers resolve exact titles and points', () => {
  assert.equal(DIFFICULTY_OPTIONS.length, 5);
  assert.equal(formatDifficultyLabel('easy'), 'Stargazer');
  assert.equal(formatDifficultyLabel('medium'), 'Astronomer');
  assert.equal(formatDifficultyLabel('hard'), 'Astrophysicist');
  assert.equal(formatDifficultyLabel('expert'), 'Cosmic Scholar');
  assert.equal(formatDifficultyLabel('all'), 'All Levels');
  assert.equal(getDifficultyOption(undefined).id, 'all');
  assert.equal(getDifficultyOption('expert').pointsLabel, '400 pts');
});

test('frontend trivia UI never exposes backend age calibration labels', () => {
  const uiFiles = ['TriviaView.jsx', 'useTrivia.js', 'difficultyMeta.js'];
  const forbidden = /\b(5\+|13\+|17\+|undergrad|grad students|phd|years old)\b/i;
  for (const name of uiFiles) {
    const content = fs.readFileSync(path.resolve('src/trivia', name), 'utf8');
    assert.equal(forbidden.test(content), false, `${name} must never expose age labels`);
  }
});
