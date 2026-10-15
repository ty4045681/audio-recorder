#!/usr/bin/env node
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(fileURLToPath(new URL('.', import.meta.url)), '..');
const SRC = join(ROOT, 'src');
const SKIP = /(^|\/)(node_modules|\.svelte-kit)(\/|$)/;

const RULES = [
  [/\b(ml|mr|pl|pr|border-l|border-r|rounded-l|rounded-r|rounded-tl|rounded-tr|rounded-bl|rounded-br)-[\w.[\]/]+/g, 'use the logical ms-/me-/ps-/pe-/border-s-/border-e-/rounded-s-/rounded-e- form'],
  [/\b(space-x|divide-x)-[\w.[\]/]+/g, 'use gap- on the flex or grid container'],
  [/\btext-(left|right)\b/g, 'use text-start or text-end'],
  [/\bfloat-(left|right)\b/g, 'use float-start or float-end'],
  [/\b(left|right)-[\w.[\]/]+/g, 'use start-/end- or inset-x- for a symmetric span'],
  [/(margin|padding)-(left|right)\s*:/g, 'use margin-inline-start/end or padding-inline-start/end'],
  [/text-align\s*:\s*(left|right)\b/g, 'use text-align: start or end'],
];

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
  const lines = readFileSync(path, 'utf8').split('\n');
  lines.forEach((line, index) => {
    for (const [pattern, advice] of RULES) {
      pattern.lastIndex = 0;
      const hit = pattern.exec(line);
      if (hit) offenders.push(`${relative(ROOT, path)}:${index + 1}  ${hit[0]}  -> ${advice}`);
    }
  });
}

if (offenders.length) {
  console.error(`check-direction: ${offenders.length} physical-direction utility found\n`);
  console.error(offenders.join('\n'));
  process.exit(1);
}
console.log('check-direction: no physical-direction utilities');
