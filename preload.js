// Preload script — exposes a minimal API to the renderer.
// IPC bridge connection to the Python backend.
const { contextBridge, ipcRenderer } = require('electron');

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
  ping: () => ipcRenderer.invoke('bridge:request', 'ping', {}),
  previewMediaOrganization: () => ipcRenderer.invoke('bridge:request', 'preview_media_organization', {}),
  applyMediaOrganization: () => ipcRenderer.invoke('bridge:request', 'apply_media_organization', {}),
  onProgress: (callback) => ipcRenderer.on('bridge:progress', (_event, data) => callback(data)),
  removeProgressListener: () => ipcRenderer.removeAllListeners('bridge:progress'),
  openFileDialog: (options) => ipcRenderer.invoke('dialog:openFile', options),
});
