package com.calismatakip.app;

import android.Manifest;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.os.Build;
import android.graphics.Color;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.View;
import android.view.Window;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.widget.Toast;
import androidx.annotation.NonNull;
import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;
import androidx.core.splashscreen.SplashScreen;
import androidx.core.view.WindowCompat;
import androidx.core.view.ViewCompat;
import androidx.core.graphics.Insets;
import android.view.ViewGroup;
import android.view.WindowManager;
import androidx.core.view.WindowInsetsCompat;
import androidx.core.view.WindowInsetsControllerCompat;
import com.getcapacitor.BridgeActivity;

import java.lang.ref.WeakReference;

/**
 * Android 13+ requires a runtime POST_NOTIFICATIONS grant before the WebView
 * {@code Notification.requestPermission()} flow can succeed reliably.
 */
public class MainActivity extends BridgeActivity {

    public static final int REQ_POST_NOTIFICATIONS = 9911;
    public static final int REQ_CAMERA = 9912;
    public static final String EXTRA_WIDGET_QR = "lperson_widget_qr";

    private static WeakReference<MainActivity> liveRef;

    private boolean openedFromWidgetQr = false;

    /** PackageInstaller onay ekranını Activity üstünden aç (toast için). */
    public static boolean launchUpdateConfirm(Intent confirm) {
        MainActivity a = liveRef != null ? liveRef.get() : null;
        if (a == null || confirm == null) return false;
        a.runOnUiThread(() -> {
            try {
                Toast.makeText(a, "Güncelle'ye bas", Toast.LENGTH_LONG).show();
                a.startActivity(confirm);
            } catch (Exception e) {
                Toast.makeText(a, "Yükleme onayı açılamadı", Toast.LENGTH_LONG).show();
            }
        });
        return true;
    }

    static boolean isQrWidgetIntent(Intent intent) {
        if (intent == null) return false;
        if (intent.getBooleanExtra(EXTRA_WIDGET_QR, false)) return true;
        Uri data = intent.getData();
        if (data == null) return false;
        String raw = data.toString();
        return "qr".equalsIgnoreCase(data.getHost())
                || raw.startsWith("lperson://qr")
                || raw.contains("action=qr");
    }

    @Override
    public void onCreate(Bundle savedInstanceState) {
        openedFromWidgetQr = isQrWidgetIntent(getIntent());
        if (openedFromWidgetQr) {
            setTheme(R.style.AppTheme_WidgetQrLaunch);
        } else {
            final SplashScreen splash = SplashScreen.installSplashScreen(this);
            final long splashAt = SystemClock.uptimeMillis();
            splash.setKeepOnScreenCondition(() -> SystemClock.uptimeMillis() - splashAt < 800);
        }
        super.onCreate(savedInstanceState);
        liveRef = new WeakReference<>(this);
        applyImmersive();
        ensureShiftNotificationChannel();
        WebView wv = getBridge().getWebView();
        try {
            if (wv != null) {
                disableWebViewForceDark(wv);
                if (openedFromWidgetQr) {
                    wv.setBackgroundColor(Color.TRANSPARENT);
                    wv.setLayerType(WebView.LAYER_TYPE_HARDWARE, null);
                } else {
                    wv.setBackgroundColor(Color.parseColor("#0F0F0F"));
                }
                wv.addJavascriptInterface(new PermBridge(this), "AndroidPerm");
                wv.addJavascriptInterface(new WidgetBridge(this), "AndroidWidget");
                wv.addJavascriptInterface(new WidgetSessionBridge(this), "AndroidInlineStore");
                wv.addJavascriptInterface(new NotifyWatchBridge(this), "AndroidNotifyWatch");
                wv.addJavascriptInterface(new AppUpdater(this, wv), "AndroidUpdater");
            wv.addJavascriptInterface(new LocShareBridge(this), "AndroidLocShare");
                wv.addJavascriptInterface(new WebOta(this, getBridge(), wv), "AndroidWebOta");
                wv.addJavascriptInterface(new AppIconBridge(this), "AndroidAppIcon");
                wv.addJavascriptInterface(new InsetsBridge(), "AndroidInsets");
                installInsetsListener(wv);
                if (openedFromWidgetQr) {
                    wv.post(() -> deliverWidgetQr(wv));
                }
            }
        } catch (Exception ignored) {
        }
    }

    private static void disableWebViewForceDark(WebView wv) {
        if (wv == null) return;
        try {
            WebSettings s = wv.getSettings();
            if (Build.VERSION.SDK_INT >= 33) {
                s.setAlgorithmicDarkeningAllowed(false);
            } else if (Build.VERSION.SDK_INT >= 29) {
                s.setForceDark(WebSettings.FORCE_DARK_OFF);
            }
        } catch (Exception ignored) {}
    }

