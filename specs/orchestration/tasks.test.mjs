import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const sourceRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');

function runTaskManager(root, args) {
  return spawnSync('node', [join(root, 'specs/orchestration/tasks.mjs'), ...args], {
    cwd: root,
    encoding: 'utf8',
  });
}

function writeDownstreamTask(root) {
  const backlog = join(root, 'specs/tasks/backlog/DATA-001.md');
  const content = [
    '# DATA-001 · Criar contrato e gerador sintético',
    '',
    '| Campo | Valor |',
    '|---|---|',
    '| Agente | ingestion |',
    '| Issue | #2 |',
    '| Complexidade | padrao |',
    '| Fase | development |',
    '| Etapa final | nenhuma |',
    '| Prioridade | 1 |',
    '| Depende de | PLAN-001 |',
    '| Paralelo com | nenhum |',
    '| Caminhos próprios | src/dataops_ai/adapters/generation/**, scripts/** |',
    '| Altera lockfile | não |',
    '| Executa sozinho | sim |',
    '',
    '## Objetivo',
    '',
    'Criar contratos e geração local.',
    '',
    '## Contexto',
    '',
    'Depende do planejamento fundamental.',
    '',
    '## Escopo',
    '',
    'Inclui contrato e fixtures.',
    '',
    '## Entregáveis',
    '',
    'Código e testes.',
    '',
    '## Critérios de aceitação',
    '',
    '- AC-1 O gerador é determinístico.',
    '',
    '## Validação',
    '',
    'poetry run pytest',
    '',
    '## Relatório de conclusão',
    '',
    'Relatório do executor.',
  ].join('\n');
  writeFileSync(backlog, `${content}\n`, 'utf8');
}

test('validated dependencies are dispatchable without an intermediate PR', () => {
  const root = mkdtempSync(join(tmpdir(), 'dataops-orchestration-'));
  try {
    cpSync(join(sourceRoot, 'specs'), join(root, 'specs'), { recursive: true });
    const report = join(root, 'specs/tasks/reports/PLAN-001/attempt-1.md');
    mkdirSync(dirname(report), { recursive: true });
    writeFileSync(report, '{}\n', 'utf8');

    const syncPlan = runTaskManager(root, ['sync', 'PLAN-001']);
    assert.equal(syncPlan.status, 0, syncPlan.stderr || syncPlan.stdout);

    const stateFile = join(root, 'specs/tasks/state.json');
    const state = JSON.parse(readFileSync(stateFile, 'utf8'));
    const plan = state.tasks['PLAN-001'];
    plan.status = 'validated';
    plan.attempt = 1;
    plan.implementation = { status: 'done', summary: 'fixture', report: 'specs/tasks/reports/PLAN-001/attempt-1.md' };
    plan.validation = { status: 'passed', attempt: 1, summary: 'fixture', report: 'specs/tasks/reports/PLAN-001/attempt-1.md' };
    writeFileSync(stateFile, `${JSON.stringify(state, null, 2)}\n`, 'utf8');

    writeDownstreamTask(root);
    const syncDownstream = runTaskManager(root, ['sync', 'DATA-001']);
    assert.equal(syncDownstream.status, 0, syncDownstream.stderr || syncDownstream.stdout);

    const validation = runTaskManager(root, ['validate']);
    assert.equal(validation.status, 0, validation.stderr || validation.stdout);

    const ready = runTaskManager(root, ['ready', '--json']);
    assert.equal(ready.error, undefined, ready.error?.message);
    assert.equal(ready.status, 0, ready.stderr || ready.stdout);
    assert.ok(ready.stdout, `ready did not return JSON: ${ready.stderr}`);
    const result = JSON.parse(ready.stdout);
    assert.equal(result.foundation_gate, 'concluida');
    assert.deepEqual(result.dispatchable, ['DATA-001']);

    const prematureCompletion = runTaskManager(root, ['set', 'PLAN-001', 'completed']);
    assert.notEqual(prematureCompletion.status, 0);
    assert.match(prematureCompletion.stderr, /--delivery-report/);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});
