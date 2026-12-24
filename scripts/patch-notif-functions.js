const fs = require('fs');
const p = process.argv[2];
let s = fs.readFileSync(p, 'utf8');

const old = `const MGR_NOTIF_TYPES = {
  tasks: { perm: ["tasks"], def: true },
  requests: { perm: ["requests"], def: true },
  advances: { perm: ["requests", "advances"], def: true },
  shifts: { perm: ["requests", "shifts"], def: true },
  attendance: { perm: ["employees"], def: false },
};
function userHasMgrPerm(u, p) {
  return !!u && (u.managerPermissions?.[p] === true || u.managerPages?.[p] === true);
}
function managerNotifEnabledFor(u, key) {
  const t = MGR_NOTIF_TYPES[key];
  if (!t || !u || u.role !== "calisan" || u.terminatedAt) return false;
  const prefs = u.managerNotifPrefs || {};
  const pref = prefs[key];
  const held = t.perm.some((p) => userHasMgrPerm(u, p));
  if (prefs._v >= 2) return pref === undefined ? (held && t.def) : pref === true;
  if (!held) return false;
  return pref === undefined ? t.def : pref === true;
}
async function collectManagerTokens(companyId, key, excludeIds) {
  const ex = new Set((excludeIds || []).filter(Boolean).map(String));
  const qs = await admin.firestore().collection("users").where("companyId", "==", companyId).get();
  const tokens = [];
  qs.forEach((d) => {
    const u = d.data();
    if (ex.has(String(d.id))) return;
    if (!managerNotifEnabledFor(u, key)) return;
    if (u.fcmToken && typeof u.fcmToken === "string") tokens.push(u.fcmToken);
  });
  return [...new Set(tokens)];
}`;

const neu = `const MGR_NOTIF_TYPES = {
  tasks: { perm: ["tasks"], def: true },
  requests: { perm: ["requests"], def: true },
  advances: { perm: ["requests", "advances"], def: true },
  shifts: { perm: ["requests", "shifts"], def: true },
  attendance: { perm: ["employees", "today"], def: true },
};
function userHasMgrPerm(u, p) {
  return !!u && (u.managerPermissions?.[p] === true || u.managerPages?.[p] === true);
}
function managerNotifEnabledFor(u, key) {
  const t = MGR_NOTIF_TYPES[key];
  if (!t || !u || u.role !== "calisan" || u.terminatedAt) return false;
  const prefs = u.managerNotifPrefs || {};
  const pref = prefs[key];
  const held = t.perm.some((p) => userHasMgrPerm(u, p));
  if (prefs._v >= 2) return pref === undefined ? (held && t.def) : pref === true;
  if (!held) return false;
  return pref === undefined ? t.def : pref === true;
}
function managerCoversWorker(mgr, worker) {
  if (!mgr || !worker) return true;
  if (mgr.companyId && worker.companyId && mgr.companyId !== worker.companyId) return false;
  const allowed = mgr.managerBranchIds || mgr.managedBranchIds;
  if (!Array.isArray(allowed) || !allowed.length) return true;
  if (!worker.branchId) return true;
  const wb = worker.branchId || "main";
  return allowed.map(String).includes(String(wb));
}
async function collectManagerTokens(companyId, key, excludeIds, workerId) {
  const ex = new Set((excludeIds || []).filter(Boolean).map(String));
  const qs = await admin.firestore().collection("users").where("companyId", "==", companyId).get();
  let worker = null;
  if (workerId) {
    try {
      const wdoc = await admin.firestore().doc(\`users/\${workerId}\`).get();
      if (wdoc.exists) worker = { id: workerId, ...wdoc.data() };
    } catch (e) {}
  }
  const tokens = [];
  qs.forEach((d) => {
    const u = d.data();
    if (ex.has(String(d.id))) return;
    if (!managerNotifEnabledFor(u, key)) return;
    if (worker && !managerCoversWorker(u, worker)) return;
    if (u.fcmToken && typeof u.fcmToken === "string") tokens.push(u.fcmToken);
  });
  return [...new Set(tokens)];
}`;

if (!s.includes(old)) {
  console.error('FAIL: MGR block not found');
  process.exit(1);
}
s = s.replace(old, neu);

// Pass workerId into collectManagerTokens call sites
s = s.replace(
  'const mgrTokens = await collectManagerTokens(worker.companyId, "attendance", [workerId]);',
  'const mgrTokens = await collectManagerTokens(worker.companyId, "attendance", [workerId], workerId);'
);
s = s.replace(
  `...(await collectManagerTokens(companyId, mgrKey, [after.userId])),`,
  `...(await collectManagerTokens(companyId, mgrKey, [after.userId], after.userId)),`
);
s = s.replace(
  'const tokens = await collectManagerTokens(companyId, "shifts", [after.userId, after.peerId]);',
  'const tokens = await collectManagerTokens(companyId, "shifts", [after.userId, after.peerId], after.userId);'
);

fs.writeFileSync(p, s);
console.log('OK functions patched');
