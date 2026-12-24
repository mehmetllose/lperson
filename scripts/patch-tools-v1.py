"""LP_TOOLS_V1: genel arama, silmeyi geri alma, IBAN'lı ödeme listesi, avans ödeme türü raporlarda.
Kullanım: python scripts/patch-tools-v1.py public/index.html scripts/tools-v1-block.html
Tekrar çalıştırılabilir: yapılmış düzenlemeleri atlar, bloğu yeniler."""
import sys, os, shutil, datetime
path, block_path = sys.argv[1], sys.argv[2]
t = open(path, encoding="utf-8").read()
block = open(block_path, encoding="utf-8").read().strip() + "\n"
bak = path + ".bak-" + datetime.date.today().strftime("%Y%m%d") + "-tools"
if not os.path.exists(bak): shutil.copyfile(path, bak)

def rep(old, new, label, within=None):
    global t
    if new in t:
        print("  atlandı (zaten var):", label); return
    n = t.count(old)
    assert n == 1, f"{label}: bulundu {n} kez"
    t = t.replace(old, new); print("  ok:", label)

# ── Avans ödeme türü: PDF ──
rep('— ${fmt(a.amount)}${a.desc?" · "+escHtml(a.desc):""}</span>`).join(\'<span style="color:#F59E0B;">·</span>\')}',
    '— ${fmt(a.amount)}${window.lpPayLbl?lpPayLbl(a,true):""}${a.desc?" · "+escHtml(a.desc):""}</span>`).join(\'<span style="color:#F59E0B;">·</span>\')}',
    "PDF avans satırı")
rep('<span style="margin-left:auto;font-size:12px;font-weight:800;color:${RED};">-${fmt(advTotal)}</span>',
    '<span style="margin-left:auto;font-size:10px;color:#92400E;">${window.lpAdvSplitText?lpAdvSplitText(advList, fmt):""}</span><span style="font-size:12px;font-weight:800;color:${RED};">-${fmt(advTotal)}</span>',
    "PDF avans toplamı")
# ── CSV ──
rep('data.forEach(({ w, dayRows, totalH, totalOvertimeH, earn, ekTotal, advTotal, grossTotal, net }) => {\n        csv += `ÇALIŞAN: ${w.name}\\n`;',
    'data.forEach(({ w, dayRows, totalH, totalOvertimeH, earn, ekTotal, advTotal, grossTotal, net, advList }) => {\n        csv += `ÇALIŞAN: ${w.name}\\n`;',
    "CSV advList")
rep('        csv += `Avans;;;${cur}${advTotal.toFixed(2)};;;\\n`;\n',
    '        csv += `Avans;;;${cur}${advTotal.toFixed(2)};;;\\n`;\n'
    '        if (window.lpAdvSplit && advTotal > 0) { const sp = lpAdvSplit(advList); csv += `Avans nakit;;;${cur}${sp.nakit.toFixed(2)};;;\\nAvans havale/EFT;;;${cur}${sp.havale.toFixed(2)};;;\\n`; if (sp.diger > 0) csv += `Avans (belirtilmemiş);;;${cur}${sp.diger.toFixed(2)};;;\\n`;'
    ' (advList || []).filter(isAdvanceEntry).forEach(a => { csv += `Avans kalemi;${a.date || ""};${(lpPayLbl(a, true) || " · Belirtilmemiş").replace(/^ · /, "")};${cur}${Number(a.amount || 0).toFixed(2)};${String(a.desc || "").replace(/[;\\n]/g, " ")};\\n`; }); }\n',
    "CSV avans dökümü")
rep('csv += `ÖZET\\nÇalışan;Toplam Saat;Fazla mesai saati;Ek kazanç;Toplam kazanç;Avans;Net\\n`;\n      data.forEach(({ w, totalH, totalOvertimeH, ekTotal, grossTotal, advTotal, net }) => {\n        csv += `${w.name};${totalH.toFixed(2)};${(totalOvertimeH||0).toFixed(2)};${ekTotal.toFixed(2)};${grossTotal.toFixed(2)};${advTotal.toFixed(2)};${net.toFixed(2)}\\n`;',
    'csv += `ÖZET\\nÇalışan;Toplam Saat;Fazla mesai saati;Ek kazanç;Toplam kazanç;Avans;Avans nakit;Avans havale/EFT;Net\\n`;\n      data.forEach(({ w, totalH, totalOvertimeH, ekTotal, grossTotal, advTotal, net, advList }) => {\n        const sp = window.lpAdvSplit ? lpAdvSplit(advList) : { nakit: 0, havale: 0 };\n        csv += `${w.name};${totalH.toFixed(2)};${(totalOvertimeH||0).toFixed(2)};${ekTotal.toFixed(2)};${grossTotal.toFixed(2)};${advTotal.toFixed(2)};${sp.nakit.toFixed(2)};${sp.havale.toFixed(2)};${net.toFixed(2)}\\n`;',
    "CSV özet sütunları")
