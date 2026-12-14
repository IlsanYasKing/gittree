# gittree

[![commit tree](https://img.shields.io/badge/gittree-commit_tree-c5f23a?labelColor=111)](https://ilsanyasking.github.io/gittree/)

git 저장소의 커밋 기록을 하나의 탄성 트리로 보여 주는 HTML 페이지를 만든다. 결과는 외부 서버 없이 열리는 파일 한 장이다(글꼴만 CDN에서 받는다).

## 무엇을 보여 주나

- **노드 하나 = 커밋 하나.** 뿌리 커밋이 원점이고, 커밋마다 첫 부모의 자리에서 한 걸음 뻗어 나간다. 브랜치는 갈라진 커밋에서 따로 걸어 나간다.
- **바뀐 양:** 바뀐 줄 수. 바이너리는 바뀐 바이트 수를 `binary_line_bytes`로 나눠 줄 수로 친다. 생성물(`exclude`)은 세지 않는다.
- **길이:** `ln(1 + 바뀐 양)`을 이번 기록 안에서 최소~최대로 정규화해 44~150에 맞춘다. 아주 큰 변경도 상한을 넘지 않으므로, 기록이 쌓여도 트리가 정돈된 모양을 유지한다. 바뀐 것이 없는 커밋(빈 커밋, 첫 부모와 같은 병합)은 길이 0이라 부모 자리에 머문다.
- **방향:** "어디를 고쳤나". 파일을 경로로 영역에 나누고 영역마다 방향을 준 뒤, 바뀐 양으로 가중 합한다. 여러 영역에 흩어져 합이 작으면(바뀐 양의 35% 미만) 나침반에 '분산'으로 표시한다.
- **선:** 실선은 버전 계보(v2.3.1 → v2.3 → v2.0), 점선은 부모 → 자식(브랜치 색). 갈라짐과 병합은 줄기의 흐름을 이어받는 곡선이다. 갈라짐은 부모가 걸어온 방향으로 가늘게 나와 굵어지고(뻗어 나옴), 병합은 굵게 나와 병합 커밋의 줄기 방향으로 가늘어지며 들어간다(빨려 들어감). 점은 시간 방향으로 천천히(화면에서 초당 약 4px) 흐른다.
- **강조 탭(왼쪽 위):** `버전`은 계보 실선 + 나머지 점선(기본), `브랜치`는 부모 연결을 브랜치 색 실선으로 그리는 표준 git 그래프 모양이다. 브랜치 모드에서는 탭 아래 브랜치 목록에서 하나를 고를 수 있다(지하철 노선도처럼). 고른 브랜치에 닿는 선만 굵은 실선으로 남고 나머지는 흐려지며, 화면이 그 브랜치에 맞춰진다. 실선에서도 갈라짐·병합의 흐름은 바탕색 틈이 흐르는 모양으로 유지된다. 버전 노드를 고르면 그 계보가 보인다.
- **브랜치:** 색은 `colors.lanes` 몇 개를 돌려 쓰되, 같은 시기에 진행 중인 브랜치끼리는 겹치지 않게 고른다. HEAD에서 첫 부모만 따라간 줄기가 기본 브랜치다. 병합된 쪽 부모에서 거슬러 올라간 커밋들이 브랜치 하나가 되고, 이름은 병합 커밋 제목(`Merge branch 'x'`, `Merge pull request #n from u/x`)이나 브랜치 ref에서 얻는다. 브랜치마다 마지막 커밋 옆에 이름이 붙는다.
- **나침반:** 평소에는 보이지 않는다. 노드를 눌러 카드가 열리면 카드 윗변 왼쪽에 탭처럼 붙어(카드와 같은 바탕과 테두리) 함께 올라오고, 그 커밋의 영역별 비중(비중 큰 순서로 자라는 막대)과 결과 방향(가운데에서 제자리로 나가는 점)을 보여 준다. 카드를 닫으면 함께 사라진다.
- **겹침 깊이:** 선 두 개가 엇갈리는 자리에서만, 오래된 선이 뒤로 물러나 교차점 둘레(화면 반지름 11px)가 흐려진다. 선의 나머지 부분과 노드, 라벨은 그대로다. 앞뒤 순서는 고른 커밋에 닿는 선, 버전 계보 실선, 브랜치 고르기에서 고른 브랜치, 최근 커밋 순이다. 기기에서 '대비 높이기'를 켜면 끈다.
- **조작:** 화면 끌기(관성), 핀치·휠 확대, 노드 끌기(부드러운 스프링), 기준 화면 복귀 버튼(직접 화면을 옮긴 뒤 움직임이 거의 멈추면 나타나고, 기준 화면으로 돌아가면 숨는다). 노드를 누를 때 상자를 조금 벗어나도 화면 반지름 22px 안의 가장 가까운 노드가 선택된다.
- **카드:** 노드를 누르면 커밋 설명, 추가·삭제 줄 수, 바뀐 파일 목록이 뜬다. 파일을 누르면 화면을 덮는 코드 보기가 열린다(파일 전체, 추가·삭제 줄 표시, 변경 위치 표시줄, 복사).

## 빠른 시작

```
python3 gittree.py <저장소 경로>                       # 결과: <저장소>/docs-out/gittree.html
python3 gittree.py <저장소> -t paper                   # 테마 지정
python3 gittree.py <저장소> -c 설정.json -o 결과.html
python3 gittree.py <저장소> --no-code --title 제목     # 코드 조각 없이, 제목 지정
```

필요한 것은 Python 3.8 이상과 git 2.31 이상뿐이다. 표준 라이브러리만 사용한다. 얕은 clone(기록이 잘린 저장소)이면 이유를 적고 멈춘다.

같은 생성기의 Node 판(`gittree.js`, Node 18 이상, 외부 패키지 없음)도 있다. 옵션과 결과 데이터는 Python 판과 같다.

```
node gittree.js <저장소> -t paper -o 결과.html
```

## VS Code 확장

`vscode/` 폴더가 VS Code 확장이다. 명령 팔레트(F1)에서 **gittree: 커밋 트리 열기**를 실행하면 열린 저장소의 트리가 패널로 뜬다. 생성은 `gittree.js`를 별도 스레드에서 돌리고, 그리기는 `template.html`을 그대로 쓴다. 설정은 `gittree.theme`, `gittree.includeCode`이며, 나머지는 저장소의 `.gittree.json`을 따른다.

**자동 점검.** push마다 GitHub Actions(`vscode.yml`)가 다음을 확인한다.

1. Python 판과 Node 판이 시험 저장소 여러 개에서 같은 데이터를 만드는지 비교한다(코드 저장소 포함, `--no-code` 포함).
2. 확장을 패키징하고, 실제 VS Code를 화면 없이 띄워 명령으로 트리를 연 뒤 노드 하나를 눌러 카드가 뜨는지 본다.
3. 화면 캡처, 오류 목록, 설치 파일(`gittree.vsix`)을 남긴다. main에서는 Pages의 `/ci/`에 올라간다(예: [gittree 점검 결과](https://ilsanyasking.github.io/gittree/ci/)).

**직접 설치.** `/ci/`에서 `gittree.vsix`를 받아 VS Code의 확장 보기 → `…` → **VSIX에서 설치**를 고른다. 또는 `code --install-extension gittree.vsix`.

**개발 모드.** `vscode/` 폴더를 VS Code로 열고 `npm install` 후 F5를 누르면 확장이 들어간 새 창이 뜬다(`npm run build`가 생성기·렌더러·테마를 `vscode/lib/`로 복사한다).

## GitHub Actions

push할 때마다 트리를 만들어 GitHub Pages에 올린다. 저장소에 아래 파일 하나를 넣고, 저장소 설정의 Pages에서 소스를 "GitHub Actions"로 한 번 바꾼다. 주소는 `사용자.github.io/저장소/`다.

```yaml
# .github/workflows/gittree.yml
name: gittree
on:
  push: { branches: [main] }
  workflow_dispatch:
permissions:
  contents: read
  pages: write
  id-token: write
jobs:
  tree:
    uses: IlsanYasKing/gittree/.github/workflows/pages.yml@v0.3
    with:
      theme: paper              # 선택
```

재사용 워크플로(`pages.yml`)의 입력:

| 입력 | 기본값 | 뜻 |
|---|---|---|
| `theme` | 설정 파일의 값 | 테마 이름 또는 저장소 안 JSON 경로 |
| `config` | `.gittree.json` | 설정 파일 경로 |
| `title` | 저장소 이름 | 페이지 제목 |
| `include-code` | `true` | 코드 조각을 넣을지 |
| `publish` | `pages` | `pages`는 공개 주소에 게시, `artifact`는 실행 기록에 첨부만 |
| `gittree-ref` | `v0.3` | 쓸 gittree 버전 |

**비공개 저장소:** 결과 HTML에는 커밋마다 바뀐 코드 조각이 들어간다. Pages 사이트는 저장소가 비공개여도 공개 주소이고(비공개 저장소의 Pages는 유료 플랜), 이 경우 실행에 경고가 뜬다. 코드를 내보내지 않으려면 `include-code: false`로 트리·카드·파일 목록만 올리거나, `publish: artifact`로 실행 기록에 첨부만 한다. 실행 시간은 부른 저장소의 계정에서 쓴다.

### 저장소에서 트리 열기

GitHub는 액션이 저장소 화면에 탭이나 버튼을 추가하는 것을 허용하지 않는다. 다음 방법으로 저장소 첫 화면에서 트리로 바로 이동할 수 있다.

- **About의 Website:** 저장소 첫 화면의 About 옆 설정(톱니바퀴)에서 Website에 Pages 주소를 넣는다. 액션 권한으로는 바꿀 수 없으므로 한 번 직접 설정한다.
- **README 배지:** README 위쪽에 배지를 단다.

  ```markdown
  [![commit tree](https://img.shields.io/badge/gittree-commit_tree-c5f23a?labelColor=111)](https://사용자.github.io/저장소/)
  ```

- **실행 요약:** 재사용 워크플로는 실행마다 요약 화면에 트리 링크를 남긴다.

### 생성만 쓰기

생성만 자기 워크플로에 끼우려면 컴포지트 액션을 부른다. checkout에는 `fetch-depth: 0`이 꼭 있어야 한다.

```yaml
- uses: actions/checkout@v7
  with: { fetch-depth: 0 }
- id: tree
  uses: IlsanYasKing/gittree@v0.3
  with: { theme: grain-lime, include-code: false, output: site/index.html }
- run: echo "${{ steps.tree.outputs.html }} (${{ steps.tree.outputs.commits }} commits)"
```

## 설정 (`.gittree.json`)

저장소 루트의 `.gittree.json`을 자동으로 읽는다. 없으면 기본값으로 동작한다. 예시는 `examples/vectorpen.gittree.json`.

| 키 | 기본값 | 설명 |
|---|---|---|
| `title` | 저장소 폴더 이름 | 페이지 제목 |
| `areas` | `"auto"` | `"auto"` 또는 `[{"name", "match": [glob…], "angle": 도}]`. 위에서부터 처음 맞는 영역에 들어간다. 어디에도 맞지 않는 파일이 있으면 `기타` 영역이 붙는다. `angle`을 생략하면 고르게 나눈다(−90°가 위쪽, 시계 방향). |
| `auto_areas` | 6 | `auto`일 때 최대 영역 수(나머지는 `기타`). 맨 위 폴더에서 시작해, 바뀐 양의 절반 이상이 한 폴더에 몰려 있으면 그 폴더를 한 단계 더 나눈다(`src/engine`, `src/ui` …, 바로 아래 파일은 `src/·`). 각도는 자주 같이 바뀌는 영역끼리 이웃하게 정한다 |
| `exclude` | `[]` | 생성물 경로(glob). 줄 수·방향 계산에서 빠지고 코드도 넣지 않는다 |
| `size_file` | 없음 | 커밋마다 크기를 기록할 파일(예: `dist/index.html`) |
| `reconstructed` | `[]` | 원본이 없어 재구성한 버전 태그. 카드에 '재구성'으로 표시된다 |
| `kind_override` | `{}` | 태그 → `major`/`minor`/`patch`. 번호 규칙과 실제 성격이 다를 때 |
| `docs_prefix` | `"docs"` | 태그 없는 커밋 중 제목이 이 접두어로 시작하면 문서 커밋 |
| `tag_pattern` | `^v?\d+(\.\d+){0,2}$` | 버전으로 칠 태그(정규식). 한 커밋에 여럿이면 가장 높은 것. 나머지 태그는 카드에 이름만 보인다 |
| `binary_line_bytes` | 40 | 바이너리 변경을 줄 수로 환산할 때 한 줄의 바이트 수 |
| `max_diff` | 400000 | 한 커밋에서 파일 하나의 바뀐 양이 이보다 크면(바이트) 코드를 넣지 않는다 |
| `theme` | `"grain-lime"` | 테마 이름(`themes/`) 또는 JSON 파일 경로 |

커밋 종류는 버전 태그로 정한다. 세 번째 번호가 0이 아니면 수정(patch), 두 번째 번호가 0이면 구조 개편(major), 나머지는 기능(minor)이다. 태그가 없는 커밋은 문서 또는 기타다.

## 테마 (`themes/*.json`)

**테마가 바꾸는 것:** 색, 글꼴, 글래스 버튼의 밝기, 배경, 그리고 점과 선을 그리는 방식(`style`).
**테마가 바꾸지 않는 것:** 각 요소가 나타내는 의미(버전 계보, 부모 연결, 갈라짐·병합, 커밋 종류), 배치 규칙(길이·방향), 상호작용.

`scheme`이 `auto`이고 `modes.light` / `modes.dark`가 있으면, 보는 기기의 밝음·어두움 설정에 따라 한쪽 값이 테마 위에 덮어써진다.

| 키 | 설명 |
|---|---|
| `scheme` | `dark`, `light`, 또는 `auto`(`modes` 사용) |
| `modes.light` / `modes.dark` | 밝음·어두움 각각의 `scheme`·`glass`·`colors`·`background` |
| `style.edge` | 부모 연결: `dash`(점선, 기본) 또는 `beads`(흐르는 구슬 사슬) |
| `style.lineage` | 버전 계보: `line`(직선, 기본) 또는 `arrow`(곡선 화살표, 평평한 끝과 뾰족한 머리) |
| `style.fork` | 갈라짐·병합: `curve`(굵기가 변하는 곡선, 기본) 또는 `arrow`(가는 곡선 화살표) |
| `style.node` | 노드: `block`(블록 + 테두리 상자 라벨, 기본) 또는 `dot`(커밋은 점, 버전은 기운 원반) |
| `style.label` | 버전 라벨: `box`(글꼴, 기본) 또는 `dotmatrix`(점 글자) |
| `style.card` | 카드: `box`(강조색 테두리 판, 기본) 또는 `neon`(테두리 없는 둥근 단색 판. 처음에는 가로 축으로 여러 바퀴 빠르게 돌다가 멈추고, 열린 채 다른 커밋을 고르면 가볍게 튕긴다) |
| `style.compass` | 나침반: `tab`(카드 위 탭, 기본) 또는 `arrows`(판 없이 카드 왼쪽 위에 뜬다. 영역별 비중을 구슬 사슬로 이어 붙인 가중 합과 결과 화살표) |
| `style.physics` | 끌기 물리: `soft`(부드러운 스프링, 기본) 또는 `tense`(강한 텐션: 끄는 점이 손가락을 다 따라가지 못하고, 당길수록 이어진 점·선이 떨리며, 다른 점은 반대쪽으로 물러난다. 놓으면 빠르게 출렁이고 멈춘다) |
| `colors.cardBg` / `cardInk` / `cardDim` / `cardLine` / `cardGlow` | `card: neon`의 판 색, 글자색, 보조 글자색, 구분선, 그림자 |
| `glass` | 글래스 버튼 바탕: `dark` 또는 `light` |
| `colors.accent` / `onAccent` | 강조색(노드·실선·추가 줄)과 그 위 글자색 |
| `colors.ink` / `dim` / `faint` | 본문, 보조, 가장 흐린 글자 |
| `colors.doc` | 문서 커밋 노드와 점선 |
| `colors.del` / `delBg` / `delInk` | 삭제 줄 수, 삭제 줄 배경과 글자 |
| `colors.addBg` | 추가 줄 배경 |
| `colors.node` / `panel` | 라벨 상자 안쪽, 카드 바탕 |
| `colors.line` / `line2` / `axis` | 구분선, 막대 바탕, 나침반 축 |
| `colors.sheet` / `code` | 코드 보기 바탕과 코드 글자 |
| `colors.page` | 페이지 바탕(CSS 배경 값). WebGL이 없을 때도 이 값이 보인다 |
| `colors.glow` | 기준 화면 버튼 점의 빛 |
| `colors.lanes` / `lane0` | 브랜치 색 목록과 기본 브랜치 색(없으면 `dim`). 브랜치가 더 많으면 돌아가며 쓴다 |
| `colors.lineage` / `lineageW` / `lineageGlow` | 계보 화살표 색, 굵기(px), 빛 번짐(px) |
| `colors.verInk` | 버전 라벨 글자색 |
| `colors.fork` / `forkAlpha` | 갈라짐·병합 화살표 색과 불투명도 |
| `colors.beadAlpha` / `beadW` / `beadH` | 구슬 불투명도와 크기(px) |
| `fonts.sans` / `mono` / `css` | 본문·라벨 글꼴과 불러올 글꼴 CSS 주소 |
| `background.type` | `silk`(WebGL 그라디언트), `discs`(원반), 그 밖의 값(`colors.page`만 사용) |
| `background.discs` | `discs`: 원반 목록 `[x, y, 반지름, 깊이, 색 번호]`. x·y는 화면 비율, 깊이 1은 트리와 같은 면(초점), 1보다 크면 가깝고 더 흐리다 |
| `background.colors` / `gradient` / `glow` | `discs`: 원반 색, 바탕 방사형 그라디언트(`x`, `y`, `r`, `stops`), 원반 빛 번짐 |
| `background.period` / `damping` / `parallax` / `tether` | `discs`: 화면 이동을 따라오는 스프링 주기(초)·감쇠비, 시차, 제자리에서 벗어날 수 있는 거리(px) |
| `background.blur` / `veil` / `veilColor` | `discs`: 초점 흐림 세기, 트리 둘레 안개 색 |
| `background.mode` | `add`(어두운 바탕에 색을 더함) 또는 `multiply`(밝은 바탕에 색을 곱함) |
| `background.base` | 바탕색 RGB(0~1) |
| `background.palette` | 8색 RGB(0~1). 자리는 고정: 왼쪽 위, 오른쪽 위, 가운데 위, 오른쪽 아래, 왼쪽 아래, 가운데 아래, 맨 왼쪽 아래, 맨 오른쪽 아래 |
| `background.strength` / `saturation` | 색의 세기, 채도(0 = 회색) |
| `background.grain` | 그레인 세기(평균 0 잡음, 밝기에 따라 조절, 고정) |
| `background.wobble` | 울렁임 배율(0 = 정지, 1 = 기본) |

기본 테마:

- `grain-lime`: 어두운 그레인 배경과 라임 강조. Vector Pen 커밋 기록 페이지의 모습 그대로다.
- `paper`: 밝은 종이 바탕과 코발트 강조.
- `neon`: 밝음은 흰~회색 그라디언트와 검은 원반, 어두움은 검정 바탕과 형광 색. 기기 설정을 따른다. 계보는 곡선 화살표, 부모 연결은 흐르는 구슬, 버전은 점 글자.

## 구조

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

`tests/`로 확인할 수 있다.

```
bash tests/mk_dummy.sh /tmp/dummy                 # 태그·병합·바이너리·한글 경로 등 특수한 경우 모음
python3 tests/mk_synthetic.py /tmp/big 1000        # 커밋 N개짜리 합성 저장소
python3 tests/mk_branches.py /tmp/br                # 브랜치 여러 개가 동시에 진행되는 협업형 저장소
python3 gittree.py /tmp/big -o /tmp/big.html
python3 tests/verify_code.py /tmp/big.html /tmp/big   # 복원한 코드를 git 내용과 비교(node 필요)
python3 tests/compare_js.py /tmp/dummy /tmp/big       # gittree.py와 gittree.js의 결과 비교(node 필요)
```

## 동작 메모

- 물리: 노드는 제자리 스프링과 간선 스프링으로 묶여 있다(주기 약 0.9초, 감쇠비 약 0.55). 60Hz 고정 간격으로 계산하므로 화면 주사율과 무관하다. 라벨끼리 밀어내기는 격자로 이웃 칸만 확인한다(커밋 수에 거의 비례).
- 배경: 지도의 30%만큼 시차로 따라오고, 배율은 0.25제곱만 따라간다. 크기가 유한해 멀리 가면 바탕색으로 사라진다.
- 첫 화면: 노드는 처음부터 제자리에 놓인다. 라벨끼리 밀어내기는 첫 화면을 그리기 전에 미리 풀어 둔다.
- 움직임 줄이기 설정이 켜져 있으면 울렁임과 관성이 꺼진다.
- 결과 파일 크기는 바뀐 줄 수에 비례한다. 한글·공백 경로는 그대로(`core.quotePath=false`) 받는다.
- 점검용 정보: 페이지는 읽기 전용 `window.gittree`를 둔다. `nodes()`는 노드마다 커밋 해시·태그·화면 위치(CSS px), `selected()`는 선택된 커밋 해시를 돌려준다. 자동 점검이 노드를 누를 때 쓴다.
