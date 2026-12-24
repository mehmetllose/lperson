# LP_INTRO_PERF_V1: giriş animasyonu takılmasını gider (görünüm aynı kalır)
# - Logo uçuşu ve köşeden açılma artık Web Animations API ile (JS kare döngüsü yok)
# - Tam ekran mask-image gradient yerine clip-path (her karede maske yeniden çizilmiyor)
# - Uygulama ilk çizimi bitene kadar (boşta) beklenir, sonra animasyon başlar
# - Kartlardaki blur kaldırıldı, sayılar animasyon bitince sayar
# Kullanım: python patch-intro-perf-v1.py public/index.html
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
if "LP_INTRO_PERF_V1" in s:
    print("zaten uygulanmış"); sys.exit(0)
def rep(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:70])
    s = s.replace(old, new)

# 1) Logo çizimi: clip-path + blur yerine iki katmanlı kaydırma (GPU'da)
i = s.index('<div class="lpi-logo"><!-- LP_INTRO_LOGO --><img')
j = s.index('>', i + len('<div class="lpi-logo"><!-- LP_INTRO_LOGO --><img'))
s = s[:i] + '<div class="lpi-logo"><span class="lpi-clip"><!-- LP_INTRO_LOGO --><img' + s[i+len('<div class="lpi-logo"><!-- LP_INTRO_LOGO --><img'):j+1] + '</span>' + s[j+1:]

css = '''
  <!-- LP_INTRO_PERF_V1 -->
  <style>
    #boot-splash .lpi-clip{display:block;width:100%;height:100%;overflow:hidden;border-radius:14px;transform:translateX(-100%);
      animation:lpiSweep .75s cubic-bezier(.6,0,.2,1) .1s forwards;will-change:transform}
    #boot-splash .lpi-clip img{clip-path:none;filter:none;box-shadow:none;transform:translateX(100%);
      animation:lpiSweep .75s cubic-bezier(.6,0,.2,1) .1s forwards;will-change:transform}
    @keyframes lpiSweep{to{transform:translateX(0)}}
    #boot-splash.lp-fly .lpi-dot{display:none}
    #boot-splash.lp-fly .lpi-glow{animation:none;opacity:.6}
    #boot-splash.lp-wipe{-webkit-mask-image:none;mask-image:none}
    #boot-splash .lpi-ring{display:none!important}
    @keyframes lpEnterUp{from{opacity:0;transform:translateY(18px) scale(.97)}to{opacity:1;transform:none}}
    @media (prefers-reduced-motion: reduce){#boot-splash .lpi-clip,#boot-splash .lpi-clip img{transform:none;animation:none}}
  </style>
  <div id="boot-splash"'''
rep('''
  <div id="boot-splash"''', css)

# 2) Çıkış animasyonu
a = s.index('    function hideBootSplash() {')
b = s.index('    function lpIntroRevealApp() {')
new_js = r'''    function hideBootSplash() {
      // LP_INTRO_V2 + LP_INTRO_PERF_V1: logo köşeye uçar, köşeden açılan daire uygulamayı gösterir
      const el = document.getElementById("boot-splash");
      if (!el || el.__lpHiding) return;
      el.__lpHiding = true;
      let instant = false;
      try {
        instant = !!(window.__inlineWidgetHost || window.__lpersonWidgetQrPending ||
          (window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches));
      } catch (e) {}
      if (instant || typeof el.animate !== "function") { el.remove(); return; }
      const MIN_MS = 1000;
      const wait = Math.max(0, MIN_MS - (Date.now() - (window.__lpIntroT0 || 0)));
      // Uygulama ekranı ilk kez çizilirken ana iş parçacığı meşgul: o iş bitince başla
      const go = () => {
        let done = false;
        const run = () => { if (done) return; done = true; requestAnimationFrame(() => requestAnimationFrame(() => lpIntroOutro(el))); };
        if (window.requestIdleCallback) requestIdleCallback(run, { timeout: 450 });
        else setTimeout(run, 60);
        setTimeout(run, 500);
      };
      setTimeout(go, wait);
    }
    function lpIntroOutro(el) {
      const logo = el.querySelector(".lpi-logo");
      const W = window.innerWidth, H = window.innerHeight;
      // Hedef: menüdeki logo varsa oraya, yoksa sol üst köşe
      let tx = 34, ty = 34;
      try {
        const cand = document.querySelector(".sidebar img, .sidebar-logo, .topbar img, .mobile-header img");
        const r = cand && cand.getBoundingClientRect();
        if (r && r.width > 4 && r.left >= 0 && r.top >= 0 && r.left < W / 2 && r.top < H / 2) { tx = r.left + r.width / 2; ty = r.top + r.height / 2; }
      } catch (e) {}
      el.classList.add("lp-fly");
      const lr = logo.getBoundingClientRect();
      const dx = tx - (lr.left + lr.width / 2), dy = ty - (lr.top + lr.height / 2);
      const FLY = 520, WIPE = 720, START = Math.round(FLY * .78);
      const maxR = Math.hypot(Math.max(tx, W - tx), Math.max(ty, H - ty)) + 30;
      const hole = (r) => {
        r = Math.max(.5, r);
        return `path(evenodd, "M0 0H${W}V${H}H0Z M${(tx - r).toFixed(1)} ${ty.toFixed(1)}A${r.toFixed(1)} ${r.toFixed(1)} 0 1 0 ${(tx + r).toFixed(1)} ${ty.toFixed(1)}A${r.toFixed(1)} ${r.toFixed(1)} 0 1 0 ${(tx - r).toFixed(1)} ${ty.toFixed(1)}Z")`;
      };
      const finish = () => { try { el.remove(); } catch (e) {} };
      try {
        logo.animate([
          { transform: "translate(0px,0px) scale(1) rotate(0deg)" },
          { transform: `translate(${(dx * .5).toFixed(1)}px,${(dy * .5).toFixed(1)}px) scale(.775) rotate(-8deg)`, offset: .5 },
          { transform: `translate(${dx.toFixed(1)}px,${dy.toFixed(1)}px) scale(.55) rotate(0deg)` },
        ], { duration: FLY, easing: "cubic-bezier(.65,0,.35,1)", fill: "forwards" });
        logo.animate([{ opacity: 1 }, { opacity: 0 }], { duration: Math.round(WIPE / 3), delay: START, fill: "forwards" });
        // Daireyi 12 ara adımla ver: her tarayıcı path() geçişini aynı yapmıyor, ara kareler güvenli
        const kf = [];
        for (let k = 0; k <= 12; k++) {
          const f = k / 12, e = 1 - Math.pow(1 - f, 3);
          kf.push({ clipPath: hole(maxR * e), offset: f });
        }
        const wipe = el.animate(kf, { duration: WIPE, delay: START, easing: "linear", fill: "forwards" });
        setTimeout(() => {
          el.classList.add("lp-wipe");
          el.style.pointerEvents = "none";
          lpIntroRevealApp(WIPE + 60);
        }, START);
        wipe.onfinish = finish;
      } catch (e) {
        finish();
        try { lpIntroRevealApp(0); } catch (e2) {}
      }
      setTimeout(finish, 3000);
    }
'''
s = s[:a] + new_js + s[b:]

rep('''    function lpIntroRevealApp() {''', '''    function lpIntroRevealApp(countDelay) {''')
rep('''          });
        } catch (e) {}
      }, 150);
    }''', '''          });
        } catch (e) {}
      }, Math.max(150, Number(countDelay) || 0));
    }''')
open(p, "w", encoding="utf-8", newline="").write(s)
print("tamam")
