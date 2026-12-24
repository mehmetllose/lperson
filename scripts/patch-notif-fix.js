const fs = require('fs');
const p = process.argv[2];
let s = fs.readFileSync(p, 'utf8');
const n = (old, neu, label) => {
  if (!s.includes(old)) {
    console.error('FAIL:', label);
    process.exit(1);
  }
  s = s.replace(old, neu);
  console.log('OK', label);
};

// --- A1: keep LAST seen ids, not first ---
n(
`    function writeShiftNotifSeen(set) {
      try { localStorage.setItem(shiftNotifSeenKey(), JSON.stringify([...set].slice(0, 80))); } catch (e) {}
    }`,
`    function writeShiftNotifSeen(set) {
      try { localStorage.setItem(shiftNotifSeenKey(), JSON.stringify([...set].slice(-150))); } catch (e) {}
    }`,
'writeShiftNotifSeen slice');

// --- A2: never re-notify on initial user-doc snapshot; only seed seen ---
n(
`    function consumeIncomingShiftNotifs(userDoc, initial) {
      if (!userDoc || !currentUser || userDoc.id !== currentUser.id) return;
      const list = Array.isArray(userDoc.recentShiftNotifs) ? userDoc.recentShiftNotifs : [];
      const seen = readShiftNotifSeen();
      const recentMs = 20 * 60 * 1000;
      list.forEach(n => {
        if (!n || !n.id || seen.has(String(n.id))) return;
        seen.add(String(n.id));
        const age = Date.now() - Number(n.t || 0);
        if (initial && !(Number.isFinite(age) && age >= 0 && age < recentMs)) return;
        const title = String(n.title || "Bildirim");
        const body = String(n.body || "");
        const tag = String(n.tag || ("ct-myshift-" + n.id));
        if (!watchOwnsNotifTag(tag)) void notifyDeviceNow(title, body, tag);
        pushWorkerFeed({ title, body, kind: n.kind || "shift_plan" });
      });
      writeShiftNotifSeen(seen);
    }`,
`    function consumeIncomingShiftNotifs(userDoc, initial) {
      if (!userDoc || !currentUser || userDoc.id !== currentUser.id) return;
      const list = Array.isArray(userDoc.recentShiftNotifs) ? userDoc.recentShiftNotifs : [];
      const seen = readShiftNotifSeen();
      // Ilk snapshot / canli senkron yeniden baslatma: eski kuyruk tekrar bildirim basmasin.
      // Yalnizca daha once gormedigimiz VE bu oturumda yeni gelen (initial=false) kayitlar bildirilir.
      list.forEach(n => {
        if (!n || !n.id || seen.has(String(n.id))) return;
        seen.add(String(n.id));
        if (initial) return;
        const title = String(n.title || "Bildirim");
        const body = String(n.body || "");
        const tag = String(n.tag || ("ct-myshift-" + n.id));
        if (!watchOwnsNotifTag(tag)) void notifyDeviceNow(title, body, tag);
        pushWorkerFeed({ title, body, kind: n.kind || "shift_plan" });
      });
      writeShiftNotifSeen(seen);
    }`,
'consumeIncomingShiftNotifs initial seed-only');

