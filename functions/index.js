/**
 * Cloud Functions — arka plan FCM (sistem bildirim çubuğu)
 *
 * Tek kaynak ilkesi: patron/yönetici → personel bildirimleri yalnızca buradan FCM ile gider.
 * - Her bildirim için `pushSent/{anahtar}` kaydı create() ile alınır: tetik yeniden denense de
 *   veya aynı olay iki yoldan (trayNotifs + requests) gelse de kişi başına tek gönderim olur.
 * - Bildirimde android.notification.tag = istemcideki etiket: cihazda aynı etiket tek kart.
 * - Kullanıcının tüm cihaz jetonları (fcmTokens + eski fcmToken) kullanılır; ölü jetonlar silinir.
 *
 * Tetikler:
 * - records/{workerId}: giriş/çıkış (patron + yetkili yöneticiler) ve vardiya bitişi izleme kaydı
 * - trayNotifs/{id}: istemcinin kuyruğa yazdığı personel bildirimleri (vardiya, görev, talep sonucu)
 * - requests/{id}: yeni talep (patronlara), onay/red (personele), fazla mesai kararı
 * - users/{uid}: aynı cihaz jetonu başka kullanıcıda kalmışsa temizle
 * - shiftEndWatch (5 dk): vardiya bitti → personele hatırlatma → patrona fazla mesai sorusu → otomatik çıkış
 *
 * Gereksinim: Blaze planı, FCM etkin Firebase projesi, Android'de google-services.json
 */

const { setGlobalOptions } = require("firebase-functions/v2");
const { onDocumentWritten } = require("firebase-functions/v2/firestore");
const { onSchedule } = require("firebase-functions/v2/scheduler");
const admin = require("firebase-admin");

admin.initializeApp();
// Firestore tetikleyicileri: fonksiyon bölgesi, Firestore konumu ile uyumlu olmalı.
setGlobalOptions({ region: "us-central1", maxInstances: 20 });

const db = () => admin.firestore();
const FV = () => admin.firestore.FieldValue;

/** Android bildirim kanalı (özel ses: res/raw/lperson_notify). Eski APK'da kanal yoksa manifest varsayılanı kullanılır. */
const NOTIF_CHANNEL = "lp_alert_v2";
const NOTIF_SOUND = "lperson_notify";
const DEAD_TOKEN_CODES = new Set([
  "messaging/registration-token-not-registered",
  "messaging/invalid-registration-token",
  "messaging/invalid-argument",
]);

function istanbulDateKey(d) {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Europe/Istanbul",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(d || new Date());
  const y = parts.find((p) => p.type === "year").value;
  const m = parts.find((p) => p.type === "month").value;
  const dd = parts.find((p) => p.type === "day").value;
  return `${y}-${m}-${dd}`;
}
function istanbulTodayKey() {
  return istanbulDateKey(new Date());
}
function istanbulHHMM(ms) {
  return new Intl.DateTimeFormat("tr-TR", { timeZone: "Europe/Istanbul", hour: "2-digit", minute: "2-digit", hour12: false })
    .format(new Date(ms)).replace(/\./g, ":");
}

function normalizeRec(r) {
  if (!r) return { shifts: [], note: "", leaveType: null };
  if (r.shifts) return { leaveType: null, note: "", ...r };
  const shifts = [];
  if (r.start || r.end) shifts.push({ start: r.start || "", end: r.end || "" });
  return { shifts, note: r.note || "", leaveType: r.leaveType || null };
}

function shiftStats(rec) {
  const s = normalizeRec(rec).shifts.filter((x) => x && x.silent !== true);
  return {
    withStart: s.filter((x) => x.start).length,
    closed: s.filter((x) => x.start && x.end).length,
  };
}

function stringifyData(obj) {
  if (!obj || typeof obj !== "object") return {};
  const out = {};
  for (const k of Object.keys(obj)) {
    if (obj[k] == null) continue;
    out[k] = typeof obj[k] === "string" ? obj[k] : JSON.stringify(obj[k]);
  }
  return out;
}

async function getUser(workerId) {
  if (!workerId) return null;
  const doc = await db().doc(`users/${workerId}`).get();
  if (!doc.exists) return null;
  return { id: workerId, ...doc.data() };
}

function userTokens(u) {
  const out = new Set();
  if (!u) return [];
  if (u.fcmToken && typeof u.fcmToken === "string") out.add(u.fcmToken.trim());
  if (Array.isArray(u.fcmTokens)) u.fcmTokens.forEach((t) => { if (t && typeof t === "string") out.add(t.trim()); });
  return [...out].filter(Boolean);
}

async function companyAllowsPatronClockNotify(companyId) {
  const doc = await db().doc(`companies/${companyId}`).get();
  if (!doc.exists) return true;
  const s = doc.data().settings || {};
  return s.notifyPatronOnClockIn !== false;
}

async function companyUsers(companyId) {
  const qs = await db().collection("users").where("companyId", "==", companyId).get();
  return qs.docs.map((d) => ({ id: d.id, ...d.data() }));
}

async function collectPatronRecipients(companyId, users) {
  const list = users || (await companyUsers(companyId));
  return list.filter((u) => u.role === "patron" && !u.terminatedAt).map((u) => ({ id: u.id, tokens: userTokens(u) }));
}