    // LP_EDGE_V1: kenardan kenara (çubuklar görünür + şeffaf, içerik arkalarına uzanır)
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

    void applyThemeChrome(String bgHex, boolean light) {
        lpLightBars = light;
        applyImmersive();
    }

    private void ensureShiftNotificationChannel() {
        if (Build.VERSION.SDK_INT < 26) return;
        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        if (nm == null) return;
        NotifyWatchService.createSoundChannel(this, nm);
        NotificationChannel existing = nm.getNotificationChannel("ct_shift");
        if (existing != null && existing.getImportance() >= NotificationManager.IMPORTANCE_HIGH) return;
        if (existing != null) nm.deleteNotificationChannel("ct_shift");
        NotificationChannel ch = new NotificationChannel("ct_shift", "Vardiya ve işyeri", NotificationManager.IMPORTANCE_HIGH);
        ch.setDescription("Giriş, çıkış ve talepler");
        ch.enableVibration(true);
        nm.createNotificationChannel(ch);
    }

    @Override
    public void onResume() {
        super.onResume();
        liveRef = new WeakReference<>(this);
        NotifyWatchService.appInForeground = true;
        applyImmersive();
        try {
            NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
            if (nm != null) nm.cancel(71001);
        } catch (Exception ignored) {}
        tryNotifyUpdateInstalled();
    }

    @Override
    public void onDestroy() {
        MainActivity cur = liveRef != null ? liveRef.get() : null;
        if (cur == this) liveRef = null;
        super.onDestroy();
    }

    private void tryNotifyUpdateInstalled() {
        try {
            android.content.SharedPreferences p =
                    getSharedPreferences(UpdateInstallReceiver.PREFS, MODE_PRIVATE);
            if (!p.getBoolean(UpdateInstallReceiver.KEY_JUST_INSTALLED, false)) return;
            WebView wv = getBridge() != null ? getBridge().getWebView() : null;
            if (wv == null) return;
            // Prefs'i JS consumeUpdateSuccess temizler; sayfa hazır olana kadar birkaç kez dene.
            Runnable ping = new Runnable() {
                int left = 8;
                @Override public void run() {
                    if (left-- <= 0) return;
                    wv.evaluateJavascript(
                            "(function(){try{if(window.consumeNativeUpdateSuccessSoon)window.consumeNativeUpdateSuccessSoon();}catch(e){}})()",
                            null);
                    wv.postDelayed(this, 700);
                }
            };
            wv.postDelayed(ping, 600);
        } catch (Exception ignored) {}
    }

    @Override
    public void onPause() {
        NotifyWatchService.appInForeground = false;
        super.onPause();
        // 1.1.42: kaldırılan ikon (Piksel / Arka plansız) seçiliyse arka plana geçerken varsayılana dön
        try { AppIconBridge.migrate(this); } catch (Exception ignored) {}
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        if (!isQrWidgetIntent(intent)) return;
        openedFromWidgetQr = true;
        WebView wv = getBridge().getWebView();
        if (wv != null) wv.post(() -> deliverWidgetQr(wv));
    }

    private void deliverWidgetQr(WebView wv) {
        if (wv == null) return;
        wv.evaluateJavascript(
                "(function(){try{document.documentElement.classList.add('widget-qr-launch');if(window.openQrFromHomeWidget)window.openQrFromHomeWidget();else window.__lpersonWidgetQrPending=true;}catch(e){}})()",
                null);
    }

    void runWebNotifPermissionContinuation() {
        WebView wv = getBridge().getWebView();
        if (wv == null) return;
        wv.post(
                () ->
                        wv.evaluateJavascript(
                                "(function(){try{var f=window.__onAndroidPostNotifResult;if(typeof f==='function'){window.__onAndroidPostNotifResult=null;f();}}catch(e){}})()",
                                null));
    }

