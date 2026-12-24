# LP_CORNER_V1: Gizli Köşe düzeni, vitrin seçenekleri, kar yağışlı Kar teması, koyu Bahar teması, yeni uygulama ikonları.
# Kullanım: python patch-corner-v1.py <index.html> <corner-v1-block.html>
# LP_TIDY_V6 ve LP_GOAL_V4'ten sonra; kaynak değişiklikleri bir kez uygulanır, stil bloğu her çalıştırmada yenilenir.
import re, sys, pathlib
p = pathlib.Path(sys.argv[1])
raw = p.read_bytes().decode("utf-8")
block = pathlib.Path(sys.argv[2]).read_bytes().decode("utf-8").replace("\r\n", "\n")
crlf = "\r\n" in raw
s = raw.replace("\r\n", "\n")
for need in ("LP_TIDY_V6", "LP_GOAL_V4"):
    if need not in s:
        sys.exit("Önce " + need + " uygulanmalı")

def rep(old, new, n=1):
    global s
    assert s.count(old) == n, (s.count(old), old[:90])
    s = s.replace(old, new)

def cut(start, end, new):
    global s
    assert s.count(start) == 1, (s.count(start), start[:80])
    a = s.index(start); b = s.index(end, a)
    s = s[:a] + new + s[b:]

