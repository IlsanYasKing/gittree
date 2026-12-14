# VS Code 확장

[← README](../README.md)

`vscode/` 폴더가 VS Code 확장이다. 명령 팔레트(F1)에서 **gittree: 커밋 트리 열기**를 실행하면 열린 저장소의 트리가 패널로 뜬다. 생성은 `gittree.js`를 별도 스레드에서 돌리고, 그리기는 `template.html`을 그대로 쓴다. 설정은 `gittree.theme`, `gittree.includeCode`이며, 나머지는 저장소의 `.gittree.json`을 따른다.

## 설치

[점검 결과 페이지](https://ilsanyasking.github.io/gittree/ci/)에서 `gittree.vsix`를 받아 VS Code의 확장 보기 → `…` → **VSIX에서 설치**를 고른다. 또는 `code --install-extension gittree.vsix`.

## 개발 모드

`vscode/` 폴더를 VS Code로 열고 `npm install` 후 F5를 누르면 확장이 들어간 새 창이 뜬다(`npm run build`가 생성기·렌더러·테마를 `vscode/lib/`로 복사한다).

## 자동 점검

push마다 GitHub Actions(`vscode.yml`)가 다음을 확인한다.

1. Python 판과 Node 판이 시험 저장소 여러 개에서 같은 데이터를 만드는지 비교한다(코드 저장소 포함, `--no-code` 포함).
2. 확장을 패키징하고, 실제 VS Code를 화면 없이 띄워 명령으로 트리를 연 뒤 노드 하나를 눌러 카드가 뜨는지 본다.
3. 화면 캡처, 오류 목록, 설치 파일(`gittree.vsix`)을 남긴다. main에서는 Pages의 `/ci/`에 올라간다.

## Node 판 생성기

`gittree.js`(Node 18 이상, 외부 패키지 없음)는 `gittree.py`와 옵션과 결과 데이터가 같다.

```
node gittree.js <저장소> -t paper -o 결과.html
```
