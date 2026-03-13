// LM Studio Remote Monitor - VS Code Extension

const vscode = require('vscode');
const { MonitorViewProvider } = require('./monitorProvider');

function activate(context) {
  console.log('[LMS Monitor] Aktivasyon başladı');

  // ── Sidebar Provider ──────────────────────────────────────
  const monitorProvider = new MonitorViewProvider(context);

  context.subscriptions.push(
    vscode.window.registerWebviewViewProvider('lmstudio.monitorView', monitorProvider, { webviewOptions: { retainContextWhenHidden: true } })
  );

  // ── Commands ───────────────────────────────────────────────
  context.subscriptions.push(
    vscode.commands.registerCommand('lmstudio.showMonitor', () => vscode.commands.executeCommand('lmstudio.monitorView.focus'))
  );

  // VS Code açıldığında paneli otomatik aç (bağlantı olsun olmasın)
  setTimeout(() => {
    vscode.commands.executeCommand('lmstudio.monitorView.focus');
  }, 1000);

  vscode.window.showInformationMessage('⬡ LM Studio Monitor aktif!');
}

function deactivate() {
}

module.exports = { activate, deactivate };
