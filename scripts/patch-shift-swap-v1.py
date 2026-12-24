"""LP_SHIFT_SWAP_V1: personel takas düğmesi + vardiya planında dokunarak taşı/takas (mobil).
Kullanım: python scripts/patch-shift-swap-v1.py public/index.html scripts/shift-swap-v1-block.html  (tekrar çalıştırılabilir)"""
import sys, os, shutil, datetime
path, block_path = sys.argv[1], sys.argv[2]
t = open(path, encoding="utf-8").read()
block = open(block_path, encoding="utf-8").read().strip() + "\n"
bak = path + ".bak-" + datetime.date.today().strftime("%Y%m%d") + "-swap"
if not os.path.exists(bak): shutil.copyfile(path, bak)
s, e = t.find("<!-- LP_SHIFT_SWAP_V1"), t.find("<!-- /LP_SHIFT_SWAP_V1 -->")
if s >= 0 and e > s: t = t[:s] + block + t[e + len("<!-- /LP_SHIFT_SWAP_V1 -->"):].lstrip("\n")
else:
    end = t.rfind("</body>"); assert end > 0
    t = t[:end] + block + t[end:]
open(path, "w", encoding="utf-8", newline="").write(t)
print("OK, yedek:", bak)
