const fs = require('fs');
const p = process.argv[2];
let s = fs.readFileSync(p, 'utf8');
const origLen = s.length;

// --- HTML: insert brand header inside .auth-box (keep all ids/handlers) ---
const oldBoxOpen = `    <div class="auth-box">
      <div id="auth-msg"></div>

      <!-- LOGIN FORM -->
      <form id="login-form" autocomplete="on" onsubmit="event.preventDefault(); doLogin();">`;

const newBoxOpen = `    <div class="auth-box">
      <div class="auth-brand" aria-hidden="false">
        <img class="auth-brand-logo" src="/favicon.png" alt="" width="48" height="48" decoding="async"/>
        <div class="auth-brand-text">
          <div class="auth-brand-title">lPerson</div>
          <div class="auth-brand-sub">Personel devam, vardiya ve ücret</div>
        </div>
      </div>
      <div id="auth-msg"></div>

      <!-- LOGIN FORM -->
      <form id="login-form" autocomplete="on" onsubmit="event.preventDefault(); doLogin();">`;

if (!s.includes(oldBoxOpen)) {
  console.error('FAIL: auth-box open HTML not found');
  process.exit(1);
}
s = s.replace(oldBoxOpen, newBoxOpen);

// Soften submit button inline style → use class; keep text/handlers
const oldBtn = `<button type="submit" class="btn btn-primary btn-full" style="margin-top:4px;">`;
const newBtn = `<button type="submit" class="btn btn-primary btn-full auth-login-btn">`;
if (!s.includes(oldBtn)) {
  console.error('FAIL: login submit button not found');
  process.exit(1);
}
s = s.replace(oldBtn, newBtn);

// --- CSS: brand + polish after .auth-box block ---
const oldAuthBox = `    .auth-box {
      width: 100%;
      max-width: 400px;
      justify-self: center;
      grid-area: login;
      padding: 32px 28px;
      background: var(--bg2);
      border: 1px solid var(--border);
      border-radius: 20px;
      box-shadow: 0 40px 100px rgba(0, 0, 0, 0.6);
      animation: fadeIn .4s ease;
    }

    .auth-forgot-link {
      margin-top: 14px;
      text-align: center;
      font-size: 13px;
      color: var(--text2);
      cursor: pointer;
      text-decoration: underline;
      user-select: none;
    }
    .auth-forgot-link:hover { color: var(--accent); }`;

const newAuthBox = `    .auth-box {
      width: 100%;
      max-width: 400px;
      justify-self: center;
      grid-area: login;
      padding: 28px 24px 26px;
      background: var(--bg2);
      border: 1px solid var(--border);
      border-radius: 22px;
      box-shadow: 0 18px 48px rgba(0, 0, 0, 0.28), 0 2px 0 rgba(255,255,255,0.03) inset;
      animation: fadeIn .4s ease;
    }
    .auth-brand {
      display: flex;
      flex-direction: column;
      align-items: center;
      text-align: center;
      gap: 10px;
      margin: 0 0 18px;
      padding: 2px 4px 16px;
      border-bottom: 1px solid var(--border);
    }
    .auth-brand-logo {
      width: 52px;
      height: 52px;
      border-radius: 14px;
      object-fit: contain;
      box-shadow: 0 8px 22px rgba(0,0,0,0.22);
      background: var(--bg3);
      padding: 6px;
      box-sizing: border-box;
    }
    .auth-brand-title {
      font-family: var(--font-display);
      font-size: 26px;
      font-weight: 900;
      letter-spacing: 0.04em;
      color: var(--accent);
      line-height: 1.1;
    }
    .auth-brand-sub {
      font-size: 12px;
      font-weight: 600;
      color: var(--text3);
      line-height: 1.35;
      max-width: 260px;
      margin: 0 auto;
    }
    #login-form .field { margin-bottom: 12px; }
    #login-form .field label {
      font-size: 12px;
      font-weight: 700;
      color: var(--text2);
      margin-bottom: 6px;
      letter-spacing: 0.01em;
    }
    #login-form .field input {
      width: 100%;
      box-sizing: border-box;
      min-height: 46px;
      padding: 11px 14px;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--bg3);
      color: var(--text);
      font-size: 15px;
      transition: border-color .15s, box-shadow .15s, background .15s;
    }
    #login-form .field input::placeholder { color: var(--text3); opacity: .85; }
    #login-form .field input:focus {
      outline: none;
      border-color: color-mix(in srgb, var(--accent) 75%, var(--border));
      box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent) 22%, transparent);
      background: var(--bg2);
    }
    .auth-login-btn {
      margin-top: 10px !important;
      min-height: 48px;
      border-radius: 12px !important;
      font-size: 15px;
      font-weight: 800;
      letter-spacing: 0.04em;
      box-shadow: 0 10px 24px color-mix(in srgb, var(--accent) 28%, transparent);
    }
    .auth-login-btn:hover { filter: brightness(1.05); }
    .auth-forgot-link {
      margin-top: 16px;
      text-align: center;
      font-size: 13px;
      font-weight: 600;
      color: var(--text2);
      cursor: pointer;
      text-decoration: none;
      user-select: none;
      padding: 6px 8px;
      border-radius: 8px;
      display: inline-block;
      width: 100%;
      box-sizing: border-box;
      transition: color .15s, background .15s;
    }
    .auth-forgot-link:hover {
      color: var(--accent);
      background: color-mix(in srgb, var(--accent) 10%, transparent);
    }`;

