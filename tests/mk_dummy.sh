#!/bin/bash
# 더미 저장소: 다양한 경우를 넣는다
set -e
R=$1; rm -rf "$R"; mkdir -p "$R"; cd "$R"
git init -q -b main
git config user.name t; git config user.email t@t
c(){ git add -A; git commit -q --allow-empty -m "$1" ${2:+-m "$2"}; }
mkdir -p src/core src/ui tests docs dist assets
printf 'a\nb\nc\n' > src/core/a.js; echo '# readme' > README.md
c "init: 첫 커밋" "- 뼈대"
git tag v0.1.0
for i in $(seq 1 60); do echo "line $i" >> src/core/a.js; done
c "feat: 엔진" "- 줄 추가
  이어지는 줄"
git tag v0.2
seq 1 500 | sed 's/^/ui /' > src/ui/view.js; echo 'test' > tests/t.js
c "feat: 화면" "본문 문단입니다.
- 화면 추가"
git tag v0.2.1; git tag also-this   # 한 커밋에 태그 두 개 + semver 아님
echo fix >> src/ui/view.js
c "fix: 고침"
git tag v1.0
c "docs: 빈 커밋"
head -c 3000 /dev/urandom > assets/logo.png
echo '<html>' > dist/index.html
c "build: 바이너리와 생성물"
git mv src/core/a.js src/core/engine.js
c "refactor: 이름 바꾸기"
git checkout -q -b side
echo side > src/ui/side.js; c "feat: 곁가지"
git checkout -q main
echo m >> README.md; c "docs: 본류"
git merge -q --no-ff side -m "merge: 곁가지 합침"
git tag release-2   # semver 아님
printf '한글 </script> <b>태그</b> "따옴표"\n' > docs/x.md
c "docs: 특수문자 </script>" "- <img src=x onerror=alert(1)>"
git tag v1.1
python3 -c "print('\n'.join('x'*80 for _ in range(20000)))" > src/core/big.js
c "feat: 큰 파일"
git tag v1.2
printf 'no newline' > 'src/ui/공백 이름.js'
c "feat: 공백 파일명"
git rm -q -r tests; c "chore: 테스트 삭제"
git tag v2.0
echo done
