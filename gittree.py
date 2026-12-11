"""git 저장소의 커밋 기록을 탄성 트리 페이지(HTML 한 장)로 만든다.

사용:
    python3 gittree.py [저장소 경로] [-c 설정.json] [-t 테마] [-o 결과.html]

- 설정 파일을 지정하지 않으면 저장소 안의 .gittree.json을 찾고, 없으면 기본값을 쓴다.
- 테마는 themes/<이름>.json 또는 JSON 파일 경로. 설정의 "theme"보다 -t가 우선한다.
- 결과 기본 위치는 <저장소>/docs-out/gittree.html (생성물이므로 커밋하지 않는다).

커밋마다 바뀐 파일의 코드를 전체 문맥 diff로 넣는다(파일 전체 + 줄마다 ' '/'+'/'-' 표시).
제외 경로(생성물), 바이너리, max_diff를 넘는 파일은 코드를 넣지 않는다.
"""
import argparse, fnmatch, json, os, subprocess, sys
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
    'max_diff': 400_000,        # 파일 하나의 diff가 이보다 크면 코드를 넣지 않는다(바이트)
    'theme': 'grain-lime',
}


def git(root, *args):
    return subprocess.run(['git', *args], cwd=root, capture_output=True, check=True).stdout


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
    """파일 전체를 문맥으로 둔 diff. 줄마다 첫 글자가 ' ', '+', '-' 중 하나."""
    text = git(root, 'show', '--format=', '--no-color', '--no-renames', '-U100000', commit, '--', path).decode('utf-8', 'replace')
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


def collect(root, cfg):
    raw = git(root, 'log', '--reverse', '--format=%H%x1f%h%x1f%aI%x1f%s%x1f%b%x1e').decode('utf-8')
    tags = {}
    for line in git(root, 'tag', '--format=%(refname:short)%09%(*objectname)%09%(objectname)').decode().splitlines():
        name, deref, obj = (line.split('\t') + ['', ''])[:3]
        tags[deref or obj] = name
    commits = []
    for rec in raw.strip('\x1e\n').split('\x1e'):
        rec = rec.strip('\n')
        if not rec:
            continue
        full, short, date, subject, body = rec.split('\x1f')
        lines = [l for l in body.splitlines() if not l.startswith(('Co-Authored-By', 'Claude-Session'))]
        bullets, para = [], []
        for l in lines:
            s = l.strip()
            if s.startswith('- '):
                bullets.append(s[2:])
            elif s and bullets and l.startswith('  '):
                bullets[-1] += ' ' + s
            elif s:
                para.append(s)
        files, add, dele = [], 0, 0
        for l in git(root, 'show', '--numstat', '--no-renames', '--format=', full).decode('utf-8').splitlines():
            a, d, path = l.split('\t', 2)
            binary = a == '-'
            a = 0 if binary else int(a)
            d = 0 if d == '-' else int(d)
            f = {'p': path, 'a': a, 'd': d}
            if match(path, cfg['exclude']):
                f['why'] = 'gen'
            elif binary:
                f['why'] = 'bin'
            else:
                diff = full_diff(root, full, path)
                if len(diff.encode('utf-8')) > cfg['max_diff']:
                    f['why'] = 'big'
                else:
                    f['x'] = diff
            files.append(f)
            if f.get('why') != 'gen':
                add += a
                dele += d
        size = None
        if cfg['size_file']:
            try:
                size = len(git(root, 'show', f"{full}:{cfg['size_file']}"))
            except subprocess.CalledProcessError:
                size = None
        tag = tags.get(full)
        title = subject.split(': ', 1)[1] if ': ' in subject else subject
        commits.append({'h': short, 'date': date, 'tag': tag, 'kind': kind_of(tag, subject, cfg), 'title': title,
                        'note': ' '.join(para), 'bullets': bullets, 'files': files, 'add': add, 'del': dele,
                        'size': size, 'recon': tag in cfg['reconstructed']})
    return commits


def assign_areas(commits, cfg):
    """파일마다 영역 번호(r)를 붙이고, 영역 이름·방향(도) 목록을 돌려준다. 제외 경로는 r=-1."""
    files = [f for c in commits for f in c['files'] if f.get('why') != 'gen']
    if cfg['areas'] == 'auto':
        top = lambda p: p.split('/', 1)[0] + '/' if '/' in p else '(루트)'
        weight = Counter()
        for f in files:
            weight[top(f['p'])] += f['a'] + f['d']
        names = [k for k, _ in weight.most_common(cfg['auto_areas'])]
        overflow = len(weight) > len(names)
        if overflow:
            names = names[:cfg['auto_areas'] - 1]
        areas = [{'name': n.rstrip('/'), 'test': (lambda n: lambda p: top(p) == n)(n)} for n in names]
        if overflow:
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
    angles = [a.get('angle') if a.get('angle') is not None else -90 + 360 * i / n for i, a in enumerate(areas)]
    return [a['name'] for a in areas], angles


def main():
    ap = argparse.ArgumentParser(description='git 기록 → 탄성 트리 페이지')
    ap.add_argument('repo', nargs='?', default='.')
    ap.add_argument('-c', '--config')
    ap.add_argument('-t', '--theme')
    ap.add_argument('-o', '--out')
    args = ap.parse_args()
    root = os.path.abspath(args.repo)
    cfg = dict(DEFAULTS)
    cpath = args.config or os.path.join(root, '.gittree.json')
    if os.path.exists(cpath):
        cfg.update(load_json(cpath))
    theme = load_theme(args.theme or cfg['theme'])
    title = cfg['title'] or os.path.basename(root)

    commits = collect(root, cfg)
    names, angles = assign_areas(commits, cfg)
    data = {'meta': {'title': title, 'areas': names, 'angles': angles}, 'commits': commits}

    tpl = open(os.path.join(HERE, 'template.html'), encoding='utf-8').read()
    # </script> 등으로 스크립트가 끊기지 않게 < 를 이스케이프한다
    js = lambda o: json.dumps(o, ensure_ascii=False).replace('<', '\\u003c')
    fonts = ''.join(f'<link rel="stylesheet" href="{u}">' for u in theme.get('fonts', {}).get('css', []))
    esc = lambda s: s.replace('&', '&amp;').replace('<', '&lt;').replace('"', '&quot;')
    html = (tpl.replace('{{TITLE}}', esc(title)).replace('<!--FONTS-->', fonts)
               .replace('/*THEME*/{}', js(theme)).replace('/*DATA*/{}', js(data)))
    out = args.out or os.path.join(root, 'docs-out', 'gittree.html')
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        f.write(html)
    print(out, len(commits), 'commits,', len(names), 'areas, theme', theme.get('name'))


if __name__ == '__main__':
    sys.exit(main())
