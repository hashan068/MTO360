import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';

function run(command, args) {
  const result = spawnSync(command, args, { cwd: process.cwd(), encoding: 'utf8', shell: process.platform === 'win32' });
  if (result.status !== 0) {
    process.stderr.write(result.stdout ?? '');
    process.stderr.write(result.stderr ?? '');
    process.exit(result.status ?? 1);
  }
}

const scratch = mkdtempSync(join(tmpdir(), 'mto360-contracts-'));
const generated = join(scratch, 'schema.d.ts');

try {
  run('python', ['../backend/scripts/export_openapi.py']);
  run('npx', ['openapi-typescript', '../backend/openapi.json', '-o', generated]);

  const normalize = (value) => value.replaceAll('\r\n', '\n');
  const expected = normalize(readFileSync(resolve('src/shared/api/schema.d.ts'), 'utf8'));
  const actual = normalize(readFileSync(generated, 'utf8'));
  if (actual !== expected) {
    console.error('Generated API contracts have drifted. Run npm run contracts:generate and review the change.');
    process.exitCode = 1;
  } else {
    console.log('Generated API contracts match FastAPI OpenAPI.');
  }
} finally {
  rmSync(scratch, { recursive: true, force: true });
}
