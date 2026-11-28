import { existsSync, mkdirSync, writeFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import YAML from 'yaml';

const webRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const specPath = path.resolve(webRoot, '../docs/api/openapi.yaml');
const generatedDir = path.join(webRoot, 'src/api/generated');
const schemaPath = path.join(generatedDir, 'schema.d.ts');
const examplesPath = path.join(webRoot, 'src/mocks/contractExamples.json');

mkdirSync(generatedDir, { recursive: true });

if (!existsSync(specPath)) {
  writeFileSync(
    schemaPath,
    'export interface paths {}\nexport interface components { schemas: Record<string, unknown>; }\nexport type operations = Record<string, never>;\n'
  );
  writeFileSync(examplesPath, '{}');
  console.log('gen:api: docs/api/openapi.yaml no existe; se usan tipos y fixtures manuales de API_CONTRACTS.md.');
  process.exit(0);
}

const binName = process.platform === 'win32' ? 'openapi-typescript.cmd' : 'openapi-typescript';
const cli = path.join(webRoot, 'node_modules', '.bin', binName);
const result = spawnSync(cli, [specPath, '-o', schemaPath], {
  cwd: webRoot,
  shell: process.platform === 'win32',
  encoding: 'utf8'
});

if (result.status !== 0) {
  console.error(result.stderr || result.stdout || 'gen:api: falló la generación de tipos.');
  process.exit(result.status ?? 1);
}

const spec = YAML.parse(await import('node:fs').then((fs) => fs.readFileSync(specPath, 'utf8')));
const examples = {};

for (const [route, methods] of Object.entries(spec.paths ?? {})) {
  for (const [method, operation] of Object.entries(methods ?? {})) {
    if (!['get', 'post', 'patch', 'put', 'delete'].includes(method)) continue;
    const key = `${method.toUpperCase()} ${route}`;
    const found = {};
    const requestExample = operation.requestBody?.content?.['application/json']?.example
      ?? operation.requestBody?.content?.['application/json']?.examples;
    if (requestExample !== undefined) found.request = requestExample;
    for (const [status, response] of Object.entries(operation.responses ?? {})) {
      const content = response?.content?.['application/json'] ?? response?.content?.['application/problem+json'];
      const example = content?.example ?? content?.examples;
      if (example !== undefined) found[status] = example;
    }
    if (Object.keys(found).length > 0) examples[key] = found;
  }
}

writeFileSync(examplesPath, `${JSON.stringify(examples, null, 2)}\n`);
console.log(`gen:api: tipos y ${Object.keys(examples).length} grupos de ejemplos regenerados desde openapi.yaml.`);
