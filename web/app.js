// AI Embroidery Digitizer — the four screens. Plain JavaScript, no build step.
'use strict';

const $ = (sel) => document.querySelector(sel);
const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
};

// Little line drawings for the picture buttons (24 x 24, drawn with the text color).
const SHIRT = 'M8 3 4 5 2 9l3 2 1-1v10h12V10l1 1 3-2-2-4-4-2a4 4 0 0 1-8 0Z';
const ICONS = {
  garment: SHIRT,
  project: 'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20Z M12 7l1.5 3.2 3.5.4-2.6 2.4.7 3.5-3.1-1.8-3.1 1.8.7-3.5L7 10.6l3.5-.4Z',
  tshirt: SHIRT,
  hoodie: 'M8 4 4 6 2 11l3 1 1-2v10h12V10l1 2 3-1-2-5-4-2c-1 2-2 3-4 3S9 6 8 4Z M10 13h4v3h-4Z',
  polo: 'M8 3 4 5 2 9l3 2 1-1v10h12V10l1 1 3-2-2-4-4-2-4 4-4-4Z M12 7v5',
  hat: 'M4 15a8 8 0 0 1 16 0v1H4Z M20 16l2 2.5H10 M12 7V5.5',
  softhat: 'M4 15a8 8 0 0 1 16 0v1H4Z M20 16l2 2.5H10 M12 7V5.5',
  towel: 'M6 3h12v15H6Z M6 18v3h12v-3 M9 6.5h6 M9 9h6',
  denim: 'M7 3h10l1 18h-4l-2-10-2 10H6Z M7 6h10',
  fleece: 'M8 4 4 6 2 11l3 1 1-2v10h12V10l1 2 3-1-2-5-4-2c-1 2-2 3-4 3S9 6 8 4Z',
  leather: 'M5 4h14l-1 5 1 11H5l1-11Z M9 9h6',
  neoprene: 'M8 4h8l1 16H7Z M8 9h8',
  delicate: 'M4 6c5-3 11 3 16 0v12c-5 3-11-3-16 0Z',
  beanie: 'M5 16a7 7 0 0 1 14 0Z M4 16h16v4H4Z M12 9V7',
  left_chest: `${SHIRT} M14 9.5h2.5V12H14Z`,
  full_front: `${SHIRT} M9 9.5h6v6H9Z`,
  hat_front: 'M4 15a8 8 0 0 1 16 0v1H4Z M20 16l2 2.5H10 M10 11h4v3h-4Z',
  custom: 'M3 8h18v8H3Z M7 8v3 M11 8v4 M15 8v3 M19 8v4',
  feltie: 'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20Z M12 7l1.5 3.2 3.5.4-2.6 2.4.7 3.5-3.1-1.8-3.1 1.8.7-3.5L7 10.6l3.5-.4Z',
  keyfob: 'M12 9a5.5 5.5 0 1 0 0 11 5.5 5.5 0 0 0 0-11Z M10 9V4a2 2 0 0 1 4 0v5',
  coaster: 'M7 4h10a3 3 0 0 1 3 3v10a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3V7a3 3 0 0 1 3-3Z M9 9h6v6H9Z',
  ornament: 'M12 7a7 7 0 1 0 0 14 7 7 0 0 0 0-14Z M10 7V4h4v3 M12 4V2',
  plush: 'M12 6a7 7 0 1 0 0 14 7 7 0 0 0 0-14Z M6.5 7.5a2.5 2.5 0 1 1 3-3 M17.5 7.5a2.5 2.5 0 1 0-3-3 M10 12.5h.01 M14 12.5h.01 M11 15.5c.6.5 1.4.5 2 0',
  zipbag: 'M3 7h18v12H3Z M3 10.5h18 M8 8.7h8',
  pillow: 'M5 5c4 1 10 1 14 0-1 4-1 10 0 14-4-1-10-1-14 0 1-4 1-10 0-14Z',
  pillowpanel: 'M4 4h16v16H4Z M8 8h8v8H8Z',
  lace: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Z M12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9Z M12 3v4.5 M12 16.5V21 M3 12h4.5 M16.5 12H21',
  circle: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Z',
  square: 'M7 4h10a3 3 0 0 1 3 3v10a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3V7a3 3 0 0 1 3-3Z',
  follow: 'M12 3c4 0 8 2 8 6 0 3-2 4-2 6s1 5-6 6c-5 0-8-3-8-7 0-3 2-4 2-6 0-3 2-5 6-5Z',
  rect: 'M3 7h18v10H3Z',
  auto: 'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20Z M8.5 12.5l2.5 2.5 4.5-5',
  api: 'M14.5 9.5a4.5 4.5 0 1 0-4 4L8 16H6v2H4v2h3l6.5-6.5a4.5 4.5 0 0 0 1-4Z',
};

function icon(id) {
  const d = ICONS[id];
  if (!d) return null;
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('class', 'ico');
  svg.setAttribute('fill', 'none');
  svg.setAttribute('stroke', 'currentColor');
  svg.setAttribute('stroke-width', '1.5');
  svg.setAttribute('stroke-linecap', 'round');
  svg.setAttribute('stroke-linejoin', 'round');
  svg.setAttribute('aria-hidden', 'true');
  const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  path.setAttribute('d', d);
  svg.append(path);
  return svg;
}

const GARMENT_COLORS = ['#eeece6', '#9aa0a8', '#23262d', '#1f2a44', '#8f1f24'];
const NO_SERVER = "We couldn't reach the digitizer. Make sure its window is still open, then try again.";

const remembered = (key, fallback) => {
  try { return localStorage.getItem(key) || fallback; } catch { return fallback; }
};
const remember = (key, value) => {
  try { localStorage.setItem(key, value); } catch { /* private window: fine, just not remembered */ }
};

const state = {
  options: null,
  ai: null,                 // { provider, chatgpt, has_key, spent_today_usd, estimate_usd, ... }
  skipAi: false,            // the user pressed "Skip AI" for this picture
  file: null,
  size: 'left_chest',
  sizeChosenByHand: false,
  fabric: 'tshirt',
  mode: 'garment',          // 'garment' (decorate something) or 'project' (in-the-hoop item)
  project: { type: 'feltie', shape: 'circle', size_in: 3 },
  cleanupId: null,          // the picture as cleaned up on screen 2
  cleanupFor: null,         // which picture/size/garment that clean-up was made for
  cleanup: null,
  version: null,            // the chosen version
  stitchedFor: null,        // which version/colors the current stitches were made for
  colors: 6,                // the most thread colors allowed (the user's choice)
  colorsUsed: null,         // how many the current design really uses
  maxColors: 6,
  sizeIn: null,             // widest side chosen on the Stitches screen (null = screen 1's)
  density: 0,               // softer (-2) .. denser (+2)
  inside: 'auto',           // blank areas inside the design: auto | sew | open
  shading: 'auto',          // outlined art: auto (one color per area) | keep (shades stay)
  prep: { flatten: 'auto', raise_letters: false, flatten_shape: 'outline', baste: 'off' },   // holding the fabric down: flattening layer, basting
  dropTextMm: 0,            // text shorter than this is left out (a one-click fix)
  letters: 'auto',          // words: auto | retype (embroidery lettering) | trace
  aiAssist: 'auto',         // ChatGPT plans the stitches: auto | on | off
  placing: null,            // words waiting for a click to say where they go
  moreFabrics: false,
  jobId: null,
  result: null,
  machine: remembered('machine', 'brother'),
  brand: remembered('brand', ''),   // thread brand shown on the Download screen
  plain: remembered('plainView', '') === '1',   // realistic view off: plain stitch lines
  edits: [],                // the user's own changes, made by clicking the preview
  past: [],                 // undo: the settings before each change on the Stitches screen
  future: [],               // redo: changes that were undone
  actual: false,           // preview at real size instead of fitted
  garment: GARMENT_COLORS[0],
  runToken: 0,
};

const money = (usd) => (usd < 1 ? `${Math.max(1, Math.round(usd * 100))}¢` : `$${usd.toFixed(2)}`);

// ───────────────────────── talking to the server ─────────────────────────
async function api(path, options) {
  let res;
  try { res = await fetch(path, options); } catch { throw new Error(NO_SERVER); }
  let body = null;
  try { body = await res.json(); } catch { /* not JSON */ }
  if (!res.ok) throw new Error((body && body.error) || NO_SERVER);
  return body;
}

// Wait for a background job, showing its plain-words progress. Resolves with the job.
async function waitFor(path, token, labelEl) {
  while (token === state.runToken) {
    const job = await api(path);
    if (token !== state.runToken) break;
    if (job.status === 'done') return job;
    if (job.status === 'error') throw new Error(job.error || NO_SERVER);
    labelEl.textContent = job.label || 'Working…';
    await new Promise((r) => setTimeout(r, 350));
  }
  return null;   // the user moved on
}

// ───────────────────────── moving between screens ─────────────────────────
function go(step) {
  for (const n of [1, 2, 3, 4, 5]) $('#screen' + n).hidden = n !== step;
  if (step !== 3) stopSim();
  document.querySelectorAll('.steps li').forEach((li) => {
    const n = Number(li.dataset.step);
    li.classList.toggle('current', n === step);
    li.classList.toggle('done', n < step);
  });
  window.scrollTo(0, 0);
  if (step === 1) renderAiLine();
  if (step === 3 && state.result) draw();
  renderStatus();
}

// ───────────────────────── screen 1: picture ─────────────────────────
function choiceButtons(box, items, current, onPick) {
  box.innerHTML = '';
  for (const item of items) {
    const b = el('button');
    b.type = 'button';
    b.dataset.id = item.id;
    const picture = icon(item.icon || item.id);
    if (picture) b.append(picture);
    const label = el('span', 'label', item.name);
    if (item.detail) label.appendChild(el('small', '', item.detail));
    b.append(label);
    b.classList.toggle('on', item.id === current);
    b.addEventListener('click', () => onPick(item.id));
    box.appendChild(b);
  }
}

function renderChoices() {
  choiceButtons($('#modes'), [
    { id: 'garment', name: 'Decorate a garment', detail: 'Shirt, hat, towel…' },
    { id: 'project', name: 'Make a project', detail: 'Patch, key fob, coaster…' },
  ], state.mode, (id) => { state.mode = id; renderChoices(); });
  $('#garmentQs').hidden = state.mode !== 'garment';
  $('#projectQs').hidden = state.mode !== 'project';
  const types = state.options.projects.types;
  const type = types.find((t) => t.id === state.project.type) || types[0];
  choiceButtons($('#projTypes'), types, type.id, (id) => {
    const t = types.find((x) => x.id === id);
    const shape = t.shapes.includes(state.project.shape) ? state.project.shape : t.shapes[0];
    state.project = { type: id, shape, size_in: t.default_in };
    renderChoices();
  });
  if (!type.shapes.includes(state.project.shape)) state.project.shape = type.shapes[0];
  $('#projShapeQ').hidden = type.shapes.length < 2;       // a zipper bag is always a rectangle
  const shapes = state.options.projects.shapes.filter((sh) => type.shapes.includes(sh.id));
  choiceButtons($('#projShapes'), shapes, state.project.shape, (id) => {
    state.project = { ...state.project, shape: id };
    renderChoices();
  });
  choiceButtons($('#projSizes'), type.sizes_in.map((v) => ({ id: String(v), name: `${v} in` })),
    String(state.project.size_in), (id) => {
      state.project = { ...state.project, size_in: Number(id) };
      renderChoices();
    });
  choiceButtons($('#sizes'), state.options.sizes, state.size, (id) => {
    state.size = id;
    state.sizeChosenByHand = true;
    renderChoices();
  });
  $('#customRow').hidden = state.size !== 'custom';
  const shown = state.options.fabrics.filter((f) => state.moreFabrics || !f.more || f.id === state.fabric);
  $('#moreFabrics').hidden = state.moreFabrics || !state.options.fabrics.some((f) => f.more);
  choiceButtons($('#fabrics'), shown, state.fabric, (id) => {
    state.fabric = id;
    // hats have their own size; pick it unless the user already chose a size themselves
    if (!state.sizeChosenByHand) state.size = ['hat', 'softhat'].includes(id) ? 'hat_front' : 'left_chest';
    renderChoices();
  });
}

function renderAiLine() {
  const p = $('#aiLine');
  p.innerHTML = '';
  if (!state.ai) return;
  if (state.ai.provider === 'chatgpt') {
    p.textContent = 'AI clean-up is on, using your ChatGPT plan. It takes a minute or two a picture.';
  } else if (state.ai.provider === 'api') {
    p.textContent = `AI clean-up costs about ${money(state.ai.estimate_usd)} a picture. ` +
      `Today so far: $${state.ai.spent_today_usd.toFixed(2)} of $${state.ai.daily_spend_cap_usd.toFixed(2)}.`;
  } else {
    p.append('AI clean-up is off. ');
    const b = el('button', 'link', 'Turn it on');
    b.type = 'button';
    b.addEventListener('click', openSettings);
    p.append(b, ' in Settings. The app works without it too.');
  }
}

function showUploadError(text) {
  const p = $('#uploadError');
  p.textContent = text || '';
  p.hidden = !text;
}

// Machine files can't be opened yet (Step 5 of the plan); say so plainly instead of failing.
const MACHINE_FILE = /\.(pes|pec|dst|dsb|dsz|exp|jef|sew|vp3|vip|hus|xxx|emb|art|pcs|csd|10o|u01|tbf|shv|phc|phb|ksm|tap|stx|zsk|t01|edr|inf)$/i;

// Any picture the window can show (BMP, GIF, SVG, AVIF…) is turned into a PNG first, so the
// user never has to convert a file. Returns null if it isn't a picture we can read.
async function asPicture(file) {
  if (/^image\/(png|jpeg|webp)$/.test(file.type)) return file;
  const svg = file.type === 'image/svg+xml' || /\.svg$/i.test(file.name || '');
  if (!/^image\//.test(file.type) && !svg && !/\.(bmp|gif|avif|ico)$/i.test(file.name || '')) return null;
  const url = URL.createObjectURL(svg ? new Blob([await file.text()], { type: 'image/svg+xml' }) : file);
  try {
    const img = new Image();
    img.src = url;
    await img.decode();
    let w = img.naturalWidth || 1000;
    let h = img.naturalHeight || 1000;
    const k = svg ? 2000 / Math.max(w, h) : Math.min(1, 6000 / Math.max(w, h));  // drawings: sharp
    w = Math.max(1, Math.round(w * k));
    h = Math.max(1, Math.round(h * k));
    const cv = document.createElement('canvas');
    cv.width = w;
    cv.height = h;
    cv.getContext('2d').drawImage(img, 0, 0, w, h);
    const blob = await new Promise((res) => cv.toBlob(res, 'image/png'));
    if (!blob) return null;
    return new File([blob], (file.name || 'picture').replace(/\.[^.]+$/, '') + '.png', { type: 'image/png' });
  } catch {
    return null;
  } finally {
    URL.revokeObjectURL(url);
  }
}

async function setFile(file) {
  if (!file) return false;
  if (MACHINE_FILE.test(file.name || '')) {
    showUploadError("Opening machine files (PES, DST and others) isn't ready yet. " +
      'For now, use a picture of the design.');
    return false;
  }
  const picture = await asPicture(file);
  if (!picture) {
    showUploadError("That file isn't a picture we can use. Please choose a PNG, JPG, WEBP, BMP, GIF or SVG.");
    return false;
  }
  file = picture;
  showUploadError('');
  hideResume();
  state.file = file;
  state.fileStamp = Date.now();
  state.colors = state.maxColors;      // a new picture starts from the default again
  state.colorsUsed = null;
  state.skipAi = false;
  const img = $('#thumb');
  if (img.src) URL.revokeObjectURL(img.src);
  img.src = URL.createObjectURL(file);
  img.hidden = false;
  $('#drop').classList.add('has');
  $('#dropText').querySelector('strong').textContent = 'Click or drop to use a different picture';
  $('#next1').disabled = false;
  return true;
}

// A file dragged from File Explorer can be dropped anywhere in the window. On the first
// screen it becomes the picture; on any other screen it starts a new design with it (the
// design that was open is already saved in My projects).
function setupDropAnywhere() {
  const cover = $('#dropCover');
  let depth = 0;
  const hasFiles = (e) => [...((e.dataTransfer && e.dataTransfer.types) || [])].includes('Files');
  window.addEventListener('dragenter', (e) => {
    if (!hasFiles(e)) return;
    depth += 1;
    $('#dropCoverText').textContent = $('#screen1').hidden
      ? 'Drop your picture to start a new design' : 'Drop your picture';
    cover.hidden = false;
  });
  window.addEventListener('dragleave', (e) => {
    if (!hasFiles(e)) return;
    depth = Math.max(0, depth - 1);
    if (!depth) cover.hidden = true;
  });
  window.addEventListener('dragover', (e) => e.preventDefault());
  window.addEventListener('drop', async (e) => {
    e.preventDefault();
    depth = 0;
    cover.hidden = true;
    $('#drop').classList.remove('over');
    const file = e.dataTransfer && e.dataTransfer.files[0];
    if (!file) return;
    if ($('#screen1').hidden) {
      const hadDesign = !!state.jobId;
      startOver(false);
      if (await setFile(file) && hadDesign) toast('Your last design is saved in My projects.');
    } else {
      setFile(file);
    }
  });
}

function setupScreen1() {
  const drop = $('#drop');
  const input = $('#fileInput');
  drop.addEventListener('click', () => input.click());
  drop.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); input.click(); }
  });
  input.addEventListener('change', () => { setFile(input.files[0]); input.value = ''; });
  for (const ev of ['dragenter', 'dragover']) {
    drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add('over'); });
  }
  drop.addEventListener('dragleave', () => drop.classList.remove('over'));
  setupDropAnywhere();         // (the drop itself is handled for the whole window)
  window.addEventListener('paste', (e) => {
    if ($('#screen1').hidden) return;
    const item = [...(e.clipboardData?.items || [])].find((i) => i.type.startsWith('image/'));
    if (item) setFile(item.getAsFile());
  });
  $('#sampleBtn').addEventListener('click', async () => {
    try {
      const blob = await (await fetch('samples/sample_logo.png')).blob();
      setFile(new File([blob], 'sample logo.png', { type: 'image/png' }));
    } catch {
      showUploadError("We couldn't load the sample. Please choose your own picture.");
    }
  });
  $('#next1').addEventListener('click', () => { if (state.file) startCleanup(); });
  $('#moreFabrics').addEventListener('click', () => { state.moreFabrics = true; renderChoices(); });
}

