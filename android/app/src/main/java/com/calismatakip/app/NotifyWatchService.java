package com.calismatakip.app;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;
import android.os.SystemClock;
import androidx.core.app.NotificationCompat;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Iterator;
import java.util.Locale;
import java.util.TimeZone;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Fatura kapalıyken Cloud Functions çalışmadığı için giriş, çıkış ve talep
 * bildirimlerini telefonun kendisi Firestore'dan okuyup gösterir.
 */
public class NotifyWatchService extends Service {
    public static volatile boolean appInForeground = false;
    private static volatile boolean muteTrayBecauseFcm = false;
    private static volatile Context appCtx;
    private static volatile boolean alertedLoaded = false;
    private static final Object ALERT_LOCK = new Object();
    private static final long ALERT_MEMORY_MS = 36L * 60L * 60L * 1000L;
    private static final java.util.concurrent.ConcurrentHashMap<String, Long> recentAlerts = new java.util.concurrent.ConcurrentHashMap<>();
    private static final ExecutorService EXEC = Executors.newSingleThreadExecutor();
    private static volatile boolean watching = false;
    private static volatile boolean polling = false;

    private static final String ACTION_STOP = "com.calismatakip.app.NOTIFY_WATCH_STOP";
    private static final String CH_ALERT = "lp_alert_v2";
    private static final String FCM_PREFS = "lperson_fcm";
    private static final String THEME_PREFS = "lperson_ui_theme";
    private static final int ONGOING_ID = 71001;
    private static final int KICK_REQ = 7701;
    // LP_READS_V2: 3 sn'de bir yoklama günde yüz binlerce Firestore okuması yapıyordu.
    // Yalnız FCM olmayan cihazlarda yedek olarak, 15 dk'da bir çalışır.
    private static final long POLL_MS = 15L * 60L * 1000L;
    static final String API_KEY = "AIzaSyDjWLbIB00JTBjvcq1sZtFVeT7JbsWAF6c";
    private static final String DOC_ROOT =
            "https://firestore.googleapis.com/v1/projects/lperson/databases/(default)/documents/";
    private static final String RUN_QUERY =
            "https://firestore.googleapis.com/v1/projects/lperson/databases/(default)/documents:runQuery?key=" + API_KEY;

    public static void start(Context context) {
        if (context == null) return;
        watching = true;
        Context app = context.getApplicationContext();
        appCtx = app;
        ensureAlertedLoaded(app);
        cancelLeftoverOngoing(app);
        cancelAllKicks(app);
        ensureAlertChannel(app);
        scheduleKick(app);
        runPoll(app, null);
    }

    public static void stop(Context context) {
        watching = false;
        if (context == null) return;
        Context app = context.getApplicationContext();
        cancelAllKicks(app);
        cancelLeftoverOngoing(app);
        try { app.stopService(new Intent(app, NotifyWatchService.class)); } catch (Exception ignored) {}
    }

    public static boolean hasSavedSession(Context context) {
        return !readSessionUid(context).isEmpty();
    }

