// Aba Highlights de drone: prévia e montagem da cópia com os melhores trechos.
(() => {
  const $ = (id) => document.getElementById(id);
  if (!$('screen-drone') || !window.powercut) return;

  let duration = 60;
  let shot = 4;
  let busy = false;
  let previewToken = 0;
  let source = null; // nome da timeline original, fixado na primeira prévia
  let progressId = null;

  const show = (el, on) => el.classList.toggle('finishing-hidden', !on);

  const params = () => {
    const p = { duration, shot, look: $('droneLook').checked };
    if (source) p.source = source;
    return p;
  };

  function errorText(e) {
    const raw = (e && e.message) ? e.message : String(e || 'erro desconhecido');
    return raw.replace(/^Error invoking remote method '[^']*':\s*/, '').replace(/^Error:\s*/, '');
  }

  function setBusy(on) {
    busy = on;
    $('droneApplyBtn').disabled = on;
    $('droneLook').disabled = on;
    const back = document.querySelector('#screen-drone .back-button[data-target]');
    if (back) back.disabled = on;
    document.querySelectorAll('#droneDuration .seg, #droneShot .seg').forEach((b) => { b.disabled = on; });
  }

  function stopProgress() {
    if (progressId !== null) window.powercut.offProgress(progressId);
    progressId = null;
  }

  function listenProgress(onStatus) {
    stopProgress();
    progressId = window.powercut.onProgress((data) => {
      const p = data && data.progress;
      if (!p || p.stage !== 'drone') return;
      const pct = Math.round((p.percent || 0) * 100);
      $('droneFill').style.width = `${pct}%`;
      onStatus(`${pct}% — ${p.status || ''}`);
    });
  }

  function resumoTexto(r) {
    const fonte = r.drone_clips > 0
      ? `${r.drone_clips} ${r.drone_clips === 1 ? 'clipe de drone' : 'clipes de drone'}`
      : `${r.clips} clipes (nenhum de drone, usando todos)`;
    return `${fonte} → ${r.scenes} cenas, cerca de ${Math.round(r.seconds)} s`;
  }

  function showError(e) {
    const status = $('droneStatus');
    status.textContent = `Não deu para terminar: ${errorText(e)}`;
    status.classList.add('is-error');
  }

  function clearStatus() {
    const status = $('droneStatus');
    status.textContent = '';
    status.classList.remove('is-error');
  }

  async function atualizarPrevia() {
    if (busy) return;
    const token = ++previewToken;
    clearStatus();
    $('droneFill').style.width = '0%';
    $('dronePreview').textContent = 'Lendo a timeline...';
    setBusy(true);
    listenProgress((t) => { if (token === previewToken) $('dronePreview').textContent = t; });
    try {
      const r = await window.powercut.dronePlan(params());
      if (token !== previewToken) return;
      if (!source) source = r.timeline;
      $('dronePreview').textContent = `"${r.timeline}": ${resumoTexto(r)}`;
    } catch (e) {
      console.error('Drone plan failed:', e);
      $('dronePreview').textContent = '—';
      showError(e);
    } finally {
      stopProgress();
      $('droneFill').style.width = '0%';
      setBusy(false);
    }
  }

  async function montar() {
    if (busy) return;
    previewToken++;
    setBusy(true);
    clearStatus();
    show($('droneResult'), false);
    $('droneFill').style.width = '0%';
    listenProgress((t) => { $('droneStatus').textContent = t; });
    try {
      const r = await window.powercut.droneApply(params());
      if (!source) source = r.timeline;
      $('dronePreview').textContent = `"${r.timeline}": ${resumoTexto(r)}`;
      const res = $('droneResult');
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
      linha(`${r.scenes} cenas, cerca de ${Math.round(r.seconds)} s${r.look ? ' + look Cinema Frio' : ''}`, r.copy);
      if (r.failed && r.failed.length) linha(`Não aplicados: ${r.failed.join(', ')}`);
      show(res, true);
      $('droneFill').style.width = '100%';
      $('droneStatus').textContent = 'Highlights prontos';
    } catch (e) {
      console.error('Drone apply failed:', e);
      showError(e);
    } finally {
      stopProgress();
      setBusy(false);
    }
  }

  function ligarSeg(id, set) {
    document.querySelectorAll(`#${id} .seg`).forEach((b) => b.addEventListener('click', () => {
      if (busy) return;
      document.querySelectorAll(`#${id} .seg`).forEach((x) => x.classList.remove('active'));
      b.classList.add('active');
      set(parseInt(b.dataset.value, 10));
      atualizarPrevia();
    }));
  }
  ligarSeg('droneDuration', (v) => { duration = v; });
  ligarSeg('droneShot', (v) => { shot = v; });

  $('droneLook').addEventListener('change', () => { if (!busy) atualizarPrevia(); });
  $('droneApplyBtn').addEventListener('click', montar);

  function resetTela() {
    source = null;
    previewToken++;
    show($('droneResult'), false);
    $('droneResult').replaceChildren();
    clearStatus();
    $('droneFill').style.width = '0%';
    $('dronePreview').textContent = '—';
  }

  // Ao entrar na tela (pela lista de tarefas): estado limpo e prévia nova.
  document.querySelectorAll('.task-row[data-target="screen-drone"]').forEach((row) => {
    row.addEventListener('click', () => { resetTela(); atualizarPrevia(); });
  });

  // Ao sair, esquece a timeline original para poder escolher outra da próxima vez.
  const voltar = document.querySelector('#screen-drone .back-button[data-target]');
  if (voltar) voltar.addEventListener('click', () => { if (!busy) resetTela(); });
})();
