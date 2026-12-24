# LP_TIDY_V4: Personel formunda artış kutuları, açılır Ay görünümü ayarı, Günlük Özet sığması,
# İzinler boş durumu, tek ad "Saat Düzeltme Talebi", Kart Vitrini Görünüm sekmesinde.
# Kullanım: python patch-tidy-v4.py <index.html> [functions/index.js]  (LP_TIDY_V3'ten sonra, bir kez)
import sys, pathlib
def load(path):
    raw = pathlib.Path(path).read_bytes().decode("utf-8")
    return raw.replace("\r\n", "\n"), "\r\n" in raw
def save(path, s, crlf):
    pathlib.Path(path).write_bytes((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
s, crlf = load(sys.argv[1])
if "LP_TIDY_V4" in s:
    sys.exit("LP_TIDY_V4 zaten uygulanmış")
def rep(old, new, n=1):
    global s
    assert s.count(old) == n, (s.count(old), old[:90])
    s = s.replace(old, new)

# 9) Artış türü + sayı: dar yerde alt alta
for k in ("ot", "woff"):
    rep('<div style="display:flex;gap:8px;">\n          <select id="emp-%s-mode" style="flex:0 0 120px;">' % k, '<div class="emp-boost">\n          <select id="emp-%s-mode">' % k)
    rep('<div style="display:flex;gap:8px;">\n            <select id="emp-%s-mode" style="flex:0 0 120px;">' % k, '<div class="emp-boost">\n            <select id="emp-%s-mode">' % k)
    rep('<input type="number" id="emp-%s-value" min="0" step="0.01" value="0" placeholder="0" style="flex:1;"/>' % k, '<input type="number" id="emp-%s-value" min="0" step="0.01" value="0" placeholder="0" inputmode="decimal"/>' % k)
rep('placeholder="0" style="flex:1;"/>', 'placeholder="0" inputmode="decimal"/>', 2)
rep('<div class="two-col gap-10">\n      <div class="field">\n        <label>Fazla Mesai Ücret Artışı</label>', '<div class="two-col gap-10 emp-boosts">\n      <div class="field">\n        <label>Fazla Mesai Ücret Artışı</label>')

# 13) Ay görünümü / Gün satırlarım: açılır bölümler
rep('''      const tagSec = `<div class="mrs-lbl">Durum etiketi stili (Fazla mesai, Eksik…)</div>''', '''      const tagSec = `<div class="mrs-lbl">Etiket stili</div>''')
rep('''</button>
        </div>${stf.icon ? `<div class="st-ic-grid">${icoSel}</div>` : ""}
        <div class="mrs-lbl">Satır ortasındaki etiketler (İzin, Haftalık izin, Özel vardiya, Resmi tatil…)</div>''', '''</button>
        </div>${stf.icon ? `<div class="st-ic-grid">${icoSel}</div>` : ""}`;
      const midSec = `<div class="mlc-hint">İzin, haftalık izin, özel vardiya ve resmi tatil etiketleri.</div>''')
rep('''      const head = `<div class="mrs-sec"><div class="mrs-lbl">Satır stili</div><div class="anim-opts mrs-opts">${styleBtns}</div>
        <div class="mrs-lbl">Gün yazısı (tarih ve gün adı)</div><div class="anim-opts mrs-opts mrs-opts2">''', '''      const nameOf = (list, id) => (list.find(x => x.id === id) || {}).name || "";
      const sec = (id, title, val, body) => `<div class="mlc-sec${window._mlcOpen === id ? " open" : ""}" data-s="${id}">
          <button type="button" class="mlc-sec-hd" aria-expanded="${window._mlcOpen === id}" onclick="toggleMlcSec(this)"><b>${title}</b><span>${val}</span><i>›</i></button>
          <div class="mlc-sec-body">${body}</div></div>`;
      const textSec = `<div class="anim-opts mrs-opts mrs-opts2">''')
rep('''        </div>${tagSec}<div class="mrs-lbl">Renkler</div></div>`;
      root.innerHTML = head + rows.map(''', '''        </div>`;
      const dots = rows.map(([k]) => `<em style="background:${escHtml(mc[k])}"></em>`).join("");
      root.innerHTML = sec("style", "Satır stili", nameOf(MONTH_ROW_STYLES, mrsCur), `<div class="anim-opts mrs-opts">${styleBtns}</div>`)
        + sec("text", "Gün yazısı", mtcOn ? "Renkli" : "Normal", textSec)
        + sec("tag", "Durum etiketi", nameOf(MONTH_TAG_STYLES, tagCur) + " · " + nameOf(LP_STATUS_TEXT_MODES, stf.text), tagSec)
        + sec("mid", "Orta etiketler", midOn ? nameOf(MONTH_TAG_STYLES, midSt) : "Gizli", midSec)
        + sec("colors", "Renkler", dots, rows.map(''')
rep('''onchange="setMonthLineColor('${k}', this.value)"/></label>`).join("")
        + `<div class="mlc-foot">''', '''onchange="setMonthLineColor('${k}', this.value)"/></label>`).join(""))
        + `<div class="mlc-foot">''')
rep('''    function renderMonthLineColorsCard() {
''', '''    /** LP_TIDY_V4: bölümler tek tek açılır; seçim yapınca yeniden çizilse de açık kalan hatırlanır */
    function toggleMlcSec(btn) {
      const sec = btn.closest(".mlc-sec"), open = !sec.classList.contains("open");
      window._mlcOpen = open ? sec.dataset.s : "";
      sec.parentElement.querySelectorAll(".mlc-sec").forEach(x => {
        x.classList.toggle("open", open && x === sec);
        x.querySelector(".mlc-sec-hd").setAttribute("aria-expanded", String(open && x === sec));
      });
    }
    function renderMonthLineColorsCard() {
''')
rep('<div class="card-title">🎨 Ay görünümü renkleri</div>\n              <div class="mlc-hint">Ay görünümünde günlerin arasındaki çizgi, günün durumuna göre bu renkte parlar.</div>', '<div class="card-title">🎨 Ay görünümü renkleri</div>')

rep('izin türünün rengini kullanır (yukarıdaki İzin Türleri).', 'izin türünün rengini kullanır.')

# 15) İzinler: kayıt yoksa tek satır
rep('''${chips ? `<div class="leaves-chips">${chips}</div>` : `<div style="font-size:12px;color:var(--text3);">Bu dönemde izin yok</div>`}`;''', '''<div class="leaves-chips">${chips}</div>`;''')
rep('''      if (!visible.length) {
        el.innerHTML = `<div style="font-size:12px;color:var(--text3);font-style:italic;padding:8px 0;">''', '''      // Şube bölümlerinde başlık ortak olduğu için yalnız tekli görünümde gizlenir
      if (title) title.style.display = visible.length || _viewBranchScope ? "" : "none";
      if (!visible.length) {
        if (summary && !_viewBranchScope) summary.innerHTML = "";
        el.innerHTML = `<div style="font-size:13px;color:var(--text3);padding:8px 0;">''')

# 16) Saat talebinin tek adı
rep('                  Saat Talebi\n                </button>', '                  Saat Düzeltme\n                </button>')
rep('⏱ Saat Talebi</span>', '⏱ Saat Düzeltme</span>')
rep('SAAT DÜZENLEMESİ TALEP ET', 'SAAT DÜZELTME TALEBİ')
s = s.replace("Saat Düzenleme Talebi", "Saat Düzeltme Talebi").replace("saat düzenleme tale", "saat düzeltme tale").replace("Saat düzenleme ", "Saat düzeltme ")
rep('İzin, avans veya saat talebin olduğunda', 'İzin, avans veya saat düzeltme talebin olduğunda')
rep('Onay bekleyen avans ve saat talebi bildirimleri.', 'Onay bekleyen avans ve saat düzeltme bildirimleri.')

# 16) Kart Vitrini ayrı sekme değil, Görünüm'ün içinde
rep('"my-row-prefs-card": "gorunum",', '"my-row-prefs-card": "gorunum", "lp-vitrin-card": "gorunum",')
rep('hint: "Tema, renkler, yazı tipi ve animasyonlar."', 'hint: "Tema, renkler, yazı tipi, animasyonlar ve kart vitrini."')
rep('prof.insertAdjacentElement("afterend", card);', '(document.getElementById("font-settings-card") || prof).insertAdjacentElement("afterend", card);')
a = s.index("  const VIT_SVG = '<svg"); b = s.index("    w.__lpux5 = true;\n    window.lpApplySettingsGroups = w;\n  }\n", a)
s = s[:a] + s[b + len("    w.__lpux5 = true;\n    window.lpApplySettingsGroups = w;\n  }\n"):]
rep('    patchSettingsGroups();\n', '')
rep('window.lpApplySettingsGroups(window.__lpSetCur);', 'window.lpApplySettingsGroups();')

BLOCK = '''<!-- LP_TIDY_V4: artış kutuları, açılır Ay görünümü ayarı, Günlük Özet sığması -->
<style id="lp-tidy-v4">
  .emp-boost { display: flex; flex-wrap: wrap; gap: 8px; }
  .emp-boost > select { flex: 1 1 120px; min-width: 0; }
  .emp-boost > input { flex: 1 1 90px; min-width: 0; }
  .emp-boosts { align-items: end; }
  #mp-motto { width: 100%; box-sizing: border-box; min-height: 42px; padding: 0 12px; border: 1px solid var(--border); border-radius: 10px; background: var(--bg3); color: var(--text); font: inherit; font-size: 14px; }
  .mlc-sec { border-bottom: 1px solid var(--lp-hair); }
  .mlc-sec-hd { width: 100%; min-height: 46px; display: flex; align-items: center; gap: 10px; padding: 0; border: 0; background: none; color: var(--text); font: inherit; text-align: left; cursor: pointer; }
  .mlc-sec-hd b { flex: 1; font-size: 13px; }
  .mlc-sec-hd span { font-size: 12px; color: var(--text3); display: inline-flex; gap: 5px; }
  .mlc-sec-hd em { width: 12px; height: 12px; border-radius: 50%; }
  .mlc-sec-hd i { font-style: normal; font-size: 18px; color: var(--text3); transition: transform .18s; }
  .mlc-sec.open .mlc-sec-hd i { transform: rotate(90deg); }
  .mlc-sec-body { display: none; padding: 2px 0 14px; }
  .mlc-sec.open .mlc-sec-body { display: block; }
  .mlc-sec-body > .mrs-lbl:first-child { margin-top: 0; }
  .mlc-sec-body > .mlc-row:last-child { border-bottom: 0; }
  @media (max-width: 600px) {
    [data-pdb-wid="summary"] .pdb-stat-row > div { padding: 10px 6px !important; }
    [data-pdb-wid="summary"] .pdb-stat-row > div:nth-child(2) { flex-grow: 1.5 !important; }
    [data-pdb-wid="summary"] .pdb-stat-row .stat-value-wrap { font-size: clamp(14px, 4.3vw, 17px) !important; }
  }
</style>
<!-- /LP_TIDY_V4 -->

'''
i = s.rindex("</body>")
s = s[:i] + BLOCK + s[i:]
save(sys.argv[1], s, crlf)
if len(sys.argv) > 2:  # iki bildirim de aynı adı kullansın (fonksiyon yayını gerekir)
    s, crlf = load(sys.argv[2])
    rep('title = "Saat Düzenleme Talebi";', 'title = "Saat Düzeltme Talebi";')
    rep('günü için saat düzenleme talebiniz', 'günü için saat düzeltme talebiniz')
    save(sys.argv[2], s, crlf)
print("LP_TIDY_V4 uygulandı")
