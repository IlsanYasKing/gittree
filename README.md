<div align="center">

# gittree

**git 커밋 기록을 탄성 있는 트리 한 장으로.**

바뀐 양은 가지의 길이로, 바뀐 영역은 가지의 방향으로 그린다.

[![commit tree](https://img.shields.io/badge/gittree-commit_tree-c5f23a?labelColor=111)](https://ilsanyasking.github.io/gittree/)
![python](https://img.shields.io/badge/python-3.8+-3776ab?labelColor=111)
![dependencies](https://img.shields.io/badge/dependencies-0-555?labelColor=111)

<img src="docs/images/demo.gif" width="760" alt="노드를 끌고, 카드를 열고, 브랜치 보기로 바꾸는 모습">

[**데모 보기**](https://ilsanyasking.github.io/gittree/) · [빠른 시작](#빠른-시작) · [GitHub Actions](#github-actions) · [테마](#테마) · [문서](#문서)

</div>

## 특징

- **위치가 곧 정보다.** 길이는 바뀐 줄 수(로그 스케일, 상한 있음), 방향은 바뀐 파일 영역의 가중 합이다.
- **HTML 한 장.** 서버 없이 열리고, 커밋마다 그 시점의 코드 전체를 볼 수 있다. 1000커밋 저장소가 약 0.7MB다.
- **의존성 없음.** Python 표준 라이브러리와 git만 쓴다.
- **테마.** 색, 글꼴, 배경, 그리는 방식을 JSON 한 개로 바꾼다.

## 보는 법

| 화면 | 뜻 |
|---|---|
| 노드 | 커밋 하나 |
| 길이 | 바뀐 줄 수 |
| 방향 | 바뀐 영역 (탭하면 나침반으로 비중을 보여 준다) |
| 실선 | 버전 계보 (`v0.2.1 → v0.2 → v0.1.0`) |
| 점선 | 부모 → 자식, 브랜치마다 다른 색 |
| 블록 + 라벨 | 버전 태그가 붙은 커밋. 넓은 블록은 구조 개편, 빗금은 수정 |
| 작은 상자 | 태그 없는 커밋 (문서 커밋은 따로 색) |

노드를 누르면 카드가 열리고, 파일을 누르면 그 커밋 시점의 코드가 열린다.

<p align="center">
  <img src="docs/images/phone-card.jpg" width="260" alt="카드와 나침반">
  &nbsp;&nbsp;
  <img src="docs/images/phone-code.jpg" width="260" alt="코드 보기">
</p>

자세한 규칙은 [화면 읽는 법](docs/guide.md)에 있다.

## 빠른 시작

```sh
git clone https://github.com/IlsanYasKing/gittree
python3 gittree/gittree.py path/to/repo
# → path/to/repo/docs-out/gittree.html
```

Python 3.8 이상, git 2.31 이상이 필요하다. 같은 옵션의 Node 판(`node gittree.js`, Node 18 이상)도 있다.

| 옵션 | 설명 |
|---|---|
| `-t, --theme <이름>` | 테마 (`grain-lime`, `paper`, `neon` 또는 JSON 경로) |
| `-o, --out <파일>` | 결과 HTML 경로 |
| `-c, --config <파일>` | 설정 파일 (기본: 저장소의 `.gittree.json`) |
| `--title <제목>` | 페이지 제목 |
| `--no-code` | 코드 조각 없이 트리·카드·파일 목록만 |

## GitHub Actions

push할 때마다 트리를 만들어 GitHub Pages에 올린다. 아래 파일을 넣고, 저장소 설정의 Pages 소스를 **GitHub Actions**로 바꾼다.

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
      theme: paper
```

> [!WARNING]
> 결과에는 커밋별 코드 조각이 들어가고, Pages 주소는 공개된다. 비공개 저장소라면 `include-code: false` 또는 `publish: artifact`를 쓴다.

입력 목록과 컴포지트 액션 사용법은 [GitHub Actions 문서](docs/actions.md)에 있다.

## 테마

<table>
  <tr>
    <td align="center"><img src="docs/images/theme-grain-lime.jpg" alt="grain-lime"><br><code>grain-lime</code> (기본)</td>
    <td align="center"><img src="docs/images/theme-paper.jpg" alt="paper"><br><code>paper</code></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/images/theme-neon-dark.jpg" alt="neon 어두움"><br><code>neon</code> 어두움</td>
    <td align="center"><img src="docs/images/theme-neon-light.jpg" alt="neon 밝음"><br><code>neon</code> 밝음</td>
  </tr>
</table>

`neon`은 기기의 밝음·어두움 설정을 따른다. 테마는 색, 글꼴, 배경, 그리는 방식만 바꾸고, 각 요소의 의미와 배치 규칙은 바꾸지 않는다. 직접 만들려면 [테마 문서](docs/themes.md)를 본다.

## 설정

저장소 루트에 `.gittree.json`을 두면 영역 나누기, 제외할 생성물, 테마 등을 정할 수 있다. 없으면 폴더 구조로 영역을 자동으로 나눈다.

```json
{
  "title": "My Project",
  "areas": [
    { "name": "엔진", "match": ["src/core/*"], "angle": -90 },
    { "name": "화면", "match": ["src/ui/*"],   "angle": 30 },
    { "name": "문서", "match": ["*.md"],       "angle": 150 }
  ],
  "exclude": ["dist/*"],
  "theme": "paper"
}
```

전체 키는 [설정 문서](docs/config.md)에 있다.

## VS Code 확장

명령 팔레트(F1)에서 **gittree: 커밋 트리 열기**를 실행하면 열린 저장소의 트리가 패널로 뜬다.

- **설치:** [점검 결과 페이지](https://ilsanyasking.github.io/gittree/ci/)에서 `gittree.vsix`를 받아 확장 보기 → `…` → **VSIX에서 설치**.
- **개발:** `vscode/` 폴더를 열고 `npm install` 후 F5.

설정과 자동 점검은 [VS Code 확장 문서](docs/vscode.md)에 있다.

## 문서

- [화면 읽는 법](docs/guide.md): 노드, 선, 나침반, 조작
- [GitHub Actions](docs/actions.md): 재사용 워크플로 입력, 비공개 저장소, 컴포지트 액션
- [설정](docs/config.md): `.gittree.json`의 모든 키
- [테마](docs/themes.md): 테마 JSON의 모든 키
- [VS Code 확장](docs/vscode.md): 설치, 개발 모드, 자동 점검
- [구조와 데이터 형식](docs/internals.md): 파일 구성, 코드 저장 방식, 시험, 물리
