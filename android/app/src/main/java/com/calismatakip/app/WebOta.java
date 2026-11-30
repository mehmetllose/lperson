package com.calismatakip.app;

import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;
import android.content.pm.PackageInfo;
import android.os.Build;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;

import com.getcapacitor.Bridge;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;

/**
 * Web arayüzü canlı güncelleme (OTA).
 * Sunucudaki ota/manifest.json dosya listesi + md5 içerir. Değişmeyen dosyalar APK içinden ya da
 * mevcut OTA klasöründen kopyalanır, yalnızca değişenler indirilir. Hepsi doğrulanınca Capacitor
 * yerel sunucusu yeni klasöre çevrilir (serverBasePath kalıcı). Yeni APK kurulunca Capacitor bu yolu
 * kendisi sıfırlar ve APK içindeki sürüme döner.
 */
public final class WebOta {
    private static final String PREFS = "lperson_ota";
    private static final String CAP_PREFS = "CapWebViewSettings";
    private static final String CAP_PATH = "serverBasePath";

    private final Activity activity;
    private final Bridge bridge;
    private final WebView webView;
    private volatile boolean busy = false;

    public WebOta(Activity activity, Bridge bridge, WebView webView) {
        this.activity = activity;
        this.bridge = bridge;
        this.webView = webView;
    }

    /** Tema / ana ekran düzeni gibi kullanıcı tercihleri: WebView depolaması silinse de korunur. */
    @JavascriptInterface
    public void prefSet(String key, String value) {
        try {
            if (key == null) return;
            SharedPreferences sp = activity.getSharedPreferences("lperson_ui_prefs", Context.MODE_PRIVATE);
            if (value == null) sp.edit().remove(key).apply();
            else sp.edit().putString(key, value).apply();
        } catch (Exception ignored) {}
    }

    @JavascriptInterface
    public String prefAll() {
        try {
            SharedPreferences sp = activity.getSharedPreferences("lperson_ui_prefs", Context.MODE_PRIVATE);
            JSONObject o = new JSONObject();
            for (java.util.Map.Entry<String, ?> e : sp.getAll().entrySet()) {
                if (e.getValue() instanceof String) o.put(e.getKey(), (String) e.getValue());
            }
            return o.toString();
        } catch (Exception e) {
            return "{}";
        }
    }

    @JavascriptInterface
    public boolean isBusy() { return busy; }

    @JavascriptInterface
    public int nativeCode() { return (int) versionCode(activity); }

    /** Etkin OTA sürümü ("" = APK içindeki web). */
    @JavascriptInterface
    public String activeVersion() {
        try {
            String path = activity.getSharedPreferences(CAP_PREFS, Context.MODE_PRIVATE).getString(CAP_PATH, "");
            if (path == null || path.isEmpty() || !new File(path).exists()) return "";
            return activity.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString("version", "");
        } catch (Exception e) {
            return "";
        }
    }

    @JavascriptInterface
    public void apply(final String manifestUrl, final String expectVersion) {
        if (busy) return;
        busy = true;
        new Thread(() -> {
            try {
                run(manifestUrl, expectVersion);
            } catch (Exception e) {
                done(false, e.getMessage() == null ? "hata" : e.getMessage());
            } finally {
                busy = false;
            }
        }, "lperson-ota").start();
    }

    /** APK içindeki web sürümüne dön. */
    @JavascriptInterface
    public void reset() {
        try {
            activity.getSharedPreferences(CAP_PREFS, Context.MODE_PRIVATE).edit().putString(CAP_PATH, "").commit();
            activity.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().remove("version").commit();
            activity.runOnUiThread(() -> { try { bridge.setServerAssetPath("public"); } catch (Exception ignored) {} });
        } catch (Exception ignored) {}
    }

