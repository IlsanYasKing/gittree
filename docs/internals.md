# 구조와 데이터 형식

[← README](../README.md)

## 파일 구성

```
gittree.py            생성기: git 기록·설정·테마 → HTML 한 장
gittree.js            생성기 Node 판(같은 결과, VS Code 확장이 쓴다)
template.html         렌더러: 트리, 물리, 배경 셰이더, 카드, 코드 보기 (한 파일)
themes/               테마 JSON
examples/             저장소별 설정 예시
tests/                시험용 저장소 생성기, 코드 복원 검증, Python·Node 판 비교(compare_js.py)
vscode/               VS Code 확장과 CI 점검 스크립트(ci/shot.js)
action.yml            컴포지트 액션: gittree.py 실행
.github/workflows/    pages.yml(재사용: 받기→생성→게시), vscode.yml(확장 점검), self.yml(이 저장소의 트리와 점검 결과 게시)
```

## 데이터 형식

결과 HTML에는 데이터가 두 덩어리로 들어간다.

- **커밋 정보**(`DATA`): 제목, 설명, 태그, 파일 목록과 파일별 추가·삭제 줄 수, 영역 번호. 배치와 카드는 이것만으로 그린다. 처음 열 때 읽는 것은 이것뿐이다.
- **코드 저장소**(`#code-data`): 커밋마다 바뀐 파일의 변경 조각(`-U0`, 병합 커밋은 첫 부모 기준)만 모은 목록을 zlib으로 압축해 base64로 넣는다. 코드 보기를 처음 열 때 한 번 풀고(`DecompressionStream`), 같은 경로의 앞 항목을 거슬러 올라가 변경 조각을 차례로 적용해 그 시점의 파일 전체를 복원한다. 직전 버전이 바이너리이거나 너무 커서 빠진 경우에만 파일 전체를 넣는다.

파일 전체를 커밋마다 다시 넣지 않으므로 크기는 바뀐 줄 수에 비례한다. 합성 저장소 1000커밋 기준 56MB → 0.72MB.

## 시험

`tests/`로 확인할 수 있다.

```
bash tests/mk_dummy.sh /tmp/dummy                 # 태그·병합·바이너리·한글 경로 등 특수한 경우 모음
python3 tests/mk_synthetic.py /tmp/big 1000        # 커밋 N개짜리 합성 저장소
python3 tests/mk_branches.py /tmp/br                # 브랜치 여러 개가 동시에 진행되는 협업형 저장소
python3 gittree.py /tmp/big -o /tmp/big.html
python3 tests/verify_code.py /tmp/big.html /tmp/big   # 복원한 코드를 git 내용과 비교(node 필요)
python3 tests/compare_js.py /tmp/dummy /tmp/big       # gittree.py와 gittree.js의 결과 비교(node 필요)
```

## 동작

- 물리: 노드는 제자리 스프링과 간선 스프링으로 묶여 있다(주기 약 0.9초, 감쇠비 약 0.55). 60Hz 고정 간격으로 계산하므로 화면 주사율과 무관하다. 라벨끼리 밀어내기는 격자로 이웃 칸만 확인한다(커밋 수에 거의 비례).
- 배경: 지도의 30%만큼 시차로 따라오고, 배율은 0.25제곱만 따라간다. 크기가 유한해 멀리 가면 바탕색으로 사라진다.
- 첫 화면: 노드는 처음부터 제자리에 놓인다. 라벨끼리 밀어내기는 첫 화면을 그리기 전에 미리 풀어 둔다.
- 움직임 줄이기 설정이 켜져 있으면 울렁임과 관성이 꺼진다.
- 결과 파일 크기는 바뀐 줄 수에 비례한다. 한글·공백 경로는 그대로(`core.quotePath=false`) 받는다.
- 점검용 정보: 페이지는 읽기 전용 `window.gittree`를 둔다. `nodes()`는 노드마다 커밋 해시·태그·화면 위치(CSS px), `selected()`는 선택된 커밋 해시를 돌려준다. 자동 점검이 노드를 누를 때 쓴다.
