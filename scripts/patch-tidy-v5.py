# LP_TIDY_V5: Ayarlar > Görünüm kartlarını açılır satırlara çevirir.
# Kullanım: python patch-tidy-v5.py <index.html> <tidy-v5-block.html>  (LP_TIDY_V4'ten sonra; eski blok varsa yeniler)
import re, sys, pathlib
p = pathlib.Path(sys.argv[1])
raw = p.read_bytes().decode("utf-8")
block = pathlib.Path(sys.argv[2]).read_bytes().decode("utf-8").replace("\r\n", "\n")
crlf = "\r\n" in raw
s = raw.replace("\r\n", "\n")
if "LP_TIDY_V4" not in s:
    sys.exit("Önce LP_TIDY_V4 uygulanmalı")
s = re.sub(r"<!-- LP_TIDY_V5:.*?<!-- /LP_TIDY_V5 -->\n\n", "", s, flags=re.S)
i = s.rindex("</body>")
s = s[:i] + block + s[i:]
p.write_bytes((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("LP_TIDY_V5 uygulandı")
