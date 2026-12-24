# LP_INTRO_LOGO: açılış logosunu dosya yolu yerine gömülü (data URI) yap;
# /favicon.png bazı ortamlarda (yerel dosya, OTA) yüklenmiyor ve yerine "lPerson" yazısı çıkıyordu.
import sys, io, base64
p, png = sys.argv[1], sys.argv[2]
s = io.open(p, encoding="utf-8").read()
if "LP_INTRO_LOGO" in s: print("zaten uygulanmış"); sys.exit(0)
old = '<div class="lpi-logo"><img src="/favicon.png" alt="lPerson" width="58" height="58" /></div>'
assert s.count(old) == 1
uri = "data:image/png;base64," + base64.b64encode(open(png, "rb").read()).decode()
new = '<div class="lpi-logo"><!-- LP_INTRO_LOGO --><img src="' + uri + '" alt="" width="58" height="58" /></div>'
s = s.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
