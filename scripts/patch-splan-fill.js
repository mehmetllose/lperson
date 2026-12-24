const fs = require('fs');
const p = process.argv[2];
let s = fs.readFileSync(p, 'utf8');
const reps = [
[`    .my-shift-table {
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
    }`,`    .my-shift-table {
      width: max-content;
      min-width: 100%;
      border-collapse: collapse;
      font-size: 12px;
      table-layout: fixed;
    }
    .my-shift-table th,
    .my-shift-table td {
      min-width: 72px;
      width: auto;
      scroll-snap-align: start;
    }`],
[`    .shift-plan-scroll .shift-plan-table {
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
    }`,`    .shift-plan-scroll .shift-plan-table {
      width: max-content !important;
      min-width: 100% !important;
      table-layout: fixed;
      border-collapse: collapse;
    }
    .shift-plan-scroll th.splan-day-h,
    .shift-plan-scroll td.splan-day-c {
      min-width: 88px;
      width: auto;
      flex: 0 0 auto;
      scroll-snap-align: start;
    }`],
[`      .shift-plan-scroll .shift-plan-table {
        table-layout: fixed;
        width: max-content !important;
        min-width: 700px !important;
        font-size: 12px !important;
      }`,`      .shift-plan-scroll .shift-plan-table {
        table-layout: fixed;
        width: max-content !important;
        min-width: 100% !important;
        font-size: 12px !important;
      }`],
[`    body.ct-native .shift-plan-scroll .shift-plan-table {
      table-layout: fixed;
      width: max-content !important;
      min-width: 700px !important;
      font-size: 12px !important;
    }`,`    body.ct-native .shift-plan-scroll .shift-plan-table {
      table-layout: fixed;
      width: max-content !important;
      min-width: 100% !important;
      font-size: 12px !important;
    }`],
];
let n = 0;
for (const [a, b] of reps) {
  if (!s.includes(a)) {
    console.error('MISSING block', n);
    process.exit(1);
  }
  s = s.replace(a, b);
  n++;
}
fs.writeFileSync(p, s);
console.log('patched', n, 'blocks');