// ───────────────────────── screen 2: clean up ─────────────────────────
function showCleanupStage(which) {
  $('#cWorking').hidden = which !== 'working';
  $('#cFailed').hidden = which !== 'failed';
  $('#cReady').hidden = which !== 'ready';
  $('#next2').disabled = which !== 'ready';
}

function cleanupKey() {
  return [state.fileStamp, state.size, state.size === 'custom' ? $('#customIn').value : '',
    state.fabric, state.ai && state.ai.provider, state.skipAi,
    state.mode === 'project' ? JSON.stringify(state.project) : ''].join('|');
}

async function startCleanup() {
  go(2);
  // Coming back with nothing changed? Keep the versions (and the choice) already made.
  if (state.cleanup && state.cleanupFor === cleanupKey()) { showCleanup(); return; }

  const token = ++state.runToken;
  state.cleanup = null;
  state.result = null;
  state.stitchedFor = null;
  state.sizeIn = null;                 // a new clean-up starts from screen 1's size again
  state.density = 0;
  state.inside = 'auto';
  state.shading = 'auto';
  state.prep = { flatten: 'auto', raise_letters: false, flatten_shape: 'outline', baste: 'off' };
  state.guides = [];
  state.dropTextMm = 0;
  state.letters = 'auto';
  state.edits = [];
  state.savedAt = null;
  clearHistory();
  showCleanupStage('working');
  $('#cLabel').textContent = 'Getting started…';
  $('#skipAi').hidden = state.skipAi || !(state.ai && state.ai.provider);
  const key = cleanupKey();

  const form = new FormData();
  form.append('file', state.file, state.file.name || 'design.png');
  form.append('size', state.size);
  form.append('custom_in', $('#customIn').value || '4');
  form.append('fabric', state.fabric);
  form.append('use_ai', state.skipAi ? 'false' : 'true');
  if (state.mode === 'project') form.append('project', JSON.stringify(state.project));
  try {
    const { id } = await api('api/cleanup', { method: 'POST', body: form });
    const job = await waitFor('api/cleanup/' + id, token, $('#cLabel'));
    if (!job) return;
    state.cleanupId = id;
    state.cleanupFor = key;
    state.cleanup = job.result;
    state.version = job.result.default;
    state.imageStamp = Date.now();
    showCleanup();
  } catch (err) {
    if (token !== state.runToken) return;
    $('#cFailText').textContent = err.message;
    showCleanupStage('failed');
  }
}

function notice(sel, text, withSettingsLink) {
  const p = $(sel);
  p.innerHTML = '';
  p.hidden = !text;
  if (!text) return;
  p.append(text + ' ');
  if (withSettingsLink) {
    const b = el('button', 'link', 'Open Settings');
    b.type = 'button';
    b.addEventListener('click', openSettings);
    p.append(b);
  }
}

function showCleanup() {
  const c = state.cleanup;
  showCleanupStage('ready');
  if (c.spend) state.ai = c.spend;
  notice('#cNote', c.ai.note, ['off', 'no_key', 'bad_key', 'cap', 'chatgpt_missing',
    'chatgpt_signed_out'].includes(c.ai.problem));
  if (c.ai.problem === 'skipped') {
    const p = $('#cNote');
    p.hidden = false;
    p.textContent = 'You skipped AI for this picture. ';
    const b = el('button', 'link', 'Use AI after all');
    b.type = 'button';
    b.addEventListener('click', () => { state.skipAi = false; startCleanup(); });
    p.append(b);
  }
  notice('#cTip', c.tip);
  notice('#cFlash', c.flash);
  if (!c.versions.some((v) => v.id === state.version)) state.version = c.default;

  const box = $('#versions');
  box.innerHTML = '';
  const img = (name) => `api/cleanup/${state.cleanupId}/image/${name}?t=${state.imageStamp}`;
  for (const v of c.versions) {
    const card = el('div', 'version' + (v.id === state.version ? ' on' : ''));
    card.tabIndex = 0;
    card.setAttribute('role', 'radio');
    card.setAttribute('aria-checked', String(v.id === state.version));
    const pick = () => {
      if (state.version !== v.id) { state.edits = []; clearHistory(); }
      state.version = v.id;
      showCleanup();
    };
    card.addEventListener('click', pick);
    card.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(); }
    });

    const title = el('h3');
    title.append(el('span', 'tick'), v.name);
    card.append(title, el('p', '', v.blurb));

    // before / after slider: your picture on the left, this version on the right
    const ba = el('div', 'ba');
    const after = el('img');
    after.src = img(v.id);
    after.alt = v.name + ' version';
    const before = el('img');
    before.src = img('source');
    before.alt = 'Your picture';
    const slider = el('input');
    slider.type = 'range';
    slider.min = '0';
    slider.max = '100';
    slider.value = '50';
    slider.setAttribute('aria-label', 'Slide to compare your picture with this version');
    const clip = () => { before.style.clipPath = `inset(0 ${100 - slider.value}% 0 0)`; };
    slider.addEventListener('input', clip);
    slider.addEventListener('click', (e) => e.stopPropagation());
    clip();
    ba.append(after, before, el('span', 'tag l', 'Before'), el('span', 'tag r', 'After'), slider);
    card.append(ba);

    const chips = el('div', 'chips');
    chips.setAttribute('aria-label', 'Thread colors');
    for (const hex of v.colors) {
      const s = el('span');
      s.style.background = hex;
      chips.append(s);
    }
    card.append(chips);

    if (v.text_warning) {
      const w = el('div', 'warn');
      w.append(`AI changed your text. It should say "${v.text_warning.expected.join(' / ')}" ` +
        `but this version says "${v.text_warning.found.join(' / ') || 'nothing'}".`);
      if (['faithful', 'simplified', 'bold'].includes(v.id)) {
        const b = el('button', '', 'Fix it: draw again');
        b.type = 'button';
        b.addEventListener('click', (e) => { e.stopPropagation(); changeVersions('retry', v.id); });
        w.append(document.createElement('br'), b);
      }
      card.append(w);
    }
    box.append(card);
  }

  $('#tweakBox').hidden = !c.ai.used;
  const s = state.ai;
  $('#cCost').textContent = c.ai.used && s && s.provider === 'api'
    ? `AI spending today: $${s.spent_today_usd.toFixed(2)} of $${s.daily_spend_cap_usd.toFixed(2)}.`
    : '';
}

// "Make this change" and "draw again": both ask the AI for one more version.
async function changeVersions(kind, version) {
  const token = ++state.runToken;
  const form = new FormData();
  form.append('version', version);
  if (kind === 'tweak') form.append('change', $('#tweakText').value);
  showCleanupStage('working');
  $('#cLabel').textContent = kind === 'tweak' ? 'Making your change…' : 'Drawing it again…';
  try {
    await api(`api/cleanup/${state.cleanupId}/${kind}`, { method: 'POST', body: form });
    const job = await waitFor('api/cleanup/' + state.cleanupId, token, $('#cLabel'));
    if (!job) return;
    state.cleanup = job.result;
    state.imageStamp = Date.now();
    if (job.result.picked && !job.result.flash) state.version = job.result.picked;
    if (kind === 'tweak' && !job.result.flash) $('#tweakText').value = '';
    state.stitchedFor = null;
    showCleanup();
  } catch (err) {
    if (token !== state.runToken) return;
    state.cleanup.flash = err.message;
    showCleanup();
  }
}

function setupScreen2() {
  $('#back2').addEventListener('click', () => { state.runToken++; go(1); });
  $('#cFailBack').addEventListener('click', () => { state.runToken++; go(1); });
  $('#next2').addEventListener('click', () => startJob());
  $('#skipAi').addEventListener('click', () => { state.skipAi = true; startCleanup(); });
  $('#tweakBtn').addEventListener('click', () => {
    if ($('#tweakText').value.trim()) changeVersions('tweak', state.version);
  });
  $('#tweakText').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') { e.preventDefault(); $('#tweakBtn').click(); }
  });
}

// ───────────────────────── screen 3: stitches ─────────────────────────
function showStage(which) {
  $('#working').hidden = which !== 'working';
  $('#failed').hidden = which !== 'failed';
  $('#ready').hidden = which !== 'ready';
  $('#next3').disabled = which !== 'ready';
}

async function startJob(force) {
  go(3);
  const key = [state.cleanupId, state.version, state.imageStamp].join('|');
  if (!force && state.result && state.stitchedFor === key) { showResult(); return; }

  const token = ++state.runToken;
  state.result = null;
  showStage('working');
  $('#workLabel').textContent = 'Getting started…';
  const form = new FormData();
  form.append('cleanup_id', state.cleanupId);
  form.append('version', state.version);
  form.append('colors', String(state.colors));
  form.append('density', String(state.density));
  form.append('inside', state.inside);
  form.append('shading', state.shading);
  form.append('prep', JSON.stringify(state.prep));
  form.append('garment', state.garment);
  form.append('drop_text_mm', String(state.dropTextMm));
  form.append('letters', state.letters);
  form.append('ai_assist', state.skipAi ? 'off' : state.aiAssist);
  form.append('edits', JSON.stringify(state.edits));
  if (state.sizeIn) form.append('size_in', String(state.sizeIn));
  try {
    const { id } = await api('api/jobs', { method: 'POST', body: form });
    const job = await waitFor('api/jobs/' + id, token, $('#workLabel'));
    if (!job) return;
    state.jobId = id;
    state.result = job.result;
    state.stitchedFor = key;
    showResult();
  } catch (err) {
    if (token !== state.runToken) return;
    $('#failText').textContent = err.message;
    showStage('failed');
  }
}

const LIGHT_TEXT = {
  green: 'Ready to sew',
  yellow: 'Will sew, but check these',
  red: "This won't sew well yet",
};

function showResult() {
  const r = state.result;
  showStage('ready');

  $('#light').className = 'light ' + r.check.status;
  $('#lightText').textContent = LIGHT_TEXT[r.check.status];
  const ul = $('#messages');
  ul.innerHTML = '';
  for (const m of r.check.messages) {
    const li = el('li', m.level === 'red' ? 'red' : '', m.text);
    const row = el('div', 'fixes');
    if (m.spots && m.spots.length) {
      const b = el('button', 'show', 'Show me');
      b.type = 'button';
      b.addEventListener('click', () => zoomTo(m.spots));
      row.append(b);
    }
    for (const fix of m.fixes || []) {
      const b = el('button', '', fix.label);
      b.type = 'button';
      b.addEventListener('click', () => applyFix(fix.set, fix.label));
      row.append(b);
    }
    if (row.children.length) li.append(row);
    ul.append(li);
  }

  const s = r.stats;
  const rows = [
    ['Size', `${s.width_in} × ${s.height_in} in  (${s.width_mm} × ${s.height_mm} mm)`],
    ['Stitches', s.stitches.toLocaleString()],
    ['Thread colors', String(s.colors)],
    ['Trims', String(s.trims || 0)],
    ['Sewing time', `about ${s.sew_minutes} min`],
    ['Smallest hoop', r.check.hoop || 'none fits'],
  ];
  const dl = $('#stats');
  dl.innerHTML = '';
  for (const [k, v] of rows) dl.append(el('dt', '', k), el('dd', '', v));

  // Show how many colors the design really uses. If it came back with fewer than we allowed,
  // the picture has no more colors to give, so "+" is switched off. The limit itself stays
  // as it was: lowered to what this design happened to use (white left as bare fabric, say),
  // it made the next change squeeze two colors into one (a green area turned black).
  const noMore = s.colors < state.colors;
  state.colorsUsed = s.colors;
  $('#colorCount').textContent = String(s.colors);
  $('#fewer').disabled = s.colors <= 1;
  $('#more').disabled = noMore || s.colors >= state.maxColors;
  // for an in-the-hoop project the size is the finished item's, not the stitching's
  const sizeNow = r.project ? r.project.size_in : s.size_in;
  $('#sizeOut').textContent = `${sizeNow} in`;
  $('#smaller').disabled = sizeNow <= (r.project ? 1.5 : 0.75);
  $('#bigger').disabled = sizeNow >= (!r.project ? 20 : r.project.type === 'pillowpanel' ? 18 : 7);
  $('#density').value = String(r.density);
  renderDensityHint(r.density);
  $('#insideRow').hidden = !r.inside.present;
  $('#insideBox').checked = r.inside.sewn;
  // outlined art: shown when shading was taken out, or when she asked to keep it
  const ol = r.outlined || {};
  $('#shadingRow').hidden = !(ol.found && (ol.changed || !ol.on));
  $('#shadingBox').checked = ol.on !== false;
  renderPrep(r);
  dropFailedEdits(r);
  renderDelta(r);
  $('#tinyPanel').hidden = true;
  state.marks = null;
  renderUndo();
  renderLettering(r);
  renderAiHelp(r);
  renderThreadChips();
  if (state.focus != null && !(r.colors[state.focus])) state.focus = null;
  draw();
  setTimeout(() => { if (!$('#stage').hidden && $('#preview').offsetParent) showTip('stitches', $('#preview')); }, 400);
  renderDownload();
  saveProject();
}

// A one-click fix from the checks, or the size / softer-denser controls: change the setting
// and stitch again.
function applyFix(set, label = 'The fix') {
  change(label, () => {
    if (set.size_in !== undefined) state.sizeIn = Math.min(20, Math.max(0.5, Number(set.size_in)));
    if (set.density !== undefined) state.density = Math.min(2, Math.max(-2, Number(set.density)));
    if (set.drop_text_mm !== undefined) state.dropTextMm = Number(set.drop_text_mm) || 0;
  });
}

// ───────────────────────── undo and redo ─────────────────────────
// Every change on the Stitches screen can be taken back and done again, as many steps as
// you like (the last 50). Each step remembers the choices from before it, and the stitches
// are made again from those choices (quick, because the prepared design is kept).
const HISTORY_MAX = 50;
const HISTORY_KEYS = ['colors', 'sizeIn', 'density', 'inside', 'shading', 'prep', 'dropTextMm', 'letters', 'aiAssist', 'edits'];
const copy = (v) => (v === undefined ? v : JSON.parse(JSON.stringify(v)));

function snapshot(label) {
  const s = { label };
  for (const k of HISTORY_KEYS) s[k] = copy(state[k]);
  return s;
}

function restore(s) {
  for (const k of HISTORY_KEYS) if (k in s) state[k] = copy(s[k]);
  if (!Array.isArray(state.edits)) state.edits = [];
}

function clearHistory() {
  state.past = [];
  state.future = [];
}

// Make a change (`fn` sets the new choices) that Undo can take back, then stitch again.
function change(label, fn) {
  noteBefore(label);
  state.past.push(snapshot(label));
  if (state.past.length > HISTORY_MAX) state.past.shift();
  state.future = [];
  fn();
  startJob(true);
}

