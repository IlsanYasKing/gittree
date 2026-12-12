"""git 저장소의 커밋 기록을 탄성 트리 페이지(HTML 한 장)로 만든다.

사용:
    python3 gittree.py [저장소 경로] [-c 설정.json] [-t 테마] [-o 결과.html] [--no-code] [--dev]

- 설정 파일을 지정하지 않으면 저장소 안의 .gittree.json을 찾고, 없으면 기본값을 쓴다.
- 테마는 themes/<이름>.json 또는 JSON 파일 경로. 설정의 "theme"보다 -t가 우선한다.
- 결과 기본 위치는 <저장소>/docs-out/gittree.html (생성물이므로 커밋하지 않는다).

코드 보기용으로 커밋마다 바뀐 조각(-U0, 병합은 첫 부모 기준)만 넣고, 브라우저가 열 때 파일 전체를 복원한다.
코드는 압축해 따로 두므로 처음 열 때 읽는 데이터는 커밋 정보뿐이다.
제외 경로(생성물), 바이너리, 바뀐 양이 max_diff(바이트)를 넘는 파일은 코드를 넣지 않는다.
"""
import argparse, base64, fnmatch, itertools, json, os, re, subprocess, sys, zlib
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULTS = {
    'title': None,              # 없으면 저장소 폴더 이름
    'areas': 'auto',            # 'auto' 또는 [{"name":..., "match":[glob...], "angle":도}]
    'auto_areas': 6,            # auto일 때 최대 영역 수(나머지는 '기타')
    'exclude': [],              # 생성물 경로(glob). 줄 수·방향 계산에서 빠지고 코드도 넣지 않는다
    'size_file': None,          # 커밋마다 크기를 기록할 파일(예: dist/index.html)
    'reconstructed': [],        # 원본이 없어 재구성한 버전 태그
    'kind_override': {},        # 태그 → major/minor/patch (번호 규칙과 다른 경우)
    'docs_prefix': 'docs',      # 태그 없는 커밋 중 이 접두어로 시작하면 문서 커밋
    'max_diff': 400_000,        # 한 커밋에서 파일 하나의 바뀐 양이 이보다 크면 코드를 넣지 않는다(바이트)
    'theme': 'grain-lime',
    'tag_pattern': r'^v?\d+(\.\d+){0,2}$',   # 버전으로 칠 태그(정규식). 나머지 태그는 카드에 이름만 보인다
    'binary_line_bytes': 40,    # 바이너리 변경은 바뀐 바이트 수 ÷ 이 값을 줄 수로 쳐서 길이·방향에 넣는다
}


GIT_CFG = ['-c', 'core.quotePath=false', '-c', 'color.ui=never']   # 한글·공백 경로를 그대로 받는다
TRAILER = re.compile(r'^[A-Za-z][A-Za-z0-9-]*: \S')
DIFF_OPTS = ['--diff-merges=first-parent', '--no-renames', '--no-textconv', '--no-ext-diff']   # 병합 커밋은 첫 부모 기준


def git(root, *args):
    return subprocess.run(['git', *GIT_CFG, *args], cwd=root, capture_output=True, check=True).stdout


def match(path, globs):
    return any(fnmatch.fnmatch(path, g) for g in globs)


def kind_of(tag, subject, cfg):
    if tag in cfg['kind_override']:
        return cfg['kind_override'][tag]
    if not tag:
        return 'docs' if subject.startswith(cfg['docs_prefix']) else 'other'
    parts = tag.lstrip('v').split('.')
    if len(parts) >= 3 and parts[2] != '0':
        return 'patch'
    if parts[1:2] in (['0'], []):
        return 'major'
    return 'minor'


def full_diff(root, commit, path):
    """파일 전체를 문맥으로 둔 diff. 줄마다 첫 글자가 ' ', '+', '-' 중 하나.
    변경 조각을 이어 붙일 수 없을 때(직전 버전이 바이너리이거나 너무 커서 빠진 경우)만 쓴다."""
    text = git(root, 'show', '--format=', *DIFF_OPTS, '-U100000', commit, '--', path).decode('utf-8', 'replace')
    out, body = [], False
    for line in text.split('\n'):
        if line.startswith('@@'):
            body = True
            continue
        if not body or line.startswith('\\'):
            continue
        if line[:1] in (' ', '+', '-'):
            out.append(line)
    return '\n'.join(out)


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def load_theme(name):
    path = name if name.endswith('.json') else os.path.join(HERE, 'themes', name + '.json')
    return load_json(path)


