/* SolarSense dashboard – application layer (couche 4).
 * Connects to the broker over MQTT/WebSockets (settings from /api/config), shows the station state, LEDs,
 * the door ↔ person distance, live cameras and detections, and sends arm / disarm / alarm-off commands
 * through POST api/cmd (fallback: MQTT publish on <root>/cmd). French by default, English.
 *
 * Without the vision service the settings can come from the URL:
 *   index.html?ws=wss://broker.hivemq.com:8884/mqtt&root=solarsense-g5
 */
(() => {
  // Numbers from the station firmware (firmware/solarsense_node).
  const CONFIG = {
    OFFLINE_MS: 4000,     // no status for 4 s -> station offline
    TRIP_CM: 80,          // ultrasonic trip distance
    MAX_CM: 250,          // end of the distance track
    CALM_CM: 150,         // above: calm colour
    SNOOZE_S: 60,         // alarms ignored after {"alarm":"off"}
    NIGHT_PCT: 30,        // light below = night
    QUIET_MS: 2000,       // a live detection row goes to "recent" after 2 s without news
    RECENT_MAX: 20,
    HISTORY_MAX: 200,
  };

  // ------------------------------------------------------------------ i18n
  const I18N = {
    fr: {
      subtitle: 'Sécurité de la maison · Groupe 5', nav_dash: 'Tableau de bord', nav_cams: 'Caméras', nav_hist: 'Historique',
      mqtt_on: 'MQTT connecté', mqtt_off: 'MQTT déconnecté', system: 'État du système',
      led_armed: 'Armé', led_presence: 'Présence', led_alarm: 'Alarme',
      arm: 'Armer', disarm: 'Désarmer', alarm_off: "Couper l'alarme", alarm: 'ALARME',
      s_watch: 'EN VEILLE', s_watch_sub: 'Système armé – rien devant la porte',
      s_seen: 'PRÉSENCE', s_seen_sub: 'Quelque chose bouge – confirmation en cours…',
      s_detected: 'INTRUSION DÉTECTÉE', s_detected_sub: "Confirmée par la station – identification par l'IA",
      s_alarm: 'ALARME', s_alarm_sub: 'Sirène et LED rouge sur la station',
      s_off: 'DÉSARMÉ', s_off_sub: 'La station observe mais ne déclenche rien',
      s_offline: 'HORS LIGNE', s_offline_sub: 'Aucun message de la station depuis 4 s',
      offline_alarm: 'Station hors ligne',
      not_connected: 'Pas connecté au broker MQTT – commandes indisponibles',
      sent: 'Commande envoyée', cmd_err: 'Erreur',
      snooze: (s) => `Alarme coupée – pause de ${s} s`,
      video: 'Caméras en direct', cam_label: 'Ajouter une caméra (adresse IP ou URL)', cam_add: 'Ajouter', cam_webcam: 'Webcam PC',
      cam_name_ph: 'Nom (optionnel)', cam_connecting: 'Connexion à', cam_added: 'Caméra ajoutée :',
      cam_live: 'en direct', cam_waiting: 'connexion…', cam_error: 'Erreur', cam_remove: 'Retirer',
      cam_remove_q: 'Retirer la caméra', cam_none: 'Aucune caméra – ajoutez-en une avec son adresse IP',
      cam_novideo: 'Vidéo disponible quand la page est servie par le service vision (port 5000)',
      cam_count: (n) => `${n} caméra${n > 1 ? 's' : ''}`,
      det: 'Détections en direct', dist_note: 'distance au capteur', det_none: "Rien en vue pour l'instant", recent: 'Récents',
      known: 'connu', unknown: 'inconnu', identifying: 'identification…', conf: 'conf.',
      lbl: { person: 'Personne', cat: 'Chat', dog: 'Chien', 'cell phone': 'Téléphone' },
      dist_title: 'Distance porte ↔ personne', trip: "seuil d'alarme",
      d_none: 'Rien devant le capteur', d_calm: 'Aucune personne près de la porte', d_near: "Quelqu'un s'approche",
      d_close: "Sous le seuil d'alarme", d_offline: 'Station hors ligne',
      t_detect: 'Détections', t_alarms: 'Alarmes', t_last: 'Dernière détection', t_light: 'Lumière', t_sound: 'Son', t_latency: 'Latence IA',
      phone_title: 'Ouvrir sur un téléphone', phone_hint: 'Même réseau Wi-Fi que le PC',
      phone_local: "Remplacez localhost par l'adresse IP du PC",
      history: 'Historique', ai_tag: 'IA', info: 'info', cmd: 'commande',
      ev: { detect: 'détection', clear: 'zone libre', armed: 'armé', disarmed: 'désarmé', tamper: 'sabotage', intrusion: 'intrusion',
            alarm_off: 'alarme coupée', ready: 'station prête', offline: 'station hors ligne' },
      zone: { left: 'gauche', center: 'centre', right: 'droite', station: 'station' },
      footer: (c) => `Broker ${c.ws_url} · topics ${c.root}/# · profil ${c.profile}`,
    },
    en: {
      subtitle: 'Home security · Group 5', nav_dash: 'Dashboard', nav_cams: 'Cameras', nav_hist: 'History',
      mqtt_on: 'MQTT connected', mqtt_off: 'MQTT disconnected', system: 'System state',
      led_armed: 'Armed', led_presence: 'Presence', led_alarm: 'Alarm',
      arm: 'Arm', disarm: 'Disarm', alarm_off: 'Stop the alarm', alarm: 'ALARM',
      s_watch: 'WATCHING', s_watch_sub: 'System armed – nothing at the door',
      s_seen: 'PRESENCE', s_seen_sub: 'Something is moving – confirming…',
      s_detected: 'INTRUSION DETECTED', s_detected_sub: 'Confirmed by the station – AI identification',
      s_alarm: 'ALARM', s_alarm_sub: 'Siren and red LED on the station',
      s_off: 'DISARMED', s_off_sub: 'The station watches but triggers nothing',
      s_offline: 'OFFLINE', s_offline_sub: 'No message from the station for 4 s',
      offline_alarm: 'Station offline',
      not_connected: 'Not connected to the MQTT broker – commands unavailable',
      sent: 'Command sent', cmd_err: 'Error',
      snooze: (s) => `Alarm stopped – ${s} s pause`,
      video: 'Live cameras', cam_label: 'Add a camera (IP address or URL)', cam_add: 'Add', cam_webcam: 'PC webcam',
      cam_name_ph: 'Name (optional)', cam_connecting: 'Connecting to', cam_added: 'Camera added:',
      cam_live: 'live', cam_waiting: 'connecting…', cam_error: 'Error', cam_remove: 'Remove',
      cam_remove_q: 'Remove camera', cam_none: 'No camera – add one with its IP address',
      cam_novideo: 'Video is available when the page is served by the vision service (port 5000)',
      cam_count: (n) => `${n} camera${n > 1 ? 's' : ''}`,
      det: 'Live detections', dist_note: 'distance to the sensor', det_none: 'Nothing in view yet', recent: 'Recent',
      known: 'known', unknown: 'unknown', identifying: 'identifying…', conf: 'conf.',
      lbl: { person: 'Person', cat: 'Cat', dog: 'Dog', 'cell phone': 'Phone' },
      dist_title: 'Door ↔ person distance', trip: 'alarm threshold',
      d_none: 'Nothing in front of the sensor', d_calm: 'Nobody close to the door', d_near: 'Someone is getting closer',
      d_close: 'Inside the alarm threshold', d_offline: 'Station offline',
      t_detect: 'Detections', t_alarms: 'Alarms', t_last: 'Last detection', t_light: 'Light', t_sound: 'Sound', t_latency: 'AI latency',
      phone_title: 'Open on a phone', phone_hint: 'Same Wi-Fi network as the PC',
      phone_local: "Replace localhost with the PC's IP address",
      history: 'History', ai_tag: 'AI', info: 'info', cmd: 'command',
      ev: { detect: 'detection', clear: 'area clear', armed: 'armed', disarmed: 'disarmed', tamper: 'tamper', intrusion: 'intrusion',
            alarm_off: 'alarm stopped', ready: 'station ready', offline: 'station offline' },
      zone: { left: 'left', center: 'centre', right: 'right', station: 'station' },
      footer: (c) => `Broker ${c.ws_url} · topics ${c.root}/# · profile ${c.profile}`,
    },
  };
  let lang = 'fr';
  try { lang = localStorage.getItem('ss-lang') || 'fr'; } catch (e) { /* no storage */ }
  lang = new URLSearchParams(location.search).get('lang') || lang;       // ?lang=en / ?lang=fr
  if (!I18N[lang]) lang = 'fr';
  const t = (k) => I18N[lang][k] ?? k;

  // The AI writes `desc` in English: translate the common forms in French mode.
  function descText(desc) {
    if (!desc) return '';
    let s = desc;
    if (lang === 'fr') {
      const known = s.match(/^(.+) \(known face\)$/);
      const map = { 'an unknown person': 'personne inconnue', 'a person (face visible)': 'une personne (visage visible)',
                    'a person (face not visible)': 'une personne (visage non visible)', 'a cat': 'un chat', 'a dog': 'un chien' };
      if (known) s = `${known[1]} (visage connu)`;
      else if (map[s]) s = map[s];
    }
    return s.charAt(0).toUpperCase() + s.slice(1);
  }

  // ------------------------------------------------------------------ icons (static, our own markup)
  const P = 'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"';
  const ICONS = {
    bell: `<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>`,
    shield: `<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>`,
    off: `<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 9l6 6M15 9l-6 6"/>`,
    camera: `<path d="M23 7l-7 5 7 5V7z"/><rect x="1" y="5" width="15" height="14" rx="2"/>`,
    door: `<path d="M3 21h18"/><path d="M6 21V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v17"/><circle cx="14.5" cy="12" r=".8" fill="currentColor"/>`,
    person: `<circle cx="12" cy="7" r="4"/><path d="M5 21v-2a7 7 0 0 1 14 0v2"/>`,
    cat: `<path d="M12 5c.67 0 1.35.09 2 .26 1.78-2 5.03-2.84 6.42-2.26 1.4.58-.42 7-.42 7 .57 1.07 1 2.24 1 3.44C21 17.9 16.97 21 12 21s-9-3-9-7.56c0-1.25.5-2.4 1-3.44 0 0-1.89-6.42-.5-7 1.39-.58 4.72.23 6.5 2.23A9 9 0 0 1 12 5z"/><path d="M8 14v.5M16 14v.5M11.25 16.25h1.5L12 17l-.75-.75z"/>`,
    dog: `<path d="M10 5.17C10 3.4 8.6 2 6.83 2 5.06 2 4 3.33 4 5c0 1.12.35 2.15 1 3"/><path d="M14 5.17C14 3.4 15.4 2 17.17 2 18.94 2 20 3.33 20 5c0 1.12-.35 2.15-1 3"/><path d="M5 8c-.67 1.26-1 2.6-1 4 0 5 3.6 9 8 9s8-4 8-9c0-1.4-.33-2.74-1-4"/><path d="M9 13v.5M15 13v.5M11 17h2"/>`,
    phone: `<rect x="6" y="2" width="12" height="20" rx="2.5"/><path d="M11 18h2"/>`,
    eye: `<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>`,
    clock: `<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>`,
    sun: `<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>`,
    moon: `<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>`,
    sound: `<path d="M11 5 6 9H2v6h4l5 4V5z"/><path d="M15.5 8.5a5 5 0 0 1 0 7M19 5a10 10 0 0 1 0 14"/>`,
    bolt: `<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/>`,
    info: `<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>`,
    sliders: `<path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6"/>`,
    activity: `<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>`,
    ruler: `<path d="M21.3 15.3a2.4 2.4 0 0 1 0 3.4l-2.6 2.6a2.4 2.4 0 0 1-3.4 0L2.7 8.7a2.4 2.4 0 0 1 0-3.4l2.6-2.6a2.4 2.4 0 0 1 3.4 0z"/><path d="m14.5 12.5 2-2M11.5 9.5l2-2M8.5 6.5l2-2M17.5 15.5l2-2"/>`,
  };
  const svg = (name) => `<svg viewBox="0 0 24 24" ${P} aria-hidden="true">${ICONS[name] || ICONS.info}</svg>`;
  function iconEl(name, cls) {
    const s = document.createElement('span');
    s.className = 'r-icon' + (cls ? ' ' + cls : '');
    s.innerHTML = svg(name);
    return s;
  }
  function placeIcons(root = document) {
    root.querySelectorAll('[data-icon]').forEach((el) => { el.innerHTML = svg(el.dataset.icon); });
  }
  const iconFor = (label) => ({ person: 'person', cat: 'cat', dog: 'dog', 'cell phone': 'phone' }[label] || 'eye');

  // ------------------------------------------------------------------ state
  const $ = (id) => document.getElementById(id);
  const state = {
    connected: false, station: null, lastStatus: 0, armed: null, alarm: false,
    light: null, sound: null, dist: null, near: false,
    detections: 0, alarms: 0, lastDetect: null, latency: null,
    snoozeUntil: 0, history: [],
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
    client.on('connect', () => { state.connected = true; client.subscribe(`${cfg.root}/#`); renderConn(); renderHero(); });
    client.on('close', () => { state.connected = false; renderConn(); renderHero(); });
    client.on('error', (e) => console.warn('MQTT', e.message));
    client.on('message', (topic, buf) => {
      let msg;
      try { msg = JSON.parse(buf.toString()); } catch { return; }
      if (!msg || typeof msg !== 'object') return;
      const kind = topic.split('/').pop();
      if (handlers[kind]) handlers[kind](msg);
    });
  }

  // Commands go through the server (POST api/cmd). Older server without that route: publish on MQTT.
  let cmdTimer = null;
  function cmdMsg(text, err = false) {
    const el = $('cmd-msg');
    el.textContent = text;
    el.className = 'cmd-msg' + (err ? ' err' : '');
    clearTimeout(cmdTimer);
    if (text) cmdTimer = setTimeout(() => { el.textContent = ''; el.className = 'cmd-msg'; renderSnooze(); }, 5000);
  }
  async function sendCmd(obj) {
    if (!state.connected) { cmdMsg(t('not_connected'), true); return; }
    let viaMqtt = false;
    try {
      const r = await fetch('api/cmd', { method: 'POST', cache: 'no-store',
                                        headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(obj) });
      if (r.status === 404 || r.status === 405) viaMqtt = true;
      else if (!r.ok) {
        const j = await r.json().catch(() => ({}));
        cmdMsg(`${t('cmd_err')} : ${j.error || 'HTTP ' + r.status}`, true);
        return;
      }
    } catch (e) { viaMqtt = true; }             // page opened without the vision service
    if (viaMqtt) client.publish(`${cfg.root}/cmd`, JSON.stringify(obj), { qos: 1 });
    addHistory({ topic: 'cmd', ...obj });
    if (obj.alarm === 'off') {
      state.snoozeUntil = Date.now() + CONFIG.SNOOZE_S * 1000;
      clearTimeout(cmdTimer); $('cmd-msg').className = 'cmd-msg';
      renderSnooze();
    } else cmdMsg(t('sent'));
  }

  // -------------------------------------------------------------- handlers
  const handlers = {
    status(m) {
      state.station = m;
      state.lastStatus = Date.now();
      if (typeof m.armed === 'boolean') state.armed = m.armed;
      state.light = m.light ?? null;
      state.sound = m.sound ?? null;
      state.dist = typeof m.dist === 'number' ? m.dist : null;   // absent = no echo
      state.near = !!m.near;
      state.alarm = !!m.alarm;
      if (!state.alarm) $('alarm-text').textContent = '';
      renderHero(); renderDistance(); renderStats();
    },
    event(m) {
      if (m.type === 'detect') { state.detections++; state.lastDetect = new Date(); }
      if (m.type === 'armed' || m.type === 'disarmed') state.armed = m.type === 'armed';
      if (m.type === 'offline') {
        state.alarm = true;
        $('alarm-text').textContent = t('offline_alarm');
      }
      if (m.type !== 'online') addHistory({ topic: 'event', ...m });
      renderHero(); renderStats();
    },
    vision(m) {
      if (m.phone) return;                        // phone light / sound (shown through the station status)
      if (m.desc === undefined) {                 // 5-per-second detection stream
        if (m.cam) flashCam(m.cam, m.yolo);
        liveDetection(m, false);
        return;
      }
      if (m.latency_ms != null) state.latency = m.latency_ms;
      liveDetection(m, true);
      addHistory({ topic: 'vision', ...m });
      renderStats();
    },
    alert(m) {
      if (m.level === 'alarm') {
        state.alarms++;
        state.alarm = true;
        const label = m.label === 'offline' ? t('offline_alarm') : (m.label || '');
        $('alarm-text').textContent = `${label}${m.desc ? ' – ' + m.desc : ''}`;
        renderHero(); renderStats();
      }
      addHistory({ topic: 'alert', ...m });
    },
    cmd() { /* our own commands are added when sent */ },
  };

  // -------------------------------------------------------------- rendering: hero
  function offline() { return !state.lastStatus || Date.now() - state.lastStatus > CONFIG.OFFLINE_MS; }
  function stateKey() {
    const m = state.station || {};
    if (offline() && !state.alarm) return 'offline';
    if (state.alarm) return 'alarm';
    if (m.state === 'detected') return 'detected';
    if (m.obj || m.near) return 'seen';
    if (m.armed === false) return 'off';
    return 'watch';
  }
  let lastKey = '';
  function renderHero() {
    const key = stateKey();
    const m = state.station || {};
    const off = offline();
    if (key !== lastKey) {
      $('dash').className = 'card hero ' + key;
      lastKey = key;
    }
    $('state-title').textContent = t('s_' + key);
    $('state-sub').textContent = t('s_' + key + '_sub');
    $('led-green').classList.toggle('on', !off && state.armed === true && !state.alarm);
    $('led-yellow').classList.toggle('on', !off && (m.state === 'detected' || !!m.obj || state.near));
    $('led-red').classList.toggle('on', state.alarm);
    $('btn-arm').classList.toggle('active', state.armed === true);
    $('btn-disarm').classList.toggle('active', state.armed === false);
    document.querySelectorAll('[data-cmd], [data-stop]').forEach((b) => {
      b.disabled = !state.connected;
      b.title = state.connected ? '' : t('not_connected');
    });
    if (!state.connected && !$('cmd-msg').textContent) $('cmd-msg').textContent = t('not_connected');
    if (state.connected && $('cmd-msg').textContent === t('not_connected')) $('cmd-msg').textContent = '';
    // alarm banner + mobile bar
    document.body.classList.toggle('alarm', state.alarm);
    $('alarm-banner').hidden = !state.alarm;
    $('mobile-stop').hidden = !state.alarm;
    renderSnooze();
  }
  function renderSnooze() {
    const left = Math.ceil((state.snoozeUntil - Date.now()) / 1000);
    const el = $('cmd-msg');
    if (left > 0 && !el.classList.contains('err')) el.textContent = t('snooze')(left);
    else if (left <= 0 && state.snoozeUntil) { state.snoozeUntil = 0; el.textContent = ''; }
  }

  // -------------------------------------------------------------- rendering: distance
  let lastDist = undefined, lastDistCls = '';
  function renderDistance() {
    const off = offline();
    const d = off ? null : state.dist;
    let cls = 'none';
    if (d !== null) cls = (d < CONFIG.TRIP_CM || state.near) ? 'close' : d <= CONFIG.CALM_CM ? 'near' : 'calm';
    if (d === lastDist && cls === lastDistCls) return;    // twice a second: only touch the DOM on change
    lastDist = d; lastDistCls = cls;
    $('dist-card').className = 'card dist-card ' + cls;
    $('dist-num').textContent = d === null ? '—' : String(Math.round(d));
    $('dist-sub').textContent = off ? t('d_offline') : t({ none: 'd_none', calm: 'd_calm', near: 'd_near', close: 'd_close' }[cls]);
    const pct = d === null ? 100 : Math.max(0, Math.min(100, (d / CONFIG.MAX_CM) * 100));
    $('dist-person').style.left = pct + '%';
    $('dist-fill').style.width = d === null ? '0' : pct + '%';
  }
  function placeTrip() {
    const pct = (CONFIG.TRIP_CM / CONFIG.MAX_CM) * 100;
    $('dist-trip').style.left = pct + '%';
    $('trip-label').textContent = CONFIG.TRIP_CM + ' cm';
    $('trip-label').style.left = pct + '%';
    $('scale-max').textContent = CONFIG.MAX_CM + ' cm';
  }

  // -------------------------------------------------------------- rendering: stats
  function renderStats() {
    $('n-detect').textContent = state.detections;
    $('n-alarm').textContent = state.alarms;
    $('last-detect').textContent = state.lastDetect ? fmtTime(state.lastDetect) : '–';
    const night = state.light !== null && state.light < CONFIG.NIGHT_PCT;
    $('light').textContent = state.light ?? '–';
    const li = $('light-icon');
    if (li.dataset.icon !== (night ? 'moon' : 'sun')) { li.dataset.icon = night ? 'moon' : 'sun'; li.innerHTML = svg(li.dataset.icon); }
    $('sound').textContent = state.sound ?? '–';
    $('latency').textContent = state.latency != null ? (state.latency / 1000).toFixed(1) : '–';
  }

  function renderConn() {
    $('mqtt-pill').className = 'pill conn ' + (state.connected ? 'on' : 'off');
    $('mqtt-text').textContent = state.connected ? t('mqtt_on') : t('mqtt_off');
  }

  // -------------------------------------------------------------- live detections
  // One live row per camera, updated in place; it moves to "recent" after 2 s without news.
  const live = new Map();          // cam key -> {el, d}
  function liveDetection(m, isAI) {
    const key = m.cam || m.cam_name || 'cam';
    let item = live.get(key);
    if (!item) {
      item = { el: document.createElement('li'), d: {} };
      item.el.className = 'row live';
      live.set(key, item);
      $('det-live').prepend(item.el);
    }
    const d = item.d;
    d.label = m.yolo || d.label || 'unknown';
    if (m.conf != null) d.conf = m.conf;
    d.cam = m.cam_name || d.cam || '';
    d.dist = state.dist;
    d.ts = new Date();
    d.seen = Date.now();
    if (isAI) { d.desc = m.desc; d.known = m.known; if (m.snapshot) d.snapshot = m.snapshot; }
    fillDetRow(item.el, d);
    $('det-empty').hidden = true;
  }
  function fillDetRow(li, d) {
    const person = d.label === 'person';
    const animal = d.label === 'cat' || d.label === 'dog';
    const name = d.desc ? descText(d.desc) : (I18N[lang].lbl[d.label] || d.label);
    li.replaceChildren();
    li.appendChild(iconEl(iconFor(d.label), person ? 'person' : animal ? 'animal' : ''));
    const main = document.createElement('div'); main.className = 'r-main';
    const nm = document.createElement('div'); nm.className = 'r-name'; nm.textContent = name;
    const meta = document.createElement('div'); meta.className = 'r-meta';
    if (person) {
      const chip = document.createElement('span');
      if (d.known === true) { chip.className = 'chip good'; chip.textContent = t('known'); }
      else if (d.desc) { chip.className = 'chip bad'; chip.textContent = t('unknown'); }
      else { chip.className = 'chip quiet'; chip.textContent = t('identifying'); }
      meta.appendChild(chip);
    }
    for (const txt of [d.conf != null ? `${t('conf')} ${Math.round(d.conf * 100)} %` : '', d.cam]) {
      if (!txt) continue;
      const c = document.createElement('span'); c.className = 'chip quiet'; c.textContent = txt; meta.appendChild(c);
    }
    main.append(nm, meta);
    li.appendChild(main);
    if (d.snapshot && cfg && cfg.video) {
      const img = document.createElement('img');
      img.className = 'r-thumb'; img.alt = ''; img.loading = 'lazy';
      img.src = 'snapshot/' + encodeURIComponent(d.snapshot);
      img.addEventListener('click', () => openSnap(img.src));
      li.appendChild(img);
    }
    const side = document.createElement('div'); side.className = 'r-side';
    const b = document.createElement('b'); b.textContent = d.dist != null ? `${Math.round(d.dist)} cm` : '—';
    const tm = document.createElement('span'); tm.textContent = fmtTime(d.ts);
    side.append(b, tm);
    li.appendChild(side);
  }
  function sweepLive() {
    const now = Date.now();
    for (const [key, item] of live) {
      if (now - item.d.seen < CONFIG.QUIET_MS) continue;
      live.delete(key);
      item.el.classList.remove('live');
      const rec = $('det-recent');
      rec.prepend(item.el);
      while (rec.children.length > CONFIG.RECENT_MAX) rec.lastChild.remove();
    }
    $('det-empty').hidden = live.size > 0 || $('det-recent').children.length > 0;
    $('recent-head').hidden = $('det-recent').children.length === 0;
  }
  function openSnap(src) {
    $('lightbox-img').src = src;
    if ($('lightbox').showModal) $('lightbox').showModal();
  }

  // -------------------------------------------------------------- history
  function fmtTime(ts) {
    const d = ts ? new Date(ts) : new Date();
    return d.toLocaleTimeString(lang === 'fr' ? 'fr-FR' : 'en-GB');
  }
  function zoneText(z) { return z ? (I18N[lang].zone[z] || z) : ''; }
  function describe(r) {
    switch (r.topic) {
      case 'event': {
        const icon = r.type === 'intrusion' || r.type === 'tamper' || r.type === 'offline' ? ['activity', 'alarm', 'bad']
          : r.type === 'detect' ? ['eye', 'warn', 'warn'] : ['activity', '', 'quiet'];
        const dist = r.dist != null ? `${Math.round(r.dist)} cm` : '';
        return { icon, chip: I18N[lang].ev[r.type] || r.type, text: [r.label, zoneText(r.zone), dist].filter(Boolean).join(' · ') };
      }
      case 'vision':
        return { icon: [iconFor(r.yolo), r.yolo === 'person' ? 'person' : 'animal', 'info'], chip: t('ai_tag'),
                 text: `${r.cam_name ? '[' + r.cam_name + '] ' : ''}${descText(r.desc) || r.yolo || ''}${r.latency_ms ? ' (' + (r.latency_ms / 1000).toFixed(1) + ' s)' : ''}` };
      case 'alert': {
        const alarm = r.level === 'alarm';
        const label = r.label === 'offline' ? t('offline_alarm') : (r.label || '');
        return { icon: [alarm ? 'bell' : 'info', alarm ? 'alarm' : '', alarm ? 'bad' : 'quiet'], chip: alarm ? t('alarm') : t('info'),
                 text: `${label}${r.desc ? ' – ' + r.desc : ''}${r.reason && !alarm ? ' (' + r.reason + ')' : ''}` };
      }
      case 'cmd': {
        const what = r.alarm === 'off' ? t('alarm_off') : r.armed === true ? t('arm') : r.armed === false ? t('disarm')
          : JSON.stringify(Object.fromEntries(Object.entries(r).filter(([k]) => !['topic', 'ts'].includes(k))));
        return { icon: ['sliders', '', 'good'], chip: t('cmd'), text: what };
      }
      default: return { icon: ['info', '', 'quiet'], chip: r.topic || '?', text: '' };
    }
  }
  function histRow(r) {
    const { icon, chip, text } = describe(r);
    const li = document.createElement('li'); li.className = 'row';
    li.appendChild(iconEl(icon[0], icon[1]));
    const main = document.createElement('div'); main.className = 'r-main';
    const nm = document.createElement('div'); nm.className = 'r-name'; nm.textContent = text || chip;
    main.appendChild(nm);
    if (text) {                                          // the type chip, when the name is not the type itself
      const meta = document.createElement('div'); meta.className = 'r-meta';
      const c = document.createElement('span'); c.className = 'chip ' + icon[2]; c.textContent = chip;
      meta.appendChild(c);
      main.appendChild(meta);
    }
    const side = document.createElement('div'); side.className = 'r-side'; side.textContent = fmtTime(r.ts);
    li.append(main, side);
    return li;
  }
  function addHistory(r, append = false) {
    if (!r.ts) r.ts = new Date().toISOString();
    append ? state.history.push(r) : state.history.unshift(r);
    if (state.history.length > CONFIG.HISTORY_MAX) state.history.length = CONFIG.HISTORY_MAX;
    const body = $('history');
    append ? body.appendChild(histRow(r)) : body.prepend(histRow(r));
    while (body.children.length > CONFIG.HISTORY_MAX) body.lastChild.remove();
    $('hist-count').textContent = state.history.length;
  }
  function renderHistory() { $('history').replaceChildren(...state.history.map(histRow)); }
  async function loadHistory() {
    try {
      const r = await fetch('api/history', { cache: 'no-store' });
      if (!r.ok) return;
      const rows = await r.json();
      if (Array.isArray(rows)) rows.filter((row) => !(row.topic === 'event' && row.type === 'online')).forEach((row) => addHistory(row, true));
    } catch (e) { /* no history API in standalone mode */ }
  }

  // --------------------------------------------------------------- cameras
  // GET/POST api/cameras, DELETE api/cameras/<id>, video/<id> per tile. Polled every 3 s: cameras added or
  // removed anywhere appear / disappear by themselves; existing tiles (and their MJPEG stream) are kept.
  let cams = [], camMsg = '', camCls = '';
  const tiles = new Map();
  function makeTile(c) {
    const el = document.createElement('div');
    el.className = 'cam-tile';
    el.innerHTML = `<img alt=""><div class="cam-bar"><span class="cam-dot"></span><b class="cam-title"></b>
      <span class="cam-src"></span><span class="cam-seen"></span><button type="button" class="cam-x">✕</button></div>`;
    el.querySelector('img').src = 'video/' + encodeURIComponent(c.id);
    el.querySelector('.cam-x').addEventListener('click', () => removeCam(c.id));
    return el;
  }
  function renderCams() {
    const grid = $('cam-grid');
    if (!cfg) return;
    if (!cfg.video) {
      grid.dataset.count = '0';
      $('cam-empty-text').textContent = t('cam_novideo');
      $('cam-count').textContent = '–';
      return;
    }
    const ids = new Set(cams.map((c) => c.id));
    for (const [id, el] of tiles) if (!ids.has(id)) { el.querySelector('img').src = ''; el.remove(); tiles.delete(id); }
    cams.forEach((c) => {
      if (!tiles.has(c.id)) tiles.set(c.id, makeTile(c));
      const el = tiles.get(c.id);
      if (el.parentNode !== grid || grid.lastElementChild !== el) grid.appendChild(el);    // keeps the server order
      el.classList.toggle('live', !!c.live);
      el.querySelector('.cam-title').textContent = c.name;
      el.querySelector('.cam-src').textContent = c.live ? t('cam_live') : t('cam_waiting');
      el.querySelector('.cam-src').title = c.source || '';
      el.querySelector('.cam-x').title = t('cam_remove');
      el.querySelector('.cam-x').setAttribute('aria-label', t('cam_remove'));
    });
    grid.dataset.count = String(Math.min(cams.length, 5));
    grid.classList.toggle('many', cams.length > 4);
    $('cam-empty').hidden = cams.length > 0;
    $('cam-empty-text').textContent = t('cam_none');
    $('cam-count').textContent = t('cam_count')(cams.length);
    const st = $('cam-status');
    st.className = 'cam-status ' + camCls;
    st.textContent = camMsg;
  }
  function flashCam(id, label) {
    const el = tiles.get(id);
    if (!el) return;
    el.classList.add('seeing');
    el.querySelector('.cam-seen').textContent = '● ' + (I18N[lang].lbl[label] || label || '').toLowerCase();
    clearTimeout(el._seenTimer);
    el._seenTimer = setTimeout(() => { el.classList.remove('seeing'); el.querySelector('.cam-seen').textContent = ''; }, 1200);
  }
  async function camApi(path, opts) {
    const r = await fetch(path, { cache: 'no-store', ...opts });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(j.error || `HTTP ${r.status}`);
    if (Array.isArray(j.cameras)) cams = j.cameras;
    return j;
  }
  async function pollCams() {
    try { await camApi('api/cameras'); renderCams(); } catch (e) { /* service stopped */ }
  }
  async function addCam(ip, name) {
    const btns = document.querySelectorAll('#cam-form button');
    btns.forEach((b) => { b.disabled = true; });
    camCls = ''; camMsg = `${t('cam_connecting')} ${ip === '0' ? t('cam_webcam') : ip}…`; renderCams();
    try {
      await camApi('api/cameras', { method: 'POST', headers: { 'Content-Type': 'application/json' },
                                     body: JSON.stringify({ ip, name }) });
      camCls = 'ok'; camMsg = `${t('cam_added')} ${name || (ip === '0' ? t('cam_webcam') : ip)}`;
      $('cam-ip').value = ''; $('cam-name').value = '';
      setTimeout(() => { camMsg = ''; renderCams(); }, 4000);
    } catch (e) { camCls = 'err'; camMsg = `${t('cam_error')} : ${e.message}`; }
    btns.forEach((b) => { b.disabled = false; });
    renderCams();
  }
  async function removeCam(id) {
    const c = cams.find((x) => x.id === id);
    if (!confirm(`${t('cam_remove_q')} « ${c ? c.name : id} » ?`)) return;
    try { await camApi('api/cameras/' + encodeURIComponent(id), { method: 'DELETE' }); camMsg = ''; camCls = ''; }
    catch (e) { camCls = 'err'; camMsg = `${t('cam_error')} : ${e.message}`; }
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

  // -------------------------------------------------------------- open on phone
  function renderPhone() {
    const port = location.port || '5000';
    const localHost = ['localhost', '127.0.0.1', '::1', ''].includes(location.hostname);
    let url = '';
    if (cfg && cfg.lan_ip) url = `http://${cfg.lan_ip}:${port}`;
    else if (!localHost) url = `${location.protocol}//${location.host}`;
    $('phone-url').textContent = url || `http://<IP>:${port}`;
    $('phone-hint').textContent = url ? t('phone_hint') : t('phone_local');
  }

  function applyLang() {
    document.documentElement.lang = lang;
    document.querySelectorAll('[data-i18n]').forEach((el) => { el.textContent = t(el.dataset.i18n); });
    document.querySelectorAll('[data-i18n-ph]').forEach((el) => { el.placeholder = t(el.dataset.i18nPh); });
    $('lang').textContent = lang === 'fr' ? 'EN' : 'FR';
    document.title = lang === 'fr' ? 'SolarSense – Tableau de bord' : 'SolarSense – Dashboard';
    if (cfg) $('footer').textContent = I18N[lang].footer(cfg);
    lastDist = undefined;
    renderConn(); renderHero(); renderDistance(); renderStats(); renderHistory(); renderCams(); renderPhone();
    for (const item of live.values()) fillDetRow(item.el, item.d);
    $('det-recent').replaceChildren();                       // recent rows were in the old language
    sweepLive();
  }

  // ------------------------------------------------------------------ init
  placeIcons();
  placeTrip();
  document.querySelectorAll('[data-cmd]').forEach((b) =>
    b.addEventListener('click', () => sendCmd(JSON.parse(b.dataset.cmd))));
  document.querySelectorAll('[data-stop]').forEach((b) => b.addEventListener('click', () => sendCmd({ alarm: 'off' })));
  $('lang').addEventListener('click', () => {
    lang = lang === 'fr' ? 'en' : 'fr';
    try { localStorage.setItem('ss-lang', lang); } catch (e) { /* no storage */ }
    applyLang();
  });
  $('lightbox-x').addEventListener('click', () => $('lightbox').close());
  $('lightbox').addEventListener('click', (e) => { if (e.target === $('lightbox')) $('lightbox').close(); });
  // highlight the pill of the section in view
  const navLinks = [...document.querySelectorAll('.pillnav a')];
  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver((entries) => entries.forEach((en) => {
      if (en.isIntersecting) navLinks.forEach((a) => a.classList.toggle('active', a.getAttribute('href') === '#' + en.target.id));
    }), { rootMargin: '-40% 0px -55% 0px' });
    ['dash', 'cams', 'hist'].forEach((id) => io.observe($(id)));
  }
  setInterval(() => { renderHero(); renderDistance(); sweepLive(); }, 500);   // offline after 4 s, snooze countdown

  (async () => {
    cfg = await loadConfig();
    cfg.ws_url = cfg.ws_url.replace('{browser}', location.hostname || 'localhost');
    if (cfg.video) initCams();
    applyLang();
    connect();
    loadHistory();
  })();
})();
