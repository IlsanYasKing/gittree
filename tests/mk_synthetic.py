import os, random, subprocess, sys
# 커밋 N개짜리 저장소. 파일 40개(각 200~600줄), 커밋마다 1~4개 파일을 고친다. 20커밋마다 태그
R, N = sys.argv[1], int(sys.argv[2])
random.seed(1)
subprocess.run(['rm', '-rf', R]); os.makedirs(R)
g = lambda *a: subprocess.run(['git', *a], cwd=R, check=True, capture_output=True)
g('init', '-q', '-b', 'main'); g('config', 'user.name', 't'); g('config', 'user.email', 't@t')
dirs = ['src/core', 'src/ui', 'src/io', 'tests', 'docs', 'tools']
files = [f'{random.choice(dirs)}/f{i}.js' for i in range(40)]
body = {}
for f in files:
    os.makedirs(os.path.join(R, os.path.dirname(f)), exist_ok=True)
    body[f] = [f'line {j} ' + 'x' * random.randint(10, 60) for j in range(random.randint(200, 600))]
    open(os.path.join(R, f), 'w').write('\n'.join(body[f]) + '\n')
g('add', '-A'); g('commit', '-q', '-m', 'init: 시작'); g('tag', 'v0.1.0')
mi, pa = 1, 0
for k in range(1, N):
    for f in random.sample(files, random.randint(1, 4)):
        L = body[f]
        for _ in range(random.choice([1, 2, 5, 20, 80])):
            j = random.randrange(len(L))
            if random.random() < .6: L.insert(j, f'new {k} ' + 'y' * random.randint(5, 50))
            elif len(L) > 10: L.pop(j)
        open(os.path.join(R, f), 'w').write('\n'.join(L) + '\n')
    g('add', '-A'); g('commit', '-q', '-m', f'feat: 변경 {k}', '-m', f'- 항목 {k}')
    if k % 20 == 0:
        if k % 100 == 0: mi += 1; pa = 0; g('tag', f'v0.{mi}')
        else: pa += 1; g('tag', f'v0.{mi}.{pa}')
print('ok')