// --- A3: syncRequestNotifications — never notify on initial; managers too ---
n(
`    function syncRequestNotifications(requests, initial) {
      _ensureReqNotifSeen();
      const recentMs = 20 * 60 * 1000;
      const patron = currentUser?.role === "patron" && currentUser.companyId;
      const calisan = currentUser?.role === "calisan";
      (requests || []).forEach(r => {
        if (!r || !r.id) return;
        const prev = _reqNotifSeen.has(r.id) ? _reqNotifSeen.get(r.id) : null;
        const status = String(r.status || "");
        const mark = _reqNotifMark(r);
        const prevStatus = prev ? String(prev).split("|")[0] : null;
        const prevPeer = prev ? String(prev).split("|")[1] : null;
        const reqTypeOk = r.type === "hour" || r.type === "adv" || r.type === "leave" || r.type === "shift_swap";
        if (patron && reqTypeOk && r.companyId === currentUser.companyId && status === "pending" && prev == null) {
          if (!initial || _reqIsoRecent(r.createdAt, recentMs)) showPatronRequestNotification(r);
        }
        if (patron && r.type === "shift_swap" && r.companyId === currentUser.companyId && status === "pending"
          && r.peerStatus === "approved" && (r.patronStatus || "pending") === "pending" && prevPeer !== "approved") {
          if (!initial) {`,
`    function syncRequestNotifications(requests, initial) {
      _ensureReqNotifSeen();
      const recentMs = 20 * 60 * 1000;
      const patron = currentUser?.role === "patron" && currentUser.companyId;
      const calisan = currentUser?.role === "calisan";
      (requests || []).forEach(r => {
        if (!r || !r.id) return;
        const prev = _reqNotifSeen.has(r.id) ? _reqNotifSeen.get(r.id) : null;
        const status = String(r.status || "");
        const mark = _reqNotifMark(r);
        const prevStatus = prev ? String(prev).split("|")[0] : null;
        const prevPeer = prev ? String(prev).split("|")[1] : null;
        const reqTypeOk = r.type === "hour" || r.type === "adv" || r.type === "leave" || r.type === "shift_swap";
        const mgrKey = managerNotifKeyForRequest(r);
        const asManager = calisan && managerNotifEnabledFor(currentUser, mgrKey)
          && r.companyId === currentUser.companyId
          && r.userId !== currentUser.id
          && managerCoversWorker(currentUser, (DB.users || []).find(u => u.id === r.userId) || { companyId: r.companyId, branchId: r.branchId });
        // Ilk snapshot: sadece seen isaretle, tekrar bildirim yok (uygulama acilinca spam).
        if ((patron || asManager) && reqTypeOk && r.companyId === currentUser.companyId && status === "pending" && prev == null) {
          if (!initial) showPatronRequestNotification(r);
        }
        if ((patron || asManager) && r.type === "shift_swap" && r.companyId === currentUser.companyId && status === "pending"
          && r.peerStatus === "approved" && (r.patronStatus || "pending") === "pending" && prevPeer !== "approved") {
          if (!initial) {`,
'syncRequestNotifications initial+manager');

// --- A4: persistent delivered-tag dedupe in notifyDeviceNow ---
n(
`    const _ctNotifDedupe = new Map();
    async function notifyDeviceNow(title, body, tag) {
      const tg = String(tag || "");
      if ((tg.startsWith("ct-patron-in-") || tg.startsWith("ct-patron-out-") || tg === "ct-remote-login" || tg.startsWith("ct-req-") || tg.startsWith("ct-task-")) && currentUser?.role !== "patron") return;
      if ((tg.startsWith("ct-myreq-") || tg.startsWith("ct-swap-peer") || tg.startsWith("ct-myshift-") || tg.startsWith("ct-mytask-")) && currentUser?.role !== "calisan") return;
      if (currentUser?.role === "calisan" && !workerNotificationAllowed(currentUser, workerNotificationTagCategory(tg))) return;`,
`    const _ctNotifDedupe = new Map();
    function _notifDeliveredKey() {
      return "ct_notif_delivered_" + (currentUser?.id || "x");
    }
    function _readNotifDelivered() {
      try {
        const arr = JSON.parse(localStorage.getItem(_notifDeliveredKey()) || "[]");
        return new Set(Array.isArray(arr) ? arr.map(String) : []);
      } catch (e) { return new Set(); }
    }
    function _writeNotifDelivered(set) {
      try { localStorage.setItem(_notifDeliveredKey(), JSON.stringify([...set].slice(-250))); } catch (e) {}
    }
    function _managerMayReceiveTag(tg) {
      if (!currentUser || currentUser.role !== "calisan") return false;
      const t = String(tg || "");
      if (t.startsWith("ct-mgr-") || t.startsWith("ct-clock-")) return true;
      if (t.startsWith("ct-req-") || t.startsWith("ct-req-peerok-")) {
        // avans / izin / saat / takas: ilgili yonetici tercihi
        return managerNotifEnabledFor(currentUser, "requests")
          || managerNotifEnabledFor(currentUser, "advances")
          || managerNotifEnabledFor(currentUser, "shifts");
      }
      if (t.startsWith("ct-task-")) return managerNotifEnabledFor(currentUser, "tasks");
      if (t.startsWith("ct-patron-in-") || t.startsWith("ct-patron-out-") || t.startsWith("ct-mgr-clock-")) {
        return managerNotifEnabledFor(currentUser, "attendance");
      }
      return false;
    }
    async function notifyDeviceNow(title, body, tag) {
      const tg = String(tag || "");
      const isPatronAlert = tg.startsWith("ct-patron-in-") || tg.startsWith("ct-patron-out-") || tg === "ct-remote-login" || tg.startsWith("ct-req-") || tg.startsWith("ct-task-");
      if (isPatronAlert && currentUser?.role !== "patron" && !_managerMayReceiveTag(tg)) return;
      if ((tg.startsWith("ct-myreq-") || tg.startsWith("ct-swap-peer") || tg.startsWith("ct-myshift-") || tg.startsWith("ct-mytask-")) && currentUser?.role !== "calisan") return;
      if (currentUser?.role === "calisan" && !workerNotificationAllowed(currentUser, workerNotificationTagCategory(tg)) && !_managerMayReceiveTag(tg)) return;`,
'notifyDeviceNow manager gate + delivered helpers');

