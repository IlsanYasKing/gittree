"""gittree.py와 gittree.js가 같은 데이터를 만드는지 비교한다.

사용: python3 tests/compare_js.py <저장소> [<저장소> …]
커밋 정보(DATA), 테마(THEME), 코드 저장소(#code-data를 풀어서)를 각각 비교하고, 다르면 첫 차이를 출력하고 1로 끝난다.
--no-code 판도 함께 비교한다.
"""
import base64, json, os, re, subprocess, sys, tempfile, zlib

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def parts(html):
    dec = json.JSONDecoder()
    data, _ = dec.raw_decode(html, html.index('const DATA=') + len('const DATA='))
    m = re.search(r'id="code-data">([^<]*)<', html)
    code = json.loads(zlib.decompress(base64.b64decode(m.group(1)))) if m else None
    return data, code


def first_diff(a, b, at='$'):
    if type(a) != type(b) and not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
        return f'{at}: {type(a).__name__} {a!r:.80} ≠ {type(b).__name__} {b!r:.80}'
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                return f'{at}.{k}: 한쪽에만 있음'
            d = first_diff(a[k], b[k], f'{at}.{k}')
            if d:
                return d
    elif isinstance(a, list):
        if len(a) != len(b):
            return f'{at}: 길이 {len(a)} ≠ {len(b)}'
        for i, (x, y) in enumerate(zip(a, b)):
            d = first_diff(x, y, f'{at}[{i}]')
            if d:
                return d
    elif a != b:
        return f'{at}: {a!r:.80} ≠ {b!r:.80}'
    return None


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f'실패: {" ".join(cmd)}\n{r.stderr}')


def main():
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        for repo in sys.argv[1:]:
            for extra in ([], ['--no-code']):
                py, js = os.path.join(tmp, 'py.html'), os.path.join(tmp, 'js.html')
                run([sys.executable, '-I', os.path.join(HERE, 'gittree.py'), repo, '-o', py, *extra])
                run(['node', os.path.join(HERE, 'gittree.js'), repo, '-o', js, *extra])
                a, b = parts(open(py, encoding='utf-8').read()), parts(open(js, encoding='utf-8').read())
                d = first_diff(a[0], b[0], 'DATA') or first_diff(a[1], b[1], 'CODE')
                print(f'{"다름" if d else "같음"}  {repo} {" ".join(extra)}' + (f'\n      {d}' if d else ''))
                bad += bool(d)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
