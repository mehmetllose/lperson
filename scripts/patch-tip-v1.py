"""LP_TIP_V1: grafik çubuklarına dokununca ayrıntı balonu.
Kullanım: python scripts/patch-tip-v1.py public/index.html scripts/tip-v1-block.html (tekrar çalıştırılabilir)"""
import sys, os, shutil, datetime
path, block_path = sys.argv[1], sys.argv[2]
t = open(path, encoding="utf-8").read()
block = open(block_path, encoding="utf-8").read().strip() + "\n"
bak = path + ".bak-" + datetime.date.today().strftime("%Y%m%d") + "-tip"
if not os.path.exists(bak): shutil.copyfile(path, bak)
def rep(old, new, label):
    global t
    if new in t: print("  atlandı:", label); return
    n = t.count(old); assert n == 1, f"{label}: {n} kez bulundu"
    t = t.replace(old, new); print("  ok:", label)
rep('<div class="owner-chart7d-col" title="${escHtml(d.key)}">',
    '<div class="owner-chart7d-col" data-lptip="${escHtml(window.lpTip7d ? lpTip7d(d) : d.key)}">',
    "Son 7 gün grafiği")
rep('<div class="myh-wd-bar" title="${wdNames[wd]}">',
    '<div class="myh-wd-bar" data-lptip="${escHtml(wdNames[wd] + "|" + (h > 0 ? fmtH(h) + " çalışma" : "Çalışma yok") + (off ? "|Hafta tatili" : ""))}">',
    "Günlere göre süre grafiği")
rep('<div style="position:relative;display:flex;flex-direction:column;align-items:center;gap:3px;">\n                  <div style="width:32px;height:${Math.max(pct*0.5, h>0?4:0)}px;',
    '<div style="position:relative;display:flex;flex-direction:column;align-items:center;gap:3px;" data-lptip="${escHtml(s.w.name + "|" + wdNames[wd] + (isOff ? " (tatil)" : "") + "|" + (h > 0 ? fmtH(h) : "Çalışma yok"))}">\n                  <div style="width:32px;height:${Math.max(pct*0.5, h>0?4:0)}px;',
    "Analiz günlük dağılım")
s, e = t.find("<!-- LP_TIP_V1"), t.find("<!-- /LP_TIP_V1 -->")
if s >= 0 and e > s: t = t[:s] + block + t[e + len("<!-- /LP_TIP_V1 -->"):].lstrip("\n")
else:
    end = t.rfind("</body>"); assert end > 0; t = t[:end] + block + t[end:]
open(path, "w", encoding="utf-8", newline="").write(t)
print("OK, yedek:", bak)
