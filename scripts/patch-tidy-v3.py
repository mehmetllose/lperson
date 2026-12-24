# LP_TIDY_V3: ay kazancına bugün dahil, telefonda rapor kartları, tutarlı sayfa adları,
# en küçük yazı 11px, metin düzeltmeleri, sıkışık puan kuralları paneli.
# Kullanım: python patch-tidy-v3.py <index.html>  (bir kez çalışır)
import sys, pathlib
p = pathlib.Path(sys.argv[1])
raw = p.read_bytes().decode("utf-8")
if "LP_TIDY_V3" in raw:
    sys.exit("LP_TIDY_V3 zaten uygulanmış")
crlf = "\r\n" in raw
s = raw.replace("\r\n", "\n") if crlf else raw

def rep(old, new, n=1):
    global s
    assert s.count(old) == n, (s.count(old), old[:90])
    s = s.replace(old, new)

# 1) Ay toplam kazancı: açık vardiya saat toplamında nasıl sayılıyorsa kazançta da öyle sayılsın
rep('''      const gross = roundMoney(allDays.reduce((a, { key }) => a + calcDayGrossForWorker(worker, key, records[key]), 0));
      const totalKazanc = roundMoney(gross + ekSum);
      const net = roundMoney(totalKazanc - advSum);
      const useLive = !!opts.live && isCurrentCalendarMonth(year, month);
''', '''      const useLive = !!opts.live && isCurrentCalendarMonth(year, month);
      // LP_TIDY_V3: "Bugün kazancını gizle" açık personelin kendi ekranında bugünün kazancı toplama katılmaz
      const liveEarn = useLive && !(worker.hideTodayEarn && currentUser && currentUser.id === worker.id);
      const gross = roundMoney(allDays.reduce((a, { key }) => {
        const open = liveEarn && normalizeRec(records[key]).shifts.some(x => x.start && !x.end);
        return a + (open ? getDayPayBreakdown(worker, key, records[key], { live: true }).totalEarn : calcDayGrossForWorker(worker, key, records[key]));
      }, 0));
      const totalKazanc = roundMoney(gross + ekSum);
      const net = roundMoney(totalKazanc - advSum);
''')
rep('return { gross, ekSum, advSum, totalKazanc, net, monthH, advList, mk, liveMonth: useLive };',
    'return { gross, ekSum, advSum, totalKazanc, net, monthH, advList, mk, liveMonth: useLive, liveEarn };')
rep('{ label: "Toplam Kazanç", val: cur + fmtMoneyTL(monthTotalKazanc), color: "var(--text2)" },',
    '{ label: useLiveMonth && !fin.liveEarn && workerHasOpenShiftToday(worker.id) ? "Toplam Kazanç (bugün hariç)" : "Toplam Kazanç", val: cur + fmtMoneyTL(monthTotalKazanc), color: "var(--text2)" },')

# 3) Performans & Rapor: telefonda personel kartları
rep('''          <div style="overflow-x:auto;">
          <table style="width:100%;border-collapse:collapse;font-size:12px;">
            <thead>
              <tr style="color:var(--text3);font-size:10px;text-transform:uppercase;letter-spacing:0.8px;''',
'''          ${rapCardsHtml(stats, year, month, cur)}
          <div class="rap-table" style="overflow-x:auto;">
          <table style="width:100%;border-collapse:collapse;font-size:12px;">
            <thead>
              <tr style="color:var(--text3);font-size:10px;text-transform:uppercase;letter-spacing:0.8px;''')
