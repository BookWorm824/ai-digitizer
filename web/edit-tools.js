// "Show more" (roadmap Step 3): a part's own numbers, sew it first or last, the color order
// by dragging, start and end points, fixing an edge, the knife and the pen.
// Uses the helpers in app.js (state, change, addEdit, pointAt, stageXY, ringPoly, ...).
/* global state, $, change, addEdit, pointAt, stageXY, ringPoly, picked, closeAreaMenu,
   backToAuto, toast, EDIT_LABELS, MENUS, onStitches, view, turn */
'use strict';

Object.assign(EDIT_LABELS, {
  settings: 'Own settings', ends: 'Start and end points', sew: 'Sewing order',
  colororder: 'Color order', reshape: 'Fix an edge', cut: 'Knife', draw: 'Draw a part',
  pattern: 'Fill rows', directions: 'Direction lines', stop: 'Stop',
  move: 'Move', center: 'Centre', align: 'Line up', stitch: 'Single stitches',
  threadends: 'Thread ends', mirror: 'Mirror', repeat: 'Repeat',
});


const SNAP_PX = 10;         // the pen joins a line end (or closes the shape) this close
const UNDERLAYS = { satin: ['auto', 'none', 'center', 'edge', 'edge_zigzag', 'zigzag'], fill: ['auto', 'none', 'edge', 'fill'] };

// ───────────────────────── saved styles ─────────────────────────
// A style is a named set of some of the numbers (training 12-10: numbers a style leaves out
// keep their current value). Starters come with the app; the user's own are kept on this PC.
const STARTER_STYLES = [
  { name: 'Lighter fill for T-shirts', kind: 'fill', values: { spacing: 0.5 }, starter: true },
  { name: 'Thick fill for towels', kind: 'fill', values: { spacing: 0.4, underlay: 'fill' }, starter: true },
  { name: 'Satin for caps', kind: 'satin', values: { pull: 0.4, underlay: 'zigzag' }, starter: true },
  { name: 'Satin for small letters', kind: 'satin', values: { spacing: 0.45, underlay: 'center' }, starter: true },
];

function myStyles() {
  try { return JSON.parse(localStorage.getItem('styles') || '[]'); } catch (e) { return []; }
}

function stylesFor(kind) {
  return [...STARTER_STYLES, ...myStyles()].filter((st) => st.kind === kind);
}

function fillStyles(kind) {
  const sel = $('#styleSel');
  sel.innerHTML = '<option value="">Use a style…</option>';
  stylesFor(kind).forEach((st, i) => {
    const o = document.createElement('option');
    o.value = String(i);
    o.textContent = st.name;
    sel.appendChild(o);
  });
  $('#styleNameRow').hidden = true;
}

function useStyle() {
  if (!picked) return;
  const st = stylesFor(picked.area.kind)[Number($('#styleSel').value)];
  $('#styleSel').value = '';
  if (!st) return;
  const v = st.values;
  if (v.spacing != null) $('#moreSpacing').value = Number(v.spacing).toFixed(2);
  if (v.pull != null) $('#morePull').value = Number(v.pull).toFixed(2);
  if (v.split != null && picked.area.kind === 'satin') $('#moreSplit').value = v.split;
  if (v.underlay) $('#moreUnderlay').value = v.underlay;
  useMore();
}

function saveStyle() {
  const name = $('#styleName').value.trim();
  if (!name || !picked) { $('#styleName').focus(); return; }
  const kind = picked.area.kind;
  const values = {};
  const num = (id) => ($(id).value === '' ? null : Number($(id).value));
  if (num('#moreSpacing') != null) values.spacing = num('#moreSpacing');
  if (num('#morePull') != null) values.pull = num('#morePull');
  if (kind === 'satin' && num('#moreSplit') != null) values.split = num('#moreSplit');
  if ($('#moreUnderlay').value !== 'auto') values.underlay = $('#moreUnderlay').value;
  const mine = myStyles().filter((st) => !(st.kind === kind && st.name === name));
  mine.push({ name, kind, values });
  localStorage.setItem('styles', JSON.stringify(mine));
  $('#styleName').value = '';
  fillStyles(kind);
  toast(`Saved the style "${name}". It's in "Use a style" for every ${kind === 'satin' ? 'satin' : 'filled'} part.`);
}

// ───────────────────────── Show more on the click card ─────────────────────────
function fillMore(hit) {
  const a = hit.area;
  const own = a.own;
  $('#moreNumbers').hidden = !own;
  if (own) {
    $('#moreSpacing').value = own.spacing != null ? Number(own.spacing).toFixed(2) : '';
    $('#morePull').value = own.pull != null ? Number(own.pull).toFixed(2) : '';
    $('#moreSplitRow').hidden = a.kind !== 'satin';
    $('#moreSplit').value = own.split != null ? own.split : '';
    const sel = $('#moreUnderlay');
    const ok = UNDERLAYS[a.kind] || ['auto'];
    for (const o of sel.options) o.hidden = !ok.includes(o.value);
    sel.value = ok.includes(own.underlay) ? own.underlay : 'auto';
    $('#moreAuto').hidden = !own.custom;
    fillStyles(a.kind);
    moreWarn();
  }
  $('#sewFirst').classList.toggle('on', a.sew === 'first');
  $('#sewLast').classList.toggle('on', a.sew === 'last');
  $('#sewFirst').textContent = a.sew === 'first' ? 'Sewn first ✓' : 'Sew it first';
  $('#sewLast').textContent = a.sew === 'last' ? 'Sewn last ✓' : 'Sew it last';
  const stopped = a.stop != null;
  $('#stopBefore').classList.toggle('on', stopped);
  $('#stopBefore').textContent = stopped ? 'Stops before it ✓' : 'Stop before it';
  $('#patternRow').hidden = !a.patterns;
  $('#toolDirs').hidden = a.kind !== 'fill' || !a.patterns;
  for (const b of $('#patterns').querySelectorAll('button')) {
    const k = b.dataset.pattern;
    const reason = a.patterns && a.patterns[k];
    b.classList.toggle('on', a.pattern === k);
    b.disabled = !!reason && a.pattern !== k;
    b.title = reason || b.title;
  }
  if (a.pattern && a.pattern !== 'rows') $('#areaTurnRow').hidden = true;   // rings have no direction
  $('#toolEnds').disabled = !a.start;
}