def parse_patch(raw):
    """-U0 패치 → 파일마다 변경 조각 목록 [[옛 시작 줄, 옛 줄 수, [새 줄…]], …] 또는 None(바이너리).
    순서는 --numstat과 같다(경로순)."""
    secs = []
    for line in raw.split(b'\n'):
        if line.startswith(b'diff --git '):
            secs.append([])
        elif not secs:
            continue
        elif line.startswith(b'Binary files ') or line.startswith(b'GIT binary patch'):
            secs[-1] = None
        elif secs[-1] is None:
            continue
        elif line.startswith(b'@@ '):
            old = line.split(b' ')[1][1:].split(b',')
            secs[-1].append([int(old[0]), int(old[1]) if len(old) > 1 else 1, []])
        elif line[:1] == b'+' and secs[-1]:   # 머리글(+++)은 첫 조각 앞에만 있다
            secs[-1][-1][2].append(line[1:].decode('utf-8', 'replace'))
    return secs


def binary_blobs(root, commit, want):
    """바이너리 파일의 바뀐 크기(바이트): 경로 → |새 크기 − 옛 크기| (새로 생기거나 지워지면 그 크기)"""
    raw = git(root, 'show', '--format=', '--raw', '--no-abbrev', '-z', *DIFF_OPTS, commit).decode('utf-8', 'replace').split('\0')
    size = lambda sha: 0 if set(sha) == {'0'} else int(git(root, 'cat-file', '-s', sha))
    out, i = {}, 0
    while i + 1 < len(raw):
        meta, path = raw[i], raw[i + 1]
        i += 2
        if not meta.startswith(':') or path not in want:
            continue
        _, _, old, new, _ = meta[1:].split(' ')
        out[path] = abs(size(new) - size(old))
    return out


def collect(root, cfg):
    """커밋 목록(배치·카드용)과 코드 저장소(코드 보기용)를 따로 만든다.

    코드 저장소 CODE는 항목 목록이다. 커밋마다 바뀐 파일 하나가 항목 하나다.
      [prev, hunks]  첫 부모 쪽에서 같은 경로의 직전 항목(prev, 없으면 -1 = 빈 파일)에 변경 조각을 적용하면 이번 버전
      [-2, x]        이어 붙일 수 없을 때만: 파일 전체 + 줄 표시(' '/'+'/'-')
    파일 전체를 커밋마다 다시 넣지 않으므로, 크기는 바뀐 줄 수에 비례한다."""
    raw = git(root, 'log', '--reverse', '--date-order', '--format=%H%x1f%P%x1f%h%x1f%aI%x1f%s%x1f%b%x1e').decode('utf-8')
    # 태그: 한 커밋에 여러 개일 수 있다. 버전 모양(tag_pattern)인 것 중 가장 높은 것이 그 커밋의 버전이다
    tags, vpat = {}, re.compile(cfg['tag_pattern'])
    for line in git(root, 'tag', '--format=%(refname:short)%09%(*objectname)%09%(objectname)').decode().splitlines():
        name, deref, obj = (line.split('\t') + ['', ''])[:3]
        tags.setdefault(deref or obj, []).append(name)
    vkey = lambda t: tuple(int(x) for x in re.findall(r'\d+', t))
    recs = []
    for rec in raw.strip('\x1e\n').split('\x1e'):
        rec = rec.strip('\n')
        if rec:
            recs.append(rec.split('\x1f'))
    kids = Counter(r[1].split()[0] for r in recs if r[1])   # 첫 부모 기준 자식 수
    state = {}   # 커밋 → {경로: 직전 코드 항목(-1이면 이어 붙일 수 없음)}
    commits, code = [], []
    for full, parents, short, date, subject, body in recs:
        p0 = parents.split()[0] if parents else None
        if p0 in state:
            kids[p0] -= 1
            st = state[p0] if kids[p0] == 0 else dict(state[p0])   # 갈라질 때만 복사한다
            if kids[p0] == 0:
                del state[p0]
        else:
            st = {}
        lines = body.splitlines()
        while lines and (not lines[-1].strip() or TRAILER.match(lines[-1])):   # 끝의 git 트레일러(Co-Authored-By: 등)는 카드에 넣지 않는다
            lines.pop()
        bullets, para = [], []
        for l in lines:
            s = l.strip()
            if s.startswith('- '):
                bullets.append(s[2:])
            elif s and bullets and l.startswith('  '):
                bullets[-1] += ' ' + s
            elif s:
                para.append(s)
        stat = [x for x in git(root, 'show', '--format=', '--numstat', '-z', *DIFF_OPTS, full).decode('utf-8', 'replace').split('\0') if x]
        patch = parse_patch(git(root, 'show', '--format=', '-p', '-U0', *DIFF_OPTS, full))
        files, add, dele = [], 0, 0
        want = {l.split('\t', 2)[2] for l in stat if l.startswith('-\t')}
        blobs = binary_blobs(root, full, want) if want else {}
        for n, l in enumerate(stat):
            a, d, path = l.split('\t', 2)
            binary = a == '-'
            a = 0 if binary else int(a)
            d = 0 if d == '-' else int(d)
            f = {'p': path, 'a': a, 'd': d}
            hunks = patch[n] if n < len(patch) else None
            if match(path, cfg['exclude']):
                f['why'] = 'gen'
            elif binary or hunks is None:
                f['why'] = 'bin'
                if path in blobs:   # 줄 수가 없으므로 바뀐 바이트 수를 줄 수로 환산해 길이·방향에 넣는다
                    f['b'] = max(1, round(blobs[path] / cfg['binary_line_bytes']))
                st[path] = None
            elif sum(len(s) for h in hunks for s in h[2]) > cfg['max_diff']:
                f['why'] = 'big'
                st[path] = None
            else:
                # 경로가 처음이면 빈 파일에서 시작(-1). 직전 버전이 빠져 있으면(None) 파일 전체를 넣는다
                prev = st.get(path, -1)
                if prev is not None:
                    entry = [prev, hunks]
                else:
                    x = full_diff(root, full, path)
                    entry = [-2, x] if len(x.encode('utf-8')) <= cfg['max_diff'] else None
                if entry is None:
                    f['why'] = 'big'
                    st[path] = None
                else:
                    f['k'] = len(code)
                    st[path] = len(code)
                    code.append(entry)
            files.append(f)
            if f.get('why') != 'gen':
                add += a
                dele += d
        state[full] = st
        size = None
        if cfg['size_file']:
            try:
                size = len(git(root, 'show', f"{full}:{cfg['size_file']}"))
            except subprocess.CalledProcessError:
                size = None
        names = tags.get(full, [])
        vers = sorted((t for t in names if vpat.match(t)), key=vkey)
        tag = vers[-1] if vers else None
        title = subject.split(': ', 1)[1] if ': ' in subject else subject
        commits.append({'h': short, 'full': full, 'parents': parents.split(), 'subject': subject, 'date': date, 'tag': tag,
                        'tags': [t for t in names if t != tag], 'kind': kind_of(tag, subject, cfg), 'title': title,
                        'note': ' '.join(para), 'bullets': bullets, 'files': files, 'add': add, 'del': dele,
                        'size': size, 'recon': tag in cfg['reconstructed']})
    return commits, code


