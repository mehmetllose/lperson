# LP_THEMES_TOP_V1: gizli menüde (Gizli Köşe + patron tema menüsü) temalar en üstte
# Kullanım: python patch-themes-top-v1.py public/index.html
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
if "LP_THEMES_TOP_V1" in s:
    print("zaten var"); sys.exit(0)
# 1) Gizli Köşe
intro = '      return `<div style="font-size:12px;color:var(--text3);margin-bottom:10px;line-height:1.55;">✨ Kart temaları, şeffaf çerçeve, grafik ve aylık hedef buradan yönetilir.</div>\n'
a = s.index(intro)
h0 = s.index("        ${hub ? `<div style=\"font-size:12px;font-weight:700;color:var(--text);margin-bottom:6px;\">Ana ekran teması</div>", a)
endtok = "` : '<input type=\"hidden\" id=\"ofun-theme\" value=\"default\"/>'}\n"
h1 = s.index(endtok, h0) + len(endtok)
hubpart = s[h0:h1]
assert h1 - a < 6000
s = s[:h0] + s[h1:]
introline = intro[len("      return `"):]
hubpart = hubpart.replace("border-top:1px solid var(--border);margin-top:4px;", "border-top:1px solid var(--border);border-bottom:1px solid var(--border);margin:4px 0 10px;", 1)
s = s.replace(intro, "      return `<!-- LP_THEMES_TOP_V1 -->\n" + hubpart + "        " + introline, 1)
# 2) Patron tema menüsü: bilgi satırı temaların altına
old = '''      return `<div style="font-size:12px;color:var(--text3);margin-bottom:12px;line-height:1.5;">Sol paneldeki profil simgesine <b>5 kez hızlı</b> dokunarak bu menüyü açabilirsiniz.</div>
        <div class="owner-fun-theme-grid">${themes}</div>
'''
assert s.count(old) == 1
s = s.replace(old, '''      return `<div class="owner-fun-theme-grid">${themes}</div>
        <div style="font-size:12px;color:var(--text3);margin-top:10px;line-height:1.5;">Sol paneldeki profil simgesine <b>5 kez hızlı</b> dokunarak bu menüyü açabilirsiniz.</div>
''')
open(p, "w", encoding="utf-8", newline="").write(s)
print("LP_THEMES_TOP_V1 eklendi")