function undo() {
  const s = state.past.pop();
  if (!s) return;
  state.future.push(snapshot(s.label));
  restore(s);
  noteBefore(`Undo ${s.label.toLowerCase()}`);
  toast(`Undone: ${s.label}`);
  startJob(true);
}

function redo() {
  const s = state.future.pop();
  if (!s) return;
  state.past.push(snapshot(s.label));
  restore(s);
  noteBefore(s.label);
  toast(`Done again: ${s.label}`);
  startJob(true);
}

// A change the engine couldn't make (satin asked for on a shape that won't make columns):
// say why, and take it off the list so Undo doesn't have a do-nothing step.
function dropFailedEdits(r) {
  const notes = r.edit_notes || [];
  if (!notes.length) return;
  toast(notes[notes.length - 1].text, [], 8000);
  const bad = new Set(notes.map((n) => n.index));
  const before = JSON.stringify(state.edits);
  state.edits = state.edits.filter((_, i) => !bad.has(i));
  const last = state.past[state.past.length - 1];
  if (last && JSON.stringify(last.edits) === JSON.stringify(state.edits) && before !== JSON.stringify(state.edits)) {
    state.past.pop();
  }
  r.edit_notes = [];
}

// ───────────────────────── the live cost of each change ─────────────────────────
// After a change the status bar says what it cost or saved: stitches, trims, colours,
// minutes. Cost is what a shop charges by, so this is the number to watch.
function costOf(r) {
  return { stitches: r.stats.stitches, trims: r.stats.trims || 0, minutes: r.stats.sew_minutes,
    colors: new Set(r.colors.filter((x) => !x.label).map((x) => x.hex)).size };
}

function noteBefore(label) {
  state.before = state.result ? { label, ...costOf(state.result) } : null;
}

function renderDelta(r) {
  const out = $('#statusDelta');
  const b = state.before;
  state.before = null;
  clearTimeout(renderDelta.timer);
  if (!b) { out.hidden = true; return; }
  const now = costOf(r);
  const part = (n, one, many) => {
    if (!n) return '';
    const word = Math.abs(n) === 1 ? one : many;
    return `${n > 0 ? '+' : '−'}${Math.abs(n).toLocaleString()} ${word}`;
  };
  const bits = [part(now.stitches - b.stitches, 'stitch', 'stitches'),
    part(now.trims - b.trims, 'trim', 'trims'), part(now.colors - b.colors, 'color', 'colors'),
    part(now.minutes - b.minutes, 'min', 'min')].filter(Boolean);
  out.textContent = `${b.label}: ${bits.length ? bits.join(' · ') : 'no change in cost'}`;
  out.classList.toggle('up', now.stitches > b.stitches);
  out.hidden = false;
  renderDelta.timer = setTimeout(() => { out.hidden = true; }, 15000);
}

function renderUndo() {
  const last = state.past[state.past.length - 1];
  const next = state.future[state.future.length - 1];
  for (const id of ['#undoBtn', '#failUndo']) {
    $(id).hidden = !last;
    $(id).title = last ? `Undo: ${last.label} (Ctrl+Z)` : '';
  }
  $('#redoBtn').hidden = !next;
  $('#redoBtn').title = next ? `Redo: ${next.label} (Ctrl+Y)` : '';
}

const EDIT_LABELS = {
  color: 'Change color', recolor: 'Thread color', outline: 'Outline only', delete: 'Delete',
  retype: 'Retype the words', text: 'Add words', angle: 'Turn the stitches', tiny: 'Remove tiny pieces',
  applique: 'Fabric piece',
};
const LOOK_LABELS = { satin: 'Smooth and shiny', fill: 'Flat and woven', outline: 'Outline only', omit: "Don't sew",
  applique: 'Fabric piece' };

function shade(hex, amount) {
  const n = parseInt(hex.slice(1), 16);
  const ch = [n >> 16 & 255, n >> 8 & 255, n & 255].map((v) =>
    Math.round(amount < 0 ? v * (1 + amount) : v + (255 - v) * amount));
  return `rgb(${ch[0]},${ch[1]},${ch[2]})`;
}

// ───────────────────────── the thread picture and the sew-out simulator ─────────────────────────
// Every stitch is drawn as a thread-thick line, in sewing order so later thread covers
// earlier. The picture is drawn several times larger than it is shown (at least 12 pixels
// per millimetre) and then shrunk smoothly, so each thread stays a clean line.
// `sim` remembers how far the drawing has got, so the simulator can add stitches a few at a
// time instead of starting again for every frame.
const sim = { big: null, g: null, s: 1, ox: 0, oy: 0, total: 0, drawn: 0, cursor: null,
  playing: false, raf: 0, last: null };
// Zoom and pan of the design on screen: canvas pixel = picture pixel × z + (x, y).
const view = { z: 1, x: 0, y: 0, timer: 0 };
const ZOOM_MIN = 1;
const ZOOM_MAX = 16;

function totalStitches(r) {
  let n = 0;
  for (const b of r.blocks) for (const seg of b.segments) n += seg.length / 2;
  return n;
}

function setupCanvas() {
  const r = state.result;
  const cv = $('#preview');
  const [minx, miny, maxx, maxy] = r.bounds;
  const dpr = window.devicePixelRatio || 1;
  let W;
  let H;
  if (state.actual) {                       // real size, by this screen's own measure, plus a margin
    const pxPerMm = screenPxPerMm();
    W = Math.round((maxx - minx + 12) * pxPerMm);
    H = Math.round((maxy - miny + 12) * pxPerMm);
  } else {
    W = cv.parentElement.clientWidth;
    H = Math.round(Math.max(300, Math.min(W, window.innerHeight - 270)));
  }
  cv.width = Math.round(W * dpr);
  cv.height = Math.round(H * dpr);
  cv.style.width = W + 'px';
  cv.style.height = H + 'px';

  const pad = (state.actual ? 6 * screenPxPerMm() : 18) * dpr;
  const shown = Math.min((cv.width - 2 * pad) / (maxx - minx), (cv.height - 2 * pad) / (maxy - miny));
  const k = Math.max(1, Math.min(12 / shown, 4096 / Math.max(cv.width, cv.height)));
  sim.big = document.createElement('canvas');
  sim.big.width = Math.round(cv.width * k);
  sim.big.height = Math.round(cv.height * k);
  sim.g = sim.big.getContext('2d');
  // The thread is drawn on its own layer over the fabric-and-shadows layer, so a stitch's
  // shadow always falls on the fabric and never on the thread sewn just before it (which
  // drew dark streaks across fills and satin that aren't there in the sewing).
  sim.top = document.createElement('canvas');
  sim.top.width = sim.big.width;
  sim.top.height = sim.big.height;
  sim.tg = sim.top.getContext('2d');
  sim.both = document.createElement('canvas');
  sim.both.width = sim.big.width;
  sim.both.height = sim.big.height;
  sim.k = k;
  sim.s = shown * k;                                     // pixels per millimetre while drawing
  sim.ox = (sim.big.width - (maxx - minx) * sim.s) / 2 - minx * sim.s;
  sim.oy = (sim.big.height - (maxy - miny) * sim.s) / 2 - miny * sim.s;
  sim.total = totalStitches(r);
  if (state.actual) { view.z = 1; view.x = 0; view.y = 0; }
  clampView();
  resetDrawing();
}

function resetDrawing() {
  sim.g.fillStyle = state.garment;
  sim.g.fillRect(0, 0, sim.big.width, sim.big.height);
  sim.g.lineCap = 'round';
  sim.g.lineJoin = 'round';
  sim.tg.clearRect(0, 0, sim.top.width, sim.top.height);
  sim.tg.lineCap = 'round';
  sim.tg.lineJoin = 'round';
  sim.drawn = 0;
  sim.cursor = { b: 0, sg: 0, p: 0 };
  sim.last = null;
  sim.laid = -1;
}

