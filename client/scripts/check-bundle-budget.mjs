import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import { resolve } from 'node:path';

const limitKb = Number(process.env.MTO360_SHELL_BUDGET_KB ?? 250);
const html = readFileSync(resolve('dist/index.html'), 'utf8');
const match = html.match(/<script[^>]+type="module"[^>]+src="([^"]+)"/)
  ?? html.match(/<script[^>]+src="([^"]+)"[^>]+type="module"/);

if (!match) throw new Error('Could not locate the initial module script in dist/index.html');

const entry = resolve('dist', match[1].replace(/^\//, ''));
const gzipBytes = gzipSync(readFileSync(entry), { level: 9 }).byteLength;
const gzipKb = gzipBytes / 1024;

console.log(`Initial shell: ${gzipKb.toFixed(2)} KiB gzip (budget ${limitKb.toFixed(0)} KiB)`);
if (gzipKb > limitKb) {
  throw new Error(`Initial shell exceeds the ${limitKb} KiB gzip budget by ${(gzipKb - limitKb).toFixed(2)} KiB`);
}
