# LP_GOAL_V2: sade "Aylık hedef" kartı + "Şeffaf çerçeve" artık "Gizli köşe & temalar"a dahil.
# Kullanım: python patch-goal-v2.py <index.html>  (bir kez çalışır; ikinci kez değişiklik yapmaz)
import re, sys, pathlib
p = pathlib.Path(sys.argv[1])
raw = p.read_bytes().decode("utf-8")
if "LP_GOAL_V2" in raw:
    sys.exit("LP_GOAL_V2 zaten uygulanmış")
crlf = "\r\n" in raw
s = raw.replace("\r\n", "\n") if crlf else raw

def rep(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:80])
    s = s.replace(old, new)

# 1) lpadmin özellik listesi
rep('desc: "Gizli menü, temalar; isteğe bağlı tüm uygulamada tema" }', 'desc: "Gizli menü, temalar ve şeffaf çerçeveler" }')
rep('desc: "Hedef ve ay sonu tahmini kartı" }', 'desc: "Hedefe kalan tutar ve çalışılması gereken saat" }')
rep('      { id: "transparentCards", label: "Şeffaf çerçeve", emoji: "🔲", desc: "Kartlarda şeffaf görünüm" },\n', '')
# Eski kayıtlarda ayrı değer olsa da şeffaf çerçeve her zaman funHub'ı izler
rep('''        else if (raw[f.id] === false) out[f.id] = false;
      });
      return out;
    }

    function getAdvancedEditionFeatures(worker) {
      const w = worker || currentUser;
      if (!w || w.role !== "calisan" || w.advancedEdition !== true) return null;
      return normalizeAdvancedEditionFeatures(w.advancedEditionFeatures);
    }''', '''        else if (raw[f.id] === false) out[f.id] = false;
      });
      return out;
    }

    function getAdvancedEditionFeatures(worker) {
      const w = worker || currentUser;
      if (!w || w.role !== "calisan" || w.advancedEdition !== true) return null;
      const f = normalizeAdvancedEditionFeatures(w.advancedEditionFeatures);
      f.transparentCards = f.funHub; // LP_GOAL_V2: şeffaf çerçeve "Gizli köşe & temalar"a dahil
      return f;
    }''')
# Eski sürümde kalan telefonlar da aynı sonucu görsün diye kayda yazılır
rep('''        if (out[f.id]) any = true;
      });
      return { features: out, any };''', '''        if (out[f.id]) any = true;
      });
      out.transparentCards = out.funHub === true;
      return { features: out, any };''')

# 2) Kart stilleri
a = s.index("  .owner-goal-ring { height"); b = s.index("\n", s.index("  .owner-goal-planned-row .amt {")) + 1
s = s[:a] + '''  /* LP_GOAL_V2 */
  .lp-goal-head { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
  .lp-goal-title { font-size: 13px; font-weight: 800; color: var(--text); }
  .lp-goal-month { font-size: 11px; color: var(--text3); }
  .lp-goal-amt { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; margin-top: 10px; font-size: 12px; color: var(--text3); font-variant-numeric: tabular-nums; }
  .lp-goal-amt b { font-size: 15px; font-weight: 800; color: var(--text); }
  .lp-goal-bar { height: 8px; background: var(--bg4); border-radius: 99px; overflow: hidden; margin: 6px 0 14px; }
  .lp-goal-bar > span { display: block; height: 100%; background: var(--accent); border-radius: 99px; transition: width .4s ease; }
  .lp-goal-bar.done > span { background: #4ade80; }
  .lp-goal-need { font-size: 14px; line-height: 1.4; color: var(--text2); }
  .lp-goal-need b { font-family: var(--font-display); font-size: 24px; font-weight: 900; color: var(--accent); margin-right: 2px; }
  .lp-goal-rows { margin-top: 10px; border-top: 1px solid var(--border); }
  .lp-goal-row { display: flex; justify-content: space-between; gap: 12px; padding: 8px 0; border-bottom: 1px solid var(--border); font-size: 12px; color: var(--text3); }
  .lp-goal-row:last-child { border-bottom: 0; padding-bottom: 0; }
  .lp-goal-row b { color: var(--text); font-weight: 700; text-align: right; font-variant-numeric: tabular-nums; }
  .lp-goal-note { margin-top: 10px; font-size: 12px; line-height: 1.45; color: var(--text3); }
''' + s[b:]