function moreWarn() {
  const sp = Number($('#moreSpacing').value);
  const pull = Number($('#morePull').value);
  const w = [];
  if (sp && sp < 0.35) w.push('Very close rows: stiff, and thread can pile up and break.');
  if (sp > 0.55) w.push('Open rows: the fabric may show through.');
  if (pull > 0.6) w.push('Over 0.6 mm usually means the backing is too light.');
  $('#moreWarn').textContent = w.join(' ');
  $('#moreWarn').hidden = !w.length;
}

function useMore() {
  if (!picked) return;
  const a = picked.area;
  const own = a.own || {};
  const e = { type: 'settings', at: picked.at };
  const num = (id) => ($(id).value === '' ? null : Number($(id).value));
  const fields = [['spacing', num('#moreSpacing')], ['pull', num('#morePull')],
    ['underlay', $('#moreUnderlay').value]];
  if (a.kind === 'satin') fields.push(['split', num('#moreSplit')]);
  let changed = false;
  for (const [k, v] of fields) {
    if (v == null) continue;
    const was = own[k];
    const differs = typeof v === 'number' ? Math.abs(v - Number(was)) > 1e-6 : v !== was;
    if (own.custom || differs) e[k] = v;
    if (differs) changed = true;
  }
  if (!changed) { toast('Nothing changed.'); return; }
  if (e.underlay === 'auto') delete e.underlay;
  addEdit(e);
}

function sewWhen(when) {
  if (!picked) return;
  const now = picked.area.sew;
  addEdit({ type: 'sew', at: picked.at, when: now === when ? 'auto' : when });
}

// ───────────────────────── the color order, by dragging ─────────────────────────
const appRenderOrder = renderOrder;          // eslint-disable-line no-undef
// eslint-disable-next-line no-global-assign, no-func-assign
renderOrder = function renderOrderWithDrag() {
  appRenderOrder();
  const r = state.result;
  const ol = $('#orderList');
  if (!r || !ol) return;
  [...ol.children].forEach((li, i) => {
    if (r.colors[i] && r.colors[i].label) return;          // flattening and basting stay put
    li.draggable = true;
    li.dataset.i = String(i);
    li.addEventListener('dragstart', (e) => {
      e.dataTransfer.setData('text/plain', String(i));
      e.dataTransfer.effectAllowed = 'move';
      li.classList.add('dragging');
    });
    li.addEventListener('dragend', () => li.classList.remove('dragging'));
    li.addEventListener('dragover', (e) => { e.preventDefault(); li.classList.add('dropHere'); });
    li.addEventListener('dragleave', () => li.classList.remove('dropHere'));
    li.addEventListener('drop', (e) => {
      e.preventDefault();
      li.classList.remove('dropHere');
      const from = Number(e.dataTransfer.getData('text/plain'));
      if (Number.isNaN(from) || from === i) return;
      const rows = r.colors.map((c, k) => k);
      rows.splice(i, 0, ...rows.splice(from, 1));
      const hex = [];
      for (const k of rows) {
        const c = r.colors[k];
        if (!c.label && !hex.includes(c.hex)) hex.push(c.hex);
      }
      change('Color order', () => {
        state.edits = [...state.edits.filter((x) => x.type !== 'colororder'), { type: 'colororder', hex }];
      });
    });
  });
  $('#orderAuto').hidden = !state.edits.some((x) => x.type === 'colororder');
};

// ───────────────────────── tools drawn over the design ─────────────────────────
const ed = { mode: null, hit: null, pts: [], curve: [], drag: -1, start: null, end: null, knife: null,
  closed: false, replace: null, hover: null, lines: [], last: -1 };
// more tools (arrange-tools.js) plug in here: { label, start, text, draw, down, move, up, key, done }
const TOOLS = {};

// ───────────────────────── curve points ─────────────────────────
// Training 12-11: a point is a corner (click) or a curve point (right-click). The outline
// passes through its curve points; corner, curve, corner is an arc. The same rule is in
// app/pipeline/handwork.py, which makes the real outline.
function arcThrough(a, b, c, step) {
  const d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]));
  const chord = Math.hypot(c[0] - a[0], c[1] - a[1]);
  if (Math.abs(d) < 1e-6 * Math.max(1, chord * chord)) return [a, b, c];
  const sq = (p) => p[0] * p[0] + p[1] * p[1];
  const ux = (sq(a) * (b[1] - c[1]) + sq(b) * (c[1] - a[1]) + sq(c) * (a[1] - b[1])) / d;
  const uy = (sq(a) * (c[0] - b[0]) + sq(b) * (a[0] - c[0]) + sq(c) * (b[0] - a[0])) / d;
  const r = Math.hypot(a[0] - ux, a[1] - uy);
  if (r > 50 * Math.max(chord, 1e-6)) return [a, b, c];
  const ang = (p) => Math.atan2(p[1] - uy, p[0] - ux);
  const ccw = ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) > 0;
  const sweep = (f, t) => { const v = (((t - f) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI); return ccw ? v : v - 2 * Math.PI; };
  const t0 = ang(a);
  const total = sweep(t0, ang(b)) + sweep(ang(b), ang(c));
  const n = Math.max(2, Math.ceil(Math.abs(total) * r / step));
  const out = [a];
  for (let k = 1; k < n; k += 1) out.push([ux + r * Math.cos(t0 + total * k / n), uy + r * Math.sin(t0 + total * k / n)]);
  out.push(c);
  return out;
}

