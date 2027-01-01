// Storms: random typing, runs, reloads, closed pages, dead networks, lost answers and a killed API.
// What the learner saw last must be there after every reload, on the server and in the replay.
import { createRequire } from 'node:module';
import { execSync, spawn } from 'node:child_process';
const require = createRequire(process.env.WEB_DIR + '/package.json');
const { chromium, webkit } = require('@playwright/test');
const [API, WEB, S] = ['http://127.0.0.1:8856', 'http://127.0.0.1:5264', process.env.S];
const psql = (q) => execSync(`/opt/homebrew/opt/postgresql@16/bin/psql -h 127.0.0.1 -p 55432 -U thinktrace -d thinktrace_e2e_9 -XqAt -c "${q}"`).toString().trim();
const mail = ['types', 'plans', 'connects@gmail.com', 'retry', 'demo', 'forgets', 'keyboard'].map((n) => `e2e-${n}${n.includes('@') ? '' : '@example.com'}`);
const STEPS = Number(process.env.STEPS ?? 45), KILLS = process.env.KILLS === '1', kind = process.env.B === 'webkit' ? webkit : chromium;
let down = false;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function restart() {
  if (down) return; down = true;
  for (const pid of execSync('lsof -tiTCP:8856 -sTCP:LISTEN || true').toString().split('\n').filter(Boolean)) process.kill(Number(pid), 'SIGKILL');
  await sleep(2500);
  spawn('bash', [S + '/api9.sh'], { detached: true, stdio: 'ignore' }).unref();
  for (let i = 0; i < 100; i++) { if ((await fetch(API + '/health').catch(() => null))?.ok) break; await sleep(200); }
  down = false;
}
async function storm(n) {
  let seed = 7919 * (n + 1 + Number(process.env.SEED ?? 0)); const rnd = () => (seed = (seed * 48271) % 2147483647) / 2147483647; const pick = (a) => a[Math.floor(rnd() * a.length)];
  const problems = [], counts = {}; const bad = (t) => { problems.push(t); console.log(`storm ${n}: ${t}`); };
  const browser = await kind.launch(process.env.B === 'webkit' ? {} : { channel: 'chrome' }); const context = await browser.newContext({ viewport: { width: 1400, height: 1000 } });
  let mode = 'ok';
  const token = async () => (await (await context.request.get(API + '/api/v1/auth/csrf')).json()).csrf_token;
  psql('delete from rate_limits');
  const login = await context.request.post(API + '/api/v1/auth/login', { data: { email: mail[n % mail.length], password: 'a long practice passphrase' }, headers: { 'X-CSRF-Token': await token(), Origin: WEB } });
  if (!login.ok()) throw new Error('login ' + login.status());
  await context.route('**/api/v1/sessions/*/events', async (route) => {
    if (route.request().method() !== 'POST') return route.continue().catch(() => {});
    counts[mode] = (counts[mode] ?? 0) + 1;
    try {
      if (mode === 'offline') return await route.abort('internetdisconnected');
      if (mode === 'lost answer') { await route.fetch(); return await route.abort('connectionreset'); }
      if (mode === 'broken') return await route.fulfill({ status: 503, headers: { 'access-control-allow-origin': WEB, 'access-control-allow-credentials': 'true' }, json: { error: { code: 'unavailable', message: 'x', retryable: true, request_id: 'x' } } });
      if (mode === 'slow') await sleep(1500);
      return await route.continue();
    } catch { /* the page went away */ }
  });
  let page = await context.newPage();
  await page.goto(WEB + '/practice/pair-sum/setup'); await page.getByRole('button', { name: 'Start the session' }).click(); await page.waitForURL(/\/practice\/session\//);
  const url = page.url(), id = url.split('/').at(-1);
  const editor = () => page.getByRole('textbox', { name: 'Solution in Python' }), notes = () => page.getByRole('textbox', { name: 'Your notes' });
  const code = () => page.evaluate(`[...document.querySelectorAll('.view-line')].sort((a,b)=>parseFloat(a.style.top)-parseFloat(b.style.top)).map(l=>l.textContent.replaceAll('\\u00a0',' ').replace(/\\u200b/g,'').trimEnd()).join('\\n').trimEnd()`);
  const ready = async () => { const again = page.getByRole('button', { name: 'Try again' }); for (let i = 0; i < 150 && !(await page.locator('.view-line').count()); i++) { if (await again.count() && !down) { counts['pressed try again'] = (counts['pressed try again'] ?? 0) + 1; await again.first().click({ timeout: 2000 }).catch(() => {}); } await sleep(300); } await page.locator('.view-line').first().waitFor({ timeout: 40000 }); await notes().waitFor({ timeout: 40000 }); };
  await ready(); let typed = 'def pair_sum(nums: list[int], target: int) -> list[int]:\n    pass', wrote = ''; const start0 = typed;
  const ran = []; let lines = 0, at = 0;
  const state = async () => ({ code: typed.trimEnd(), notes: wrote }); /* what was typed, not what the screen shows */
  const seen = async () => ({ code: await code(), notes: await notes().inputValue() });
  const back = async (what, was) => { await ready().catch(() => bad(`${what}: the room did not open: ` + '')); for (let i = 0; i < 25; i++) { const now = await seen(); if (now.code === was.code && now.notes === was.notes) return; await sleep(200); } const now = await seen(); if (now.code !== was.code) bad(`${what}: CODE LOST\n--was\n${was.code}\n--now\n${now.code}`); if (now.notes !== was.notes) bad(`${what}: NOTES LOST was [${was.notes}] now [${now.notes}]`); };
  for (let step = 0; step < STEPS; step++) {
    const act = pick(['code', 'code', 'code', 'note', 'note', 'run', 'network', 'network', 'reload', 'close', 'clear', ...(KILLS && n === 0 ? ['kill'] : [])]); counts[act] = (counts[act] ?? 0) + 1;
    if (act === 'code') { if (lines > 14) continue; await editor().focus(); await page.keyboard.press('Meta+ArrowDown'); await page.keyboard.type(`\n# ${n} line ${++at}`, { delay: pick([0, 15, 60]) }); typed = typed.trimEnd() + (typed === start0 ? '\n' : '') + `\n# ${n} line ${at}`; lines++; }
    if (act === 'clear') { await editor().focus(); await page.keyboard.press('Meta+a'); await page.keyboard.type(`# begun again ${++at}`); typed = `# begun again ${at}`; lines = 1; }
    if (act === 'note') { await notes().focus(); await page.keyboard.press('Meta+ArrowDown'); await page.keyboard.type(` n${++at}`, { delay: pick([0, 30]) }); wrote += ` n${at}`; }
    if (act === 'run') { const b = page.getByRole('button', { name: 'Run examples' }); if (await b.isEnabled().catch(() => false)) { await b.click(); await sleep(150); ran.push(typed.trimEnd()); /* read after the click: the screen is a frame behind the editor */ if (rnd() < 0.6) await b.waitFor({ timeout: 30000 }).catch(() => {}); } }
    if (act === 'network') mode = pick(['ok', 'offline', 'lost answer', 'broken', 'slow']);
    if (act === 'kill') void restart();
    if (act === 'reload') { const was = await state(); await page.reload().catch(() => {}); await back('reload in mode ' + mode, was); }
    if (act === 'close') { const was = await state(); await page.close({ runBeforeUnload: false }); page = await context.newPage(); await page.goto(url); await back('closed and opened in mode ' + mode, was); }
    await sleep(pick([0, 0, 50, 300, 1200]));
  }
  mode = 'ok'; while (down) await sleep(200);
  const last = await state(); await page.evaluate(`window.dispatchEvent(new Event('online'))`);
  await page.getByRole('button', { name: 'End session' }).click(); const dialog = page.getByRole('dialog'); await dialog.getByRole('button', { name: 'End session' }).click();
  await page.waitForURL(/\/review\//, { timeout: 60000 }).catch(async () => bad('did not end: ' + (await dialog.innerText().catch(() => '')).slice(0, 200)));
  // The server, by a reading of its own
  const seqs = psql(`select seq from session_events where session_id='${id}' order by seq`).split('\n').map(Number);
  if (!seqs.every((s, i) => s === i + 1)) bad('GAPS in the numbers: ' + seqs.join(','));
  const events = (await (await context.request.get(`${API}/api/v1/sessions/${id}/events?limit=500`)).json()).events ?? [];
  if (!events.length) bad('no events read'); const types = {}; for (const e of events) types[e.type] = (types[e.type] ?? 0) + 1;
  let t = -1; for (const e of events) { if (e.t_ms < t) bad(`time goes back at ${e.seq}: ${t} -> ${e.t_ms}`); t = e.t_ms; }
  if (types['session.events_lost']) bad('says something was lost: ' + JSON.stringify(types));
  const s = await (await context.request.get(`${API}/api/v1/sessions/${id}`)).json();
  const saved = (s.resume.code?.source ?? '').trimEnd(); if (saved !== last.code) bad(`THE SERVER HAS OTHER CODE\n--seen\n${last.code}\n--saved\n${saved}`);
  if ((s.resume.notes.notes ?? '') !== last.notes) bad(`THE SERVER HAS OTHER NOTES [${s.resume.notes.notes}] seen [${last.notes}]`);
  const runs = JSON.parse(psql(`select coalesce(json_agg(c.source order by r.t_ms),'[]') from runs r join code_snapshots c on c.session_id=r.session_id and c.revision=r.revision where r.session_id='${id}'`));
  let k = 0; for (const r of runs) { while (k < ran.length && ran[k] !== r.trimEnd()) k++; if (k === ran.length) { bad('a run points at code that was not in the editor when it was started'); break; } k++; }
  await page.getByRole('slider', { name: 'Time in the session' }).press('End').catch(() => bad('no replay'));
  await sleep(500); const shown = await page.getByRole('region', { name: 'Your notes' }).innerText().catch(() => ''); if (last.notes && !shown.includes(last.notes.trim())) bad(`REPLAY shows other notes: ${shown.slice(0, 200)}`);
  const replay = await page.getByRole('group', { name: 'Code, in Python' }).innerText().catch(() => ''); const mine = last.code.split('\n').filter(Boolean).at(-1) ?? ''; if (!replay.replaceAll('\u00a0', ' ').includes(mine)) bad('REPLAY lacks the last line: ' + mine);
  await browser.close(); console.log(`storm ${n}: ${events.length} events, ${runs.length} runs kept of ${ran.length} started, ${JSON.stringify(counts)}; ${problems.length} problems`); return problems.length;
}
const list = (process.env.N ?? '0,1,2,3').split(',').map(Number);
const r = await Promise.all(list.map((n) => storm(n).catch((e) => { console.log(`storm ${n} BROKE ${String(e).slice(0, 600)}`); return 1; })));
console.log('problems in all:', r.reduce((a, b) => a + b, 0)); process.exit(0);
