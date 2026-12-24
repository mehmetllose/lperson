# LP_FULLSCREEN_V1 (native): uygulama açıkken üst bildirim çubuğu ve alt gezinme tuşları gizli.
# Kenardan kaydırınca geçici olarak görünür, sonra yine kaybolur. Widget QR penceresi etkilenmez.
# Kullanım: python patch-fullscreen-native-v1.py android/app/src/main/java/com/calismatakip/app/MainActivity.java
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
if "LP_FULLSCREEN_V1" in s:
    print("zaten uygulanmış"); sys.exit(0)
def rep(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:60])
    s = s.replace(old, new)

rep("import androidx.core.splashscreen.SplashScreen;",
    "import androidx.core.splashscreen.SplashScreen;\nimport androidx.core.view.WindowCompat;\nimport androidx.core.view.WindowInsetsCompat;\nimport androidx.core.view.WindowInsetsControllerCompat;")

rep('''        super.onCreate(savedInstanceState);
        liveRef = new WeakReference<>(this);''',
'''        super.onCreate(savedInstanceState);
        liveRef = new WeakReference<>(this);
        applyImmersive();''')

rep('''    void applyThemeChrome(String bgHex, boolean light) {''',
'''    // LP_FULLSCREEN_V1: tam ekran (sistem çubukları gizli, kaydırınca geçici görünür)
    void applyImmersive() {
        if (openedFromWidgetQr) return;
        try {
            Window w = getWindow();
            if (w == null) return;
            WindowInsetsControllerCompat c = WindowCompat.getInsetsController(w, w.getDecorView());
            if (c == null) return;
            c.setSystemBarsBehavior(WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
            c.hide(WindowInsetsCompat.Type.systemBars());
        } catch (Exception ignored) {}
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus) applyImmersive();
    }

    void applyThemeChrome(String bgHex, boolean light) {''')

rep('''        NotifyWatchService.appInForeground = true;''',
'''        NotifyWatchService.appInForeground = true;
        applyImmersive();''')
open(p, "w", encoding="utf-8", newline="").write(s)
print("tamam")
