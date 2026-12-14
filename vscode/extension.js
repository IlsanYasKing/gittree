/* gittree VS Code 확장: 작업 폴더의 git 기록으로 트리를 만들어 웹뷰 패널에 띄운다. */
'use strict';
const vscode = require('vscode');
const path = require('path');
const {Worker} = require('worker_threads');

let panel = null, current = null;

function build(root) {
  const cfg = vscode.workspace.getConfiguration('gittree');
  const theme = cfg.get('theme') || undefined;
  const opts = {theme: theme && theme.endsWith('.json') && !path.isAbsolute(theme) ? path.join(root, theme) : theme,
                noCode: !cfg.get('includeCode')};
  return new Promise((resolve, reject) => {
    const w = new Worker(path.join(__dirname, 'worker.js'), {workerData: {root, opts}});
    w.once('message', m => (m.ok ? resolve(m) : reject(new Error(m.error))));
    w.once('error', reject);
    w.once('exit', code => code && reject(new Error(`생성 작업이 끝나지 못했다(코드 ${code})`)));
  });
}

async function pickRoot() {
  const folders = vscode.workspace.workspaceFolders || [];
  if (!folders.length) { vscode.window.showWarningMessage('gittree: 열린 폴더가 없다. git 저장소 폴더를 먼저 연다.'); return null; }
  if (folders.length === 1) return folders[0].uri.fsPath;
  const f = await vscode.window.showWorkspaceFolderPick({placeHolder: '트리를 볼 저장소'});
  return f ? f.uri.fsPath : null;
}

async function show(root) {
  const name = path.basename(root);
  const r = await vscode.window.withProgress(
    {location: vscode.ProgressLocation.Notification, title: `gittree: ${name} 기록 읽는 중`},
    () => build(root));
  if (!panel) {
    panel = vscode.window.createWebviewPanel('gittree', `gittree: ${name}`, vscode.ViewColumn.Active,
      {enableScripts: true, retainContextWhenHidden: true});
    panel.onDidDispose(() => { panel = null; current = null; });
  }
  current = root;
  panel.title = `gittree: ${name}`;
  panel.webview.html = r.html;
  panel.reveal();
}

async function run(root) {
  try {
    if (root) await show(root);
  } catch (e) {
    vscode.window.showErrorMessage(`gittree: ${e.message}`);
  }
}

function activate(context) {
  context.subscriptions.push(
    vscode.commands.registerCommand('gittree.open', async () => run(await pickRoot())),
    vscode.commands.registerCommand('gittree.refresh', async () => run(current || await pickRoot())));
}

function deactivate() {}

module.exports = {activate, deactivate};
