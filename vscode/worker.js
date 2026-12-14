/* 생성기를 확장 호스트와 다른 스레드에서 돌린다(큰 저장소에서도 편집기가 멈추지 않게). */
'use strict';
const {parentPort, workerData} = require('worker_threads');
const fs = require('fs');
const path = require('path');

const local = path.join(__dirname, 'lib', 'gittree.js');
const {generate} = require(fs.existsSync(local) ? local : path.join(__dirname, '..', 'gittree.js'));
try {
  const r = generate(workerData.root, workerData.opts);
  parentPort.postMessage({ok: true, html: r.html, commits: r.commits});
} catch (e) {
  parentPort.postMessage({ok: false, error: e.message});
}
