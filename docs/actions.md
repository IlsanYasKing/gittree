# GitHub Actions

[← README](../README.md)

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

## 저장소에서 트리 열기

GitHub는 액션이 저장소 화면에 탭이나 버튼을 추가하는 것을 허용하지 않는다. 다음 방법으로 저장소 첫 화면에서 트리로 바로 이동할 수 있다.

- **About의 Website:** 저장소 첫 화면의 About 옆 설정(톱니바퀴)에서 Website에 Pages 주소를 넣는다. 액션 권한으로는 바꿀 수 없으므로 한 번 직접 설정한다.
- **README 배지:** README 위쪽에 배지를 단다.

  ```markdown
  [![commit tree](https://img.shields.io/badge/gittree-commit_tree-c5f23a?labelColor=111)](https://사용자.github.io/저장소/)
  ```

- **실행 요약:** 재사용 워크플로는 실행마다 요약 화면에 트리 링크를 남긴다.

## 생성만 쓰기

생성만 자기 워크플로에 끼우려면 컴포지트 액션을 부른다. checkout에는 `fetch-depth: 0`이 꼭 있어야 한다.

```yaml
- uses: actions/checkout@v7
  with: { fetch-depth: 0 }
- id: tree
  uses: IlsanYasKing/gittree@v0.3
  with: { theme: grain-lime, include-code: false, output: site/index.html }
- run: echo "${{ steps.tree.outputs.html }} (${{ steps.tree.outputs.commits }} commits)"
```
