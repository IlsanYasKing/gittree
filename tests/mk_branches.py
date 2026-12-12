"""협업형 더미 저장소: 기능 브랜치 여러 개가 동시에 진행되고, PR 병합·직접 병합·main 끌어오기·빈 커밋·바이너리가 섞인다.

사용: python3 tests/mk_branches.py <경로> [브랜치 수(기본 8)]
"""
import os, random, subprocess, sys

R = sys.argv[1]
NB = int(sys.argv[2]) if len(sys.argv) > 2 else 8
random.seed(7)
subprocess.run(['rm', '-rf', R])
os.makedirs(R)
t = [1_700_000_000]


def g(*a):
    t[0] += 3600
    env = dict(os.environ, GIT_AUTHOR_DATE=f'@{t[0]} +0900', GIT_COMMITTER_DATE=f'@{t[0]} +0900')
    return subprocess.run(['git', *a], cwd=R, check=True, capture_output=True, env=env).stdout.decode()


def edit(path, n):
    p = os.path.join(R, path)
    os.makedirs(os.path.dirname(p) or R, exist_ok=True)
    L = open(p).read().split('\n') if os.path.exists(p) else []
    for _ in range(n):
        L.insert(random.randrange(len(L) + 1), f'{path} {random.random():.6f}')
    open(p, 'w').write('\n'.join(L))


def mix(k=None):
    """여러 영역을 섞어 고친다: 1~4개 영역, 영역마다 양을 크게 다르게 → 방향이 벡터 합으로 다양해진다"""
    for a in random.sample(areas, k or random.choice([1, 2, 2, 3, 4])):
        edit(a, random.choice([1, 2, 4, 8, 16, 32, 64]))


def commit(msg):
    g('add', '-A')
    g('commit', '-q', '--allow-empty', '-m', msg)


g('init', '-q', '-b', 'main')
g('config', 'user.name', 't')
g('config', 'user.email', 't@t')
areas = ['src/engine/core.js', 'src/engine/geo.js', 'src/ui/view.js', 'src/ui/panel.js', 'src/io/save.js', 'tests/t.js', 'docs/guide.md']
for a in areas:
    edit(a, 30)
edit('README.md', 5)
commit('init: 시작')
g('tag', 'v0.1.0')
names = ['feature/zoom', 'feature/export', 'fix/crash', 'feature/theme', 'refactor/engine', 'docs/guide', 'feature/sync', 'fix/undo', 'feature/plugin', 'feature/i18n']
active, ver, pr = [], [0, 1, 0], 10
for step in range(NB * 6):
    r = random.random()
    if len(active) < 3 and names and (r < .35 or not active):
        b = names.pop(0)
        g('checkout', '-q', '-b', b, 'main')
        d = os.path.dirname(random.choice(areas[:6]))
        active.append([b, f'{d}/{b.split("/")[1]}.js', 0])   # 브랜치마다 자기 파일(충돌 없음)
        g('checkout', '-q', 'main')
    elif r < .55 and active:
        b = random.choice(active)
        g('checkout', '-q', b[0])
        edit(b[1], random.choice([2, 5, 15, 40]))
        if random.random() < .7:
            mix(random.choice([1, 2, 3]))
        b[2] += 1
        commit(f'feat: {b[0].split("/")[1]} 작업 {b[2]}')
        if b[2] == 2 and random.random() < .5:   # main 끌어오기
            g('merge', '-q', '--no-ff', '-X', 'ours', 'main', '-m', f"Merge branch 'main' into {b[0]}")
        g('checkout', '-q', 'main')
    elif r < .75 and active and any(x[2] >= 2 for x in active):
        b = next(x for x in active if x[2] >= 2)
        active.remove(b)
        if random.random() < .6:
            pr += 1
            g('merge', '-q', '--no-ff', '-X', 'theirs', b[0], '-m', f'Merge pull request #{pr} from team/{b[0]}')
        else:
            g('merge', '-q', '--no-ff', '-X', 'theirs', b[0], '-m', f"Merge branch '{b[0]}'")
        g('branch', '-q', '-D', b[0])
        if b[0].startswith('fix'):
            ver[2] += 1
        else:
            ver[1] += 1
            ver[2] = 0
        g('tag', 'v%d.%d.%d' % tuple(ver) if ver[2] else 'v%d.%d' % tuple(ver[:2]))
        if random.random() < .3:
            g('tag', 'release-%d' % step)   # 버전이 아닌 태그
    else:
        mix()
        commit('fix: main 직접 수정')
commit('docs: 빈 커밋')
open(os.path.join(R, 'logo.png'), 'wb').write(os.urandom(4000))
commit('chore: 로고만 바꿈')
g('tag', 'v1.0')
g('tag', 'stable')
print(g('log', '--oneline', '--graph').count('\n'), 'lines')
