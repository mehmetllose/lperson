# Kullanım: python patch-snow-v1.py <index.html> <snow-v1-block.html>  (tekrar çalıştırılabilir)
import re, sys, pathlib
p = pathlib.Path(sys.argv[1]); block = pathlib.Path(sys.argv[2]).read_text(encoding="utf-8").strip()
s = p.read_bytes().decode("utf-8")
if "|lp_anim_level|lp_snow|" not in s:
    assert s.count("|lp_anim_level|lp_font)") == 1
    s = s.replace("|lp_anim_level|lp_font)", "|lp_anim_level|lp_snow|lp_font)")
old = re.search(r"<!-- LP_SNOW_V1:.*?<!-- /LP_SNOW_V1 -->", s, flags=re.S)
if old:
    s = s[:old.start()] + block + s[old.end():]  # yerinde güncelle
else:
    i = s.rindex("</body>")
    s = s[:i] + block + "\n\n" + s[i:]
p.write_bytes(s.encode("utf-8"))