    private void run(String manifestUrl, String expectVersion) throws Exception {
        JSONObject man = new JSONObject(new String(httpGet(manifestUrl + (manifestUrl.contains("?") ? "&" : "?") + "t=" + System.currentTimeMillis()), StandardCharsets.UTF_8));
        String version = man.optString("version", "");
        if (version.isEmpty()) throw new Exception("manifest sürümü yok");
        if (expectVersion != null && !expectVersion.isEmpty() && !expectVersion.equals(version)) {
            // Sunucuda daha yeni sürüm varsa onu kur
        }
        long minNative = man.optLong("minNativeCode", 0);
        if (minNative > 0 && versionCode(activity) < minNative) throw new Exception("Bu güncelleme için yeni APK gerekli");
        String base = man.optString("base", "");
        if (base.isEmpty()) {
            int ix = manifestUrl.indexOf("/ota/");
            base = ix > 0 ? manifestUrl.substring(0, ix + 1) : "https://lperson.web.app/";
        }
        JSONArray files = man.optJSONArray("files");
        if (files == null || files.length() == 0) throw new Exception("manifest boş");

        File root = new File(activity.getFilesDir(), "ota");
        File target = new File(root, "w_" + version.replaceAll("[^0-9A-Za-z._-]", "_") + "_" + System.currentTimeMillis());
        if (!target.mkdirs()) throw new Exception("klasör oluşturulamadı");
        String activePath = activity.getSharedPreferences(CAP_PREFS, Context.MODE_PRIVATE).getString(CAP_PATH, "");
        File active = activePath == null || activePath.isEmpty() ? null : new File(activePath);

        int n = files.length();
        for (int i = 0; i < n; i++) {
            JSONObject f = files.getJSONObject(i);
            String p = f.getString("p");
            if (p.contains("..") || p.startsWith("/")) throw new Exception("geçersiz yol");
            String md5 = f.optString("md5", "");
            File out = new File(target, p);
            File parent = out.getParentFile();
            if (parent != null && !parent.exists()) parent.mkdirs();
            boolean ok = false;
            if (f.optBoolean("local", false)) {
                ok = copyAsset("public/" + p, out, "");
                if (!ok) ok = true; // yerel dosya yoksa önemli değil
            }
            if (!ok && active != null) {
                File src = new File(active, p);
                if (src.exists() && md5.equalsIgnoreCase(md5File(src))) ok = copyFile(src, out);
            }
            if (!ok) ok = copyAsset("public/" + p, out, md5);
            if (!ok) {
                byte[] data = httpGet(base + encodePath(p) + "?v=" + md5);
                if (!md5.isEmpty() && !md5.equalsIgnoreCase(md5Bytes(data))) throw new Exception("doğrulama hatası: " + p);
                try (OutputStream os = new FileOutputStream(out)) { os.write(data); }
                ok = true;
            }
            progress((int) Math.round((i + 1) * 100.0 / n));
        }
        if (!new File(target, "index.html").exists()) throw new Exception("index.html yok");

        activity.getSharedPreferences(CAP_PREFS, Context.MODE_PRIVATE).edit().putString(CAP_PATH, target.getAbsolutePath()).commit();
        activity.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putString("version", version).commit();
        // Eski OTA klasörlerini sil
        File[] olds = root.listFiles();
        if (olds != null) for (File o : olds) if (!o.getAbsolutePath().equals(target.getAbsolutePath())) deleteRec(o);
        done(true, version);
        final String path = target.getAbsolutePath();
        activity.runOnUiThread(() -> {
            try { bridge.setServerBasePath(path); } catch (Exception e) { done(false, "yükleme: " + e.getMessage()); }
        });
    }

    private void progress(int pct) {
        js("window.onWebOtaProgress&&window.onWebOtaProgress(" + pct + ")");
    }

    private void done(boolean ok, String msg) {
        String safe = String.valueOf(msg).replace("\\", "\\\\").replace("'", "\\'").replace("\n", " ");
        js("window.onWebOtaDone&&window.onWebOtaDone(" + ok + ",'" + safe + "')");
    }

    private void js(String code) {
        try { if (webView != null) webView.post(() -> webView.evaluateJavascript(code, null)); } catch (Exception ignored) {}
    }

    static long versionCode(Context ctx) {
        try {
            PackageInfo pi = ctx.getPackageManager().getPackageInfo(ctx.getPackageName(), 0);
            return Build.VERSION.SDK_INT >= 28 ? pi.getLongVersionCode() : pi.versionCode;
        } catch (Exception e) {
            return 0;
        }
    }

    private static String encodePath(String p) throws Exception {
        String[] parts = p.split("/");
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < parts.length; i++) {
            if (i > 0) sb.append('/');
            sb.append(java.net.URLEncoder.encode(parts[i], "UTF-8").replace("+", "%20"));
        }
        return sb.toString();
    }

    private static byte[] httpGet(String url) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setConnectTimeout(15000);
        c.setReadTimeout(60000);
        c.setUseCaches(false);
        c.setRequestProperty("Cache-Control", "no-cache");
        int code = c.getResponseCode();
        if (code != 200) throw new Exception("HTTP " + code);
        try (InputStream in = c.getInputStream(); ByteArrayOutputStream bos = new ByteArrayOutputStream()) {
            byte[] buf = new byte[32768];
            int r;
            while ((r = in.read(buf)) > 0) bos.write(buf, 0, r);
            return bos.toByteArray();
        } finally {
            c.disconnect();
        }
    }

    private boolean copyAsset(String assetPath, File out, String md5) {
        try (InputStream in = activity.getAssets().open(assetPath)) {
            ByteArrayOutputStream bos = new ByteArrayOutputStream();
            byte[] buf = new byte[32768];
            int r;
            while ((r = in.read(buf)) > 0) bos.write(buf, 0, r);
            byte[] data = bos.toByteArray();
            if (md5 != null && !md5.isEmpty() && !md5.equalsIgnoreCase(md5Bytes(data))) return false;
            try (OutputStream os = new FileOutputStream(out)) { os.write(data); }
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    private static boolean copyFile(File src, File out) {
        try (InputStream in = new FileInputStream(src); OutputStream os = new FileOutputStream(out)) {
            byte[] buf = new byte[32768];
            int r;
            while ((r = in.read(buf)) > 0) os.write(buf, 0, r);
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    private static String md5Bytes(byte[] data) throws Exception {
        MessageDigest md = MessageDigest.getInstance("MD5");
        return hex(md.digest(data));
    }

    private static String md5File(File f) {
        try (InputStream in = new FileInputStream(f)) {
            MessageDigest md = MessageDigest.getInstance("MD5");
            byte[] buf = new byte[32768];
            int r;
            while ((r = in.read(buf)) > 0) md.update(buf, 0, r);
            return hex(md.digest());
        } catch (Exception e) {
            return "";
        }
    }

    private static String hex(byte[] b) {
        StringBuilder sb = new StringBuilder();
        for (byte x : b) sb.append(String.format("%02x", x));
        return sb.toString();
    }

    private static void deleteRec(File f) {
        if (f.isDirectory()) {
            File[] kids = f.listFiles();
            if (kids != null) for (File k : kids) deleteRec(k);
        }
        try { f.delete(); } catch (Exception ignored) {}
    }
}
