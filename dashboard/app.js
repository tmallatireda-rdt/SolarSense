/* SolarSense dashboard – application layer (cahier des charges §4, couche 4)
 * Fixed intrusion-detection station: connects to the broker over MQTT/WebSockets,
 * shows the station state and the camera zone in real time, the AI result and the
 * history, and sends arm / disarm / alarm-off commands. French / English.
 *
 * Settings come from /api/config (vision service) or from the URL:
 *   index.html?ws=wss://broker.hivemq.com:8884/mqtt&root=solarsense-g5
 */
(() => {
  // ------------------------------------------------------------------ i18n
  const I18N = {
    fr: {
      subtitle: "Station de détection d'intrusion · Groupe 5", alarm: 'ALARME', alarm_off: "Couper l'alarme",
      area: 'Zone surveillée', z_left: 'Gauche', z_center: 'Centre', z_right: 'Droite',
      t_detect: 'Détections (session)', t_alarms: 'Alarmes (session)', t_last: 'Dernière détection',
      arm: 'Armer', disarm: 'Désarmer', video: 'Vidéo en direct',
      video_none: 'Vidéo disponible quand le tableau de bord est servi par le service vision (port 5000).',
      ai: 'Identification IA', ai_wait: "En attente d'une détection…", conf: 'confiance',
      history: 'Historique', h_time: 'Heure', h_type: 'Type', h_detail: 'Détail',
      mqtt_on: 'MQTT connecté', mqtt_off: 'MQTT déconnecté', not_connected: 'Pas connecté au broker MQTT',
      armed: 'armé', disarmed: 'désarmé', night: '☾ nuit',
      s_watch: 'EN VEILLE', s_watch_sub: 'Aucune présence dans le champ de la caméra',
      s_seen: 'PRÉSENCE', s_seen_sub: 'Quelque chose bouge – confirmation en cours…',
      s_detected: 'INTRUSION DÉTECTÉE', s_detected_sub: 'Confirmée par la station – identification IA',
      s_alarm: 'ALARME', s_alarm_sub: 'Décidée par Node-RED (règle 5)',
      s_off: 'DÉSARMÉ', s_off_sub: 'La station observe mais ne déclenche rien',
      s_offline: 'HORS LIGNE', s_offline_sub: "Aucun message de la station ESP32",
      zone: { left: 'gauche', center: 'centre', right: 'droite' },
      stage: { yolo: 'YOLO (rapide)', llm: 'LLM', light: 'YOLO + visage/EfficientNet', sim: 'simulation' },
      ev: { detect: 'détection', clear: 'zone libre', armed: 'armé', disarmed: 'désarmé', tamper: 'sabotage',
            alarm_off: 'alarme coupée', ready: 'station prête' },
      ai_tag: 'IA', info: 'info', cmd: 'commande', in_zone: 'zone',
      cam_label: 'Ajouter une caméra (adresse IP)', cam_add: 'Ajouter', cam_webcam: 'Webcam PC',
      cam_name_ph: 'Nom (optionnel)', cam_connecting: 'Connexion à', cam_added: 'Caméra ajoutée :',
      cam_live: 'en direct', cam_waiting: 'connexion…', cam_error: 'Erreur', cam_remove: 'Retirer',
      cam_remove_q: 'Retirer la caméra', cam_none: 'Aucune caméra. Ajoutez-en une avec son adresse IP ci-dessous.',
      cam_count: (n) => `${n} caméra${n > 1 ? 's' : ''}`, cam_seen: 'détection', cam_tag: 'caméra',
      footer: (c) => `Broker ${c.ws_url} · topics ${c.root}/# · profil ${c.profile}`,
    },
    en: {
      subtitle: 'Intrusion detection station · Group 5', alarm: 'ALARM', alarm_off: 'Stop the alarm',
      area: 'Monitored area', z_left: 'Left', z_center: 'Centre', z_right: 'Right',
      t_detect: 'Detections (session)', t_alarms: 'Alarms (session)', t_last: 'Last detection',
      arm: 'Arm', disarm: 'Disarm', video: 'Live video',
      video_none: 'Video is available when the dashboard is served by the vision service (port 5000).',
      ai: 'AI identification', ai_wait: 'Waiting for a detection…', conf: 'confidence',
      history: 'History', h_time: 'Time', h_type: 'Type', h_detail: 'Detail',
      mqtt_on: 'MQTT connected', mqtt_off: 'MQTT disconnected', not_connected: 'Not connected to the MQTT broker',
      armed: 'armed', disarmed: 'disarmed', night: '☾ night',
      s_watch: 'WATCHING', s_watch_sub: 'Nothing in the camera view',
      s_seen: 'PRESENCE', s_seen_sub: 'Something is moving – confirming…',
      s_detected: 'INTRUSION DETECTED', s_detected_sub: 'Confirmed by the station – AI identification',
      s_alarm: 'ALARM', s_alarm_sub: 'Decided by Node-RED (rule 5)',
      s_off: 'DISARMED', s_off_sub: 'The station watches but triggers nothing',
      s_offline: 'OFFLINE', s_offline_sub: 'No message from the ESP32 station',
      zone: { left: 'left', center: 'centre', right: 'right' },
      stage: { yolo: 'YOLO (fast)', llm: 'LLM', light: 'YOLO + face/EfficientNet', sim: 'simulation' },
      ev: { detect: 'detection', clear: 'area clear', armed: 'armed', disarmed: 'disarmed', tamper: 'tamper',
            alarm_off: 'alarm stopped', ready: 'station ready' },
      ai_tag: 'AI', info: 'info', cmd: 'command', in_zone: 'zone',
      cam_label: 'Add a camera (IP address)', cam_add: 'Add', cam_webcam: 'PC webcam',
      cam_name_ph: 'Name (optional)', cam_connecting: 'Connecting to', cam_added: 'Camera added:',
      cam_live: 'live', cam_waiting: 'connecting…', cam_error: 'Error', cam_remove: 'Remove',
      cam_remove_q: 'Remove camera', cam_none: 'No camera. Add one with its IP address below.',
      cam_count: (n) => `${n} camera${n > 1 ? 's' : ''}`, cam_seen: 'detection', cam_tag: 'camera',
      footer: (c) => `Broker ${c.ws_url} · topics ${c.root}/# · profile ${c.profile}`,
    },
  };
  let lang = 'fr';
  try { lang = localStorage.getItem('ss-lang') || (navigator.language || 'fr').slice(0, 2); } catch (e) { /* no storage */ }
  lang = new URLSearchParams(location.search).get('lang') || lang;       // ?lang=en / ?lang=fr
  if (!I18N[lang]) lang = 'fr';
  const t = (k) => I18N[lang][k] ?? k;

  const $ = (id) => document.getElementById(id);
  const state = {
    connected: false, armed: null, alarm: false, light: null, sound: null, dist: null, near: false,
    station: null, lastStatus: 0, detections: 0, alarms: 0, lastDetect: null,
    lastVision: null, history: [],
  };
  let client = null;
  let cfg = null;

  // ---------------------------------------------------------------- config
  async function loadConfig() {
    const q = new URLSearchParams(location.search);
    if (q.get('ws')) {
      return { ws_url: q.get('ws'), root: q.get('root') || 'solarsense-g5', user: q.get('user') || '',
               password: q.get('pass') || '', video: false, profile: 'url' };
    }
    try {
      const r = await fetch('api/config', { cache: 'no-store' });
      if (r.ok) return await r.json();
    } catch (e) { /* opened without the vision service */ }
    return { ws_url: 'wss://broker.hivemq.com:8884/mqtt', root: 'solarsense-g5', user: '', password: '',
             video: false, profile: 'public (default)' };
  }

  // ------------------------------------------------------------------ MQTT
  function connect() {
    const opts = { clientId: 'solarsense-dash-' + Math.random().toString(16).slice(2, 8),
                   reconnectPeriod: 2000, connectTimeout: 8000, clean: true };
    if (cfg.user) { opts.username = cfg.user; opts.password = cfg.password; }
    client = mqtt.connect(cfg.ws_url, opts);
    client.on('connect', () => {
      state.connected = true;
      client.subscribe(`${cfg.root}/#`);
      renderBadges();
    });
    client.on('close', () => { state.connected = false; renderBadges(); });
    client.on('error', (e) => console.warn('MQTT', e.message));
    client.on('message', (topic, buf) => {
      let msg;
      try { msg = JSON.parse(buf.toString()); } catch { return; }
      const kind = topic.split('/').pop();
      handlers[kind] && handlers[kind](msg);
    });
  }

  function sendCmd(obj) {
    if (!client || !state.connected) return alert(t('not_connected'));
    client.publish(`${cfg.root}/cmd`, JSON.stringify(obj), { qos: 1 });
    addHistory({ topic: 'cmd', ...obj });
  }

  // -------------------------------------------------------------- handlers
  const handlers = {
    status(m) {
      state.station = m;
      state.lastStatus = Date.now();
      state.armed = m.armed;
      state.light = m.light ?? null;
      state.sound = m.sound ?? null;
      state.dist = m.dist ?? null;      // HC-SR04, cm (absent = no echo / no sensor)
      state.near = !!m.near;
      state.alarm = !!m.alarm;
      if (state.alarm && $('alarm-banner').hidden) {     // page opened during an alarm
        if (!$('alarm-text').textContent) $('alarm-text').textContent = m.label || '';
        $('alarm-banner').hidden = false;
      }
      if (!state.alarm) { $('alarm-banner').hidden = true; $('alarm-text').textContent = ''; }
      renderStation();
      renderBadges();
    },
    event(m) {
      if (m.type === 'detect') {
        state.detections++;
        state.lastDetect = new Date();
      }
      if (m.type === 'armed' || m.type === 'disarmed') state.armed = m.type === 'armed';
      if (m.type !== 'online') addHistory({ topic: 'event', ...m });
      renderStation(); renderBadges();
    },
    vision(m) {
      if (m.desc === undefined) {                // 5 Hz detection stream (used by the ESP32)
        if (m.cam) flashCam(m.cam, m.yolo);
        return;
      }
      state.lastVision = m;
      renderAI();
      addHistory({ topic: 'vision', ...m });
    },
    alert(m) {
      if (m.level === 'alarm') {
        state.alarms++;
        state.alarm = true;
        $('alarm-text').textContent = `${m.label}${m.desc ? ' – ' + m.desc : ''}`;
        $('alarm-banner').hidden = false;
        renderStation();
      }
      addHistory({ topic: 'alert', ...m });
    },
    cmd() { /* our own commands are added when sent */ },
  };

  // -------------------------------------------------------------- rendering
  function badge(id, text, cls) {
    const el = $(id); el.textContent = text; el.className = 'badge ' + (cls || '');
  }
  function renderBadges() {
    badge('b-conn', state.connected ? t('mqtt_on') : t('mqtt_off'), state.connected ? 'on' : 'off');
    if (state.armed !== null) badge('b-armed', state.armed ? t('armed') : t('disarmed'), state.armed ? 'on' : 'warn');
    if (state.light !== null) {
      const night = state.light < 30;
      badge('b-light', (night ? t('night') + ' ' : '☀ ') + state.light + ' %', night ? 'warn' : '');
    }
    if (state.sound !== null) badge('b-sound', '🔊 ' + state.sound + ' dB', state.sound > 70 ? 'warn' : '');
    badge('b-dist', '📏 ' + (state.dist !== null ? state.dist + ' cm' : '–'), state.near ? 'warn' : '');
  }
  function renderStation() {
    const m = state.station || {};
    const offline = !state.lastStatus || Date.now() - state.lastStatus > 4000;
    let key = 'watch';
    if (offline) key = 'offline';
    else if (state.alarm) key = 'alarm';
    else if (m.state === 'detected') key = 'detected';
    else if (m.obj) key = 'seen';
    else if (m.armed === false) key = 'off';
    $('state').className = 'state ' + key;
    $('state-title').textContent = t('s_' + key);
    $('state-sub').textContent = t('s_' + key + '_sub');
    for (const z of ['left', 'center', 'right']) {
      const el = $('z-' + z);
      const here = !offline && m.obj && m.zone === z;
      el.className = 'zone' + (here ? ' ' + (key === 'alarm' ? 'alarm' : key === 'detected' ? 'detected' : 'seen') : '');
      el.querySelector('b').textContent = here ? (m.label || '?') : '';
    }
    $('station-info').textContent = offline ? '' : (m.night ? t('night') : '');
    $('n-detect').textContent = state.detections;
    $('n-alarm').textContent = state.alarms;
    $('last-detect').textContent = state.lastDetect ? fmtTime(state.lastDetect) : '–';
  }
  function renderAI() {
    const m = state.lastVision;
    if (!m) return;
    $('ai-desc').textContent = m.desc || '–';
    $('ai-yolo').textContent = (m.yolo || '–') + (m.cam_name ? ` · ${t('cam_tag')} ${m.cam_name}` : '');
    $('ai-conf').textContent = m.conf != null ? Math.round(m.conf * 100) + ' %' : '–';
    const stage = I18N[lang].stage[m.stage] ? I18N[lang].stage[m.stage] + ' · ' : '';
    $('ai-latency').textContent = m.latency_ms != null ? stage + (m.latency_ms / 1000).toFixed(1) + ' s' : '–';
    if (m.snapshot && cfg.video) { $('ai-snap').src = 'snapshot/' + m.snapshot; $('ai-snap').hidden = false; }
  }

  function fmtTime(ts) {
    const d = ts ? new Date(ts) : new Date();
    return d.toLocaleTimeString(lang === 'fr' ? 'fr-FR' : 'en-GB');
  }
  function zoneText(z) { return z ? `${t('in_zone')} ${I18N[lang].zone[z] || z}` : ''; }
  function describe(r) {
    switch (r.topic) {
      case 'event': {
        const name = I18N[lang].ev[r.type] || r.type;
        return [name, [r.label, zoneText(r.zone)].filter(Boolean).join(' · ')];
      }
      case 'vision': return [t('ai_tag'), `${r.cam_name ? '[' + r.cam_name + '] ' : ''}${r.desc || r.yolo || ''}${r.latency_ms ? ' (' + (r.latency_ms / 1000).toFixed(1) + ' s)' : ''}`];
      case 'alert': return [r.level === 'alarm' ? t('alarm') : t('info'), `${r.label || ''}${r.reason ? ' – ' + r.reason : ''}`];
      case 'cmd': return [t('cmd'), JSON.stringify(Object.fromEntries(Object.entries(r).filter(([k]) => !['topic', 'ts'].includes(k))))];
      default: return [r.topic, ''];
    }
  }
  function rowFor(r) {
    const [type, detail] = describe(r);
    const tr = document.createElement('tr');
    const cls = r.topic === 'alert' ? (r.level === 'alarm' ? 't-alert' : 't-info') : 't-' + r.topic;
    tr.innerHTML = `<td>${fmtTime(r.ts)}</td><td class="${cls}"></td><td></td>`;
    tr.children[1].textContent = type;
    tr.children[2].textContent = detail;
    return tr;
  }
  function addHistory(r, append = false) {
    if (!r.ts) r.ts = new Date().toISOString();
    append ? state.history.push(r) : state.history.unshift(r);
    if (state.history.length > 200) state.history.length = 200;
    const body = $('history');
    append ? body.appendChild(rowFor(r)) : body.prepend(rowFor(r));
    while (body.children.length > 200) body.lastChild.remove();
  }
  function renderHistory() {
    const body = $('history');
    body.replaceChildren(...state.history.map(rowFor));
  }
  async function loadHistory() {
    try {
      const r = await fetch('api/history', { cache: 'no-store' });
      if (!r.ok) return;
      (await r.json()).forEach((row) => addHistory(row, true));
    } catch (e) { /* no history API in standalone mode */ }
  }

  // --------------------------------------------------------------- cameras
  // Several cameras at once: GET/POST api/cameras, DELETE api/cameras/<id>, video/<id> per tile.
  let cams = [], camMsg = '', camErr = false;
  const tiles = new Map();                     // camera id -> tile element (kept: MJPEG stays open)

  function makeTile(c) {
    const el = document.createElement('div');
    el.className = 'cam-tile';
    el.innerHTML = `<div class="video-wrap"><img alt=""></div>
      <div class="cam-bar"><span class="cam-dot"></span><b class="cam-title"></b>
        <span class="cam-src muted"></span><span class="cam-seen"></span>
        <button type="button" class="cam-x">✕</button></div>`;
    el.querySelector('img').src = 'video/' + encodeURIComponent(c.id);
    el.querySelector('.cam-x').addEventListener('click', () => removeCam(c.id));
    return el;
  }
  function renderCams() {
    const grid = $('cam-grid');
    if (!grid || !cfg || !cfg.video) return;
    const ids = new Set(cams.map((c) => c.id));
    for (const [id, el] of tiles) if (!ids.has(id)) { el.querySelector('img').src = ''; el.remove(); tiles.delete(id); }
    cams.forEach((c) => {
      if (!tiles.has(c.id)) { tiles.set(c.id, makeTile(c)); }
      const el = tiles.get(c.id);
      grid.appendChild(el);                    // keeps the server order
      el.classList.toggle('live', c.live);
      el.querySelector('.cam-title').textContent = c.name;
      el.querySelector('.cam-src').textContent = c.live ? t('cam_live') : t('cam_waiting');
      el.querySelector('.cam-src').title = c.source;
      el.querySelector('.cam-x').title = t('cam_remove');
    });
    $('video-placeholder-wrap').hidden = cams.length > 0;
    $('video-placeholder').textContent = t('cam_none');
    grid.classList.toggle('multi', cams.length > 1);
    const st = $('cam-status');
    st.className = 'cam-status ' + (camErr ? 'err' : 'muted');
    st.textContent = camMsg || t('cam_count')(cams.length);
  }
  function flashCam(id, label) {
    const el = tiles.get(id);
    if (!el) return;
    el.classList.add('seeing');
    el.querySelector('.cam-seen').textContent = label ? `● ${label}` : `● ${t('cam_seen')}`;
    clearTimeout(el._seenTimer);
    el._seenTimer = setTimeout(() => { el.classList.remove('seeing'); el.querySelector('.cam-seen').textContent = ''; }, 1200);
  }
  async function camApi(path, opts) {
    const r = await fetch(path, { cache: 'no-store', ...opts });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(j.error || `HTTP ${r.status}`);
    if (j.cameras) cams = j.cameras;
    return j;
  }
  async function pollCams() {
    try { await camApi('api/cameras'); renderCams(); } catch (e) { /* service stopped */ }
  }
  async function addCam(ip, name) {
    const btns = document.querySelectorAll('#cam-form button');
    btns.forEach((b) => { b.disabled = true; });
    camErr = false; camMsg = `${t('cam_connecting')} ${ip}…`; renderCams();
    try {
      await camApi('api/cameras', { method: 'POST', headers: { 'Content-Type': 'application/json' },
                                     body: JSON.stringify({ ip, name }) });
      camMsg = `${t('cam_added')} ${name || ip}`;
      $('cam-ip').value = ''; $('cam-name').value = '';
      setTimeout(() => { camMsg = ''; renderCams(); }, 4000);
    } catch (e) { camErr = true; camMsg = `${t('cam_error')} : ${e.message}`; }
    btns.forEach((b) => { b.disabled = false; });
    renderCams();
  }
  async function removeCam(id) {
    const c = cams.find((x) => x.id === id);
    if (!confirm(`${t('cam_remove_q')} « ${c ? c.name : id} » ?`)) return;
    try { await camApi('api/cameras/' + encodeURIComponent(id), { method: 'DELETE' }); camMsg = ''; camErr = false; }
    catch (e) { camErr = true; camMsg = `${t('cam_error')} : ${e.message}`; }
    renderCams();
  }
  function initCams() {
    $('cam-form').hidden = false;
    $('cam-form').addEventListener('submit', (ev) => {
      ev.preventDefault();
      const ip = $('cam-ip').value.trim();
      if (ip) addCam(ip, $('cam-name').value.trim());
    });
    $('cam-webcam').addEventListener('click', () => addCam('0', ''));
    pollCams();
    setInterval(pollCams, 3000);
  }

  function applyLang() {
    document.documentElement.lang = lang;
    document.querySelectorAll('[data-i18n]').forEach((el) => { el.textContent = t(el.dataset.i18n); });
    $('lang').textContent = lang === 'fr' ? 'EN' : 'FR';
    document.title = lang === 'fr' ? 'SolarSense – Détection' : 'SolarSense – Detection';
    if (cfg) $('footer').textContent = I18N[lang].footer(cfg);
    document.querySelectorAll('[data-i18n-ph]').forEach((el) => { el.placeholder = t(el.dataset.i18nPh); });
    renderBadges(); renderStation(); renderAI(); renderHistory(); renderCams();
  }

  // ------------------------------------------------------------------ init
  document.querySelectorAll('[data-cmd]').forEach((b) =>
    b.addEventListener('click', () => sendCmd(JSON.parse(b.dataset.cmd))));
  $('lang').addEventListener('click', () => {
    lang = lang === 'fr' ? 'en' : 'fr';
    try { localStorage.setItem('ss-lang', lang); } catch (e) { /* no storage */ }
    applyLang();
  });
  setInterval(renderStation, 1000);           // shows OFFLINE when the station goes silent

  (async () => {
    cfg = await loadConfig();
    cfg.ws_url = cfg.ws_url.replace('{browser}', location.hostname || 'localhost');
    if (cfg.video) {
      initCams();
    }
    applyLang();
    connect();
    loadHistory();
  })();
})();
