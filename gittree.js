#!/usr/bin/env node
/* git 저장소의 커밋 기록을 탄성 트리 페이지(HTML 한 장)로 만든다. gittree.py와 같은 결과를 내는 Node 판이다.

사용:
    node gittree.js [저장소 경로] [-c 설정.json] [-t 테마] [-o 결과.html] [--title 제목] [--no-code]

모듈로 쓸 때: const {generate} = require('./gittree.js'); generate(root, opts) → {html, commits, areas, theme}
외부 패키지 없이 Node 18 이상의 표준 모듈만 쓴다. git 2.31 이상이 필요하다. */
'use strict';
const {execFileSync} = require('child_process');
const fs = require('fs');
const path = require('path');
const zlib = require('zlib');

const HERE = __dirname;
const DEFAULTS = {
  title: null,              // 없으면 저장소 폴더 이름
  areas: 'auto',            // 'auto' 또는 [{"name":..., "match":[glob...], "angle":도}]
  auto_areas: 6,            // auto일 때 최대 영역 수(나머지는 '기타')
  exclude: [],              // 생성물 경로(glob). 줄 수·방향 계산에서 빠지고 코드도 넣지 않는다
  size_file: null,          // 커밋마다 크기를 기록할 파일(예: dist/index.html)
  reconstructed: [],        // 원본이 없어 재구성한 버전 태그
  kind_override: {},        // 태그 → major/minor/patch (번호 규칙과 다른 경우)
  docs_prefix: 'docs',      // 태그 없는 커밋 중 이 접두어로 시작하면 문서 커밋
  max_diff: 400000,         // 한 커밋에서 파일 하나의 바뀐 양이 이보다 크면 코드를 넣지 않는다(바이트)
  theme: 'grain-lime',
  tag_pattern: '^v?\\d+(\\.\\d+){0,2}$',   // 버전으로 칠 태그(정규식)
  binary_line_bytes: 40,    // 바이너리 변경은 바뀐 바이트 수 ÷ 이 값을 줄 수로 쳐서 길이·방향에 넣는다
};

