// Arranging and fine work (the rest of roadmap Step 4): move a part, centre it, line parts
// up, guides, and changing single stitches. Training 12-11 "Step 4 drawing and arranging".
// Uses app.js (state, $, el, change, addEdit, pointAt, stageXY, ringPoly, toast, MENUS...)
// and edit-tools.js (ed, TOOLS, startTool, drawEdit, uv, grid).
/* global state, $, el, change, addEdit, pointAt, stageXY, ringPoly, toast, MENUS, onStitches,
   picked, closeAreaMenu, drawTurn, ed, TOOLS, startTool, uv, EDIT_LABELS */

const GUIDE_SNAP_PX = 8;      // a point or a moved part snaps to a guide this close
const NEEDLE_PX = 12;         // a needle point is picked up this close to the pointer
const STITCH_MIN = 0.3;       // mm: shorter is refused (handwork.py holds the same numbers)
const STITCH_MAX = 12.1;      // mm: longer is refused, the machine would jump
const STITCH_SHORT = 0.5;     // mm: shorter than this is shown as a warning
const STITCH_LONG = 7.0;      // mm: longer than this is shown as a warning

function pxPerMm() {
  return Math.abs(stageXY(1, 0)[0] - stageXY(0, 0)[0]) || 1;
}

function matesOf(area) {
  // a line of words moves as one
  return area.mate ? state.result.areas.filter((q) => q.mate === area.mate) : [area];
}

function boxOfAreas(list) {
  let x0 = Infinity; let y0 = Infinity; let x1 = -Infinity; let y1 = -Infinity;
  for (const a of list) {
    for (let i = 0; i < a.ring.length; i += 2) {
      x0 = Math.min(x0, a.ring[i]); x1 = Math.max(x1, a.ring[i]);
      y0 = Math.min(y0, a.ring[i + 1]); y1 = Math.max(y1, a.ring[i + 1]);
    }
  }
  return [x0, y0, x1, y1];
}

// ───────────────────────── guides ─────────────────────────
// Straight helper lines you add from the View menu and drag into place. Points you place
// and parts you move snap to them. Drag a guide off the picture to remove it; double-click
// it to type an exact distance. They are saved with the design and never sewn.
function guides() {
  if (!Array.isArray(state.guides)) state.guides = [];
  return state.guides;
}

// eslint-disable-next-line no-unused-vars
function snapGuides(q, raw) {
  const tol = GUIDE_SNAP_PX / pxPerMm();
  const out = q.slice();
  for (const g of guides()) {
    const k = g.axis === 'x' ? 0 : 1;
    if (Math.abs(raw[k] - g.mm) <= tol) out[k] = g.mm;
  }
  return out;
}

function drawGuides() {
  const svgEl = $('#guideLayer');
  if (!state.result || !onStitches() || !guides().length) { svgEl.setAttribute('hidden', ''); svgEl.innerHTML = ''; return; }
  svgEl.removeAttribute('hidden');
  const stage = $('#stage');
  svgEl.setAttribute('width', stage.scrollWidth);
  svgEl.setAttribute('height', stage.scrollHeight);
  const box = $('#preview').getBoundingClientRect();
  const a = pointAt(box.left, box.top);
  const b = pointAt(box.right, box.bottom);
  const [minx, miny] = state.result.bounds;
  let h = '';
  guides().forEach((g, i) => {
    const [x0, y0] = g.axis === 'x' ? stageXY(g.mm, a.y) : stageXY(a.x, g.mm);
    const [x1, y1] = g.axis === 'x' ? stageXY(g.mm, b.y) : stageXY(b.x, g.mm);
    const from = g.axis === 'x' ? g.mm - minx : g.mm - miny;
    const label = `${from.toFixed(1)} mm from the ${g.axis === 'x' ? 'left' : 'top'}`;
    h += `<line class="guide" x1="${x0}" y1="${y0}" x2="${x1}" y2="${y1}"/>`;
    h += `<line class="guideHit ${g.axis}" data-g="${i}" x1="${x0}" y1="${y0}" x2="${x1}" y2="${y1}"><title>${label}. Drag to move, double-click to type a distance, drag off the picture to remove.</title></line>`;
    h += g.axis === 'x' ? `<text class="guideText" x="${x0 + 4}" y="${y0 + 12}">${label}</text>`
      : `<text class="guideText" x="${x0 + 4}" y="${y0 - 4}">${label}</text>`;
  });
  svgEl.innerHTML = h;
}

