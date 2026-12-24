# LP_EDGE_V1 (web): kenardan kenara + sol panel aktif satır + Çayır teması (Yağmur yerine) + gizli menüden Canlı önizleme kaldırıldı
# Kullanım: python patch-edge-v1.py public/index.html scripts/edge-v1-block.html scripts/cayir.css
import sys, re
p, blkp, cssp = sys.argv[1], sys.argv[2], sys.argv[3]
s = open(p, encoding="utf-8").read()
if "LP_EDGE_V1" in s:
    print("LP_EDGE_V1 zaten var"); sys.exit(0)
def rep(old, new, cnt=1):
    global s
    n = s.count(old)
    if n != cnt: raise SystemExit(f"{n} adet bulundu: {old[:70]}")
    s = s.replace(old, new)

# 1) Tema: Yağmur → Çayır
i = s.index("/* Yağmur */"); j = s.index("/* Sonbahar */", i)
s = s[:i] + open(cssp, encoding="utf-8").read() + s[j:]
rep('{"id": "yagmur", "label": "Yağmur", "emoji": "🌧️"}', '{"id": "cayir", "label": "Çayır", "emoji": "🌿"}')
rep("    OWNER_FUN_THEMES.splice(1, OWNER_FUN_THEMES.length - 1, ...NEW);",
    "    OWNER_FUN_THEME_ALIAS.yagmur = \"cayir\"; if (!OWNER_FUN_THEME_LEGACY_IDS.includes(\"yagmur\")) OWNER_FUN_THEME_LEGACY_IDS.push(\"yagmur\");\n"
    "    OWNER_FUN_THEMES.splice(1, OWNER_FUN_THEMES.length - 1, ...NEW);")
s = s.replace("Yıldızlı Gece, Yağmur, Sonbahar, Bahar); eski 17", "Yıldızlı Gece, Çayır, Sonbahar, Bahar); eski 17", 1)

# 2) Gizli menü: Canlı önizleme kaldır
rep("const previewBlock = (chartOk || goalOk) ? `", "const previewBlock = false ? `")

# 3) Safe-area: yerel uygulamadan gelen gerçek boşluklar (CSS değişkeni) env()'in önüne geçsin
s, n = re.subn(r"env\(safe-area-inset-(top|bottom|left|right)(\s*,\s*[^()]*?)?\)",
               lambda m: f"var(--lp-sa-{m.group(1)}, env(safe-area-inset-{m.group(1)}{m.group(2) or ''}))", s)
print("safe-area:", n)

# 4) Yeni APK (AndroidInsets) varken Capacitor StatusBar eklentisi düzeni bozmasın
rep("        await pack.StatusBar.setOverlaysWebView({ overlay: false });\n        await syncNativeStatusBar();",
    "        if (!window.AndroidInsets) await pack.StatusBar.setOverlaysWebView({ overlay: false });\n        await syncNativeStatusBar();")
rep("      if (!pack?.StatusBar || !pack?.Capacitor?.isNativePlatform?.()) return;\n      const chrome = (typeof currentThemeChrome",
    "      if (!pack?.StatusBar || !pack?.Capacitor?.isNativePlatform?.()) return;\n      if (window.AndroidInsets) return; // LP_EDGE_V1: çubukları yerel taraf yönetir\n      const chrome = (typeof currentThemeChrome")
# 5) UX4: durum çubuğunu artık gizleme (eski APK'da tema renginde görünür, yeni APK'da şeffaf)
rep("  function hideBars() { const S = sb(); if (S && S.hide) { try { S.hide().catch(() => {}); } catch (e) {} } }",
    "  function hideBars() { if (window.AndroidInsets) return; const S = sb(); if (S && S.show) { try { S.show().catch(() => {}); } catch (e) {} } } // LP_EDGE_V1: gizleme yerine göster")

# 6) Blok
blk = open(blkp, encoding="utf-8").read()
k = s.rfind("</body>")
s = s[:k] + blk + "\n" + s[k:]
open(p, "w", encoding="utf-8", newline="").write(s)
print("LP_EDGE_V1 eklendi")
