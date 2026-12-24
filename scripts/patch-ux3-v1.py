# LP_UX3_V1: vardiya canlı ilerleme + saate göre selamlama + fotoğraflı çalışan seçici
# Kullanım: python patch-ux3-v1.py public/index.html scripts/ux3-v1-block.html
import sys
p, b = sys.argv[1], sys.argv[2]
s = open(p, encoding="utf-8").read()
if "LP_UX3_V1" in s:
    print("zaten uygulanmış"); sys.exit(0)
blk = open(b, encoding="utf-8").read()
i = s.rfind("</body>")
assert i > 0
s = s[:i] + blk + "\n" + s[i:]
open(p, "w", encoding="utf-8", newline="").write(s)
print("tamam")