function addGuide(axis) {
  const box = $('#preview').getBoundingClientRect();
  const c = pointAt((box.left + box.right) / 2, (box.top + box.bottom) / 2);
  state.guides = [...guides(), { axis, mm: Math.round(axis === 'x' ? c.x : c.y) }];
  drawGuides();
  toast('Guide added. Drag it into place; points you place and parts you move snap to it. Double-click it to type a distance.');
  if (typeof saveProject === 'function') saveProject();   // eslint-disable-line no-undef
}

function setupGuides() {
  const layer = $('#guideLayer');
  let drag = -1;
  layer.addEventListener('pointerdown', (e) => {
    if (e.target.dataset.g == null || e.button !== 0) return;
    drag = Number(e.target.dataset.g);
    layer.setPointerCapture(e.pointerId);
    e.preventDefault();
  });
  layer.addEventListener('pointermove', (e) => {
    if (drag < 0) return;
    const g = guides()[drag];
    const p = pointAt(e.clientX, e.clientY);
    const v = g.axis === 'x' ? p.x : p.y;
    g.mm = e.altKey ? v : Math.round(v * 2) / 2;          // half millimetres; Alt places freely
    drawGuides();
  });
  layer.addEventListener('pointerup', (e) => {
    if (drag < 0) return;
    const box = $('#stage').getBoundingClientRect();
    if (e.clientX < box.left || e.clientX > box.right || e.clientY < box.top || e.clientY > box.bottom) {
      state.guides = guides().filter((_, i) => i !== drag);     // dragged off the picture
    }
    drag = -1;
    drawGuides();
    if (typeof saveProject === 'function') saveProject();   // eslint-disable-line no-undef
  });
  layer.addEventListener('dblclick', (e) => {
    if (e.target.dataset.g == null) return;
    const i = Number(e.target.dataset.g);
    const g = guides()[i];
    const zero = g.axis === 'x' ? state.result.bounds[0] : state.result.bounds[1];
    $('#guideWhere').textContent = g.axis === 'x' ? 'Distance from the left edge of the design (mm)'
      : 'Distance from the top edge of the design (mm)';
    $('#guideMm').value = (g.mm - zero).toFixed(1);
    const dlg = $('#guideDlg');
    $('#guideOk').onclick = () => {
      const v = Number($('#guideMm').value);
      if (!Number.isFinite(v)) { toast('Type a number of millimetres.'); return; }
      g.mm = zero + v;
      dlg.close();
      drawGuides();
    };
    $('#guideRemove').onclick = () => {
      state.guides = guides().filter((_, k) => k !== i);
      dlg.close();
      drawGuides();
    };
    dlg.showModal();
  });
}

// ───────────────────────── move a part ─────────────────────────
function snapMove(by, e) {
  if (e.altKey || !guides().length) return by;
  const [x0, y0, x1, y1] = boxOfAreas(matesOf(ed.hit.area));
  const tol = GUIDE_SNAP_PX / pxPerMm();
  const out = by.slice();
  for (const g of guides()) {
    const k = g.axis === 'x' ? 0 : 1;
    const edges = k === 0 ? [x0, (x0 + x1) / 2, x1] : [y0, (y0 + y1) / 2, y1];
    for (const v of edges) {
      if (Math.abs(v + by[k] - g.mm) <= tol) { out[k] = g.mm - v; break; }
    }
  }
  return out;
}

