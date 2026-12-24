# LP_INTRO_V2: videodaki gibi açılış: koyu ışıma + parçacıklar + ortada logo,
# logo sol üst köşeye uçar, köşeden açılan daire uygulamayı ortaya çıkarır,
# sonra kartlar sırayla gelir ve sayılar 0'dan sayarak dolar.
# Kaynak: LP_INTRO_V1 öncesi index.html (V1 varsa önce onu söker).
import sys, io, re
p = sys.argv[1]
s = io.open(p, encoding="utf-8").read()
if "LP_INTRO_V2" in s:
    print("zaten uygulanmış"); sys.exit(0)

# --- 1) splash bloğu ---
if "LP_INTRO_V1" in s:
    i = s.index("<!-- LP_INTRO_V1 -->")
    endtag = "<script>window.__lpIntroT0 = Date.now();</script>"
    j = s.index(endtag, i) + len(endtag)
else:
    start = '<div id="boot-splash" style="position:fixed;inset:0;z-index:400000;background:#0f0f0f;'
    assert s.count(start) == 1
    i = s.index(start)
    j = s.index("</div>\n  </div>", i) + len("</div>\n  </div>")

NEW_SPLASH = r'''<!-- LP_INTRO_V2 -->
  <style>
    #boot-splash{position:fixed;inset:0;z-index:400000;overflow:hidden;pointer-events:auto;
      background:radial-gradient(ellipse 70% 55% at 50% 50%,#1d1a0c 0%,#121109 38%,#0a0a0a 75%);
      --ox:34px;--oy:34px;--r:0px}
    #boot-splash.lp-wipe{-webkit-mask-image:radial-gradient(circle at var(--ox) var(--oy),transparent var(--r),#000 calc(var(--r) + 1px));
      mask-image:radial-gradient(circle at var(--ox) var(--oy),transparent var(--r),#000 calc(var(--r) + 1px));pointer-events:none}
    #boot-splash .lpi-glow{position:absolute;left:50%;top:50%;width:90vmax;height:90vmax;transform:translate(-50%,-50%);border-radius:50%;
      background:radial-gradient(circle,rgba(255,212,0,.11) 0%,rgba(255,190,0,.04) 30%,transparent 60%);animation:lpiBreath 3.4s ease-in-out infinite}
    #boot-splash .lpi-dot{position:absolute;width:3px;height:3px;border-radius:50%;background:rgba(255,236,160,.75);box-shadow:0 0 6px rgba(255,212,0,.8);
      opacity:0;animation:lpiDot linear infinite}
    #boot-splash .lpi-center{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);display:flex;flex-direction:column;align-items:center;gap:10px}
    #boot-splash .lpi-logo{width:58px;height:58px;will-change:transform}
    #boot-splash .lpi-logo img{display:block;width:100%;height:100%;border-radius:14px;
      clip-path:inset(0 100% 0 0 round 14px);filter:blur(4px) brightness(1.4);animation:lpiDraw .75s cubic-bezier(.6,0,.2,1) .1s forwards;
      box-shadow:0 0 0 1px rgba(255,255,255,.05),0 10px 34px rgba(255,200,0,.18)}
    #boot-splash .lpi-cap{font:500 11px/1 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;letter-spacing:.06em;color:rgba(255,255,255,.55);
      opacity:0;transform:translateY(4px);animation:lpiCap .5s ease .55s forwards;transition:opacity .2s ease}
    #boot-splash.lp-fly .lpi-cap{opacity:0!important;animation:none}
    #boot-splash .lpi-ring{position:absolute;left:var(--ox);top:var(--oy);width:calc(var(--r) * 2);height:calc(var(--r) * 2);transform:translate(-50%,-50%);
      border-radius:50%;box-shadow:0 0 0 1.5px rgba(255,220,90,.55),0 0 26px 4px rgba(255,212,0,.28);display:none;pointer-events:none}
    #boot-splash.lp-wipe .lpi-ring{display:block}
    @keyframes lpiBreath{0%,100%{opacity:1;transform:translate(-50%,-50%) scale(1)}50%{opacity:.75;transform:translate(-50%,-50%) scale(1.06)}}
    @keyframes lpiDot{0%{opacity:0;transform:translate(0,0)}15%{opacity:.9}85%{opacity:.6}100%{opacity:0;transform:translate(var(--dx),var(--dy))}}
    @keyframes lpiDraw{60%{filter:blur(1px) brightness(1.2)}100%{clip-path:inset(0 0 0 0 round 14px);filter:none}}
    @keyframes lpiCap{to{opacity:1;transform:none}}
    /* uygulama içeriğinin girişi */
    @keyframes lpEnterUp{from{opacity:0;transform:translateY(18px) scale(.97);filter:blur(3px)}to{opacity:1;transform:none;filter:none}}
    @keyframes lpEnterSide{from{opacity:0;transform:translateX(-26px)}to{opacity:1;transform:none}}
    html.lp-reveal .sidebar,html.lp-reveal .bottom-nav{animation:lpEnterSide .6s cubic-bezier(.2,.8,.2,1) both}
    html.lp-reveal .auth-shell > *,
    html.lp-reveal .dash-themed-root > :not([aria-hidden]),
    html.lp-reveal #pdb-widgets > *{animation:lpEnterUp .65s cubic-bezier(.2,.8,.2,1) both;animation-delay:calc(var(--lpi-i,0) * 70ms + 80ms)}
    @media (prefers-reduced-motion: reduce){#boot-splash *{animation:none!important}#boot-splash .lpi-logo img{clip-path:none;filter:none}}
  </style>
  <div id="boot-splash" aria-label="lPerson yükleniyor" role="status">
    <div class="lpi-glow"></div>
    <div class="lpi-center">
      <div class="lpi-logo"><img src="/favicon.png" alt="lPerson" width="58" height="58" /></div>
      <div class="lpi-cap">Personel Takip</div>
    </div>
    <div class="lpi-ring"></div>
  </div>
  <script>
    window.__lpIntroT0 = Date.now();
    (function () {
      try {
        var sp = document.getElementById("boot-splash");
        for (var k = 0; k < 16; k++) {
          var d = document.createElement("i");
          d.className = "lpi-dot";
          d.style.left = (Math.random() * 100).toFixed(1) + "%";
          d.style.top = (Math.random() * 100).toFixed(1) + "%";
          d.style.setProperty("--dx", ((Math.random() - .5) * 60).toFixed(0) + "px");
          d.style.setProperty("--dy", (-20 - Math.random() * 50).toFixed(0) + "px");
          d.style.animationDuration = (3 + Math.random() * 3).toFixed(2) + "s";
          d.style.animationDelay = (Math.random() * 2.5).toFixed(2) + "s";
          if (Math.random() < .3) { d.style.width = d.style.height = "2px"; }
          sp.insertBefore(d, sp.firstChild.nextSibling);
        }
      } catch (e) {}
    })();
  </script>'''