// Appliqué fabric: a flat piece of cloth laid when the machine reaches its stop. It covers
// what was sewn before it (its own outline too); the rest sews on top.
function layFabric(ctx, ids, P, alpha) {
  const pieces = (state.result.applique && state.result.applique.pieces) || [];
  for (const id of ids) {
    const piece = pieces[id];
    if (!piece) continue;
    ctx.save();
    ctx.beginPath();
    for (const ring of piece.rings) {
      for (let q = 0; q < ring.length; q += 2) {
        const [x, y] = P(ring[q], ring[q + 1]);
        if (q === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.closePath();
    }
    ctx.globalAlpha = alpha;
    ctx.fillStyle = piece.hex;
    if (alpha === 1) { ctx.shadowColor = 'rgba(0,0,0,.35)'; ctx.shadowBlur = 0.25 * sim.s; ctx.shadowOffsetX = ctx.shadowOffsetY = 0.12 * sim.s; }
    ctx.fill('evenodd');
    ctx.restore();
  }
}

// Add stitches to the big picture until `n` of them are drawn.
function drawTo(n) {
  const r = state.result;
  n = Math.max(0, Math.min(sim.total, Math.round(n)));
  if (n < sim.drawn) resetDrawing();
  const g = sim.g;          // fabric and shadows
  const t = sim.tg;         // thread
  const s = sim.s;
  // Thread is drawn at the width it really lies (about 0.3 mm for 40-weight), so coverage
  // on screen is honest: a fill that is too open shows the fabric here as it would sewn.
  // Every stitch is drawn as its own piece of thread, the way it lies on the fabric: a soft
  // shadow under it, the thread itself shaded by which way it runs (thread catches the light
  // differently by direction, which is what makes satin shine and fills look woven), and a
  // thin highlight down its middle.
  const lw = 0.32 * s;      // 40-weight thread as it lies (wider would hide thin coverage)
  const c = sim.cursor;
  g.lineCap = 'round';
  while (sim.drawn < n && c.b < r.blocks.length) {
    const block = r.blocks[c.b];
    if (block.fabric && sim.laid < c.b) {
      layFabric(t, block.fabric, (x, y) => [x * s + sim.ox, y * s + sim.oy], 1);
      sim.laid = c.b;
    }
    const seg = block.segments[c.sg];
    if (!seg) { c.b += 1; c.sg = 0; c.p = 0; continue; }
    const points = seg.length / 2;
    if (c.p >= points) { c.sg += 1; c.p = 0; continue; }
    const end = Math.min(points, c.p + Math.min(60, n - sim.drawn));
    const rgb = hexRgb(block.hex);
    // shadows of this run of stitches first, so a stitch's shadow falls on the fabric, not
    // on the thread beside it (which would streak a satin column)
    const sh = 0.12 * s;
    g.strokeStyle = rgbStr(rgb, 0.45); g.globalAlpha = 0.3; g.lineWidth = lw * 1.1;
    g.beginPath();
    for (let q = Math.max(1, c.p); q < end; q += 1) {
      g.moveTo(seg[(q - 1) * 2] * s + sim.ox + sh, seg[(q - 1) * 2 + 1] * s + sim.oy + sh);
      g.lineTo(seg[q * 2] * s + sim.ox + sh, seg[q * 2 + 1] * s + sim.oy + sh);
    }
    g.stroke();
    g.globalAlpha = 1;
    t.lineCap = 'round';
    for (let q = Math.max(1, c.p); q < end; q += 1) {
      const x0 = seg[(q - 1) * 2] * s + sim.ox; const y0 = seg[(q - 1) * 2 + 1] * s + sim.oy;
      const x1 = seg[q * 2] * s + sim.ox; const y1 = seg[q * 2 + 1] * s + sim.oy;
      const len = Math.hypot(x1 - x0, y1 - y0);
      if (len < 0.05 * s) continue;
      const lit = threadLight(Math.atan2(y1 - y0, x1 - x0));
      t.beginPath(); t.moveTo(x0, y0); t.lineTo(x1, y1);
      t.strokeStyle = rgbStr(rgb, 0.84 * lit); t.lineWidth = lw; t.stroke();          // thread edge
      t.strokeStyle = rgbStr(rgb, lit); t.lineWidth = lw * 0.86; t.stroke();          // thread
      t.globalAlpha = 0.4;
      // (the sheen follows the thread's own brightness: a bright streak on black thread
      // makes a solid black fill look hatched)
      t.strokeStyle = rgbStr(rgb, 1.25 * lit, 0.06 + 0.2 * (rgb[0] + rgb[1] + rgb[2]) / 765);
      t.lineWidth = lw * 0.22; t.stroke();                                           // sheen
      t.globalAlpha = 1;
    }
    sim.drawn += end - c.p;
    sim.last = [seg[(end - 1) * 2], seg[(end - 1) * 2 + 1]];
    c.p = end;
  }
}

function hexRgb(hex) {
  const v = parseInt(hex.slice(1), 16);
  return [v >> 16 & 255, v >> 8 & 255, v & 255];
}

// How bright a thread looks by the way it runs (smooth, so the two slants of a satin
// zig-zag look alike and the column reads as one smooth band).
function threadLight(angle) {
  return 0.9 + 0.1 * Math.cos(2 * angle);      // the same for a stitch and its zig-zag partner
}

// rgb scaled by `k`, then blended `toWhite` of the way to white (for highlights).
function rgbStr(rgb, k, toWhite = 0) {
  const ch = rgb.map((v) => {
    const x = Math.min(255, v * k + (k > 1 ? 18 * (k - 1) * 4 : 0));
    return Math.round(x + (255 - x) * toWhite);
  });
  return `rgb(${ch[0]},${ch[1]},${ch[2]})`;
}

// Put the big picture on the screen. `fine` shrinks it in halves for the smoothest result;
// while the simulator is playing a single quick shrink is enough.
function show(fine, needle) {
  const cv = $('#preview');
  const bg = sim.both.getContext('2d');
  bg.drawImage(sim.big, 0, 0);
  bg.drawImage(sim.top, 0, 0);
  let src = sim.both;
  if (fine) {
    while (src.width > cv.width * view.z * 2) {
      const half = document.createElement('canvas');
      half.width = Math.round(src.width / 2);
      half.height = Math.round(src.height / 2);
      const hg = half.getContext('2d');
      hg.imageSmoothingQuality = 'high';
      hg.drawImage(src, 0, 0, half.width, half.height);
      src = half;
    }
  }
  const ctx = cv.getContext('2d');
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.fillStyle = state.garment;
  ctx.fillRect(0, 0, cv.width, cv.height);
  ctx.setTransform(view.z, 0, 0, view.z, view.x, view.y);
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
  if (state.plain) drawPlain(ctx); else ctx.drawImage(src, 0, 0, cv.width, cv.height);
  if (state.focus != null && state.result && state.result.blocks[state.focus]) {
    // one color picked in the sewing order: fade the rest and trace that color's stitches
    ctx.globalAlpha = 0.72;
    ctx.fillStyle = state.garment;
    ctx.fillRect(0, 0, cv.width, cv.height);
    ctx.globalAlpha = 1;
    const b = state.result.blocks[state.focus];
    ctx.strokeStyle = b.hex;
    ctx.lineWidth = Math.max(1, 1.4 * (window.devicePixelRatio || 1) / view.z);
    ctx.lineJoin = 'round';
    ctx.beginPath();
    for (const seg of b.segments) {
      for (let q = 0; q < seg.length; q += 2) {
        const x = (seg[q] * sim.s + sim.ox) / sim.k;
        const y = (seg[q + 1] * sim.s + sim.oy) / sim.k;
        if (q === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
    }
    ctx.stroke();
  }
  if (state.actual) drawRulers(ctx);
  drawMarks(ctx);
  if (needle && sim.last) {                              // where the needle is right now
    const x = (sim.last[0] * sim.s + sim.ox) / sim.k;
    const y = (sim.last[1] * sim.s + sim.oy) / sim.k;
    ctx.beginPath();
    ctx.arc(x, y, 5 * (window.devicePixelRatio || 1) / view.z, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(255,255,255,.9)';
    ctx.fill();
    ctx.lineWidth = 2 / view.z;
    ctx.strokeStyle = '#111';
    ctx.stroke();
  }
}

// Realistic view off: every stitch as a thin line, so the path shows plainly, with the
// hops the needle makes between pieces dashed (each one is a trim on most machines).
function drawPlain(ctx) {
  const r = state.result;
  const dpr = window.devicePixelRatio || 1;
  const P = (x, y) => [(x * sim.s + sim.ox) / sim.k, (y * sim.s + sim.oy) / sim.k];
  let left = sim.drawn;
  let prev = null;
  ctx.lineJoin = 'round';
  for (const b of r.blocks) {
    if (left <= 0) break;
    if (b.fabric) layFabric(ctx, b.fabric, P, 0.3);
    ctx.strokeStyle = b.hex;
    ctx.lineWidth = Math.max(0.6, 1 * dpr / view.z);
    for (const seg of b.segments) {
      if (left <= 0) break;
      const n = Math.min(seg.length / 2, left);
      if (prev && n) {
        const [ax, ay] = P(prev[0], prev[1]);
        const [bx, by] = P(seg[0], seg[1]);
        ctx.save();
        ctx.setLineDash([4 * dpr / view.z, 3 * dpr / view.z]);
        ctx.strokeStyle = 'rgba(120,120,120,.8)';
        ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx, by); ctx.stroke();
        ctx.restore();
        ctx.strokeStyle = b.hex;
      }
      ctx.beginPath();
      for (let q = 0; q < n; q += 1) {
        const [x, y] = P(seg[q * 2], seg[q * 2 + 1]);
        if (q === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.stroke();
      left -= n;
      if (n) prev = [seg[(n - 1) * 2], seg[(n - 1) * 2 + 1]];
    }
  }
}

function togglePlain() {
  state.plain = !state.plain;
  remember('plainView', state.plain ? '1' : '');
  $('#realBtn').classList.toggle('on', !state.plain);
  $('#realBtn').setAttribute('aria-pressed', String(!state.plain));
  if (sim.both) show(true, sim.drawn < sim.total);
}

// ───────────────────────── first-use tips ─────────────────────────
// One short tip the first time each thing appears; "Don't show tips" turns them all off.
const TIPS = {
  stitches: 'Click any part of the design to change how it sews, turn its stitches or change its thread.',
  card: 'Greyed-out choices would not sew well here. Hover over one to see why.',
  turn: 'Drag the round handle. It snaps every 15°; hold Shift to turn it freely.',
};
function tipsSeen() {
  try { return JSON.parse(remembered('tipsSeen', '{}')); } catch { return {}; }
}
function showTip(key, near) {
  const seen = tipsSeen();
  if (seen.off || seen[key] || !TIPS[key]) return;
  seen[key] = 1;
  remember('tipsSeen', JSON.stringify(seen));
  const tip = $('#tip');
  $('#tipText').textContent = TIPS[key];
  tip.hidden = false;
  const r = near ? near.getBoundingClientRect() : null;
  const w = tip.offsetWidth, h = tip.offsetHeight;
  const x = r ? Math.min(window.innerWidth - w - 12, Math.max(12, r.left + r.width / 2 - w / 2)) : (window.innerWidth - w) / 2;
  const y = !r ? 90 : r.height > 250 ? Math.max(12, r.top + 16)       // a big thing: inside its top
    : (r.bottom + h + 16 < window.innerHeight ? r.bottom + 10 : Math.max(12, r.top - h - 10));
  tip.style.left = `${x}px`;
  tip.style.top = `${y}px`;
}
function setupTips() {
  $('#tipOk').addEventListener('click', () => { $('#tip').hidden = true; });
  $('#tipOff').addEventListener('click', () => {
    const seen = tipsSeen(); seen.off = 1; remember('tipsSeen', JSON.stringify(seen));
    $('#tip').hidden = true;
  });
}

// ───────────────────────── tidy sewing order ─────────────────────────
// The order is worked out again after every change, the way digitizers teach it: bottom
// layers and big areas first, each outline right after what it surrounds, words letter by
// letter, then the nearest piece next. Same colors are only put together when nothing sewn
// in between overlaps them (that would bury a border).
function tidyOrder() {
  const r = state.result;
  const turns = r.blocks.filter((b) => !b.label).length;
  const colors = new Set(r.blocks.filter((b) => !b.label).map((b) => b.hex)).size;
  const again = turns - colors;
  toast(`The sewing order is tidied after every change: big areas first, each outline right after what it surrounds, then the nearest piece. ${Math.max(0, turns - 1)} color change${turns - 1 === 1 ? '' : 's'}, ${r.stats.trims || 0} trims.`
    + (again > 0 ? ` ${again} color${again === 1 ? ' is' : 's are'} sewn twice so an outline lands on top.` : ''), [], 9000);
}

function draw() {
  const r = state.result;
  const cv = $('#preview');
  setWorkspace();
  if (!r || cv.offsetParent === null) return;
  stopSim();
  setupCanvas();
  drawTo(sim.total);
  show(true, false);
  const scrub = $('#scrub');
  scrub.max = String(sim.total);
  scrub.value = String(sim.total);
  drawStrip();
  renderOrder();
  renderStatus();
  drawTurn();
}

// ───────────────────────── zoom and pan ─────────────────────────
function clampView() {
  const cv = $('#preview');
  view.z = Math.min(ZOOM_MAX, Math.max(ZOOM_MIN, view.z));
  view.x = Math.min(0, Math.max(cv.width * (1 - view.z), view.x));
  view.y = Math.min(0, Math.max(cv.height * (1 - view.z), view.y));
}

// Zoom by `factor` keeping the canvas point (cx, cy) still (the middle if not given).
function zoomBy(factor, cx, cy) {
  if (!state.result || state.actual) return;
  const cv = $('#preview');
  if (cx == null) { cx = cv.width / 2; cy = cv.height / 2; }
  const z = Math.min(ZOOM_MAX, Math.max(ZOOM_MIN, view.z * factor));
  view.x = cx - (cx - view.x) * (z / view.z);
  view.y = cy - (cy - view.y) * (z / view.z);
  view.z = z;
  clampView();
  redrawView();
}

function zoomFit() {
  if (state.actual) $('#actualBtn').click();
  view.z = 1; view.x = 0; view.y = 0;
  redrawView();
}

// A quick redraw now and a sharp one when the zooming stops.
function redrawView() {
  if (!sim.both) return;
  const needle = sim.drawn < sim.total;
  show(false, needle);
  clearTimeout(view.timer);
  view.timer = setTimeout(() => show(true, needle), 140);
  renderStatus();
  drawTurn();
}

// ───────────────────────── Actual size, made exact for this screen ─────────────────────────
// A web page thinks every screen has 96 dots an inch, but real screens differ, so Actual
// size can be off by a third. Holding a bank card (85.6 × 54 mm, the same the world over)
// against the screen once tells us this screen's real measure. It is kept per screen size and
// Windows scale, so a second monitor gets its own.
const CARD_MM = [85.6, 53.98];
const CSS_PX_PER_MM = 96 / 25.4;
const screenKey = () => `${screen.width}x${screen.height}@${(window.devicePixelRatio || 1).toFixed(2)}`;

function screenScales() {
  try { return JSON.parse(remembered('screenScale', '{}')) || {}; } catch { return {}; }
}
const screenMeasured = () => screenKey() in screenScales();
const screenPxPerMm = () => screenScales()[screenKey()] || CSS_PX_PER_MM;

function openRuler() {
  const dlg = $('#rulerDlg');
  let pxPerMm = screenPxPerMm();
  const card = $('#rulerCard');
  const slider = $('#rulerSlider');
  const inches = $('#rulerInches');
  const size = () => {
    card.style.width = `${CARD_MM[0] * pxPerMm}px`;
    card.style.height = `${CARD_MM[1] * pxPerMm}px`;
    slider.value = String((pxPerMm / CSS_PX_PER_MM) * 100);
  };
  slider.oninput = () => { pxPerMm = (CSS_PX_PER_MM * Number(slider.value)) / 100; size(); inches.value = ''; };
  inches.onchange = () => {
    const w = Number(inches.value);
    if (w >= 1 && w <= 8) { pxPerMm *= (CARD_MM[0] / 25.4) / w; size(); }
  };
  $('#rulerReset').onclick = () => { pxPerMm = CSS_PX_PER_MM; inches.value = ''; size(); };
  $('#rulerCancel').onclick = () => dlg.close();
  $('#rulerSave').onclick = () => {
    const all = screenScales();
    all[screenKey()] = pxPerMm;
    remember('screenScale', JSON.stringify(all));
    dlg.close();
    toast('Actual size is now exact on this screen.');
    if (state.actual) draw();
  };
  inches.value = '';
  size();
  dlg.showModal();
}

// At Actual size, inch rulers along the top and left of the design, to check with a real ruler.
function drawRulers(ctx) {
  const r = state.result;
  const dpr = window.devicePixelRatio || 1;
  const [minx, miny] = r.bounds;
  const toX = (mm) => (mm * sim.s + sim.ox) / sim.k;
  const toY = (mm) => (mm * sim.s + sim.oy) / sim.k;
  const band = 16 * dpr;
  ctx.save();
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.fillStyle = 'rgba(255,255,255,.85)';
  ctx.fillRect(0, 0, ctx.canvas.width, band);
  ctx.fillRect(0, 0, band, ctx.canvas.height);
  ctx.strokeStyle = '#2b2433';
  ctx.fillStyle = '#2b2433';
  ctx.lineWidth = Math.max(1, dpr);
  ctx.font = `${10 * dpr}px Segoe UI, sans-serif`;
  const q = 25.4 / 4;                                           // a tick every quarter inch
  ctx.beginPath();
  for (let i = 0; toX(minx + i * q) < ctx.canvas.width; i += 1) {
    const x = Math.round(toX(minx + i * q)) + 0.5;
    const len = i % 4 === 0 ? band : i % 2 === 0 ? band * 0.6 : band * 0.35;
    ctx.moveTo(x, 0); ctx.lineTo(x, len);
    if (i % 4 === 0 && i) ctx.fillText(`${i / 4}"`, x + 3 * dpr, band - 4 * dpr);
  }
  for (let i = 0; toY(miny + i * q) < ctx.canvas.height; i += 1) {
    const y = Math.round(toY(miny + i * q)) + 0.5;
    const len = i % 4 === 0 ? band : i % 2 === 0 ? band * 0.6 : band * 0.35;
    ctx.moveTo(0, y); ctx.lineTo(len, y);
    if (i % 4 === 0 && i) ctx.fillText(`${i / 4}"`, 2 * dpr, y - 3 * dpr);
  }
  ctx.stroke();
  ctx.restore();
}

// ───────────────────────── the sewing order and the status bar ─────────────────────────
function renderOrder() {
  const r = state.result;
  const ol = $('#orderList');
  if (!r || !ol) return;
  ol.innerHTML = '';
  let n = 0;
  r.colors.forEach((c, i) => {
    const li = el('li');
    const b = el('button');
    b.type = 'button';
    b.classList.toggle('on', state.focus === i);
    const chip = el('span', 'chip');
    chip.style.background = c.hex;
    if (!c.label) n += 1;
    // (a stop the user asked for: same thread, the machine stops first)
    const why = c.stop && c.label.includes(': ') ? ` (${c.label.split(': ').slice(1).join(': ')})` : '';
    const name = el('span', 'name', c.stop ? `Stop${why}, then ${threadName(c) || 'the same thread'}`
      : (c.label || threadName(c) || `Color ${n}`));
    const cuts = Math.max(0, (r.blocks[i] ? r.blocks[i].segments.length : 1) - 1);
    const more = el('small', '', `${c.stitches.toLocaleString()} stitches` +
      (cuts ? ` · ${cuts} cut${cuts === 1 ? '' : 's'}` : ''));
    b.append(el('span', 'step', String(i + 1)), chip, name, more);
    b.addEventListener('click', () => {
      state.focus = state.focus === i ? null : i;
      renderOrder();
      show(true, sim.drawn < sim.total);
      renderStatus();
    });
    li.append(b);
    ol.append(li);
  });
}

// The stitches screen fills the window like a program (and shows the status bar).
function setWorkspace() {
  const on = !!state.result && !$('#screen3').hidden && !$('#ready').hidden;
  $('#statusBar').hidden = !on;
  document.body.classList.toggle('workspace', on);
  return on;
}

function renderStatus() {
  const r = state.result;
  if (!setWorkspace()) return;
  const c = state.focus != null ? r.colors[state.focus] : null;
  $('#statusHint').textContent = state.placing ? 'Click where the words should go.'
    : c ? 'Showing one color. Click it again in the sewing order to see them all.'
      : 'Click a part of the design to change it.';
  $('#statusSize').textContent = `${r.stats.width_in} × ${r.stats.height_in} in`;
  $('#statusStitches').textContent = `${totalStitches(r).toLocaleString()} stitches`;
  // (the same count as the side panel: appliqué steps are threads too)
  const colors = r.stats.colors != null ? r.stats.colors
    : new Set(r.colors.filter((x) => !x.label).map((x) => x.hex)).size;
  $('#statusColors').textContent = `${colors} color${colors === 1 ? '' : 's'}`;
  const trims = r.stats.trims || 0;
  $('#statusTrims').textContent = `${trims} trim${trims === 1 ? '' : 's'}`;
  $('#statusTime').textContent = `about ${r.stats.sew_minutes} min to sew`;
  const saved = $('#statusSaved');
  saved.hidden = !state.savedAt;
  if (state.savedAt) {
    saved.textContent = 'Saved';
    saved.title = 'Saved to My projects at ' +
      new Date(state.savedAt).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
  }
  const pct = state.actual ? 'Actual size' : `${Math.round(view.z * 100)}%`;
  $('#statusZoom').textContent = pct;
  $('#zoomPct').textContent = state.actual ? '1:1' : `${Math.round(view.z * 100)}%`;
}

// The bar under the slider: one band per thread color, with a dark tick wherever the
// thread is cut.
function drawStrip() {
  const r = state.result;
  const cv = $('#simStrip');
  const g = cv.getContext('2d');
  g.clearRect(0, 0, cv.width, cv.height);
  let at = 0;
  for (const b of r.blocks) {
    let n = 0;
    for (const seg of b.segments) n += seg.length / 2;
    g.fillStyle = b.hex;
    g.fillRect((at / sim.total) * cv.width, 0, Math.ceil((n / sim.total) * cv.width), cv.height);
    let inside = at;
    b.segments.forEach((seg, i) => {
      if (i > 0) { g.fillStyle = '#111'; g.fillRect((inside / sim.total) * cv.width, 0, 2, cv.height); }
      inside += seg.length / 2;
    });
    at += n;
    g.fillStyle = '#fff';                                // a white gap marks each color change
    g.fillRect((at / sim.total) * cv.width - 1, 0, 2, cv.height);
  }
}

function stopSim() {
  if (sim.raf) cancelAnimationFrame(sim.raf);
  sim.raf = 0;
  sim.playing = false;
  const b = $('#playBtn');
  if (b) b.textContent = '▶ Watch it sew';
}

function playSim() {
  if (!state.result) return;
  if (sim.playing) { stopSim(); show(true, true); return; }
  if (sim.drawn >= sim.total) drawTo(0);
  sim.playing = true;
  $('#playBtn').textContent = '❚❚ Pause';
  const perFrame = Math.max(2, sim.total / (14 * 60));    // the whole design in about 14 s
  const step = () => {
    drawTo(sim.drawn + perFrame);
    $('#scrub').value = String(sim.drawn);
    if (sim.drawn >= sim.total) { stopSim(); show(true, false); return; }
    show(false, true);
    sim.raf = requestAnimationFrame(step);
  };
  sim.raf = requestAnimationFrame(step);
}

// ───────────────────────── clicking the design to change it ─────────────────────────
function pointAt(clientX, clientY) {
  const r = state.result;
  const cv = $('#preview');
  const box = cv.getBoundingClientRect();
  const dpr = cv.width / box.width;
  const px = ((clientX - box.left) * dpr - view.x) / view.z;            // picture pixels
  const py = ((clientY - box.top) * dpr - view.y) / view.z;
  const x = (px * sim.k - sim.ox) / sim.s;                               // millimetres
  const y = (py * sim.k - sim.oy) / sim.s;
  return { x, y, at: [x / r.ref, y / r.ref] };
}

function areaAt(clientX, clientY) {
  const r = state.result;
  const { x, y } = pointAt(clientX, clientY);
  let best = null;
  for (const a of r.areas) {
    const ring = a.ring;
    let inside = false;
    for (let i = 0, j = ring.length - 2; i < ring.length; j = i, i += 2) {
      const xi = ring[i]; const yi = ring[i + 1]; const xj = ring[j]; const yj = ring[j + 1];
      if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
    }
    if (inside && (!best || a.area < best.area)) best = a;
  }
  return best ? { area: best, at: [x / r.ref, y / r.ref] } : null;
}

let picked = null;

function closeAreaMenu() {
  $('#areaMenu').hidden = true;
  picked = null;
}

function addEdit(edit) {
  closeAreaMenu();
  const label = edit.type === 'look' ? LOOK_LABELS[edit.look] : EDIT_LABELS[edit.type];
  change(label || 'Change', () => { state.edits = [...state.edits, edit]; });
}

// "Let ChatGPT plan the stitches", and what ChatGPT said about the design.
function renderAiHelp(r) {
  const info = r.ai_digitize || { used: false, notes: [] };
  const can = !!(state.ai && state.ai.provider) && !state.skipAi;
  $('#aiAssistRow').hidden = !can;
  $('#aiAssistBox').checked = state.aiAssist !== 'off' && (info.used || state.aiAssist === 'on' || state.aiAssist === 'auto');
  const ul = $('#aiNotes');
  ul.innerHTML = '';
  const notes = info.used ? [...info.notes] : [];
  if (info.problem && state.aiAssist !== 'off' && can) {
    notes.push("ChatGPT couldn't help this time, so the app planned the stitches on its own.");
  }
  for (const n of notes) ul.append(el('li', '', n));
  ul.hidden = notes.length === 0;
}

// The "Words" choice, shown when the design has lettering in it.
function renderLettering(r) {
  const info = r.lettering || { rows: 0, retyped: 0 };
  $('#lettersRow').hidden = info.rows === 0;
  $('#lettersMode').value = state.letters;
  const hint = $('#lettersHint');
  hint.hidden = info.rows === 0;
  if (state.letters === 'trace') {
    hint.textContent = 'The words are sewn from the picture\'s own letters.';
  } else if (info.retyped > 0) {
    hint.textContent = 'Words in embroidery lettering sew sharper than letters traced from a picture. ' +
      'Click a word to change it.';
  } else {
    hint.textContent = 'Click a word on the design to retype it in embroidery lettering.';
  }
}

// Add words: what each layout needs, in plain words.
const WORD_HINTS = {
  over: 'The words follow the top of a circle. A smaller circle bends them more.',
  under: 'The words follow the bottom of a circle. A smaller circle bends them more.',
  circle: 'For a round badge: the first words read over the top, the others along the bottom.',
  mono: 'Type the initials in the order they will show. The classic order is first name, LAST name, middle name. Letter height is the big middle letter.',
  monoClose: 'Type the initials in the order they will show. Letter height is the middle letter; the side letters are a little smaller.',
};

function showWordsHint(text, warn) {
  const p = $('#wordsHint');
  p.textContent = text || '';
  p.hidden = !text;
  p.classList.toggle('warnText', !!warn);
}

function wordsShapeChanged() {
  const shape = $('#wordsShape').value;
  $('#wordsAcrossRow').hidden = !(shape === 'over' || shape === 'under' || shape === 'circle');
  $('#wordsBottomRow').hidden = shape !== 'circle';
  $('#wordsText').placeholder = shape.startsWith('mono') ? 'Type the initials' : (shape === 'circle' ? 'Words over the top' : 'Type your words');
  showWordsHint(WORD_HINTS[shape] || '');
}

// The edits that put the chosen words on the design at a click.
function wordEdits(words, at) {
  const base = { type: 'text', text: words.text, at, size: words.size, style: words.style, hex: words.hex };
  if (words.shape === 'mono') return [{ ...base, mono: 'classic' }];
  if (words.shape === 'monoClose') return [{ ...base, mono: 'close' }];
  if (words.shape === 'over' || words.shape === 'under') return [{ ...base, arc: words.shape, across: words.across }];
  if (words.shape === 'circle') {
    const out = [{ ...base, arc: 'over', across: words.across, pivot: 'centre' }];
    if (words.bottom) out.push({ ...base, text: words.bottom, arc: 'under', across: words.across, pivot: 'centre' });
    return out;
  }
  return [base];
}

// While placing arched or round words: the ring the letters will stand in, under the pointer.
function drawPlacing(clientX, clientY) {
  const svgEl = $('#placeLayer');
  const w = state.placing;
  if (!w || !w.across || clientX == null || !state.result) { svgEl.setAttribute('hidden', ''); svgEl.innerHTML = ''; return; }
  const stage = $('#stage');
  svgEl.removeAttribute('hidden');
  svgEl.setAttribute('width', stage.scrollWidth);
  svgEl.setAttribute('height', stage.scrollHeight);
  const ref = state.result.ref;
  const p = pointAt(clientX, clientY);
  const r = w.across * ref / 2;
  const h = w.size * ref;
  let cy = p.y;
  if (w.shape === 'over') cy = p.y + r + h / 2;
  if (w.shape === 'under') cy = p.y - r - h / 2;
  const [sx, sy] = stageXY(p.x, cy);
  const k = Math.abs(stageXY(1, 0)[0] - stageXY(0, 0)[0]) || 1;
  const ring = (rad) => `M ${sx - rad} ${sy} a ${rad} ${rad} 0 1 0 ${2 * rad} 0 a ${rad} ${rad} 0 1 0 ${-2 * rad} 0 Z`;
  svgEl.innerHTML = `<path class="band" fill-rule="evenodd" d="${ring((r + h) * k)} ${ring(r * k)}"/>`
    + `<circle cx="${sx}" cy="${sy}" r="${r * k}"/><circle cx="${sx}" cy="${sy}" r="${(r + h) * k}"/>`
    + `<circle class="mid" cx="${sx}" cy="${sy}" r="3"/>`;
}

function stopPlacing() {
  state.placing = null;
  if (typeof drawPlacing === 'function') drawPlacing(null);
  $('#stage').classList.remove('placing');
  $('#clickHint').textContent = 'Click any part of the design to change how it sews, its stitch direction or its thread. Scroll to zoom, drag to move around.';
}

function renderThreadChips() {
  const box = $('#threadChips');
  box.innerHTML = '';
  const seen = new Set();                 // hats sew a color more than once: list it once
  for (const c of state.result.colors) {
    if (c.label || seen.has(c.hex)) continue;            // (and skip the towel's flattening layer)
    seen.add(c.hex);
    const b = el('button');
    b.type = 'button';
    const chip = el('span', 'chip');
    chip.style.background = c.hex;
    b.append(chip, el('span', '', threadName(c) || c.hex));
    b.setAttribute('aria-label', 'Change this thread color');
    b.addEventListener('click', () => {
      const picker = $('#chipPicker');
      picker.value = c.hex;
      picker.onchange = () => addEdit({ type: 'recolor', from: c.hex, hex: picker.value });
      picker.click();
    });
    box.append(b);
  }
}

// ───────────────────────── holding the fabric down ─────────────────────────
// A flattening layer for pile (towels, minky, fleece), letters left raised in it, and a
// basting line round the design. Automatic follows the fabric chosen on screen 1.
function renderPrep(r) {
  const p = r.prep || {};
  $('#flatSel').value = state.prep.flatten;
  $('#flatSel').options[0].textContent = p.fabric_flattens ? 'Automatic (on for this fabric)' : 'Automatic (off for this fabric)';
  $('#raiseRow').hidden = !p.flatten;
  $('#raiseBox').checked = !!state.prep.raise_letters;
  $('#flatShape').value = state.prep.flatten_shape || 'outline';
  $('#flatShapeRow').hidden = !p.flatten;
  $('#basteSel').value = state.prep.baste;
  $('#basteSel').disabled = !p.can_baste;
  $('#prepHint').textContent = !p.can_baste ? 'No basting on this fabric: the needle holes would stay. Use tape or spray adhesive.'
    : p.flatten ? 'The flattening layer is sewn first, in thread that matches the fabric.'
      : state.prep.baste !== 'off' ? 'The basting line is sewn first. Snip it every few stitches and pull it out when done.' : '';
}

function setupPrep() {
  const set = (label, key, value) => change(label, () => { state.prep = { ...state.prep, [key]: value }; });
  $('#flatSel').addEventListener('change', (e) => set('Flattening layer', 'flatten', e.target.value));
  $('#raiseBox').addEventListener('change', (e) => set('Letters raised', 'raise_letters', e.target.checked));
  $('#flatShape').addEventListener('change', (e) => set('Flattening shape', 'flatten_shape', e.target.value));
  $('#basteSel').addEventListener('change', (e) => set('Basting line', 'baste', e.target.value));
}

function threadName(c) {
  const t = c.threads && c.threads[state.brand];
  if (!t) return '';
  const name = `${t.brand} ${t.label}`.trim();
  return t.owned === false ? `${name} (to buy)` : name;
}

// ───────────────────────── threads I own ─────────────────────────
async function loadOwned() {
  const sel = $('#ownBrand');
  if (!sel.options.length && state.options) {
    for (const b of state.options.thread_brands) sel.append(new Option(b.line.startsWith(b.brand) ? b.line : `${b.brand} ${b.line}`.trim(), b.id));
    sel.value = state.brand || state.options.thread_brands[0].id;
  }
  try {
    const c = await api(`api/threads/${encodeURIComponent(sel.value)}`);
    $('#ownText').value = c.owned.join(', ');
    showOwned(c.threads, c.owned, []);
  } catch (err) { settingsError(err.message); }
}

function showOwned(chart, owned, unknown) {
  const box = $('#ownSwatches');
  box.textContent = '';
  const have = new Set(owned);
  for (const t of chart.filter((x) => have.has(x.number)).slice(0, 120)) {
    const sw = el('span', 'sw');
    sw.style.background = t.hex;
    sw.title = `${t.number} ${t.name}`.trim();
    box.append(sw);
  }
  $('#ownStatus').textContent = (owned.length ? `${owned.length} thread${owned.length === 1 ? '' : 's'} saved.` : 'No threads listed: colors come from the whole chart.')
    + (unknown.length ? ` Not on this chart: ${unknown.slice(0, 8).join(', ')}.` : '');
}

function setupOwned() {
  $('#ownBrand').addEventListener('change', loadOwned);
  $('#ownSave').addEventListener('click', async () => {
    const brand = $('#ownBrand').value;
    try {
      const r = await api(`api/threads/${encodeURIComponent(brand)}/owned`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: $('#ownText').value }),
      });
      $('#ownText').value = r.owned.join(', ');
      const c = await api(`api/threads/${encodeURIComponent(brand)}`);
      showOwned(c.threads, r.owned, r.unknown);
      if (state.result && state.jobId) startJob(true);      // match this design's colors again
    } catch (err) { settingsError(err.message); }
  });
}

function setupScreen3() {
  const box = $('#garmentColors');
  box.append('Garment color:');
  for (const c of GARMENT_COLORS) {
    const b = el('button');
    b.type = 'button';
    b.style.background = c;
    b.setAttribute('aria-label', 'Garment color ' + c);
    b.classList.toggle('on', c === state.garment);
    b.addEventListener('click', () => {
      const before = state.garment;
      state.garment = c;
      renderDownload();
      box.querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b));
      draw();
      // Blank areas inside the design are sewn only when the garment isn't their color, so
      // a new garment color can change the stitches (unless the user made that choice).
      const r = state.result;
      if (r && r.inside && r.inside.present && state.inside === 'auto' && c !== before) {
        startJob(true);
      }
    });
    box.appendChild(b);
  }
  const changeColors = (delta) => {
    // "fewer" counts down from what the design uses now, "more" up from the limit
    const used = state.colorsUsed == null ? state.colors : Math.min(state.colors, state.colorsUsed);
    const n = Math.min(state.maxColors, Math.max(1, (delta < 0 ? used : state.colors) + delta));
    if (n === state.colors) return;
    change(delta < 0 ? 'Fewer thread colors' : 'More thread colors', () => { state.colors = n; });
  };
  const quarter = (v) => Math.round(v * 4) / 4;
  const sizeOf = () => (state.result.project ? state.result.project.size_in : state.result.stats.size_in);
  $('#smaller').addEventListener('click', () => applyFix({ size_in: quarter(sizeOf() - 0.25) }, 'Smaller'));
  $('#bigger').addEventListener('click', () => applyFix({ size_in: quarter(sizeOf() + 0.25) }, 'Bigger'));
  $('#density').addEventListener('change', (e) => applyFix({ density: Number(e.target.value) }, 'Softer or denser'));
  setupPrep();
  $('#insideBox').addEventListener('change', (e) => {
    const on = e.target.checked;
    change('Blank areas inside', () => { state.inside = on ? 'sew' : 'open'; });
  });
  $('#shadingBox').addEventListener('change', (e) => {
    const on = e.target.checked;
    change('Shading', () => { state.shading = on ? 'auto' : 'keep'; });
  });
  $('#fewer').addEventListener('click', () => changeColors(-1));
  $('#more').addEventListener('click', () => changeColors(1));
  $('#back3').addEventListener('click', () => { state.runToken++; go(2); showCleanup(); });
  $('#failBack').addEventListener('click', () => { state.runToken++; go(2); showCleanup(); });
  $('#next3').addEventListener('click', () => go(4));
  window.addEventListener('resize', draw);
  $('#playBtn').addEventListener('click', playSim);
  $('#scrub').addEventListener('input', (e) => {
    stopSim();
    drawTo(Number(e.target.value));
    show(false, Number(e.target.value) < sim.total);
  });
  $('#scrub').addEventListener('change', (e) => show(true, Number(e.target.value) < sim.total));
  $('#actualBtn').addEventListener('click', () => {
    state.actual = !state.actual;
    if (state.actual && !screenMeasured()) {
      toast('To make Actual size exact on this screen, hold a bank card against it once.',
        [['Set it up', openRuler]], 9000);
    }
    $('#actualBtn').textContent = state.actual ? 'Fit to screen' : 'Actual size';
    $('#stage').classList.toggle('actual', state.actual);
    draw();
  });
  $('#undoBtn').addEventListener('click', undo);
  $('#redoBtn').addEventListener('click', redo);
  $('#failUndo').addEventListener('click', undo);
  setupZoom();
  $('#preview').addEventListener('click', (e) => {
    if (view.dragged) { view.dragged = false; return; }
    if (!state.result || sim.playing) return;
    if (state.placing) {                       // putting new words where the click is
      const { at } = pointAt(e.clientX, e.clientY);
      const words = state.placing;
      stopPlacing();
      const made = wordEdits(words, at);
      closeAreaMenu();
      change(EDIT_LABELS.text || 'Add words', () => { state.edits = [...state.edits, ...made]; });
      return;
    }
    if (turn.on) return;
    const hit = areaAt(e.clientX, e.clientY);
    // picking several parts to line up (arrange-tools.js): Shift-click, or once picking has begun
    if (typeof pickPart === 'function' && (e.shiftKey || picking())) {   // eslint-disable-line no-undef
      closeAreaMenu();
      if (hit) pickPart(hit); else clearPicks();                         // eslint-disable-line no-undef
      return;
    }
    if (!hit) { closeAreaMenu(); return; }
    openCard(hit, e.clientX, e.clientY);
  });
  $('#areaCancel').addEventListener('click', closeAreaMenu);
  $('#areaRetype').addEventListener('click', () => {
    if (!picked) return;
    $('#retypeText').value = picked.area.words || '';
    $('#retypeForm').hidden = false;
    $('#areaRetype').hidden = true;
    $('#retypeText').focus();
  });
  const retype = () => picked && addEdit({ type: 'retype', at: picked.at,
    text: $('#retypeText').value.trim(), style: $('#retypeStyle').value });
  $('#retypeGo').addEventListener('click', retype);
  $('#retypeText').addEventListener('keydown', (e) => { if (e.key === 'Enter') retype(); });
  $('#lettersMode').addEventListener('change', (e) => {
    const v = e.target.value;
    change('How the words are sewn', () => { state.letters = v; });
  });
  $('#aiAssistBox').addEventListener('change', (e) => {
    const v = e.target.checked ? 'on' : 'off';
    change('ChatGPT planning', () => { state.aiAssist = v; });
  });
  $('#addWordsBtn').addEventListener('click', () => {
    const panel = $('#wordsPanel');
    panel.hidden = !panel.hidden;
    if (!panel.hidden) {
      const colors = (state.result ? state.result.colors : []).filter((c) => !c.label);
      if (colors.length) $('#wordsColor').value = colors[colors.length - 1].hex;
      $('#wordsText').focus();
    }
  });
  $('#wordsCancel').addEventListener('click', () => { $('#wordsPanel').hidden = true; stopPlacing(); });
  $('#wordsPlace').addEventListener('click', () => {
    const text = $('#wordsText').value.trim();
    if (!text || !state.result) { $('#wordsText').focus(); return; }
    const sizeMm = Number($('#wordsSize').value) * 25.4;
    const shape = $('#wordsShape').value;
    const words = { text, size: sizeMm / state.result.ref, style: $('#wordsStyle').value,
      hex: $('#wordsColor').value, shape };
    let where = 'Now click on the design where the words should go.';
    if (shape === 'mono' || shape === 'monoClose') {
      const letters = text.replace(/[^A-Za-z0-9]/g, '').toUpperCase();
      if (!letters || letters.length > 3) {
        showWordsHint('A monogram is one, two or three letters.', true);
        $('#wordsText').focus();
        return;
      }
      words.text = letters;
      where = 'Now click on the design where the monogram should go.';
    } else if (shape !== 'line') {
      words.across = Number($('#wordsAcross').value) * 25.4 / state.result.ref;
      words.bottom = shape === 'circle' ? $('#wordsBottom').value.trim() : '';
      // letters taller than two thirds of the circle's radius can't stand round it
      if (sizeMm * 1.5 > Number($('#wordsAcross').value) * 25.4 / 2) {
        showWordsHint('Those letters are too tall for that circle. Pick a bigger circle or smaller letters.', true);
        return;
      }
      where = shape === 'circle' ? 'Now click where the middle of the circle should be.'
        : 'Now click where the middle of the words should go.';
    }
    state.placing = words;
    $('#wordsPanel').hidden = true;
    closeAreaMenu();
    $('#stage').classList.add('placing');
    $('#clickHint').textContent = where;
  });
  $('#wordsShape').addEventListener('change', wordsShapeChanged);
  wordsShapeChanged();
  $('#preview').addEventListener('pointermove', (e) => drawPlacing(e.clientX, e.clientY));
  $('#preview').addEventListener('pointerleave', () => drawPlacing(null));
  $('#areaLooks').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-look]');
    if (!b || b.disabled || !picked || b.classList.contains('on')) return;
    addEdit({ type: 'look', at: picked.at, look: b.dataset.look });
  });
  $('#fabricHow').addEventListener('change', (e) => picked
    && addEdit({ type: 'applique', at: picked.at, how: e.target.value }));
  $('#fabricEdge').addEventListener('change', (e) => picked
    && addEdit({ type: 'applique', at: picked.at, edge: e.target.value }));
  $('#fabricWidth').addEventListener('change', (e) => picked
    && addEdit({ type: 'applique', at: picked.at, width: Number(e.target.value) }));
  $('#fabricMirror').addEventListener('change', renderDownload);
  $('#areaTurn').addEventListener('click', () => picked && startTurn(picked));
  $('#areaAuto').addEventListener('click', () => picked && backToAuto(picked.area));
  $('#turnDone').addEventListener('click', finishTurn);
  $('#turnCancel').addEventListener('click', stopTurn);
  $('#turnAuto').addEventListener('click', () => {
    const area = turn.area;
    stopTurn();
    backToAuto(area, ['angle']);
  });
  setupTurnHandle();
  setupTiny();
  setupTips();
  $('#realBtn').addEventListener('click', togglePlain);
  $('#realBtn').classList.toggle('on', !state.plain);
  $('#realBtn').setAttribute('aria-pressed', String(!state.plain));
}

