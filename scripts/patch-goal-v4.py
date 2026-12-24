# LP_GOAL_V4: sabit saat Gizli Köşe'den ayarlanır, saatlik ücret yalnızca orada görünür,
# izinli / vardiyasız günler kalan iş gününe sayılmaz, saatlik izin sabit saatten düşülür.
# Kullanım: python patch-goal-v4.py <index.html>  (LP_GOAL_V3 üzerine, bir kez çalışır)
import sys, pathlib
p = pathlib.Path(sys.argv[1])
raw = p.read_bytes().decode("utf-8")
if "LP_GOAL_V4" in raw:
    sys.exit("LP_GOAL_V4 zaten uygulanmış")
crlf = "\r\n" in raw
s = raw.replace("\r\n", "\n") if crlf else raw

def rep(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:80])
    s = s.replace(old, new)

def cut(start, end, new):
    global s
    assert s.count(start) == 1 and s.count(end) == 1, (start[:60], end[:60])
    a = s.index(start); b = s.index(end, a)
    s = s[:a] + new + s[b:]

# Stil: karttaki seçim satırı kalktı
cut("  /* LP_GOAL_V3 */\n", "  .lp-goal-note { margin-top", "")

# Kalan iş günleri
rep("    /** LP_GOAL_V2: bu ay çalışılabilecek kalan günler", '''    /** LP_GOAL_V4: o gün çalışılmayacak mı? (izin, hafta tatili, takasla boşalan gün, planda vardiya olmayan gün) */
    function lpGoalIsOffDay(worker, key, rec) {
      if (rec.leaveType || rec.swapOff === true) return true;
      if (rec.swapOn === true) return false;
      if (effWeeklyOffOn(worker, key)) return true;
      return !getEffectiveShiftTemplate(key, worker.id) && !!getWorkerFallbackShiftTemplate(worker.id, key);
    }
    /** LP_GOAL_V2: bu ay çalışılabilecek kalan günler''')
rep('''        if (rec.leaveType || effWeeklyOffOn(worker, key)) return;
        const shifts = (rec.shifts || []).filter(x => x.start);
''', '''        const shifts = (rec.shifts || []).filter(x => x.start);
        const workingNow = key === today && shifts.some(x => !x.end);
        if (!workingNow && lpGoalIsOffDay(worker, key, rec)) return;
''')
rep('''        const h = Math.max(0, fixed - (key === today ? calcDayHoursLive(rec) : 0));
''', '''        const leaveH = hourlyLeavesFor(worker.id, key).reduce((a, x) => a + (shiftHours(x.start, x.end) || 0), 0);
        const h = Math.max(0, fixed - leaveH - (key === today ? calcDayHoursLive(rec) : 0));
''')

# Sabit saat seçimi artık yalnızca Gizli Köşe'de
cut('    /** LP_GOAL_V3: karttaki "Her gün sabit" saat seçimi */', "    function buildOwnerGoalCard(worker, targetAmount) {", '''    /** LP_GOAL_V3/V4: Gizli Köşe'deki "Her gün sabit" saat seçenekleri */
    function lpGoalDailyOptions(cur) {
      let opts = `<option value="0">Sabit saatim yok</option>`;
      for (let h = 1; h <= 14; h += 0.5) opts += `<option value="${h}"${h === cur ? " selected" : ""}>${h.toLocaleString("tr-TR")} saat</option>`;
      return opts;
    }

''')
rep("const { days, rate, mixedRate, fixedHours, fixedEarn }", "const { days, rate, fixedHours, fixedEarn }")
rep('''          <div class="lp-goal-row pick"><span>Her gün sabit</span>${lpGoalDailySelect(daily)}</div>
'''.replace("Her gün sabit<", "Her gün sabit çalıştığım<"), "")
rep('''          ${row(mixedRate ? "Ortalama saatlik ücretin" : "Saatlik ücretin", lpGoalMoney(rate, 2))}
''', "")

cut("    /** Gizli köşede tutar yazılırken:", "    function lpGoalSyncHint(el) {", '''    /** Gizli köşede: "Saatlik ücretin ₺120. Bu hedef ayda toplam 250 saat eder." */
    function lpGoalInputHint(amount) {
      const amt = parseFloat(amount) || 0;
      if (!currentUser) return "";
      const now = new Date();
      const { rate, mixedRate } = lpGoalRemainingWork(currentUser, now.getFullYear(), now.getMonth());
      if (rate <= 0) return "Saatlik ücretin henüz girilmemiş.";
      return `${mixedRate ? "Ortalama saatlik ücretin" : "Saatlik ücretin"} ${lpGoalMoney(rate, 2)}.` + (amt > 0 ? ` Bu hedef ayda toplam ${lpGoalHours(amt / rate)} eder.` : "");
    }
''')
rep('''<div id="ofun-goal-hint" style="font-size:12px;color:var(--text3);margin-top:6px;min-height:18px;">${lpGoalInputHint(p.goalAmount)}</div>''',
    '''<div id="ofun-goal-hint" style="font-size:12px;color:var(--text3);margin-top:6px;min-height:18px;">${lpGoalInputHint(p.goalAmount)}</div>
          <label for="ofun-goal-daily" style="display:block;font-size:11px;color:var(--text3);margin-top:10px;">Her gün sabit çalıştığım saat</label>
          <select id="ofun-goal-daily" style="width:100%;margin-top:6px;padding:10px 12px;border-radius:10px;border:1px solid var(--border);background:var(--bg3);color:var(--text);font-size:14px;">${lpGoalDailyOptions(Number(p.goalDailyHours) || 0)}</select>
          <div style="font-size:12px;color:var(--text3);margin-top:6px;line-height:1.45;">İzinli olduğun günler ve hafta tatilin hesaba katılmaz.</div>''')
rep('''        p.goalAmount = parseFloat(document.getElementById("ofun-goal-amt")?.value) || 0;
''', '''        p.goalAmount = parseFloat(document.getElementById("ofun-goal-amt")?.value) || 0;
        const dailyEl = document.getElementById("ofun-goal-daily");
        if (dailyEl) p.goalDailyHours = parseFloat(dailyEl.value) || 0;
''')
rep('${goalOk ? `<div style="padding:12px 0;">', '${goalOk ? `<div id="ofun-goal-sec" style="padding:12px 0;">')
assert "lpGoalSetDaily" not in s and "lpGoalDailySelect" not in s
p.write_bytes((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