rep('''    function renderAnalyticsPage() {
''', '''    /** LP_TIDY_V3: Saat & Kazanç tablosunun telefon görünümü */
    function rapCardsHtml(stats, year, month, cur) {
      const m2 = v => cur + v.toLocaleString("tr-TR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
      const cell = (lab, val, color, sub) => `<div><small>${lab}</small><b style="color:${color}">${val}</b>${sub ? `<em>${sub}</em>` : ""}</div>`;
      const grid = (o, split) => `<div class="rap-grid">
          ${cell("Saat", fmtH(o.totalH), "var(--text)")}
          ${cell("Fazla mesai", o.totalOvertimeH > 0 ? fmtOvertimeUi(o.totalOvertimeH, 13) : "—", o.totalOvertimeH > 0 ? "#4ade80" : "var(--text3)")}
          ${cell("Kazanç", m2(o.grossTotal), "var(--text)")}
          ${cell("Ek kazanç", o.ekTotal > 0 ? "+" + m2(o.ekTotal) : "—", o.ekTotal > 0 ? "var(--green)" : "var(--text3)")}
          ${cell("Avans", o.advTotal > 0 ? "-" + m2(o.advTotal) : "—", o.advTotal > 0 ? "var(--red)" : "var(--text3)", split)}
        </div>`;
      const cards = stats.map(s => {
        const color = s.w.color || "#5b9cf6";
        const initials = s.w.name.split(" ").map(x => x[0]).join("").slice(0, 2).toUpperCase();
        const split = s.advTotal > 0 && window.lpAdvSplitFor ? lpAdvSplitFor(s.w.id, year, month) : "";
        return `<div class="rap-card">
          <div class="rap-hd">
            <div class="${lpAvCls(s.w).trim()} rap-av" style="background:${color}22;color:${color};border:1px solid ${color}44;">${escHtml(initials)}</div>
            <div class="rap-nm"><b>${escHtml(s.w.name)}</b><small>${s.workedDays} gün · ${cur}${getUserRate(s.w)}/s</small></div>
            <div class="rap-net"><small>Net</small><b>${m2(s.net)}</b></div>
          </div>
          ${grid(s, split)}
          <button type="button" class="rap-pdf" onclick="exportPDFWorker('${s.w.id}')" aria-label="${escHtml(s.w.name)} PDF raporu">PDF raporu</button>
        </div>`;
      }).join("");
      const sum = k => stats.reduce((a, s) => a + s[k], 0);
      const tot = { totalH: sum("totalH"), totalOvertimeH: sum("totalOvertimeH"), grossTotal: sum("grossTotal"), ekTotal: sum("ekTotal"), advTotal: sum("advTotal") };
      return `<div class="rap-cards">${cards}<div class="rap-card rap-total">
          <div class="rap-hd"><div class="rap-nm"><b>Toplam</b><small>${stats.length} personel</small></div><div class="rap-net"><small>Net</small><b>${m2(sum("net"))}</b></div></div>
          ${grid(tot, "")}
        </div></div>`;
    }
    function renderAnalyticsPage() {
''')

rep('''        html += `<div style="overflow-x:auto;">
          <table style="width:100%;border-collapse:collapse;font-size:12px;">
            <thead>
              <tr style="color:var(--text3);font-size:10px;text-transform:uppercase;letter-spacing:0.6px;''', '''        html += `<div class="rap-daily" style="overflow-x:auto;">
          <table style="width:100%;border-collapse:collapse;font-size:12px;">
            <thead>
              <tr style="color:var(--text3);font-size:10px;text-transform:uppercase;letter-spacing:0.6px;''')

# Gün kısaltmaları: Pazartesi/Pazar ve Cuma/Cumartesi aynı görünüyordu
rep('${wdNames[wd].slice(0,3)}</th>', '${["Paz","Pzt","Sal","Çar","Per","Cum","Cmt"][wd]}</th>')

# 6) Sayfa adları menüyle aynı olsun; tahsilat sayfalarında tek başlık, tek geri düğmesi
rep('requests: "Bekleyen İstekler",', 'requests: "İstekler",')
rep('costs: "Maliyet Analizi",', 'costs: "Maliyet",')
rep('documents: "Belge Deposu",', 'documents: "Belgeler",')
rep('collections: "Eksik Tahsilatlar", "debt-record"', 'collections: "Tahsilatlar", "debt-record"')
rep('        qr: "QR",\n', '        qr: "QR Kodları",\n')
rep('<div style="font-size:11px;color:var(--text3);">Maliyet Analizi</div>', '')
def drop_head(title, sub):
    rep('''              <div style="display:flex;align-items:center;gap:12px;margin-bottom:20px;">
                <button type="button" class="btn btn-secondary btn-sm" onclick="navTo('dashboard',{back:true})">← Geri</button>
                <div style="flex:1;">
                  <div style="font-family:var(--font-display);font-size:18px;font-weight:800;color:var(--text);">%s</div>
                  <div style="font-size:12px;color:var(--text3);margin-top:2px;">%s</div>
                </div>
              </div>
''' % (title, sub), '''              <div style="font-size:12px;color:var(--text3);margin-bottom:14px;">%s</div>
''' % sub)
drop_head("Eksik Tahsilatlar", "Personelin kaydettiği müşteri tahsilatları")
drop_head("Eksik Tahsilat Kaydı", "Patronunuz bu kayıtları görebilir")
rep('color:#ef4444;">Eksik Tahsilat Kaydı</span>', 'color:#ef4444;">Tahsilat Kaydı</span>')

# 8) Metinler
rep('Bugün için atanmış vardiya bilgisine ulaşılamadı.', 'Bugün için vardiya atanmadı.')
rep('Yarın için atanmış vardiya bilgisine ulaşılamadı.', 'Yarın için vardiya atanmadı.')
rep('function uiBtnLabel(str) { return notifFormatTitle(str); }',
    '''function uiBtnLabel(str) {
      // CV, PDF, QR gibi kısaltmalar olduğu gibi kalsın
      return String(str || "").trim().split(/\\s+/).map(w => /^[A-ZÇĞİÖŞÜ]{2,4}$/.test(w) ? w : notifFormatTitle(w)).join(" ");
    }''')