MERGE_NAME = [re.compile(p) for p in (r"^Merge branch '([^']+)'", r'^Merge pull request #\d+ from [^/\s]+/(\S+)',
                                       r"^Merge remote-tracking branch '(?:[^/']+/)?([^']+)'", r'^Merge branch (\S+)')]


def assign_lanes(root, commits):
    """브랜치(레인) 나누기. 레인 0은 HEAD에서 첫 부모만 따라간 줄기다.
    병합 커밋의 둘째 이후 부모에서 첫 부모를 따라 거슬러 올라가며, 아직 레인이 없는 커밋들이 새 레인 하나가 된다.
    레인 이름은 병합 커밋 제목(Merge branch 'x', Merge pull request #n from u/x)이나 그 커밋을 가리키는 브랜치에서 얻는다."""
    idx = {c['full']: i for i, c in enumerate(commits)}
    for c in commits:
        c['p'] = [idx[p] for p in c['parents'] if p in idx]
    heads = {}
    for line in git(root, 'for-each-ref', '--format=%(objectname)%09%(refname:short)', 'refs/heads').decode().splitlines():
        sha, name = line.split('\t', 1)
        heads.setdefault(sha, name)
    try:
        cur = git(root, 'rev-parse', '--abbrev-ref', 'HEAD').decode().strip()
    except subprocess.CalledProcessError:
        cur = 'HEAD'
    lane = [None] * len(commits)
    lanes = [{'name': cur}]
    q = len(commits) - 1
    while q is not None and lane[q] is None:
        lane[q] = 0
        q = commits[q]['p'][0] if commits[q]['p'] else None
    for i in range(len(commits) - 1, -1, -1):   # 최신 병합부터: 바깥 브랜치가 먼저 레인을 얻는다
        if lane[i] is None:   # HEAD에서 닿지 않는 커밋은 없지만, 첫 부모 줄기 밖의 끝 커밋이면 자기 레인
            lanes.append({'name': heads.get(commits[i]['full'], '')})
            q = i
            while q is not None and lane[q] is None:
                lane[q] = len(lanes) - 1
                q = commits[q]['p'][0] if commits[q]['p'] else None
        for p in commits[i]['p'][1:]:
            if lane[p] is not None:
                continue
            name = next((m.group(1) for r in MERGE_NAME for m in [r.match(commits[i]['subject'])] if m), '')
            lanes.append({'name': name or heads.get(commits[p]['full'], '')})
            q = p
            while q is not None and lane[q] is None:
                lane[q] = len(lanes) - 1
                q = commits[q]['p'][0] if commits[q]['p'] else None
    for i, c in enumerate(commits):
        c['ln'] = lane[i]
        for k in ('full', 'parents', 'subject'):
            del c[k]
    return lanes