function splineSpan(p0, p1, p2, p3, step) {
  const knot = (t, a, b) => t + Math.max(1e-6, Math.sqrt(Math.hypot(b[0] - a[0], b[1] - a[1])));
  const t0 = 0;
  const t1 = knot(t0, p0, p1);
  const t2 = knot(t1, p1, p2);
  const t3 = knot(t2, p2, p3);
  const n = Math.max(1, Math.ceil(Math.hypot(p2[0] - p1[0], p2[1] - p1[1]) * 1.2 / step));
  const mix = (a, b, wa, wb) => [a[0] * wa + b[0] * wb, a[1] * wa + b[1] * wb];
  const out = [];
  for (let k = 0; k < n; k += 1) {
    const t = t1 + (t2 - t1) * k / n;
    const a1 = mix(p0, p1, (t1 - t) / (t1 - t0), (t - t0) / (t1 - t0));
    const a2 = mix(p1, p2, (t2 - t) / (t2 - t1), (t - t1) / (t2 - t1));
    const a3 = mix(p2, p3, (t3 - t) / (t3 - t2), (t - t2) / (t3 - t2));
    const b1 = mix(a1, a2, (t2 - t) / (t2 - t0), (t - t0) / (t2 - t0));
    const b2 = mix(a2, a3, (t3 - t) / (t3 - t1), (t - t1) / (t3 - t1));
    out.push(mix(b1, b2, (t2 - t) / (t2 - t1), (t - t1) / (t2 - t1)));
  }
  return out;
}

function curveThrough(q, step) {
  if (q.length < 3) return q.slice();
  if (q.length === 3) return arcThrough(q[0], q[1], q[2], step);
  const first = [2 * q[0][0] - q[1][0], 2 * q[0][1] - q[1][1]];
  const last = [2 * q[q.length - 1][0] - q[q.length - 2][0], 2 * q[q.length - 1][1] - q[q.length - 2][1]];
  const ext = [first, ...q, last];
  let out = [];
  for (let i = 1; i < ext.length - 2; i += 1) out = out.concat(splineSpan(ext[i - 1], ext[i], ext[i + 1], ext[i + 2], step));
  out.push(q[q.length - 1]);
  return out;
}

function curvedPath(pts, curve, closed, step = 0.5) {
  const n = pts.length;
  if (n < 3 || !curve || !curve.some(Boolean)) return pts.slice();
  let idx;
  if (closed) {
    const corners = [];
    for (let i = 0; i < n; i += 1) if (!curve[i]) corners.push(i);
    if (!corners.length) {
      let out = [];
      for (let i = 0; i < n; i += 1) out = out.concat(splineSpan(pts[(i - 1 + n) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n], step));
      return out;
    }
    idx = [];
    for (let k = 0; k <= n; k += 1) idx.push((corners[0] + k) % n);
  } else {
    idx = pts.map((_, i) => i);
  }
  let out = [];
  let run = [idx[0]];
  for (let pos = 1; pos < idx.length; pos += 1) {
    const j = idx[pos];
    run.push(j);
    if (!curve[j] || pos === idx.length - 1) {
      const piece = curveThrough(run.map((k) => pts[k]), step);
      out = out.concat(out.length ? piece.slice(1) : piece);
      run = [j];
    }
  }
  if (closed) out.pop();
  return out;
}

// a point's mark: corners are squares, curve points are circles (as in Hatch)
function pointMark(x, y, curve, cls, r, attrs = '') {
  return curve ? `<circle class="dot ${cls}" ${attrs} cx="${x}" cy="${y}" r="${r}"/>`
    : `<rect class="dot ${cls}" ${attrs} x="${x - r}" y="${y - r}" width="${2 * r}" height="${2 * r}"/>`;
}

// hold Ctrl to keep the next line on a 15-degree step from the last point
function lockAngle(e, p) {
  if (!e.ctrlKey || !ed.pts.length) return p;
  const o = ed.pts[ed.pts.length - 1];
  const d = Math.hypot(p[0] - o[0], p[1] - o[1]);
  const a = Math.round(Math.atan2(p[1] - o[1], p[0] - o[0]) / (Math.PI / 12)) * (Math.PI / 12);
  return [o[0] + d * Math.cos(a), o[1] + d * Math.sin(a)];
}

// do two straight lines cross? (direction lines may not)
function segsCross(a, b, c, d) {
  const o = (p, q, r) => Math.sign((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]));
  return o(a, b, c) !== o(a, b, d) && o(c, d, a) !== o(c, d, b);
}
function crossing(i) {
  return ed.lines.some((l, j) => j !== i && segsCross(ed.lines[i][0], ed.lines[i][1], l[0], l[1]));
}

function mmAt(e) {
  const p = pointAt(e.clientX, e.clientY);
  if (e.altKey) return [p.x, p.y];                                       // Alt: place freely
  let q = grid.on ? [Math.round(p.x), Math.round(p.y)] : [p.x, p.y];     // snap to 1 mm
  if (typeof snapGuides === 'function') q = snapGuides(q, [p.x, p.y]);   // and to guides
  return q;
}