// ───────────────────────── the click card ─────────────────────────
// Click a part: a small card says how it is sewn and offers the other ways (greyed out,
// with a one-line reason, where they would sew badly), the stitch direction, its thread,
// and "Back to automatic" for anything changed on it by hand.
const LOOK_NAMES = { satin: 'Smooth and shiny (satin)', fill: 'Flat and woven (fill)',
  line: 'A line', outline: 'Outline only', applique: 'A fabric piece (appliqué)' };
const LOOK_SHORT = { satin: 'Smooth and shiny', fill: 'Flat and woven', outline: 'Outline only',
  applique: 'Fabric piece' };
const FABRIC_WIDTHS = {
  satin: ['Border width', [[2.5, '2.5 mm (narrow)'], [3, '3 mm'], [3.5, '3.5 mm'], [4, '4 mm (usual)'], [5, '5 mm'], [6, '6 mm (wide)']]],
  zigzag: ['Zigzag width', [[2, '2 mm (letters up to 3 in)'], [3, '3 mm (usual, letters up to 9 in)'], [4, '4 mm (bigger letters)']]],
  blanket: ['Stitch depth', [[2, '2 mm'], [2.5, '2.5 mm'], [3, '3 mm (usual)'], [3.5, '3.5 mm'], [4, '4 mm']]],
};
const EDGE_HINTS = {
  satin: '',
  zigzag: 'The zigzag holds the fabric and finishes the edge in one go, like jersey numbers. Best on twill.',
  blanket: 'Little stitches step into the fabric from a line round its edge. Best on cotton with fusible web on the back.',
};
const FABRIC_HINTS = {
  precut: 'The machine sews an outline and stops. You lay the cut piece on it, and it is tacked down and bordered. The cut file is on the Download step.',
  trim: 'The machine sews an outline and stops. You lay fabric over it; after the tack-down it stops again so you can trim close to the stitching.',
  raw: 'The machine sews an outline and stops. You lay fabric over it and one bold line holds it. Trim close afterwards; the edge frays a little, on purpose.',
};
// (the engine's angle: rows at `a` degrees from across, measured with y pointing down; on
// screen that is turning clockwise, so the card shows it the usual way, anticlockwise)
const shownDeg = (a) => Math.round((180 - a + 180) % 180);
const engineDeg = (d) => (180 - d + 180) % 180;

