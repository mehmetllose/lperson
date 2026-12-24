"""LP_FX_V1: rozet anı, tema dairesel geçişi, boş ekranlar, ay sonu özeti, QR sesleri.
Kullanım: python scripts/patch-fx-v1.py public/index.html scripts/fx-v1-block.html
Tekrar çalıştırılırsa mevcut LP_FX_V1 bloğunu yenisiyle değiştirir."""
import sys, re, shutil, datetime
path, block_path = sys.argv[1], sys.argv[2]
t = open(path, encoding="utf-8").read()
block = open(block_path, encoding="utf-8").read().strip() + "\n"
bak = path + ".bak-" + datetime.date.today().strftime("%Y%m%d") + "-fx"
import os
if not os.path.exists(bak): shutil.copyfile(path, bak)

# 1) QR başarı sesine giriş/çıkış türünü geçir
fn = t.find("function showQrSuccessOverlay(kind, timeStr)")
assert fn >= 0, "showQrSuccessOverlay bulunamadı"
call = t.find("playQrScanCue(true);", fn)
if call >= 0 and call - fn < 4000:
    t = t[:call] + "playQrScanCue(true, kind);" + t[call + len("playQrScanCue(true);"):]
else:
    assert t.find("playQrScanCue(true, kind);", fn) - fn < 4000, "QR ses çağrısı bulunamadı"

# 2) Bloğu ekle / yenile
s, e = t.find("<!-- LP_FX_V1"), t.find("<!-- /LP_FX_V1 -->")
if s >= 0 and e > s:
    t = t[:s] + block + t[e + len("<!-- /LP_FX_V1 -->"):].lstrip("\n")
else:
    end = t.rfind("</body>")
    assert end > 0
    t = t[:end] + block + t[end:]
open(path, "w", encoding="utf-8", newline="").write(t)
print("OK, yedek:", bak)