// ───────────────────────── grid (View menu, key G) ─────────────────────────
// 10 mm squares with 1 mm lines when zoomed in; points you place snap to the millimetre
// (hold Alt to place freely). Training 12-10: Wilcom's grid is 10 x 10 mm with a 1 mm sub-grid.
const grid = { on: false };

function drawGrid() {
  const svgEl = $('#gridLayer');
  if (!grid.on || !state.result || !onStitches()) { svgEl.setAttribute('hidden', ''); return; }
  svgEl.removeAttribute('hidden');
  const stage = $('#stage');
  svgEl.setAttribute('width', stage.scrollWidth);
  svgEl.setAttribute('height', stage.scrollHeight);
  const cv = $('#preview');
  const box = cv.getBoundingClientRect();
  const a = pointAt(box.left, box.top);
  const b = pointAt(box.right, box.bottom);
  const [x0] = stageXY(0, 0);
  const [x1] = stageXY(1, 0);
  const pxPerMm = Math.abs(x1 - x0);
  const step = pxPerMm >= 6 ? 1 : 10;
  let h = '';
  for (let x = Math.ceil(a.x / step) * step; x <= b.x; x += step) {
    const [sx, sy0] = stageXY(x, a.y);
    const [, sy1] = stageXY(x, b.y);
    h += `<line class="${x % 10 === 0 ? 'major' : 'minor'}" x1="${sx}" y1="${sy0}" x2="${sx}" y2="${sy1}"/>`;
  }
  for (let y = Math.ceil(a.y / step) * step; y <= b.y; y += step) {
    const [sx0, sy] = stageXY(a.x, y);
    const [sx1] = stageXY(b.x, y);
    h += `<line class="${y % 10 === 0 ? 'major' : 'minor'}" x1="${sx0}" y1="${sy}" x2="${sx1}" y2="${sy}"/>`;
  }
  svgEl.innerHTML = h;
}

function toggleGrid() {
  grid.on = !grid.on;
  localStorage.setItem('grid', grid.on ? '1' : '');
  drawGrid();
  toast(grid.on ? 'Grid on: 10 mm squares. Points you place snap to the millimetre (hold Alt to place freely).' : 'Grid off.');
}

// ───────────────────────── whole design: repeat, thread ends ─────────────────────────
function openRepeat() {
  const dlg = $('#repeatDlg');
  $('#repOk').onclick = () => {
    const count = Math.round(Number($('#repCount').value));
    if (!(count >= 2 && count <= 12)) { toast('Choose 2 to 12 copies.'); return; }
    dlg.close();
    addEdit({ type: 'repeat', count, gap: Number($('#repGap').value) || 0, dir: $('#repDir').value });
  };
  dlg.showModal();
}

function openEnds() {
  const dlg = $('#endsDlg');
  const t = (state.result && state.result.threadends) || { tie: 0.8, passes: 1, trim: 2.5 };
  $('#endTie').value = t.tie;
  $('#endPasses').value = t.passes;
  $('#endTrim').value = t.trim;
  $('#endAuto').hidden = !t.custom;
  $('#endOk').onclick = () => {
    const tie = Number($('#endTie').value);
    const passes = Number($('#endPasses').value);
    const trim = Number($('#endTrim').value);
    if (!(tie >= 0.5 && tie <= 1.5)) { toast('Lock stitches can be 0.5 to 1.5 mm.'); return; }
    if (!(passes >= 1 && passes <= 3)) { toast('Use 1, 2 or 3 back and forth.'); return; }
    if (!(trim >= 1 && trim <= 10)) { toast('Cut jumps from 1 to 10 mm.'); return; }
    dlg.close();
    addEdit({ type: 'threadends', tie, passes, trim });
  };
  $('#endAuto').onclick = () => {
    dlg.close();
    change('Automatic thread ends', () => { state.edits = state.edits.filter((x) => x.type !== 'threadends'); });
  };
  dlg.showModal();
}

function stagePx(e) {
  const stage = $('#stage');
  const box = stage.getBoundingClientRect();
  return [e.clientX - box.left + stage.scrollLeft, e.clientY - box.top + stage.scrollTop];
}

function nearestOn(pts, p, closed) {
  // the nearest point to p on a ring or a line of points (all in mm)
  let best = pts[0];
  let bd = Infinity;
  const n = closed ? pts.length : pts.length - 1;
  for (let i = 0; i < n; i += 1) {
    const a = pts[i];
    const b = pts[(i + 1) % pts.length];
    const dx = b[0] - a[0];
    const dy = b[1] - a[1];
    const len = dx * dx + dy * dy || 1e-9;
    const t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / len));
    const q = [a[0] + t * dx, a[1] + t * dy];
    const d = Math.hypot(q[0] - p[0], q[1] - p[1]);
    if (d < bd) { bd = d; best = q; }
  }
  return best;
}

function simplify(pts, tol) {
  // Douglas-Peucker, so the outline has points a hand can move
  if (pts.length < 4) return pts;
  const keep = new Array(pts.length).fill(false);
  keep[0] = keep[pts.length - 1] = true;
  const stack = [[0, pts.length - 1]];
  while (stack.length) {
    const [i, j] = stack.pop();
    const [ax, ay] = pts[i];
    const [bx, by] = pts[j];
    const len = Math.hypot(bx - ax, by - ay) || 1e-9;
    let far = -1;
    let fd = tol;
    for (let k = i + 1; k < j; k += 1) {
      const d = Math.abs((bx - ax) * (ay - pts[k][1]) - (ax - pts[k][0]) * (by - ay)) / len;
      if (d > fd) { fd = d; far = k; }
    }
    if (far > 0) { keep[far] = true; stack.push([i, far], [far, j]); }
  }
  return pts.filter((_, k) => keep[k]);
}