const GIT_CFG = ['-c', 'core.quotePath=false', '-c', 'color.ui=never'];
const DIFF_OPTS = ['--diff-merges=first-parent', '--no-renames', '--no-textconv', '--no-ext-diff'];
const TRAILER = /^[A-Za-z][A-Za-z0-9-]*: \S/;
const MERGE_NAME = [/^Merge branch '([^']+)'/u, /^Merge pull request #\d+ from [^/\s]+\/(\S+)/u,
                    /^Merge remote-tracking branch '(?:[^/']+\/)?([^']+)'/u, /^Merge branch (\S+)/u];

class GitError extends Error {}

function git(root, ...args) {
  try {
    return execFileSync('git', [...GIT_CFG, ...args], {cwd: root, maxBuffer: 1 << 30, stdio: ['ignore', 'pipe', 'pipe']});
  } catch (e) {
    throw new GitError(`git ${args[0]} 실패: ${String(e.stderr || e.message).trim()}`);
  }
}
const text = b => b.toString('utf8');

/* Python과 같은 동작을 맞추기 위한 작은 도우미 */
const PY_WS = '\\t\\n\\x0b\\x0c\\r\\x1c-\\x1f \\x85\\xa0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000';
const STRIP = new RegExp(`^[${PY_WS}]+|[${PY_WS}]+$`, 'g');
const pyStrip = s => s.replace(STRIP, '');
const splitlines = s => {   // str.splitlines()
  const out = s.split(/\r\n|[\n\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029]/);
  if (out.length && out[out.length - 1] === '') out.pop();
  return out;
};
const cpLen = s => { let n = 0; for (const _ of s) n++; return n; };   // 코드 포인트 수(Python len)
const roundHalfEven = x => { const f = Math.floor(x), d = x - f; return d > .5 ? f + 1 : d < .5 ? f : (f % 2 ? f + 1 : f); };
function fnmatch(name, pat) {   // fnmatch.fnmatch(POSIX): * ? [seq] [!seq], '/'도 *에 포함
  let re = '', i = 0;
  while (i < pat.length) {
    const c = pat[i++];
    if (c === '*') re += '.*';
    else if (c === '?') re += '.';
    else if (c === '[') {
      let j = i;
      if (pat[j] === '!') j++;
      if (pat[j] === ']') j++;
      while (j < pat.length && pat[j] !== ']') j++;
      if (j >= pat.length) re += '\\[';
      else {
        let stuff = pat.slice(i, j).replace(/\\/g, '\\\\');
        i = j + 1;
        if (stuff[0] === '!') stuff = '^' + stuff.slice(1);
        else if (stuff[0] === '^') stuff = '\\' + stuff;
        re += `[${stuff}]`;
      }
    } else re += c.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&');
  }
  return new RegExp(`^(?:${re})$`, 'su').test(name);
}
const match = (p, globs) => globs.some(g => fnmatch(p, g));
const pyRegex = pat => new RegExp(`^(?:${pat})`, 'u');   // re.match: 앞에서부터

function kindOf(tag, subject, cfg) {
  if (tag != null && Object.prototype.hasOwnProperty.call(cfg.kind_override, tag)) return cfg.kind_override[tag];
  if (!tag) return subject.startsWith(cfg.docs_prefix) ? 'docs' : 'other';
  const parts = tag.replace(/^v+/, '').split('.');
  if (parts.length >= 3 && parts[2] !== '0') return 'patch';
  if (parts.length < 2 || parts[1] === '0') return 'major';
  return 'minor';
}

function fullDiff(root, commit, p) {
  const t = text(git(root, 'show', '--format=', ...DIFF_OPTS, '-U100000', commit, '--', p));
  const out = [];
  let body = false;
  for (const line of t.split('\n')) {
    if (line.startsWith('@@')) { body = true; continue; }
    if (!body || line.startsWith('\\')) continue;
    if (' +-'.includes(line[0] || 'x')) out.push(line);
  }
  return out.join('\n');
}

const loadJson = p => JSON.parse(fs.readFileSync(p, 'utf8'));
const loadTheme = name => loadJson(name.endsWith('.json') ? name : path.join(HERE, 'themes', name + '.json'));

function parsePatch(raw) {   // -U0 패치 → 파일마다 [[옛 시작 줄, 옛 줄 수, [새 줄…]], …] 또는 null(바이너리)
  const secs = [];
  let start = 0;
  while (start <= raw.length) {
    let end = raw.indexOf(10, start);
    if (end < 0) end = raw.length;
    const line = raw.subarray(start, end);
    start = end + 1;
    const has = s => line.length >= s.length && line.subarray(0, s.length).toString('latin1') === s;
    if (has('diff --git ')) secs.push([]);
    else if (!secs.length) continue;
    else if (has('Binary files ') || has('GIT binary patch')) secs[secs.length - 1] = null;
    else if (secs[secs.length - 1] === null) continue;
    else if (has('@@ ')) {
      const old = line.toString('latin1').split(' ')[1].slice(1).split(',');
      secs[secs.length - 1].push([parseInt(old[0], 10), old.length > 1 ? parseInt(old[1], 10) : 1, []]);
    } else if (line[0] === 43 && secs[secs.length - 1].length) {   // 머리글(+++)은 첫 조각 앞에만 있다
      const s = secs[secs.length - 1];
      s[s.length - 1][2].push(line.subarray(1).toString('utf8'));
    }
  }
  return secs;
}

function binaryBlobs(root, commit, want) {   // 경로 → |새 크기 − 옛 크기|
  const raw = text(git(root, 'show', '--format=', '--raw', '--no-abbrev', '-z', ...DIFF_OPTS, commit)).split('\0');
  const size = sha => /^0+$/.test(sha) ? 0 : parseInt(text(git(root, 'cat-file', '-s', sha)), 10);
  const out = {};
  for (let i = 0; i + 1 < raw.length; i += 2) {
    const meta = raw[i], p = raw[i + 1];
    if (!meta.startsWith(':') || !want.has(p)) continue;
    const [, , oldSha, newSha] = meta.slice(1).split(' ');
    out[p] = Math.abs(size(newSha) - size(oldSha));
  }
  return out;
}

function collect(root, cfg) {
  const raw = text(git(root, 'log', '--reverse', '--date-order', '--format=%H%x1f%P%x1f%h%x1f%aI%x1f%s%x1f%b%x1e'));
  const tags = new Map(), vpat = pyRegex(cfg.tag_pattern);
  for (const line of splitlines(text(git(root, 'tag', '--format=%(refname:short)%09%(*objectname)%09%(objectname)')))) {
    const [name, deref, obj] = [...line.split('\t'), '', ''];
    const k = deref || obj;
    if (!tags.has(k)) tags.set(k, []);
    tags.get(k).push(name);
  }
  const vkey = t => (t.match(/\d+/g) || []).map(Number);
  const cmpKey = (a, b) => { const x = vkey(a), y = vkey(b); for (let i = 0; i < Math.min(x.length, y.length); i++) if (x[i] !== y[i]) return x[i] - y[i]; return x.length - y.length; };
  const recs = [];
  for (let rec of raw.replace(/^[\x1e\n]+|[\x1e\n]+$/g, '').split('\x1e')) {
    rec = rec.replace(/^\n+|\n+$/g, '');
    if (rec) recs.push(rec.split('\x1f'));
  }
  const kids = new Map();
  for (const r of recs) if (r[1]) { const p = r[1].split(/\s+/)[0]; kids.set(p, (kids.get(p) || 0) + 1); }
  const state = new Map();
  const commits = [], code = [];
  for (const [full, parents, short, date, subject, body] of recs) {
    const plist = parents ? parents.split(/\s+/).filter(Boolean) : [];
    const p0 = plist[0] || null;
    let st;
    if (p0 !== null && state.has(p0)) {
      kids.set(p0, kids.get(p0) - 1);
      st = kids.get(p0) === 0 ? state.get(p0) : new Map(state.get(p0));
      if (kids.get(p0) === 0) state.delete(p0);
    } else st = new Map();
    const lines = splitlines(body);
    while (lines.length && (!pyStrip(lines[lines.length - 1]) || TRAILER.test(lines[lines.length - 1]))) lines.pop();
    const bullets = [], para = [];
    for (const l of lines) {
      const s = pyStrip(l);
      if (s.startsWith('- ')) bullets.push(s.slice(2));
      else if (s && bullets.length && l.startsWith('  ')) bullets[bullets.length - 1] += ' ' + s;
      else if (s) para.push(s);
    }
    const stat = text(git(root, 'show', '--format=', '--numstat', '-z', ...DIFF_OPTS, full)).split('\0').filter(Boolean);
    const patch = parsePatch(git(root, 'show', '--format=', '-p', '-U0', ...DIFF_OPTS, full));
    const files = [];
    let add = 0, dele = 0;
    const want = new Set(stat.filter(l => l.startsWith('-\t')).map(l => l.split('\t').slice(2).join('\t')));
    const blobs = want.size ? binaryBlobs(root, full, want) : {};
    stat.forEach((l, n) => {
      const parts = l.split('\t'), p = parts.slice(2).join('\t');
      const binary = parts[0] === '-';
      const a = binary ? 0 : parseInt(parts[0], 10), d = parts[1] === '-' ? 0 : parseInt(parts[1], 10);
      const f = {p, a, d};
      const hunks = n < patch.length ? patch[n] : null;
      if (match(p, cfg.exclude)) f.why = 'gen';
      else if (binary || hunks === null) {
        f.why = 'bin';
        if (p in blobs) f.b = Math.max(1, roundHalfEven(blobs[p] / cfg.binary_line_bytes));
        st.set(p, null);
      } else if (hunks.reduce((s, h) => s + h[2].reduce((t, x) => t + cpLen(x), 0), 0) > cfg.max_diff) {
        f.why = 'big';
        st.set(p, null);
      } else {
        const prev = st.has(p) ? st.get(p) : -1;
        let entry;
        if (prev !== null) entry = [prev, hunks];
        else {
          const x = fullDiff(root, full, p);
          entry = Buffer.byteLength(x, 'utf8') <= cfg.max_diff ? [-2, x] : null;
        }
        if (entry === null) { f.why = 'big'; st.set(p, null); }
        else { f.k = code.length; st.set(p, code.length); code.push(entry); }
      }
      files.push(f);
      if (f.why !== 'gen') { add += a; dele += d; }
    });
    state.set(full, st);
    let size = null;
    if (cfg.size_file) { try { size = git(root, 'show', `${full}:${cfg.size_file}`).length; } catch (e) { size = null; } }
    const names = tags.get(full) || [];
    const vers = names.filter(t => vpat.test(t)).sort(cmpKey);
    const tag = vers.length ? vers[vers.length - 1] : null;
    const i = subject.indexOf(': ');
    const title = i >= 0 ? subject.slice(i + 2) : subject;
    commits.push({h: short, full, parents: plist, subject, date, tag, tags: names.filter(t => t !== tag),
                  kind: kindOf(tag, subject, cfg), title, note: para.join(' '), bullets, files, add, del: dele,
                  size, recon: cfg.reconstructed.includes(tag)});
  }
  return [commits, code];
}

function assignLanes(root, commits) {   // 레인 0 = HEAD에서 첫 부모만 따라간 줄기
  const idx = new Map(commits.map((c, i) => [c.full, i]));
  for (const c of commits) c.p = c.parents.filter(p => idx.has(p)).map(p => idx.get(p));
  const heads = new Map();
  for (const line of splitlines(text(git(root, 'for-each-ref', '--format=%(objectname)%09%(refname:short)', 'refs/heads')))) {
    const t = line.indexOf('\t'), sha = line.slice(0, t), name = line.slice(t + 1);
    if (!heads.has(sha)) heads.set(sha, name);
  }
  let cur;
  try { cur = pyStrip(text(git(root, 'rev-parse', '--abbrev-ref', 'HEAD'))); } catch (e) { cur = 'HEAD'; }
  const lane = new Array(commits.length).fill(null), lanes = [{name: cur}];
  const walk = (q, id) => { while (q !== null && lane[q] === null) { lane[q] = id; q = commits[q].p.length ? commits[q].p[0] : null; } };
  walk(commits.length - 1, 0);
  for (let i = commits.length - 1; i >= 0; i--) {   // 최신 병합부터: 바깥 브랜치가 먼저 레인을 얻는다
    if (lane[i] === null) { lanes.push({name: heads.get(commits[i].full) || ''}); walk(i, lanes.length - 1); }
    for (const p of commits[i].p.slice(1)) {
      if (lane[p] !== null) continue;
      let name = '';
      for (const r of MERGE_NAME) { const m = r.exec(commits[i].subject); if (m) { name = m[1]; break; } }
      lanes.push({name: name || heads.get(commits[p].full) || ''});
      walk(p, lanes.length - 1);
    }
  }
  commits.forEach((c, i) => { c.ln = lane[i]; delete c.full; delete c.parents; delete c.subject; });
  return lanes;
}

const amount = f => f.a + f.d + (f.b || 0);
function counter(files, key) {   // collections.Counter: 넣은 순서 유지
  const w = new Map();
  for (const f of files) { const k = key(f.p); w.set(k, (w.get(k) || 0) + amount(f)); }
  return w;
}
const mostCommon = w => [...w.entries()].sort((a, b) => b[1] - a[1]);   // 안정 정렬: 같은 값은 넣은 순서

function autoGroups(files, limit) {   // 바뀐 양의 절반 이상이 한 폴더에 몰리면 그 폴더를 한 단계 더 나눈다(최대 4번)
  const split = new Set();
  const key = p => {
    const parts = p.split('/');
    let k = parts[0];
    for (let j = 1; j < parts.length; j++) {
      if (!split.has(k)) break;
      k = j < parts.length - 1 ? k + '/' + parts[j] : k + '/·';
    }
    return parts.length > 1 || k.includes('/') ? k : '(루트)';
  };
  for (let it = 0; it < 4; it++) {
    const w = counter(files, key);
    let tot = 0; for (const v of w.values()) tot += v;
    tot = tot || 1;
    const mc = mostCommon(w), [top, tw] = mc.length ? mc[0] : ['', 0];
    if (tw / tot < .5 || top.endsWith('/·') || top === '(루트)' || !files.some(f => f.p.startsWith(top + '/'))) break;
    split.add(top);
    const sub = new Map();
    for (const f of files) { const k = key(f.p); sub.set(k, (sub.get(k) || 0) + (k.startsWith(top + '/') ? amount(f) : 0)); }
    if ([...sub.values()].filter(Boolean).length < 2) { split.delete(top); break; }
  }
  const w = counter(files, key);
  let names = mostCommon(w).slice(0, limit).map(e => e[0]);
  const other = w.size > names.length;
  if (other) names = names.slice(0, limit - 1);
  return [names, other, key];
}

function* permutations(arr) {   // itertools.permutations 순서
  if (arr.length <= 1) { yield arr.slice(); return; }
  for (let i = 0; i < arr.length; i++) for (const rest of permutations([...arr.slice(0, i), ...arr.slice(i + 1)])) yield [arr[i], ...rest];
}

function orderByCochange(commits, n, first) {   // 같이 바뀌는 영역끼리 이웃하는 둥근 순서
  const C = Array.from({length: n}, () => new Array(n).fill(0));
  for (const c of commits) {
    const w = new Array(n).fill(0);
    for (const f of c.files) if (f.r >= 0) w[f.r] += amount(f);
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) { C[i][j] += Math.min(w[i], w[j]); C[j][i] = C[i][j]; }
  }
  const rest = [...Array(n).keys()].filter(i => i !== first);
  let best = -1, order = [first, ...rest];
  for (const perm of permutations(rest)) {
    const o = [first, ...perm];
    let score = 0;
    for (let k = 0; k < n; k++) score += C[o[k]][o[(k + 1) % n]];
    if (score > best) { best = score; order = o; }
  }
  return order;
}

