// Preload script — exposes a minimal API to the renderer.
// IPC bridge connection to the Python backend.
const { contextBridge, ipcRenderer } = require('electron');

const progressHandlers = new Map();
let progressSeq = 0;

contextBridge.exposeInMainWorld('powercut', {
  checkResolve: () => ipcRenderer.invoke('bridge:request', 'check_resolve', {}),
  getTimelineInfo: () => ipcRenderer.invoke('bridge:request', 'get_timeline_info', {}),
  analyze: (config, onProgress) => {
    return ipcRenderer.invoke('bridge:request', 'analyze', config);
  },
  cancelAnalysis: () => ipcRenderer.invoke('bridge:request', 'cancel_analysis', {}),
  finalizeChoice: (candidateName, finalName) => ipcRenderer.invoke('bridge:request', 'finalize_choice', { candidate_name: candidateName, final_name: finalName }),
  generateCaptions: (filePath, style = "padrao") => ipcRenderer.invoke('bridge:request', 'generate_captions', { file_path: filePath, style }),
  listBins: () => ipcRenderer.invoke('bridge:request', 'list_bins', {}),
  finishingPlan: (params) => ipcRenderer.invoke('bridge:request', 'finishing_plan', params),
  finishingApply: (params) => ipcRenderer.invoke('bridge:request', 'finishing_apply', params),
  dronePlan: (params) => ipcRenderer.invoke('bridge:request', 'drone_plan', params),
  droneApply: (params) => ipcRenderer.invoke('bridge:request', 'drone_apply', params),
  ping: () => ipcRenderer.invoke('bridge:request', 'ping', {}),
  previewMediaOrganization: () => ipcRenderer.invoke('bridge:request', 'preview_media_organization', {}),
  applyMediaOrganization: () => ipcRenderer.invoke('bridge:request', 'apply_media_organization', {}),
  onProgress: (callback) => {
    const handler = (_event, data) => callback(data);
    ipcRenderer.on('bridge:progress', handler);
    const id = ++progressSeq;
    progressHandlers.set(id, handler);
    return id;
  },
  offProgress: (id) => {
    const handler = progressHandlers.get(id);
    if (handler) ipcRenderer.removeListener('bridge:progress', handler);
    progressHandlers.delete(id);
  },
  removeProgressListener: () => { progressHandlers.clear(); ipcRenderer.removeAllListeners('bridge:progress'); },
  openFileDialog: (options) => ipcRenderer.invoke('dialog:openFile', options),
});
