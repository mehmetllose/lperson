"""LP_UI_TIDY_V2: sade performans kuralları + aç/kapat, otomatik eksileri silme, hesaba bağlı özelleştirme (web/mobil ayrı), kısa sol panel.
Kullanım: python scripts/patch-ui-tidy-v2.py public/index.html scripts/ui-tidy-v2-block.html
Tekrar çalıştırılabilir."""
import sys, os, shutil, datetime
path, block_path = sys.argv[1], sys.argv[2]
t = open(path, encoding="utf-8").read()
block = open(block_path, encoding="utf-8").read().strip() + "\n"
bak = path + ".bak-" + datetime.date.today().strftime("%Y%m%d") + "-tidy2"
if not os.path.exists(bak): shutil.copyfile(path, bak)

# Tercih yazımı ekranı yeniden çizdirmesin (kullanıcı listesi imzasında yok sayılır)
old = "recentShiftNotifs|uiPrefs$|"
if "uiPrefs2" not in t[:t.find("function lpUsersUiSig") if "function lpUsersUiSig" in t else 0]:
    if t.count(old) == 1: t = t.replace(old, "recentShiftNotifs|uiPrefs$|uiPrefs2|")
    else: print("UYARI: LP_VOLATILE_USER_KEYS bulunamadı, atlandı")

s, e = t.find("<!-- LP_UI_TIDY_V2"), t.find("<!-- /LP_UI_TIDY_V2 -->")
if s >= 0 and e > s:
    t = t[:s] + block + t[e + len("<!-- /LP_UI_TIDY_V2 -->"):].lstrip("\n")
else:
    end = t.rfind("</body>"); assert end > 0
    t = t[:end] + block + t[end:]
open(path, "w", encoding="utf-8", newline="").write(t)
print("OK, yedek:", bak)