function simplifyRing(pts, tol) {
  // a closed outline: split it at the point farthest from the first, simplify both halves
  if (pts.length < 5) return pts;
  let far = 1;
  let fd = -1;
  pts.forEach((p, i) => {
    const d = Math.hypot(p[0] - pts[0][0], p[1] - pts[0][1]);
    if (d > fd) { fd = d; far = i; }
  });
  const a = simplify(pts.slice(0, far + 1), tol);
  const b = simplify([...pts.slice(far), pts[0]], tol);
  return [...a, ...b.slice(1, -1)];
}

function lineOf(area) {
  const r = area.line || [];
  const pts = [];
  for (let i = 0; i < r.length; i += 2) pts.push([r[i], r[i + 1]]);
  return pts;
}

function startTool(mode, hit) {
  if (turn.on) return;
  closeAreaMenu();
  ed.mode = mode;
  ed.hit = hit || null;
  ed.pts = [];
  ed.curve = [];
  ed.last = -1;
  ed.drag = -1;
  ed.knife = null;
  ed.closed = false;
  ed.replace = null;
  ed.lines = [];
  const a = hit && hit.area;
  if (mode === 'ends') {
    ed.start = a.start;
    ed.end = a.end;
  } else if (mode === 'edge') {
    const open = a.kind === 'run' && a.line;
    let pts = open ? lineOf(a) : ringPoly(a).slice(0, -1);
    const tol = Math.max(0.25, Math.min(1.0, Math.sqrt(a.area || 1) / 40));
    pts = open ? simplify(pts, tol) : simplifyRing(pts, tol);
    ed.pts = pts;
    ed.curve = pts.map(() => false);
    ed.closed = !open;
  } else if (mode === 'dirs') {
    const d = a.dirs || [];
    for (let i = 0; i + 3 < d.length; i += 4) ed.lines.push([[d[i], d[i + 1]], [d[i + 2], d[i + 3]]]);
  } else if (mode === 'pen' && a) {
    ed.replace = hit.at;
    $('#penColor').value = a.hex;
    if (a.kind === 'satin') { $('#penLook').value = 'satin'; $('#penWidth').value = closestWidth(a.width); }
    if (a.kind === 'run') { $('#penLook').value = 'line'; $('#penWidth').value = '0.8'; }
    if (a.kind === 'fill') $('#penLook').value = 'fill';
  }
  if (TOOLS[mode] && TOOLS[mode].start) TOOLS[mode].start(hit);
  $('#penOptions').hidden = mode !== 'pen';
  $('#editBar').hidden = false;
  $('#editLayer').removeAttribute('hidden');
  $('#stage').classList.add('turning');
  editText();
  drawEdit();
}

function closestWidth(w) {
  const opts = [...$('#penWidth').options].map((o) => Number(o.value));
  return String(opts.reduce((b, v) => (Math.abs(v - w) < Math.abs(b - w) ? v : b), opts[0]));
}

function editText() {
  if (TOOLS[ed.mode]) { $('#editText').textContent = TOOLS[ed.mode].text(); return; }
  const t = {
    ends: 'Drag the green dot to where the needle starts, the red dot to where it stops.',
    edge: 'Drag a point to move it. Click the outline to add a point. Right-click a point to make it bend (round) or sharp (square). Double-click a point to remove it.',
    dirs: ed.lines.length < 2
      ? 'Drag lines across the part the way the stitches should go: one where they start, more where they turn. Double-click a line to take it away.'
      : (ed.lines.some((l, i) => crossing(i)) ? 'Red lines cross each other. Move or remove one, then press Done.'
        : 'The stitches will turn smoothly from line to line. Add more lines, or press Done.'),
    knife: ed.knife && ed.knife.done ? 'Now click the side to keep. It keeps its stitch look and settings.'
      : 'Drag a straight line across the part.',
    pen: ed.closed ? 'Shape closed. Press Done.'
      : 'Click for a sharp corner, right-click for a point on a curve (the line bends through it). Use few points. Click the first point to close a shape, or press Done for a line. Backspace takes a point back.',
  };
  $('#editText').textContent = t[ed.mode] || '';
}

function stopTool() {
  ed.mode = null;
  $('#editBar').hidden = true;
  $('#editLayer').setAttribute('hidden', '');
  $('#editLayer').innerHTML = '';
  $('#stage').classList.remove('turning');
}