s = s[:i] + NEW_SPLASH + s[j:]

# --- 2) hideBootSplash ---
m = re.search(r"    function hideBootSplash\(\) \{\n.*?\n    \}\n(?=    if \(window\.__inlineWidgetHost\))", s, re.S)
assert m, "hideBootSplash bulunamadı"
NEW_HIDE = r'''    function hideBootSplash() {
      // LP_INTRO_V2: logo köşeye uçar, köşeden açılan daire uygulamayı gösterir
      const el = document.getElementById("boot-splash");
      if (!el || el.__lpHiding) return;
      el.__lpHiding = true;
      let instant = false;
      try {
        instant = !!(window.__inlineWidgetHost || window.__lpersonWidgetQrPending ||
          (window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches));
      } catch (e) {}
      if (instant) { el.remove(); return; }
      const MIN_MS = 1000;
      const wait = Math.max(0, MIN_MS - (Date.now() - (window.__lpIntroT0 || 0)));
      setTimeout(() => lpIntroOutro(el), wait);
    }
    function lpIntroOutro(el) {
      const ease = (t) => 1 - Math.pow(1 - t, 3);
      const easeIO = (t) => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
      const logo = el.querySelector(".lpi-logo");
      const W = window.innerWidth, H = window.innerHeight;
      // Hedef: menüdeki logo varsa oraya, yoksa sol üst köşe
      let tx = 34, ty = 34;
      try {
        const cand = document.querySelector(".sidebar img, .sidebar-logo, .topbar img, .mobile-header img");
        const r = cand && cand.getBoundingClientRect();
        if (r && r.width > 4 && r.left >= 0 && r.top >= 0 && r.left < W / 2 && r.top < H / 2) { tx = r.left + r.width / 2; ty = r.top + r.height / 2; }
      } catch (e) {}
      el.style.setProperty("--ox", tx + "px");
      el.style.setProperty("--oy", ty + "px");
      el.classList.add("lp-fly");
      const lr = logo.getBoundingClientRect();
      const dx = tx - (lr.left + lr.width / 2), dy = ty - (lr.top + lr.height / 2);
      const FLY = 520, WIPE = 720;
      const maxR = Math.hypot(Math.max(tx, W - tx), Math.max(ty, H - ty)) + 30;
      const t0 = performance.now();
      let started = false;
      const frame = (now) => {
        const t = now - t0;
        const f = Math.min(1, t / FLY), e = easeIO(f);
        logo.style.transform = `translate(${dx * e}px, ${dy * e}px) scale(${1 - .45 * e}) rotate(${-8 * Math.sin(Math.PI * f)}deg)`;
        if (t > FLY * .78) {
          if (!started) { started = true; el.classList.add("lp-wipe"); lpIntroRevealApp(); }
          const w = Math.min(1, (t - FLY * .78) / WIPE);
          el.style.setProperty("--r", (maxR * ease(w)).toFixed(1) + "px");
          logo.style.opacity = String(Math.max(0, 1 - w * 3));
          if (w >= 1) { try { el.remove(); } catch (e2) {} return; }
        }
        requestAnimationFrame(frame);
      };
      requestAnimationFrame(frame);
      setTimeout(() => { try { el.remove(); } catch (e) {} }, 3000);
    }
    function lpIntroRevealApp() {
      const root = document.documentElement;
      try {
        document.querySelectorAll(".auth-shell > *, .dash-themed-root > :not([aria-hidden]), #pdb-widgets > *")
          .forEach((n) => { const i = Array.prototype.indexOf.call(n.parentNode.children, n); n.style.setProperty("--lpi-i", String(Math.min(i, 10))); });
      } catch (e) {}
      root.classList.add("lp-reveal");
      setTimeout(() => root.classList.remove("lp-reveal"), 1800);
      // Sayılar 0'dan sayarak dolsun (00.0s → 10.4s gibi)
      setTimeout(() => {
        try {
          document.querySelectorAll(".stat-value, #pdb-widgets [class*='val'], #pdb-widgets [class*='num']").forEach((n) => {
            if (n.children.length || !n.offsetParent) return;
            const txt = n.textContent || "";
            const digits = txt.replace(/\D/g, "");
            if (!digits || digits.length > 9 || /^0+$/.test(digits)) return;
            const target = parseInt(digits, 10), len = digits.length;
            const render = (v) => { const d = String(v).padStart(len, "0"); let k = 0; return txt.replace(/\d/g, () => d[k++]); };
            const t0 = performance.now(), D = 900;
            let last = render(0); n.textContent = last;
            const step = (now) => {
              if (n.textContent !== last) return; // uygulama değeri değiştirdiyse dokunma
              const f = Math.min(1, (now - t0) / D), e = 1 - Math.pow(1 - f, 3);
              last = f >= 1 ? txt : render(Math.round(target * e));
              n.textContent = last;
              if (f < 1) requestAnimationFrame(step);
            };
            requestAnimationFrame(step);
          });
        } catch (e) {}
      }, 150);
    }
'''
s = s[:m.start()] + NEW_HIDE + s[m.end():]
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