# ── Maliyet sayfası ──
rep('        const net = gross - advTotal;\n        return { w, totalH, grossHr, ekTotal, gross, advTotal, net };',
    '        const net = gross - advTotal;\n        return { w, totalH, grossHr, ekTotal, gross, advTotal, net, advList };',
    "Maliyet advList")
rep('💸 Avans: <span style="color:var(--red);">${fmt(r.advTotal)}</span></span>',
    '💸 Avans: <span style="color:var(--red);">${fmt(r.advTotal)}</span>${r.advTotal > 0 && window.lpAdvSplitText ? ` <span style="color:var(--text3);">(${lpAdvSplitText(r.advList, fmt)})</span>` : ""}</span>',
    "Maliyet satırı")
rep('<div style="font-size:11px;color:var(--text3);margin-top:4px;">Ödenen avanslar</div>',
    '<div style="font-size:11px;color:var(--text3);margin-top:4px;">${(window.lpAdvSplitText && lpAdvSplitText(rows.flatMap(r => r.advList || []), fmt)) || "Ödenen avanslar"}</div>',
    "Maliyet özet kartı")
# ── Analiz tablosu ──
rep('<td style="padding:10px;text-align:right;color:var(--red);">${s.advTotal > 0 ? `-${cur}${s.advTotal.toLocaleString("tr-TR",{maximumFractionDigits:0})}` : "—"}</td>',
    '<td style="padding:10px;text-align:right;color:var(--red);">${s.advTotal > 0 ? `-${cur}${s.advTotal.toLocaleString("tr-TR",{maximumFractionDigits:0})}${window.lpAdvSplitFor ? `<div style="font-size:10px;color:var(--text3);white-space:nowrap;margin-top:2px;">${lpAdvSplitFor(s.w.id, year, month)}</div>` : ""}` : "—"}</td>',
    "Analiz tablosu")
# ── Avans sayfası özeti ──
rep('{ label: "Toplam Avans", val: advSum > 0 ? "-" + cur + fmtMoneyTL(advSum) : "—", color: "var(--red)" },\n        { label: "Ek Kazanç", val: ekSum > 0',
    '{ label: "Toplam Avans", val: advSum > 0 ? "-" + cur + fmtMoneyTL(advSum) : "—", color: "var(--red)", sub: advSum > 0 && window.lpAdvSplitText ? lpAdvSplitText(rawList) : "" },\n        { label: "Ek Kazanç", val: ekSum > 0',
    "Avans sayfası özet")
rep('].map(c => `<div class="stat-card"><div class="stat-label">${c.label}</div><div class="stat-value" style="color:${c.color};">${c.val}</div></div>`).join("");\n\n      const rowBtns',
    '].map(c => `<div class="stat-card"><div class="stat-label">${c.label}</div><div class="stat-value" style="color:${c.color};">${c.val}</div>${c.sub ? `<div style="font-size:10px;color:var(--text3);margin-top:4px;">${c.sub}</div>` : ""}</div>`).join("");\n\n      const rowBtns',
    "Avans sayfası alt satır")
# ── IBAN alanı ──
rep('<div class="field"><label>Adres (İsteğe Bağlı)</label><textarea id="emp-address" placeholder="Çalışanın adresi..."></textarea></div>',
    '<div class="field"><label>Adres (İsteğe Bağlı)</label><textarea id="emp-address" placeholder="Çalışanın adresi..."></textarea></div>\n    ${window.lpFxIbanFieldHtml ? lpFxIbanFieldHtml("") : ""}',
    "IBAN yeni personel formu")
rep("""<textarea id="emp-address" placeholder="Çalışanın adresi...">${escHtml(w.address || '')}</textarea></div>""",
    """<textarea id="emp-address" placeholder="Çalışanın adresi...">${escHtml(w.address || '')}</textarea></div>\n      ${window.lpFxIbanFieldHtml ? `<div style="margin-top:12px;">${lpFxIbanFieldHtml(w.iban || "")}</div>` : ""}""",
    "IBAN düzenleme formu")
rep('DB.users.push({ id: uid, username: uname, name, jobTitle,',
    'DB.users.push({ id: uid, iban: (window.lpFxReadIban ? lpFxReadIban(null) : null), username: uname, name, jobTitle,',
    "IBAN yeni personel kaydı")
rep('tcNo: tcNo || null, address, weeklyOff,',
    'tcNo: tcNo || null, address, iban: (window.lpFxReadIban ? lpFxReadIban(w.iban) : (w.iban || null)), weeklyOff,',
    "IBAN düzenleme kaydı")

# ── Blok ──
s, e = t.find("<!-- LP_TOOLS_V1"), t.find("<!-- /LP_TOOLS_V1 -->")
if s >= 0 and e > s:
    t = t[:s] + block + t[e + len("<!-- /LP_TOOLS_V1 -->"):].lstrip("\n")
else:
    end = t.rfind("</body>"); assert end > 0
    t = t[:end] + block + t[end:]
open(path, "w", encoding="utf-8", newline="").write(t)
print("OK, yedek:", bak)
