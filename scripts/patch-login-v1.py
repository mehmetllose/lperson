# LP_LOGIN_V1: giriş ekranı yeni görünüm (sadece CSS + süs öğeleri; doLogin'e dokunmaz)
import sys, io
p = sys.argv[1]
s = io.open(p, encoding="utf-8").read()
if "LP_LOGIN_V1" in s:
    print("zaten uygulanmış"); sys.exit(0)

USER_ICO = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%239a9a9a' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='8' r='4'/%3E%3Cpath d='M4 21c0-4 4-6 8-6s8 2 8 6'/%3E%3C/svg%3E"
LOCK_ICO = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%239a9a9a' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='4' y='11' width='16' height='10' rx='2'/%3E%3Cpath d='M8 11V7a4 4 0 0 1 8 0v4'/%3E%3C/svg%3E"

CSS = r'''
  <!-- LP_LOGIN_V1 -->
  <style id="lp-login-v1">
    html #auth-screen{background:#0a0a0a!important;background-image:none!important;color:#ececec}
    #auth-screen .lpl-bg{position:absolute;inset:0;overflow:hidden;pointer-events:none;z-index:0}
    #auth-screen .lpl-bg:before{content:"";position:absolute;inset:0;
      background:radial-gradient(ellipse 60% 45% at 50% 38%,rgba(255,212,0,.13),transparent 70%),radial-gradient(ellipse 90% 60% at 50% 110%,rgba(255,170,0,.08),transparent 60%)}
    #auth-screen .lpl-grid{position:absolute;inset:0;opacity:.55;
      background-image:linear-gradient(rgba(255,255,255,.04) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.04) 1px,transparent 1px);background-size:46px 46px;
      -webkit-mask-image:radial-gradient(ellipse 55% 50% at 50% 42%,#000,transparent 75%);mask-image:radial-gradient(ellipse 55% 50% at 50% 42%,#000,transparent 75%);
      animation:lplPan 24s linear infinite}
    #auth-screen .lpl-orb{position:absolute;border-radius:50%;filter:blur(60px);opacity:.5;animation:lplOrb 14s ease-in-out infinite alternate}
    #auth-screen .lpl-orb.o1{width:340px;height:340px;left:-90px;top:-60px;background:rgba(255,212,0,.22)}
    #auth-screen .lpl-orb.o2{width:300px;height:300px;right:-80px;bottom:-40px;background:rgba(255,140,0,.18);animation-duration:17s}
    #auth-screen .lpl-orb.o3{width:200px;height:200px;left:55%;top:8%;background:rgba(255,235,150,.10);animation-duration:11s}
    #auth-screen .lpl-dot{position:absolute;width:3px;height:3px;border-radius:50%;background:rgba(255,236,160,.8);box-shadow:0 0 6px rgba(255,212,0,.8);opacity:0;animation:lplDot linear infinite}
    #auth-screen .auth-shell{position:relative;z-index:1}
    #auth-screen .auth-shell:has(> .auth-intro[style*="display:none"]),#auth-screen .auth-shell:has(> .auth-intro[style*="display: none"]){
      grid-template-columns:minmax(0,420px)!important;grid-template-areas:"login"!important;justify-content:center!important;align-content:center!important;justify-items:stretch!important;max-width:none}
    #auth-screen .auth-shell:has(> .auth-intro[style*="display:none"]) .auth-box,#auth-screen .auth-shell:has(> .auth-intro[style*="display: none"]) .auth-box{justify-self:center!important;margin:0 auto!important;max-width:400px}

    /* kart: cam efekti + dönen ışık kenarı */
    html #auth-screen .auth-box{position:relative;isolation:isolate;overflow:hidden;
      background:linear-gradient(160deg,rgba(255,255,255,.065),rgba(255,255,255,.02))!important;
      -webkit-backdrop-filter:blur(18px) saturate(140%);backdrop-filter:blur(18px) saturate(140%);
      border:1px solid rgba(255,255,255,.08)!important;border-radius:26px!important;color:#ececec;
      box-shadow:0 30px 80px rgba(0,0,0,.55),0 0 0 1px rgba(0,0,0,.4),inset 0 1px 0 rgba(255,255,255,.07)!important;
      padding:30px 26px 24px;animation:none}
    #auth-screen .auth-box:before{content:"";position:absolute;inset:0;border-radius:inherit;padding:1px;z-index:-1;pointer-events:none;
      background:conic-gradient(from var(--lpl-a,0deg),transparent 0deg,rgba(255,212,0,.0) 40deg,rgba(255,212,0,.85) 80deg,rgba(255,245,190,.95) 95deg,rgba(255,212,0,0) 150deg,transparent 360deg);
      -webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask-composite:exclude;
      animation:lplSpin 6s linear infinite}
    #auth-screen .auth-box:after{content:"";position:absolute;left:50%;top:-120px;width:320px;height:220px;transform:translateX(-50%);z-index:-1;pointer-events:none;
      background:radial-gradient(ellipse at center,rgba(255,212,0,.16),transparent 65%)}

    /* marka */
    #auth-screen .auth-brand{border-bottom:0;margin:0 0 20px;padding:0;gap:12px}
    html #auth-screen .auth-brand-logo{width:64px;height:64px;padding:0;border-radius:18px;background:transparent!important;
      box-shadow:0 0 0 1px rgba(255,255,255,.08),0 12px 34px rgba(255,200,0,.25)}
    html #auth-screen .auth-brand-title{font-size:30px;letter-spacing:.03em;color:#fff!important;text-shadow:0 0 22px rgba(255,212,0,.25)}
    #auth-screen .auth-brand-sub{color:rgba(255,255,255,.5);font-weight:500;letter-spacing:.01em}

    /* alanlar */
    #auth-screen .field{margin-bottom:12px}
    #auth-screen .field label{font-size:11px;font-weight:600;letter-spacing:.06em;color:rgba(255,255,255,.55);margin:0 0 6px 2px}
    #auth-screen .field input{background:rgba(0,0,0,.35);border:1px solid rgba(255,255,255,.09);border-radius:14px;color:#fff;
      height:50px;padding:0 14px;font-size:15px;transition:border-color .2s,box-shadow .2s,background .2s}
    #auth-screen .field input::placeholder{color:rgba(255,255,255,.28)}
    #auth-screen .field input:focus{border-color:rgba(255,212,0,.7);background:rgba(0,0,0,.45);box-shadow:0 0 0 4px rgba(255,212,0,.12),0 0 24px rgba(255,212,0,.10)}
    #auth-screen #login-user,#auth-screen #login-pass{padding-left:44px;background-repeat:no-repeat;background-position:14px 50%;background-size:18px 18px}
    #auth-screen #login-user{background-image:url("__USER__")}
    #auth-screen #login-pass{background-image:url("__LOCK__");padding-right:48px}
    #auth-screen .lpl-passwrap{position:relative}
    #auth-screen .lpl-eye{position:absolute;right:6px;bottom:6px;width:38px;height:38px;border:0;border-radius:10px;background:transparent;color:rgba(255,255,255,.45);
      display:flex;align-items:center;justify-content:center;cursor:pointer;transition:color .15s,background .15s}
    #auth-screen .lpl-eye:hover{color:#ffd400;background:rgba(255,255,255,.05)}

    /* hatırla satırı */
    #auth-screen .auth-remember-row{background:rgba(255,255,255,.03);border:1px solid rgba(255,255,255,.07);border-radius:14px;margin:4px 0 14px}
    #auth-screen .auth-remember-row .auth-remember-label{color:rgba(255,255,255,.75);font-weight:500}
    #auth-screen .auth-switch{background:rgba(255,255,255,.08);border-color:rgba(255,255,255,.1)}
    #auth-screen .auth-switch.on{background:rgba(255,212,0,.25);border-color:rgba(255,212,0,.5);box-shadow:0 0 14px rgba(255,212,0,.25)}
    #auth-screen .auth-switch-knob{background:#777}
    #auth-screen .auth-switch.on .auth-switch-knob{background:#ffd400}

    /* buton */
    html #auth-screen .auth-login-btn{position:relative;overflow:hidden;min-height:52px;border-radius:15px!important;border:0;
      background:linear-gradient(135deg,#ffe14d,#ffd400 45%,#f0b400)!important;color:#141414!important;font-size:15px;font-weight:800;letter-spacing:.08em;
      box-shadow:0 12px 30px rgba(255,200,0,.28),inset 0 1px 0 rgba(255,255,255,.5)!important;transition:transform .15s,box-shadow .2s,filter .2s}
    #auth-screen .auth-login-btn:after{content:"";position:absolute;top:0;bottom:0;width:45%;left:-60%;transform:skewX(-20deg);
      background:linear-gradient(90deg,transparent,rgba(255,255,255,.35),transparent);animation:lplSheen 3.6s ease-in-out 1.2s infinite}
    #auth-screen .auth-login-btn:hover{box-shadow:0 16px 40px rgba(255,200,0,.4),inset 0 1px 0 rgba(255,255,255,.5)!important}
    #auth-screen .auth-login-btn:active{transform:scale(.98)}
    #auth-screen .auth-forgot-link{color:rgba(255,255,255,.5);font-weight:500}
    #auth-screen .auth-forgot-link:hover{color:#ffd400;background:rgba(255,212,0,.08)}
    #auth-screen #forgot-pass-panel .btn-secondary{background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.1);color:#ececec}

    /* giriş sırası: öğeler tek tek gelir */
    #auth-screen.lpl-in .auth-box{animation:lplCard .7s cubic-bezier(.2,.8,.2,1) both}
    #auth-screen.lpl-in .auth-brand,#auth-screen.lpl-in #login-form > :not(input){animation:lplUp .6s cubic-bezier(.2,.8,.2,1) both}
    #auth-screen.lpl-in .auth-brand{animation-delay:.12s}
    #auth-screen.lpl-in #login-form > :nth-child(1){animation-delay:.2s}
    #auth-screen.lpl-in #login-form > :nth-child(2){animation-delay:.27s}
    #auth-screen.lpl-in #login-form > :nth-child(4){animation-delay:.34s}
    #auth-screen.lpl-in #login-form > :nth-child(5){animation-delay:.41s}
    #auth-screen.lpl-in #login-form > :nth-child(n+6){animation-delay:.48s}

    @property --lpl-a{syntax:"<angle>";initial-value:0deg;inherits:false}
    @keyframes lplSpin{to{--lpl-a:360deg}}
    @keyframes lplPan{to{background-position:46px 46px,46px 46px}}
    @keyframes lplOrb{0%{transform:translate(0,0) scale(1)}100%{transform:translate(40px,30px) scale(1.15)}}
    @keyframes lplDot{0%{opacity:0;transform:translate(0,0)}15%{opacity:.9}85%{opacity:.5}100%{opacity:0;transform:translate(var(--dx),var(--dy))}}
    @keyframes lplSheen{0%{left:-60%}50%,100%{left:130%}}
    @keyframes lplCard{from{opacity:0;transform:translateY(24px) scale(.96)}to{opacity:1;transform:none}}
    @keyframes lplUp{from{opacity:0;transform:translateY(14px);filter:blur(3px)}to{opacity:1;transform:none;filter:none}}
    @media (prefers-reduced-motion: reduce){#auth-screen *,#auth-screen *:before,#auth-screen *:after{animation:none!important}}
  </style>
'''.replace("__USER__", USER_ICO).replace("__LOCK__", LOCK_ICO)
assert s.count("</head>") >= 1
k = s.index("</head>")
s = s[:k] + CSS + s[k:]