// Insert persistent delivered check after in-memory dedupe set
n(
`      _ctNotifDedupe.set(tagStr, now);
      if (family) _ctNotifDedupe.set(family, now);
      try { updateReqNotifDot(); } catch (e) {}`,
`      _ctNotifDedupe.set(tagStr, now);
      if (family) _ctNotifDedupe.set(family, now);
      try {
        const delivered = _readNotifDelivered();
        if (delivered.has(tagStr) || (family && delivered.has(family))) return;
        delivered.add(tagStr);
        if (family) delivered.add(family);
        _writeNotifDelivered(delivered);
      } catch (e) {}
      try { updateReqNotifDot(); } catch (e) {}`,
'persistent delivered tags');

// --- B1: managerCoversWorker + attendance default true ---
// attendance def + managerCoversWorker via regex-friendly small replace
(function(){
  const needle = 'attendance: { perm: "employees", label:';
  const i = s.indexOf(needle);
  if (i < 0) { console.error('FAIL: attendance MANAGER_NOTIF_TYPES'); process.exit(1); }
  const j = s.indexOf('def: false },', i);
  if (j < 0 || j - i > 200) { console.error('FAIL: attendance def false'); process.exit(1); }
  // replace perm and def for attendance entry only within this object occurrence
  const endObj = s.indexOf('};', i);
  let block = s.slice(i, endObj);
  if (!block.includes('def: false')) { console.error('FAIL: expected def false in attendance'); process.exit(1); }
  block = block.replace('perm: "employees"', 'perm: ["employees", "today"]');
  block = block.replace('def: false', 'def: true');
  s = s.slice(0, i) + block + s.slice(endObj);
  const insertAt = s.indexOf('};', i) + 2;
  const helper = `\n    /** Yonetici bu personeli kapsar mi? Sube listesi yoksa tum sirket; personelde sube yoksa dahil. */\n    function managerCoversWorker(mgr, worker) {\n      if (!mgr || !worker) return true;\n      if (mgr.companyId && worker.companyId && mgr.companyId !== worker.companyId) return false;\n      const allowed = mgr.managerBranchIds || mgr.managedBranchIds;\n      if (!Array.isArray(allowed) || !allowed.length) return true;\n      const wb = typeof normalizeUserBranchId === "function" ? normalizeUserBranchId(worker) : (worker.branchId || "main");\n      if (!worker.branchId) return true;\n      return allowed.map(String).includes(String(wb)) || allowed.map(String).includes(String(worker.branchId));\n    }`;
  if (s.includes('function managerCoversWorker(')) {
    console.log('OK managerCoversWorker already present');
  } else {
    s = s.slice(0, insertAt) + helper + s.slice(insertAt);
    console.log('OK MANAGER_NOTIF_TYPES + managerCoversWorker');
  }
})();

// --- B2: enqueueManagersNotif branch filter via opts.workerId ---
n(
`    function enqueueManagersNotif(key, title, body, tag, kind, opts) {
      try {
        const o = opts || {};
        const cid = currentUser?.companyId;
        const exclude = new Set([currentUser?.id, ...(o.excludeIds || [])].filter(Boolean).map(String));
        const extra = new Set((o.extraIds || []).filter(Boolean).map(String));
        const recips = (DB.users || []).filter(u => u.companyId === cid && u.role === "calisan" && !u.terminatedAt
          && !exclude.has(String(u.id))
          && managerNotifEnabledFor(u, key));
        if (!recips.length) return Promise.resolve();`,
`    function enqueueManagersNotif(key, title, body, tag, kind, opts) {
      try {
        const o = opts || {};
        const cid = currentUser?.companyId;
        const exclude = new Set([currentUser?.id, ...(o.excludeIds || [])].filter(Boolean).map(String));
        const extra = new Set((o.extraIds || []).filter(Boolean).map(String));
        const about = o.workerId ? (DB.users || []).find(x => x.id === o.workerId) : null;
        const recips = (DB.users || []).filter(u => u.companyId === cid && u.role === "calisan" && !u.terminatedAt
          && !exclude.has(String(u.id))
          && (extra.has(String(u.id)) || managerNotifEnabledFor(u, key))
          && (!about || managerCoversWorker(u, about)));
        if (!recips.length) return Promise.resolve();`,
'enqueueManagersNotif covers worker');

