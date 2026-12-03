#!/usr/bin/env node
// Ferramenta de estado da orquestração multiagente. Sem dependências; Node >= 20.
// Vive em specs/orchestration/tasks.mjs e lê specs/orchestration/config.json.
// Uso:
//   validate                         confere estado, backlog e grafo de dependências
//   status [--json]                  agrupa tarefas por estado
//   ready  [--json]                  calcula tarefas prontas e lote paralelo sem conflitos
//   sync   [ID]                      importa metadados do backlog
//   set <ID> <status> [--agent a] [--note n] [--summary s] [--report path]
//                     [--verdict pass|fail --note texto] [--delivery-report path]
//   block <ID> --type t --description d [--proposal p]
//   resolve <ID> --resolution r
// Somente o orquestrador executa comandos mutáveis: sync, set, block e resolve.
import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, '..', '..');
const STATE = join(ROOT, 'specs/tasks/state.json');
const BACKLOG = join(ROOT, 'specs/tasks/backlog');
const ADR_DIR = join(ROOT, 'docs/adr');
const CONFIG_FILE = join(HERE, 'config.json');

const DEFAULTS = {
  agent_prefix: 'app',
  roles: ['backend', 'frontend'],
  phases: ['fundamental', 'development', 'integration', 'validation'],
  complexities: ['simples', 'padrao', 'alta'],
  models: { simples: 'gpt-6-luna', padrao: 'gpt-6.1-sol', alta: 'gpt-6-astra' },
  require_issue: true,
  final_documentation: false,
  foundation_phase: 'fundamental',
  blocker_types: ['contract_change', 'decision_needed', 'dependency', 'environment'],
  id_pattern: '^[A-Z]+-\\d{3}$',
  required_sections: ['Objetivo', 'Contexto', 'Escopo', 'Entregáveis', 'Critérios de aceitação', 'Validação', 'Relatório de conclusão'],
  max_attempts: 3,
  tasks_command: 'node specs/orchestration/tasks.mjs',
};
const CONFIG = { ...DEFAULTS, ...(existsSync(CONFIG_FILE) ? JSON.parse(readFileSync(CONFIG_FILE, 'utf8')) : {}) };

