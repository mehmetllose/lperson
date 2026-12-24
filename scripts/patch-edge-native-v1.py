# LP_EDGE_V1 (native): uygulama durum çubuğu + alt gezinme çubuğunun ARKASINA çizilir (Xiaomi Home gibi).
# Çubuklar görünür ve şeffaf; gerçek boşluklar (inset) WebView'e CSS değişkeni olarak gönderilir.
# Klavye açılınca WebView'in altı klavye kadar kısalır (adjustResize yerine).
# Kullanım: python patch-edge-native-v1.py android/app/src/main/java/com/calismatakip/app/MainActivity.java
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
if "LP_EDGE_V1" in s:
    print("LP_EDGE_V1 zaten var"); sys.exit(0)

def rep(old, new, cnt=1):
    global s
    if s.count(old) != cnt:
        raise SystemExit("bulunamadi/coklu: " + old[:60])
    s = s.replace(old, new)

rep("import androidx.core.view.WindowCompat;\n",
    "import androidx.core.view.WindowCompat;\nimport androidx.core.view.ViewCompat;\nimport androidx.core.graphics.Insets;\nimport android.view.ViewGroup;\nimport android.view.WindowManager;\n")

old_imm_start = s.index("    // LP_FULLSCREEN_V1")
old_imm_end = s.index("    void applyThemeChrome(")
s = s[:old_imm_start] + '''    // LP_EDGE_V1: kenardan kenara (çubuklar görünür + şeffaf, içerik arkalarına uzanır)
    static volatile String lpInsets = "0,0,0,0,0";
    private boolean lpLightBars = false;

    void applyImmersive() {
        if (openedFromWidgetQr) return;
        try {
            Window w = getWindow();
            if (w == null) return;
            WindowCompat.setDecorFitsSystemWindows(w, false);
            w.setStatusBarColor(Color.TRANSPARENT);
            w.setNavigationBarColor(Color.TRANSPARENT);
            if (Build.VERSION.SDK_INT >= 29) {
                w.setStatusBarContrastEnforced(false);
                w.setNavigationBarContrastEnforced(false);
            }
            if (Build.VERSION.SDK_INT >= 28) {
                WindowManager.LayoutParams lp = w.getAttributes();
                if (lp.layoutInDisplayCutoutMode != WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES) {
                    lp.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
                    w.setAttributes(lp);
                }
            }
            WindowInsetsControllerCompat c = WindowCompat.getInsetsController(w, w.getDecorView());
            if (c != null) {
                c.show(WindowInsetsCompat.Type.systemBars());
                c.setAppearanceLightStatusBars(lpLightBars);
                c.setAppearanceLightNavigationBars(lpLightBars);
            }
        } catch (Exception ignored) {}
    }

    void installInsetsListener(final WebView wv) {
        if (wv == null || openedFromWidgetQr) return;
        ViewCompat.setOnApplyWindowInsetsListener(wv, (v, insets) -> {
            try {
                Insets sb = insets.getInsets(WindowInsetsCompat.Type.systemBars() | WindowInsetsCompat.Type.displayCutout());
                Insets ime = insets.getInsets(WindowInsetsCompat.Type.ime());
                boolean imeOn = insets.isVisible(WindowInsetsCompat.Type.ime()) && ime.bottom > 0;
                float d = v.getResources().getDisplayMetrics().density;
                if (d <= 0) d = 1f;
                int t = Math.round(sb.top / d), r = Math.round(sb.right / d), l = Math.round(sb.left / d);
                int b = imeOn ? 0 : Math.round(sb.bottom / d);
                // Klavye: WebView'in alt kenarını klavyenin üstüne çek
                ViewGroup.LayoutParams p = v.getLayoutParams();
                if (p instanceof ViewGroup.MarginLayoutParams) {
                    ViewGroup.MarginLayoutParams mp = (ViewGroup.MarginLayoutParams) p;
                    int want = imeOn ? ime.bottom : 0;
                    if (mp.bottomMargin != want) { mp.bottomMargin = want; v.setLayoutParams(mp); }
                }
                String val = t + "," + r + "," + b + "," + l + "," + (imeOn ? 1 : 0);
                if (!val.equals(lpInsets)) {
                    lpInsets = val;
                    pushInsets(wv);
                }
            } catch (Exception ignored) {}
            return ViewCompat.onApplyWindowInsets(v, insets);
        });
        ViewCompat.requestApplyInsets(wv);
    }

    void pushInsets(WebView wv) {
        try {
            final String js = "window.lpSetNativeInsets&&window.lpSetNativeInsets('" + lpInsets + "')";
            wv.post(() -> { try { wv.evaluateJavascript(js, null); } catch (Exception ignored) {} });
        } catch (Exception ignored) {}
    }

    static class InsetsBridge {
        @JavascriptInterface
        public String get() { return lpInsets; }
        @JavascriptInterface
        public boolean edgeToEdge() { return true; }
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus) applyImmersive();
    }

''' + s[old_imm_end:]

# Tema rengi: çubuklar şeffaf kalsın, sadece simge rengi (açık/koyu) değişsin
a = s.index("    void applyThemeChrome(String bgHex, boolean light) {")
b = s.index("    private void ensureShiftNotificationChannel()")
s = s[:a] + '''    void applyThemeChrome(String bgHex, boolean light) {
        lpLightBars = light;
        applyImmersive();
    }

''' + s[b:]

rep('''                wv.addJavascriptInterface(new AppIconBridge(this), "AndroidAppIcon");
''', '''                wv.addJavascriptInterface(new AppIconBridge(this), "AndroidAppIcon");
                wv.addJavascriptInterface(new InsetsBridge(), "AndroidInsets");
                installInsetsListener(wv);
''')
open(p, "w", encoding="utf-8", newline="").write(s)
print("LP_EDGE_V1 native eklendi")
