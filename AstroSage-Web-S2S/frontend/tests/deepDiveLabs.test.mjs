import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import esbuild from 'esbuild';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { DEEP_DIVE_TOPICS } from '../src/deepdive/deepDiveData.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const FRONTEND_DIR = path.resolve(__dirname, '..');
const SRC_DIR = path.join(FRONTEND_DIR, 'src');

function collectJsxFiles(dir) {
  const results = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      results.push(...collectJsxFiles(full));
    } else if (entry.name.endsWith('.jsx')) {
      results.push(full);
    }
  }
  return results;
}

async function loadBundledTopicInteractiveLab() {
  const cacheDir = path.join(FRONTEND_DIR, 'node_modules', '.cache');
  fs.mkdirSync(cacheDir, { recursive: true });
  const outfile = path.join(cacheDir, `topic-lab-${process.pid}-${Date.now()}.mjs`);
  await esbuild.build({
    entryPoints: [path.join(SRC_DIR, 'deepdive', 'TopicInteractiveLab.jsx')],
    outfile,
    bundle: true,
    format: 'esm',
    platform: 'node',
    jsx: 'automatic',
    packages: 'external',
    logLevel: 'silent',
  });
  try {
    const mod = await import(`${pathToFileURL(outfile).href}?t=${Date.now()}`);
    return mod.default;
  } finally {
    fs.rmSync(outfile, { force: true });
  }
}

test('TopicInteractiveLab renders every Deep Dive topic lab cleanly without ReferenceError', async () => {
  const TopicInteractiveLab = await loadBundledTopicInteractiveLab();
  assert.equal(typeof TopicInteractiveLab, 'function');

  for (const topic of DEEP_DIVE_TOPICS) {
    for (const connected of [false, true]) {
      const html = renderToStaticMarkup(
        React.createElement(TopicInteractiveLab, {
          topicId: topic.id,
          connected,
          onAskQuestion: () => {},
        })
      );
      assert.ok(
        html.includes('interactive-lab'),
        `Expected interactive-lab markup for topic "${topic.id}" (connected=${connected})`
      );
    }
  }

  const fallbackHtml = renderToStaticMarkup(
    React.createElement(TopicInteractiveLab, {
      topicId: 'unknown-topic',
      connected: false,
      onAskQuestion: () => {},
    })
  );
  assert.equal(fallbackHtml, '');
});

test('all JSX components across src/ declare every capitalized JSX tag they render', () => {
  const jsxFiles = collectJsxFiles(SRC_DIR);
  assert.ok(jsxFiles.length > 0, 'Expected JSX files under src/');

  const missingByFile = [];

  for (const filePath of jsxFiles) {
    const source = fs.readFileSync(filePath, 'utf8');
    const stripped = source
      .replace(/\/\*[\s\S]*?\*\//g, '')
      .replace(/\/\/.*$/gm, '');

    const tagMatches = [...stripped.matchAll(/<([A-Z][A-Za-z0-9_]*)\b/g)];
    const declared = new Set(['React']);

    for (const m of stripped.matchAll(
      /\b(?:import\s+(?:\*\s+as\s+)?([A-Z][A-Za-z0-9_]*)|(?:function|class|const|let|var)\s+([A-Z][A-Za-z0-9_]*))/g
    )) {
      if (m[1]) declared.add(m[1]);
      if (m[2]) declared.add(m[2]);
    }
    for (const m of stripped.matchAll(/import\s+(?:[A-Za-z0-9_$]+\s*,\s*)?\{([^}]+)\}\s+from\b/g)) {
      for (const item of m[1].split(',')) {
        const aliasMatch = item.trim().match(/(?:\w+\s+as\s+)?([A-Za-z0-9_$]+)/);
        if (aliasMatch?.[1]) declared.add(aliasMatch[1]);
      }
    }

    const undeclared = [...new Set(tagMatches.map((m) => m[1]))].filter((name) => !declared.has(name));
    if (undeclared.length > 0) {
      missingByFile.push(`${path.relative(FRONTEND_DIR, filePath)}: ${undeclared.join(', ')}`);
    }
  }

  assert.deepEqual(missingByFile, []);
});
