# LP_MOM_V1: Ana ekran "Aylık Analiz" kartlarına geçen aya göre değişim (↑ %12)
# Karşılaştırma adil olsun diye geçen ayın AYNI dönemi (1'i → bugünün günü) alınır.
# Kullanım: python patch-mom-v1.py public/index.html
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
if "LP_MOM_V1" in s:
    print("zaten uygulanmış"); sys.exit(0)
def rep(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:70])
    s = s.replace(old, new)

rep('''          const totalOT = workers.reduce((a,w) => a + calcMonthOvertimeHours(w.id, yr, mo), 0);
          pushW("monthly", `${cardTitle("📊","Aylık Analiz — "+MONTHS[mo])}
            <div class="pdb-metric-grid4">
              ${statBox("Toplam Saat", fmtH(totalH), "var(--text)")}
              ${statBox("Fazla Mesai", fmtOvertimeUi(totalOT, 16), "#4ade80")}
              ${statBox("Toplam Kazanç", fmtMoney(totalGross + ekSum), "#3b82f6")}
              ${statBox("Toplam Avans", fmtMoney(advSum), "var(--red)")}
              ${statBox("Net Ödenecek", fmtMoney(totalGross - advSum + ekSum), totalGross-advSum+ekSum>=0?"var(--green)":"var(--red)")}
            </div>`);''',
'''          const totalOT = workers.reduce((a,w) => a + calcMonthOvertimeHours(w.id, yr, mo), 0);
          // LP_MOM_V1: geçen ayın aynı dönemi
          let mom = null;
          try { mom = lpMomPrevAgg(workers, yr, mo, now.getDate()); } catch (e) { mom = null; }
          const curNet = totalGross - advSum + ekSum;
          const dH = mom ? lpMomBadge(totalH, mom.h, "up") : "";
          const dOT = mom ? lpMomBadge(totalOT, mom.ot, "neutral") : "";
          const dG = mom ? lpMomBadge(totalGross + ekSum, mom.gross + mom.ek, "up") : "";
          const dA = mom ? lpMomBadge(advSum, mom.adv, "down") : "";
          const dN = mom ? lpMomBadge(curNet, mom.gross - mom.adv + mom.ek, "up") : "";
          pushW("monthly", `${cardTitle("📊","Aylık Analiz — "+MONTHS[mo])}
            <div class="pdb-metric-grid4">
              ${statBox("Toplam Saat", fmtH(totalH), "var(--text)", dH)}
              ${statBox("Fazla Mesai", fmtOvertimeUi(totalOT, 16), "#4ade80", dOT)}
              ${statBox("Toplam Kazanç", fmtMoney(totalGross + ekSum), "#3b82f6", dG)}
              ${statBox("Toplam Avans", fmtMoney(advSum), "var(--red)", dA)}
              ${statBox("Net Ödenecek", fmtMoney(curNet), curNet>=0?"var(--green)":"var(--red)", dN)}
            </div>${mom ? `<div style="font-size:10px;color:var(--text4);margin-top:8px;">Oklar: geçen ayın aynı dönemiyle (${mom.label}) karşılaştırma</div>` : ""}`);''')

helpers = '''    // LP_MOM_V1: geçen ayın 1'i → (bugünün günü) arası toplamlar
    function lpMomPrevAgg(workers, yr, mo, uptoDay) {
      const pd = new Date(yr, mo - 1, 1);
      const py = pd.getFullYear(), pm = pd.getMonth();
      const pdays = new Date(py, pm + 1, 0).getDate();
      const cut = Math.min(Math.max(1, uptoDay), pdays);
      const p2 = (n) => String(n).padStart(2, "0");
      const mk = `${py}-${p2(pm + 1)}`;
      let h = 0, gross = 0, ot = 0, adv = 0, ek = 0, any = false;
      const inRange = (x) => {
        const m = /^(\\d{4})-(\\d{2})-(\\d{2})/.exec(String((x && x.date) || ""));
        if (!m) return true; // tarihsiz (devir) kayıtlar ay başına aittir
        return Number(m[3]) <= cut;
      };
      (workers || []).forEach(w => {
        const recs = (DB.records && DB.records[w.id]) || {};
        for (let d = 1; d <= cut; d++) {
          const k = `${mk}-${p2(d)}`;
          const r = recs[k];
          if (!r) continue;
          any = true;
          h += calcDayHours(r) || 0;
          gross += calcDayGrossForWorker(w, k, r) || 0;
          try { const ds = getDayStatus(k, r, w.id); if (ds && ds.overtimeH > 0) ot += ds.overtimeH; } catch (e) {}
        }
        const list = ((DB.advances && DB.advances[w.id]) || {})[mk] || [];
        if (list.length) any = true;
        adv += sumAdvanceAmounts(list.filter(inRange));
        ek += sumExtraEarnAmounts(list.filter(inRange));
      });
      if (!any) return null;
      const MN = ["Oca","Şub","Mar","Nis","May","Haz","Tem","Ağu","Eyl","Eki","Kas","Ara"];
      return { h, gross, ot, adv, ek, label: `1–${cut} ${MN[pm]}` };
    }
    // dir: "up" artış iyi, "down" azalış iyi, "neutral" renksiz
    function lpMomBadge(cur, prev, dir) {
      cur = Number(cur) || 0; prev = Number(prev) || 0;
      if (Math.abs(prev) < 0.005 && Math.abs(cur) < 0.005) return "";
      let txt, sign = 0;
      if (Math.abs(prev) < 0.005) { txt = "yeni"; sign = cur > 0 ? 1 : -1; }
      else {
        const pct = (cur - prev) / Math.abs(prev) * 100;
        if (Math.abs(pct) < 0.5) return `<span class="lp-mom" style="color:var(--text3);font-weight:700;">= geçen ay kadar</span>`;
        sign = pct > 0 ? 1 : -1;
        const a = Math.abs(pct);
        txt = "%" + (a >= 999 ? "999+" : a < 10 ? a.toLocaleString("tr-TR", { maximumFractionDigits: 1 }) : Math.round(a));
      }
      const good = dir === "neutral" ? 0 : (dir === "up" ? sign : -sign);
      const col = good > 0 ? "var(--green)" : good < 0 ? "var(--red)" : "var(--text2)";
      const arrow = sign > 0 ? "↑" : "↓";
      return `<span class="lp-mom" style="display:inline-flex;align-items:center;gap:3px;padding:1px 6px;border-radius:999px;font-weight:800;color:${col};background:color-mix(in srgb, ${col} 14%, transparent);">${arrow} ${txt}</span>`;
    }
'''
rep('''    function sumAdvanceAmounts(list) {''', helpers + '''    function sumAdvanceAmounts(list) {''')
open(p, "w", encoding="utf-8", newline="").write(s)
print("tamam")