// Yönetici yetkili personel (istemcideki managerNotifEnabledFor ile aynı kural)
const MGR_NOTIF_TYPES = {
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
async function collectManagerRecipients(companyId, key, excludeIds, workerId, users) {
  const ex = new Set((excludeIds || []).filter(Boolean).map(String));
  const list = users || (await companyUsers(companyId));
  const worker = workerId ? list.find((u) => u.id === workerId) || (await getUser(workerId)) : null;
  return list
    .filter((u) => !ex.has(String(u.id)) && managerNotifEnabledFor(u, key) && (!worker || managerCoversWorker(u, worker)))
    .map((u) => ({ id: u.id, tokens: userTokens(u) }));
}

function mergeRecipients(...lists) {
  const map = new Map();
  lists.flat().forEach((r) => {
    if (!r || !r.id) return;
    const prev = map.get(r.id);
    if (prev) r.tokens.forEach((t) => { if (!prev.tokens.includes(t)) prev.tokens.push(t); });
    else map.set(r.id, { id: r.id, tokens: [...(r.tokens || [])] });
  });
  return [...map.values()];
}

function pushKeyId(key) {
  return String(key || "").replace(/[\/\s#?\[\]]/g, "_").slice(0, 700);
}

/** Kişi başına tek gönderim: ilk create() kazanır, tekrar denemeler sessizce atlanır. */
async function claimPush(key) {
  if (!key) return true;
  try {
    await db().collection("pushSent").doc(pushKeyId(key)).create({
      at: FV().serverTimestamp(),
      expireAt: admin.firestore.Timestamp.fromMillis(Date.now() + 7 * 86400000),
    });
    return true;
  } catch (e) {
    if (e && (e.code === 6 || /ALREADY_EXISTS/i.test(String(e.message || "")))) return false;
    console.warn("claimPush", key, e.message);
    return true; // dedupe deposu çalışmıyorsa bildirimi kaçırmaktansa gönder
  }
}

async function pruneDeadTokens(userId, dead) {
  if (!userId || !dead.length) return;
  try {
    const ref = db().doc(`users/${userId}`);
    const snap = await ref.get();
    if (!snap.exists) return;
    const u = snap.data() || {};
    const patch = { fcmTokens: FV().arrayRemove(...dead) };
    if (u.fcmToken && dead.includes(u.fcmToken)) patch.fcmToken = FV().delete();
    await ref.set(patch, { merge: true });
    console.log("pruned dead tokens", userId, dead.length);
  } catch (e) {
    console.warn("pruneDeadTokens", userId, e.message);
  }
}

function buildMessage({ title, body, data, tag }) {
  const notification = {
    title: String(title || "").slice(0, 200),
    body: String(body || "").slice(0, 400),
  };
  const androidNotif = { channelId: NOTIF_CHANNEL, sound: NOTIF_SOUND, defaultVibrateTimings: true };
  if (tag) androidNotif.tag = String(tag).slice(0, 200);
  return {
    notification,
    data: stringifyData({ ...(data || {}), tag: tag || "" }),
    android: { priority: "high", ttl: 6 * 3600 * 1000, notification: androidNotif },
  };
}

async function sendToTokens(userId, tokens, payload) {
  const unique = [...new Set(tokens || [])].filter(Boolean);
  if (!unique.length) return { sent: 0 };
  const msg = buildMessage(payload);
  let sent = 0;
  const dead = [];
  for (let i = 0; i < unique.length; i += 500) {
    const chunk = unique.slice(i, i + 500);
    try {
      const res = await admin.messaging().sendEachForMulticast({ tokens: chunk, ...msg });
      sent += res.successCount;
      res.responses.forEach((r, ix) => {
        if (r.success) return;
        const code = r.error?.code || "";
        if (DEAD_TOKEN_CODES.has(code)) dead.push(chunk[ix]);
        else console.warn("push fail", userId, code || r.error?.message);
      });
    } catch (e) {
      console.warn("sendEachForMulticast", e.message);
    }
  }
  if (dead.length) await pruneDeadTokens(userId, dead);
  return { sent };
}

/** Uygulama içi Bildirimler (recentShiftNotifs) için kategori. */
function inboxKindForPush(data) {
  const ct = String((data && data.ct) || "");
  const rt = String((data && data.reqType) || "").toLowerCase();
  const known = ["clock_in", "clock_out", "shift_plan", "request_adv", "request_leave", "request_hour", "request_shift_swap", "request_overtime", "request_help", "task"];
  if (known.includes(ct)) return ct;
  if (ct === "request_new" || ct === "request_resolved") {
    if (rt === "adv") return "request_adv";
    if (rt === "leave") return "request_leave";
    if (rt === "overtime") return "request_overtime";
    if (rt === "shift_swap") return "request_shift_swap";
    if (rt === "help_visit") return "request_help";
    return "request_hour";
  }
  return "shift_plan";
}

/**
 * Sunucudan gönderilen her bildirimi kullanıcının kalıcı gelen kutusuna yaz.
 * Cihaz kapalıyken / FCM jetonsuzken de uygulama içi Bildirimler sayfasında görünür.
 */
async function pushInboxEntry(userId, payload) {
  const tag = String((payload && payload.tag) || "");
  const title = String((payload && payload.title) || "");
  const body = String((payload && payload.body) || "");
  if (!userId || !title || !body) return;
  const entry = {
    id: tag || ("srv-" + Date.now() + "-" + Math.random().toString(36).slice(2, 8)),
    title,
    body,
    tag,
    kind: inboxKindForPush(payload && payload.data),
    t: Date.now(),
  };
  try {
    await db().doc(`users/${userId}`).set({ recentShiftNotifs: FV().arrayUnion(entry) }, { merge: true });
  } catch (e) {
    console.warn("pushInboxEntry", userId, e.message);
  }
}

/**
 * Alıcı listesine gönder. dedupeKey verilirse her kişi için `${dedupeKey}|${uid}` bir kez gönderilir.
 */
async function notifyRecipients(recipients, payload, dedupeKey) {
  let total = 0;
  for (const r of recipients || []) {
    if (!r || !r.id) continue;
    if (dedupeKey && !(await claimPush(`${dedupeKey}|${r.id}`))) continue;
    await pushInboxEntry(r.id, payload);
    if (!r.tokens || !r.tokens.length) {
      console.warn("FCM jetonu yok", r.id, payload.title);
      continue;
    }
    const res = await sendToTokens(r.id, r.tokens, payload);
    total += res.sent;
  }
  return total;
}

async function notifyUser(userId, payload, dedupeKey) {
  const u = await getUser(userId);
  if (!u) return 0;
  return notifyRecipients([{ id: userId, tokens: userTokens(u) }], payload, dedupeKey);
}

// ── Giriş / çıkış + vardiya bitişi izleme kaydı ──
exports.onRecordWritePush = onDocumentWritten("records/{workerId}", async (event) => {
  const workerId = event.params.workerId;
  const before = event.data.before.exists ? event.data.before.data() : {};
  const after = event.data.after.exists ? event.data.after.data() : {};
  const dataBefore = before.data_ || {};
  const dataAfter = after.data_ || {};

  const worker = await getUser(workerId);
  if (!worker || worker.role !== "calisan" || !worker.companyId) return;

  try { await syncShiftWatch(worker, dataAfter); } catch (e) { console.warn("syncShiftWatch", e.message); }

  const eventTime = new Date(event.time);
  const dayKeys = [istanbulDateKey(eventTime), istanbulDateKey(new Date(eventTime.getTime() - 86400000))];
  const changes = dayKeys.map(dateKey => {
    const statB = shiftStats(dataBefore[dateKey]);
    const statA = shiftStats(dataAfter[dateKey]);
    return { dateKey, openInc: statA.withStart > statB.withStart, closedInc: statA.closed > statB.closed };
  }).filter(change => change.openInc || change.closedInc);
  if (!changes.length) return;

  const users = await companyUsers(worker.companyId);
  const ok = await companyAllowsPatronClockNotify(worker.companyId);
  const recipients = mergeRecipients(
    ok && worker.patronNotificationsEnabled !== false ? await collectPatronRecipients(worker.companyId, users) : [],
    await collectManagerRecipients(worker.companyId, "attendance", [workerId], workerId, users)
  );
  if (!recipients.length) return;
  const name = worker.name || "Çalışan";

  for (const { dateKey, openInc, closedInc } of changes) {
    if (openInc) {
      const last = normalizeRec(dataAfter[dateKey]).shifts.filter((x) => x.start && x.silent !== true).pop();
      const t = last?.start || "?";
      await notifyRecipients(recipients, {
        title: "İşyeri · Giriş",
        body: `${name} giriş yaptı — ${t}`,
        tag: `ct-patron-in-${workerId}-${dateKey}-${t}`,
        data: { ct: "clock_in", workerId, companyId: worker.companyId, dateKey },
      }, `ct-patron-in-${workerId}-${dateKey}-${t}`);
    }

    if (closedInc) {
      const closed = normalizeRec(dataAfter[dateKey]).shifts.filter((x) => x.start && x.end && x.silent !== true);
      const last = closed[closed.length - 1];
      const t = last?.end || "?";
      const auto = last && last.autoOut ? " (otomatik)" : "";
      await notifyRecipients(recipients, {
        title: "İşyeri · Çıkış",
        body: `${name} çıkış yaptı — ${t}${auto}`,
        tag: `ct-patron-out-${workerId}-${dateKey}-${t}`,
        data: { ct: "clock_out", workerId, companyId: worker.companyId, dateKey },
      }, `ct-patron-out-${workerId}-${dateKey}-${t}`);
    }
  }
});

/** Vardiya planı / tray kuyruğu → personel FCM (uygulama kapalıyken anlık) */
exports.onTrayNotifCreatePush = onDocumentWritten("trayNotifs/{notifId}", async (event) => {
  if (!event.data.after.exists) return;
  if (event.data.before.exists) return; // yalnızca yeni
  const after = event.data.after.data() || {};
  const userId = after.userId;
  if (!userId) return;
  const title = after.title || "Bildirim";
  const body = after.body || "";
  if (!body) return;
  const tag = String(after.tag || `ct-tray-${event.params.notifId}`).replace(/^ct-mgr-req-/, "ct-req-");
  await notifyUser(userId, {
    title,
    body,
    tag,
    data: { ct: after.kind || "shift_plan", notifId: event.params.notifId, userId: String(userId) },
  }, after.tag ? tag : `tray-${event.params.notifId}`);
});

function fmtMoneyTr(n) {
  return Number(n || 0).toLocaleString("tr-TR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

exports.onRequestWritePush = onDocumentWritten("requests/{requestId}", async (event) => {
  const requestId = event.params.requestId;
  const beforeSnap = event.data.before;
  const afterSnap = event.data.after;
  if (!afterSnap.exists) return;

  const before = beforeSnap.exists ? beforeSnap.data() : null;
  const after = afterSnap.data();
  const companyId = after.companyId;
  if (!companyId) return;

  // 1.1.43: şirket bildirim ayarları (Ayarlar → Bildirim Ayarları)
  const notifOff = ((await companySettings(companyId)).notifOff) || {};
  // Yeni talep → patronlar + yetkili yöneticiler (istemcinin trayNotifs kaydıyla aynı anahtar: tek bildirim)
  if (!before && after.status === "pending" && (after.type === "hour" || after.type === "adv" || after.type === "leave")) {
    if (notifOff.patronRequests === true) return;
    const users = await companyUsers(companyId);
    const mgrKey = after.type === "adv" ? "advances" : "requests";
    const recipients = mergeRecipients(
      await collectPatronRecipients(companyId, users),
      await collectManagerRecipients(companyId, mgrKey, [after.userId], after.userId, users)
    );
    const worker = users.find((u) => u.id === after.userId) || {};
    const wname = worker.name || "Çalışan";
    let title = "Yeni Talep";
    let body = "";
    if (after.type === "adv") {
      const cur = (await db().doc(`companies/${companyId}`).get()).data()?.settings?.currency || "₺";
      title = "Avans Talebi";
      body = `${wname} — ${cur}${fmtMoneyTr(after.amount)}`;
      if (after.desc) body += "\n" + String(after.desc).slice(0, 120);
    } else if (after.type === "leave") {
      title = after.isHourlyLeave ? "Saatlik İzin Talebi" : "İzin Talebi";
      body = after.isHourlyLeave
        ? `${wname} — ${after.startDate || "?"} ${after.startTime || ""}–${after.endTime || ""}`
        : `${wname} — ${after.startDate || "?"} → ${after.endDate || "?"}`;
      if (after.note) body += "\n" + String(after.note).slice(0, 120);
    } else {
      title = "Saat Düzeltme Talebi";
      body = `${wname} — ${after.dateKey || "Tarih ?"}`;
      if (after.note) body += "\n" + String(after.note).slice(0, 120);
    }
    await notifyRecipients(recipients, {
      title,
      body,
      tag: "ct-req-" + requestId,
      data: { ct: "request_new", requestId, companyId, userId: after.userId || "", reqType: after.type || "" },
    }, "ct-req-" + requestId);
    return;
  }

  // Yardıma geldim: onay gerekmez, patrona bilgi
  if (!before && after.type === "help_visit") {
    if (notifOff.patronRequests === true) return;
    const users = await companyUsers(companyId);
    const recipients = mergeRecipients(
      await collectPatronRecipients(companyId, users),
      await collectManagerRecipients(companyId, "requests", [after.userId], after.userId, users)
    );
    const worker = users.find((u) => u.id === after.userId) || {};
    await notifyRecipients(recipients, {
      title: "Yardım kaydı",
      body: `${worker.name || "Çalışan"} vardiya dışında yardıma geldi${after.startTime || after.time ? " (" + (after.startTime || after.time) + ")" : ""}.`,
      tag: "ct-req-" + requestId,
      data: { ct: "request_new", requestId, companyId, userId: after.userId || "", reqType: "help_visit" },
    }, "ct-req-" + requestId);
    return;
  }

  // Yeni vardiya takası → yetkili yöneticiler
  if (!before && after.status === "pending" && after.type === "shift_swap") {
    const recipients = await collectManagerRecipients(companyId, "shifts", [after.userId, after.peerId], after.userId);
    if (!recipients.length) return;
    const worker = (await getUser(after.userId)) || {};
    await notifyRecipients(recipients, {
      title: "Vardiya Takas Talebi",
      body: `${worker.name || "Çalışan"} - ${after.myDateKey || "?"}`,
      tag: "ct-req-" + requestId,
      data: { ct: "request_new", requestId, companyId, userId: after.userId || "", reqType: "shift_swap" },
    }, "ct-req-" + requestId);
    return;
  }

  // Fazla mesai kararı
  if (after.type === "overtime" && before && before.status === "pending" && after.status !== "pending") {
    await resolveOvertimeDecision(requestId, after);
    return;
  }

  // Onay / red → çalışan
  if (
    before &&
    before.status === "pending" &&
    (after.status === "approved" || after.status === "rejected") &&
    after.type !== "overtime"
  ) {
    if (notifOff.workerRequests === true) return;
    const u = await getUser(after.userId);
    const approved = after.status === "approved";
    const verdict = approved ? "onaylandı" : "reddedildi";
    const uName = u?.name || "Personel";
    let title = "Talep Sonucu";
    let body = `Sayın ${uName}, talebiniz ${verdict}.`;
    if (after.type === "adv") {
      title = "Avans Talebi";
      if (after.amount != null) {
        const comp = await db().doc(`companies/${companyId}`).get();
        const cur = comp.data()?.settings?.currency || "₺";
        body = `Sayın ${uName}, ${cur}${fmtMoneyTr(after.amount)} tutarındaki avans talebiniz ${verdict}.`;
      } else {
        body = `Sayın ${uName}, avans talebiniz ${verdict}.`;
      }
    } else if (after.type === "leave") {
      title = after.isHourlyLeave ? "Saatlik İzin Talebi" : "İzin Talebi";
      if (after.isHourlyLeave) {
        body = `Sayın ${uName}, ${after.startDate || ""} ${after.startTime || ""}–${after.endTime || ""} saatlik izin talebiniz ${verdict}.`;
      } else {
        let days = 1;
        if (after.startDate && after.endDate) {
          const a = new Date(after.startDate + "T12:00:00");
          const b = new Date(after.endDate + "T12:00:00");
          if (!isNaN(a) && !isNaN(b)) days = Math.max(1, Math.round((b - a) / 86400000) + 1);
        }
        body = `Sayın ${uName}, ${days} günlük izin talebiniz ${verdict}.`;
      }
    } else if (after.type === "hour") {
      title = "Saat Düzeltme Talebi";
      body = `Sayın ${uName}, ${after.dateKey || "—"} günü için saat düzeltme talebiniz ${verdict}.`;
    } else if (after.type === "shift_swap") {
      if (after.byPatron && approved) return;
      title = "Vardiya Takası";
      body = `Sayın ${uName}, vardiya takası talebiniz ${verdict}.`;
    } else if (after.type === "help_visit") {
      return; // yardım kaydı onay akışı yok
    }
    const tag = "ct-myreq-" + requestId + "-" + (approved ? "ok" : "no");
    await notifyRecipients([{ id: after.userId, tokens: userTokens(u) }], {
      title,
      body,
      tag,
      data: { ct: "request_resolved", requestId, status: after.status, reqType: after.type || "" },
    }, tag);
  }
});

// ── Aynı cihaz jetonu iki kullanıcıda kalmasın (çıkış yapmadan hesap değişimi) ──
exports.onUserTokenWrite = onDocumentWritten("users/{uid}", async (event) => {
  if (!event.data.after.exists) return;
  const uid = event.params.uid;
  const before = event.data.before.exists ? event.data.before.data() : {};
  const after = event.data.after.data() || {};
  const prev = new Set(userTokens(before));
  const added = userTokens(after).filter((t) => !prev.has(t));
  if (!added.length) return;
  for (const t of added) {
    const hits = new Map();
    const q1 = await db().collection("users").where("fcmTokens", "array-contains", t).get();
    q1.forEach((d) => { if (d.id !== uid) hits.set(d.id, d.data()); });
    const q2 = await db().collection("users").where("fcmToken", "==", t).get();
    q2.forEach((d) => { if (d.id !== uid) hits.set(d.id, d.data()); });
    for (const [otherId, u] of hits) {
      const patch = { fcmTokens: FV().arrayRemove(t) };
      if (u.fcmToken === t) patch.fcmToken = FV().delete();
      try { await db().doc(`users/${otherId}`).set(patch, { merge: true }); } catch (e) { console.warn("token move", e.message); }
    }
  }
});

// ── Vardiya bitişi / fazla mesai ──
// İstemci girişte vardiyaya planEndAt (ms) yazar. Açık vardiya varsa shiftWatch/{uid} tutulur.
const OT_REMIND_AFTER_MIN = 2;     // vardiya bitişinden sonra personele hatırlatma (varsayılan; settings.shiftEndRemindMin)
const OT_ASK_AFTER_MIN_DEF = 15;   // hatırlatmadan sonra patrona soru
const OT_AUTO_OUT_AFTER_MIN_DEF = 60; // patron yanıtlamazsa otomatik çıkış

function findOpenShift(data_) {
  const keys = Object.keys(data_ || {}).filter((k) => /^\d{4}-\d{2}-\d{2}$/.test(k)).sort().slice(-3).reverse();
  for (const k of keys) {
    const rec = normalizeRec(data_[k]);
    for (let i = rec.shifts.length - 1; i >= 0; i--) {
      const s = rec.shifts[i];
      if (s && s.start && !s.end && s.silent !== true) return { dateKey: k, idx: i, shift: s };
    }
  }
  return null;
}

async function syncShiftWatch(worker, data_) {
  const ref = db().doc(`shiftWatch/${worker.id}`);
  const open = findOpenShift(data_);
  const planEndAt = open ? Number(open.shift.planEndAt) : NaN;
  if (!open || !Number.isFinite(planEndAt) || planEndAt <= 0) {
    const snap = await ref.get();
    if (snap.exists) await ref.delete();
    return;
  }
  const key = `${open.dateKey}#${open.idx}#${open.shift.start}`;
  const snap = await ref.get();
  if (snap.exists && snap.data().key === key && snap.data().planEndAt === planEndAt) return;
  await ref.set({
    key,
    userId: worker.id,
    companyId: worker.companyId,
    dateKey: open.dateKey,
    idx: open.idx,
    start: open.shift.start,
    planEnd: open.shift.planEnd || istanbulHHMM(planEndAt),
    planEndAt,
    shiftName: open.shift.planName || "",
    stage: 0,
    updatedAt: FV().serverTimestamp(),
  });
}

/** Açık vardiyayı planlanan bitişte kapatır (transaction). */
async function autoClockOut(userId, dateKey, idx, start, endHHMM, reason) {
  const ref = db().doc(`records/${userId}`);
  return db().runTransaction(async (tx) => {
    const snap = await tx.get(ref);
    if (!snap.exists) return false;
    const data_ = snap.data().data_ || {};
    const rec = normalizeRec(data_[dateKey]);
    const shifts = [...rec.shifts];
    let i = idx;
    if (!shifts[i] || shifts[i].start !== start) i = shifts.findIndex((s) => s && s.start === start && !s.end);
    if (i < 0 || !shifts[i] || shifts[i].end) return false;
    shifts[i] = { ...shifts[i], end: endHHMM, autoOut: true, autoOutReason: reason || "overtime_denied", autoOutAt: Date.now() };
    tx.update(ref, new admin.firestore.FieldPath("data_", dateKey), { ...rec, shifts });
    return true;
  });
}

async function companySettings(companyId) {
  const doc = await db().doc(`companies/${companyId}`).get();
  return (doc.exists && doc.data().settings) || {};
}

async function resolveOvertimeDecision(requestId, req) {
  const wref = db().doc(`shiftWatch/${req.userId}`);
  const w = await wref.get();
  const approved = req.status === "approved";
  if (approved) {
    if (w.exists && w.data().otRequestId === requestId) await wref.set({ stage: 9, decidedAt: FV().serverTimestamp() }, { merge: true });
    await notifyUser(req.userId, {
      title: "Fazla mesai",
      body: `Fazla mesai yapmana izin verildi. İşin bitince çıkış yapmayı unutma.`,
      tag: `ct-myreq-${requestId}-ok`,
      data: { ct: "request_resolved", requestId, status: req.status, reqType: "overtime" },
    }, `ct-myreq-${requestId}-ok`);
    return;
  }
  const done = await autoClockOut(req.userId, req.dateKey, Number(req.shiftIdx), req.shiftStart, req.planEnd, "overtime_denied");
  if (w.exists && w.data().otRequestId === requestId) await wref.set({ stage: 10, decidedAt: FV().serverTimestamp() }, { merge: true });
  await notifyUser(req.userId, {
    title: "Fazla mesai",
    body: done
      ? `Fazla mesaiye izin verilmedi. Çıkışın ${req.planEnd} olarak otomatik yapıldı.`
      : `Fazla mesaiye izin verilmedi.`,
    tag: `ct-myreq-${requestId}-no`,
    data: { ct: "request_resolved", requestId, status: req.status, reqType: "overtime" },
  }, `ct-myreq-${requestId}-no`);
}

exports.shiftEndWatch = onSchedule({ schedule: "every 5 minutes", timeZone: "Europe/Istanbul", retryCount: 0 }, async () => {
  const now = Date.now();
  // 1.1.43: hatırlatma süresi şirkete göre (en az 1 dk) → sorgu 1 dk ile, ayrıntı aşağıda
  const qs = await db().collection("shiftWatch").where("planEndAt", "<=", now - 60000).get();
  for (const doc of qs.docs) {
    const w = doc.data() || {};
    try {
      const uid = w.userId || doc.id;
      if (w.stage >= 9) continue;
      const settings = await companySettings(w.companyId);
      if (settings.overtimeWatchOff === true) continue;
      const askAfter = Number(settings.overtimeAskAfterMin) > 0 ? Number(settings.overtimeAskAfterMin) : OT_ASK_AFTER_MIN_DEF;
      const autoAfter = Number(settings.overtimeAutoOutMin) > 0 ? Number(settings.overtimeAutoOutMin) : OT_AUTO_OUT_AFTER_MIN_DEF;
      const remindAfter = Number(settings.shiftEndRemindMin) > 0 ? Math.min(120, Number(settings.shiftEndRemindMin)) : OT_REMIND_AFTER_MIN;
      const remindOff = settings.shiftEndRemindOff === true;
      const askOff = settings.overtimeAskOff === true;
      const autoOff = settings.overtimeAutoOutOff === true;
      if (!w.stage && now < Number(w.planEndAt || 0) + remindAfter * 60000) continue;
      // Vardiya hâlâ açık mı? (records doğrulaması)
      const rsnap = await db().doc(`records/${uid}`).get();
      const open = rsnap.exists ? findOpenShift(rsnap.data().data_ || {}) : null;
      if (!open || open.dateKey !== w.dateKey || open.shift.start !== w.start) {
        await doc.ref.delete();
        continue;
      }
      const worker = (await getUser(uid)) || {};
      if (!worker.companyId || worker.terminatedAt) { await doc.ref.delete(); continue; }
      const name = worker.name || "Personel";
      const shiftLbl = w.shiftName ? `${w.shiftName} (${w.planEnd})` : w.planEnd;

      if (!w.stage) {
        if (!remindOff) await notifyUser(uid, {
          title: "Vardiyan bitti",
          body: `Sayın ${name}, ${shiftLbl} vardiyan sona erdi. Çıkış yapmayı unutma.`,
          tag: `ct-myshift-end-${uid}-${w.dateKey}`,
          data: { ct: "shift_end_reminder", dateKey: w.dateKey },
        }, `otrem-${doc.id}-${w.key}`);
        await doc.ref.set({ stage: 1, remindedAt: now }, { merge: true });
        continue;
      }
      if (w.stage === 1 && askOff) {
        // Soru kapalı: otomatik çıkış açıksa (hatırlatma + otomatik çıkış süresi) sonunda çıkış yap; değilse izlemeyi bitir
        if (autoOff) { await doc.ref.set({ stage: 9, decidedAt: FV().serverTimestamp() }, { merge: true }); continue; }
        if (now >= Number(w.remindedAt || now) + autoAfter * 60000) {
          const done = await autoClockOut(uid, w.dateKey, Number(w.idx), w.start, w.planEnd, "no_answer");
          await doc.ref.set({ stage: 10, timeoutAt: now }, { merge: true });
          if (done) {
            await notifyUser(uid, {
              title: "Otomatik çıkış",
              body: `Çıkış yapılmadığı için çıkışın ${w.planEnd} olarak otomatik yapıldı.`,
              tag: `ct-myshift-auto-${uid}-${w.dateKey}`,
              data: { ct: "shift_end_reminder", dateKey: w.dateKey },
            }, `otauto-${doc.id}-${w.key}`);
          }
        }
        continue;
      }
      if (w.stage === 1 && now >= Number(w.remindedAt || now) + askAfter * 60000) {
        const rid = pushKeyId(`ot_${uid}_${w.dateKey}_${w.idx}_${String(w.start).replace(":", "")}`);
        const rref = db().doc(`requests/${rid}`);
        const exists = (await rref.get()).exists;
        if (!exists) {
          await rref.set({
            id: rid,
            type: "overtime",
            status: "pending",
            userId: uid,
            companyId: worker.companyId,
            branchId: worker.branchId || "main",
            dateKey: w.dateKey,
            shiftIdx: w.idx,
            shiftStart: w.start,
            planEnd: w.planEnd,
            planEndAt: w.planEndAt,
            shiftName: w.shiftName || "",
            note: `${shiftLbl} bitti, çıkış yapılmadı`,
            autoOutAt: autoOff ? null : now + autoAfter * 60000,
            createdAt: new Date().toISOString(),
            bySystem: true,
          });
        }
        const users = await companyUsers(worker.companyId);
        const recipients = mergeRecipients(
          await collectPatronRecipients(worker.companyId, users),
          await collectManagerRecipients(worker.companyId, "shifts", [uid], uid, users)
        );
        await notifyRecipients(recipients, {
          title: "Fazla mesai onayı",
          body: `${name} vardiyası ${w.planEnd} saatinde bitti ama çıkış yapmadı. Personelin fazla mesai yapmasına izin verilsin mi?` + (autoOff ? "" : ` (${autoAfter} dk içinde yanıt yoksa çıkışı otomatik yapılır)`),
          tag: "ct-req-" + rid,
          data: { ct: "request_new", requestId: rid, companyId: worker.companyId, userId: uid, reqType: "overtime" },
        }, "ct-req-" + rid);
        await doc.ref.set({ stage: 2, askedAt: now, otRequestId: rid }, { merge: true });
        continue;
      }
      if (w.stage === 2 && !autoOff && now >= Number(w.askedAt || now) + autoAfter * 60000) {
        // Yanıt yok → otomatik çıkışı burada garanti et (tetikleyici gecikse bile).
        const done = await autoClockOut(uid, w.dateKey, Number(w.idx), w.start, w.planEnd, "no_answer");
        const rref = db().doc(`requests/${w.otRequestId}`);
        const rs = await rref.get();
        const reqPending = rs.exists && rs.data().status === "pending";
        if (reqPending) {
          // İstek reddedildi olarak kapanır; istemci/trigger kararı personele bildirir.
          await rref.set({ status: "rejected", resolvedAt: new Date().toISOString(), autoResolved: true, resolveNote: "Süre doldu, yanıt verilmedi" }, { merge: true });
        } else if (!rs.exists && done) {
          await notifyUser(uid, {
            title: "Otomatik çıkış",
            body: `Çıkış yapılmadığı için çıkışın ${w.planEnd} olarak otomatik yapıldı.`,
            tag: `ct-myshift-auto-${uid}-${w.dateKey}`,
            data: { ct: "shift_end_reminder", dateKey: w.dateKey },
          }, `otauto-${doc.id}-${w.key}`);
        }
        await doc.ref.set({ stage: 10, timeoutAt: now }, { merge: true });
      }
    } catch (e) {
      console.warn("shiftEndWatch", doc.id, e.message);
    }
  }
});

// ── Diyanet dini günler (resmi vakit hesaplama sitesi) ──
const https = require("https");
const { onCall, HttpsError } = require("firebase-functions/v2/https");

const TR_MONTHS_DIYANET = {
  OCAK: 1, ŞUBAT: 2, SUBAT: 2, MART: 3, NİSAN: 4, NISAN: 4, MAYIS: 5,
  HAZİRAN: 6, HAZIRAN: 6, TEMMUZ: 7, AĞUSTOS: 8, AGUSTOS: 8, EYLÜL: 9,
  EKİM: 10, EKIM: 10, KASIM: 11, ARALIK: 12,
};

function stripDiyanetHtml(s) {
  return String(s || "")
    .replace(/<[^>]+>/g, " ")
    .replace(/&nbsp;/gi, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function parseDiyanetMonthYear(raw, fallbackYear) {
  const t = stripDiyanetHtml(raw)
    .toUpperCase()
    .replace(/İ/g, "I")
    .replace(/ı/g, "I");
  const m = t.match(/([A-ZÇĞÖŞÜ]+)\s*[-–]?\s*(\d{4})/);
  if (!m) return null;
  const key = m[1]
    .replace(/Ç/g, "C")
    .replace(/Ğ/g, "G")
    .replace(/Ö/g, "O")
    .replace(/Ş/g, "S")
    .replace(/Ü/g, "U");
  const mon = TR_MONTHS_DIYANET[key] || TR_MONTHS_DIYANET[m[1]];
  if (!mon) return null;
  return { month: mon, year: parseInt(m[2], 10) || fallbackYear };
}

function parseDiyanetHolidayHtml(html, wantYear) {
  const rows = [];
  const trRe = /<tr[^>]*>([\s\S]*?)<\/tr>/gi;
  let tr;
  while ((tr = trRe.exec(html)) !== null) {
    const chunk = tr[1];
    const tds = [];
    const tdRe = /<td[^>]*>([\s\S]*?)<\/td>/gi;
    let td;
    while ((td = tdRe.exec(chunk)) !== null) tds.push(stripDiyanetHtml(td[1]));
    if (tds.length < 7) continue;
    const name = tds[6];
    if (!name || /^\.+$/.test(name.replace(/\s/g, ""))) continue;
    const day = parseInt(tds[3], 10);
    const my = parseDiyanetMonthYear(tds[4], wantYear);
    if (!day || !my || my.year !== wantYear) continue;
    const date = `${my.year}-${String(my.month).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
    rows.push({ date, name, kind: "dini" });
  }
  return rows;
}

function httpsGetText(url, timeoutMs = 25000) {
  return new Promise((resolve, reject) => {
    const req = https.get(
      url,
      { headers: { "User-Agent": "Mozilla/5.0 (compatible; LPerson/1.0)" } },
      (res) => {
        if (res.statusCode && res.statusCode >= 400) {
          reject(new Error(`HTTP ${res.statusCode}`));
          return;
        }
        let data = "";
        res.on("data", (c) => (data += c));
        res.on("end", () => resolve(data));
      }
    );
    req.on("error", reject);
    req.setTimeout(timeoutMs, () => {
      req.destroy();
      reject(new Error("timeout"));
    });
  });
}

async function fetchDiyanetHolidayRows(year) {
  const urls = [
    `https://vakithesaplama.diyanet.gov.tr/dinigunler.php?yil=${year}`,
    `https://vakithesaplama.diyanet.gov.tr/icerik.php?icerik=${152 + year - 2025}`,
  ];
  let lastErr = null;
  for (const url of urls) {
    try {
      const html = await httpsGetText(url);
      const rows = parseDiyanetHolidayHtml(html, year);
      if (rows.length >= 5) return rows;
      lastErr = new Error("yetersiz satır");
    } catch (e) {
      lastErr = e;
    }
  }
  throw lastErr || new Error("Diyanet yanıt vermedi");
}

exports.fetchDiyanetHolidays = onCall(async (request) => {
  // Uygulama Firestore kullanıcı/şifre ile giriş yapar; Firebase Auth oturumu yok.
  // Diyanet verisi herkese açık — kimlik doğrulama zorunlu değil.
  const year = parseInt(request.data?.year, 10) || new Date().getFullYear();
  if (!Number.isFinite(year) || year < 2020 || year > 2035) {
    throw new HttpsError("invalid-argument", "Geçersiz yıl.");
  }
  try {
    const rows = await fetchDiyanetHolidayRows(year);
    return { year, rows, fetchedAt: Date.now() };
  } catch (e) {
    console.warn("fetchDiyanetHolidays", year, e?.message || e);
    throw new HttpsError("unavailable", "Diyanet takvimi şu an alınamadı. Biraz sonra tekrar deneyin.");
  }
});

// ── Şifre sıfırlama (OTP / telefon doğrulama / e-posta — yalnızca sunucuda şifre yazılır) ──
const crypto = require("crypto");
const { defineSecret } = require("firebase-functions/params");

const OTP_PEPPER = process.env.OTP_PEPPER || "lperson-reset-v1";

// Brevo (ücretsiz günlük 300 e-posta) — değerler kullanıcı tarafından
// `firebase functions:secrets:set BREVO_API_KEY` / `... RESET_FROM_EMAIL` ile girilir.
const BREVO_API_KEY = defineSecret("BREVO_API_KEY");
const RESET_FROM_EMAIL = defineSecret("RESET_FROM_EMAIL");

function normalizeEmail(raw) {
  return String(raw || "").trim().toLowerCase();
}

function isValidEmail(s) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(String(s || ""));
}

function tsMillis(v) {
  if (!v) return 0;
  if (typeof v === "number") return v;
  if (typeof v.toMillis === "function") return v.toMillis();
  return 0;
}

async function findUserByEmail(email) {
  const qs = await admin.firestore().collection("users").where("email", "==", email).limit(2).get();
  const arr = [];
  qs.forEach((doc) => arr.push({ id: doc.id, data: doc.data() }));
  return arr;
}

function resetEmailHtml(code) {
  return `<!doctype html><html><body style="margin:0;background:#0f1218;padding:24px;font-family:Arial,Helvetica,sans-serif;">
  <div style="max-width:480px;margin:0 auto;background:#171c25;border:1px solid #2a3242;border-radius:14px;padding:28px;color:#e8edf5;">
    <div style="font-size:20px;font-weight:800;color:#f5a623;margin-bottom:6px;">lPerson</div>
    <div style="font-size:15px;font-weight:700;margin-bottom:10px;">Şifre sıfırlama kodu</div>
    <div style="font-size:13px;line-height:1.5;color:#aab4c3;">Şifrenizi sıfırlamak için aşağıdaki kodu uygulamadaki ilgili alana girin. Kod <b>10 dakika</b> geçerlidir.</div>
    <div style="margin:20px 0;padding:16px;background:#0f1218;border:1px solid #2a3242;border-radius:10px;text-align:center;font-size:30px;letter-spacing:8px;font-weight:800;color:#ffffff;">${code}</div>
    <div style="font-size:12px;line-height:1.5;color:#7d8899;">Bu isteği siz yapmadıysanız bu e-postayı yok sayabilirsiniz; şifreniz değişmez.</div>
  </div>
</body></html>`;
}

async function sendResetEmailByBrevo(toEmail, code) {
  let apiKey = "";
  let fromEmail = "";
  try { apiKey = String(BREVO_API_KEY.value() || "").trim(); } catch (e) {}
  try { fromEmail = String(RESET_FROM_EMAIL.value() || "").trim(); } catch (e) {}
  if (!apiKey || !fromEmail) {
    throw new HttpsError("failed-precondition", "E-posta gönderimi yapılandırılmamış (sunucu anahtarı eksik).");
  }
  const resp = await fetch("https://api.brevo.com/v3/smtp/email", {
    method: "POST",
    headers: { "api-key": apiKey, "content-type": "application/json", accept: "application/json" },
    body: JSON.stringify({
      sender: { name: "lPerson", email: fromEmail },
      to: [{ email: toEmail }],
      subject: "lPerson şifre doğrulama kodunuz",
      htmlContent: resetEmailHtml(code),
    }),
  });
  if (!resp.ok) {
    const txt = await resp.text().catch(() => "");
    throw new Error(`brevo ${resp.status}: ${txt.slice(0, 200)}`);
  }
}

async function requestPasswordResetByEmail(email) {
  if (!isValidEmail(email)) {
    throw new HttpsError("invalid-argument", "Geçerli bir e-posta adresi girin.");
  }
  const matches = await findUserByEmail(email);
  if (matches.length === 0) {
    throw new HttpsError("not-found", "Bu e-posta adresine kayıtlı hesap yok. Personel kartınızdaki adresi kontrol edin.");
  }
  if (matches.length > 1) {
    throw new HttpsError("failed-precondition", "Bu e-posta birden fazla hesapta. Yöneticinizle iletişime geçin.");
  }
  const uid = matches[0].id;
  const resetRef = admin.firestore().doc(`passwordResets/${uid}`);
  const existing = await resetRef.get();
  if (existing.exists) {
    const last = tsMillis(existing.data().createdAt);
    if (last && Date.now() - last < 60 * 1000) {
      throw new HttpsError("resource-exhausted", "Kod yeni gönderildi. Lütfen 1 dakika sonra tekrar deneyin.");
    }
  }
  const code = String(100000 + Math.floor(Math.random() * 900000));
  const expiresAt = Date.now() + 10 * 60 * 1000;
  try {
    await sendResetEmailByBrevo(email, code);
  } catch (e) {
    console.warn("sendResetEmailByBrevo:", e?.message || e);
    if (e instanceof HttpsError) throw e;
    const detail = String(e?.message || e).replace(/\s+/g, " ").slice(0, 180);
    throw new HttpsError("unavailable", `Doğrulama e-postası gönderilemedi (${detail}).`);
  }
  await resetRef.set({
    otpHash: otpHash(uid, code),
    expiresAt,
    method: "email",
    email,
    attempts: 0,
    createdAt: admin.firestore.FieldValue.serverTimestamp(),
  });
  return { ok: true, uid, method: "email" };
}

function normalizePhoneDigitsTr(raw) {
  let d = String(raw || "").replace(/\D/g, "");
  if (!d) return "";
  if (d.startsWith("90") && d.length >= 11) d = d.slice(2);
  while (d.length > 10 && d.startsWith("0")) d = d.slice(1);
  if (d.length > 10) d = d.slice(-10);
  return d;
}

function otpHash(uid, code) {
  return crypto.createHash("sha256").update(`${uid}:${String(code).trim()}:${OTP_PEPPER}`).digest("hex");
}

async function findUserByPhoneDigits(phoneDigits) {
  const qs = await admin.firestore().collection("users").get();
  const matches = [];
  qs.forEach((doc) => {
    const ten = normalizePhoneDigitsTr(doc.data().phone);
    if (ten === phoneDigits) matches.push({ id: doc.id, data: doc.data() });
  });
  return matches;
}

exports.requestPasswordReset = onCall({ secrets: [BREVO_API_KEY, RESET_FROM_EMAIL] }, async (request) => {
  const email = normalizeEmail(request.data?.email);
  if (email) return await requestPasswordResetByEmail(email);
  const phoneDigits = normalizePhoneDigitsTr(request.data?.phoneDigits);
  const smsOnly = request.data?.smsOnly === true;
  if (phoneDigits.length !== 10 || phoneDigits[0] !== "5") {
    throw new HttpsError("invalid-argument", "Geçerli Türkiye cep numarası girin.");
  }
  const matches = await findUserByPhoneDigits(phoneDigits);
  if (matches.length === 0) {
    throw new HttpsError("not-found", "Bu numaraya kayıtlı hesap yok.");
  }
  if (matches.length > 1) {
    throw new HttpsError("failed-precondition", "Bu numara birden fazla hesapta.");
  }
  const uid = matches[0].id;
  const user = matches[0].data;
  const expiresAt = Date.now() + 10 * 60 * 1000;
  const code = String(100000 + Math.floor(Math.random() * 900000));

  const resetRef = admin.firestore().doc(`passwordResets/${uid}`);

  if (smsOnly) {
    await resetRef.set({
      expiresAt,
      phoneDigits,
      method: "firebase_phone",
      createdAt: admin.firestore.FieldValue.serverTimestamp(),
    });
    return { ok: true, uid, method: "firebase_phone" };
  }

  // Yalnızca çıkışta kaydedilen resetFcmToken — aktif oturum fcmToken'ına şifre kodu gönderilmez
  const preferAppPush = request.data?.preferAppPush === true;
  const resetToken = user.resetFcmToken ? String(user.resetFcmToken).trim() : "";

  const activeFcm = user.fcmToken ? String(user.fcmToken).trim() : "";
  if (!smsOnly && preferAppPush && activeFcm) {
    return { ok: true, uid, method: "firebase_phone", sessionActive: true };
  }

  if (!smsOnly && preferAppPush && !resetToken) {
    return { ok: true, uid, method: "firebase_phone", noResetToken: true };
  }

  if (!smsOnly && preferAppPush && resetToken) {
    await resetRef.set({
      otpHash: otpHash(uid, code),
      expiresAt,
      phoneDigits,
      method: "fcm",
      createdAt: admin.firestore.FieldValue.serverTimestamp(),
    });
    try {
      await admin.messaging().send({
        token: resetToken,
        notification: {
          title: "lPerson şifre kodu",
          body: `Doğrulama kodunuz: ${code} (10 dk geçerli)`,
        },
        data: { ct: "password_reset", uid },
      });
      return { ok: true, uid, method: "fcm" };
    } catch (e) {
      console.warn("FCM password reset failed", e.message);
      await resetRef.delete().catch(() => {});
      return { ok: true, uid, method: "firebase_phone", noResetToken: true };
    }
  }

  return { ok: true, uid, method: "firebase_phone", noResetToken: true };
});

exports.confirmPasswordResetOtp = onCall(async (request) => {
  const uid = String(request.data?.uid || "").trim();
  const code = String(request.data?.code || "").trim();
  const newPassword = String(request.data?.newPassword || "");
  if (!uid || !code || code.length < 6) {
    throw new HttpsError("invalid-argument", "Geçerli doğrulama kodu girin.");
  }
  if (!newPassword || newPassword.length < 4) {
    throw new HttpsError("invalid-argument", "Şifre en az 4 karakter olmalı.");
  }
  const doc = await admin.firestore().doc(`passwordResets/${uid}`).get();
  if (!doc.exists) {
    throw new HttpsError("failed-precondition", "Önce kod isteyin.");
  }
  const data = doc.data();
  const method = String(data.method || "");
  if (method !== "fcm" && method !== "email") {
    throw new HttpsError("failed-precondition", "SMS doğrulaması gerekli.");
  }
  if (Date.now() > data.expiresAt) {
    throw new HttpsError("deadline-exceeded", "Kodun süresi doldu. Yeni kod isteyin.");
  }
  if (method === "email" && Number(data.attempts || 0) >= 5) {
    await doc.ref.delete().catch(() => {});
    throw new HttpsError("resource-exhausted", "Çok fazla yanlış deneme. Yeni kod isteyin.");
  }
  if (otpHash(uid, code) !== data.otpHash) {
    if (method === "email") {
      await doc.ref.update({ attempts: admin.firestore.FieldValue.increment(1) }).catch(() => {});
    }
    throw new HttpsError("permission-denied", "Kod hatalı.");
  }
  await admin.firestore().doc(`users/${uid}`).update({ password: newPassword });
  await doc.ref.delete();
  return { ok: true };
});

exports.finalizePasswordResetPhone = onCall(async (request) => {
  if (!request.auth?.token?.phone_number) {
    throw new HttpsError("unauthenticated", "Telefon doğrulaması gerekli.");
  }
  const uid = String(request.data?.uid || "").trim();
  const newPassword = String(request.data?.newPassword || "");
  if (!uid || !newPassword || newPassword.length < 4) {
    throw new HttpsError("invalid-argument", "Geçersiz istek.");
  }
  const userDoc = await admin.firestore().doc(`users/${uid}`).get();
  if (!userDoc.exists) {
    throw new HttpsError("not-found", "Kullanıcı bulunamadı.");
  }
  const userTen = normalizePhoneDigitsTr(userDoc.data().phone);
  const authTen = normalizePhoneDigitsTr(request.auth.token.phone_number);
  if (!userTen || userTen !== authTen) {
    throw new HttpsError("permission-denied", "Telefon numarası eşleşmiyor.");
  }
  const resetDoc = await admin.firestore().doc(`passwordResets/${uid}`).get();
  if (!resetDoc.exists || resetDoc.data().method !== "firebase_phone") {
    throw new HttpsError("failed-precondition", "Önce SMS kodu isteyin.");
  }
  if (Date.now() > resetDoc.data().expiresAt) {
    throw new HttpsError("deadline-exceeded", "İşlem süresi doldu.");
  }
  await admin.firestore().doc(`users/${uid}`).update({ password: newPassword });
  await resetDoc.ref.delete();
  return { ok: true };
});
