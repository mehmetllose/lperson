# LP_CV_APPS_V1: CV bölümünde iş başvuruları listesi.
# Kullanım: python patch-cv-apps-v1.py public/index.html scripts/cv-apps-v1-block.html
import sys, io
p, bp = sys.argv[1], sys.argv[2]
s = io.open(p, encoding="utf-8", newline="").read()
if "LP_CV_APPS_V1" in s:
    print("zaten var"); sys.exit(0)
# Eski "Gelen başvuru CV'leri" kutusu yerine yeni liste gösterilir
a = '      let pendHtml = "";\n      if (pending.length) {'.replace("\n", "\r\n" if "\r\n" in s else "\n")
assert s.count(a) == 1, "pendHtml"
s = s.replace(a, a.replace("if (pending.length)", "if (pending.length && !window.__lpCvAppsV1)"))
blk = io.open(bp, encoding="utf-8").read()
if "\r\n" in s:
    blk = blk.replace("\n", "\r\n")
i = s.rfind("</body>")
s = s[:i] + blk + "\n" + s[i:]
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