// Pass workerId in clock enqueue
// clock enqueue handled in soft replace below


// enqueueNewStaffRequest pass workerId
n(
`      void enqueuePatronsNotif(n.title, n.body, "ct-req-" + r.id, "request");
      void enqueueManagersNotif(managerNotifKeyForRequest(r), n.title, n.body, "ct-req-" + r.id, "mgr_req", { excludeIds: [r.userId] });`,
`      void enqueuePatronsNotif(n.title, n.body, "ct-req-" + r.id, "request");
      void enqueueManagersNotif(managerNotifKeyForRequest(r), n.title, n.body, "ct-req-" + r.id, "mgr_req", { excludeIds: [r.userId], workerId: r.userId });`,
'request enqueue workerId');

// --- B3: record listeners for managers with attendance ---
n(
`    function _attachRecordAdvListeners(cid) {
      const workerIds = DB.users.filter(u => u.companyId === cid && u.role === "calisan").map(u => u.id);
      const targets = currentUser?.role === "patron" ? workerIds : [currentUser.id].filter(id => id);`,
`    function _attachRecordAdvListeners(cid) {
      const workerIds = DB.users.filter(u => u.companyId === cid && u.role === "calisan").map(u => u.id);
      const mgrWantsAttendance = currentUser?.role === "calisan" && managerNotifEnabledFor(currentUser, "attendance");
      const mgrWantsTasks = currentUser?.role === "calisan" && managerNotifEnabledFor(currentUser, "tasks");
      const targets = currentUser?.role === "patron" || mgrWantsAttendance || mgrWantsTasks
        ? workerIds
        : [currentUser.id].filter(id => id);`,
'attach listeners for managers');

// --- B4: clock notify for managers too ---
// clock notify replaced resiliently below


// Task pending for managers
n(
`    function _maybeNotifyPatronTaskPending(uid, prevData, nextData) {
      if (_tasksNotifBoot || currentUser?.role !== "patron") return;
      const w = DB.users.find(u => u.id === uid);
      if (!w || w.companyId !== currentUser.companyId || !patronNotificationAllowedForWorker(uid)) return;`,
`    function _maybeNotifyPatronTaskPending(uid, prevData, nextData) {
      if (_tasksNotifBoot) return;
      const isPatron = currentUser?.role === "patron";
      const isMgr = currentUser?.role === "calisan" && managerNotifEnabledFor(currentUser, "tasks");
      if (!isPatron && !isMgr) return;
      const w = DB.users.find(u => u.id === uid);
      if (!w || w.companyId !== currentUser.companyId) return;
      if (isPatron && !patronNotificationAllowedForWorker(uid)) return;
      if (isMgr && (!managerCoversWorker(currentUser, w) || uid === currentUser.id)) return;`,
'task pending managers');

n(
`    function _maybeNotifyPatronOneTimeTaskDone(uid, prevData, nextData) {
      if (_tasksNotifBoot || currentUser?.role !== "patron") return;
      const w = DB.users.find(u => u.id === uid);
      if (!w || w.companyId !== currentUser.companyId || !patronNotificationAllowedForWorker(uid)) return;`,
`    function _maybeNotifyPatronOneTimeTaskDone(uid, prevData, nextData) {
      if (_tasksNotifBoot) return;
      const isPatron = currentUser?.role === "patron";
      const isMgr = currentUser?.role === "calisan" && managerNotifEnabledFor(currentUser, "tasks");
      if (!isPatron && !isMgr) return;
      const w = DB.users.find(u => u.id === uid);
      if (!w || w.companyId !== currentUser.companyId) return;
      if (isPatron && !patronNotificationAllowedForWorker(uid)) return;
      if (isMgr && (!managerCoversWorker(currentUser, w) || uid === currentUser.id)) return;`,
'task done managers');


