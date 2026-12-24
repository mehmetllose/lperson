# LP_TIDY_V6: çok yer kaplayan bölümleri daraltır; vardiya süresini giriş/çıkıştan otomatik hesaplar (LP_TPL_HOURS_V1).
# Kullanım: python patch-tidy-v6.py <index.html> <tidy-v6-block.html>  (LP_TIDY_V5'ten sonra; tekrar çalıştırılabilir)
import re, sys, pathlib
p = pathlib.Path(sys.argv[1])
raw = p.read_bytes().decode("utf-8")
block = pathlib.Path(sys.argv[2]).read_bytes().decode("utf-8").replace("\r\n", "\n")
crlf = "\r\n" in raw
s = raw.replace("\r\n", "\n")
if "LP_TIDY_V5" not in s:
    sys.exit("Önce LP_TIDY_V5 uygulanmalı")

def rep(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:80])
    s = s.replace(old, new)

if "LP_TPL_HOURS_V1" not in s:
    field = '<div class="field"><label>Günlük Beklenen Çalışma (saat)</label><input type="number" id="%s-hours" min="0" max="24" step="0.5" value="${%s?.expectedHours??8}"/></div>'
    rep(field % ("tpl", "t"), '${autoHoursFieldHtml("tpl", t)}')
    rep(field % ("wp", "existing"), '${autoHoursFieldHtml("wp", existing || { startTime: "09:00", endTime: "18:00" })}')
    for pre, a, b in (("tpl", "t?.startTime||\"\"", "t?.endTime||\"\""), ("wp", "existing?.startTime||\"09:00\"", "existing?.endTime||\"18:00\"")):
        rep('id="%s-start" value="${%s}"/>' % (pre, a), 'id="%s-start" value="${%s}" oninput="syncAutoHours(\'%s\')" onchange="syncAutoHours(\'%s\')"/>' % (pre, a, pre, pre))
        rep('id="%s-end" value="${%s}"/>' % (pre, b), 'id="%s-end" value="${%s}" oninput="syncAutoHours(\'%s\')" onchange="syncAutoHours(\'%s\')"/>' % (pre, b, pre, pre))
    rep('    function _buildShiftTemplateModalHtml(t) {\n', '''    // LP_TPL_HOURS_V1: çalışma süresi elle girilmez, giriş ve çıkış saatinden hesaplanır
    function autoShiftHours(start, end) {
      const h = shiftHours(start, end);
      return h > 0 ? Math.round(h * 100) / 100 : null;
    }
    function autoHoursInfo(auto, saved) {
      if (auto == null) return { v: "—", h: "Giriş ve çıkış saatini girince hesaplanır" };
      if (Math.abs(saved - auto) < 0.02) return { v: fmtH(auto), h: "Giriş ve çıkıştan hesaplandı" };
      return { v: fmtH(saved), h: "Kayıtlı süre. Giriş ve çıkışa göre " + fmtH(auto), fix: true };
    }
    function autoHoursFieldHtml(prefix, t) {
      const auto = autoShiftHours(t?.startTime, t?.endTime);
      const saved = Number(t?.expectedHours) > 0 ? Number(t.expectedHours) : auto ?? 8; // eski şablonun süresi kendiliğinden değişmez
      const i = autoHoursInfo(auto, saved);
      return `<div class="field"><label>Günlük Çalışma Süresi</label>
          <div style="display:flex;align-items:center;gap:10px;min-height:42px;">
            <b id="${prefix}-hours-v" style="font-size:18px;white-space:nowrap;">${i.v}</b>
            <span id="${prefix}-hours-h" style="flex:1;font-size:12px;color:var(--text3);line-height:1.4;">${i.h}</span>
            <button type="button" class="btn btn-secondary btn-sm" id="${prefix}-hours-fix" onclick="syncAutoHours('${prefix}')" style="display:${i.fix ? "" : "none"};">Güncelle</button>
          </div>
          <input type="hidden" id="${prefix}-hours" value="${saved}"/></div>`;
    }
    function syncAutoHours(prefix) {
      const el = x => document.getElementById(prefix + "-" + x);
      const auto = autoShiftHours(el("start").value, el("end").value);
      if (auto != null) el("hours").value = auto;
      const i = autoHoursInfo(auto, auto);
      el("hours-v").textContent = i.v;
      el("hours-h").textContent = i.h;
      el("hours-fix").style.display = "none";
    }
    function _buildShiftTemplateModalHtml(t) {
''')
    rep('<span>⌛ ${t.expectedHours}s</span>', '<span>⌛ ${fmtH(t.expectedHours)}</span>')
    rep('>⌛ ${t.expectedHours}s/gün</span>', '>⌛ ${fmtH(t.expectedHours)}/gün</span>')
    rep('          color: "#64748b",\n          expectedHours: 8,\n', '          color: "#64748b",\n          expectedHours: autoShiftHours(startTime, endTime) || 8,\n')

s = re.sub(r"<!-- LP_TIDY_V6:.*?<!-- /LP_TIDY_V6 -->\n\n", "", s, flags=re.S)
i = s.rindex("</body>")
s = s[:i] + block + s[i:]
p.write_bytes((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("LP_TIDY_V6 uygulandı")
