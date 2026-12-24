# LP_CORNER_V2: kapak seçiminden "Rol rengi" ve "Özel" kalktı; kar topu bloğu yenilendi.
# Kullanım: python patch-corner-v2.py <index.html> <snow-v1-block.html>   (LP_CORNER_V1'den sonra)
import re, sys, pathlib
p = pathlib.Path(sys.argv[1])
raw = p.read_bytes().decode("utf-8")
snow = pathlib.Path(sys.argv[2]).read_bytes().decode("utf-8").replace("\r\n", "\n")
s = raw.replace("\r\n", "\n")
if "LP_CORNER_V1" not in s:
    sys.exit("Önce LP_CORNER_V1 uygulanmalı")

def sub(pat, new):
    global s
    s, n = re.subn(pat, lambda m: new, s, flags=re.S)
    assert n == 1, (n, pat)

if "mp-cov-custom" in s:
    # Kayıtlı "role" / "custom" kapaklar görünmeye devam eder, yalnız seçici sunmaz
    sub(r'role: \{ label: "Rol rengi", a: "", b: "" \}', 'role: { label: "Varsayılan", a: "", b: "", old: true }')
    sub(r"filter\(\(\[id, o\]\) => !o\.old \|\| s\.cover === id\)", 'filter(([id, o]) => !o.old || (s.cover === id && id !== "role"))')
    sub(r'\$\{presets\}<button type="button" class="mp-cov mp-cov-custom.*?<span>Özel</span></button></div></div>\n *<div class="mp-show-field"><label>Kendi renklerin</label>.*?</div></div>\n', "${presets}</div></div>\n")
    sub(r'\[f\("\.mp-cov-grid"\), f\("\.mp-color-row"\)\], \(\) => txt\(sc, "\.mp-cov\.on"\)', '[f(".mp-cov-grid")], () => txt(sc, ".mp-cov.on") || "Varsayılan"')
sub(r"<!-- LP_SNOW_V1:.*?<!-- /LP_SNOW_V1 -->", snow[snow.index("<!-- LP_SNOW_V1"):snow.index("<!-- /LP_SNOW_V1 -->") + len("<!-- /LP_SNOW_V1 -->")])
p.write_bytes((s.replace("\n", "\r\n") if "\r\n" in raw else s).encode("utf-8"))
print("LP_CORNER_V2 uygulandı")