    public static void runPoll(Context context, Runnable after) {
        if (context == null) {
            if (after != null) after.run();
            return;
        }
        final Context app = context.getApplicationContext();
        if (!watching && !hasSavedSession(app)) {
            if (after != null) after.run();
            return;
        }
        watching = true;
        if (polling) {
            scheduleKick(app);
            if (after != null) after.run();
            return;
        }
        polling = true;
        EXEC.execute(() -> {
            PowerManager pm = (PowerManager) app.getSystemService(POWER_SERVICE);
            PowerManager.WakeLock wl = null;
            if (pm != null) {
                try {
                    wl = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "lperson:notify");
                    wl.setReferenceCounted(false);
                    wl.acquire(18000);
                } catch (Exception ignored) {}
            }
            try {
                poll(app);
            } catch (Exception ignored) {
            } finally {
                if (wl != null && wl.isHeld()) {
                    try { wl.release(); } catch (Exception ignored) {}
                }
                polling = false;
                if (watching && hasSavedSession(app)) scheduleKick(app);
                if (after != null) {
                    try { after.run(); } catch (Exception ignored) {}
                }
            }
        });
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        cancelLeftoverOngoing(this);
        if (intent != null && ACTION_STOP.equals(intent.getAction())) {
            watching = false;
            cancelAllKicks(this);
            stopSelf();
            return START_NOT_STICKY;
        }
        if (hasSavedSession(this)) start(this);
        stopSelf();
        return START_NOT_STICKY;
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }

    private static void poll(Context ctx) throws Exception {
        // LP_READS_V2: FCM etkinse yoklayıcı zaten bildirim basmıyor → hiç okuma yapma, yoklamayı bitir.
        if (fcmActive(ctx)) {
            watching = false;
            cancelAllKicks(ctx);
            return;
        }
        String uid = readSessionUid(ctx);
        if (uid.isEmpty()) {
            watching = false;
            cancelAllKicks(ctx);
            return;
        }
        JSONObject me = getFields("users/" + enc(uid)
                + "?mask.fieldPaths=role&mask.fieldPaths=name&mask.fieldPaths=companyId&mask.fieldPaths=terminatedAt&mask.fieldPaths=fcmToken&mask.fieldPaths=recentShiftNotifs");
        if (me == null) return;
        String role = str(me, "role");
        String companyId = str(me, "companyId");
        String myName = str(me, "name");
        // FCM token varsa giriş/çıkış tepsiyi Watch basmasın (FCM zaten basar → çift bildirim)
        muteTrayBecauseFcm = !str(me, "fcmToken").isEmpty();
        if (companyId.isEmpty() || (!"patron".equals(role) && !"calisan".equals(role))) return;

        SharedPreferences prefs = ctx.getSharedPreferences("lperson_notify_watch", Context.MODE_PRIVATE);
        boolean primed = prefs.getBoolean("primed", false);
        JSONObject clock = new JSONObject(prefs.getString("clock", "{}"));
        JSONObject req = new JSONObject(prefs.getString("req", "{}"));
        if (!uid.equals(prefs.getString("uid", ""))) {
            primed = false;
            clock = new JSONObject();
            req = new JSONObject();
        }

        String currency = "₺";
        try {
            JSONObject company = getFields("companies/" + enc(companyId) + "?mask.fieldPaths=settings");
            JSONObject settings = mapFields(company == null ? null : company.optJSONObject("settings"));
            String cur = str(settings, "currency");
            if (!cur.isEmpty()) currency = cur;
        } catch (Exception ignored) {}

        if ("patron".equals(role)) pollPatron(ctx, companyId, primed, clock, req, currency);
        else pollWorker(ctx, uid, myName, primed, req, currency);
        pollShiftNotifs(ctx, me, primed);
        pollTrayNotifs(ctx, uid, primed);

        prefs.edit().putString("uid", uid).putBoolean("primed", true)
                .putString("clock", clock.toString())
                .putString("req", req.toString())
                .commit();
    }

    private static void pollPatron(Context ctx, String companyId, boolean primed, JSONObject clock, JSONObject req, String currency) throws Exception {
        if (currency == null || currency.isEmpty()) currency = "₺";

        JSONArray users = runQuery(selectQuery("users", "companyId", companyId, 80,
                new String[]{"role", "name", "companyId", "terminatedAt"}));
        JSONObject names = new JSONObject();
        for (int i = 0; i < users.length(); i++) {
            JSONObject doc = users.optJSONObject(i);
            if (doc == null) continue;
            JSONObject fields = doc.optJSONObject("fields");
            if (fields == null || !"calisan".equals(str(fields, "role")) || isTerminated(fields)) continue;
            String wid = docId(doc);
            if (wid.isEmpty()) continue;
            String name = str(fields, "name");
            if (name.isEmpty()) name = "Çalışan";
            names.put(wid, name);
        }

        JSONArray reqs = runQuery(selectQuery("requests", "companyId", companyId, 120,
                new String[]{"status", "type", "userId", "amount", "startDate", "endDate", "dateKey",
                        "createdAt", "isHourlyLeave", "startTime", "endTime"}));
        JSONObject seen = new JSONObject();
        for (int i = 0; i < reqs.length(); i++) {
            JSONObject doc = reqs.optJSONObject(i);
            if (doc == null) continue;
            JSONObject f = doc.optJSONObject("fields");
            if (f == null) continue;
            String id = docId(doc);
            String status = str(f, "status");
            if (id.isEmpty()) continue;
            seen.put(id, status);
            String prev = req.has(id) ? req.optString(id, "") : null;
            if (primed && prev == null && "pending".equals(status) && recent(str(f, "createdAt"), 12L * 60L * 60L * 1000L)) {
                String who = names.optString(str(f, "userId"), "");
                if (who.isEmpty()) who = lookupName(str(f, "userId"));
                alert(ctx, "ct-req-" + id, requestTitle(f), requestBody(f, who, currency));
            }
        }
        copyInto(req, seen);
    }

    private static void pollWorker(Context ctx, String uid, String myName, boolean primed, JSONObject req, String currency) throws Exception {
        JSONArray reqs = runQuery(selectQuery("requests", "userId", uid, 80,
                new String[]{"status", "type", "userId", "amount", "startDate", "endDate", "dateKey", "createdAt"}));
        JSONObject seen = new JSONObject();
        String name = myName == null || myName.isEmpty() ? "Personel" : myName;
        for (int i = 0; i < reqs.length(); i++) {
            JSONObject doc = reqs.optJSONObject(i);
            if (doc == null) continue;
            JSONObject f = doc.optJSONObject("fields");
            if (f == null) continue;
            String id = docId(doc);
            String status = str(f, "status");
            if (id.isEmpty()) continue;
            seen.put(id, status);
            String prev = req.has(id) ? req.optString(id, "") : null;
            if (primed && "pending".equals(prev) && ("approved".equals(status) || "rejected".equals(status))) {
                String verdict = "approved".equals(status) ? "onaylandı" : "reddedildi";
                alert(ctx, "ct-myreq-" + id + "-" + ("approved".equals(status) ? "ok" : "no"),
                        workerTitle(f), workerBody(f, name, verdict, currency));
            }
        }
        copyInto(req, seen);
    }

    static boolean recentlyAlerted(String tag) {
        synchronized (ALERT_LOCK) {
            if (appCtx != null) ensureAlertedLoaded(appCtx);
            return recentlyAlertedLocked(tag);
        }
    }

    private static boolean recentlyAlertedLocked(String tag) {
        if (tag == null || tag.isEmpty()) return false;
        long now = System.currentTimeMillis();
        Long t = recentAlerts.get(tag);
        if (t != null && now - t < ALERT_MEMORY_MS) return true;
        String fam = alertFamily(tag);
        if (!fam.isEmpty() && !fam.equals(tag)) {
            Long f = recentAlerts.get(fam);
            if (f != null && now - f < 45000L) return true;
        }
        return false;
    }

    private static void ensureAlertedLoaded(Context ctx) {
        if (alertedLoaded || ctx == null) return;
        alertedLoaded = true;
        try {
            SharedPreferences prefs = ctx.getSharedPreferences("lperson_notify_watch", Context.MODE_PRIVATE);
            JSONObject raw = new JSONObject(prefs.getString("alerted", "{}"));
            JSONObject kept = new JSONObject();
            long now = System.currentTimeMillis();
            Iterator<String> it = raw.keys();
            while (it.hasNext()) {
                String k = it.next();
                long t = raw.optLong(k, 0L);
                if (t > 0 && now - t < ALERT_MEMORY_MS) {
                    recentAlerts.put(k, t);
                    kept.put(k, t);
                }
            }
            prefs.edit().putString("alerted", kept.toString()).apply();
        } catch (Exception ignored) {}
    }

    private static void persistAlerted(Context ctx, String tag, String family, long now) {
        if (ctx == null) return;
        try {
            SharedPreferences prefs = ctx.getSharedPreferences("lperson_notify_watch", Context.MODE_PRIVATE);
            JSONObject raw = new JSONObject(prefs.getString("alerted", "{}"));
            if (tag != null && !tag.isEmpty()) raw.put(tag, now);
            if (family != null && !family.isEmpty()) raw.put(family, now);
            prefs.edit().putString("alerted", raw.toString()).apply();
        } catch (Exception ignored) {}
    }

    private static boolean watchHandlesTag(String tag) {
        if (tag == null) return false;
        return tag.startsWith("ct-req-") || tag.startsWith("ct-myreq-")
                || tag.startsWith("ct-swap-peer-");
    }

    private static String alertFamily(String tag) {
        if (tag == null || tag.isEmpty()) return "";
        if (tag.startsWith("ct-patron-in-") || tag.startsWith("ct-patron-out-")) {
            java.util.regex.Matcher m = java.util.regex.Pattern
                    .compile("^(ct-patron-(?:in|out)-.+-\\d{4}-\\d{2}-\\d{2})").matcher(tag);
            if (m.find()) return m.group(1);
        }
        if (tag.startsWith("ct-req-peerok-")) return "ct-req-peerok-" + tag.substring("ct-req-peerok-".length()).split("-")[0];
        if (tag.startsWith("ct-req-")) return "ct-req-" + tag.substring(7).split("-")[0];
        if (tag.startsWith("ct-myreq-")) return tag.replaceAll("-(ok|no)$", "");
        if (tag.startsWith("ct-swap-peer-")) return "ct-swap-peer-" + tag.substring("ct-swap-peer-".length()).split("-")[0];
        return tag;
    }

    private static int alertColor(Context ctx, String tag) {
        if (tag != null && tag.startsWith("ct-patron-in-")) return 0xFF4ADE80;
        if (tag != null && tag.startsWith("ct-patron-out-")) return 0xFFF87171;
        return themeColor(ctx, "accent", 0xFFF97316);
    }

    static void saveTheme(Context ctx, String bg, String bg2, String text, String accent, boolean light) {
        if (ctx == null) return;
        try {
            ctx.getApplicationContext().getSharedPreferences(THEME_PREFS, Context.MODE_PRIVATE).edit()
                    .putString("bg", bg == null ? "" : bg)
                    .putString("bg2", bg2 == null ? "" : bg2)
                    .putString("text", text == null ? "" : text)
                    .putString("accent", accent == null ? "" : accent)
                    .putBoolean("light", light)
                    .apply();
        } catch (Exception ignored) {}
    }

    private static int themeColor(Context ctx, String key, int fallback) {
        try {
            String raw = ctx.getSharedPreferences(THEME_PREFS, Context.MODE_PRIVATE).getString(key, "");
            if (raw != null && raw.startsWith("#") && (raw.length() == 7 || raw.length() == 9)) {
                return Color.parseColor(raw);
            }
        } catch (Exception ignored) {}
        return fallback;
    }

    private static boolean themeLight(Context ctx) {
        try {
            return ctx.getSharedPreferences(THEME_PREFS, Context.MODE_PRIVATE).getBoolean("light", false);
        } catch (Exception ignored) {
            return false;
        }
    }

    /** JS: FCM jetonu kaydedildi → arka plan bildirimlerini yalnızca FCM basar (çift bildirim olmasın). */
    static void setFcmActive(Context ctx, boolean on) {
        if (ctx == null) return;
        try {
            ctx.getApplicationContext().getSharedPreferences(FCM_PREFS, Context.MODE_PRIVATE).edit()
                    .putBoolean("active", on).putLong("at", System.currentTimeMillis()).apply();
        } catch (Exception ignored) {}
    }

    static boolean fcmActive(Context ctx) {
        if (ctx == null) return false;
        try {
            return ctx.getApplicationContext().getSharedPreferences(FCM_PREFS, Context.MODE_PRIVATE).getBoolean("active", false);
        } catch (Exception e) {
            return false;
        }
    }

    static void notifyFromJs(Context ctx, String title, String body, String tag) {
        if (ctx != null) appCtx = ctx.getApplicationContext();
        alert(ctx, tag, title, body, true, true);
    }

    private static void pollShiftNotifs(Context ctx, JSONObject me, boolean primed) {
        if (me == null) return;
        SharedPreferences prefs = ctx.getSharedPreferences("lperson_notify_watch", Context.MODE_PRIVATE);
        JSONObject seen;
        try { seen = new JSONObject(prefs.getString("shiftSeen", "{}")); } catch (Exception e) { seen = new JSONObject(); }
        JSONObject nowSeen = new JSONObject();
        // Önceki görülenleri koru (kuyruk kısalınca yeniden basılmasın)
        Iterator<String> keep = seen.keys();
        while (keep.hasNext()) {
            String k = keep.next();
            try { nowSeen.put(k, "1"); } catch (Exception ignored) {}
        }
        JSONArray arr = arrayValues(me.optJSONObject("recentShiftNotifs"));
        if (arr == null) {
            prefs.edit().putString("shiftSeen", nowSeen.toString()).apply();
            return;
        }
        for (int i = 0; i < arr.length(); i++) {
            JSONObject item = mapFields(arr.optJSONObject(i));
            String id = str(item, "id");
            if (id.isEmpty()) continue;
            String title = str(item, "title");
            String body = str(item, "body");
            String tag = str(item, "tag");
            if (tag.isEmpty()) tag = "ct-myshift-" + id;
            if (primed && !seen.has(id) && !watchHandlesTag(tag)) {
                boolean clockTag = tag.startsWith("ct-patron-in-") || tag.startsWith("ct-patron-out-")
                        || tag.startsWith("ct-mgr-clock-");
                // Saat bildirimleri FCM varken Watch'tan basılmaz
                if (!appInForeground) alert(ctx, tag, title, body, !clockTag);
            }
            try { nowSeen.put(id, "1"); } catch (Exception ignored) {}
        }
        prefs.edit().putString("shiftSeen", nowSeen.toString()).apply();
    }

    private static void pollTrayNotifs(Context ctx, String uid, boolean primed) {
        if (uid == null || uid.isEmpty()) return;
        SharedPreferences prefs = ctx.getSharedPreferences("lperson_notify_watch", Context.MODE_PRIVATE);
        JSONObject seen;
        try { seen = new JSONObject(prefs.getString("traySeen", "{}")); } catch (Exception e) { seen = new JSONObject(); }
        JSONObject nowSeen = new JSONObject();
        Iterator<String> keep = seen.keys();
        while (keep.hasNext()) {
            String k = keep.next();
            try { nowSeen.put(k, "1"); } catch (Exception ignored) {}
        }
        JSONArray docs;
        try {
            docs = runQuery(selectQuery("trayNotifs", "userId", uid, 40,
                    new String[]{"title", "body", "tag", "kind", "t", "userId"}));
        } catch (Exception e) {
            return;
        }
        java.util.LinkedHashSet<String> liveIds = new java.util.LinkedHashSet<>(); // LP_NOTIF_FIX_V1
        for (int i = 0; i < docs.length(); i++) {
            JSONObject doc = docs.optJSONObject(i);
            if (doc == null) continue;
            JSONObject f = doc.optJSONObject("fields");
            if (f == null) continue;
            String id = docId(doc);
            if (id.isEmpty()) continue;
            liveIds.add(id);
            String title = str(f, "title");
            String body = str(f, "body");
            String tag = str(f, "tag");
            if (tag.isEmpty()) tag = "ct-myshift-" + id;
            if (primed && !seen.has(id) && !watchHandlesTag(tag) && !appInForeground) {
                alert(ctx, tag, title, body, true);
            }
            try { nowSeen.put(id, "1"); } catch (Exception ignored) {}
        }
        // Çok büyümesin
        if (nowSeen.length() > 120) {
            // Sunucuda hâlâ duran kimlikler mutlaka kalsın; yoksa yeniden bildirim olarak basılırlar.
            JSONObject trimmed = new JSONObject();
            for (String k : liveIds) {
                try { trimmed.put(k, "1"); } catch (Exception ignored) {}
            }
            java.util.ArrayList<String> rest = new java.util.ArrayList<>();
            Iterator<String> it = nowSeen.keys();
            while (it.hasNext()) { String k = it.next(); if (!liveIds.contains(k)) rest.add(k); }
            for (int j = Math.max(0, rest.size() - 80); j < rest.size(); j++) {
                try { trimmed.put(rest.get(j), "1"); } catch (Exception ignored) {}
            }
            nowSeen = trimmed;
        }
        prefs.edit().putString("traySeen", nowSeen.toString()).apply();
    }

    private static void alert(Context ctx, String tag, String title, String body) {
        alert(ctx, tag, title, body, false, false);
    }

    private static void alert(Context ctx, String tag, String title, String body, boolean bypassFcmMute) {
        alert(ctx, tag, title, body, bypassFcmMute, false);
    }

    private static void alert(Context ctx, String tag, String title, String body, boolean bypassFcmMute, boolean fromJs) {
        Notification n = null;
        int id = 0;
        String lastTag = tag;
        NotificationManager nm = null;
        synchronized (ALERT_LOCK) {
            if (ctx != null) appCtx = ctx.getApplicationContext();
            ensureAlertedLoaded(ctx != null ? ctx : appCtx);
            if (muteTrayBecauseFcm && !bypassFcmMute && !fromJs) return;
            // FCM etkinse yoklayıcı (poll) kart basmaz: sunucu bildirimi tek kaynaktır
            if (!fromJs && fcmActive(ctx != null ? ctx : appCtx)) return;
            if (appInForeground && !fromJs) return;
            if (title == null) title = "";
            if (body == null) body = "";
            title = title.trim();
            body = body.trim();
            if (title.isEmpty() || body.isEmpty() || ctx == null) return;
            String family = alertFamily(tag);
            if (recentlyAlertedLocked(tag) || recentlyAlertedLocked(family)) return;
            long nowMs = System.currentTimeMillis();
            String key = tag == null ? "" : tag;
            recentAlerts.put(key, nowMs);
            if (!family.isEmpty()) recentAlerts.put(family, nowMs);
            persistAlerted(ctx, key, family, nowMs);
            nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm == null) return;
            Intent open = new Intent(ctx, MainActivity.class);
            open.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            id = notifId(tag);
            PendingIntent pi = PendingIntent.getActivity(ctx, id, open, piFlags());
            int accent = alertColor(ctx, tag);
            n = new NotificationCompat.Builder(ctx, CH_ALERT)
                    .setSmallIcon(R.drawable.ic_stat_lperson)
                    .setColor(accent)
                    .setContentTitle(title)
                    .setContentText(body)
                    .setStyle(new NotificationCompat.BigTextStyle().bigText(body))
                    .setPriority(NotificationCompat.PRIORITY_HIGH)
                    .setCategory(NotificationCompat.CATEGORY_MESSAGE)
                    .setOnlyAlertOnce(true)
                    .setAutoCancel(true)
                    .setContentIntent(pi)
                    .build();
        }
        if (n != null && nm != null) {
            // FCM de aynı etiketle (tag, id 0) basar: aynı olay tek kart olarak kalır
            try {
                if (lastTag != null && !lastTag.isEmpty()) nm.notify(lastTag, 0, n);
                else nm.notify(id, n);
            } catch (Exception ignored) {}
        }
    }

    private static void cancelLeftoverOngoing(Context ctx) {
        try {
            NotificationManager nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm == null) return;
            nm.cancel(ONGOING_ID);
            if (Build.VERSION.SDK_INT >= 26) {
                try { nm.deleteNotificationChannel("ct_watch"); } catch (Exception ignored) {}
                try { nm.deleteNotificationChannel("ct_watch_min"); } catch (Exception ignored) {}
                try { nm.deleteNotificationChannel("ct_watch_gone"); } catch (Exception ignored) {}
            }
        } catch (Exception ignored) {}
    }

    private static void ensureAlertChannel(Context ctx) {
        if (Build.VERSION.SDK_INT < 26) return;
        NotificationManager nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm == null) return;
        try { nm.deleteNotificationChannel("ct_watch"); } catch (Exception ignored) {}
        try { nm.deleteNotificationChannel("ct_watch_min"); } catch (Exception ignored) {}
        createSoundChannel(ctx, nm);
    }

    /** Uygulamaya özel sesli kanal (res/raw/lperson_notify). Kullanıcı sesi sistem ayarından değiştirebilir. */
    static void createSoundChannel(Context ctx, NotificationManager nm) {
        if (Build.VERSION.SDK_INT < 26 || nm == null) return;
        if (nm.getNotificationChannel(CH_ALERT) != null) return;
        NotificationChannel ch = new NotificationChannel(CH_ALERT, "lPerson bildirimleri", NotificationManager.IMPORTANCE_HIGH);
        ch.setDescription("Vardiya, görev, talep ve giriş/çıkış bildirimleri");
        ch.enableVibration(true);
        ch.enableLights(true);
        try {
            android.net.Uri sound = android.net.Uri.parse("android.resource://" + ctx.getPackageName() + "/" + R.raw.lperson_notify);
            android.media.AudioAttributes attrs = new android.media.AudioAttributes.Builder()
                    .setUsage(android.media.AudioAttributes.USAGE_NOTIFICATION)
                    .setContentType(android.media.AudioAttributes.CONTENT_TYPE_SONIFICATION)
                    .build();
            ch.setSound(sound, attrs);
        } catch (Exception ignored) {}
        nm.createNotificationChannel(ch);
    }

    private static void scheduleKick(Context ctx) {
        AlarmManager am = (AlarmManager) ctx.getSystemService(Context.ALARM_SERVICE);
        if (am == null) return;
        long when = SystemClock.elapsedRealtime() + POLL_MS;
        PendingIntent pi = kickBroadcast(ctx);
        try {
            if (Build.VERSION.SDK_INT >= 23) {
                am.setExactAndAllowWhileIdle(AlarmManager.ELAPSED_REALTIME_WAKEUP, when, pi);
            } else {
                am.setAndAllowWhileIdle(AlarmManager.ELAPSED_REALTIME_WAKEUP, when, pi);
            }
        } catch (Exception e) {
            try {
                am.setAndAllowWhileIdle(AlarmManager.ELAPSED_REALTIME_WAKEUP, when, pi);
            } catch (Exception ignored) {}
        }
    }

    private static void cancelAllKicks(Context ctx) {
        AlarmManager am = (AlarmManager) ctx.getSystemService(Context.ALARM_SERVICE);
        if (am == null) return;
        Intent svc = new Intent(ctx, NotifyWatchService.class);
        try {
            if (Build.VERSION.SDK_INT >= 26) {
                am.cancel(PendingIntent.getForegroundService(ctx, KICK_REQ, svc, piFlags()));
            }
        } catch (Exception ignored) {}
        try { am.cancel(PendingIntent.getService(ctx, KICK_REQ, svc, piFlags())); } catch (Exception ignored) {}
        try { am.cancel(kickBroadcast(ctx)); } catch (Exception ignored) {}
    }

    private static PendingIntent kickBroadcast(Context ctx) {
        Intent i = new Intent(ctx, NotifyWatchBoot.class);
        i.setAction(NotifyWatchBoot.ACTION_POLL);
        return PendingIntent.getBroadcast(ctx, KICK_REQ, i, piFlags());
    }

    private static int piFlags() {
        int flags = PendingIntent.FLAG_UPDATE_CURRENT;
        if (Build.VERSION.SDK_INT >= 23) flags |= PendingIntent.FLAG_IMMUTABLE;
        return flags;
    }

    private static String readSessionUid(Context context) {
        try {
            String raw = context.getSharedPreferences("lperson_widget_session", MODE_PRIVATE).getString("ct_session", "");
            if (raw == null || raw.isEmpty()) return "";
            return new JSONObject(raw).optString("uid", "").trim();
        } catch (Exception e) {
            return "";
        }
    }

    private static JSONObject getFields(String pathAndQuery) throws Exception {
        String join = pathAndQuery.contains("?") ? "&" : "?";
        String body = http("GET", DOC_ROOT + pathAndQuery + join + "key=" + API_KEY, null);
        if (body == null || body.isEmpty() || body.charAt(0) != '{') return null;
        JSONObject doc = new JSONObject(body);
        if (doc.has("error")) return null;
        JSONObject fields = doc.optJSONObject("fields");
        return fields == null ? new JSONObject() : fields;
    }

    private static JSONArray runQuery(JSONObject query) throws Exception {
        String body = http("POST", RUN_QUERY, query.toString());
        JSONArray out = new JSONArray();
        if (body == null || body.isEmpty() || body.charAt(0) != '[') return out;
        JSONArray arr = new JSONArray(body);
        for (int i = 0; i < arr.length(); i++) {
            JSONObject row = arr.optJSONObject(i);
            if (row == null) continue;
            JSONObject doc = row.optJSONObject("document");
            if (doc != null) out.put(doc);
        }
        return out;
    }

    private static JSONObject selectQuery(String collection, String field, String value, int limit, String[] select) throws Exception {
        JSONArray fields = new JSONArray();
        for (String s : select) fields.put(new JSONObject().put("fieldPath", s));
        JSONObject where = new JSONObject()
                .put("fieldFilter", new JSONObject()
                        .put("field", new JSONObject().put("fieldPath", field))
                        .put("op", "EQUAL")
                        .put("value", new JSONObject().put("stringValue", value)));
        JSONObject structured = new JSONObject()
                .put("from", new JSONArray().put(new JSONObject().put("collectionId", collection)))
                .put("where", where)
                .put("limit", limit)
                .put("select", new JSONObject().put("fields", fields));
        return new JSONObject().put("structuredQuery", structured);
    }

    private static String http(String method, String url, String json) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setConnectTimeout(12000);
        c.setReadTimeout(15000);
        c.setRequestMethod(method);
        if (json != null) {
            c.setDoOutput(true);
            c.setRequestProperty("Content-Type", "application/json; charset=utf-8");
            byte[] bytes = json.getBytes(StandardCharsets.UTF_8);
            c.getOutputStream().write(bytes);
        }
        int code = c.getResponseCode();
        InputStream in = code >= 400 ? c.getErrorStream() : c.getInputStream();
        if (in == null) return "";
        ByteArrayOutputStream buf = new ByteArrayOutputStream();
        byte[] tmp = new byte[4096];
        int n;
        while ((n = in.read(tmp)) >= 0) buf.write(tmp, 0, n);
        in.close();
        c.disconnect();
        if (code >= 400) return "";
        return buf.toString("UTF-8");
    }

    private static String lookupName(String uid) {
        if (uid == null || uid.isEmpty()) return "Çalışan";
        try {
            JSONObject f = getFields("users/" + enc(uid) + "?mask.fieldPaths=name");
            String name = str(f, "name");
            return name.isEmpty() ? "Çalışan" : name;
        } catch (Exception e) {
            return "Çalışan";
        }
    }

    private static String requestTitle(JSONObject f) {
        String type = str(f, "type");
        if ("adv".equals(type)) return "Avans Talebi";
        if ("leave".equals(type)) return bool(f, "isHourlyLeave", false) ? "Saatlik İzin Talebi" : "İzin Talebi";
        if ("hour".equals(type)) return "Saat Düzenleme Talebi";
        if ("shift_swap".equals(type)) return "Vardiya Takası";
        return "Yeni Talep";
    }

    private static String requestBody(JSONObject f, String name, String currency) {
        String type = str(f, "type");
        if ("adv".equals(type)) return name + ", " + currency + money(f) + " tutarında avans talebi gönderdi.";
        if ("leave".equals(type) && bool(f, "isHourlyLeave", false)) {
            return name + ", " + fallback(str(f, "startDate"), "—") + " " + str(f, "startTime") + "–" + str(f, "endTime") + " saatlik izin talebi gönderdi.";
        }
        if ("leave".equals(type)) {
            return name + ", " + fallback(str(f, "startDate"), "—") + " → " + fallback(str(f, "endDate"), "—") + " izin talebi gönderdi.";
        }
        if ("hour".equals(type)) return name + ", " + fallback(str(f, "dateKey"), "—") + " günü için saat düzenleme talebi gönderdi.";
        if ("shift_swap".equals(type)) return name + " vardiya takası talebi gönderdi.";
        return name + " yeni bir talep gönderdi.";
    }

    private static String workerTitle(JSONObject f) {
        String type = str(f, "type");
        if ("adv".equals(type)) return "Avans Talebi";
        if ("leave".equals(type)) return "İzin Talebi";
        if ("hour".equals(type)) return "Saat Düzenleme Talebi";
        if ("shift_swap".equals(type)) return "Vardiya Takası";
        return "Talep Sonucu";
    }

    private static String workerBody(JSONObject f, String name, String verdict, String currency) {
        String type = str(f, "type");
        String cur = currency == null || currency.isEmpty() ? "₺" : currency;
        if ("adv".equals(type)) {
            return "Sayın " + name + ", " + cur + money(f) + " tutarındaki avans talebiniz " + verdict + ".";
        }
        if ("leave".equals(type)) return "Sayın " + name + ", izin talebiniz " + verdict + ".";
        if ("hour".equals(type)) return "Sayın " + name + ", " + fallback(str(f, "dateKey"), "—") + " günü için saat düzenleme talebiniz " + verdict + ".";
        return "Sayın " + name + ", talebiniz " + verdict + ".";
    }

    private static int[] shiftStats(JSONObject day) {
        int starts = 0;
        int closed = 0;
        JSONArray values = arrayValues(day.optJSONObject("shifts"));
        if (values != null) {
            for (int i = 0; i < values.length(); i++) {
                JSONObject sf = mapFields(values.optJSONObject(i));
                if (bool(sf, "silent", false)) continue;
                String start = str(sf, "start");
                String end = str(sf, "end");
                if (!start.isEmpty()) starts++;
                if (!start.isEmpty() && !end.isEmpty()) closed++;
            }
        }
        if (starts == 0) {
            String start = str(day, "start");
            String end = str(day, "end");
            if (!start.isEmpty()) starts = 1;
            if (!start.isEmpty() && !end.isEmpty()) closed = 1;
        }
        return new int[]{starts, closed};
    }

    private static String lastTime(JSONObject day, boolean wantEnd) {
        String found = "";
        JSONArray values = arrayValues(day.optJSONObject("shifts"));
        if (values != null) {
            for (int i = 0; i < values.length(); i++) {
                JSONObject sf = mapFields(values.optJSONObject(i));
                if (bool(sf, "silent", false)) continue;
                String start = str(sf, "start");
                String end = str(sf, "end");
                if (wantEnd) {
                    if (!start.isEmpty() && !end.isEmpty()) found = end;
                } else if (!start.isEmpty()) {
                    found = start;
                }
            }
        }
        if (found.isEmpty()) found = str(day, wantEnd ? "end" : "start");
        return found;
    }

    private static JSONArray arrayValues(JSONObject value) {
        if (value == null) return null;
        JSONObject arr = value.optJSONObject("arrayValue");
        if (arr == null) return null;
        return arr.optJSONArray("values");
    }

    private static JSONObject mapFields(JSONObject value) {
        if (value == null) return new JSONObject();
        JSONObject mv = value.optJSONObject("mapValue");
        if (mv == null) return new JSONObject();
        JSONObject f = mv.optJSONObject("fields");
        return f == null ? new JSONObject() : f;
    }

    private static boolean isTerminated(JSONObject fields) {
        JSONObject v = fields == null ? null : fields.optJSONObject("terminatedAt");
        if (v == null || v.has("nullValue")) return false;
        if (v.has("stringValue")) return !v.optString("stringValue", "").isEmpty();
        return v.has("timestampValue") || v.has("integerValue");
    }

    private static String str(JSONObject fields, String key) {
        if (fields == null) return "";
        JSONObject v = fields.optJSONObject(key);
        if (v == null) return "";
        if (v.has("stringValue")) return v.optString("stringValue", "");
        if (v.has("integerValue")) return v.optString("integerValue", "");
        if (v.has("doubleValue")) return v.optString("doubleValue", "");
        return "";
    }

    private static boolean bool(JSONObject fields, String key, boolean def) {
        JSONObject v = fields == null ? null : fields.optJSONObject(key);
        if (v == null || !v.has("booleanValue")) return def;
        return v.optBoolean("booleanValue", def);
    }

    private static String money(JSONObject fields) {
        JSONObject v = fields == null ? null : fields.optJSONObject("amount");
        if (v == null) return "0,00";
        double n = 0;
        if (v.has("doubleValue")) n = v.optDouble("doubleValue", 0);
        else if (v.has("integerValue")) n = v.optDouble("integerValue", 0);
        else if (v.has("stringValue")) {
            try { n = Double.parseDouble(v.optString("stringValue", "0").replace(",", ".")); } catch (Exception ignored) {}
        }
        return String.format(Locale.forLanguageTag("tr-TR"), "%,.2f", n);
    }

    private static boolean recent(String iso, long windowMs) {
        if (iso == null || iso.isEmpty()) return true;
        try {
            String s = iso.endsWith("Z") ? iso.substring(0, iso.length() - 1) : iso;
            int dot = s.indexOf('.');
            if (dot > 0) s = s.substring(0, dot);
            if (s.length() >= 19) s = s.substring(0, 19);
            SimpleDateFormat f = new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss", Locale.US);
            f.setTimeZone(TimeZone.getTimeZone("UTC"));
            Date d = f.parse(s);
            if (d == null) return true;
            long age = System.currentTimeMillis() - d.getTime();
            return age >= -60000 && age < windowMs;
        } catch (Exception e) {
            return true;
        }
    }

    private static void copyInto(JSONObject target, JSONObject source) {
        Iterator<String> it = target.keys();
        java.util.ArrayList<String> drop = new java.util.ArrayList<>();
        while (it.hasNext()) {
            String k = it.next();
            if (!source.has(k)) drop.add(k);
        }
        for (String k : drop) target.remove(k);
        Iterator<String> keys = source.keys();
        while (keys.hasNext()) {
            String k = keys.next();
            try { target.put(k, source.optString(k, "")); } catch (Exception ignored) {}
        }
    }

    private static String todayKey() {
        SimpleDateFormat f = new SimpleDateFormat("yyyy-MM-dd", Locale.US);
        f.setTimeZone(TimeZone.getTimeZone("Europe/Istanbul"));
        return f.format(new Date());
    }

    private static String enc(String s) {
        try { return URLEncoder.encode(s, "UTF-8").replace("+", "%20"); } catch (Exception e) { return s; }
    }

    private static String fallback(String s, String fb) {
        return s == null || s.isEmpty() ? fb : s;
    }

    private static int parseInt(String s) {
        try { return Integer.parseInt(s); } catch (Exception e) { return 0; }
    }

    private static String docId(JSONObject doc) {
        String name = doc.optString("name", "");
        int i = name.lastIndexOf('/');
        return i >= 0 ? name.substring(i + 1) : "";
    }

    private static int notifId(String tag) {
        int h = tag == null ? 1 : (tag.hashCode() & 0x7fffffff);
        if (h < 2000) h += 2000;
        if (h == ONGOING_ID) h = 71002;
        return h;
    }
}
