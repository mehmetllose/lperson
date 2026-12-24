# LP_GOAL_V3: Aylık hedef kartında "Her gün sabit" saat seçimi; kart, sabit mesaiye ek gereken saati yazar.
# Kullanım: python patch-goal-v3.py <index.html>  (LP_GOAL_V2 üzerine, bir kez çalışır)
import sys, pathlib
p = pathlib.Path(sys.argv[1])
raw = p.read_bytes().decode("utf-8")
if "LP_GOAL_V3" in raw:
    sys.exit("LP_GOAL_V3 zaten uygulanmış")
crlf = "\r\n" in raw
s = raw.replace("\r\n", "\n") if crlf else raw

def rep(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:80])
    s = s.replace(old, new)

rep('''  .lp-goal-note { margin-top: 10px;''', '''  /* LP_GOAL_V3 */
  .lp-goal-row.pick { align-items: center; padding: 6px 0; }
  .lp-goal-row select.lp-goal-sel { width: auto; min-width: 104px; min-height: 36px; margin: 0; padding: 6px 10px; border-radius: 10px; border: 1px solid var(--border); background: var(--bg3); color: var(--text); font-size: 13px; font-weight: 700; cursor: pointer; }
  .lp-goal-note { margin-top: 10px;''')
rep('goalCard: false, goalAmount: 0, dashTheme', 'goalCard: false, goalAmount: 0, goalDailyHours: 0, dashTheme')

# Kalan günlerde sabit mesaiyle yapılacak saat ve kazanç (bugün çalışılan süre düşülür)
rep('''    function lpGoalRemainingWork(worker, year, month) {''', '''    function lpGoalRemainingWork(worker, year, month, dailyHours) {
      const fixed = Number(dailyHours) || 0;
      let fixedHours = 0, fixedEarn = 0;''')
rep('''        if (r > 0) rates.push(r);
      });
      const rate = rates.length''', '''        if (r > 0) rates.push(r);
        const h = Math.max(0, fixed - (key === today ? calcDayHoursLive(rec) : 0));
        fixedHours += h;
        fixedEarn += h * r;
      });
      const rate = rates.length''')
rep('''return { days, rate, mixedRate: rates.some(r => r !== rates[0]) };''', '''return { days, rate, mixedRate: rates.some(r => r !== rates[0]), fixedHours, fixedEarn };''')

rep('''    function buildOwnerGoalCard(worker, targetAmount) {''', '''    /** LP_GOAL_V3: karttaki "Her gün sabit" saat seçimi */
    function lpGoalDailySelect(cur) {
      let opts = `<option value="0">Seç</option>`;
      for (let h = 1; h <= 14; h += 0.5) opts += `<option value="${h}"${h === cur ? " selected" : ""}>${h.toLocaleString("tr-TR")} saat</option>`;
      return `<select class="lp-goal-sel" aria-label="Her gün sabit çalıştığım saat" onclick="event.stopPropagation()" ondblclick="event.stopPropagation()" onchange="lpGoalSetDaily(this.value)">${opts}</select>`;
    }
    function lpGoalSetDaily(v) {
      const p = loadOwnerFunPrefs();
      p.goalDailyHours = parseFloat(v) || 0;
      saveOwnerFunPrefs(p);
      renderDashboardPage();
    }

    function buildOwnerGoalCard(worker, targetAmount) {''')
rep('''const { days, rate, mixedRate } = lpGoalRemainingWork(worker, y, m);''', '''const daily = Number(loadOwnerFunPrefs().goalDailyHours) || 0;
      const { days, rate, mixedRate, fixedHours, fixedEarn } = lpGoalRemainingWork(worker, y, m, daily);''')
a = s.index("      const hours = remaining / rate;\n"); b = s.index("    /** Gizli köşede tutar yazılırken:")
s = s[:a] + '''      const useFixed = daily > 0 && days > 0;
      const hours = Math.max(0, remaining - (useFixed ? fixedEarn : 0)) / rate; // sabit mesai dışında gereken saat
      const perDay = days > 0 ? hours / days : 0;
      const tooMuch = perDay + (useFixed ? daily : 0) > 16;
      const reached = hours <= 0;
      let need = `<b>${lpGoalHours(hours)}</b> daha çalışman gerekiyor`;
      if (useFixed) need = reached ? `✅ Günde ${lpGoalHours(daily)} çalışarak hedefine ulaşıyorsun` : `<b>${lpGoalHours(hours)}</b> fazladan çalışman gerekiyor`;
      let note = "";
      if (days <= 0) note = "Bu ay çalışacak günün kalmadı.";
      else if (tooMuch) note = "Kalan günlerde bu hedefe yetişmek zor görünüyor.";
      return wrap(`${top}
        <div class="lp-goal-need">${need}</div>
        <div class="lp-goal-rows">
          <div class="lp-goal-row pick"><span>Her gün sabit çalıştığım</span>${lpGoalDailySelect(daily)}</div>
          ${row("Hedefe kalan", lpGoalMoney(remaining))}
          ${row(mixedRate ? "Ortalama saatlik ücretin" : "Saatlik ücretin", lpGoalMoney(rate, 2))}
          ${days > 0 ? row("Kalan iş günü", days + " gün" + (useFixed ? " · " + lpGoalHours(fixedHours) : "")) : ""}
          ${days > 0 && !reached && !tooMuch ? row(useFixed ? "Günde fazladan" : "Günde ortalama", lpGoalHours(perDay)) : ""}
        </div>
        ${note ? `<div class="lp-goal-note">${note}</div>` : ""}`);
    }

''' + s[b:]
p.write_bytes((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
