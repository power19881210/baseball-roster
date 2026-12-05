// 棒球隊管理與報名系統 V1.5 桌面程式（Electron）
const { app, BrowserWindow, Menu, shell } = require('electron');
const path = require('path');

if (!app.requestSingleInstanceLock()) { app.quit(); }
let win = null;

function createWindow() {
  win = new BrowserWindow({
    width: 1366, height: 900, minWidth: 900, minHeight: 600,
    title: '棒球隊管理與報名系統',
    icon: path.join(__dirname, 'build', 'icon.png'),
    backgroundColor: '#eef3ec',
    webPreferences: { contextIsolation: true, nodeIntegration: false, sandbox: true, spellcheck: false }
  });
  win.loadFile(path.join(__dirname, 'app', 'index.html'));
  // 外部連結用預設瀏覽器開啟
  win.webContents.setWindowOpenHandler(({ url }) => { if (/^https?:/.test(url)) shell.openExternal(url); return { action: 'deny' }; });
  win.webContents.on('will-navigate', (e, url) => { if (!url.startsWith('file:')) { e.preventDefault(); shell.openExternal(url); } });
}

const isMac = process.platform === 'darwin';
const menu = Menu.buildFromTemplate([
  ...(isMac ? [{ label: app.name, submenu: [{ role: 'about', label: '關於棒球隊管理與報名系統' }, { type: 'separator' }, { role: 'hide', label: '隱藏' }, { role: 'quit', label: '結束' }] }] : []),
  { label: '檔案', submenu: [isMac ? { role: 'close', label: '關閉視窗' } : { role: 'quit', label: '結束' }] },
  { label: '編輯', submenu: [{ role: 'undo', label: '復原' }, { role: 'redo', label: '重做' }, { type: 'separator' }, { role: 'cut', label: '剪下' }, { role: 'copy', label: '複製' }, { role: 'paste', label: '貼上' }, { role: 'selectAll', label: '全選' }] },
  { label: '檢視', submenu: [{ role: 'reload', label: '重新整理' }, { type: 'separator' }, { role: 'resetZoom', label: '實際大小' }, { role: 'zoomIn', label: '放大' }, { role: 'zoomOut', label: '縮小' }, { type: 'separator' }, { role: 'togglefullscreen', label: '全螢幕' }] },
  { label: '說明', submenu: [{ label: '資料存放位置', click: () => shell.openPath(app.getPath('userData')) }, { type: 'separator' }, { label: '關於本系統', click: () => app.showAboutPanel() }, { label: '聯絡作者（yuhungcareu@gmail.com）', click: () => shell.openExternal('mailto:yuhungcareu@gmail.com') }] }
]);

app.setAboutPanelOptions({ applicationName: '棒球隊管理與報名系統', applicationVersion: app.getVersion(), copyright: '設計：屏東縣復興國小 專輔老師 張育宏 與 Claude 共同協作\nyuhungcareu@gmail.com\n本程式免費使用，請勿拿來營利。' });
app.whenReady().then(() => { Menu.setApplicationMenu(menu); createWindow(); });
app.on('second-instance', () => { if (win) { if (win.isMinimized()) win.restore(); win.focus(); } });
app.on('activate', () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });
app.on('window-all-closed', () => { if (!isMac) app.quit(); });