TOOLS.move = {
  label: 'Move',
  start() { ed.by = [0, 0]; ed.grab = null; },
  text() {
    const d = Math.hypot(ed.by[0], ed.by[1]);
    return d < 0.05 ? 'Drag the part to where it should sit. The arrow keys move it half a millimetre at a time. Then press Done.'
      : `Moved ${Math.abs(ed.by[0]).toFixed(1)} mm ${ed.by[0] < 0 ? 'left' : 'right'}, ${Math.abs(ed.by[1]).toFixed(1)} mm ${ed.by[1] < 0 ? 'up' : 'down'}. Press Done.`;
  },
  draw(P) {
    return matesOf(ed.hit.area).map((a) => {
      const pts = ringPoly(a).map(([x, y]) => P([x + ed.by[0], y + ed.by[1]]).join(',')).join(' ');
      return `<polygon class="moveShape" points="${pts}"/>`;
    }).join('');
  },
  down(e, p) { ed.grab = [p[0] - ed.by[0], p[1] - ed.by[1]]; return true; },
  move(e, p) { if (ed.grab) ed.by = snapMove([p[0] - ed.grab[0], p[1] - ed.grab[1]], e); },
  up() { ed.grab = null; },
  key(e) {
    const step = e.shiftKey ? 0.1 : 0.5;
    const d = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] }[e.key];
    if (!d) return false;
    ed.by = [ed.by[0] + d[0], ed.by[1] + d[1]];
    return true;
  },
  done() {
    if (Math.hypot(ed.by[0], ed.by[1]) < 0.05) return [];
    return [{ type: 'move', at: ed.hit.at, by: uv(ed.by) }];
  },
};

// ───────────────────────── pick several parts and line them up ─────────────────────────
// Shift-click parts (or "Line up with others" on the card, then plain clicks). They line up
// with the LAST part picked, shown with the solid outline (as Wilcom and BERNINA do).
const picks = [];

function picking() {
  return picks.length > 0;
}

function clearPicks() {
  picks.length = 0;
  drawPicks();
}

// eslint-disable-next-line no-unused-vars
function pickPart(hit) {
  if (!hit) return;
  const same = (h) => (h.area.mate ? h.area.mate === hit.area.mate : h.area.i === hit.area.i);
  const at = picks.findIndex(same);
  if (at >= 0) picks.splice(at, 1); else picks.push(hit);
  picks.result = state.result;
  drawPicks();
}

function drawPicks() {
  const svgEl = $('#pickLayer');
  const bar = $('#pickBar');
  if (picks.length && picks.result !== state.result) picks.length = 0;      // the design changed
  if (!picks.length || !state.result || !onStitches()) {
    svgEl.setAttribute('hidden', '');
    svgEl.innerHTML = '';
    bar.hidden = true;
    return;
  }
  svgEl.removeAttribute('hidden');
  const stage = $('#stage');
  svgEl.setAttribute('width', stage.scrollWidth);
  svgEl.setAttribute('height', stage.scrollHeight);
  let h = '';
  picks.forEach((hit, n) => {
    for (const a of matesOf(hit.area)) {
      const pts = ringPoly(a).map(([x, y]) => stageXY(x, y).join(',')).join(' ');
      h += `<polygon class="pickShape${n === picks.length - 1 ? ' anchor' : ''}" points="${pts}"/>`;
    }
  });
  svgEl.innerHTML = h;
  bar.hidden = false;
  const n = picks.length;
  $('#pickText').textContent = n === 1 ? '1 part picked. Click the others to line up with it.'
    : `${n} parts picked. They line up with the last one you clicked (solid outline).`;
  for (const b of bar.querySelectorAll('button[data-how]')) {
    const spacing = b.dataset.how === 'across' || b.dataset.how === 'down';
    b.disabled = n < (spacing ? 3 : 2);
    b.title = b.disabled ? (spacing ? 'Pick at least three parts to space them evenly.' : 'Pick at least two parts.') : '';
  }
}

function setupPicks() {
  $('#pickBar').addEventListener('click', (e) => {
    const b = e.target.closest('button');
    if (!b) return;
    if (b.id === 'pickClear') { clearPicks(); return; }
    if (!b.dataset.how || b.disabled) return;
    const ats = picks.map((h) => h.at);
    clearPicks();
    addEdit({ type: 'align', how: b.dataset.how, ats });
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && picking() && !ed.mode) clearPicks();
  });
}

// ───────────────────────── single stitches ─────────────────────────
// For the last small fix: drag one needle point, take one out (Delete), or add one after it
// (right-click). The change belongs to the stitches, not the part, so it is lost if the
// part is changed afterwards (Wilcom and BERNINA warn the same way): do these last.
function stitchLen(a, b) {
  return Math.hypot(a[0] - b[0], a[1] - b[1]);
}

function nearNeedle(e) {
  const p = pointAt(e.clientX, e.clientY);
  const tol = NEEDLE_PX / pxPerMm();
  let best = null;
  ed.segs.forEach((sg, s) => {
    for (let k = 0; k < sg.length; k += 1) {
      const d = Math.abs(sg[k][0] - p.x) > tol ? Infinity : stitchLen(sg[k], [p.x, p.y]);
      if (d <= tol && (!best || d < best.d)) best = { s, k, d };
    }
  });
  return best;
}

