// Aba Acabamento: plano e aplicação de transições/efeitos POWER FX.
(() => {
  const $ = (id) => document.getElementById(id);
  if (!$('screen-finishing') || !window.powercut) return;

  let intensity = 'viral';
  let style = 'viral';
  let musicPath = null;
  let seed = Math.floor(Math.random() * 100000);
  let busy = false;
  let previewToken = 0;
  let source = null; // nome da timeline original, fixado na primeira prévia
  let progressId = null;

  const show = (el, on) => el.classList.toggle('finishing-hidden', !on);

  const params = () => {
    const p = { intensity, style, seed };
    if (source) p.source = source;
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
    const back = document.querySelector('#screen-finishing .back-button[data-target]');
    if (back) back.disabled = on;
    document.querySelectorAll('#finishingIntensity .seg, #finishingStyle .seg').forEach((b) => { b.disabled = on; });
  }

  function stopProgress() {
    if (progressId !== null) window.powercut.offProgress(progressId);
    progressId = null;
  }

  function listenProgress(onStatus) {
    stopProgress();
    progressId = window.powercut.onProgress((data) => {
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
    const look = r.look ? ` + look ${String(r.look).replace(/^PFX /, '')}` : '';
    return `${r.transitions} transições e ${r.effects} efeitos${nomes ? ' — ' + nomes : ''}${look}`;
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
      if (!source) source = r.timeline;
      $('finishingPreview').textContent = `"${r.timeline}": ${r.clips} clipes → ${resumoTexto(r)}`;
      if (r.avisos && r.avisos.length) $('finishingStatus').textContent = r.avisos.join(' ');
    } catch (e) {
      console.error('Finishing plan failed:', e);
      $('finishingPreview').textContent = '—';
      showError(e);
    } finally {
      stopProgress();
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
      if (!source) source = r.timeline;
      $('finishingPreview').textContent = `"${r.timeline}": ${resumoTexto(r)}`;
      const res = $('finishingResult');
      res.replaceChildren();
      const linha = (txt, negrito) => {
        const d = document.createElement('div');
        if (negrito) {
          d.append('Pronto em ');
          const b = document.createElement('b');
          b.textContent = negrito;
          d.append(b, `: ${txt}.`);
        } else {
          d.textContent = txt;
        }
        res.appendChild(d);
      };
      linha(resumoTexto(r), r.copy);
      if (r.fallbacks) linha(`${r.fallbacks} transições usaram a versão nativa do DaVinci.`);
      if (r.avisos && r.avisos.length) linha(r.avisos.join(' '));
      if (r.failed && r.failed.length) linha(`Não aplicados: ${r.failed.join(', ')}`);
      show(res, true);
      show($('finishingAgainBtn'), true);
      $('finishingFill').style.width = '100%';
      $('finishingStatus').textContent = 'Acabamento pronto';
    } catch (e) {
      console.error('Finishing apply failed:', e);
      showError(e);
    } finally {
      stopProgress();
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

  document.querySelectorAll('#finishingStyle .seg').forEach((b) => b.addEventListener('click', () => {
    if (busy) return;
    document.querySelectorAll('#finishingStyle .seg').forEach((x) => x.classList.remove('active'));
    b.classList.add('active');
    style = b.dataset.value;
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

  function resetTela() {
    source = null;
    previewToken++;
    show($('finishingResult'), false);
    $('finishingResult').replaceChildren();
    show($('finishingAgainBtn'), false);
    clearStatus();
    $('finishingFill').style.width = '0%';
    $('finishingPreview').textContent = '—';
  }

  // Ao entrar na tela (pela lista de tarefas): estado limpo e prévia nova.
  document.querySelectorAll('.task-row[data-target="screen-finishing"]').forEach((row) => {
    row.addEventListener('click', () => { resetTela(); atualizarPrevia(); });
  });

  // Ao sair, esquece a timeline original para poder escolher outra da próxima vez.
  const voltar = document.querySelector('#screen-finishing .back-button[data-target]');
  if (voltar) voltar.addEventListener('click', () => { if (!busy) resetTela(); });
})();