if "UPROF_FRAMES" not in s:
    # ── Vitrin verisi ──
    for k in ("ember", "forest", "candy"):  # seçiciden kalktı; daha önce seçmiş olanlarda çalışmaya devam eder
        s, n = re.subn(r"(      %s: \{ label: \"[^\"]+\", a: \"#[0-9a-f]+\", b: \"#[0-9a-f]+\") \}" % k, r"\1, old: true }", s)
        assert n == 1, k
    rep('    const UPROF_PATTERNS = {', '''    const UPROF_FRAMES = { ring: "Halka", double: "Çift halka", dash: "Kesik çizgi", glow: "Işıltı", soft: "Yumuşak kare", none: "Yok" };
    const UPROF_NAMES = { plain: "Düz", grad: "Renkli", hand: "El yazısı", serif: "Klasik", mono: "Daktilo" };
    const UPROF_FX = { shine: "Parıltı", snow: "Kar", bubble: "Baloncuk", confetti: "Konfeti", none: "Yok" };
    const UPROF_EMOJIS = ["", "☕", "🎧", "🔥", "⚡", "🌙", "🚀", "🎮", "⚽", "🐱", "🌸", "😎", "💪"];
    /** Kullanıcı belgesindeki vitrin stillerini okur; bilinmeyen değer varsayılana döner */
    function upfStyleOf(u) {
      const pick = (map, v, def) => map[String(v || "")] ? String(v) : def;
      return {
        frame: pick(UPROF_FRAMES, u.profileFrame, "ring"),
        nameStyle: pick(UPROF_NAMES, u.profileNameStyle, "plain"),
        fx: pick(UPROF_FX, u.profileFx, "shine"),
        emoji: UPROF_EMOJIS.includes(u.profileEmoji) ? u.profileEmoji : ""
      };
    }
    function upfStyleCls(o) { return `pfr-${o.frame} pfn-${o.nameStyle} pfx-${o.fx}`; }
    const UPROF_PATTERNS = {''')
    rep('tier: upfTierOf(lv), pinned, motto };', 'tier: upfTierOf(lv), pinned, motto, ...upfStyleOf(u) };')
    # ── Profil kartı ──
    rep('<div class="uprof-hero pftier-${look.tier} pfpat-${look.pattern}"', '<div class="uprof-hero pftier-${look.tier} pfpat-${look.pattern} ${upfStyleCls(look)}"')
    rep('          <i class="uprof-sheen" aria-hidden="true"></i>\n', '          <i class="uprof-sheen" aria-hidden="true"></i><i class="pf-fx" aria-hidden="true"></i>\n')
    rep('<div class="uprof-name">${escHtml(u.name || "—")}</div>', '<div class="uprof-name"><span class="pf-name">${escHtml(u.name || "—")}</span>${look.emoji ? " " + look.emoji : ""}</div>')
    # ── Vitrin düzenleyici ──
    rep('        pins: Array.isArray(me.profilePinned) ? me.profilePinned.filter(x => typeof x === "string").slice(0, 3) : []\n      };',
        '        pins: Array.isArray(me.profilePinned) ? me.profilePinned.filter(x => typeof x === "string").slice(0, 3) : [],\n        ...upfStyleOf(me)\n      };')
    rep('profilePinned: s.pins, profileMotto: s.motto }, lv);', 'profilePinned: s.pins, profileMotto: s.motto, profileFrame: s.frame, profileNameStyle: s.nameStyle, profileFx: s.fx, profileEmoji: s.emoji }, lv);')
    rep('const presets = Object.entries(UPROF_COVERS).map(', 'const presets = Object.entries(UPROF_COVERS).filter(([id, o]) => !o.old || s.cover === id).map(')
    rep('      const pinBtns = earned.map(b => {', '''      const styleRow = (key, map) => `<div class="mp-pat-row" data-f="${key}">${Object.entries(map).map(([id, label]) => `<button type="button" class="mp-pat${s[key] === id ? " on" : ""}" onclick="pickProfileStyle('${key}','${id}')">${label}</button>`).join("")}</div>`;
      const emojiRow = `<div class="mp-pat-row mp-emoji-row" data-f="emoji">${UPROF_EMOJIS.map(e => `<button type="button" class="mp-pat${s.emoji === e ? " on" : ""}" onclick="pickProfileStyle('emoji','${e}')">${e || "Yok"}</button>`).join("")}</div>`;
      const pinBtns = earned.map(b => {''')
    rep('<div class="mp-preview pftier-${look.tier} pfpat-${look.pattern}" id="mp-preview" style="--pf-a:${look.a};--pf-b:${look.b};">',
        '<div class="mp-preview pftier-${look.tier} pfpat-${look.pattern} ${upfStyleCls(look)}" id="mp-preview" style="--pf-a:${look.a};--pf-b:${look.b};"><i class="pf-fx" aria-hidden="true"></i>')
    rep('<b id="mp-preview-name">${escHtml(me.name || "")}</b>', '<b id="mp-preview-name"><span class="pf-name">${escHtml(me.name || "")}</span>${s.emoji ? " " + s.emoji : ""}</b>')
    rep('<span>Kapak, desen, rozet ve kısa sözünü seç. Profilinde ve patronun açtığı kartta görünür.</span>', '<span>Kartını kendine göre düzenle. Profilinde ve patronun açtığı kartta görünür.</span>')
    rep('          <div class="mp-show-field"><label>Kısa söz</label>', '''          <div class="mp-show-field"><label>Efekt</label>${styleRow("fx", UPROF_FX)}</div>
          <div class="mp-show-field"><label>Fotoğraf çerçevesi</label>${styleRow("frame", UPROF_FRAMES)}</div>
          <div class="mp-show-field"><label>Ad stili</label>${styleRow("nameStyle", UPROF_NAMES)}</div>
          <div class="mp-show-field"><label>Adın yanındaki simge</label>${emojiRow}</div>
          <div class="mp-show-field"><label>Kısa söz</label>''')
    rep('    function toggleProfilePin(id) {', '''    function pickProfileStyle(key, val) {
      const me = (DB.users || []).find(x => x.id === currentUser.id) || currentUser;
      _myProfileDraftShow = { ...myProfileShowState(me), [key]: val };
      renderMyProfileCard();
    }
    function toggleProfilePin(id) {''')
    rep('pattern: "none", motto: "", pins: [] };', 'pattern: "none", motto: "", pins: [], ...upfStyleOf({}) };')
    rep('        upd.profilePinned = s.pins.slice(0, 3);\n', '''        upd.profilePinned = s.pins.slice(0, 3);
        upd.profileFrame = s.frame;
        upd.profileNameStyle = s.nameStyle;
        upd.profileFx = s.fx;
        upd.profileEmoji = s.emoji;
''')
    rep('''      fold("vitrin", sc, "motto",''', '''      const pat = key => [f('[data-f="' + key + '"]')], on = key => () => txt(sc, '[data-f="' + key + '"] .on');
      fold("vitrin", sc, "fx", "Efekt", pat("fx"), on("fx"));
      fold("vitrin", sc, "frame", "Fotoğraf çerçevesi", pat("frame"), on("frame"));
      fold("vitrin", sc, "name", "Ad stili", pat("nameStyle"), on("nameStyle"));
      fold("vitrin", sc, "emoji", "Adın yanındaki simge", pat("emoji"), on("emoji"));
      fold("vitrin", sc, "motto",''')

    # ── Kar teması: kar yağışı bu temada her mevsim; sabit noktalar kalktı ──
    rep('      if (!isOn() || !isSnowSeason() || reduced.matches) return "off";', '      if (!isOn() || !(isSnowSeason() || karTheme()) || reduced.matches) return "off";')
    rep('  const isOn = () => { try { return localStorage.getItem(KEY)', '''  // Gizli Köşe'deki Kar teması seçiliyken mevsime bakılmaz
  const karTheme = () => typeof currentUser !== "undefined" && !!currentUser && !!document.querySelector("#app-screen.dash-theme-kar, .dash-themed-root.dash-theme-kar");
  const isOn = () => { try { return localStorage.getItem(KEY)''')
    s, n = re.subn(r"(#app-screen\.dash-theme-app-wide\.dash-theme-kar \{ background:).*?(linear-gradient\(170deg)", r"\1\2", s)
    assert n == 1
    # ── Bahar: beyaz yerine koyu gül kurusu ──
    a = s.index("/* Bahar */\n"); b = s.index("</style>", a); c = s[a:b]
    for o, w in (("--bg:#fbf5f6; --bg2:#ffffff; --bg3:#fdecef; --bg4:#f8dbe1; --border:#f2c4cf; --border2:#e59bb0; --text:#3d2a33; --text2:#5e4550; --text3:#86707a; --text4:#a8949d; --accent:#e11d74; --accent2:#be185d;",
                  "--bg:#2a1924; --bg2:#38222f; --bg3:#472b3b; --bg4:#573649; --border:#c98aa3; --border2:#a5687f; --text:#fff1f5; --text2:#f3d3de; --text3:#d3a8b8; --text4:#a97f90; --accent:#ff9ec1; --accent2:#f472a6;"),
                 ("background:#ffffff !important; border:1px solid #f4d2da !important;", "background:rgba(56,34,47,.94) !important; border:1px solid rgba(255,190,212,.32) !important;"),
                 ("box-shadow:0 6px 16px rgba(229,155,176,.18) !important;", "box-shadow:0 8px 20px rgba(15,5,12,.35) !important;"),
                 ("rgba(244,114,182,.28) 0 3px", "rgba(255,158,193,.2) 0 3px"), ("rgba(134,239,172,.3) 0 2.5px", "rgba(160,220,170,.18) 0 2.5px"),
                 ("linear-gradient(160deg,#fff5f7,#fdf2f8 50%,#f0fdf4)", "linear-gradient(165deg,#3a2030,#2a1924 50%,#22291f)"),
                 ("background:#fdeef2; border-color:#f2c4cf;", "background:rgba(38,22,32,.95); border-color:rgba(255,190,212,.28);"),
                 (".nav-item { color:#5e4550 !important; }", ".nav-item { color:#f3d3de !important; }"),
                 ("background:#f472b6 !important; color:#ffffff !important;", "background:#ff9ec1 !important; color:#3a1426 !important;"),
                 ("background:#fdecef !important; border:1.5px solid #f2c4cf !important;", "background:#472b3b !important; border:1.5px solid #a5687f !important;"),
                 ("linear-gradient(135deg,#f9a8d4,#ec4899); color:#ffffff;", "linear-gradient(135deg,#ffc2d8,#ff8fb8); color:#3a1426;"),
                 (".btn-secondary { background:#ffffff; border-color:#f2c4cf;", ".btn-secondary { background:#472b3b; border-color:#a5687f;"),
                 ("linear-gradient(135deg,#fff1f5,#fce7f3,#dcfce7); color:#3d2a33; border-color:#f2c4cf;", "linear-gradient(135deg,#5a3046,#38222f 60%,#33452f); color:#ffd3e2; border-color:#ff9ec1;")):
        assert c.count(o) == 1, o
        c = c.replace(o, w)
    s = s[:a] + c.replace("#3d2a33", "#fff1f5").replace("color-mix(in srgb,#f2c4cf 30%", "color-mix(in srgb,#c98aa3 30%") + s[b:]

    # ── Uygulama ikonları ──
    cut("      // 1.1.46: yeni APK (ikon API 2)", "    ];\n", '''      { id: "pastel", name: "Pastel", api: 2 },
      // 1.1.85 APK (ikon API 3): eski ikonların yerine geldi; kimlikler aynı kaldı ki seçili ikon telefonda kaybolmasın
      { id: "neon", name: "Okyanus", img: "okyanus", api: 3 },
      { id: "sunset", name: "Kış", img: "kis", api: 3 },
      { id: "line", name: "Kağıt", img: "kagit", api: 3 },
      { id: "gold", name: "Orman", img: "orman", api: 3 },
      { id: "retro", name: "Gece", img: "gece", api: 3 },
''')
    rep('/** Eski APK (ikon API 1) yalnız Varsayılan / Karanlık destekler */', '/** Her APK yalnız kendi içinde bulunan ikonları gösterir */')
    rep('return v >= 2 ? LP_APP_ICONS : LP_APP_ICONS.filter(o => o.id === "default" || o.id === "dark");', 'return LP_APP_ICONS.filter(o => (o.api || 1) <= v);')
    rep('<img src="app-icons/app-icon-${o.id}.png"', '<img src="app-icons/app-icon-${o.img || o.id}.png"')

    # ── Gizli Köşe ──
    a = s.index("    function buildOwnerFunHubHtml() {"); b = s.index("    function ownerFunToggleTransparent(el) {", a)
    old = s[a:b]
    m = re.search(r'\$\{goalOk \? `(<div id="ofun-goal-sec".*?\n        </div>)` : ""\}', old, re.S)
    assert m, "ofun-goal-sec"
    goal = m.group(1)
    t = '🎯 Aylık hedef</div><div style="font-size:11px;color:var(--text3);margin-top:2px;">Ana ekrana kart ekle</div>'
    assert goal.count(t) == 1
    goal = goal.replace(t, 'Ana ekranda göster</div>')
    t = """onclick="this.classList.toggle('on')" role"""
    assert goal.count(t) == 1
    goal = goal.replace(t, """onclick="this.classList.toggle('on');lpHubPaint()" role""")
    s = s[:a] + '''    let _lpHubOpen = "theme";
    function lpHubSec(id, title, body) {
      const on = _lpHubOpen === id;
      return `<div class="mlc-sec${on ? " open" : ""}" data-s="${id}"><button type="button" class="mlc-sec-hd" aria-expanded="${on}" onclick="lpHubToggle(this)"><b>${title}</b><span data-hub-val="${id}"></span><i>›</i></button><div class="mlc-sec-body">${body}</div></div>`;
    }
    function lpHubToggle(btn) {
      const sec = btn.closest(".mlc-sec");
      _lpHubOpen = sec.classList.contains("open") ? "" : sec.dataset.s;
      sec.closest(".lp-hub").querySelectorAll(".mlc-sec").forEach(x => {
        const on = x.dataset.s === _lpHubOpen;
        x.classList.toggle("open", on);
        x.querySelector(".mlc-sec-hd").setAttribute("aria-expanded", String(on));
      });
    }
    /** Kapalı satırlarda görünen değerler */
    function lpHubPaint() {
      const set = (id, v) => { const e = document.querySelector('[data-hub-val="' + id + '"]'); if (e) e.textContent = v; };
      const th = OWNER_FUN_THEMES.find(t => t.id === (document.getElementById("ofun-theme")?.value || "default"));
      set("theme", th ? th.label : "");
      set("goal", document.getElementById("ofun-goal-sw")?.classList.contains("on") ? "Açık" : "Kapalı");
    }
    function lpHubSwitch(id, on, title, desc, onclick) {
      return `<div class="lp-hub-row"><div><b>${title}</b><small>${desc}</small></div><div class="wsp-switch pdb-switch-sm ${on ? "on" : ""}" id="${id}" onclick="${onclick}" role="switch"><div class="wsp-switch-knob"></div></div></div>`;
    }
    function lpHubThemeSec(p, transOk) {
      const themes = OWNER_FUN_THEMES.map(t =>
        `<button type="button" class="owner-fun-theme-btn${p.dashTheme === t.id ? " on" : ""}" data-theme="${t.id}" onclick="ownerFunPickTheme('${t.id}',this)"><span class="emoji">${t.emoji}</span>${escHtml(t.label)}</button>`
      ).join("");
      return lpHubSec("theme", "🎨 Tema", `<div class="owner-fun-theme-grid">${themes}</div>
          <input type="hidden" id="ofun-theme" value="${escHtml(p.dashTheme || "default")}"/>
          <div id="ofun-beach-waves-row" style="display:none;"></div>`)
        + lpHubSwitch("ofun-appwide-sw", p.themeAppWide, "🌐 Tema her sayfada", "Kapalıyken yalnız ana ekranda görünür", "ownerFunToggleThemeAppWide(this)")
        + (transOk ? lpHubSwitch("ofun-transparent-sw", p.transparentCards, "🔲 Şeffaf çerçeveler", "Kartların arka planı saydam olur", "ownerFunToggleTransparent(this)") : "");
    }
    function lpHubQrSec() {
      const qr = buildQrWidgetSettingsHtml();
      return qr ? `<div class="lp-hub-lbl">Telefon ana ekranı</div>` + lpHubSec("qr", "📱 QR widget'ı", `<div class="lp-hub-qr">${qr}</div>`) : "";
    }
    function buildOwnerFunHubHtml() {
      const p = loadOwnerFunPrefs();
      const hub = hasAdvFeature(currentUser, "funHub");
      const chartOk = hasAdvFeature(currentUser, "chart7d");
      const goalOk = hasAdvFeature(currentUser, "goalCard");
      const goalSec = goalOk ? `''' + goal + '''` : "";
      setTimeout(lpHubPaint, 0);
      return `<div class="lp-hub">
        ${hub ? `<div class="lp-hub-lbl">Görünüm</div>` + lpHubThemeSec(p, hasAdvFeature(currentUser, "transparentCards")) : '<input type="hidden" id="ofun-theme" value="default"/>'}
        ${chartOk || goalOk ? `<div class="lp-hub-lbl">Ana ekran kartları</div>` : ""}
        ${chartOk ? lpHubSwitch("ofun-chart-sw", p.chart7d, "📈 Son 7 gün grafiği", "Ana ekrana kart ekler", "this.classList.toggle('on')") : ""}
        ${goalOk ? lpHubSec("goal", "🎯 Aylık hedef", goalSec) : ""}
        ${lpHubQrSec()}
      </div>`;
    }

''' + s[b:]
    a = s.index("    function buildPatronThemePickerHtml() {"); b = s.index("    function openPatronThemePicker() {", a)
    s = s[:a] + '''    function buildPatronThemePickerHtml() {
      setTimeout(lpHubPaint, 0);
      return `<div class="lp-hub">${lpHubThemeSec(loadOwnerFunPrefs(), true)}${lpHubQrSec()}</div>
        <div style="font-size:12px;color:var(--text3);margin-top:12px;line-height:1.5;">Bu menü, sol paneldeki profil simgesine 5 kez hızlı dokununca açılır.</div>`;
    }

''' + s[b:]
    rep('''      if (row) row.style.display = "none";
      applyOwnerDashTheme(id);
''', '''      if (row) row.style.display = "none";
      lpHubPaint();
      applyOwnerDashTheme(id);
''')

s = re.sub(r"<!-- LP_CORNER_V1:.*?<!-- /LP_CORNER_V1 -->\n\n", "", s, flags=re.S)
i = s.rindex("</body>")
s = s[:i] + block + s[i:]
p.write_bytes((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("LP_CORNER_V1 uygulandı")
