package com.calismatakip.app;

import android.app.Activity;
import android.content.ComponentName;
import android.content.Context;
import android.content.pm.PackageManager;
import android.webkit.JavascriptInterface;

/** Alternatif uygulama ikonları: activity-alias aç/kapat (DONT_KILL_APP). 1.1.42: yeni stiller; Piksel / Arka plansız kaldırıldı (eski seçenler varsayılana döner). */
public final class AppIconBridge {
    private static final String[] KEYS = { "default", "dark", "neon", "sunset", "line", "gold", "pastel", "retro", "pixel", "nobg" };
    private static final String[] ALIASES = { ".LauncherDefault", ".LauncherDark", ".LauncherNeon", ".LauncherSunset", ".LauncherLine", ".LauncherGold", ".LauncherPastel", ".LauncherRetro", ".LauncherPixel", ".LauncherNoBg" };
    /** Artık seçilemeyen (eski) ikonlar */
    private static final int FIRST_RETIRED = 8;
    private final Activity activity;

    public AppIconBridge(Activity activity) { this.activity = activity; }

    private static ComponentName cn(Context c, int i) {
        return new ComponentName(c.getPackageName(), c.getPackageName() + ALIASES[i]);
    }

    private static boolean isOn(Context c, PackageManager pm, int i) {
        int st = pm.getComponentEnabledSetting(cn(c, i));
        if (st == PackageManager.COMPONENT_ENABLED_STATE_DEFAULT) return i == 0; // manifest: yalnız varsayılan açık
        return st == PackageManager.COMPONENT_ENABLED_STATE_ENABLED;
    }

    private static boolean apply(Context c, int target) {
        try {
            PackageManager pm = c.getPackageManager();
            // önce yenisini aç, sonra diğerlerini kapat (başlatıcı hiç boş kalmasın)
            pm.setComponentEnabledSetting(cn(c, target),
                    target == 0 ? PackageManager.COMPONENT_ENABLED_STATE_DEFAULT : PackageManager.COMPONENT_ENABLED_STATE_ENABLED,
                    PackageManager.DONT_KILL_APP);
            for (int i = 0; i < KEYS.length; i++) {
                if (i == target) continue;
                int want = i == 0 ? PackageManager.COMPONENT_ENABLED_STATE_DISABLED : PackageManager.COMPONENT_ENABLED_STATE_DEFAULT;
                if (pm.getComponentEnabledSetting(cn(c, i)) != want) pm.setComponentEnabledSetting(cn(c, i), want, PackageManager.DONT_KILL_APP);
            }
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    /** Uygulama açılışında: kaldırılan ikonlardan biri seçiliyse varsayılana geç. */
    public static void migrate(Context c) {
        try {
            PackageManager pm = c.getPackageManager();
            for (int i = FIRST_RETIRED; i < KEYS.length; i++) {
                if (isOn(c, pm, i)) { apply(c, 0); return; }
            }
        } catch (Exception ignored) {}
    }

    @JavascriptInterface
    public int apiVersion() { return 3; } // 3 = 1.1.85: neon/sunset/line/gold/retro yeni resimlerle (Okyanus/Kış/Kağıt/Orman/Gece)

    @JavascriptInterface
    public String getIcon() {
        try {
            PackageManager pm = activity.getPackageManager();
            for (int i = 0; i < FIRST_RETIRED; i++) if (isOn(activity, pm, i)) return KEYS[i];
        } catch (Exception ignored) {}
        return "default";
    }

    @JavascriptInterface
    public boolean setIcon(String key) {
        int target = -1;
        for (int i = 0; i < FIRST_RETIRED; i++) if (KEYS[i].equals(key)) target = i;
        if (target < 0) return false;
        return apply(activity, target);
    }
}
