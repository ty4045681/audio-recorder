#!/usr/bin/env node
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(fileURLToPath(new URL('.', import.meta.url)), '..');
const SRC = join(ROOT, 'src');
const CATALOGUE = join(SRC, 'lib', 'i18n');
const CJK = /[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\u3000-\u303f\uff00-\uffef]/;
const SKIP = /(^|\/)(node_modules|\.svelte-kit)(\/|$)/;

function walk(dir) {
  return readdirSync(dir).flatMap((entry) => {
    const path = join(dir, entry);
    if (SKIP.test(path)) return [];
    if (statSync(path).isDirectory()) return walk(path);
    return /\.(svelte|ts|js|css|html)$/.test(path) ? [path] : [];
  });
}

const offenders = [];
for (const path of walk(SRC)) {
  if (path.startsWith(CATALOGUE)) continue;
  readFileSync(path, 'utf8')
    .split('\n')
    .forEach((line, index) => {
      const code = line.split('//')[0];
      if (CJK.test(code)) offenders.push(`${relative(ROOT, path)}:${index + 1}  ${line.trim()}`);
    });
}

if (offenders.length) {
  console.error(`check-i18n: ${offenders.length} line(s) hold a Chinese string outside src/lib/i18n/\n`);
  console.error(offenders.join('\n'));
  console.error('\nMove the text into src/lib/i18n/messages/*.ts and read it through t().');
  process.exit(1);
}
console.log('check-i18n: no hardcoded Chinese outside the catalogue');
