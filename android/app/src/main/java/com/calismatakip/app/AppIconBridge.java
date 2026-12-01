package com.calismatakip.app;

import android.app.Activity;
import android.content.ComponentName;
import android.content.pm.PackageManager;
import android.webkit.JavascriptInterface;

/** Alternatif uygulama ikonları: activity-alias aç/kapat (DONT_KILL_APP). */
public final class AppIconBridge {
    private static final String[] KEYS = { "default", "dark", "pixel", "nobg" };
    private static final String[] ALIASES = { ".LauncherDefault", ".LauncherDark", ".LauncherPixel", ".LauncherNoBg" };
    private final Activity activity;

    public AppIconBridge(Activity activity) { this.activity = activity; }

    private ComponentName cn(int i) {
        return new ComponentName(activity.getPackageName(), activity.getPackageName() + ALIASES[i]);
    }

    private boolean isOn(PackageManager pm, int i) {
        int st = pm.getComponentEnabledSetting(cn(i));
        if (st == PackageManager.COMPONENT_ENABLED_STATE_DEFAULT) return i == 0; // manifest: yalnız varsayılan açık
        return st == PackageManager.COMPONENT_ENABLED_STATE_ENABLED;
    }

    @JavascriptInterface
    public int apiVersion() { return 1; }

    @JavascriptInterface
    public String getIcon() {
        try {
            PackageManager pm = activity.getPackageManager();
            for (int i = 0; i < KEYS.length; i++) if (isOn(pm, i)) return KEYS[i];
        } catch (Exception ignored) {}
        return "default";
    }

    @JavascriptInterface
    public boolean setIcon(String key) {
        int target = -1;
        for (int i = 0; i < KEYS.length; i++) if (KEYS[i].equals(key)) target = i;
        if (target < 0) return false;
        try {
            PackageManager pm = activity.getPackageManager();
            // önce yenisini aç, sonra diğerlerini kapat (başlatıcı hiç boş kalmasın)
            pm.setComponentEnabledSetting(cn(target),
                    target == 0 ? PackageManager.COMPONENT_ENABLED_STATE_DEFAULT : PackageManager.COMPONENT_ENABLED_STATE_ENABLED,
                    PackageManager.DONT_KILL_APP);
            for (int i = 0; i < KEYS.length; i++) {
                if (i == target) continue;
                pm.setComponentEnabledSetting(cn(i),
                        i == 0 ? PackageManager.COMPONENT_ENABLED_STATE_DISABLED : PackageManager.COMPONENT_ENABLED_STATE_DEFAULT,
                        PackageManager.DONT_KILL_APP);
            }
            return true;
        } catch (Exception e) {
            return false;
        }
    }
}
