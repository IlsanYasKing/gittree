# gittree (VS Code)

열린 git 저장소의 커밋 기록을 탄성 트리로 보여 준다. 바뀐 양은 노드의 길이, 바뀐 영역은 방향이 된다.

## 사용

명령 팔레트(F1)에서 **gittree: 커밋 트리 열기**를 실행한다. 패널 위쪽의 새로 고침 버튼으로 다시 그린다.

## 설정

| 설정 | 기본값 | 뜻 |
|---|---|---|
| `gittree.theme` | (비움) | 테마 이름(grain-lime, paper, neon …) 또는 작업 폴더 기준 JSON 경로. 비우면 `.gittree.json`의 값 |
| `gittree.includeCode` | `true` | 바뀐 코드 조각을 넣어 코드 보기를 쓸 수 있게 한다 |

영역, 제외 경로 등은 저장소의 `.gittree.json`을 따른다. git 2.31 이상이 필요하다.