if (!s.includes(oldAuthBox)) {
  console.error('FAIL: auth-box CSS block not found');
  process.exit(1);
}
s = s.replace(oldAuthBox, newAuthBox);

// --- Polish remember row ---
const oldRem = `    .auth-remember-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 8px;
      margin-top: 2px;
      padding: 6px 10px;
      background: var(--bg3);
      border: 1px solid var(--border);
      border-radius: 10px;
      cursor: pointer;
    }
    .auth-remember-row .auth-remember-label {
      font-size: 11px;
      color: var(--text2);
      line-height: 1.25;
      flex: 1;
      min-width: 0;
    }
    .auth-remember-row .auth-remember-label span {
      font-size: 9px !important;
    }`;

const newRem = `    .auth-remember-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin: 4px 0 12px;
      padding: 10px 12px;
      background: var(--bg3);
      border: 1px solid var(--border);
      border-radius: 12px;
      cursor: pointer;
      transition: border-color .15s, background .15s;
      user-select: none;
    }
    .auth-remember-row:hover {
      border-color: color-mix(in srgb, var(--accent) 35%, var(--border));
      background: color-mix(in srgb, var(--bg3) 85%, var(--accent));
    }
    .auth-remember-row .auth-remember-label {
      font-size: 13px;
      font-weight: 650;
      color: var(--text);
      line-height: 1.3;
      flex: 1;
      min-width: 0;
    }
    .auth-remember-row .auth-remember-label span {
      font-size: 11px !important;
      color: var(--text3);
      font-weight: 500;
    }`;

if (!s.includes(oldRem)) {
  console.error('FAIL: auth-remember-row CSS not found');
  process.exit(1);
}
s = s.replace(oldRem, newRem);

// --- Center shell better when intro hidden; mobile padding ---
const oldShell = `    .auth-shell {
      flex: 1;
      width: 100%;
      max-width: none;
      margin: 0;
      display: grid;
      grid-template-columns: 1fr;
      grid-template-areas: "login" "intro";
      gap: 16px;
      align-items: center;
      padding: 16px 0;
      box-sizing: border-box;
    }`;

const newShell = `    .auth-shell {
      flex: 1;
      width: 100%;
      max-width: 440px;
      margin: 0 auto;
      display: grid;
      grid-template-columns: 1fr;
      grid-template-areas: "login" "intro";
      gap: 16px;
      align-items: center;
      justify-items: center;
      padding: 20px 0 28px;
      box-sizing: border-box;
    }`;

if (!s.includes(oldShell)) {
  console.error('FAIL: auth-shell CSS not found');
  process.exit(1);
}
s = s.replace(oldShell, newShell);