// Resilient clock-notify replace if Turkish glyphs mismatched
if (!s.includes('tagBase + "in-"') && s.includes('function _maybeNotifyPatronClockIn')) {
  const start = s.indexOf('function _maybeNotifyPatronClockIn(uid, incomingData_) {');
  const end = s.indexOf('function _checkPatronRemoteSessionConflict()', start);
  if (start < 0 || end < 0) { console.error('FAIL resilient clock'); process.exit(1); }
  const neu = `function _maybeNotifyPatronClockIn(uid, incomingData_) {
      const isPatron = currentUser?.role === "patron";
      const isMgr = currentUser?.role === "calisan" && managerNotifEnabledFor(currentUser, "attendance");
      if ((!isPatron && !isMgr) || uid === currentUser.id) return;
      if (isPatron && getSettings().notifyPatronOnClockIn === false) return;
      if (isPatron && !patronNotificationAllowedForWorker(uid)) return;
      const w = DB.users.find(u => u.id === uid);
      if (isMgr && !managerCoversWorker(currentUser, w || { companyId: currentUser.companyId })) return;
      if (!_recordNotifBaselined.has(uid)) {
        _recordNotifBaselined.add(uid);
        return;
      }
      const tk = todayKey();
      const prev = DB.records[uid] || {};
      const oldRec = normalizeRec(prev[tk] || {});
      const newRec = normalizeRec((incomingData_ || {})[tk] || {});
      const audible = (s) => s && s.silent !== true;
      const oldStarts = oldRec.shifts.filter(s => s.start && audible(s)).length;
      const newStarts = newRec.shifts.filter(s => s.start && audible(s)).length;
      const oldClosed = oldRec.shifts.filter(s => s.start && s.end && audible(s)).length;
      const newClosed = newRec.shifts.filter(s => s.start && s.end && audible(s)).length;
      const openInc = newStarts > oldStarts;
      const closedInc = newClosed > oldClosed;
      const tagBase = isPatron ? "ct-patron-" : "ct-mgr-clock-";
      if (openInc) {
        const last = newRec.shifts.filter(s => s.start && audible(s)).slice(-1)[0];
        const title = platformNotif("patron_clock_in_title");
        const body = platformNotif("patron_clock_in_body", { name: w?.name || "Calisan", time: last?.start || "?" });
        void notifyDeviceNow(title, body, tagBase + "in-" + uid + "-" + tk + "-" + String(last?.start || ""));
        pushWorkerFeed({ title, body, kind: "clock_in" });
      }
      if (closedInc) {
        const closed = newRec.shifts.filter(s => s.start && s.end && audible(s));
        const last = closed[closed.length - 1];
        const title = platformNotif("patron_clock_out_title");
        const body = platformNotif("patron_clock_out_body", { name: w?.name || "Calisan", time: last?.end || "?" });
        void notifyDeviceNow(title, body, tagBase + "out-" + uid + "-" + tk + "-" + String(last?.end || ""));
        pushWorkerFeed({ title, body, kind: "clock_out" });
      }
    }

    `;
  s = s.slice(0, start) + neu + s.slice(end);
  console.log('OK resilient clock notify');
}

// Soften clock enqueue Turkish name fallbacks: do smaller ASCII-only replace
if (!s.includes('workerId: currentUser.id });\n    }\n    /** Yonetici bildirimi') && s.includes('void enqueueManagersNotif("attendance", title, body, "ct-clock-" + tag.slice(3), "mgr_clock");')) {
  s = s.replace(
    'void enqueueManagersNotif("attendance", title, body, "ct-clock-" + tag.slice(3), "mgr_clock");',
    'void enqueueManagersNotif("attendance", title, body, "ct-clock-" + tag.slice(3), "mgr_clock", { workerId: currentUser.id });'
  );
  // second occurrence in enqueueManagerClockNotif
  s = s.replace(
    'void enqueueManagersNotif("attendance", title, body, "ct-clock-" + dir + "-" + currentUser.id + "-" + todayKey() + "-" + String(time || ""), "mgr_clock");',
    'void enqueueManagersNotif("attendance", title, body, "ct-clock-" + dir + "-" + currentUser.id + "-" + todayKey() + "-" + String(time || ""), "mgr_clock", { workerId: currentUser.id });'
  );
  console.log('OK clock enqueue workerId soft');
}

fs.writeFileSync(p, s);
console.log('DONE client delta', s.length);
