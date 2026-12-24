const fs = require('fs');
const p = process.argv[2];
let s = fs.readFileSync(p, 'utf8');
const orig = s;

// --- 1) Enhance .shift-plan-scroll / day cell CSS (base block) ---
const oldCss = `    #shift-plan-root, #my-shift-plan-root { max-width:100%; min-width:0; overflow-x:hidden; }
    .shift-plan-scroll { max-width:100%; -webkit-overflow-scrolling:touch; }
    .splan-day-short { display: none; }
    .splan-cell-inner {
      position: relative;
      outline: none !important;
      -webkit-tap-highlight-color: transparent;
      user-select: none;
      background: var(--bg3);
      border: 2px solid var(--border);
      box-sizing: border-box;
      overflow: hidden;
    }`;

const newCss = `    #shift-plan-root, #my-shift-plan-root { max-width:100%; min-width:0; overflow-x:hidden; }
    .shift-plan-scroll {
      max-width:100%;
      overflow-x: auto;
      overflow-y: hidden;
      -webkit-overflow-scrolling: touch;
      overscroll-behavior-x: contain;
      touch-action: pan-x pan-y;
      scroll-snap-type: x proximity;
      scrollbar-width: thin;
    }
    .shift-plan-scroll .shift-plan-table {
      width: max-content !important;
      min-width: 700px;
      table-layout: fixed;
      border-collapse: collapse;
    }
    .shift-plan-scroll th.splan-day-h,
    .shift-plan-scroll td.splan-day-c {
      min-width: 88px;
      width: 88px;
      max-width: 110px;
      flex: 0 0 auto;
      scroll-snap-align: start;
    }
    .splan-day-short { display: none; }
    .splan-cell-inner {
      position: relative;
      outline: none !important;
      -webkit-tap-highlight-color: transparent;
      user-select: none;
      background: var(--bg3);
      border: 2px solid var(--border);
      box-sizing: border-box;
      overflow: hidden;
      flex: 0 0 auto;
      min-width: 0;
      width: 100%;
    }`;

if (!s.includes(oldCss)) {
  console.error('FAIL: base shift-plan CSS block not found');
  process.exit(1);
}
s = s.replace(oldCss, newCss);

// --- 2) Enhance .my-shift-grid-scroller ---
const oldMy = `    .my-shift-grid-scroller {
      overflow-x: auto;
      border: 2px solid var(--border);
      border-radius: 12px;
      background: var(--bg2);
    }
    .my-shift-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 12px;
      table-layout: fixed;
      min-width: 520px;
    }`;

const newMy = `    .my-shift-grid-scroller {
      overflow-x: auto;
      overflow-y: hidden;
      border: 2px solid var(--border);
      border-radius: 12px;
      background: var(--bg2);
      -webkit-overflow-scrolling: touch;
      overscroll-behavior-x: contain;
      touch-action: pan-x pan-y;
      scroll-snap-type: x proximity;
      scrollbar-width: thin;
    }
    .my-shift-table {
      width: max-content;
      min-width: 560px;
      border-collapse: collapse;
      font-size: 12px;
      table-layout: fixed;
    }
    .my-shift-table th,
    .my-shift-table td {
      min-width: 72px;
      width: 72px;
      scroll-snap-align: start;
    }`;

if (!s.includes(oldMy)) {
  console.error('FAIL: my-shift-grid-scroller CSS not found');
  process.exit(1);
}
s = s.replace(oldMy, newMy);

// Fix duplicate th/td rules that may conflict — the next block still sets border etc.
// Check that .my-shift-table th, td block still exists after our insert
if (!s.includes('.my-shift-table th,\n    .my-shift-table td {')) {
  console.error('FAIL: my-shift-table th/td block missing after patch');
  process.exit(1);
}