def amount(f):
    """길이·방향에 쓰는 바뀐 양: 줄 수, 바이너리는 환산한 줄 수"""
    return f['a'] + f['d'] + f.get('b', 0)


def auto_groups(files, limit):
    """auto 영역: 맨 위 폴더에서 시작해, 바뀐 양의 절반 이상이 한 폴더에 몰려 있으면 그 폴더를 한 단계 더 나눈다(최대 4번).
    나뉜 폴더 바로 아래 파일은 '폴더/·' 영역이 된다."""
    split = set()

    def key(p):
        parts = p.split('/')
        k = parts[0]
        for j in range(1, len(parts)):
            if k not in split:
                break
            k = k + '/' + parts[j] if j < len(parts) - 1 else k + '/·'
        return k if len(parts) > 1 or '/' in k else '(루트)'

    for _ in range(4):
        w = Counter()
        for f in files:
            w[key(f['p'])] += amount(f)
        tot = sum(w.values()) or 1
        top, tw = w.most_common(1)[0] if w else ('', 0)
        if tw / tot < .5 or top.endswith('/·') or top == '(루트)' or not any(f['p'].startswith(top + '/') and '/' in f['p'][len(top) + 1:] or
                                                                          f['p'].startswith(top + '/') for f in files):
            break
        split.add(top)
        sub = Counter()
        for f in files:
            sub[key(f['p'])] += amount(f) if key(f['p']).startswith(top + '/') else 0
        if len([k for k, v in sub.items() if v]) < 2:   # 나눠도 하나뿐이면 의미 없다
            split.discard(top)
            break
    w = Counter()
    for f in files:
        w[key(f['p'])] += amount(f)
    names = [k for k, _ in w.most_common(limit)]
    other = len(w) > len(names)
    if other:
        names = names[:limit - 1]
    return names, other, key


def order_by_cochange(commits, n, first):
    """같이 바뀌는 영역끼리 이웃하도록 둥근 순서를 고른다(가장 큰 영역은 위쪽 고정).
    섞인 커밋이 서로 반대쪽 영역을 가리켜 상쇄되는 일을 줄인다. 영역이 8개 이하라 모든 순서를 본다."""
    C = [[0] * n for _ in range(n)]
    for c in commits:
        w = [0] * n
        for f in c['files']:
            if f['r'] >= 0:
                w[f['r']] += amount(f)
        for i in range(n):
            for j in range(i + 1, n):
                C[i][j] += min(w[i], w[j])
                C[j][i] = C[i][j]
    rest = [i for i in range(n) if i != first]
    best, order = -1, [first] + rest
    for perm in itertools.permutations(rest):
        o = (first,) + perm
        score = sum(C[o[k]][o[(k + 1) % n]] for k in range(n))
        if score > best:
            best, order = score, list(o)
    return order


def assign_areas(commits, cfg):
    """파일마다 영역 번호(r)를 붙이고, 영역 이름·방향(도) 목록을 돌려준다. 제외 경로는 r=-1.
    방향은 '어디를 고쳤나'만 나타낸다. 각도: 설정에 있으면 그대로, 없으면 고르게 나누되 auto는 같이 바뀌는 영역끼리 이웃하게."""
    files = [f for c in commits for f in c['files'] if f.get('why') != 'gen']
    auto = cfg['areas'] == 'auto'
    if auto:
        names, other, key = auto_groups(files, cfg['auto_areas'])
        areas = [{'name': n, 'test': (lambda n: lambda p: key(p) == n)(n)} for n in names]
        if other:
            areas.append({'name': '기타', 'test': lambda p: True})
    else:
        areas = [{'name': a['name'], 'angle': a.get('angle'), 'test': (lambda g: lambda p: match(p, g))(a['match'])}
                 for a in cfg['areas']]
        if any(not any(a['test'](f['p']) for a in areas) for f in files):
            areas.append({'name': '기타', 'test': lambda p: True})
    for c in commits:
        for f in c['files']:
            f['r'] = -1 if f.get('why') == 'gen' else next(i for i, a in enumerate(areas) if a['test'](f['p']))
    n = len(areas)
    angles = [a.get('angle') for a in areas]
    if auto and 2 < n <= 8:
        order = order_by_cochange(commits, n, 0)
        for pos, i in enumerate(order):
            angles[i] = -90 + 360 * pos / n
    angles = [x if x is not None else -90 + 360 * i / n for i, x in enumerate(angles)]
    return [a['name'] for a in areas], angles