# 3) Kart
a = s.index("    function buildOwnerGoalCard(worker, targetAmount) {"); b = s.index("    function buildOwnerFunLivePreviewHtml(worker) {")
s = s[:a] + '''    /** LP_GOAL_V2: bu ay çalışılabilecek kalan günler (izin ve hafta tatili hariç) ve o günlerin saatlik ücreti. */
    function lpGoalRemainingWork(worker, year, month) {
      const today = todayKey();
      const records = getUserRecords(worker.id);
      const rates = [];
      let days = 0;
      getAllDaysOfMonth(year, month).forEach(({ key }) => {
        if (key < today) return;
        const rec = normalizeRec(records[key]);
        if (rec.leaveType || effWeeklyOffOn(worker, key)) return;
        const shifts = (rec.shifts || []).filter(x => x.start);
        if (key === today && shifts.length && shifts.every(x => x.end)) return; // bugünkü mesai bitti
        days++;
        const r = Number(getUserRate(worker, key)) || 0;
        if (r > 0) rates.push(r);
      });
      const rate = rates.length ? rates.reduce((a, r) => a + r, 0) / rates.length : (Number(getUserRate(worker, today)) || 0);
      return { days, rate, mixedRate: rates.some(r => r !== rates[0]) };
    }
    function lpGoalMoney(amount, digits) {
      return maskEarnStr(getCurrency() + Number(amount || 0).toLocaleString("tr-TR", { maximumFractionDigits: digits || 0 }));
    }
    /** Yarım saate yukarı yuvarlar: 9,3 → "9,5 saat" */
    function lpGoalHours(h) {
      return (Math.ceil(h * 2 - 1e-6) / 2).toLocaleString("tr-TR") + " saat";
    }

    function buildOwnerGoalCard(worker, targetAmount) {
      const target = Math.max(0, parseFloat(targetAmount) || 0);
      const now = new Date();
      const y = now.getFullYear(), m = now.getMonth();
      const wrap = body => `<div class="card earn-mask-card" onclick="event.stopPropagation()" ondblclick="toggleEarnMask(event)" title="Çift tıkla: ücreti gizle/göster" style="margin-bottom:12px;cursor:pointer;">
        <div class="lp-goal-head"><span class="lp-goal-title">🎯 Aylık hedef</span><span class="lp-goal-month">${MONTH_NAMES[m]}</span></div>
        ${body}
      </div>`;
      if (target <= 0) return wrap(`<div class="lp-goal-note">Henüz hedef yok. Gizli köşeden bir tutar yazınca kaç saat çalışman gerektiği burada görünür.</div>`);

      const forecast = calcMonthGoalForecast(worker, y, m);
      const earned = roundMoney(forecast.earnedToDate + forecast.ekSum);
      const remaining = Math.max(0, roundMoney(target - earned));
      const pct = Math.min(100, Math.floor((earned / target) * 100));
      const top = `<div class="lp-goal-amt"><span><b>${lpGoalMoney(earned)}</b> / ${lpGoalMoney(target)}</span><span>%${pct}</span></div>
        <div class="lp-goal-bar${remaining <= 0 ? " done" : ""}"><span style="width:${pct}%;"></span></div>`;
      if (remaining <= 0) return wrap(top + `<div class="lp-goal-need">🎉 Bu ayki hedefini tamamladın.</div>`);

      const { days, rate, mixedRate } = lpGoalRemainingWork(worker, y, m);
      const row = (label, val) => `<div class="lp-goal-row"><span>${label}</span><b>${val}</b></div>`;
      if (rate <= 0) return wrap(top + `<div class="lp-goal-rows">${row("Hedefe kalan", lpGoalMoney(remaining))}</div><div class="lp-goal-note">Saatlik ücretin girilmediği için gereken saat hesaplanamıyor.</div>`);

      const hours = remaining / rate;
      const perDay = days > 0 ? hours / days : 0;
      let note = "";
      if (days <= 0) note = "Bu ay çalışacak günün kalmadı.";
      else if (perDay > 16) note = "Kalan günlerde bu hedefe yetişmek zor görünüyor.";
      return wrap(`${top}
        <div class="lp-goal-need"><b>${lpGoalHours(hours)}</b> daha çalışman gerekiyor</div>
        <div class="lp-goal-rows">
          ${row("Hedefe kalan", lpGoalMoney(remaining))}
          ${row(mixedRate ? "Ortalama saatlik ücretin" : "Saatlik ücretin", lpGoalMoney(rate, 2))}
          ${days > 0 ? row("Kalan iş günü", days + " gün") : ""}
          ${days > 0 && perDay <= 16 ? row("Günde ortalama", lpGoalHours(perDay)) : ""}
        </div>
        ${note ? `<div class="lp-goal-note">${note}</div>` : ""}`);
    }

    /** Gizli köşede tutar yazılırken: "Saatlik ₺120 ile ayda toplam 250 saat eder." */
    function lpGoalInputHint(amount) {
      const amt = parseFloat(amount) || 0;
      if (!currentUser || amt <= 0) return "";
      const now = new Date();
      const { rate } = lpGoalRemainingWork(currentUser, now.getFullYear(), now.getMonth());
      return rate > 0 ? `Saatlik ${lpGoalMoney(rate, 2)} ile ayda toplam ${lpGoalHours(amt / rate)} eder.` : "";
    }
    function lpGoalSyncHint(el) {
      const h = document.getElementById("ofun-goal-hint");
      if (h) h.textContent = lpGoalInputHint(el.value);
    }

''' + s[b:]

# 4) Gizli köşedeki hedef alanı
rep('oninput="ownerFunSyncPreview()" style="width:100%;margin-top:6px;padding:10px 12px;border-radius:10px;border:1px solid var(--border);background:var(--bg3);color:var(--text);font-size:14px;"/>',
    'oninput="ownerFunSyncPreview();lpGoalSyncHint(this)" style="width:100%;margin-top:6px;padding:10px 12px;border-radius:10px;border:1px solid var(--border);background:var(--bg3);color:var(--text);font-size:14px;"/>\n          <div id="ofun-goal-hint" style="font-size:12px;color:var(--text3);margin-top:6px;min-height:18px;">${lpGoalInputHint(p.goalAmount)}</div>')
rep('🎯 Aylık kazanç hedefi</div>', '🎯 Aylık hedef</div>')
p.write_bytes((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