function ringPoly(area) {
  const r = area.ring;
  const pts = [];
  for (let i = 0; i < r.length; i += 2) pts.push([r[i], r[i + 1]]);
  return pts;
}

function insideRing(pts, x, y) {
  let inside = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i, i += 1) {
    const [xi, yi] = pts[i];
    const [xj, yj] = pts[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

// Hand changes made on this area (by where they were clicked), newest last.
function editsOn(area, types) {
  const pts = ringPoly(area);
  const ref = state.result.ref;
  return state.edits.filter((e) => e.at && e.type !== 'text' && (!types || types.includes(e.type))
    && insideRing(pts, e.at[0] * ref, e.at[1] * ref));
}

function backToAuto(area, types) {
  const mine = new Set(editsOn(area, types));
  closeAreaMenu();
  if (!mine.size) { toast('This part is already as the app made it.'); return; }
  change('Back to automatic', () => { state.edits = state.edits.filter((e) => !mine.has(e)); });
}

function openCard(hit, clientX, clientY) {
  picked = hit;
  const a = hit.area;
  const menu = $('#areaMenu');
  $('#areaTitle').textContent = a.text ? 'These words' : 'This part';
  const wide = a.width ? ` · ${a.width} mm wide` : '';
  $('#areaNow').textContent = `Sewn now: ${LOOK_NAMES[a.look] || a.look}${wide}`;
  $('#areaRetype').hidden = !a.text;
  $('#retypeForm').hidden = true;
  const why = $('#areaWhy');
  why.innerHTML = '';
  const looks = a.looks || {};
  for (const b of $('#areaLooks').querySelectorAll('button')) {
    const k = b.dataset.look;
    const on = k === a.look;
    const reason = looks[k];
    b.classList.toggle('on', on);
    b.disabled = !on && !!reason;
    b.title = reason || '';
    b.setAttribute('aria-pressed', String(on));
    // (why a part can't be fabric is only said for filled parts: for a line it's obvious)
    if (reason && !on && k !== 'outline' && (k !== 'applique' || a.look === 'fill')) {
      why.append(el('li', '', `${LOOK_SHORT[k]}: ${reason}`));
    }
  }
  why.hidden = !why.children.length;
  const fab = a.applique;
  $('#fabricRow').hidden = !fab;
  if (fab) {
    const edge = fab.edge || 'satin';
    $('#fabricHow').value = fab.how;
    $('#fabricEdge').value = edge;
    const [name, opts] = FABRIC_WIDTHS[edge];
    $('#fabricWidthName').textContent = name;
    const sel = $('#fabricWidth');
    sel.innerHTML = '';
    for (const [v, t] of opts) sel.append(new Option(t, String(v)));
    if (!opts.some(([v]) => v === fab.width)) sel.append(new Option(`${fab.width} mm`, String(fab.width)));
    sel.value = String(fab.width);
    $('#fabricEdgeRow').hidden = fab.how === 'raw';
    $('#fabricWidthRow').hidden = fab.how === 'raw';
    $('#fabricHint').textContent = [FABRIC_HINTS[fab.how], fab.how === 'raw' ? '' : EDGE_HINTS[edge]]
      .filter(Boolean).join(' ');
  }
  $('#areaMore').hidden = !!fab && !a.own;
  $('#areaTurnRow').hidden = a.look !== 'fill' || a.angle == null;
  $('#areaTurn').textContent = a.angle == null ? 'Turn the stitches'
    : `Turn the stitches (now ${shownDeg(a.angle)}°${a.auto ? ', automatic' : ''})`;
  // its thread: any thread already in the design (one thread for both), or another color
  const box = $('#areaChips');
  box.innerHTML = '';
  const seen = new Set();
  for (const c of state.result.colors) {
    if (c.label || seen.has(c.hex)) continue;
    seen.add(c.hex);
    const b = el('button', 'chip' + (c.hex === a.hex ? ' on' : ''));
    b.type = 'button';
    b.style.background = c.hex;
    b.title = (threadName(c) || c.hex) + (c.hex === a.hex ? ' (this part now)' : '');
    b.setAttribute('aria-label', b.title);
    b.addEventListener('click', () => { if (c.hex !== a.hex) addEdit({ type: 'color', at: hit.at, hex: c.hex }); });
    box.append(b);
  }
  const other = el('button', 'other', 'Other…');
  other.type = 'button';
  other.addEventListener('click', () => {
    const picker = $('#areaPicker');
    picker.value = a.hex;
    picker.onchange = () => addEdit({ type: 'color', at: hit.at, hex: picker.value });
    picker.click();
  });
  box.append(other);
  $('#areaAuto').hidden = editsOn(a).length === 0;
  menu.hidden = false;
  const stage = $('#stage');
  const sb = stage.getBoundingClientRect();
  const w = menu.offsetWidth;
  const h = menu.offsetHeight;
  let left = clientX - sb.left + 14;
  if (left + w > sb.width - 4) left = clientX - sb.left - w - 14;
  menu.style.left = Math.max(4, left) + stage.scrollLeft + 'px';
  menu.style.top = Math.max(4, Math.min(clientY - sb.top - 30, sb.height - h - 4)) + stage.scrollTop + 'px';
  if ([...$('#areaLooks').querySelectorAll('button')].some((x) => x.disabled)) showTip('card', $('#areaLooks'));
}

// ───────────────────────── marking places on the design ─────────────────────────
// Boxes in millimetres, drawn as red rings over the design: a problem's spot ("Show me"),
// or the tiny pieces about to be removed.
function drawMarks(ctx) {
  const m = state.marks;
  if (!m || !m.boxes.length || (m.until && Date.now() > m.until)) return;
  const dpr = window.devicePixelRatio || 1;
  ctx.save();
  ctx.strokeStyle = '#d0312d';
  ctx.lineWidth = 2.5 * dpr / view.z;
  ctx.setLineDash([6 * dpr / view.z, 4 * dpr / view.z]);
  for (const [x0, y0, x1, y1] of m.boxes) {
    const ax = (x0 * sim.s + sim.ox) / sim.k;
    const ay = (y0 * sim.s + sim.oy) / sim.k;
    const bx = (x1 * sim.s + sim.ox) / sim.k;
    const by = (y1 * sim.s + sim.oy) / sim.k;
    const pad = 6 * dpr / view.z;
    ctx.beginPath();
    ctx.ellipse((ax + bx) / 2, (ay + by) / 2, Math.max(pad * 1.5, (bx - ax) / 2 + pad),
      Math.max(pad * 1.5, (by - ay) / 2 + pad), 0, 0, Math.PI * 2);
    ctx.stroke();
  }
  ctx.restore();
}

function setMarks(boxes, ms) {
  state.marks = boxes && boxes.length ? { boxes, until: ms ? Date.now() + ms : 0 } : null;
  if (sim.both) show(true, sim.drawn < sim.total);
  if (ms) setTimeout(() => { if (state.marks && state.marks.until && Date.now() >= state.marks.until) setMarks(null); }, ms + 50);
}

// Zoom so these places fill about half the view, and ring them for a few seconds.
function zoomTo(boxes) {
  if (!state.result || !sim.both) return;
  if (state.actual) $('#actualBtn').click();
  const cv = $('#preview');
  const xs = boxes.flatMap((b) => [b[0], b[2]]);
  const ys = boxes.flatMap((b) => [b[1], b[3]]);
  const ax = (Math.min(...xs) * sim.s + sim.ox) / sim.k;
  const bx = (Math.max(...xs) * sim.s + sim.ox) / sim.k;
  const ay = (Math.min(...ys) * sim.s + sim.oy) / sim.k;
  const by = (Math.max(...ys) * sim.s + sim.oy) / sim.k;
  const z = Math.max(1, Math.min(6, 0.5 * cv.width / Math.max(1, bx - ax), 0.5 * cv.height / Math.max(1, by - ay)));
  view.z = z;
  view.x = cv.width / 2 - ((ax + bx) / 2) * z;
  view.y = cv.height / 2 - ((ay + by) / 2) * z;
  clampView();
  redrawView();
  setMarks(boxes, 4000);
  $('#stage').scrollIntoView({ block: 'nearest', behavior: 'smooth' });
}

// ───────────────────────── remove tiny pieces ─────────────────────────
// Shows what will go (ringed in red) before anything goes. Lettering is never a tiny piece.
function tinyAreas(mm) {
  return state.result.areas.filter((a) => !a.text && !a.letters
    && (a.kind === 'run' ? a.size < 2 * mm : a.size < mm * mm));
}

function boxOf(area) {
  const xs = area.ring.filter((_, i) => i % 2 === 0);
  const ys = area.ring.filter((_, i) => i % 2 === 1);
  return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
}

function showTiny() {
  const on = $('#tinySizes').querySelector('button.on');
  const mm = Number(on ? on.dataset.mm : 2);
  const found = tinyAreas(mm);
  $('#tinyCount').textContent = found.length
    ? `${found.length} piece${found.length === 1 ? '' : 's'} will go, ringed in red on the design.`
    : 'There are no pieces that small. Nothing to remove.';
  $('#tinyGo').disabled = !found.length;
  setMarks(found.map(boxOf));
}

function setupTiny() {
  $('#tinyBtn').addEventListener('click', () => {
    $('#tinyPanel').hidden = !$('#tinyPanel').hidden;
    if ($('#tinyPanel').hidden) setMarks(null); else showTiny();
  });
  $('#tinySizes').addEventListener('click', (e) => {
    const b = e.target.closest('button');
    if (!b) return;
    $('#tinySizes').querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b));
    showTiny();
  });
  $('#tinyCancel').addEventListener('click', () => { $('#tinyPanel').hidden = true; setMarks(null); });
  $('#tinyGo').addEventListener('click', () => {
    const mm = Number($('#tinySizes').querySelector('button.on').dataset.mm);
    $('#tinyPanel').hidden = true;
    setMarks(null);
    change('Remove tiny pieces', () => { state.edits = [...state.edits, { type: 'tiny', mm }]; });
  });
}

// Softer / denser: a warning near the ends of the slider.
function renderDensityHint(d) {
  const hint = $('#densityHint');
  hint.classList.toggle('warnText', Math.abs(d) === 2);
  hint.textContent = d === -2 ? 'This is the lightest setting: the fabric may show through on dark threads.'
    : d === 2 ? 'This is the densest setting: the design gets stiff and may pucker. Use it only on thick fabric.'
      : 'Softer is lighter and more flexible. Denser covers the fabric more.';
}

// ───────────────────────── turning the stitches ─────────────────────────
// A line across the part shows the way the stitches run, with a round handle to drag. It
// snaps to 15-degree steps (hold Shift for single degrees), and the stitch rows are drawn
// across the part as you turn, so you see the result before anything is stitched.
const turn = { on: false, area: null, at: null, deg: 0, cx: 0, cy: 0, r: 0, drag: false };

// millimetres -> pixels in the stage (the card and the turning line live there)
function stageXY(x, y) {
  const cv = $('#preview');
  const dpr = cv.width / cv.getBoundingClientRect().width;
  return [((x * sim.s + sim.ox) / sim.k * view.z + view.x) / dpr + cv.offsetLeft,
    ((y * sim.s + sim.oy) / sim.k * view.z + view.y) / dpr + cv.offsetTop];
}

function startTurn(hit) {
  closeAreaMenu();
  const a = hit.area;
  turn.on = true;
  turn.area = a;
  turn.at = hit.at;
  turn.deg = shownDeg(a.angle == null ? 18 : a.angle);
  turn.start = turn.deg;
  $('#turnBar').hidden = false;
  $('#turnAuto').hidden = editsOn(a, ['angle']).length === 0;
  $('#turnLayer').removeAttribute('hidden');     // (an SVG has no .hidden to set)
  $('#stage').classList.add('turning');
  drawTurn();
  showTip('turn', $('#turnBar'));
}

