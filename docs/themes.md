# 테마 (`themes/*.json`)

[← README](../README.md)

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
