# LP_LIVE_PLAN_V1: giriş yapmış personelin vardiyası değişince plan bitişi güncel plandan alınır.
# Kullanım: python patch-live-plan-v1.py public/index.html
import sys, io
p = sys.argv[1]
s = io.open(p, encoding="utf-8", newline="").read()
if "LP_LIVE_PLAN_V1" in s:
    print("LP_LIVE_PLAN_V1 zaten var"); sys.exit(0)
crlf = "\r\n" in s
if crlf: s = s.replace("\r\n", "\n")

def rep(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:80])
    s = s.replace(old, new)

def cut(start, end, new):
    """start'tan end'e kadar (end hariç) olan bölümü değiştirir."""
    global s
    assert s.count(start) == 1, (s.count(start), start[:80])
    i = s.index(start); j = s.index(end, i)
    s = s[:i] + new + s[j:]

# 1) Tek kaynak: açık vardiyanın plan bitişi
cut("    /** Açık vardiyanın planlanan bitiş zamanı (ms).", "    function fmtCountdownLeft(ms) {", r'''    /* LP_LIVE_PLAN_V1 */
    function dayTimeMs(dateKey, hhmm) {
      const p = parseKey(dateKey);
      const [h, m] = String(hhmm || "").split(":").map(Number);
      return new Date(p.year, p.month, p.day, h || 0, m || 0, 0, 0).getTime();
    }
    /**
     * Açık vardiyanın güncel plan bitişi. Girişte kayda yazılan bitiş, vardiya sonradan değiştirilince eskir;
     * bu yüzden önce günün geçerli planına bakılır. Plan yoksa ya da girişten önce bitiyorsa kayıttaki değer kalır.
     */
    function liveShiftPlan(uid, dateKey, shift) {
      const sh = shift || {};
      const saved = { planEnd: sh.planEnd || "", planEndAt: Number(sh.planEndAt) || 0, planName: sh.planName || "" };
      try {
        const tpl = getEffectiveShiftTemplate(dateKey, uid);
        if (!tpl || !tpl.startTime || !tpl.endTime) return saved;
        let ms = dayTimeMs(dateKey, tpl.endTime);
        if (String(tpl.endTime) <= String(tpl.startTime)) {
          const d = new Date(ms); d.setDate(d.getDate() + 1); ms = d.getTime();
        }
        if (!Number.isFinite(ms)) return saved;
        if (saved.planEndAt && sh.start && ms <= dayTimeMs(dateKey, sh.start)) return saved;
        return { planEnd: tpl.endTime, planEndAt: ms, planName: String(tpl.name || "").slice(0, 40) };
      } catch (e) { return saved; }
    }
    /** Açık vardiyanın planlanan bitiş zamanı (ms). */
    function liveShiftPlanEndAt(uid, dateKey, shift) {
      return liveShiftPlan(uid, dateKey, shift).planEndAt;
    }
    /**
     * Plan değişince içerideki personelin kaydındaki plan bitişini de günceller; sunucudaki
     * "vardiyan bitti" hatırlatması ve otomatik çıkış bu alanı kullanır. Değişen kayıtları döndürür.
     */
    function refreshOpenShiftPlans() {
      const changed = [];
      if (!currentUser || !canManageCompanyShifts()) return changed;
      (getWorkers() || []).forEach(w => {
        const open = w && !w.terminatedAt ? findOpenShiftForUser(w.id) : null;
        if (!open) return;
        const plan = liveShiftPlan(w.id, open.dateKey, open.shift);
        const saved = Number(open.shift.planEndAt) || 0;
        if (!plan.planEndAt || plan.planEndAt === saved) return;
        // Girişte bilinçli olarak yazılmamış geçmiş bitişi sonradan ekleme
        if (!saved && plan.planEndAt <= Date.now()) return;
        const shifts = open.rec.shifts.map((s, i) => (i === open.idx ? { ...s, ...plan } : s));
        DB.records[w.id][open.dateKey] = { ...open.rec, shifts };
        changed.push({ uid: w.id, dateKey: open.dateKey, start: open.shift.start, plan });
      });
      return changed;
    }
    /** Yalnızca plan alanlarını yazar; bu sırada yapılan çıkış ya da başka kayıt ezilmez. */
    async function saveOpenShiftPlan({ uid, dateKey, start, plan }) {
      const ref = _firestore.collection("records").doc(uid);
      await _firestore.runTransaction(async tx => {
        const snap = await tx.get(ref);
        const day = snap.exists ? (snap.data().data_ || {})[dateKey] : null;
        if (!day) return;
        const rec = normalizeRec(day);
        const i = rec.shifts.findIndex(s => s && s.start === start && !s.end);
        if (i < 0) return;
        const shifts = rec.shifts.map((s, j) => (j === i ? { ...s, ...plan } : s));
        tx.update(ref, new firebase.firestore.FieldPath("data_", dateKey), { ...rec, shifts });
      });
    }
''')

# 2) Bugün panosu aynı kaynağı kullansın
cut("        let planEndAt = Number(sh.planEndAt) || 0;\n        if (!planEndAt && tpl", "        const sinceH = shiftHours(sh.start, nowHM);",
    "        const { planEnd, planEndAt } = liveShiftPlan(w.id, open.dateKey || today, sh);\n")
rep('(sh.planEnd || tpl?.endTime || "") + " · +"', '(planEnd || "") + " · +"')

# 3) Plan kaydedilince açık vardiyaları güncelle
rep('''    async function saveSettings() {
      localCacheSave();
      try {
        const comp = getCompany();
        if (comp) await fsSetDoc("companies", comp.id, comp);
      } catch(e) {}
''', '''    async function saveSettings() {
      let openPlans = [];
      try { openPlans = refreshOpenShiftPlans(); } catch (e) { console.warn("refreshOpenShiftPlans:", e); }
      localCacheSave();
      try {
        const comp = getCompany();
        if (comp) await fsSetDoc("companies", comp.id, comp);
        await Promise.all(openPlans.map(saveOpenShiftPlan));
      } catch(e) { if (openPlans.length) console.warn("saveSettings:", e); }
''')
if crlf: s = s.replace("\n", "\r\n")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("LP_LIVE_PLAN_V1 eklendi")
