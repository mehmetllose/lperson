const fs = require('fs');
const p = process.argv[2];
let s = fs.readFileSync(p, 'utf8');
const a = '"mgr_task", { extraIds: assignedBy ? [assignedBy] : [], excludeIds: [uid] }';
const b = '"mgr_task", { extraIds: assignedBy ? [assignedBy] : [], excludeIds: [uid], workerId: uid }';
if (!s.includes(a)) { console.error('missing'); process.exit(1); }
fs.writeFileSync(p, s.replace(a, b));
console.log('ok');