function assignAreas(commits, cfg) {   // 파일마다 영역 번호(r), 영역 이름·방향(도)
  const files = commits.flatMap(c => c.files.filter(f => f.why !== 'gen'));
  const auto = cfg.areas === 'auto';
  let areas;
  if (auto) {
    const [names, other, key] = autoGroups(files, cfg.auto_areas);
    areas = names.map(n => ({name: n, test: p => key(p) === n}));
    if (other) areas.push({name: '기타', test: () => true});
  } else {
    areas = cfg.areas.map(a => ({name: a.name, angle: a.angle == null ? null : a.angle, test: p => match(p, a.match)}));
    if (files.some(f => !areas.some(a => a.test(f.p)))) areas.push({name: '기타', test: () => true});
  }
  for (const c of commits) for (const f of c.files) f.r = f.why === 'gen' ? -1 : areas.findIndex(a => a.test(f.p));
  const n = areas.length;
  let angles = areas.map(a => a.angle == null ? null : a.angle);
  if (auto && n > 2 && n <= 8) orderByCochange(commits, n, 0).forEach((i, pos) => { angles[i] = -90 + 360 * pos / n; });
  angles = angles.map((x, i) => x !== null ? x : -90 + 360 * i / n);
  return [areas.map(a => a.name), angles];
}