// --- 3) Add bindSplanHScroll helper before renderShiftPlanPage ---
const anchorFn = '    function renderShiftPlanPage() {';
const helper = `    function bindSplanHScroll(root) {
      if (!root) return;
      const els = root.querySelectorAll('.shift-plan-scroll, .my-shift-grid-scroller');
      els.forEach(el => {
        if (el._splanHScrollBound) return;
        el._splanHScrollBound = true;
        el.addEventListener('wheel', (ev) => {
          if (el.scrollWidth <= el.clientWidth + 1) return;
          const absX = Math.abs(ev.deltaX), absY = Math.abs(ev.deltaY);
          if (ev.shiftKey || absX > absY) {
            const dx = ev.shiftKey ? ev.deltaY : (absX > absY ? ev.deltaX : ev.deltaY);
            if (!dx) return;
            el.scrollLeft += dx;
            ev.preventDefault();
          } else if (absY > 0) {
            const atStart = el.scrollLeft <= 0;
            const atEnd = el.scrollLeft + el.clientWidth >= el.scrollWidth - 1;
            if ((ev.deltaY < 0 && !atStart) || (ev.deltaY > 0 && !atEnd)) {
              el.scrollLeft += ev.deltaY;
              ev.preventDefault();
            }
          }
        }, { passive: false });
        let drag = null;
        el.addEventListener('pointerdown', (ev) => {
          if (ev.pointerType === 'touch') return;
          if (ev.button !== 0) return;
          if (ev.target.closest('.splan-cell-inner, .my-shift-cell, button, a, input, select, textarea')) return;
          if (el.scrollWidth <= el.clientWidth + 1) return;
          drag = { x: ev.clientX, left: el.scrollLeft, moved: false, id: ev.pointerId };
          try { el.setPointerCapture(ev.pointerId); } catch (e) {}
        });
        el.addEventListener('pointermove', (ev) => {
          if (!drag || drag.id !== ev.pointerId) return;
          const dx = ev.clientX - drag.x;
          if (Math.abs(dx) > 4) drag.moved = true;
          if (drag.moved) el.scrollLeft = drag.left - dx;
        });
        const endDrag = (ev) => {
          if (!drag || (ev && drag.id !== ev.pointerId)) return;
          if (drag.moved) {
            el._splanSuppressClick = true;
            setTimeout(() => { el._splanSuppressClick = false; }, 80);
          }
          drag = null;
        };
        el.addEventListener('pointerup', endDrag);
        el.addEventListener('pointercancel', endDrag);
        el.addEventListener('click', (ev) => {
          if (el._splanSuppressClick) { ev.preventDefault(); ev.stopPropagation(); }
        }, true);
      });
    }

`;
if (!s.includes(anchorFn)) {
  console.error('FAIL: renderShiftPlanPage not found');
  process.exit(1);
}
if (s.includes('function bindSplanHScroll(')) {
  console.error('FAIL: bindSplanHScroll already exists');
  process.exit(1);
}
s = s.replace(anchorFn, helper + anchorFn);

// --- 4) Call bind after patron render ---
const afterPatron = `      updateShiftPlanSelectionBar();
    }

    function myShiftPlanWeekNav(delta) {`;
const afterPatronNew = `      updateShiftPlanSelectionBar();
      bindSplanHScroll(root);
    }

    function myShiftPlanWeekNav(delta) {`;
if (!s.includes(afterPatron)) {
  console.error('FAIL: after-patron anchor not found');
  process.exit(1);
}
s = s.replace(afterPatron, afterPatronNew);

// --- 5) Call bind after çalışan render ---
const afterMy = `          <div class="my-shift-legend"><div style="font-size:12px;font-weight:800;color:var(--text);margin-bottom:6px;">Açıklama</div>\${legendRows}</div>
        </div>\`;
    }

    function ensureShiftCtxMenu() {`;
// Use actual template - the ${legendRows} in file is literal in source as ${legendRows}
const afterMyOld = `          <div class="my-shift-legend"><div style="font-size:12px;font-weight:800;color:var(--text);margin-bottom:6px;">Açıklama</div>${'${legendRows}'}</div>
        </div>\`;
    }

    function ensureShiftCtxMenu() {`;

// Better: find unique ending of renderMyShiftsPage
const myEndMarker = `        </div>\`;
    }

    function ensureShiftCtxMenu() {`;
const myEndIdx = s.indexOf(`          <div class="my-shift-legend">`);
if (myEndIdx < 0) {
  console.error('FAIL: my-shift-legend not found');
  process.exit(1);
}
const ensureIdx = s.indexOf('    function ensureShiftCtxMenu() {', myEndIdx);
if (ensureIdx < 0) {
  console.error('FAIL: ensureShiftCtxMenu after my-shift not found');
  process.exit(1);
}
// Find the closing of renderMyShiftsPage: `;\n    }\n\n    function ensureShiftCtxMenu
let closePat = '`;\n    }\n\n    function ensureShiftCtxMenu() {';
let closeAt = s.indexOf(closePat, myEndIdx);
let nl = '\n';
if (closeAt < 0) {
  closePat = '`;\r\n    }\r\n\r\n    function ensureShiftCtxMenu() {';
  closeAt = s.indexOf(closePat, myEndIdx);
  nl = '\r\n';
}
if (closeAt < 0 || closeAt > ensureIdx) {
  console.error('FAIL: renderMyShiftsPage close not found', closeAt);
  console.error(JSON.stringify(s.slice(ensureIdx-60, ensureIdx+20)));
  process.exit(1);
}
const insert = '`;' + nl + '      bindSplanHScroll(root);' + nl + '    }' + nl + nl + '    function ensureShiftCtxMenu() {';
s = s.slice(0, closeAt) + insert + s.slice(closeAt + closePat.length);

// --- 6) Inline style on gridOne already has overflow-x:auto — keep it, add class props via CSS ---
// Also export bindSplanHScroll on window if other handlers are exported — optional

if (s === orig) {
  console.error('FAIL: no changes made');
  process.exit(1);
}

fs.writeFileSync(p, s);
console.log('OK patched', p, 'delta', s.length - orig.length);