function stitchProblem(sg, k, p) {
  // would putting needle point k of this thread at p make a stitch the machine can't sew?
  for (const q of [sg[k - 1], sg[k + 1]]) {
    if (!q) continue;
    const d = stitchLen(p, q);
    if (d > STITCH_MAX) return 'That would make a stitch too long for the machine to sew (over 12 mm).';
    if (d < STITCH_MIN) return 'That would make a stitch too short (under 0.3 mm): the thread could break there.';
  }
  return '';
}

TOOLS.stitch = {
  label: 'Single stitches',
  start() {
    ed.segs = state.result.blocks.flatMap((b) => b.segments.map((sg) => {
      const pts = [];
      for (let i = 0; i < sg.length; i += 2) pts.push([sg[i], sg[i + 1]]);
      return pts;
    }));
    ed.sedits = [];
    ed.near = null;
    ed.sdrag = null;
    ed.cursor = null;
    ed.touched = [];
  },
  text() {
    if (pxPerMm() < 6) return 'Zoom in first (scroll the mouse wheel) until you can see the single stitches.';
    if (ed.sdrag || ed.near) {
      const { s, k } = ed.sdrag || ed.near;
      const sg = ed.segs[s];
      const l = [sg[k - 1], sg[k + 1]].filter(Boolean).map((q) => `${stitchLen(sg[k], q).toFixed(1)} mm`);
      return `Stitches at this point: ${l.join(' and ')}. Drag to move it, Delete takes it out, right-click adds a point after it.`;
    }
    const n = ed.sedits.length;
    return (n ? `${n} change${n === 1 ? '' : 's'} so far. ` : '')
      + 'Drag a needle point to move it. Do this last: these changes are lost if you change that part afterwards.';
  },
  draw(P) {
    let h = '';
    for (const [s, k] of ed.touched) {                 // the stitches you changed
      const sg = ed.segs[s];
      const part = sg.slice(Math.max(0, k - 2), k + 3).map((q) => P(q).join(',')).join(' ');
      h += `<polyline class="stitchNew" points="${part}"/>`;
    }
    const at = ed.sdrag || ed.near;
    if (ed.cursor) {
      const r = 46 / pxPerMm();
      let shown = 0;
      for (const sg of ed.segs) {
        for (let k = 0; k < sg.length && shown < 1500; k += 1) {
          if (Math.abs(sg[k][0] - ed.cursor[0]) > r || Math.abs(sg[k][1] - ed.cursor[1]) > r) continue;
          const [x, y] = P(sg[k]);
          h += `<circle class="needle" cx="${x}" cy="${y}" r="2.2"/>`;
          shown += 1;
        }
      }
    }
    if (at) {
      const sg = ed.segs[at.s];
      const p = sg[at.k];
      for (const q of [sg[at.k - 1], sg[at.k + 1]]) {
        if (!q) continue;
        const d = stitchLen(p, q);
        const cls = d > STITCH_MAX || d < STITCH_MIN ? ' bad' : (d > STITCH_LONG || d < STITCH_SHORT ? ' warn' : '');
        const [x0, y0] = P(p);
        const [x1, y1] = P(q);
        h += `<line class="stitchLine${cls}" x1="${x0}" y1="${y0}" x2="${x1}" y2="${y1}"/>`;
      }
      const [x, y] = P(p);
      h += `<circle class="needle on" cx="${x}" cy="${y}" r="5"/>`;
    }
    return h;
  },
  down(e, p, t, right) {
    const at = nearNeedle(e);
    if (!at) return false;
    const sg = ed.segs[at.s];
    if (right) {                                       // add a needle point after this one
      const next = sg[at.k + 1];
      if (!next) { toast('This is the last stitch of its thread: add a point before it instead.'); return false; }
      if (stitchLen(sg[at.k], next) < 2 * STITCH_MIN) { toast('This stitch is too short to split in two.'); return false; }
      const mid = [(sg[at.k][0] + next[0]) / 2, (sg[at.k][1] + next[1]) / 2];
      ed.sedits.push({ type: 'stitch', from: uv(sg[at.k]), add: uv(mid) });
      sg.splice(at.k + 1, 0, mid);
      ed.touched.push([at.s, at.k + 1]);
      ed.near = { s: at.s, k: at.k + 1 };
      return false;
    }
    ed.sdrag = { s: at.s, k: at.k, from: sg[at.k].slice() };
    return true;
  },
  move(e) {
    const p = pointAt(e.clientX, e.clientY);
    ed.cursor = [p.x, p.y];
    if (ed.sdrag) {
      ed.segs[ed.sdrag.s][ed.sdrag.k] = [p.x, p.y];
    } else {
      ed.near = nearNeedle(e);
    }
    $('#editText').textContent = this.text();
  },
  up() {
    const d = ed.sdrag;
    ed.sdrag = null;
    if (!d) return;
    const sg = ed.segs[d.s];
    const to = sg[d.k];
    if (stitchLen(to, d.from) < 0.02) { sg[d.k] = d.from; return; }
    const why = stitchProblem(sg, d.k, to);
    if (why) { sg[d.k] = d.from; toast(why); return; }
    const last = ed.sedits[ed.sedits.length - 1];
    const from = uv(d.from);
    if (last && last.to && Math.abs(last.to[0] - from[0]) < 1e-9 && Math.abs(last.to[1] - from[1]) < 1e-9) {
      last.to = uv(to);                                // the same point, moved again
    } else {
      ed.sedits.push({ type: 'stitch', from, to: uv(to) });
      ed.touched.push([d.s, d.k]);
    }
    ed.near = { s: d.s, k: d.k };
  },
  key(e) {
    if (e.key !== 'Delete' && e.key !== 'Backspace') return false;
    const at = ed.near;
    if (!at) return true;
    const sg = ed.segs[at.s];
    if (sg.length <= 2) { toast('That is one of the last two stitches of its thread, so it stays.'); return true; }
    const a = sg[at.k - 1];
    const b = sg[at.k + 1];
    if (a && b && stitchLen(a, b) > STITCH_MAX) { toast('Taking that stitch out would leave one too long for the machine to sew.'); return true; }
    ed.sedits.push({ type: 'stitch', from: uv(sg[at.k]), del: true });
    sg.splice(at.k, 1);
    ed.touched = ed.touched.filter(([s, k]) => !(s === at.s && k === at.k)).map(([s, k]) => (s === at.s && k > at.k ? [s, k - 1] : [s, k]));
    ed.touched.push([at.s, Math.max(0, at.k - 1)]);
    ed.near = null;
    return true;
  },
  done() { return ed.sedits; },
};

