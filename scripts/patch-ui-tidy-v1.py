"""LP_UI_TIDY_V1: düzenli tahsilat formları + silme, şık onay penceresi, gruplu ayarlar, sade ana ekran (telefon).
Kullanım: python scripts/patch-ui-tidy-v1.py public/index.html scripts/ui-tidy-v1-block.html scripts/ui-tidy-v1-confirms.json
Tekrar çalıştırılabilir: blok yenilenir, yapılmış değişiklikler atlanır."""
import sys, os, json, shutil, datetime
path, block_path, conf_path = sys.argv[1], sys.argv[2], sys.argv[3]
t = open(path, encoding="utf-8").read()
block = open(block_path, encoding="utf-8").read().strip() + "\n"
bak = path + ".bak-" + datetime.date.today().strftime("%Y%m%d") + "-tidy"
if not os.path.exists(bak): shutil.copyfile(path, bak)

# 1) Sayfa başlığı: debt-record ekranında "debt-record" yazıyordu
old = 'collections: "Eksik Tahsilatlar",'
if '"debt-record": "Tahsilat Kaydı"' not in t:
    i = t.find(old); assert i >= 0, "başlık listesi bulunamadı"
    t = t[:i] + old + ' "debt-record": "Tahsilat Kaydı",' + t[i + len(old):]

# 2) confirm() -> lpConfirm() (yalnız güvenli yerler: async fonksiyonlar ve sadece onclick ile çağrılanlar)
done = skipped = 0
for o, n in json.load(open(conf_path, encoding="utf-8")):
    if n in t: continue
    c = t.count(o)
    if c == 1: t = t.replace(o, n); done += 1
    else: skipped += 1
print("onay penceresi:", done, "yer güncellendi,", skipped, "atlandı")

# 3) Blok (LP_FX_V1'den sonra, </body> öncesi)
s, e = t.find("<!-- LP_UI_TIDY_V1"), t.find("<!-- /LP_UI_TIDY_V1 -->")
if s >= 0 and e > s:
    t = t[:s] + block + t[e + len("<!-- /LP_UI_TIDY_V1 -->"):].lstrip("\n")
else:
    end = t.rfind("</body>"); assert end > 0
    t = t[:end] + block + t[end:]
open(path, "w", encoding="utf-8", newline="").write(t)
print("OK, yedek:", bak)