/* 생성: 저장소 → HTML. opts = {config, theme, title, noCode} */
function generate(root, opts = {}) {
  root = path.resolve(root);
  if (pyStrip(text(git(root, 'rev-parse', '--is-shallow-repository'))) === 'true')
    throw new GitError('얕은 clone이라 기록이 잘려 있다. 전체 기록이 필요하다 '
      + '(GitHub Actions라면 actions/checkout에 fetch-depth: 0, 직접 받았다면 git fetch --unshallow).');
  const cfg = {...DEFAULTS};
  const cpath = opts.config || path.join(root, '.gittree.json');
  if (fs.existsSync(cpath)) Object.assign(cfg, loadJson(cpath));
  const theme = typeof opts.theme === 'object' && opts.theme ? opts.theme : loadTheme(opts.theme || cfg.theme);
  const title = opts.title || cfg.title || path.basename(root);

  let [commits, code] = collect(root, cfg);
  if (opts.noCode) {
    code = null;
    for (const c of commits) for (const f of c.files) if (f.k != null) { delete f.k; f.why = 'off'; }
  }
  const [names, angles] = assignAreas(commits, cfg);
  const lanes = assignLanes(root, commits);
  const data = {meta: {title, areas: names, angles, lanes}, commits};

  const tpl = fs.readFileSync(path.join(HERE, 'template.html'), 'utf8');
  const js = o => JSON.stringify(o).replace(/</g, '\\u003c');
  const fonts = ((theme.fonts || {}).css || []).map(u => `<link rel="stylesheet" href="${u}">`).join('');
  const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
  const put = (s, from, to) => s.split(from).join(to);
  let html = put(put(put(put(tpl, '{{TITLE}}', esc(title)), '<!--FONTS-->', fonts), '/*THEME*/{}', js(theme)), '/*DATA*/{}', js(data));
  if (code === null) html = put(html, '<!--CODE-->', '');
  else {
    const packed = zlib.deflateSync(Buffer.from(JSON.stringify(code), 'utf8'), {level: 9}).toString('base64');
    html = put(html, '<!--CODE-->', `<script type="application/octet-stream" id="code-data">${packed}</script>`);
  }
  return {html, commits: commits.length, areas: names.length, theme};
}