function drawEdit() {
  if (!ed.mode) return;
  const svgEl = $('#editLayer');
  const stage = $('#stage');
  svgEl.setAttribute('width', stage.scrollWidth);
  svgEl.setAttribute('height', stage.scrollHeight);
  const P = ([x, y]) => stageXY(x, y);
  if (TOOLS[ed.mode]) { svgEl.innerHTML = TOOLS[ed.mode].draw(P); return; }
  let h = '';
  const a = ed.hit && ed.hit.area;
  if (a && ed.mode !== 'edge') {
    const ring = ringPoly(a).map((p) => P(p).join(',')).join(' ');
    h += `<polygon class="turnArea" points="${ring}"/>`;
  }
  if (ed.mode === 'ends') {
    if (ed.start) { const [x, y] = P(ed.start); h += `<circle class="dot start" data-k="start" cx="${x}" cy="${y}" r="9"/>`; }
    if (ed.end) { const [x, y] = P(ed.end); h += `<circle class="dot end" data-k="end" cx="${x}" cy="${y}" r="9"/>`; }
  } else if (ed.mode === 'edge') {
    const pts = ed.pts.map(P);
    const str = curvedPath(ed.pts, ed.curve, ed.closed).map((p) => P(p).join(',')).join(' ');
    h += ed.closed ? `<polygon class="edgeShape" points="${str}"/><polygon class="edgeHit" points="${str}"/>`
      : `<polyline class="edgeShape" points="${str}"/><polyline class="edgeHit" points="${str}"/>`;
    pts.forEach(([x, y], i) => { h += pointMark(x, y, ed.curve[i], 'pt', 6, `data-i="${i}"`); });
  } else if (ed.mode === 'dirs') {
    const all = ed.knife && !ed.knife.done ? [...ed.lines, [ed.knife.a, ed.knife.b]] : ed.lines;
    all.forEach((l, i) => {
      const [x0, y0] = P(l[0]);
      const [x1, y1] = P(l[1]);
      const bad = i < ed.lines.length && crossing(i);
      h += `<line class="dirLine${bad ? ' bad' : ''}" data-l="${i}" x1="${x0}" y1="${y0}" x2="${x1}" y2="${y1}"/>`;
      h += `<circle class="dirEnd" cx="${x1}" cy="${y1}" r="4"/>`;
    });
  } else if (ed.mode === 'knife' && ed.knife) {
    const [x0, y0] = P(ed.knife.a);
    const [x1, y1] = P(ed.knife.b);
    h += `<line class="knife" x1="${x0}" y1="${y0}" x2="${x1}" y2="${y1}"/>`;
  } else if (ed.mode === 'pen') {
    const raw = ed.pts.slice();
    const bend = ed.curve.slice();
    if (ed.hover && !ed.closed && raw.length) { raw.push(ed.hover); bend.push(false); }
    const str = curvedPath(raw, bend, ed.closed).map((p) => P(p).join(',')).join(' ');
    h += ed.closed ? `<polygon class="penShape" points="${str}"/>` : `<polyline class="penLine" points="${str}"/>`;
    ed.pts.forEach((p, i) => {
      const [x, y] = P(p);
      h += pointMark(x, y, ed.curve[i], i === 0 ? 'first' : 'pt', i === 0 ? 7 : 4.5);
    });
    for (const q of lineEnds()) {
      const [x, y] = P(q);
      h += `<circle class="snapEnd" cx="${x}" cy="${y}" r="5"/>`;
    }
  }
  svgEl.innerHTML = h;
}

function lineEnds() {
  // ends of the running lines already in the design: the pen joins them
  const out = [];
  for (const a of (state.result && state.result.areas) || []) {
    if (a.kind !== 'run' || !a.line || a.line.length < 4) continue;
    const l = a.line;
    const s = [l[0], l[1]];
    const e = [l[l.length - 2], l[l.length - 1]];
    if (Math.hypot(s[0] - e[0], s[1] - e[1]) > 0.5) out.push(s, e);
  }
  return out;
}

function pxDist(p, q) {
  const [ax, ay] = stageXY(p[0], p[1]);
  const [bx, by] = stageXY(q[0], q[1]);
  return Math.hypot(ax - bx, ay - by);
}

function snapPen(p) {
  for (const q of lineEnds()) if (pxDist(p, q) < SNAP_PX) return q;
  return p;
}