# Puan kuralları: tek satırlık kurallar, bilgisayarda iki sütun
rep('''      const intro = `<div class="pr2-intro">Her personel ayın başında <b>100 puanla</b> başlar. Aşağıdaki kurallar puanı düşürür ya da artırır. İstemediğin kuralı sağdaki anahtarla kapat; ayrıntı için satıra dokun.</div>`;''',
    '''      const intro = `<div class="pr2-intro">Ayrıntı ve sayılar için kurala dokun, kapatmak için anahtarı kullan.</div>`;''')
rep('if (!canEditPerformance() || !perfRulesOpen) return intro;\n      const off = perfOffMap();',
    'if (!canEditPerformance() || !perfRulesOpen) return "";\n      const off = perfOffMap();')
rep('''      const ruleHtml = ([k, ic, name, sum, body]) =>''', '''      // Kapalı satırda görünen kısa değer; tam cümle satır açılınca görünür
      const hr = getHelpRule(perfRulesUid || undefined);
      const short = {
        late: `${L.late} dk tolerans`, early: `${L.early} dk tolerans`, miss: `en az −${L.missFloor}`,
        short: `−${L.shortLight} / −${L.shortHeavy}`, open: `−${L.openCost}`, task: `−${L.taskCost} / −${L.weekCost}`,
        req: `${L.requests} ücretsiz, sonra −${L.reqCost}`, ot: `saatte +${L.otPerHour}`,
        help: hr.byTime ? `${perfFmtMin(hr.perMin)} = +${hr.perPts}` : `+${hr.pts}`,
      };
      const ruleHtml = ([k, ic, name, sum, body]) =>''')
rep('<div class="pr2-t"><b>${esc(name)}</b><small>${esc(sum)}</small></div>', '<b class="pr2-n">${esc(name)}</b><span class="pr2-v">${esc(short[k])}</span>')
rep('<div class="pr2-body">${body}</div>', '<div class="pr2-body"><div class="pr2-sum">${esc(sum)}</div>${body}</div>')
rep('''head.closest(".pr2-rule").classList.toggle("open");''', '''const rule = head.closest(".pr2-rule"), open = !rule.classList.contains("open");
    rule.parentElement.querySelectorAll(".pr2-rule.open").forEach(x => x.classList.remove("open")); // tek seferde bir kural açık
    rule.classList.toggle("open", open);''')
rep('''      return intro + who + `<div class="pr2-list">${rules.map(ruleHtml).join("")}</div>` + critSec + gradeSec
        + `<div class="pr2-note">Anahtarlar hemen kaydedilir. Sayıları değiştirdiysen aşağıdan kaydet.</div>`
        + `<div class="pr-save"><button''', '''      return who + intro + `<div class="pr2-list">${rules.map(ruleHtml).join("")}</div><div class="pr2-secs">` + critSec + gradeSec
        + `</div><div class="pr-save"><span class="pr2-note">Anahtarlar hemen kaydedilir, sayılar için kaydet.</span><button''')