# süs katmanı: auth-screen'in ilk çocuğu
old = '<div id="auth-screen">\n    <div class="auth-shell">'
assert s.count(old) == 1
s = s.replace(old, '<div id="auth-screen">\n    <div class="lpl-bg" aria-hidden="true"><i class="lpl-orb o1"></i><i class="lpl-orb o2"></i><i class="lpl-orb o3"></i><span class="lpl-grid"></span></div>\n    <div class="auth-shell">')

# küçük görsel script: logo, parçacıklar, şifre göster, giriş animasyonu
old2 = '    <div class="app-version-label auth-version-corner" id="auth-app-version"></div>\n  </div>'
assert s.count(old2) == 1
JS = r'''    <div class="app-version-label auth-version-corner" id="auth-app-version"></div>
  </div>
  <script>
    /* LP_LOGIN_V1: yalnızca görünüm */
    (function () {
      try {
        var scr = document.getElementById("auth-screen");
        if (!scr) return;
        // logo: açılıştaki gömülü logoyu kullan (/favicon.png bazı ortamlarda yüklenmiyor)
        var sl = document.querySelector("#boot-splash .lpi-logo img"), lg = scr.querySelector(".auth-brand-logo");
        if (sl && lg && sl.src.indexOf("data:") === 0) lg.src = sl.src;
        // parçacıklar
        var bg = scr.querySelector(".lpl-bg");
        for (var k = 0; bg && k < 18; k++) {
          var d = document.createElement("i"); d.className = "lpl-dot";
          d.style.left = (Math.random() * 100).toFixed(1) + "%"; d.style.top = (Math.random() * 100).toFixed(1) + "%";
          d.style.setProperty("--dx", ((Math.random() - .5) * 70).toFixed(0) + "px");
          d.style.setProperty("--dy", (-30 - Math.random() * 60).toFixed(0) + "px");
          d.style.animationDuration = (4 + Math.random() * 4).toFixed(2) + "s";
          d.style.animationDelay = (Math.random() * 4).toFixed(2) + "s";
          bg.appendChild(d);
        }
        // şifreyi göster/gizle
        var pi = document.getElementById("login-pass");
        if (pi && pi.parentNode) {
          var w = pi.parentNode; w.classList.add("lpl-passwrap");
          var b = document.createElement("button"); b.type = "button"; b.className = "lpl-eye"; b.setAttribute("aria-label", "Şifreyi göster");
          var eye = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>';
          var off = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M3 3l18 18"/><path d="M10.6 5.1A10 10 0 0 1 12 5c6.5 0 10 7 10 7a17 17 0 0 1-3.2 4.2M6.6 6.6A17 17 0 0 0 2 12s3.5 7 10 7a9.7 9.7 0 0 0 5.4-1.6"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/></svg>';
          b.innerHTML = eye;
          b.onclick = function () { var sh = pi.type === "password"; pi.type = sh ? "text" : "password"; b.innerHTML = sh ? off : eye; b.setAttribute("aria-label", sh ? "Şifreyi gizle" : "Şifreyi göster"); pi.focus(); };
          w.appendChild(b);
        }
        // ekran her görünür olduğunda öğeler sırayla gelsin
        var shown = false;
        var mo = new MutationObserver(function () {
          var vis = scr.style.display && scr.style.display !== "none";
          if (vis && !shown) { scr.classList.remove("lpl-in"); void scr.offsetWidth; scr.classList.add("lpl-in"); }
          shown = !!vis;
        });
        mo.observe(scr, { attributes: true, attributeFilter: ["style"] });
      } catch (e) {}
    })();
  </script>'''
s = s.replace(old2, JS)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