// ───────────────────────── wiring ─────────────────────────
const drawTurnBefore = drawTurn;           // eslint-disable-line no-undef
// eslint-disable-next-line no-global-assign, no-func-assign
drawTurn = function drawTurnAndArrange() { drawTurnBefore(); drawGuides(); drawPicks(); };

function setupArrange() {
  setupGuides();
  setupPicks();
  $('#toolMove').addEventListener('click', () => picked && startTool('move', picked));
  $('#centerX').addEventListener('click', () => picked && addEdit({ type: 'center', at: picked.at, axis: 'x' }));
  $('#centerY').addEventListener('click', () => picked && addEdit({ type: 'center', at: picked.at, axis: 'y' }));
  $('#toolLineUp').addEventListener('click', () => {
    if (!picked) return;
    const hit = picked;
    closeAreaMenu();
    clearPicks();
    pickPart(hit);
  });
  const view = MENUS.find((m) => m.label === 'View');
  view.items.splice(view.items.indexOf(null), 0,
    { label: 'Add a guide up and down', when: onStitches, run: () => addGuide('x') },
    { label: 'Add a guide side to side', when: onStitches, run: () => addGuide('y') },
    { label: 'Remove all guides', when: () => onStitches() && guides().length > 0,
      run: () => { state.guides = []; drawGuides(); if (typeof saveProject === 'function') saveProject(); } });   // eslint-disable-line no-undef
  const design = MENUS.find((m) => m.label === 'Design');
  design.items.splice(design.items.lastIndexOf(null), 0,
    { label: 'Line up parts…', when: onStitches,
      run: () => toast('Hold Shift and click the parts to line up (or click a part, Show more, "Line up with others"). Then choose how in the bar that appears.', [], 9000) },
    { label: 'Change single stitches…', when: onStitches, run: () => startTool('stitch', null) });
}

setupArrange();