function main(argv) {
  const opts = {}, pos = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '-c' || a === '--config') opts.config = argv[++i];
    else if (a === '-t' || a === '--theme') opts.theme = argv[++i];
    else if (a === '-o' || a === '--out') opts.out = argv[++i];
    else if (a === '--title') opts.title = argv[++i];
    else if (a === '--no-code') opts.noCode = true;
    else if (a === '-h' || a === '--help') { console.log('사용: node gittree.js [저장소] [-c 설정.json] [-t 테마] [-o 결과.html] [--title 제목] [--no-code]'); return 0; }
    else pos.push(a);
  }
  const root = path.resolve(pos[0] || '.');
  let r;
  try { r = generate(root, opts); } catch (e) { console.error('gittree: ' + e.message); return 1; }
  const out = opts.out || path.join(root, 'docs-out', 'gittree.html');
  fs.mkdirSync(path.dirname(path.resolve(out)), {recursive: true});
  fs.writeFileSync(out, r.html, 'utf8');
  if (process.env.GITHUB_OUTPUT) fs.appendFileSync(process.env.GITHUB_OUTPUT, `html=${path.resolve(out)}\ncommits=${r.commits}\n`);
  console.log(out, r.commits, 'commits,', r.areas, 'areas, theme', r.theme.name, `${(fs.statSync(out).size / 1e6).toFixed(2)}MB`);
  return 0;
}

module.exports = {generate, GitError};
if (require.main === module) process.exitCode = main(process.argv.slice(2));
