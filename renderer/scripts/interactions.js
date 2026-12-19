(function() {
  // Utility for Blur Flip animation
  function updateTextWithBlur(element, newText) {
    if (!element) return;
    if (element.classList.contains('text-blur-flip') && element.textContent !== newText) {
      element.classList.add('animating-out');
      setTimeout(() => {
        element.textContent = newText;
        element.classList.remove('animating-out');
      }, 350); // Matches CSS transition duration
    } else {
      element.textContent = newText;
    }
  }

  // --- Option card selection ---
  document.querySelectorAll('.cards-row').forEach(row => {
    row.querySelectorAll('.option-card').forEach(card => {
      card.addEventListener('click', () => {
        row.querySelectorAll('.option-card').forEach(c => c.classList.remove('selected'));
        card.classList.add('selected');
      });
    });
  });

  // --- Preset button selection ---
  document.querySelectorAll('.preset-row').forEach(row => {
    row.querySelectorAll('.preset-button').forEach(btn => {
      btn.addEventListener('click', () => {
        row.querySelectorAll('.preset-button').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
      });
    });
  });

  // --- Scope toggle ---
  const scopeWhole = document.getElementById('scopeWhole');
  const scopeInOut = document.getElementById('scopeInOut');
  if (scopeWhole && scopeInOut) {
    scopeWhole.addEventListener('click', () => {
      scopeWhole.classList.add('active');
      scopeInOut.classList.remove('active');
    });
    scopeInOut.addEventListener('click', () => {
      scopeInOut.classList.add('active');
      scopeWhole.classList.remove('active');
    });
  }

  // --- Music toggle ---
  const musicToggle = document.getElementById('musicToggle');
  const musicChooseBtn = document.getElementById('musicChooseBtn');
  if (musicToggle && musicChooseBtn) {
    musicToggle.addEventListener('change', () => {
      musicChooseBtn.disabled = !musicToggle.checked;
    });
  }

  // --- Reference Video toggle ---
  const referenceToggle = document.getElementById('referenceToggle');
  const referenceChooseBtn = document.getElementById('referenceChooseBtn');
  const referenceStatus = document.getElementById('referenceStatus');
  let selectedReferenceVideo = null;
  
  if (referenceToggle && referenceChooseBtn) {
    referenceToggle.addEventListener('change', () => {
      referenceChooseBtn.disabled = !referenceToggle.checked;
      if (!referenceToggle.checked) {
        selectedReferenceVideo = null;
        if (referenceStatus) updateTextWithBlur(referenceStatus, 'Nenhum vídeo selecionado');
      }
    });

    referenceChooseBtn.addEventListener('click', async () => {
      if (window.powercut && window.powercut.openFileDialog) {
        try {
          const result = await window.powercut.openFileDialog({
            properties: ['openFile'],
            filters: [{ name: 'Videos', extensions: ['mp4', 'mov', 'mkv'] }]
          });
          if (!result.canceled && result.filePaths && result.filePaths.length > 0) {
            selectedReferenceVideo = result.filePaths[0];
            const fileName = selectedReferenceVideo.split(/[/\\]/).pop();
            if (referenceStatus) updateTextWithBlur(referenceStatus, fileName);
          }
        } catch (e) {
          console.error("Failed to select video:", e);
        }
      }
    });
  }

  // --- Pin button toggle ---
  const pinButton = document.getElementById('pinButton');
  if (pinButton) {
    pinButton.addEventListener('click', () => {
      pinButton.classList.toggle('active');
    });
  }

  const processProgress = document.getElementById('processProgress');
  const processResults = document.getElementById('processResults');

  // --- Choose button (mock + real) ---
  document.querySelectorAll('.btn-choose').forEach((btn, index) => {
    btn.addEventListener('click', async () => {
      const optionNames = ['A', 'B', 'C', 'D'];
      const candidateName = `Opção ${optionNames[index]}`;
      const finalName = `Corte Final ${optionNames[index]}`;
      
      btn.textContent = '...';
      btn.disabled = true;
      btn.style.opacity = '0.5';

      try {
        if (window.powercut) {
          await window.powercut.finalizeChoice(candidateName, finalName);
        }
        btn.textContent = '✓ Criada';
      } catch (e) {
        console.error("Finalize failed:", e);
        btn.textContent = 'Erro';
      }
    });
  });

  // --- Status box mock toggle & real polling ---
  const statusBox = document.getElementById('statusBox');
  const statusText = document.getElementById('statusText');
  
  if (statusBox) {
    statusBox.addEventListener('click', () => {
      if (statusBox.classList.contains('waiting')) {
        statusBox.classList.remove('waiting');
        statusBox.classList.add('connected');
        updateTextWithBlur(statusText, 'Conectado — projeto "Projeto Demo" (Mock)');
      } else {
        statusBox.classList.remove('connected');
        statusBox.classList.add('waiting');
        updateTextWithBlur(statusText, 'AGUARDANDO O DAVINCI RESOLVE...');
      }
    });
  }

  // --- REAL BACKEND INTEGRATION ---
  if (window.powercut) {
    async function fetchBins() {
      try {
        const res = await window.powercut.listBins();
        if (res && res.bins) {
          const select = document.getElementById('sourceSelect');
          if (select) {
            // save selected value
            const currentVal = select.value;
            select.innerHTML = '';
            const defaultOpt = document.createElement('option');
            defaultOpt.value = 'timeline';
            defaultOpt.textContent = 'Timeline ativa';
            select.appendChild(defaultOpt);
            res.bins.forEach(b => {
              const opt = document.createElement('option');
              opt.value = b;
              opt.textContent = b;
              select.appendChild(opt);
            });
            // restore if possible
            if (currentVal && currentVal !== 'timeline' && res.bins.includes(currentVal)) {
              select.value = currentVal;
            }
          }
        }
      } catch (e) {
        console.error("fetchBins error:", e);
      }
    }

    async function pollResolve() {
      try {
        const result = await window.powercut.checkResolve();
        if (result && result.connected) {
          if (statusBox.classList.contains('waiting')) {
            statusBox.classList.remove('waiting');
            statusBox.classList.add('connected');
            updateTextWithBlur(statusText, `Conectado — projeto "${result.project_name || 'Desconhecido'}"`);
            fetchBins();
          } else {
            // Periodically refresh bins if still connected
            fetchBins();
          }
        } else {
          if (statusBox.classList.contains('connected') && !statusText.textContent.includes('(Mock)')) {
            statusBox.classList.remove('connected');
            statusBox.classList.add('waiting');
            updateTextWithBlur(statusText, 'AGUARDANDO O DAVINCI RESOLVE...');
          }
        }
      } catch (e) {
        // ignore polling errors
      }
      setTimeout(pollResolve, 3000);
    }
    pollResolve();

    const cancelBtn = document.getElementById('cancelBtn');

    // Se a análise falha, a tela não pode ficar presa no "Cancelar análise":
    // mostra o motivo e troca o botão por "Voltar".
    function showAnalysisError(e) {
      const raw = (e && e.message) ? e.message : String(e || 'erro desconhecido');
      const msg = raw.replace(/^Error invoking remote method '[^']*':\s*/, '').replace(/^Error:\s*/, '');
      const status = document.querySelector('.progress-status');
      if (status) {
        status.textContent = `Não deu para terminar: ${msg}`;
        status.classList.add('is-error');
      }
      const eta = document.querySelector('.progress-eta');
      if (eta) eta.textContent = '';
      if (cancelBtn) {
        cancelBtn.textContent = 'Voltar';
        cancelBtn.dataset.mode = 'back';
      }
    }

    function resetProgressCard() {
      const status = document.querySelector('.progress-status');
      if (status) {
        status.textContent = 'Preparando análise...';
        status.classList.remove('is-error');
      }
      const eta = document.querySelector('.progress-eta');
      if (eta) eta.textContent = '⏳ Tempo restante: calculando…';
      if (cancelBtn) {
        cancelBtn.textContent = 'Cancelar análise';
        delete cancelBtn.dataset.mode;
      }
    }

    const analyzeBtn = document.getElementById('analyzeBtn');
    if (analyzeBtn) {
      analyzeBtn.addEventListener('click', async () => {
        const engineCard = document.querySelector('.cards-row .option-card.selected[data-engine]');
        const durationCard = document.querySelector('.cards-row .option-card.selected[data-duration]');
        const scopeInOutBtn = document.getElementById('scopeInOut');
        const sourceSelect = document.getElementById('sourceSelect');
        
        const config = {
          engine: engineCard ? engineCard.dataset.engine : 'A',
          duration: durationCard ? durationCard.dataset.duration : 'short',
          scope: scopeInOutBtn && scopeInOutBtn.classList.contains('active') ? 'in_out' : 'whole',
          source: sourceSelect ? sourceSelect.value : 'timeline',
          reference_video_path: selectedReferenceVideo
        };
        
        if (processProgress && processResults) {
          processResults.classList.add('hidden');
          processProgress.classList.remove('hidden');
        }
        resetProgressCard();
        
        const STAGE_ORDER = ['fetch', 'scoring', 'options', 'timelines'];
        window.powercut.onProgress((data) => {
          // bridge.py manda { id, progress: { stage, percent, status } } — percent
          // é uma fração 0..1 dentro da ETAPA atual, não um percentual global.
          const progress = data && data.progress;
          if (!progress) return;

          const progressFill = document.getElementById('progressFill');
          const progressStatus = document.querySelector('.progress-status');
          const percentInt = Math.round((progress.percent || 0) * 100);
          if (progressFill) progressFill.style.width = `${percentInt}%`;
          if (progressStatus) progressStatus.textContent = progress.status || `Analisando... ${percentInt}%`;

          const stageEls = document.querySelectorAll('.process-state#processProgress .stage');
          const currentIndex = STAGE_ORDER.indexOf(progress.stage);
          stageEls.forEach((el, i) => {
            const dot = el.querySelector('.stage-dot');
            el.classList.remove('completed', 'active', 'pending');
            if (currentIndex === -1) return;
            if (i < currentIndex) {
              el.classList.add('completed');
              if (dot) dot.textContent = '✓';
            } else if (i === currentIndex) {
              el.classList.add('active');
              if (dot) dot.textContent = '●';
            } else {
              el.classList.add('pending');
              if (dot) dot.textContent = '○';
            }
          });

          // Tempo restante: o motor manda `eta` na pontuação (a etapa longa);
          // depois dela só faltam passos curtos.
          const etaEl = document.querySelector('.progress-eta');
          if (etaEl) {
            if (progress.eta) {
              etaEl.textContent = `⏳ Tempo restante: ${progress.eta}`;
            } else if (progress.stage === 'options' || progress.stage === 'timelines') {
              etaEl.textContent = '⏳ Quase pronto: finalizando…';
            } else if (progress.stage === 'fetch') {
              etaEl.textContent = '⏳ Tempo restante: calculando…';
            }
          }

          if (progress.time_saved) {
            const timeSavedEl = document.querySelector('.progress-time-saved');
            if (timeSavedEl) timeSavedEl.textContent = `⏱ Tempo economizado: ${progress.time_saved}`;
          }
        });
        
        try {
          await window.powercut.analyze(config);
          if (processProgress && processResults) {
            processProgress.classList.add('hidden');
            processResults.classList.remove('hidden');
          }
        } catch (e) {
          console.error("Analysis failed:", e);
          showAnalysisError(e);
        } finally {
          window.powercut.removeProgressListener();
        }
      });
    }

    if (cancelBtn) {
      cancelBtn.addEventListener('click', async () => {
        if (cancelBtn.dataset.mode === 'back') {
          resetProgressCard();
          if (window.showScreen) window.showScreen('screen-review');
          return;
        }
        try {
          await window.powercut.cancelAnalysis();
        } catch (e) {
          console.error("Cancel failed:", e);
        }
      });
    }

    const captionsChooseBtn = document.getElementById('captionsChooseBtn');
    const captionsStatus = document.getElementById('captionsStatus');
    if (captionsChooseBtn) {
      captionsChooseBtn.addEventListener('click', async () => {
        try {
          const result = await window.powercut.openFileDialog({
            properties: ['openFile'],
            filters: [{ name: 'Media', extensions: ['mp4', 'mov', 'wav', 'mp3'] }]
          });
          
          if (!result.canceled && result.filePaths.length > 0) {
            const filePath = result.filePaths[0];
            if (captionsStatus) updateTextWithBlur(captionsStatus, 'Gerando legendas...');
            
            const styleSelect = document.getElementById('captionStyleSelect');
            const style = styleSelect ? styleSelect.value : "padrao";

            await window.powercut.generateCaptions(filePath, style);
            
            if (captionsStatus) updateTextWithBlur(captionsStatus, 'Legendas geradas com sucesso!');
          }
        } catch (e) {
          console.error("Captions failed:", e);
          if (captionsStatus) updateTextWithBlur(captionsStatus, 'Erro ao gerar legendas.');
        }
      });
    }

    const organizerPreviewBtn = document.getElementById('organizerPreviewBtn');
    const organizerApplyBtn = document.getElementById('organizerApplyBtn');
    const organizerCancelBtn = document.getElementById('organizerCancelBtn');
    const organizerStatus = document.getElementById('organizerStatus');
    const organizerPreviewArea = document.getElementById('organizerPreviewArea');
    const organizerActionsArea = document.getElementById('organizerActionsArea');
    const organizerTreePre = document.getElementById('organizerTreePre');
    
    if (organizerPreviewBtn) {
      organizerPreviewBtn.addEventListener('click', async () => {
        try {
          if (organizerStatus) updateTextWithBlur(organizerStatus, 'Vasculhando projeto (pode demorar)...');
          organizerPreviewBtn.disabled = true;
          
          // Assuming bridge.py exposes these over window.powercut (need to add to preload if not, but we can do IPC directly)
          // Wait, interactions.js uses window.powercut.
          // Let's call IPC directly if there is no wrapper, or we can use window.powercut.invokeRPC if available.
          // I will use window.powercut.invokeIPC if it exists or we can just hope it's mapped in preload.js.
          // Actually, let's look at preload.js to see how methods are exposed.
          const res = await window.powercut.previewMediaOrganization();
          
          if (res && res.tree) {
            organizerPreviewArea.classList.remove('hidden');
            organizerActionsArea.classList.remove('hidden');
            if (organizerStatus) updateTextWithBlur(organizerStatus, 'Sugestão de organização pronta para revisão.');
            organizerTreePre.textContent = JSON.stringify(res.tree, null, 2);
          }
        } catch (e) {
          console.error("Preview failed:", e);
          if (organizerStatus) updateTextWithBlur(organizerStatus, 'Erro ao vasculhar o projeto.');
        } finally {
          organizerPreviewBtn.disabled = false;
        }
      });
    }

    if (organizerCancelBtn) {
      organizerCancelBtn.addEventListener('click', () => {
        organizerPreviewArea.classList.add('hidden');
        organizerActionsArea.classList.add('hidden');
        if (organizerStatus) updateTextWithBlur(organizerStatus, '');
        organizerTreePre.textContent = '';
      });
    }

    if (organizerApplyBtn) {
      organizerApplyBtn.addEventListener('click', async () => {
        try {
          organizerApplyBtn.disabled = true;
          if (organizerStatus) updateTextWithBlur(organizerStatus, 'Aplicando organização...');
          
          await window.powercut.applyMediaOrganization();
          
          if (organizerStatus) updateTextWithBlur(organizerStatus, 'Organização aplicada com sucesso!');
          organizerPreviewArea.classList.add('hidden');
          organizerActionsArea.classList.add('hidden');
        } catch (e) {
          console.error("Apply failed:", e);
          if (organizerStatus) updateTextWithBlur(organizerStatus, 'Erro ao aplicar organização.');
        } finally {
          organizerApplyBtn.disabled = false;
        }
      });
    }
  }
})();
