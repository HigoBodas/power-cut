// Aba Acabamento: plano e aplicação de transições/efeitos POWER FX.
(() => {
  const $ = (id) => document.getElementById(id);
  if (!$('screen-finishing') || !window.powercut) return;

  let intensity = 'viral';
  let musicPath = null;
  let seed = Math.floor(Math.random() * 100000);
  let busy = false;
  let previewToken = 0;

  const show = (el, on) => el.classList.toggle('finishing-hidden', !on);

  const params = () => {
    const p = { intensity, seed };
    if (musicPath) p.music_path = musicPath;
    return p;
  };

  function errorText(e) {
    const raw = (e && e.message) ? e.message : String(e || 'erro desconhecido');
    return raw.replace(/^Error invoking remote method '[^']*':\s*/, '').replace(/^Error:\s*/, '');
  }

  function setBusy(on) {
    busy = on;
    $('finishingApplyBtn').disabled = on;
    $('finishingAgainBtn').disabled = on;
    $('finishingMusicBtn').disabled = on;
    $('finishingMusicClear').disabled = on;
    document.querySelectorAll('#finishingIntensity .seg').forEach((b) => { b.disabled = on; });
  }

  function listenProgress(onStatus) {
    window.powercut.removeProgressListener();
    window.powercut.onProgress((data) => {
      const p = data && data.progress;
      if (!p || p.stage !== 'finishing') return;
      const pct = Math.round((p.percent || 0) * 100);
      $('finishingFill').style.width = `${pct}%`;
      onStatus(`${pct}% — ${p.status || ''}`);
    });
  }

  function resumoTexto(r) {
    const nomes = Object.entries(r.by_name || {})
      .map(([n, q]) => `${n.replace(/^PFX /, '')} ×${q}`).join(' · ');
    return `${r.transitions} transições e ${r.effects} efeitos${nomes ? ' — ' + nomes : ''}`;
  }

  function showError(e) {
    const status = $('finishingStatus');
    status.textContent = `Não deu para terminar: ${errorText(e)}`;
    status.classList.add('is-error');
  }

  function clearStatus() {
    const status = $('finishingStatus');
    status.textContent = '';
    status.classList.remove('is-error');
  }

  async function atualizarPrevia() {
    if (busy) return;
    const token = ++previewToken;
    clearStatus();
    $('finishingFill').style.width = '0%';
    $('finishingPreview').textContent = 'Lendo a timeline...';
    setBusy(true);
    listenProgress((t) => { if (token === previewToken) $('finishingPreview').textContent = t; });
    try {
      const r = await window.powercut.finishingPlan(params());
      if (token !== previewToken) return;
      $('finishingPreview').textContent = `"${r.timeline}": ${r.clips} clipes → ${resumoTexto(r)}`;
    } catch (e) {
      console.error('Finishing plan failed:', e);
      $('finishingPreview').textContent = '—';
      showError(e);
    } finally {
      window.powercut.removeProgressListener();
      $('finishingFill').style.width = '0%';
      setBusy(false);
    }
  }

  async function aplicar() {
    if (busy) return;
    previewToken++;
    setBusy(true);
    clearStatus();
    show($('finishingResult'), false);
    $('finishingFill').style.width = '0%';
    listenProgress((t) => { $('finishingStatus').textContent = t; });
    try {
      const r = await window.powercut.finishingApply(params());
      const falhas = r.failed && r.failed.length ? `<br>Não aplicados: ${r.failed.join(', ')}` : '';
      const reserva = r.fallbacks ? `<br>${r.fallbacks} transições usaram a versão nativa do DaVinci.` : '';
      const res = $('finishingResult');
      res.innerHTML = `Pronto em <b></b>: ${resumoTexto(r)}.${reserva}${falhas}`;
      res.querySelector('b').textContent = r.copy;
      show(res, true);
      show($('finishingAgainBtn'), true);
      $('finishingFill').style.width = '100%';
      $('finishingStatus').textContent = 'Acabamento pronto';
    } catch (e) {
      console.error('Finishing apply failed:', e);
      showError(e);
    } finally {
      window.powercut.removeProgressListener();
      setBusy(false);
    }
  }

  document.querySelectorAll('#finishingIntensity .seg').forEach((b) => b.addEventListener('click', () => {
    if (busy) return;
    document.querySelectorAll('#finishingIntensity .seg').forEach((x) => x.classList.remove('active'));
    b.classList.add('active');
    intensity = b.dataset.value;
    show($('finishingAgainBtn'), false);
    atualizarPrevia();
  }));

  $('finishingApplyBtn').addEventListener('click', aplicar);
  $('finishingAgainBtn').addEventListener('click', () => { seed += 1; aplicar(); });

  $('finishingMusicBtn').addEventListener('click', async () => {
    if (busy) return;
    try {
      const result = await window.powercut.openFileDialog({
        properties: ['openFile'],
        filters: [{ name: 'Áudio', extensions: ['mp3', 'wav', 'm4a', 'aac', 'flac'] }],
      });
      if (!result.canceled && result.filePaths && result.filePaths.length > 0) {
        musicPath = result.filePaths[0];
        $('finishingMusicName').textContent = musicPath.split(/[/\\]/).pop();
        show($('finishingMusicClear'), true);
        show($('finishingAgainBtn'), false);
        atualizarPrevia();
      }
    } catch (e) {
      console.error('Music pick failed:', e);
      showError(e);
    }
  });

  $('finishingMusicClear').addEventListener('click', () => {
    if (busy) return;
    musicPath = null;
    $('finishingMusicName').textContent = 'Nenhuma música';
    show($('finishingMusicClear'), false);
    atualizarPrevia();
  });

  // Ao entrar na tela (pela lista de tarefas), recalcula a prévia.
  document.querySelectorAll('.task-row[data-target="screen-finishing"]').forEach((row) => {
    row.addEventListener('click', atualizarPrevia);
  });
})();
