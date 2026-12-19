const { app, BrowserWindow, ipcMain, dialog } = require('electron');
const path = require('path');
const { spawn } = require('child_process');

let pythonProcess = null;
let mainWindow = null;
let requestIdCounter = 0;
const pendingRequests = new Map();

function createPythonProcess() {
  // O DaVinciResolveScript só importa com essas 3 variáveis setadas — sem
  // elas o bridge.py conecta "com sucesso" no sentido de não travar, mas
  // get_resolve_app() sempre falha e check_resolve fica reportando
  // connected:false pra sempre. O HypeCut.app original (launcher em
  // hypecut/HypeCut.app/Contents/MacOS/HypeCut) exporta exatamente isso
  // antes de rodar o Python — replicando aqui pro processo Python que o
  // Electron spawna.
  const resolveScriptApi = '/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting';
  const resolveEnv = {
    ...process.env,
    RESOLVE_SCRIPT_API: resolveScriptApi,
    RESOLVE_SCRIPT_LIB: '/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/Fusion/fusionscript.so',
    PYTHONPATH: `${process.env.PYTHONPATH || ''}:${resolveScriptApi}/Modules/`
  };

  pythonProcess = spawn('python3', ['bridge.py'], {
    cwd: __dirname,
    stdio: ['pipe', 'pipe', 'pipe'],
    env: resolveEnv
  });

  let buffer = '';

  pythonProcess.stdout.on('data', (data) => {
    buffer += data.toString();
    let newlineIndex;
    while ((newlineIndex = buffer.indexOf('\n')) !== -1) {
      const line = buffer.slice(0, newlineIndex);
      buffer = buffer.slice(newlineIndex + 1);
      if (!line.trim()) continue;
      
      try {
        const msg = JSON.parse(line);
        if (msg.progress && mainWindow) {
          // Progress update — forward to renderer, but don't resolve the request yet
          mainWindow.webContents.send('bridge:progress', msg);
        }
        if (msg.result !== undefined || msg.error) {
          const req = pendingRequests.get(msg.id);
          if (req) {
            if (msg.error) {
              req.reject(new Error(msg.error.message || JSON.stringify(msg.error)));
            } else {
              req.resolve(msg.result);
            }
            pendingRequests.delete(msg.id);
          }
        }
      } catch (e) {
        console.error('Failed to parse Python message:', line, e);
      }
    }
  });

  pythonProcess.stderr.on('data', (data) => {
    console.error(`Python stderr: ${data}`);
  });

  pythonProcess.on('close', (code) => {
    console.log(`Python process exited with code ${code}`);
    pythonProcess = null;
    // Ninguém mais vai responder: libera toda a UI que ficou esperando.
    for (const [, req] of pendingRequests) {
      req.reject(new Error('O motor do Power Cut parou. Feche e abra o app de novo.'));
    }
    pendingRequests.clear();
  });
}

function sendRequest(method, params = {}) {
  return new Promise((resolve, reject) => {
    if (!pythonProcess) {
      return reject(new Error('Python process is not running'));
    }

    const id = ++requestIdCounter;
    pendingRequests.set(id, { resolve, reject });

    const payload = JSON.stringify({ id, method, params }) + '\n';
    pythonProcess.stdin.write(payload);
  });
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 620,
    height: 740,
    minWidth: 520,
    minHeight: 600,
    backgroundColor: '#141414',
    titleBarStyle: 'hiddenInset',
    trafficLightPosition: { x: 16, y: 16 },
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js'),
    },
  });

  mainWindow.loadFile('renderer/index.html');
}

app.whenReady().then(() => {
  createPythonProcess();
  createWindow();

  ipcMain.handle('bridge:request', (event, method, params) => {
    return sendRequest(method, params);
  });

  ipcMain.handle('dialog:openFile', async (event, options) => {
    const result = await dialog.showOpenDialog(mainWindow, options);
    return result;
  });
});

app.on('window-all-closed', () => {
  app.quit();
});

app.on('will-quit', () => {
  if (pythonProcess) {
    pythonProcess.stdin.end();
    pythonProcess.kill('SIGKILL');
  }
});

app.on('activate', () => {
  if (BrowserWindow.getAllWindows().length === 0) createWindow();
});