    void promptPostNotificationsIfNeeded() {
        if (Build.VERSION.SDK_INT < 33) {
            runWebNotifPermissionContinuation();
            return;
        }
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS)
                == PackageManager.PERMISSION_GRANTED) {
            runWebNotifPermissionContinuation();
            return;
        }
        ActivityCompat.requestPermissions(
                this, new String[] {Manifest.permission.POST_NOTIFICATIONS}, REQ_POST_NOTIFICATIONS);
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, @NonNull String[] permissions, @NonNull int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == REQ_POST_NOTIFICATIONS) {
            runWebNotifPermissionContinuation();
        }
        if (requestCode == REQ_CAMERA) {
            boolean granted = grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED;
            String res = granted ? "granted"
                    : (ActivityCompat.shouldShowRequestPermissionRationale(this, Manifest.permission.CAMERA) ? "denied" : "blocked");
            deliverCameraPermResult(res);
        }
    }

    void requestCameraPermission() {
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) {
            deliverCameraPermResult("granted");
            return;
        }
        ActivityCompat.requestPermissions(this, new String[] {Manifest.permission.CAMERA}, REQ_CAMERA);
    }

    void deliverCameraPermResult(String res) {
        WebView wv = getBridge().getWebView();
        if (wv == null) return;
        wv.post(() -> wv.evaluateJavascript(
                "(function(){try{var f=window.__onAndroidCameraPerm;window.__onAndroidCameraPerm=null;if(typeof f==='function')f('" + res + "');}catch(e){}})()", null));
    }

    void openAppSettings() {
        try {
            Intent i = new Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName()));
            i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            startActivity(i);
        } catch (Exception ignored) {}
    }

    static class PermBridge {
        private final MainActivity activity;

        PermBridge(MainActivity activity) {
            this.activity = activity;
        }

        @JavascriptInterface
        public void requestPostNotifications() {
            activity.runOnUiThread(() -> activity.promptPostNotificationsIfNeeded());
        }

        @JavascriptInterface
        public void requestCamera() {
            activity.runOnUiThread(() -> activity.requestCameraPermission());
        }

        @JavascriptInterface
        public void openAppSettings() {
            activity.runOnUiThread(() -> activity.openAppSettings());
        }
    }

    static class WidgetBridge {
        private final MainActivity activity;

        WidgetBridge(MainActivity activity) {
            this.activity = activity;
        }

        @JavascriptInterface
        public void pinQrWidget() {
            activity.runOnUiThread(() ->
                    Toast.makeText(activity, "Ana ekrana uzun basın, Widgetler’den lPerson → Buradan Tara’yı ekleyin.", Toast.LENGTH_LONG).show());
        }

        @JavascriptInterface
        public void setQrHidden(boolean hidden) {
            QrInlineWidgetProvider.saveQrHidden(activity, hidden);
        }

        @JavascriptInterface
        public void setQrPrefs(String color, String label, String imageData) {
            QrInlineWidgetProvider.saveWidgetPreferences(activity, color, label, imageData);
        }

        @JavascriptInterface
        public void setQrFrames(String framesJson) {
            QrInlineWidgetProvider.saveVideoFrames(activity, framesJson);
        }

        @JavascriptInterface
        public void returnToHome() {
            activity.runOnUiThread(() -> {
                activity.openedFromWidgetQr = false;
                activity.moveTaskToBack(true);
            });
        }

        @JavascriptInterface
        public void playQrCue(boolean success) {
            QrCuePlayer.play(activity, success);
        }
    }

    static class NotifyWatchBridge {
        private final MainActivity activity;

        NotifyWatchBridge(MainActivity activity) {
            this.activity = activity;
        }

        @JavascriptInterface
        public void start() {
            NotifyWatchService.start(activity);
        }

        @JavascriptInterface
        public void stop() {
            NotifyWatchService.stop(activity);
        }

        @JavascriptInterface
        public boolean consumeRecent(String tag) {
            return NotifyWatchService.recentlyAlerted(tag);
        }

        @JavascriptInterface
        public void setFcmActive(boolean on) {
            NotifyWatchService.setFcmActive(activity, on);
        }

        @JavascriptInterface
        public void openSoundSettings() {
            try {
                android.content.Context c = activity;
                if (c == null) return;
                Intent i;
                if (Build.VERSION.SDK_INT >= 26) {
                    i = new Intent(android.provider.Settings.ACTION_CHANNEL_NOTIFICATION_SETTINGS);
                    i.putExtra(android.provider.Settings.EXTRA_APP_PACKAGE, c.getPackageName());
                    i.putExtra(android.provider.Settings.EXTRA_CHANNEL_ID, "lp_alert_v2");
                } else {
                    i = new Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + c.getPackageName()));
                }
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                c.startActivity(i);
            } catch (Exception ignored) {}
        }

        @JavascriptInterface
        public void playSound() {
            try {
                android.content.Context c = activity;
                if (c == null) return;
                android.media.MediaPlayer mp = android.media.MediaPlayer.create(c, R.raw.lperson_notify);
                if (mp == null) return;
                mp.setOnCompletionListener(m -> { try { m.release(); } catch (Exception ignored) {} });
                mp.start();
            } catch (Exception ignored) {}
        }

        @JavascriptInterface
        public void postAlert(String title, String body, String tag) {
            NotifyWatchService.notifyFromJs(activity.getApplicationContext(), title, body, tag);
        }

        @JavascriptInterface
        public void setTheme(String bg, String bg2, String text, String accent, boolean light) {
            NotifyWatchService.saveTheme(activity.getApplicationContext(), bg, bg2, text, accent, light);
            activity.runOnUiThread(() -> activity.applyThemeChrome(bg, light));
        }
    }
}
