# LP_INTRO_V1: yeni açılış (boot splash) animasyonu
import sys, io
p = sys.argv[1]
s = io.open(p, encoding="utf-8").read()
if "LP_INTRO_V1" in s:
    print("zaten uygulanmış"); sys.exit(0)

OLD_SPLASH_START = '<div id="boot-splash" style="position:fixed;inset:0;z-index:400000;background:#0f0f0f;'
i = s.index(OLD_SPLASH_START)
j = s.index("</div>\n  </div>", i) + len("</div>\n  </div>")
assert s.count(OLD_SPLASH_START) == 1

NEW_SPLASH = r'''<!-- LP_INTRO_V1 -->
  <style>
    #boot-splash{position:fixed;inset:0;z-index:400000;background:#0a0a0b;display:flex;align-items:center;justify-content:center;overflow:hidden;
      transition:opacity .6s cubic-bezier(.4,0,.2,1),transform .7s cubic-bezier(.4,0,.2,1),filter .6s ease;will-change:opacity,transform}
    #boot-splash .lpi-glow{position:absolute;left:50%;top:50%;width:140vmax;height:140vmax;transform:translate(-50%,-50%) scale(.35);opacity:0;border-radius:50%;
      background:radial-gradient(circle,rgba(255,212,0,.20) 0%,rgba(255,170,0,.08) 22%,rgba(10,10,11,0) 48%);animation:lpiGlow 1.4s cubic-bezier(.2,.8,.2,1) .05s forwards,lpiBreath 3.2s ease-in-out 1.45s infinite}
    #boot-splash .lpi-grid{position:absolute;inset:-2px;opacity:0;
      background-image:linear-gradient(rgba(255,255,255,.045) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.045) 1px,transparent 1px);background-size:44px 44px;
      -webkit-mask-image:radial-gradient(circle at 50% 50%,#000 0,transparent 62%);mask-image:radial-gradient(circle at 50% 50%,#000 0,transparent 62%);
      animation:lpiFade 1.2s ease .2s forwards,lpiPan 18s linear infinite}
    #boot-splash .lpi-core{position:relative;display:flex;flex-direction:column;align-items:center;gap:18px}
    #boot-splash .lpi-logo{position:relative;width:96px;height:96px;opacity:0;transform:scale(.55);filter:blur(10px);animation:lpiPop .9s cubic-bezier(.2,1.3,.3,1) .15s forwards}
    #boot-splash .lpi-ring{position:absolute;inset:-9px;border-radius:30px;padding:2px;
      background:conic-gradient(from var(--lpi-a,0deg),rgba(255,212,0,0) 0deg,rgba(255,212,0,.95) 70deg,rgba(255,240,170,1) 90deg,rgba(255,212,0,0) 160deg,rgba(255,212,0,0) 360deg);
      -webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask-composite:exclude;
      animation:lpiSpin 1.6s linear infinite;filter:drop-shadow(0 0 8px rgba(255,212,0,.7))}
    #boot-splash .lpi-logo img{position:relative;display:block;width:96px;height:96px;border-radius:22px;box-shadow:0 18px 50px rgba(255,200,0,.18),0 0 0 1px rgba(255,255,255,.06)}
    #boot-splash .lpi-sheen{position:absolute;inset:0;border-radius:22px;overflow:hidden;pointer-events:none}
    #boot-splash .lpi-sheen:after{content:"";position:absolute;top:-20%;bottom:-20%;width:40%;left:-60%;transform:skewX(-20deg);
      background:linear-gradient(90deg,transparent,rgba(255,255,255,.55),transparent);animation:lpiSheen 2.4s ease-in-out .9s infinite}
    #boot-splash .lpi-word{display:flex;font:800 30px/1 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;letter-spacing:.02em;color:#fff}
    #boot-splash .lpi-word span{display:inline-block;opacity:0;transform:translateY(14px);filter:blur(6px);animation:lpiUp .6s cubic-bezier(.2,.8,.2,1) forwards}
    #boot-splash .lpi-word span.y{color:#ffd400;text-shadow:0 0 18px rgba(255,212,0,.55)}
    #boot-splash .lpi-tag{font:600 11px/1 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;letter-spacing:.32em;text-transform:uppercase;color:rgba(255,255,255,.5);
      opacity:0;animation:lpiFade .7s ease 1.05s forwards;margin-top:-6px}
    #boot-splash .lpi-bar{width:140px;height:3px;border-radius:3px;background:rgba(255,255,255,.08);overflow:hidden;opacity:0;animation:lpiFade .5s ease 1.15s forwards}
    #boot-splash .lpi-bar i{display:block;height:100%;width:40%;border-radius:3px;background:linear-gradient(90deg,transparent,#ffd400,#fff3b0,#ffd400,transparent);
      animation:lpiLoad 1.15s cubic-bezier(.6,0,.4,1) infinite}
    #boot-splash.lp-out{opacity:0;transform:scale(1.08);filter:blur(6px);pointer-events:none}
    #boot-splash.lp-out .lpi-logo{animation:none;opacity:1;filter:none;transform:scale(1.6);transition:transform .7s cubic-bezier(.4,0,.2,1)}
    @property --lpi-a{syntax:"<angle>";initial-value:0deg;inherits:false}
    @keyframes lpiSpin{to{--lpi-a:360deg}}
    @keyframes lpiGlow{to{opacity:1;transform:translate(-50%,-50%) scale(1)}}
    @keyframes lpiBreath{0%,100%{opacity:1}50%{opacity:.7}}
    @keyframes lpiFade{to{opacity:1}}
    @keyframes lpiPan{to{background-position:44px 44px,44px 44px}}
    @keyframes lpiPop{to{opacity:1;transform:scale(1);filter:blur(0)}}
    @keyframes lpiUp{to{opacity:1;transform:none;filter:blur(0)}}
    @keyframes lpiSheen{0%{left:-60%}55%,100%{left:130%}}
    @keyframes lpiLoad{0%{transform:translateX(-110%)}100%{transform:translateX(260%)}}
    @media (prefers-reduced-motion: reduce){
      #boot-splash *{animation-duration:.01s!important;animation-iteration-count:1!important;animation-delay:0s!important}
      #boot-splash,#boot-splash.lp-out .lpi-logo{transition:opacity .2s linear!important}
    }
  </style>
  <div id="boot-splash" aria-label="lPerson yükleniyor" role="status">
    <div class="lpi-glow"></div>
    <div class="lpi-grid"></div>
    <div class="lpi-core">
      <div class="lpi-logo"><div class="lpi-ring"></div><img src="/favicon.png" alt="lPerson" width="96" height="96" /><div class="lpi-sheen"></div></div>
      <div class="lpi-word"><span style="animation-delay:.55s">l</span><span class="y" style="animation-delay:.62s">P</span><span style="animation-delay:.69s">e</span><span style="animation-delay:.76s">r</span><span style="animation-delay:.83s">s</span><span style="animation-delay:.90s">o</span><span style="animation-delay:.97s">n</span></div>
      <div class="lpi-tag">Personel Takip</div>
      <div class="lpi-bar"><i></i></div>
    </div>
  </div>
  <script>window.__lpIntroT0 = Date.now();</script>'''
s = s[:i] + NEW_SPLASH + s[j:]

OLD_HIDE = '''    function hideBootSplash() {
      const el = document.getElementById("boot-splash");
      if (el) el.remove();
    }'''
NEW_HIDE = '''    function hideBootSplash() {
      // LP_INTRO_V1: animasyon en az ~1.5 sn oynasın, sonra yumuşak çıkış
      const el = document.getElementById("boot-splash");
      if (!el || el.__lpHiding) return;
      el.__lpHiding = true;
      let instant = false;
      try {
        instant = !!(window.__inlineWidgetHost || window.__lpersonWidgetQrPending ||
          (window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches));
      } catch (e) {}
      if (instant) { el.remove(); return; }
      const MIN_MS = 1500;
      const wait = Math.max(0, MIN_MS - (Date.now() - (window.__lpIntroT0 || 0)));
      setTimeout(() => {
        el.classList.add("lp-out");
        setTimeout(() => { try { el.remove(); } catch (e) {} }, 750);
      }, wait);
    }'''
assert s.count(OLD_HIDE) == 1
s = s.replace(OLD_HIDE, NEW_HIDE)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