BLOCK = '''<!-- LP_TIDY_V3: rapor kartları, en küçük yazı 11px, sıkışık puan kuralları -->
<style id="lp-tidy-v3">
  /* Performans & Rapor: telefonda kart, geniş ekranda tablo */
  .rap-cards { display: none; }
  @media (max-width: 700px) {
    .rap-cards { display: flex; flex-direction: column; gap: 10px; }
    .rap-table { display: none; }
    .rap-daily :is(th, td) { padding: 7px 1px !important; min-width: 0 !important; letter-spacing: 0; }
    .rap-daily td:first-child > div > div:first-child { display: none !important; }
    .rap-daily [data-lptip] > div:first-child { width: 20px !important; }
  }
  .rap-card { border: 1px solid var(--border); border-radius: 14px; background: var(--bg3); padding: 12px; }
  .rap-total { border-color: var(--border2); }
  .rap-hd { display: flex; align-items: center; gap: 10px; }
  .rap-av { width: 34px; height: 34px; border-radius: 50%; flex: 0 0 34px; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 800; }
  .rap-nm { flex: 1; min-width: 0; }
  .rap-nm b { display: block; font-size: 14px; color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .rap-card small { display: block; font-size: 11px; color: var(--text3); }
  .rap-net { text-align: right; }
  .rap-net b { font-size: 16px; color: var(--green); white-space: nowrap; }
  .rap-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px 8px; margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--border); }
  .rap-grid b { font-size: 13px; font-weight: 700; }
  .rap-grid em { display: block; font-size: 11px; font-style: normal; color: var(--text3); }
  .rap-pdf { width: 100%; min-height: 38px; margin-top: 10px; border: 1px solid var(--border2); border-radius: 10px; background: transparent; color: var(--accent); font: inherit; font-size: 12.5px; font-weight: 700; cursor: pointer; }

  /* En küçük yazı 11px (vardiya hücreleri ve avatar harfleri hariç: yerleri dar) */
  #app-screen [style*="font-size:8px"], #app-screen [style*="font-size:9px"], #app-screen [style*="font-size:9.5px"],
  #app-screen [style*="font-size:10px"], #app-screen [style*="font-size:10.5px"] { font-size: 11px !important; }
  #app-screen#app-screen :is(.nav-section-label, .nav-logo-sub, .app-version-label, .nav-user-role, .nav-role-badge, .clock-date,
    .day-num-d, .day-row-pill, .day-status-pill, .wd-l, .stat-label, .emp-mini-stat-l,
    .uprof-chip, .uprof-lvtag, .uprof-pin, .splan-legend-chip, .tdy-stat span, .lp-set-tab .n, .field > label) { font-size: 11px !important; }
  @media (max-width: 900px) { #app-screen#app-screen :is(.shift-t-in, .shift-t-out) { font-size: 11px !important; } }
  @media (max-width: 700px) { #app-screen#app-screen .day-earn { font-size: 11px !important; } }
  html body #app-screen#app-screen#app-screen .lp-rows .day-row.day-row :is(.day-row-pill, .day-status-pill, .day-status-pill .st-tx) { font-size: 11px !important; }
  html body #app-screen#app-screen#app-screen .lp-rows .day-row.day-row .day-num-d { font-size: 10px !important; }
  @media (max-width: 700px) { html body #app-screen#app-screen#app-screen .lp-rows .day-row.day-row :is(.day-earn, .day-num-d) { font-size: 11px !important; } }

  /* Puan kuralları */
  .pr2-intro { font-size: 12px; margin: 0 0 8px; }
  .pr2-who { gap: 6px 10px; margin: 10px 0 6px; }
  .pr2-list { display: grid; grid-template-columns: 1fr 1fr; gap: 0 20px; align-items: start; }
  .pr2-rule { border: 0; border-bottom: 1px solid var(--border); border-radius: 0; background: transparent; }
  .pr2-head { gap: 8px; padding: 0 2px; min-height: 44px; }
  .pr2-ic { width: 22px; height: 22px; flex-basis: 22px; border-radius: 0; background: none; font-size: 15px; }
  .pr2-n { flex: 1; min-width: 0; font-size: 13px; font-weight: 700; color: var(--text); }
  .pr2-v { font-size: 12px; color: var(--text3); white-space: nowrap; }
  .pr2-rule.off .pr2-n { color: var(--text3); }
  .pr2-rule.off .pr2-v { font-size: 0; }
  .pr2-rule.off .pr2-v::before { content: "Kapalı"; font-size: 12px; color: var(--red); }
  .pr2-chev { font-size: 16px; }
  .pr2-sw { width: 38px; height: 22px; flex-basis: 38px; }
  .pr2-sw span::after { width: 14px; height: 14px; }
  .pr2-sw input:checked + span::after { transform: translateX(16px); }
  .pr2-body { padding: 0 2px 8px 32px; border-top: 0; }
  .pr2-sum { font-size: 12px; color: var(--text3); line-height: 1.4; padding-bottom: 4px; }
  #app-screen#app-screen .pr2-body .pr-row { padding: 5px 0 !important; }
  #app-screen#app-screen .pr2-body .pr-row:last-child { border-bottom: 0; }
  #app-screen#app-screen .pr2-body .pr-row .perf-field-in input { height: 34px; }
  .pr2-secs { display: grid; grid-template-columns: 1fr 1fr; gap: 0 20px; align-items: start; }
  .pr2-sec { margin: 0; border: 0; border-bottom: 1px solid var(--border); border-radius: 0; background: transparent; min-width: 0; }
  .pr2-sec > summary { padding: 0 2px; min-height: 44px; font-size: 13px; white-space: nowrap; }
  .pr2-sec > summary small { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; flex: 0 1 auto; }
  .pr2-sec-body { padding: 0 2px 10px; }
  .pr-save { display: flex; align-items: center; justify-content: flex-end; gap: 12px; margin-top: 0; padding: 10px 0 0; }
  .pr2-note { margin: 0; flex: 1; }
  @media (max-width: 700px) { .pr2-list, .pr2-secs { grid-template-columns: 1fr; } }
</style>
<!-- /LP_TIDY_V3 -->

'''
i = s.rindex("</body>")
s = s[:i] + BLOCK + s[i:]
p.write_bytes((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("LP_TIDY_V3 uygulandı")
