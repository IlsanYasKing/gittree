# 생성된 HTML의 코드 저장소를 실제 렌더러 JS로 복원해 git 내용과 비교한다
import sys, json, re, subprocess, base64, zlib, os, tempfile
html, repo = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
W = tempfile.mkdtemp(prefix='gittree-verify-')
P = lambda n: os.path.join(W, n)
s = open(html, encoding='utf-8').read()
i = s.index('const DATA=') + len('const DATA='); data, _ = json.JSONDecoder().raw_decode(s[i:])
js = s[s.index('let STORE=null'):s.index('async function openCode')]
store = zlib.decompress(base64.b64decode(re.search(r'id="code-data">([^<]*)<', s).group(1))).decode()
log = subprocess.run(['git', 'log', '--reverse', '--date-order', '--format=%h %P'], cwd=repo, capture_output=True, text=True).stdout.split('\n')
par = {l.split()[0]: (l.split()[1] if len(l.split()) > 1 else None) for l in log if l}
jobs = []
for c in data['commits']:
    for f in c['files']:
        if 'k' in f: jobs.append([f['k'], c['h'], par[c['h']], f['p']])
open(P('store.json'), 'w').write(store); open(P('jobs.json'), 'w').write(json.dumps(jobs))
open(P('run.js'), 'w').write(js.replace('let STORE=null', 'let STORE=require("./store.json")') + '''
const jobs=require("./jobs.json");const out=[];
for(const [k,h,p,path] of jobs){const L=marked(k);out.push([h,p,path,L.filter(l=>l[0]!=='-').map(l=>l.slice(1)),L.filter(l=>l[0]!=='+').map(l=>l.slice(1))])}
require("fs").writeFileSync("res.json",JSON.stringify(out))''')
subprocess.run(['node', 'run.js'], cwd=W, check=True)
def show(rev, path):
    if not rev: return []
    r = subprocess.run(['git', 'show', f'{rev}:{path}'], cwd=repo, capture_output=True)
    if r.returncode: return []
    t = r.stdout.decode('utf-8', 'replace'); t = t[:-1] if t.endswith('\n') else t
    return t.split('\n') if t else []
bad = 0
for h, p, path, new, old in json.load(open(P('res.json'))):
    if new != show(h, path) or old != show(p, path):
        bad += 1
        if bad < 5: print('MISMATCH', h, path, len(new), len(show(h, path)), len(old), len(show(p, path)))
print(html, 'checked', len(jobs), 'files, mismatches', bad)
sys.exit(1 if bad else 0)
