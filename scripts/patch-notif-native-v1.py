# LP_NOTIF_FIX_V1 (native): traySeen kırpılırken en YENİ kimlikler siliniyordu,
# bir sonraki taramada eski bildirimler telefonda yeniden "yeni" gibi çıkıyordu.
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
if "LP_NOTIF_FIX_V1" in s:
    print("zaten uygulanmış"); sys.exit(0)
def rep(old, new):
    global s
    assert s.count(old) == 1, old[:60]
    s = s.replace(old, new)
rep('''        for (int i = 0; i < docs.length(); i++) {
            JSONObject doc = docs.optJSONObject(i);
            if (doc == null) continue;
            JSONObject f = doc.optJSONObject("fields");
            if (f == null) continue;
            String id = docId(doc);
            if (id.isEmpty()) continue;''',
'''        java.util.LinkedHashSet<String> liveIds = new java.util.LinkedHashSet<>(); // LP_NOTIF_FIX_V1
        for (int i = 0; i < docs.length(); i++) {
            JSONObject doc = docs.optJSONObject(i);
            if (doc == null) continue;
            JSONObject f = doc.optJSONObject("fields");
            if (f == null) continue;
            String id = docId(doc);
            if (id.isEmpty()) continue;
            liveIds.add(id);''')
rep('''        if (nowSeen.length() > 120) {
            JSONObject trimmed = new JSONObject();
            int n = 0;
            Iterator<String> it = nowSeen.keys();
            while (it.hasNext()) {
                String k = it.next();
                if (n++ >= 80) break;
                try { trimmed.put(k, "1"); } catch (Exception ignored) {}
            }
            nowSeen = trimmed;
        }''',
'''        if (nowSeen.length() > 120) {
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
        }''')
open(p, "w", encoding="utf-8", newline="").write(s)
print("tamam")
