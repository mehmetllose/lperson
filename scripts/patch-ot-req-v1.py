# LP_OT_REQ_V1: vardiya bitince sistemin açtığı "Fazla mesai onayı" kaydı personelin talebi değildir,
# aylık ücretsiz talep sınırına ve talep cezasına sayılmaz.
# Kullanım: python patch-ot-req-v1.py public/index.html
import sys

path = sys.argv[1]
s = open(path, encoding="utf-8", newline="").read()
if "LP_OT_REQ_V1" in s:
    sys.exit("zaten uygulanmis")
old = 'if (!r || r.userId !== w.id || r.type === "wish" || r.type === "help_visit") return;'
if s.count(old) != 1:
    sys.exit("hedef satir bulunamadi: %d" % s.count(old))
new = ('// LP_OT_REQ_V1: "overtime" kaydını vardiya bitince sistem açar; personelin talebi sayılmaz.\n        '
       + old.replace('r.type === "help_visit")', 'r.type === "help_visit" || r.type === "overtime")'))
if "\r\n" in s:
    new = new.replace("\n", "\r\n")
open(path, "w", encoding="utf-8", newline="").write(s.replace(old, new))
print("ok")