function drawTurn() {
  if (!turn.on) return;
  // (worked out again each time, so zooming or moving the design keeps the line on the part)
  const pts = ringPoly(turn.area).map(([x, y]) => stageXY(x, y));
  const xs = pts.map((p) => p[0]);
  const ys = pts.map((p) => p[1]);
  turn.pts = pts;
  turn.cx = (Math.min(...xs) + Math.max(...xs)) / 2;
  turn.cy = (Math.min(...ys) + Math.max(...ys)) / 2;
  turn.r = Math.max(28, Math.min(140, Math.hypot(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)) / 2));
  const svgEl = $('#turnLayer');
  const stage = $('#stage');
  svgEl.setAttribute('width', stage.scrollWidth);
  svgEl.setAttribute('height', stage.scrollHeight);
  const t = (turn.deg * Math.PI) / 180;
  const dx = Math.cos(t);
  const dy = -Math.sin(t);
  const ring = turn.pts.map((p) => p.join(',')).join(' ');
  // stitch rows across the part, in the chosen direction
  const span = turn.r * 3;
  let rows = '';
  for (let k = -span; k <= span; k += 7) {
    const ox = turn.cx - dy * k;
    const oy = turn.cy + dx * k;
    rows += `<line x1="${ox - dx * span}" y1="${oy - dy * span}" x2="${ox + dx * span}" y2="${oy + dy * span}"/>`;
  }
  const hx = turn.cx + dx * turn.r;
  const hy = turn.cy + dy * turn.r;
  svgEl.innerHTML = `<defs><clipPath id="turnClip"><polygon points="${ring}"/></clipPath></defs>`
    + `<polygon class="turnArea" points="${ring}"/>`
    + `<g class="turnRows" clip-path="url(#turnClip)">${rows}</g>`
    + `<line class="turnAxis" x1="${turn.cx - dx * turn.r}" y1="${turn.cy - dy * turn.r}" x2="${hx}" y2="${hy}"/>`
    + `<circle class="turnHandle" cx="${hx}" cy="${hy}" r="11"/>`;
  $('#turnDeg').textContent = `${turn.deg}°`;
  $('#turnWarn').hidden = !(turn.area.area > 400 && turn.deg % 90 === 0);
}

function setupTurnHandle() {
  const layer = $('#turnLayer');
  layer.addEventListener('pointerdown', (e) => {
    if (!e.target.classList.contains('turnHandle')) return;
    turn.drag = true;
    layer.setPointerCapture(e.pointerId);
    e.preventDefault();
  });
  layer.addEventListener('pointermove', (e) => {
    if (!turn.drag) return;
    const box = $('#stage').getBoundingClientRect();
    const x = e.clientX - box.left + $('#stage').scrollLeft - turn.cx;
    const y = e.clientY - box.top + $('#stage').scrollTop - turn.cy;
    let d = ((Math.atan2(-y, x) * 180) / Math.PI + 360) % 180;
    d = e.shiftKey ? Math.round(d) : Math.round(d / 15) * 15;
    turn.deg = d % 180;
    drawTurn();
  });
  layer.addEventListener('pointerup', () => { turn.drag = false; });
}

function stopTurn() {
  turn.on = false;
  turn.drag = false;
  $('#turnBar').hidden = true;
  $('#turnLayer').setAttribute('hidden', '');
  $('#stage').classList.remove('turning');
}

function finishTurn() {
  const { at, deg, start } = turn;
  stopTurn();
  if (deg === start) return;
  change('Turn the stitches', () => {
    state.edits = [...state.edits, { type: 'angle', at, deg: engineDeg(deg) }];
  });
}

// ───────────────────────── screen 4: download ─────────────────────────
function renderDownload() {
  const r = state.result;
  if (!r) return;
  choiceButtons($('#machines'), state.options.machines.map((m) => ({
    id: m.id, name: m.name, detail: m.format.toUpperCase() + ' file',
  })), state.machine, (id) => { state.machine = id; remember('machine', id); renderDownload(); });

  const machine = state.options.machines.find((m) => m.id === state.machine) || state.options.machines[0];
  const fmt = machine.format;
  const file = r.files[fmt];
  const sel = $('#brandSelect');
  if (!sel.options.length) {
    for (const b of state.options.thread_brands) {
      const o = el('option', '', b.line);
      o.value = b.id;
      sel.append(o);
    }
  }
  sel.value = state.brand;
  const q = `brand=${encodeURIComponent(state.brand)}&machine=${encodeURIComponent(state.machine)}` +
    `&color=${encodeURIComponent(state.garment.slice(1))}`;
  $('#worksheetBtn').href = `api/jobs/${state.jobId}/worksheet.pdf?${q}`;
  $('#mockupBtn').href = `api/jobs/${state.jobId}/mockup.png?${q}&download=true`;
  $('#zipBtn').href = `api/jobs/${state.jobId}/all.zip?${q}`;
  $('#instructionsBtn').hidden = !r.project;
  $('#templatesBtn').hidden = !r.project || r.project.pieces.length === 0;
  const hp = r.hoopings;
  $('#hoopBox').hidden = !hp;
  if (hp) {
    const n = hp.items.length;
    $('#hoopTitle').textContent = `Too big for one hoop: sewn in ${n} hoopings`;
    $('#hoopSize').textContent = `Use the ${hp.hoop.name} hoop${hp.turned ? ' (turned sideways)' : ''} for every file, `
      + 'and sew them in order. Each file ends with two small crosses that show where the next one lines up.';
    const box = $('#hoopLinks');
    box.innerHTML = '';
    for (const it of hp.items) {
      const ok = it.files && it.files[fmt] && it.files[fmt].ok;
      const a = el('a', ok ? 'btn primary' : 'btn', `File ${it.n} of ${n}: ${fmt.toUpperCase()}`
        + ` (${it.stitches.toLocaleString()} stitches)`);
      if (ok) {
        a.href = `api/jobs/${state.jobId}/hooping/${it.n}/${fmt}`;
        a.setAttribute('download', '');
      } else {
        a.style.pointerEvents = 'none';
        a.style.opacity = '.45';
        a.title = r.files_pending ? 'Being saved…' : "This file didn't pass its safety check.";
      }
      box.append(a);
    }
    const ol = $('#hoopSteps');
    ol.innerHTML = '';
    for (const t of hp.steps) ol.append(el('li', '', t));
    $('#hoopSheet').href = `api/jobs/${state.jobId}/hoopings.pdf`;
  }
  const fab = r.applique;
  $('#fabricBox').hidden = !fab;
  $('#fabricLinks').hidden = !fab;
  if (fab) {
    const flip = $('#fabricMirror').checked ? '?mirror=true' : '';
    $('#fabricCricut').href = `api/jobs/${state.jobId}/fabric/cricut${flip}`;
    $('#fabricScan').href = `api/jobs/${state.jobId}/fabric/scanncut${flip}`;
    $('#fabricPrint').href = `api/jobs/${state.jobId}/fabric/print${flip}`;
    const [fw, fh] = fab.size_in;
    $('#fabricSize').textContent = `${fab.pieces.length === 1 ? 'The fabric piece is' : `The ${fab.pieces.length} fabric pieces together are`} `
      + `${fw} × ${fh} in. After opening the cut file in your cutting machine's program, check it shows this size.`
      + (Math.max(fw, fh) > 12 ? ' That is bigger than a 12 × 12 in cutting mat: trim it in the hoop instead.' : '');
    const ol = $('#fabricSteps');
    ol.innerHTML = '';
    for (const t of fab.steps) ol.append(el('li', '', t));
  }
  const extra = $('#extraLinks');
  extra.innerHTML = '';
  for (const [key, e] of Object.entries((r.project && r.project.extras) || {})) {
    const fmt = (state.options.machines.find((m) => m.id === state.machine) || state.options.machines[0]).format;
    if (!e.files[fmt] || !e.files[fmt].ok) continue;
    const a = el('a', 'btn', `${e.title}: ${fmt.toUpperCase()} file`);
    a.href = `api/jobs/${state.jobId}/extra/${key}/${fmt}`;
    a.setAttribute('download', '');
    extra.append(a);
  }
  $('#instructionsBtn').href = `api/jobs/${state.jobId}/instructions.pdf`;
  $('#templatesBtn').href = `api/jobs/${state.jobId}/templates.pdf`;
  const btn = $('#downloadBtn');
  if (r.files_pending) {
    // the preview came first; the machine files are being saved right after it
    btn.removeAttribute('href');
    btn.textContent = 'Saving your file…';
    btn.style.pointerEvents = 'none';
    btn.style.opacity = '.45';
    $('#downloadNote').textContent = 'Just a moment.';
    clearTimeout(state.filesTimer);
    const job = state.jobId;
    state.filesTimer = setTimeout(async () => {
      try {
        const j = await api(`api/jobs/${job}`);
        if (job === state.jobId && j.result) state.result = j.result;
      } catch { /* try again on the next tick */ }
      if (job === state.jobId) renderDownload();
    }, 600);
  } else if (file && file.ok) {
    btn.href = `api/jobs/${state.jobId}/download/${fmt}`;
    btn.textContent = `Download ${fmt.toUpperCase()} file`;
    btn.style.pointerEvents = '';
    btn.style.opacity = '';
    $('#downloadNote').textContent = r.hoopings
      ? `This is the whole design in one file, for a machine with a hoop big enough. For your hoop, use the ${r.hoopings.items.length} files below.`
      : `${r.name}.${fmt} · checked: ${file.stitches.toLocaleString()} stitches read back correctly`;
  } else {
    btn.removeAttribute('href');
    btn.textContent = 'File not ready';
    btn.style.pointerEvents = 'none';
    btn.style.opacity = '.45';
    $('#downloadNote').textContent = "This file didn't pass its safety check. Go back and try again.";
  }

  const notes = [
    `Stabilizer for ${r.fabric.name.toLowerCase()}: ${r.fabric.stabilizer.toLowerCase()}.`,
    r.check.hoop ? `Hoop: ${r.check.hoop} or larger.`
      : r.hoopings ? `Hoop: ${r.hoopings.hoop.name}, ${r.hoopings.items.length} times (see the files above).`
        : 'This design does not fit any hoop yet. Go back and choose a smaller size.',
    `Finished size: ${r.stats.width_in} × ${r.stats.height_in} inches.`,
  ];
  for (const n of r.fabric.notes || []) notes.push(n);
  if (r.project) {
    notes.unshift(`${r.project.name}: the machine stops after each step. Follow the instructions sheet.`);
    for (const n of r.project.notes || []) notes.push(n);
  }
  if (fmt === 'dst') notes.push('DST files do not store colors. Follow the thread order below.');
  const ul = $('#sewNotes');
  ul.innerHTML = '';
  for (const n of notes) ul.append(el('li', '', n));

  const ol = $('#threadOrder');
  ol.innerHTML = '';
  let designColor = 0;                 // construction steps and the towel layer aren't numbered
  r.colors.forEach((c, i) => {
    const li = el('li');
    const chip = el('span', 'chip');
    chip.style.background = c.hex;
    const name = el('span');
    if (!c.label) designColor += 1;
    name.append(c.label || `Color ${designColor}`);
    if (!c.label && threadName(c)) name.append(el('em', '', threadName(c)));
    li.append(chip, name, el('small', '', `${c.stitches.toLocaleString()} stitches`));
    ol.appendChild(li);
  });
}

function setupScreen4() {
  $('#back4').addEventListener('click', () => go(3));
  $('#brandSelect').addEventListener('change', (e) => {
    state.brand = e.target.value;
    remember('brand', state.brand);
    renderDownload();
    renderThreadChips();
  });
  $('#again').addEventListener('click', () => {
    state.runToken++;
    state.result = null;
    state.cleanup = null;
    state.file = null;
    $('#thumb').hidden = true;
    $('#drop').classList.remove('has');
    $('#dropText').querySelector('strong').textContent = 'Drop a picture here';
    $('#next1').disabled = true;
    go(1);
  });
}

// ───────────────────────── my projects ─────────────────────────
// Every stitched design is saved automatically, with the choices made, so it can be reopened.
async function saveProject() {
  if (!state.cleanupId || !state.jobId) return;
  const form = new FormData();
  form.append('cleanup_id', state.cleanupId);
  form.append('job_id', state.jobId);
  form.append('settings_json', JSON.stringify({
    version: state.version, colors: state.colors, sizeIn: state.sizeIn, density: state.density,
    inside: state.inside, shading: state.shading, prep: state.prep, edits: state.edits, garment: state.garment, letters: state.letters,
    aiAssist: state.aiAssist, dropTextMm: state.dropTextMm, guides: state.guides || [],
    past: state.past.slice(-30), future: state.future.slice(-30),     // undo works after reopening
  }));
  try {
    const card = await api('api/projects', { method: 'POST', body: form });
    remember('lastProject', JSON.stringify({ id: card.id }));
    state.savedAt = Date.now();
    renderStatus();
  } catch { /* saving is a bonus */ }
}

// ───────────────────────── picking up where you left off ─────────────────────────
// Every stitched design is saved to My projects as you go (with its undo steps). When the
// program starts it offers the last design back, and after a crash it says so, so nothing
// feels lost.
function hideResume() {
  $('#resume').hidden = true;
}

async function offerResume() {
  if (state.file || state.result || $('#screen1').hidden || state.resumeDismissed) return;
  let last = null;
  try { last = JSON.parse(remembered('lastProject', 'null')); } catch { last = null; }
  if (!last || !last.id) return;
  let pr = null;
  try { pr = (await api('api/projects')).projects.find((p) => p.id === last.id); } catch { return; }
  if (!pr || state.file || state.result || $('#screen1').hidden) return;
  $('#resumeImg').src = `api/projects/${pr.id}/thumb.png?t=${Date.now()}`;
  $('#resumeText').textContent = state.closedBadly
    ? `The program closed unexpectedly last time. Your design "${pr.name}" was saved.`
    : `Pick up where you left off: "${pr.name}"`;
  $('#resumeOpen').onclick = () => { hideResume(); openProject(pr.id); };
  $('#resume').hidden = false;
}

async function showProjects() {
  state.runToken++;
  go(5);
  const grid = $('#projectGrid');
  grid.innerHTML = '';
  let list = [];
  try { list = (await api('api/projects')).projects; } catch { /* shown as empty */ }
  $('#noProjects').hidden = list.length > 0;
  for (const pr of list) {
    const card = el('div', 'project');
    const img = el('img');
    img.src = `api/projects/${pr.id}/thumb.png?t=${Date.now()}`;
    img.alt = '';
    const sum = pr.summary || {};
    const when = new Date(pr.saved).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
    card.append(img, el('strong', '', pr.name),
      el('p', '', `${sum.size_in || '?'} in · ${sum.colors || '?'} colors · ${(sum.stitches || 0).toLocaleString()} stitches`),
      el('p', '', when));
    const row = el('div', 'row');
    const open = el('button', '', 'Open');
    open.type = 'button';
    open.addEventListener('click', () => openProject(pr.id));
    const del = el('button', '', 'Delete');
    del.type = 'button';
    del.addEventListener('click', async () => {
      if (!window.confirm(`Delete "${pr.name}"? This can't be undone.`)) return;
      try { await api(`api/projects/${pr.id}`, { method: 'DELETE' }); } catch { /* list refresh shows the truth */ }
      showProjects();
    });
    row.append(open, del);
    card.append(row);
    grid.append(card);
  }
}

async function openProject(id) {
  try {
    const pr = await api(`api/projects/${id}/open`, { method: 'POST' });
    const st = pr.settings || {};
    state.runToken++;
    state.file = null;
    state.cleanupId = pr.cleanup_id;
    state.cleanup = pr.result;
    state.cleanupFor = 'project';
    state.imageStamp = Date.now();
    state.fabric = pr.fabric || state.fabric;
    state.version = st.version || pr.result.default;
    state.colors = st.colors || state.maxColors;
    state.colorsUsed = null;
    state.sizeIn = st.sizeIn || null;
    state.density = st.density || 0;
    state.inside = st.inside || 'auto';
    state.shading = st.shading === 'keep' ? 'keep' : 'auto';
    state.prep = st.prep && typeof st.prep === 'object' ? st.prep : { flatten: 'auto', raise_letters: false, flatten_shape: 'outline', baste: 'off' };
    state.edits = Array.isArray(st.edits) ? st.edits : [];
    state.letters = st.letters || 'auto';
    state.aiAssist = st.aiAssist || 'auto';
    state.dropTextMm = st.dropTextMm || 0;
    state.past = Array.isArray(st.past) ? st.past : [];
    state.future = Array.isArray(st.future) ? st.future : [];
    state.garment = st.garment || state.garment;
    state.guides = Array.isArray(st.guides) ? st.guides : [];
    state.result = null;
    state.stitchedFor = null;
    if (pr.result.spend) state.ai = pr.result.spend;
    startJob(true);
  } catch (err) {
    window.alert(err.message);
  }
}