function setupEditLayer() {
  const layer = $('#editLayer');
  const cv = $('#preview');
  layer.addEventListener('wheel', (e) => {          // zooming still works with a tool on
    e.preventDefault();
    cv.dispatchEvent(new WheelEvent('wheel', e));
  }, { passive: false });
  layer.addEventListener('contextmenu', (e) => e.preventDefault());   // right-click places a curve point
  layer.addEventListener('pointerdown', (e) => {
    const right = e.button === 2;
    const tool = TOOLS[ed.mode];
    if (!ed.mode || (e.button !== 0 && !(right && (tool || ed.mode === 'pen' || ed.mode === 'edge')))) return;
    const p = mmAt(e);
    const t = e.target;
    if (tool) {
      if (tool.down && tool.down(e, p, t, right)) layer.setPointerCapture(e.pointerId);
      editText();
      drawEdit();
      e.preventDefault();
      return;
    }
    if (ed.mode === 'ends' && t.dataset.k) {
      ed.drag = t.dataset.k;
    } else if (ed.mode === 'edge') {
      if (t.dataset.i != null) {
        ed.last = Number(t.dataset.i);
        if (right) {                               // sharp <-> bending
          ed.curve[ed.last] = !ed.curve[ed.last];
          drawEdit();
          e.preventDefault();
          return;
        }
        ed.drag = ed.last;
      } else if (t.classList.contains('edgeHit')) {
        // add a point on the nearest side
        let bi = 0;
        let bd = Infinity;
        const n = ed.closed ? ed.pts.length : ed.pts.length - 1;
        for (let i = 0; i < n; i += 1) {
          const q = nearestOn([ed.pts[i], ed.pts[(i + 1) % ed.pts.length]], p, false);
          const d = Math.hypot(q[0] - p[0], q[1] - p[1]);
          if (d < bd) { bd = d; bi = i; }
        }
        ed.pts.splice(bi + 1, 0, p);
        ed.curve.splice(bi + 1, 0, right);
        ed.drag = bi + 1;
        ed.last = bi + 1;
      } else return;
    } else if (ed.mode === 'dirs') {
      if (t.dataset.l != null) return;
      ed.knife = { a: p, b: p, done: false };
      ed.drag = 'knife';
    } else if (ed.mode === 'knife') {
      if (ed.knife && ed.knife.done) {
        finishKnife(p);
        return;
      }
      ed.knife = { a: p, b: p, done: false };
      ed.drag = 'knife';
    } else if (ed.mode === 'pen') {
      if (ed.closed) return;
      const q = snapPen(lockAngle(e, p));
      if (ed.pts.length >= 3 && pxDist(q, ed.pts[0]) < SNAP_PX) {
        ed.closed = true;
      } else {
        ed.pts.push(q);
        ed.curve.push(right || e.shiftKey);
      }
      editText();
      drawEdit();
      return;
    } else return;
    layer.setPointerCapture(e.pointerId);
    e.preventDefault();
  });
  layer.addEventListener('pointermove', (e) => {
    if (!ed.mode) return;
    const p = mmAt(e);
    if (TOOLS[ed.mode]) { if (TOOLS[ed.mode].move) TOOLS[ed.mode].move(e, p, e.target); drawEdit(); return; }
    if (ed.mode === 'pen') { ed.hover = snapPen(lockAngle(e, p)); drawEdit(); return; }
    if (ed.drag === -1 || ed.drag == null) return;
    const a = ed.hit && ed.hit.area;
    if (ed.mode === 'ends') {
      const pts = a.kind === 'run' && a.line ? lineOf(a) : ringPoly(a);
      ed[ed.drag] = nearestOn(pts, p, !(a.kind === 'run' && a.line));
    } else if (ed.mode === 'edge') {
      ed.pts[ed.drag] = p;
    } else if (ed.mode === 'knife' || ed.mode === 'dirs') {
      ed.knife.b = p;
    }
    drawEdit();
  });
  layer.addEventListener('pointerup', (e) => {
    if (TOOLS[ed.mode]) { if (TOOLS[ed.mode].up) TOOLS[ed.mode].up(e); editText(); drawEdit(); return; }
    if (ed.mode === 'dirs' && ed.knife && !ed.knife.done) {
      if (pxDist(ed.knife.a, ed.knife.b) >= 12) ed.lines.push([ed.knife.a, ed.knife.b]);
      ed.knife = null;
      editText();
      drawEdit();
    }
    if (ed.mode === 'knife' && ed.knife && !ed.knife.done) {
      if (pxDist(ed.knife.a, ed.knife.b) < 8) { ed.knife = null; } else { ed.knife.done = true; }
      editText();
      drawEdit();
    }
    ed.drag = -1;
  });
  layer.addEventListener('dblclick', (e) => {
    if (ed.mode === 'dirs' && e.target.dataset.l != null) {
      ed.lines.splice(Number(e.target.dataset.l), 1);
      editText();
      drawEdit();
      return;
    }
    if (ed.mode !== 'edge' || e.target.dataset.i == null) return;
    const min = ed.closed ? 3 : 2;
    if (ed.pts.length <= min) { toast('A shape needs at least three points.'); return; }
    ed.pts.splice(Number(e.target.dataset.i), 1);
    ed.curve.splice(Number(e.target.dataset.i), 1);
    ed.last = -1;
    drawEdit();
  });
  $('#editCancel').addEventListener('click', stopTool);
  $('#editDone').addEventListener('click', finishTool);
}

const uv = (p) => [p[0] / state.result.ref, p[1] / state.result.ref];
const flat = (pts) => pts.flatMap(uv);

function finishKnife(keep) {
  const { hit, knife } = ed;
  stopTool();
  change('Knife', () => {
    state.edits = [...state.edits, { type: 'cut', at: hit.at, line: [...uv(knife.a), ...uv(knife.b)], keep: uv(keep) }];
  });
}

function finishTool() {
  const { mode, hit } = ed;
  if (TOOLS[mode]) {
    const edits = TOOLS[mode].done();
    if (edits === false) return;                    // not ready yet (it said why)
    const label = TOOLS[mode].label;
    stopTool();
    if (edits && edits.length) change(label, () => { state.edits = [...state.edits, ...edits]; });
    return;
  }
  if (mode === 'knife') { toast(ed.knife ? 'Click the side of the part to keep.' : 'Drag a line across the part first.'); return; }
  let edit = null;
  if (mode === 'ends') {
    edit = { type: 'ends', at: hit.at, start: ed.start && uv(ed.start), end: ed.end && uv(ed.end) };
  } else if (mode === 'edge') {
    edit = ed.closed ? { type: 'reshape', at: hit.at, ring: flat(ed.pts) }
      : { type: 'reshape', at: hit.at, line: flat(ed.pts) };
    if (ed.curve.some(Boolean)) edit.curves = ed.curve.map(Number);
  } else if (mode === 'dirs') {
    if (ed.lines.some((l, i) => crossing(i))) { toast('Two lines cross. Move or remove one first.'); return; }
    if (ed.lines.length === 1) {
      const [[x0, y0], [x1, y1]] = ed.lines[0];
      edit = { type: 'angle', at: hit.at, deg: ((Math.atan2(y1 - y0, x1 - x0) * 180 / Math.PI) + 180) % 180 };
    } else {
      edit = { type: 'directions', at: hit.at, lines: ed.lines.flatMap(([a, b]) => [...uv(a), ...uv(b)]) };
    }
  } else if (mode === 'pen') {
    if (ed.pts.length < 2) { toast('Click at least two points first.'); return; }
    edit = { type: 'draw', points: flat(ed.pts), closed: ed.closed, width: Number($('#penWidth').value),
      look: $('#penLook').value, hex: $('#penColor').value };
    if (ed.curve.some(Boolean)) edit.curves = ed.curve.map(Number);
    if (ed.replace) edit.replace = ed.replace;
  }
  stopTool();
  if (edit) change(EDIT_LABELS[edit.type], () => { state.edits = [...state.edits, edit]; });
}

