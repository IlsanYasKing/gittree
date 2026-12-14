/* CI 점검: 실제 VS Code를 띄워 확장으로 트리를 열고, 노드를 하나 누른 뒤 화면을 캡처한다.
   결과(사진, 오류 목록, 요약 페이지)는 출력 폴더에 남는다.

   사용: xvfb-run -a node ci/shot.js <열 저장소> <출력 폴더> */
'use strict';
const fs = require('fs');
const os = require('os');
const path = require('path');
const {_electron} = require('playwright-core');
const {downloadAndUnzipVSCode} = require('@vscode/test-electron');

const [repo, out] = process.argv.slice(2).map(p => path.resolve(p));
const ext = path.resolve(__dirname, '..');
fs.mkdirSync(out, {recursive: true});
const sleep = ms => new Promise(r => setTimeout(r, ms));
const result = {when: new Date().toISOString(), repo: path.basename(repo), steps: [], errors: [], ok: false};
const step = (name, ok, note = '') => { result.steps.push({name, ok, note}); console.log(`${ok ? '✓' : '✗'} ${name}${note ? ' — ' + note : ''}`); };

async function findTree(win, ms) {
  const end = Date.now() + ms;
  while (Date.now() < end) {
    for (const f of win.frames()) {
      try { if (await f.evaluate(() => typeof window.gittree === 'object' && window.gittree.nodes().length > 0)) return f; } catch (e) { /* 아직 준비 중 */ }
    }
    await sleep(500);
  }
  return null;
}

async function main() {
  const exe = await downloadAndUnzipVSCode('stable');
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'gittree-vsc-'));
  fs.mkdirSync(path.join(tmp, 'user', 'User'), {recursive: true});
  fs.writeFileSync(path.join(tmp, 'user', 'User', 'settings.json'), JSON.stringify({   // 캡처에 필요 없는 패널은 닫는다
    'workbench.startupEditor': 'none', 'workbench.secondarySideBar.defaultVisibility': 'hidden',
    'workbench.tips.enabled': false, 'chat.disableAIFeatures': true, 'telemetry.telemetryLevel': 'off'}));
  const app = await _electron.launch({
    executablePath: exe,
    args: [repo, `--extensionDevelopmentPath=${ext}`, `--user-data-dir=${path.join(tmp, 'user')}`,
           `--extensions-dir=${path.join(tmp, 'ext')}`, '--disable-workspace-trust', '--skip-welcome',
           '--skip-release-notes', '--disable-telemetry', '--disable-updates', '--no-sandbox', '--disable-gpu-sandbox'],
  });
  try {
    const win = await app.firstWindow();
    win.on('console', m => { if (m.type() === 'error') result.errors.push(m.text().slice(0, 400)); });
    win.on('pageerror', e => result.errors.push('uncaught: ' + String(e.message).slice(0, 400)));
    await app.evaluate(({BrowserWindow}) => { const w = BrowserWindow.getAllWindows()[0]; w.setSize(1440, 900); w.center(); });
    await win.waitForSelector('.monaco-workbench', {timeout: 60000});
    await sleep(4000);
    step('VS Code 실행', true);

    await win.keyboard.press('F1');
    await win.waitForSelector('.quick-input-widget', {state: 'visible', timeout: 15000});
    await win.keyboard.type('gittree: 커밋 트리 열기');
    await sleep(800);
    await win.keyboard.press('Enter');
    step('명령 실행: gittree: 커밋 트리 열기', true);

    const frame = await findTree(win, 120000);
    step('트리 표시', !!frame, frame ? '' : '120초 안에 웹뷰에 트리가 나타나지 않음');
    if (!frame) { await win.screenshot({path: path.join(out, '1-open.png')}); return; }
    await sleep(2500);
    await win.screenshot({path: path.join(out, '1-open.png')});

    const nodes = await frame.evaluate(() => window.gittree.nodes());
    const box = await frame.evaluate(() => ({w: innerWidth, h: innerHeight}));
    const pick = nodes.filter(n => n.x > 20 && n.y > 20 && n.x < box.w - 20 && n.y < box.h - 20);
    const target = pick.find(n => n.tag) || pick[pick.length - 1];
    if (target) {
      await frame.locator('#cv').click({position: {x: target.x, y: target.y}});
      await sleep(1800);
    }
    const sel = await frame.evaluate(() => window.gittree.selected());
    step('노드 누르기', !!target && sel === target.h, target ? `${target.tag || target.h} → 선택 ${sel || '없음'}` : '화면 안에 노드 없음');
    await win.screenshot({path: path.join(out, '2-card.png')});
    result.nodes = nodes.length;
    result.ok = result.steps.every(s => s.ok);
  } finally {
    await app.close().catch(() => {});
  }
}

function page() {   // 폰에서 보는 요약 페이지
  const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
  const shots = ['1-open.png', '2-card.png'].filter(f => fs.existsSync(path.join(out, f)));
  const sha = (process.env.GITHUB_SHA || '').slice(0, 7);
  return `<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>gittree VS Code 점검</title>
<style>body{margin:0;padding:20px;font:15px/1.55 system-ui,-apple-system,"Apple SD Gothic Neo",sans-serif;background:#0c0d0b;color:#eef6dc}
h1{font-size:20px;margin:0 0 4px}.m{color:#8b927d;font-size:13px;margin:0 0 16px}.s{margin:0;padding:0;list-style:none}.s li{padding:6px 0;border-bottom:1px solid #1f2419}
.ok{color:#c5f23a}.no{color:#ff6b5b}img{width:100%;border:1px solid #2b3121;border-radius:8px;margin:12px 0 4px}pre{white-space:pre-wrap;font-size:12px;color:#b9c2a6;background:#060705;padding:12px;border-radius:8px}
a{color:#c5f23a}</style>
<h1>VS Code 확장 점검 <span class="${result.ok ? 'ok' : 'no'}">${result.ok ? '통과' : '실패'}</span></h1>
<p class="m">${esc(result.when)} · 커밋 ${esc(sha)} · 저장소 ${esc(result.repo)}${result.nodes ? ` · 노드 ${result.nodes}개` : ''}</p>
<ul class="s">${result.steps.map(s => `<li><span class="${s.ok ? 'ok' : 'no'}">${s.ok ? '✓' : '✗'}</span> ${esc(s.name)}${s.note ? ` <span class="m">${esc(s.note)}</span>` : ''}</li>`).join('')}</ul>
${shots.map(f => `<img src="${f}" alt="${f}">`).join('\n')}
<h1 style="margin-top:20px">오류 ${result.errors.length}건</h1>${result.errors.length ? `<pre>${esc(result.errors.join('\n'))}</pre>` : ''}
${fs.existsSync(path.join(out, 'gittree.vsix')) ? '<p><a href="gittree.vsix">gittree.vsix 받기</a> (VS Code: 확장 → … → VSIX에서 설치)</p>' : ''}
</html>`;
}

main().catch(e => { result.errors.push('점검 중단: ' + String(e.stack || e).slice(0, 800)); step('점검 실행', false, e.message.slice(0, 200)); })
  .finally(() => {
    fs.writeFileSync(path.join(out, 'result.json'), JSON.stringify(result, null, 2));
    fs.writeFileSync(path.join(out, 'index.html'), page());
    process.exitCode = result.ok ? 0 : 1;
  });