// Desktop: keep intro layout but raise max-width of shell when two-col
const oldDeskShell = `    @media (min-width: 980px) {
      #auth-screen { overflow: hidden; }
      .auth-shell {
        grid-template-columns: minmax(300px, 34%) minmax(0, 66%);
        grid-template-areas: "login intro";
        gap: 36px;
        min-height: 100%;
        height: 100%;
        padding: 18px 8px 18px 12px;
        align-items: stretch;
      }`;

const newDeskShell = `    @media (min-width: 980px) {
      #auth-screen { overflow: hidden; }
      .auth-shell {
        max-width: none;
        grid-template-columns: minmax(300px, 34%) minmax(0, 66%);
        grid-template-areas: "login intro";
        gap: 36px;
        min-height: 100%;
        height: 100%;
        padding: 18px 8px 18px 12px;
        align-items: stretch;
        justify-items: stretch;
      }`;

if (!s.includes(oldDeskShell)) {
  console.error('FAIL: desktop auth-shell media not found');
  process.exit(1);
}
s = s.replace(oldDeskShell, newDeskShell);

// Mobile auth-box padding override around 4175 — soften to match new card
const oldMobAuth = `      .auth-box { padding: 28px 20px; border-radius: 14px; }`;
const newMobAuth = `      .auth-box { padding: 24px 18px 22px; border-radius: 18px; }
      .auth-brand { margin-bottom: 14px; padding-bottom: 14px; }
      .auth-brand-title { font-size: 24px; }
      .auth-brand-logo { width: 48px; height: 48px; }`;
if (!s.includes(oldMobAuth)) {
  console.error('FAIL: mobile auth-box override not found');
  // not fatal if encoding/whitespace differs — try soft search
  const idx = s.indexOf('.auth-box { padding: 28px 20px; border-radius: 14px; }');
  console.error('idx', idx);
  process.exit(1);
}
s = s.replace(oldMobAuth, newMobAuth);

// Theme polish: slightly softer shadow for parchment/charred already themed — add brand title accent inherit OK
// Ensure second .auth-box polish block stays compatible
const oldSecond = `    .auth-box {
      border-color: var(--hairline);
      box-shadow: var(--shadow-card), 0 30px 80px rgba(0, 0, 0, 0.45);
      animation: fadeIn .4s var(--ease-out);
    }`;
const newSecond = `    .auth-box {
      border-color: var(--hairline);
      box-shadow: var(--shadow-card), 0 22px 56px rgba(0, 0, 0, 0.32);
      animation: fadeIn .4s var(--ease-out);
    }
    html[data-theme="parchment"] .auth-brand-title,
    html[data-theme="charred"] .auth-brand-title,
    html[data-theme="blend"] .auth-brand-title {
      color: var(--accent);
    }
    html[data-theme="parchment"] .auth-brand-logo,
    html[data-theme="charred"] .auth-brand-logo,
    html[data-theme="blend"] .auth-brand-logo {
      background: color-mix(in srgb, var(--bg4) 70%, transparent);
    }`;
if (!s.includes(oldSecond)) {
  console.error('FAIL: second auth-box polish not found');
  process.exit(1);
}
s = s.replace(oldSecond, newSecond);

if (s.length === origLen) {
  console.error('FAIL: no net change');
  process.exit(1);
}

// Sanity: required ids still present once
for (const id of ['id="auth-screen"', 'id="login-form"', 'id="login-user"', 'id="login-pass"', 'id="remember-me"', 'id="remember-me-switch"', 'id="forgot-pass-panel"', 'id="auth-app-version"', 'id="auth-msg"', 'class="auth-extra-links"', 'class="auth-site-links"', 'class="auth-intro"']) {
  if (!s.includes(id)) {
    console.error('FAIL: missing', id);
    process.exit(1);
  }
}
if (!s.includes('class="auth-brand"')) {
  console.error('FAIL: brand not inserted');
  process.exit(1);
}

fs.writeFileSync(p, s);
console.log('OK auth polish', p, 'delta', s.length - origLen);