// ───────────────────────── settings ─────────────────────────
function renderSettings() {
  const s = state.ai;
  const useKey = s.provider_setting === 'api';
  choiceButtons($('#providers'), [
    { id: 'auto', name: 'My ChatGPT plan', detail: 'No extra cost' },
    { id: 'api', name: 'An OpenAI key', detail: 'Pay for each picture' },
  ], useKey ? 'api' : 'auto', (id) => saveSettings({ ai_provider: id }));
  $('#planBox').hidden = useKey;
  $('#keyBox').hidden = !useKey;
  $('#removeKey').hidden = !useKey || !s.has_key;
  $('#saveSettings').hidden = !useKey;

  const plan = $('#planStatus');
  plan.className = 'keyStatus' + (s.chatgpt === 'ready' ? ' ok' : '');
  plan.textContent = {
    ready: 'Signed in to ChatGPT. AI clean-up is on.',
    signed_out: "ChatGPT isn't signed in yet. Press Sign in, finish in the window that opens, then press Check again.",
    missing: "The ChatGPT helper program (Codex) isn't installed on this PC. Get it at chatgpt.com/codex, then press Check again.",
  }[s.chatgpt] || '';
  $('#signInBtn').hidden = s.chatgpt !== 'signed_out';
  $('#recheckBtn').hidden = s.chatgpt === 'ready';

  const status = $('#keyStatus');
  status.className = 'keyStatus' + (s.has_key ? ' ok' : '');
  status.textContent = s.has_key
    ? `A key is saved${s.key_hint ? ` (ends in ${s.key_hint.replace('…', '')})` : ''}. AI clean-up is on.`
    : 'No key saved yet.';
  $('#keyInput').value = '';
  $('#keyInput').placeholder = s.has_key ? 'Paste a new key to replace it' : 'sk-…';
  $('#capInput').value = s.daily_spend_cap_usd;
  $('#spendLine').textContent = `Spent today: $${s.spent_today_usd.toFixed(2)}. ` +
    `A picture costs about ${money(s.estimate_usd)}. When the limit is reached the app keeps working without AI.`;
  $('#settingsError').hidden = true;
}

function settingsError(text) {
  const p = $('#settingsError');
  p.textContent = text;
  p.hidden = false;
}

async function refreshAi() {
  try {
    state.ai = await api('api/settings?refresh=true');
    renderSettings();
    renderAiLine();
  } catch (err) { settingsError(err.message); }
}

function openSettings() {
  renderSettings();
  loadOwned();
  $('#settings').showModal();
  refreshAi();
}

async function saveSettings(body) {
  try {
    state.ai = await api('api/settings', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    });
    renderSettings();
    renderAiLine();
    return true;
  } catch (err) {
    settingsError(err.message);
    return false;
  }
}

function setupSettings() {
  setupOwned();
  $('#settingsBtn').addEventListener('click', openSettings);
  $('#closeSettings').addEventListener('click', () => $('#settings').close());
  $('#removeKey').addEventListener('click', () => saveSettings({ remove_key: true }));
  $('#recheckBtn').addEventListener('click', refreshAi);
  $('#signInBtn').addEventListener('click', async () => {
    try { await api('api/chatgpt/signin', { method: 'POST' }); } catch (err) { settingsError(err.message); }
  });
  $('#saveSettings').addEventListener('click', async () => {
    const body = { daily_spend_cap_usd: $('#capInput').value };
    const key = $('#keyInput').value.trim();
    if (key) body.api_key = key;
    if (await saveSettings(body)) $('#settings').close();
  });
}

// ───────────────────────── start ─────────────────────────
async function init() {
  setupScreen1();
  setupScreen2();
  setupScreen3();
  setupScreen4();
  setupSettings();
  $('#projectsBtn').addEventListener('click', showProjects);
  $('#back5').addEventListener('click', () => go(state.result ? 3 : 1));
  try {
    state.options = await api('api/options');
    state.ai = await api('api/settings');
  } catch {
    showUploadError("We couldn't reach the digitizer. Close this page and start the app again.");
    return;
  }
  state.maxColors = state.options.max_colors;
  state.colors = state.maxColors;
  if (!state.options.machines.some((m) => m.id === state.machine)) state.machine = state.options.machines[0].id;
  if (!state.options.thread_brands.some((b) => b.id === state.brand)) state.brand = state.options.thread_brands[0].id;
  renderChoices();
  renderAiLine();
  renderMenus();
  $('#resumeNo').addEventListener('click', () => { state.resumeDismissed = true; hideResume(); });
  offerResume();
}


// ───────────────────────── zoom and pan with the mouse ─────────────────────────
function setupZoom() {
  const cv = $('#preview');
  const dprOf = () => cv.width / cv.getBoundingClientRect().width;
  // Wheel zooms the design (not the whole window): Ctrl is not needed, as in Hatch.
  cv.addEventListener('wheel', (e) => {
    if (!state.result || state.actual) return;
    e.preventDefault();
    const box = cv.getBoundingClientRect();
    const d = dprOf();
    zoomBy(Math.exp(-e.deltaY * 0.0015), (e.clientX - box.left) * d, (e.clientY - box.top) * d);
  }, { passive: false });
  let drag = null;
  cv.addEventListener('pointerdown', (e) => {
    if (e.button !== 0 && e.button !== 1) return;
    drag = { x: e.clientX, y: e.clientY, vx: view.x, vy: view.y, moved: false };
  });
  window.addEventListener('pointermove', (e) => {
    if (!drag || view.z <= 1) return;
    const dx = e.clientX - drag.x;
    const dy = e.clientY - drag.y;
    if (!drag.moved && Math.hypot(dx, dy) < 5) return;
    drag.moved = true;
    cv.classList.add('panning');
    const d = dprOf();
    view.x = drag.vx + dx * d;
    view.y = drag.vy + dy * d;
    clampView();
    show(false, sim.drawn < sim.total);
  });
  window.addEventListener('pointerup', () => {
    if (drag && drag.moved) {
      view.dragged = true;                 // the click that ends a drag is not a pick
      setTimeout(() => { view.dragged = false; }, 0);
      redrawView();
    }
    drag = null;
    cv.classList.remove('panning');
  });
  $('#zoomInBtn').addEventListener('click', () => zoomBy(1.5));
  $('#zoomOutBtn').addEventListener('click', () => zoomBy(1 / 1.5));
  $('#zoomFitBtn').addEventListener('click', zoomFit);
}

// ───────────────────────── messages that come and go ─────────────────────────
function toast(text, buttons = [], ms = 4500) {
  const t = $('#toast');
  t.innerHTML = '';
  t.append(el('span', '', text));
  for (const [label, fn] of buttons) {
    const b = el('button', 'link', label);
    b.type = 'button';
    b.addEventListener('click', () => { t.hidden = true; fn(); });
    t.append(b);
  }
  t.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { t.hidden = true; }, ms);
}

// ───────────────────────── the desktop program ─────────────────────────
// In the program window, saving a file opens the Windows "Save as" box instead of a
// browser download. In a web browser everything works as before.
const desk = () => (window.pywebview && window.pywebview.api) || null;

async function saveWithBox(href) {
  toast('Getting your file ready…', [], 60000);
  let res;
  try { res = await desk().save_as(href); } catch { res = { saved: false }; }
  if (res && res.saved) {
    toast(`Saved ${res.name}`, [['Open it', () => desk().open_file(res.path)],
      ['Show the folder', () => desk().show_folder(res.path)]], 8000);
  } else if (res && res.error) {
    toast(res.error);
  } else {
    $('#toast').hidden = true;
  }
}

document.addEventListener('click', (e) => {
  const a = e.target.closest && e.target.closest('a[download]');
  if (!a || !desk()) return;
  const href = a.getAttribute('href');
  if (!href || href === '#') return;
  e.preventDefault();
  saveWithBox(href);
}, true);

window.addEventListener('pywebviewready', async () => {
  document.body.classList.add('desktop');
  renderMenus();
  try { state.closedBadly = !!(await desk().closed_badly()); } catch { state.closedBadly = false; }
  if (state.closedBadly && state.options) offerResume();
});

// ───────────────────────── the menu bar ─────────────────────────
const hasDesign = () => !!state.result;
const onStitches = () => hasDesign() && !$('#screen3').hidden && !$('#ready').hidden;
const onScreen3 = () => !$('#screen3').hidden && !!state.cleanupId;
const labelOf = (i) => (typeof i.label === 'function' ? i.label() : i.label);
function startOver(thenOpen) {
  $('#again').click();
  if (thenOpen) setTimeout(() => $('#fileInput').click(), 50);
}
function worksheetHref() {
  const q = `brand=${encodeURIComponent(state.brand)}&machine=${encodeURIComponent(state.machine)}` +
    `&color=${encodeURIComponent(state.garment.slice(1))}`;
  return `api/jobs/${state.jobId}/worksheet.pdf?${q}`;
}
function printWorksheet() {
  if (desk()) saveWithBox(worksheetHref());
  else window.open(worksheetHref(), '_blank');
}
function showShortcuts() {
  const lines = MENUS.flatMap((m) => m.items.filter((i) => i && i.key && (!i.desktop || desk()))
    .map((i) => `${i.key}${i.alt ? ' or ' + i.alt : ''}  ${labelOf(i).replace('…', '').replace(/:.*/, '')}`));
  alert('Keyboard shortcuts\n\n' + lines.join('\n'));
}

const MENUS = [
  { label: 'File', items: [
    { label: 'New design', key: 'Ctrl+N', run: () => startOver(false) },
    { label: 'Open a picture…', key: 'Ctrl+O', run: () => startOver(true) },
    { label: 'My projects…', run: () => showProjects() },
    null,
    { label: 'Save to My projects', key: 'Ctrl+S', when: () => !!state.jobId && hasDesign(),
      run: async () => { await saveProject(); toast('Saved to My projects.'); } },
    { label: 'Save for my machine…', key: 'Ctrl+E', when: hasDesign, run: () => go(4) },
    { label: 'Print the worksheet…', key: 'Ctrl+P', when: () => !!state.jobId && hasDesign(), run: printWorksheet },
    null,
    { label: 'Close the program', desktop: true, run: () => desk().quit() },
  ] },
  { label: 'Edit', items: [
    { label: () => (state.past.length ? `Undo: ${state.past[state.past.length - 1].label}` : 'Undo'),
      key: 'Ctrl+Z', when: () => onScreen3() && state.past.length > 0, run: undo },
    { label: () => (state.future.length ? `Redo: ${state.future[state.future.length - 1].label}` : 'Redo'),
      key: 'Ctrl+Y', alt: 'Ctrl+Shift+Z', when: () => onScreen3() && state.future.length > 0, run: redo },
    null,
    { label: 'Add words…', when: onStitches, run: () => $('#addWordsBtn').click() },
    null,
    { label: 'Settings…', run: () => openSettings() },
  ] },
  { label: 'View', items: [
    { label: 'Zoom in', key: 'Z', when: onStitches, run: () => zoomBy(1.5) },
    { label: 'Zoom out', key: 'Shift+Z', when: onStitches, run: () => zoomBy(1 / 1.5) },
    { label: 'Fit the design', key: '0', when: onStitches, run: zoomFit },
    { label: 'Actual size', key: '1', when: onStitches, check: () => state.actual, run: () => $('#actualBtn').click() },
    { label: 'Make Actual size exact…', run: openRuler },
    null,
    { label: 'Watch it sew', key: 'Space', when: onStitches, run: playSim },
    { label: 'Sewing order list', when: onStitches, check: () => !document.body.classList.contains('noOrder'),
      run: () => { document.body.classList.toggle('noOrder'); draw(); } },
    { label: 'Realistic view', key: 'R', when: onStitches, check: () => !state.plain, run: togglePlain },
    { label: 'Show all colors', key: 'Esc', when: () => onStitches() && state.focus != null,
      run: () => { state.focus = null; draw(); } },
    null,
    { label: 'Full screen', key: 'F11', desktop: true, run: () => desk().toggle_full_screen() },
  ] },
  { label: 'Design', items: [
    { label: 'Bigger', key: ']', when: onStitches, run: () => $('#bigger').click() },
    { label: 'Smaller', key: '[', when: onStitches, run: () => $('#smaller').click() },
    { label: 'More thread colors', when: onStitches, run: () => $('#more').click() },
    { label: 'Fewer thread colors', when: onStitches, run: () => $('#fewer').click() },
    null,
    { label: 'Tidy sewing order', when: onStitches, run: tidyOrder },
    { label: 'Remove tiny pieces…', when: onStitches, run: () => { $('#tinyPanel').hidden = true; $('#tinyBtn').click(); $('#tinyBtn').scrollIntoView({ block: 'center' }); } },
    null,
    { label: 'Make the stitches again', when: onStitches, run: () => startJob(true) },
    { label: 'Back to the clean-up step', when: onStitches, run: () => $('#back3').click() },
  ] },
  { label: 'Help', items: [
    { label: 'Keyboard shortcuts', key: 'F1', run: showShortcuts },
    { label: 'About this program', run: () => toast(`AI Embroidery Digitizer, version ${(state.options && state.options.version) || ''}`) },
  ] },
];

function closeMenus() {
  document.querySelectorAll('.menubar .menu.open').forEach((m) => m.classList.remove('open'));
}

function renderMenus() {
  const bar = $('#menubar');
  bar.innerHTML = '';
  for (const m of MENUS) {
    const wrap = el('div', 'menu');
    const top = el('button', 'top', m.label);
    top.type = 'button';
    const list = el('div', 'drop');
    list.setAttribute('role', 'menu');
    top.addEventListener('click', (e) => {
      e.stopPropagation();
      const was = wrap.classList.contains('open');
      closeMenus();
      if (!was) { fillMenu(m, list); wrap.classList.add('open'); }
    });
    top.addEventListener('mouseenter', () => {
      if (bar.querySelector('.menu.open') && !wrap.classList.contains('open')) {
        closeMenus(); fillMenu(m, list); wrap.classList.add('open');
      }
    });
    wrap.append(top, list);
    bar.append(wrap);
  }
}

function fillMenu(m, list) {
  list.innerHTML = '';
  for (const i of m.items) {
    if (i === null) { list.append(el('hr')); continue; }
    if (i.desktop && !desk()) continue;
    const b = el('button', 'item');
    b.type = 'button';
    b.setAttribute('role', 'menuitem');
    const ok = !i.when || i.when();
    b.disabled = !ok;
    b.append(el('span', 'tick', i.check && i.check() ? '✓' : ''), el('span', 'label', labelOf(i)),
      el('span', 'key', i.key || ''));
    b.addEventListener('click', () => { closeMenus(); i.run(); });
    list.append(b);
  }
}

document.addEventListener('click', closeMenus);

// Keyboard shortcuts, the same ones the menus show.
document.addEventListener('keydown', (e) => {
  const t = e.target;
  const typing = t && (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable);
  if (e.key === 'Escape') {
    if (document.querySelector('.menubar .menu.open')) { closeMenus(); return; }
    if (turn.on) { stopTurn(); return; }
    if (!$('#areaMenu').hidden) { closeAreaMenu(); return; }
    if (onStitches() && state.focus != null && !typing) { state.focus = null; draw(); return; }
  }
  let key = e.key.length === 1 ? e.key.toUpperCase() : e.key;
  if (key === ' ') key = 'Space';
  const combo = (e.ctrlKey || e.metaKey ? 'Ctrl+' : '') + (e.shiftKey && key.length > 1 ? 'Shift+' : '')
    + (e.shiftKey && key === 'Z' ? 'Shift+' : '') + key;
  if (typing && !combo.startsWith('Ctrl+')) return;
  if (typing && /^Ctrl\+(Shift\+)?[ZACVXY]$/.test(combo)) return;   // let text boxes undo and paste
  for (const m of MENUS) {
    for (const i of m.items) {
      if (!i || (i.key !== combo && i.alt !== combo) || (i.desktop && !desk())) continue;
      if (i.when && !i.when()) return;
      e.preventDefault();
      i.run();
      return;
    }
  }
});

init();