// redraw the tool when the design is zoomed or moved
const appDrawTurn = drawTurn;              // eslint-disable-line no-undef
// eslint-disable-next-line no-global-assign, no-func-assign
drawTurn = function drawTurnAndTools() { appDrawTurn(); drawGrid(); drawEdit(); };

const appOpenCard = openCard;              // eslint-disable-line no-undef
// eslint-disable-next-line no-global-assign, no-func-assign
openCard = function openCardWithMore(hit, x, y) { appOpenCard(hit, x, y); fillMore(hit); keepCardIn(); };

function keepCardIn() {
  // Show more makes the card taller: keep it inside the picture (it scrolls if it must)
  const menu = $('#areaMenu');
  const stage = $('#stage');
  if (menu.hidden) return;
  const top = parseFloat(menu.style.top) || 0;
  const room = stage.clientHeight + stage.scrollTop - menu.offsetHeight - 4;
  menu.style.top = Math.max(stage.scrollTop + 4, Math.min(top, room)) + 'px';
}

function setupShowMore() {
  for (const id of ['#moreSpacing', '#morePull']) $(id).addEventListener('input', moreWarn);
  $('#moreUse').addEventListener('click', useMore);
  $('#styleSel').addEventListener('change', useStyle);
  $('#styleSave').addEventListener('click', () => { $('#styleNameRow').hidden = false; $('#styleName').focus(); keepCardIn(); });
  $('#styleOk').addEventListener('click', saveStyle);
  $('#styleName').addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); saveStyle(); } });
  $('#areaMore').addEventListener('toggle', keepCardIn);
  $('#moreAuto').addEventListener('click', () => picked && backToAuto(picked.area, ['settings']));
  $('#patterns').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-pattern]');
    if (!b || b.disabled || !picked || b.classList.contains('on')) return;
    addEdit({ type: 'pattern', at: picked.at, pattern: b.dataset.pattern });
  });
  $('#sewFirst').addEventListener('click', () => sewWhen('first'));
  $('#sewLast').addEventListener('click', () => sewWhen('last'));
  $('#stopBefore').addEventListener('click', () => {
    if (!picked) return;
    addEdit({ type: 'stop', at: picked.at, on: picked.area.stop == null });
  });
  $('#toolEnds').addEventListener('click', () => picked && startTool('ends', picked));
  $('#toolEdge').addEventListener('click', () => picked && startTool('edge', picked));
  $('#toolKnife').addEventListener('click', () => picked && startTool('knife', picked));
  $('#toolDirs').addEventListener('click', () => picked && startTool('dirs', picked));
  $('#toolRedraw').addEventListener('click', () => picked && startTool('pen', picked));
  $('#drawBtn').addEventListener('click', () => state.result && startTool('pen', null));
  $('#orderAuto').addEventListener('click', () => change('Automatic order', () => {
    state.edits = state.edits.filter((x) => x.type !== 'colororder');
  }));
  setupEditLayer();
  document.addEventListener('keydown', (e) => {
    if (!ed.mode) return;
    if (/^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)) return;
    if (TOOLS[ed.mode] && TOOLS[ed.mode].key && TOOLS[ed.mode].key(e)) {
      editText();
      drawEdit();
      e.preventDefault();
      e.stopImmediatePropagation();
      return;
    }
    if (e.key === 'Escape' && ed.mode === 'pen' && ed.pts.length) {
      // Esc takes back the points; Esc again leaves the pen (as in Hatch)
      ed.pts = [];
      ed.curve = [];
      ed.closed = false;
      editText();
      drawEdit();
    } else if (e.key === ' ' && ed.mode === 'edge' && ed.last >= 0 && ed.last < ed.pts.length) {
      ed.curve[ed.last] = !ed.curve[ed.last];       // Space: sharp <-> bending
      drawEdit();
    } else if (e.key === 'Escape') { stopTool(); } else if (e.key === 'Enter') { finishTool(); } else if (e.key === 'Backspace' && ed.mode === 'dirs') {
      ed.lines.pop();
      editText();
      drawEdit();
    } else if (e.key === 'Backspace' && ed.mode === 'pen') {
      if (ed.closed) ed.closed = false; else { ed.pts.pop(); ed.curve.pop(); }
      editText();
      drawEdit();
    } else return;
    e.preventDefault();
    e.stopImmediatePropagation();
  }, true);
  grid.on = localStorage.getItem('grid') === '1';
  const view = MENUS.find((m) => m.label === 'View');
  view.items.splice(view.items.indexOf(null), 0,
    { label: 'Grid', key: 'G', when: onStitches, check: () => grid.on, run: toggleGrid });
  const design = MENUS.find((m) => m.label === 'Design');
  const last = design.items.lastIndexOf(null);
  design.items.splice(last, 0,
    { label: 'Mirror left to right', when: onStitches, run: () => addEdit({ type: 'mirror', axis: 'x' }) },
    { label: 'Mirror top to bottom', when: onStitches, run: () => addEdit({ type: 'mirror', axis: 'y' }) },
    { label: 'Repeat the design…', when: onStitches, run: openRepeat },
    { label: 'Thread ends and trims…', when: onStitches, run: openEnds },
    null);
  design.items.splice(design.items.indexOf(null), 0,
    { label: 'Draw a new part', key: 'D', when: onStitches, run: () => $('#drawBtn').click() },
    { label: 'Automatic color order', when: () => onStitches() && state.edits.some((x) => x.type === 'colororder'),
      run: () => $('#orderAuto').click() });
}

setupShowMore();