def main():
    ap = argparse.ArgumentParser(description='git 기록 → 탄성 트리 페이지')
    ap.add_argument('repo', nargs='?', default='.')
    ap.add_argument('-c', '--config')
    ap.add_argument('-t', '--theme')
    ap.add_argument('-o', '--out')
    ap.add_argument('--title', help='페이지 제목(설정 파일의 title보다 우선)')
    ap.add_argument('--no-code', action='store_true', help='코드 조각을 넣지 않는다(트리·카드·파일 목록만)')
    ap.add_argument('--dev', action='store_true', help='밝음·어두움 전환 버튼을 보인다(modes가 있는 테마의 확인용)')
    args = ap.parse_args()
    root = os.path.abspath(args.repo)
    # 얕은 clone(CI 기본값)은 기록이 잘려 트리가 틀리게 나오므로 이유를 적고 멈춘다
    if git(root, 'rev-parse', '--is-shallow-repository').strip() == b'true':
        sys.exit('gittree: 얕은 clone이라 기록이 잘려 있다. 전체 기록이 필요하다 '
                 '(GitHub Actions라면 actions/checkout에 fetch-depth: 0, 직접 받았다면 git fetch --unshallow).')
    cfg = dict(DEFAULTS)
    cpath = args.config or os.path.join(root, '.gittree.json')
    if os.path.exists(cpath):
        cfg.update(load_json(cpath))
    theme = load_theme(args.theme or cfg['theme'])
    title = args.title or cfg['title'] or os.path.basename(root)

    commits, code = collect(root, cfg)
    if args.no_code:   # 코드 보기를 끈다: 파일 목록에는 '코드 미포함'으로 표시된다
        code = None
        for c in commits:
            for f in c['files']:
                if f.pop('k', None) is not None:
                    f['why'] = 'off'
    names, angles = assign_areas(commits, cfg)
    lanes = assign_lanes(root, commits)
    data = {'meta': {'title': title, 'areas': names, 'angles': angles, 'lanes': lanes}, 'commits': commits}
    if args.dev:
        data['meta']['dev'] = True

    tpl = open(os.path.join(HERE, 'template.html'), encoding='utf-8').read()
    # </script> 등으로 스크립트가 끊기지 않게 < 를 이스케이프한다
    js = lambda o: json.dumps(o, ensure_ascii=False).replace('<', '\\u003c')
    fonts = ''.join(f'<link rel="stylesheet" href="{u}">' for u in theme.get('fonts', {}).get('css', []))
    esc = lambda s: s.replace('&', '&amp;').replace('<', '&lt;').replace('"', '&quot;')
    html = (tpl.replace('{{TITLE}}', esc(title)).replace('<!--FONTS-->', fonts)
               .replace('/*THEME*/{}', js(theme)).replace('/*DATA*/{}', js(data)))
    # 코드 저장소는 압축(zlib) + base64로 넣고, 코드 보기를 처음 열 때 브라우저가 푼다
    if code is None:
        html = html.replace('<!--CODE-->', '')
    else:
        packed = base64.b64encode(zlib.compress(json.dumps(code, ensure_ascii=False, separators=(',', ':')).encode('utf-8'), 9)).decode()
        html = html.replace('<!--CODE-->', f'<script type="application/octet-stream" id="code-data">{packed}</script>')
    out = args.out or os.path.join(root, 'docs-out', 'gittree.html')
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        f.write(html)
    if os.environ.get('GITHUB_OUTPUT'):   # GitHub Actions 단계 출력
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
            f.write(f'html={os.path.abspath(out)}\ncommits={len(commits)}\n')
    print(out, len(commits), 'commits,', len(names), 'areas, theme', theme.get('name'), f'{os.path.getsize(out) / 1e6:.2f}MB')


if __name__ == '__main__':
    sys.exit(main())
