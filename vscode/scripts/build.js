/* 저장소 루트의 생성기·렌더러·테마를 확장 폴더의 lib/로 복사한다. 패키징 전에 실행한다. */
'use strict';
const fs = require('fs');
const path = require('path');

const root = path.resolve(__dirname, '..', '..');
const lib = path.resolve(__dirname, '..', 'lib');
fs.rmSync(lib, {recursive: true, force: true});
fs.mkdirSync(path.join(lib, 'themes'), {recursive: true});
for (const f of ['gittree.js', 'template.html']) fs.copyFileSync(path.join(root, f), path.join(lib, f));
for (const f of fs.readdirSync(path.join(root, 'themes'))) {
  if (f.endsWith('.json')) fs.copyFileSync(path.join(root, 'themes', f), path.join(lib, 'themes', f));
}
console.log('lib/ 준비됨:', fs.readdirSync(lib).join(', '));