const STATUSES = ['pending', 'ready', 'in_progress', 'review', 'validated', 'completed', 'blocked', 'failed'];
// Projetos antigos podem manter tarefas validation; projetos novos não recebem esse papel.
const LEGACY_VALIDATION = existsSync(join(ROOT, 'specs/agents/validation.md')) ? ['validation'] : [];
const AGENTS = [...new Set(['orchestrator', ...CONFIG.roles, ...LEGACY_VALIDATION])];
const PHASES = CONFIG.phases;
const COMPLEXITIES = CONFIG.complexities;
const MODELS = CONFIG.models;
const FOUNDATION_PHASE = CONFIG.foundation_phase;
const BLOCKER_TYPES = CONFIG.blocker_types;
const REQUIRED_SECTIONS = CONFIG.required_sections;
const ID_RE = new RegExp(CONFIG.id_pattern);
const ISSUE_RE = /^(#\d+|https:\/\/github\.com\/[^/]+\/[^/]+\/issues\/\d+)$/;
const CMD = CONFIG.tasks_command;
const TRANSITIONS = {
  pending: ['ready', 'blocked'],
  ready: ['in_progress', 'blocked', 'pending'],
  in_progress: ['review', 'blocked', 'failed'],
  review: ['validated', 'failed', 'ready'],
  validated: ['completed', 'ready', 'blocked'],
  failed: ['ready', 'blocked'],
  blocked: ['ready', 'pending'],
  completed: ['ready'],
};

const now = () => new Date().toISOString();
const fail = (msg) => { console.error(`erro: ${msg}`); process.exit(1); };
const load = () => JSON.parse(readFileSync(STATE, 'utf8'));
const save = (state) => { state.updated_at = now(); writeFileSync(STATE, JSON.stringify(state, null, 2) + '\n'); };
const rel = (p) => p && (p.startsWith('/') ? p : join(ROOT, p));
const implementationEvidence = (path) => {
  if (!path || !existsSync(rel(path))) return null;
  const content = readFileSync(rel(path), 'utf8');
  const fenced = content.match(/```json\s*([\s\S]*?)\s*```/i);
  try { return JSON.parse(fenced ? fenced[1] : content); } catch { return null; }
};
const deliveryEvidence = (path, id, issue, attempt) => {
  if (!path || !existsSync(rel(path))) return null;
  let evidence;
  try { evidence = JSON.parse(readFileSync(rel(path), 'utf8')); } catch { return null; }
  const sha = (value) => typeof value === 'string' && /^[a-f0-9]{40}$/i.test(value);
  if (evidence.task_id !== id || evidence.issue !== issue || evidence.attempt !== attempt ||
      !/^[\w.-]+\/[\w.-]+$/.test(evidence.repository || '') ||
      !/^[\w./-]+$/.test(evidence.branch || '') || !sha(evidence.branch_sha) ||
      !sha(evidence.pr_head_sha) || evidence.branch_sha !== evidence.pr_head_sha ||
      !sha(evidence.merge_sha) || !sha(evidence.main_sha) ||
      !Number.isInteger(evidence.pr_number) || evidence.pr_number < 1 ||
      evidence.pr_state !== 'MERGED' || evidence.issue_state !== 'CLOSED' ||
      evidence.checks_passed !== true || evidence.review_approved !== true ||
      evidence.files_verified !== true || evidence.branch_removed !== true ||
      !Array.isArray(evidence.files) || !evidence.files.length ||
      evidence.files.some((file) => typeof file !== 'string' || !file.trim()) ||
      !Array.isArray(evidence.commits) || !evidence.commits.includes(evidence.branch_sha) ||
      evidence.commits.some((commit) => !sha(commit)) ||
      !Number.isInteger(evidence.review_comment_id) || evidence.review_comment_id < 1 ||
      !Array.isArray(evidence.commands) || !evidence.commands.length ||
      evidence.commands.some((item) => !item.command || !item.output || item.result !== 'pass')) return null;
  return evidence;
};
const ghApi = (...args) => execFileSync('gh', ['api', ...args], { cwd: ROOT, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] });
const verifyRemoteDelivery = (evidence) => {
  const repo = evidence.repository;
  const issueNumber = Number(evidence.issue.match(/(?:#|\/issues\/)(\d+)$/)?.[1]);
  if (!issueNumber) return false;
  try {
    const origin = execFileSync('git', ['remote', 'get-url', 'origin'], { cwd: ROOT, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }).trim().replace(/\.git$/, '');
    if (origin.match(/github\.com[:/]([\w.-]+\/[\w.-]+)$/)?.[1]?.toLowerCase() !== repo.toLowerCase()) return false;
    const pr = JSON.parse(ghApi(`repos/${repo}/pulls/${evidence.pr_number}`));
    const issue = JSON.parse(ghApi(`repos/${repo}/issues/${issueNumber}`));
    const main = JSON.parse(ghApi(`repos/${repo}/git/ref/heads/main`));
    const files = ghApi(`repos/${repo}/pulls/${evidence.pr_number}/files`, '--paginate', '--jq', '.[] | {filename,status,sha,previous_filename} | @json')
      .trim().split('\n').filter(Boolean).map((line) => JSON.parse(line));
    const commits = ghApi(`repos/${repo}/pulls/${evidence.pr_number}/commits`, '--paginate', '--jq', '.[].sha')
      .trim().split('\n').filter(Boolean);
    const tree = JSON.parse(ghApi(`repos/${repo}/git/trees/${evidence.main_sha}?recursive=1`));
    const treeShas = new Map((tree.tree || []).filter((entry) => entry.type === 'blob').map((entry) => [entry.path, entry.sha]));
    const checksEndpoint = `repos/${repo}/commits/${evidence.branch_sha}/check-runs?per_page=100`;
    const checkCount = Number(ghApi(checksEndpoint, '--jq', '.total_count').trim());
    const checkRuns = ghApi(checksEndpoint, '--paginate', '--jq', '.check_runs[] | @json')
      .trim().split('\n').filter(Boolean).map((line) => JSON.parse(line));
    const statuses = JSON.parse(ghApi(`repos/${repo}/commits/${evidence.branch_sha}/status`));
    const review = JSON.parse(ghApi(`repos/${repo}/issues/comments/${evidence.review_comment_id}`));
    const reviewBody = review.body || '';
    if (pr.number !== evidence.pr_number || pr.merged !== true || pr.state !== 'closed' ||
        !pr.merged_at || pr.head?.sha !== evidence.pr_head_sha || pr.head?.ref !== evidence.branch ||
        pr.base?.ref !== 'main' || pr.merge_commit_sha !== evidence.merge_sha ||
        !new RegExp(`(^|\\D)#${issueNumber}(\\D|$)`).test(pr.body || '') ||
        issue.state !== 'closed' || main.object?.sha !== evidence.main_sha ||
        evidence.main_sha !== evidence.merge_sha ||
        tree.truncated !== false ||
        JSON.stringify(files.map((file) => file.filename).sort()) !== JSON.stringify([...evidence.files].sort()) ||
        JSON.stringify([...commits].sort()) !== JSON.stringify([...evidence.commits].sort()) ||
        !files.every((file) => file.status === 'removed' ? !treeShas.has(file.filename) :
          treeShas.get(file.filename) === file.sha && (file.status !== 'renamed' || !treeShas.has(file.previous_filename))) ||
        !Number.isInteger(checkCount) || checkCount !== checkRuns.length ||
        checkRuns.some((run) => run.conclusion !== 'success') ||
        ((statuses.statuses || []).length > 0 && statuses.state !== 'success') ||
        (statuses.statuses || []).some((status) => status.state !== 'success') ||
        review.issue_url !== `https://api.github.com/repos/${repo}/issues/${evidence.pr_number}` ||
        !reviewBody.includes(`head: ${evidence.branch_sha}`) ||
        !/verdict:\s*approve/i.test(reviewBody) || !/checks:\s*pass/i.test(reviewBody)) return false;
    try {
      ghApi(`repos/${repo}/git/ref/heads/${evidence.branch}`);
      return false;
    } catch (error) {
      return /HTTP 404|Not Found/.test(String(error.stderr || ''));
    }
  } catch { return false; }
};
const dispatchName = (agent) => (agent === 'orchestrator' ? 'orchestrator (sem despacho)' : `${CONFIG.agent_prefix}-${agent}`);

function parseArgs(argv) {
  const pos = [], opts = {};
  for (let i = 0; i < argv.length; i++) {
    if (argv[i].startsWith('--')) {
      const k = argv[i].slice(2);
      const v = argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[++i] : true;
      opts[k] = v;
    } else pos.push(argv[i]);
  }
  return { pos, opts };
}

// ── leitura do backlog ─────────────────────────────────────────────────────────────────────
function parseBacklog(id) {
  const file = join(BACKLOG, `${id}.md`);
  if (!existsSync(file)) return null;
  const text = readFileSync(file, 'utf8');
  const heading = text.match(/^# (\S+) · (.+)$/m);
  const field = (...names) => {
    for (const name of names) {
      const m = text.match(new RegExp(`^\\| ${name} \\| (.*) \\|$`, 'm'));
      if (m) return m[1].trim();
    }
    return null;
  };
  const list = (v) => (!v || /^(none|nenhum)$/i.test(v) ? [] : v.split(',').map((s) => s.trim()).filter(Boolean));
  const owned = [...(field('Caminhos próprios', 'Owned paths') || '').matchAll(/`([^`]+)`/g)].map((m) => m[1]);
  const sections = [...text.matchAll(/^## (.+)$/gm)].map((m) => m[1].trim());
  const finalStageRaw = field('Etapa final', 'Final stage');
  const finalStage = finalStageRaw
    ? ({ nenhuma: 'none', none: 'none', sphinx: 'sphinx', jota: 'jota' }[finalStageRaw.toLowerCase()] ?? finalStageRaw)
    : id.startsWith('JOTA-') ? 'jota' : field('Agente', 'Agent') === 'documentation' ? 'sphinx' : 'none';
  return {
    id: heading?.[1],
    title: heading?.[2]?.trim(),
    agent: field('Agente', 'Agent'),
    issue: field('Issue'),
    complexity: field('Complexidade', 'Complexity'),
    phase: field('Fase', 'Phase'),
    final_stage: finalStage,
    priority: Number(field('Prioridade', 'Priority')),
    depends_on: list(field('Depende de', 'Depends on')),
    parallel_with: list(field('Paralelo com', 'Parallel with')),
    owned_paths: owned,
    touches_lockfile: /^(yes|sim)$/i.test(field('Altera lockfile', 'Touches lockfile') || ''),
    runs_alone: /^(yes|sim)$/i.test(field('Executa sozinho', 'Runs alone') || ''),
    sections,
    spec: `specs/tasks/backlog/${id}.md`,
  };
}
const backlogIds = () => readdirSync(BACKLOG).filter((f) => f.endsWith('.md') && ID_RE.test(f.slice(0, -3))).map((f) => f.slice(0, -3)).sort();

// ── auxiliares do grafo ────────────────────────────────────────────────────────────────────
// Caminhos próprios são globs ou recursos virtuais e entram em conflito por sobreposição.
const norm = (p) => p.replace(/\/\*\*$/, '').replace(/\/\*$/, '');
const overlaps = (a, b) => { const x = norm(a), y = norm(b); return x === y || x.startsWith(y + '/') || y.startsWith(x + '/'); };
const pathConflict = (t1, t2) => t1.owned_paths.some((a) => t2.owned_paths.some((b) => overlaps(a, b)));
const openBlockers = (t) => (t.blockers || []).filter((b) => !b.resolved_at);
const canAdvanceValidated = CONFIG.defer_pr_until_final === true;
const depsDone = (state, t) => t.depends_on.every((d) => {
  const status = state.tasks[d]?.status;
  return status === 'completed' || (canAdvanceValidated && status === 'validated');
});
const unfinishedStartedTask = (state, exceptId = null) => Object.entries(state.tasks)
  .find(([id, task]) => id !== exceptId && task.attempt > 0 && task.status !== 'completed' && !(canAdvanceValidated && task.status === 'validated'));
const foundationComplete = (state) => {
  const tasks = Object.values(state.tasks).filter((t) => t.phase === FOUNDATION_PHASE);
  return tasks.length > 0 && tasks.every((t) => t.status === 'completed' || (canAdvanceValidated && t.status === 'validated'));
};
const phaseGateOpen = (state, t) => t.phase === FOUNDATION_PHASE || foundationComplete(state);
const finalStageFor = (id, task) => id.startsWith('JOTA-') ? 'jota' : task.final_stage ?? (task.agent === 'documentation' ? 'sphinx' : 'none');
const finalOrderOpen = (state, t) => {
  const stage = finalStageFor(t.id, t);
  if (t.phase === FOUNDATION_PHASE && stage !== 'none') return false;
  if (CONFIG.final_documentation && stage === 'none' && Object.entries(state.tasks).some(([id, other]) => id !== t.id && finalStageFor(id, other) !== 'none' && ['in_progress', 'review', 'validated', 'completed'].includes(other.status))) return false;
  if (!CONFIG.final_documentation || t.phase === FOUNDATION_PHASE) return true;
  const tasks = Object.entries(state.tasks).filter(([id, other]) => id !== t.id && other.phase !== FOUNDATION_PHASE);
  if (stage === 'jota') return tasks.every(([id, other]) => other.status === 'completed' || finalStageFor(id, other) === 'jota');
  if (stage === 'sphinx') return tasks.every(([id, other]) => other.status === 'completed' || finalStageFor(id, other) !== 'none');
  return true;
};
const modelFor = (t) => MODELS[t.complexity] ?? null;

function findCycle(tasks) {
  const seen = {}, stack = [];
  const visit = (id) => {
    if (seen[id] === 1) return [...stack.slice(stack.indexOf(id)), id];
    if (seen[id] === 2) return null;
    seen[id] = 1; stack.push(id);
    for (const d of tasks[id]?.depends_on || []) { const c = visit(d); if (c) return c; }
    stack.pop(); seen[id] = 2; return null;
  };
  for (const id of Object.keys(tasks)) { const c = visit(id); if (c) return c; }
  return null;
}

// ── comandos ───────────────────────────────────────────────────────────────────────────────
function validate() {
  const state = load();
  const errors = [], warnings = [];
  const ids = Object.keys(state.tasks);
  const hasExecution = ids.some((id) => state.tasks[id].phase !== FOUNDATION_PHASE);
  const hasFoundation = ids.some((id) => state.tasks[id].phase === FOUNDATION_PHASE);
  if (hasExecution && !hasFoundation) errors.push(`backlog possui execução sem tarefa na fase ${FOUNDATION_PHASE}`);
  if (existsSync(ADR_DIR)) {
    for (const file of readdirSync(ADR_DIR).filter((name) => name.endsWith('.md') && name !== 'README.md')) {
      if (!/^\d{4}-[a-z0-9]+(?:-[a-z0-9]+)*\.md$/.test(file)) errors.push(`ADR com nome inválido "${file}"; use NNNN-descricao-breve.md`);
    }
  }
  for (const id of backlogIds()) if (!state.tasks[id]) errors.push(`${id}: arquivo de backlog não possui entrada no estado; execute ${CMD} sync ${id}`);
  for (const id of ids) {
    const t = state.tasks[id];
    const b = parseBacklog(id);
    if (!ID_RE.test(id)) errors.push(`${id}: ID não corresponde a ${CONFIG.id_pattern}`);
    if (!STATUSES.includes(t.status)) errors.push(`${id}: estado inválido "${t.status}"`);
    if (t.final_stage && !['none', 'sphinx', 'jota'].includes(t.final_stage)) errors.push(`${id}: etapa final inválida "${t.final_stage}"`);
    if (!AGENTS.includes(t.agent)) errors.push(`${id}: agente inválido "${t.agent}"; papéis: ${AGENTS.join(', ')}`);
    if (!PHASES.includes(t.phase)) errors.push(`${id}: fase inválida "${t.phase}"`);
    if (CONFIG.require_issue && !ISSUE_RE.test(t.issue || '')) errors.push(`${id}: Issue obrigatória; use #123 ou URL de issue do GitHub`);
    if (!COMPLEXITIES.includes(t.complexity)) errors.push(`${id}: complexidade inválida "${t.complexity}"; use ${COMPLEXITIES.join(', ')}`);
    for (const d of t.depends_on) if (!state.tasks[d]) errors.push(`${id}: depende da tarefa desconhecida ${d}`);
    if (!b) { errors.push(`${id}: arquivo ausente ${t.spec}`); continue; }
    if (id.startsWith('JOTA-') && b.final_stage !== 'jota') errors.push(`${id}: tarefa JOTA-* exige Etapa final jota`);
    if (t.phase === FOUNDATION_PHASE && finalStageFor(id, t) !== 'none') errors.push(`${id}: etapa final não pode usar fase ${FOUNDATION_PHASE}`);
    if (b.id !== id) errors.push(`${id}: cabeçalho contém "${b.id}"; esperado "# ${id} · <título>"`);
    for (const s of REQUIRED_SECTIONS) if (!b.sections.some((x) => x === s || x.startsWith(`${s} (`))) errors.push(`${id}: seção ausente "## ${s}"`);
    for (const k of ['agent', 'issue', 'complexity', 'phase', 'priority', 'touches_lockfile']) if (b[k] !== t[k]) errors.push(`${id}: ${k} difere entre backlog ${JSON.stringify(b[k])} e estado ${JSON.stringify(t[k])}`);
    if (b.final_stage !== finalStageFor(id, t)) errors.push(`${id}: etapa final difere entre backlog e estado; execute ${CMD} sync ${id}`);
    if (b.runs_alone !== Boolean(t.runs_alone)) errors.push(`${id}: runs_alone difere entre backlog e estado`);
    if (JSON.stringify([...b.depends_on].sort()) !== JSON.stringify([...t.depends_on].sort())) errors.push(`${id}: depends_on difere entre backlog e estado`);
    if (JSON.stringify(b.owned_paths) !== JSON.stringify(t.owned_paths)) errors.push(`${id}: caminhos próprios diferem entre backlog e estado`);
    if (!b.owned_paths.length) warnings.push(`${id}: não possui caminhos próprios e nunca entrará em conflito`);
    for (const p of b.parallel_with) {
      if (!state.tasks[p]) { errors.push(`${id}: Paralelo com referencia tarefa desconhecida ${p}`); continue; }
      const reach = (from, to, seen = new Set()) => from === to || (!seen.has(from) && (seen.add(from), (state.tasks[from]?.depends_on || []).some((d) => reach(d, to, seen))));
      if (reach(id, p) || reach(p, id)) errors.push(`${id}: marcado paralelo a ${p}, mas existe dependência entre elas`);
    }
    if (['ready', 'in_progress', 'review', 'validated', 'completed'].includes(t.status) && !depsDone(state, t)) errors.push(`${id}: estado ${t.status} com dependências incompletas`);
    if (t.phase !== FOUNDATION_PHASE && ['ready', 'in_progress', 'review', 'validated', 'completed'].includes(t.status) && !foundationComplete(state)) errors.push(`${id}: fase fundamental ainda não foi concluída`);
    if (CONFIG.final_documentation && finalStageFor(id, t) !== 'none' && ['in_progress', 'review', 'validated', 'completed'].includes(t.status) && !finalOrderOpen(state, { id, ...t })) errors.push(`${id}: etapa final ativa com tarefas anteriores incompletas`);
    if (t.status === 'review' && !(t.implementation?.report && existsSync(rel(t.implementation.report)))) errors.push(`${id}: em review sem relatório de implementação no disco`);
    if (['validated', 'completed'].includes(t.status)) {
      if (t.validation?.status !== 'passed') errors.push(`${id}: ${t.status} sem conferência aprovada`);
      if (!(t.validation?.report && existsSync(rel(t.validation.report)))) errors.push(`${id}: ${t.status} sem relatório de evidências no disco`);
    }
    if (t.status === 'completed' && !deliveryEvidence(t.delivery?.report, id, t.issue, t.attempt)) errors.push(`${id}: completed sem entrega remota comprovada`);
    if (t.status === 'completed' && openBlockers(t).length) errors.push(`${id}: completed com bloqueio aberto`);
    if (t.status === 'blocked' && openBlockers(t).length === 0) errors.push(`${id}: blocked sem bloqueio aberto`);
    if (t.status === 'pending' && depsDone(state, t) && openBlockers(t).length === 0) warnings.push(`${id}: pending com dependências concluídas; pode virar ready`);
    if (t.status === 'failed' && t.attempt >= CONFIG.max_attempts) warnings.push(`${id}: ${t.attempt} tentativas falharam; registre decision_needed`);
  }
  const cycle = findCycle(state.tasks);
  if (cycle) errors.push(`ciclo de dependências: ${cycle.join(' → ')}`);
  const active = ids.filter((id) => state.tasks[id].status === 'in_progress');
  for (let i = 0; i < active.length; i++) for (let j = i + 1; j < active.length; j++)
    if (pathConflict(state.tasks[active[i]], state.tasks[active[j]])) errors.push(`${active[i]} e ${active[j]} estão em execução com caminhos sobrepostos`);
  if (active.filter((id) => state.tasks[id].touches_lockfile).length > 1) errors.push('mais de uma tarefa em execução altera o lockfile');
  if (active.length > 1 && active.some((id) => state.tasks[id].runs_alone)) errors.push('tarefa exclusiva executa junto com outra tarefa');
  for (const w of warnings) console.log(`aviso: ${w}`);
  for (const e of errors) console.log(`erro: ${e}`);
  console.log(errors.length ? `\n${errors.length} erro(s), ${warnings.length} aviso(s)` : `ok: ${ids.length} tarefa(s) consistente(s), ${warnings.length} aviso(s)`);
  process.exit(errors.length ? 1 : 0);
}

function status(opts) {
  const state = load();
  const rows = Object.entries(state.tasks).map(([id, t]) => ({ id, status: t.status, agent: t.agent, issue: t.issue, complexity: t.complexity, model: modelFor(t), priority: t.priority, attempt: t.attempt, deps: t.depends_on.join(','), blockers: openBlockers(t).length, validation: t.validation?.status, title: t.title }));
  if (opts.json) return console.log(JSON.stringify(rows, null, 2));
  for (const s of STATUSES) {
    const group = rows.filter((r) => r.status === s).sort((a, b) => a.priority - b.priority || a.id.localeCompare(b.id));
    if (!group.length) continue;
    console.log(`\n${s.toUpperCase()} (${group.length})`);
    for (const r of group) console.log(`  ${r.id.padEnd(13)} ${String(r.issue).padEnd(7)} p${r.priority} ${r.agent.padEnd(12)} ${r.complexity}/${r.model} tentativa ${r.attempt}  conferência ${String(r.validation).padEnd(11)} ${r.blockers ? `[${r.blockers} bloqueio] ` : ''}${r.title}`);
  }
  const done = rows.filter((r) => r.status === 'completed').length;
  console.log(`\n${done}/${rows.length} concluída(s) · estado atualizado em ${state.updated_at}`);
}

function ready(opts) {
  const state = load();
  const tasks = Object.entries(state.tasks).map(([id, t]) => ({ id, ...t }));
  const active = tasks.filter((t) => t.status === 'in_progress');
  const unfinishedDelivery = unfinishedStartedTask(state);
  const dispatchable = tasks
    .filter((t) => (!unfinishedDelivery || unfinishedDelivery[0] === t.id) && ['pending', 'ready'].includes(t.status) && depsDone(state, t) && openBlockers(t).length === 0 && phaseGateOpen(state, t) && finalOrderOpen(state, t))
    .sort((a, b) => a.priority - b.priority || a.id.localeCompare(b.id));
  const batch = [];
  let lock = active.some((t) => t.touches_lockfile);
  let alone = active.some((t) => t.runs_alone);
  for (const t of dispatchable) {
    if (alone) break;
    if (t.runs_alone) {
      if (active.length || batch.length) continue;
      batch.push(t); alone = true; break;
    }
    if ([...active, ...batch].some((o) => pathConflict(o, t))) continue;
    if (t.touches_lockfile && lock) continue;
    if (t.touches_lockfile) lock = true;
    batch.push(t);
  }
  const reviewQueue = tasks.filter((t) => t.status === 'review').map((t) => t.id);
  const retry = tasks.filter((t) => t.status === 'failed').map((t) => (t.attempt >= CONFIG.max_attempts ? `${t.id} (tentativa ${t.attempt}: consultar o usuário)` : t.id));
  const blocked = tasks.filter((t) => t.status === 'blocked').map((t) => `${t.id} (${openBlockers(t).map((b) => b.type).join(', ') || `resolvido; execute ${CMD} set ${t.id} ready`})`);
  const out = {
    foundation_gate: foundationComplete(state) ? 'concluida' : 'pendente',
    in_progress: active.map((t) => t.id),
    needs_review: reviewQueue,
    dispatchable: dispatchable.map((t) => t.id),
    parallel_batch: batch.map((t) => ({ id: t.id, agent: t.agent, issue: t.issue, complexity: t.complexity, model: modelFor(t) })),
    deferred_for_conflicts: dispatchable.filter((t) => !batch.includes(t)).map((t) => t.id),
    failed_awaiting_retry_decision: retry,
    blocked,
  };
  if (opts.json) return console.log(JSON.stringify(out, null, 2));
  for (const [k, v] of Object.entries(out)) {
    if (!Array.isArray(v)) { console.log(`${k.replace(/_/g, ' ')}: ${v}`); continue; }
    console.log(`${k.replace(/_/g, ' ')}: ${v.length ? v.map((x) => (typeof x === 'string' ? x : `${x.id} → ${dispatchName(x.agent)} [${x.model}]`)).join(', ') : '-'}`);
  }
}

function sync(id) {
  const state = load();
  for (const tid of id ? [id] : backlogIds()) {
    const b = parseBacklog(tid);
    if (!b) fail(`arquivo de backlog inexistente para ${tid}`);
    const prev = state.tasks[tid];
    state.tasks[tid] = {
      title: b.title, agent: b.agent, issue: b.issue, complexity: b.complexity, phase: b.phase, final_stage: b.final_stage, priority: b.priority, depends_on: b.depends_on,
      owned_paths: b.owned_paths, touches_lockfile: b.touches_lockfile, runs_alone: b.runs_alone, spec: b.spec,
      status: prev?.status ?? 'pending', attempt: prev?.attempt ?? 0, updated_at: prev?.updated_at ?? now(),
      implementation: prev?.implementation ?? { status: 'not_started', summary: null, report: null },
      validation: prev?.validation ?? { status: 'not_started', attempt: 0, summary: null, report: null },
      delivery: prev?.delivery ?? { status: 'pending', report: null },
      blockers: prev?.blockers ?? [], notes: prev?.notes ?? [],
    };
    if (!prev) state.log.push({ at: now(), task: tid, from: null, to: 'pending', note: 'adicionada a partir do backlog' });
  }
  save(state);
  console.log(`sincronizado: ${id ?? 'todas as tarefas'}`);
}

function set(id, to, opts) {
  const state = load();
  const t = state.tasks[id];
  if (!t) fail(`tarefa desconhecida ${id}`);
  if (!STATUSES.includes(to)) fail(`estado desconhecido ${to}`);
  if (t.phase !== FOUNDATION_PHASE && ['ready', 'in_progress', 'review', 'validated', 'completed'].includes(to) && !foundationComplete(state)) fail(`${id}: conclua e publique todas as tarefas da fase ${FOUNDATION_PHASE} antes do desenvolvimento`);
  if (to === 'in_progress' && t.status === 'pending' && depsDone(state, t) && openBlockers(t).length === 0) {
    // Promove tarefa pendente com dependências concluídas antes do despacho.
    state.log.push({ at: now(), task: id, from: 'pending', to: 'ready', note: 'promovida automaticamente no despacho' });
    t.status = 'ready';
  }
  if (!TRANSITIONS[t.status].includes(to)) fail(`${id}: transição ${t.status} → ${to} não permitida; opções: ${TRANSITIONS[t.status].join(', ')}`);
  if (['review', 'validated', 'completed'].includes(to) && !finalOrderOpen(state, { id, ...t })) fail(`${id}: documentação/Sphinx e Jota aguardam as etapas anteriores`);
  const stamp = now();
  if (to === 'ready') {
    if (!depsDone(state, t)) fail(`${id}: dependências incompletas: ${t.depends_on.filter((d) => state.tasks[d].status !== 'completed').join(', ')}`);
    if (!finalOrderOpen(state, { id, ...t }) && !(t.status === 'completed' && finalStageFor(id, t) !== 'none')) fail(`${id}: documentação/Sphinx e Jota aguardam as etapas anteriores`);
    if (openBlockers(t).length) fail(`${id}: possui bloqueios abertos`);
    if (t.status === 'completed' && !opts.note) fail(`${id}: reabrir tarefa concluída exige --note`);
    t.delivery = { status: 'pending', report: null };
  }
  if (to === 'in_progress') {
    if (!finalOrderOpen(state, { id, ...t })) fail(`${id}: documentação/Sphinx e Jota aguardam as etapas anteriores`);
    const others = Object.entries(state.tasks).filter(([oid, o]) => oid !== id && o.status === 'in_progress').map(([oid, o]) => ({ id: oid, ...o }));
    const pendingDelivery = unfinishedStartedTask(state, id);
    if (pendingDelivery) fail(`${id}: conclua publicação e entrega de ${pendingDelivery[0]} antes da próxima tarefa`);
    const clash = others.find((o) => pathConflict(o, t));
    if (clash) fail(`${id}: caminhos sobrepostos com ${clash.id} em execução`);
    if (t.touches_lockfile && others.some((o) => o.touches_lockfile)) fail(`${id}: outra tarefa em execução altera o lockfile`);
    if (t.runs_alone && others.length) fail(`${id}: executa sozinho, mas ${others.map((o) => o.id).join(', ')} está em execução`);
    const solo = others.find((o) => o.runs_alone);
    if (solo) fail(`${id}: ${solo.id} executa sozinho e está em andamento`);
    t.attempt += 1;
    t.agent_assigned = opts.agent && opts.agent !== true ? opts.agent : t.agent;
    t.implementation = { status: 'in_progress', summary: null, report: null, started_at: stamp };
  }
  if (to === 'review') {
    if (!opts.report || !existsSync(rel(opts.report))) fail(`${id}: --report <arquivo existente> é obrigatório para entrar em review`);
    t.implementation = { ...t.implementation, status: 'done', report: opts.report, summary: opts.summary ?? t.implementation.summary, finished_at: stamp };
    t.validation = { ...t.validation, status: 'pending' };
  }
  if (to === 'validated' || (t.status === 'review' && to === 'failed')) {
    if (opts['validation-report'] && !LEGACY_VALIDATION.length) fail(`${id}: --validation-report é aceito somente em projetos legados com agente validation`);
    const report = opts['validation-report'] || t.implementation?.report;
    if (!report || !existsSync(rel(report))) fail(`${id}: relatório de evidências inexistente`);
    const verdict = opts.verdict;
    if (to === 'validated' && verdict !== 'pass') fail(`${id}: validação exige --verdict pass`);
    if (to === 'failed' && verdict !== 'fail') fail(`${id}: falha a partir de review exige --verdict fail`);
    if (to === 'validated' && !opts['validation-report']) {
      const evidence = implementationEvidence(report);
      if (!evidence || evidence.status !== 'done' || !Array.isArray(evidence.acceptance) || !evidence.acceptance.length ||
          evidence.acceptance.some((item) => item.met !== true || !item.evidence) ||
          !Array.isArray(evidence.validation) || !evidence.validation.length ||
          evidence.validation.some((item) => item.result !== 'pass' || !item.command) ||
          !Array.isArray(evidence.skipped_checks || []) ||
          (evidence.skipped_checks || []).some((item) => item.mandatory !== false)) {
        fail(`${id}: relatório do executor não comprova critérios e testes obrigatórios; corrija a tarefa`);
      }
    }
    if (to === 'failed' && !opts.note && !opts.summary) fail(`${id}: informe --note ou --summary com o problema encontrado`);
    t.validation = { status: verdict === 'pass' ? 'passed' : 'failed', attempt: (t.validation?.attempt ?? 0) + 1, summary: opts.summary ?? opts.note ?? null, report, source: opts['validation-report'] ? 'legacy' : 'orchestrator', at: stamp };
  } else if (to === 'failed') {
    t.implementation = { ...t.implementation, status: 'failed', report: opts.report ?? t.implementation.report, summary: opts.summary ?? opts.note ?? null, finished_at: stamp };
  }
  if (to === 'completed') {
    if (t.validation?.status !== 'passed') fail(`${id}: implementação ainda não validada`);
    if (openBlockers(t).length) fail(`${id}: possui bloqueios abertos`);
    const report = opts['delivery-report'];
    const evidence = deliveryEvidence(report, id, t.issue, t.attempt);
    if (!evidence || !verifyRemoteDelivery(evidence)) fail(`${id}: --delivery-report não corresponde à PR, Issue, main, arquivos ou branch verificados no GitHub`);
    t.delivery = { status: 'verified', report, at: stamp };
  }
  if (to === 'blocked' && openBlockers(t).length === 0) fail(`${id}: use "block" para registrar o bloqueio`);
  const from = t.status;
  t.status = to;
  t.updated_at = stamp;
  if (opts.note && opts.note !== true) t.notes.push({ at: stamp, note: opts.note });
  state.log.push({ at: stamp, task: id, from, to, note: opts.note && opts.note !== true ? opts.note : null });
  save(state);
  console.log(`${id}: ${from} → ${to}${to === 'in_progress' ? ` (tentativa ${t.attempt})` : ''}`);
}

function block(id, opts) {
  const state = load();
  const t = state.tasks[id];
  if (!t) fail(`tarefa desconhecida ${id}`);
  if (!BLOCKER_TYPES.includes(opts.type)) fail(`--type deve ser um destes: ${BLOCKER_TYPES.join(', ')}`);
  if (!opts.description || opts.description === true) fail('--description é obrigatório');
  const stamp = now();
  t.blockers.push({ id: `${id}-B${t.blockers.length + 1}`, type: opts.type, description: opts.description, proposal: opts.proposal ?? null, opened_at: stamp, resolved_at: null, resolution: null });
  const from = t.status;
  if (TRANSITIONS[from].includes('blocked')) t.status = 'blocked';
  t.updated_at = stamp;
  state.log.push({ at: stamp, task: id, from, to: t.status, note: `bloqueio (${opts.type}): ${opts.description}` });
  save(state);
  console.log(`${id}: bloqueio registrado, estado ${t.status}`);
}

function resolveBlockers(id, opts) {
  const state = load();
  const t = state.tasks[id];
  if (!t) fail(`tarefa desconhecida ${id}`);
  if (!opts.resolution || opts.resolution === true) fail('--resolution é obrigatório');
  const stamp = now();
  const open = openBlockers(t);
  if (!open.length) fail(`${id}: não há bloqueios abertos`);
  for (const b of open) { b.resolved_at = stamp; b.resolution = opts.resolution; }
  state.log.push({ at: stamp, task: id, from: t.status, to: t.status, note: `bloqueios resolvidos: ${opts.resolution}` });
  save(state);
  console.log(`${id}: ${open.length} bloqueio(s) resolvido(s); execute ${CMD} set ${id} ready`);
}

const { pos, opts } = parseArgs(process.argv.slice(2));
const [cmd, a1, a2] = pos;
switch (cmd) {
  case 'validate': validate(); break;
  case 'status': status(opts); break;
  case 'ready': ready(opts); break;
  case 'sync': sync(a1); break;
  case 'set': if (!a1 || !a2) fail('uso: set <ID> <estado> [opções]'); set(a1, a2, opts); break;
  case 'block': if (!a1) fail('uso: block <ID> --type t --description d'); block(a1, opts); break;
  case 'resolve': if (!a1) fail('uso: resolve <ID> --resolution r'); resolveBlockers(a1, opts); break;
  default:
    console.log('comandos: validate | status [--json] | ready [--json] | sync [ID] | set <ID> <estado> [...] | block <ID> ... | resolve <ID> ...');
    process.exit(cmd ? 1 : 0);
}
