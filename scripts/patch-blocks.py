# Blokları index.html'deki son </body> öncesine ekler (işaretçi varsa atlar).
# Kullanım: python patch-blocks.py public/index.html scripts/search-v2-block.html scripts/ux4-v1-block.html
import sys, re
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
for b in sys.argv[2:]:
    blk = open(b, encoding="utf-8").read()
    m = re.match(r"<!-- (LP_[A-Z0-9_]+)", blk)
    tag = m.group(1)
    if tag in s:
        print(tag, "zaten var"); continue
    i = s.rfind("</body>")
    s = s[:i] + blk + "\n" + s[i:]
    print(tag, "eklendi")
open(p, "w", encoding="utf-8", newline="").write(s)
