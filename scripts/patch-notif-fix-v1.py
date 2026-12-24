# LP_NOTIF_FIX_V1: Bildirimler sayfası tarih/sıra/çift kayıt düzeltmesi
# Kullanım: python patch-notif-fix-v1.py public/index.html
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
if "LP_NOTIF_FIX_V1" in s:
    print("zaten uygulanmış"); sys.exit(0)

def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, (n, old[:80])
    s = s.replace(old, new)

# 1) Tepsi/vardiya bildirimleri: gerçek gönderim zamanı + eski kayıtların tarihini onar
rep('''    function deliverIncomingTrayNotif(n, initial) {
      if (!n || !n.id || !currentUser) return;
      const seen = readShiftNotifSeen();
      const id = String(n.id);
      if (seen.has(id)) return;
      seen.add(id);
      writeShiftNotifSeen(seen);
      const title = String(n.title || "Bildirim");
      const body = String(n.body || "");
      if (!title || !body) return;
      const tag = String(n.tag || ("ct-myshift-" + id));
      // Uygulama içi Bildirimler: açılışta da (initial) geçmiş kayıtlar görünsün; sistem bildirimi yalnızca canlıda.
      pushWorkerFeed({ title, body, kind: n.kind || "shift_plan", tag });
      if (initial) return;''',
'''    // LP_NOTIF_FIX_V1: bildirimin gerçek zamanı (t ya da createdAt), yoksa 0
    function lpNotifTime(n) {
      if (!n) return 0;
      const t = Number(n.t);
      if (Number.isFinite(t) && t > 0) return t;
      const c = n.createdAt;
      if (c && typeof c.toMillis === "function") { try { return c.toMillis(); } catch (e) {} }
      if (c && c.seconds) return Number(c.seconds) * 1000;
      const iso = Date.parse(c || "");
      return Number.isFinite(iso) ? iso : 0;
    }
    function deliverIncomingTrayNotif(n, initial) {
      if (!n || !n.id || !currentUser) return;
      const id = String(n.id);
      const tag = String(n.tag || ("ct-myshift-" + id));
      const realT = lpNotifTime(n);
      // Daha önce bugünün tarihiyle kaydedilmiş eski bildirimlerin saatini düzelt
      if (realT) lpWorkerFeedFixTime(tag, id, realT);
      const seen = readShiftNotifSeen();
      if (seen.has(id)) return;
      seen.add(id);
      writeShiftNotifSeen(seen);
      const title = String(n.title || "Bildirim");
      const body = String(n.body || "");
      if (!title || !body) return;
      // 14 günden eski kayıtlar listeye yeniden düşmesin
      if (initial && realT && realT < Date.now() - 14 * 24 * 3600 * 1000) return;
      // Uygulama içi Bildirimler: açılışta da (initial) geçmiş kayıtlar görünsün; sistem bildirimi yalnızca canlıda.
      pushWorkerFeed({ title, body, kind: n.kind || "shift_plan", tag, nid: id, t: realT || undefined });
      if (initial) return;''')

# 2) Görülen kimlik listesi 150'de kesilince eski bildirimler yeniden geliyordu
rep('''JSON.stringify([...set].slice(-150))''', '''JSON.stringify([...set].slice(-400))''')

# 3) pushWorkerFeed: tag/nid ile tekrar engelle, gerçek zamanı koru, zamana göre sırala
rep('''        const tag = String(entry.tag || "");
        if (tag && arr.some(x => x && String(x.tag || "") === tag)) return;
        arr.unshift({ t: Date.now(), ...entry, title: titleU, body: bodyU, tag });
        localStorage.setItem(key, JSON.stringify(arr.slice(0, 80)));''',
'''        const tag = String(entry.tag || "");
        const nid = entry.nid ? String(entry.nid) : "";
        const realT = Number(entry.t) > 0 ? Number(entry.t) : 0;
        const dup = arr.find(x => x && ((tag && String(x.tag || "") === tag) || (nid && String(x.nid || "") === nid)));
        if (dup) {
          // Aynı bildirim ikinci yoldan geldi (FCM + tepsi): yalnız eksik bilgileri tamamla
          let ch = false;
          if (nid && !dup.nid) { dup.nid = nid; ch = true; }
          if (realT && Number(dup.t) > realT) { dup.t = realT; ch = true; }
          if (ch) {
            arr.sort((a, b) => (Number(b?.t) || 0) - (Number(a?.t) || 0));
            localStorage.setItem(key, JSON.stringify(arr.slice(0, 80)));
          }
          return;
        }
        const now = Date.now();
        const item = { ...entry, t: realT || now, rt: now, title: titleU, body: bodyU, tag };
        if (!nid) delete item.nid;
        arr.unshift(item);
        arr.sort((a, b) => (Number(b?.t) || 0) - (Number(a?.t) || 0));
        localStorage.setItem(key, JSON.stringify(arr.slice(0, 80)));''')

# yardımcı: tepsiden gelen gerçek zamanla eski kaydı onar
rep('''    const WORKER_FEED_KEY = "ct_worker_feed_v1";''',
'''    const WORKER_FEED_KEY = "ct_worker_feed_v1";
    function lpWorkerFeedFixTime(tag, nid, realT) {
      if (!currentUser?.id || !realT) return;
      try {
        const key = WORKER_FEED_KEY + "_" + currentUser.id;
        const arr = JSON.parse(localStorage.getItem(key) || "[]");
        if (!Array.isArray(arr)) return;
        const it = arr.find(x => x && ((tag && String(x.tag || "") === String(tag)) || (nid && String(x.nid || "") === String(nid))));
        if (!it || Number(it.t) === realT) return;
        // Yalnızca ileri kaymış (yanlışlıkla "şimdi" yazılmış) kayıtları geri çek
        if (Number(it.t) < realT) return;
        it.t = realT;
        if (nid && !it.nid) it.nid = String(nid);
        if (!it.rt) it.rt = realT;
        arr.sort((a, b) => (Number(b?.t) || 0) - (Number(a?.t) || 0));
        localStorage.setItem(key, JSON.stringify(arr));
        if (currentPage === "worker-notifications") { clearTimeout(window.__lpFeedFixT); window.__lpFeedFixT = setTimeout(() => { try { renderWorkerNotificationsPage(); } catch (e) {} }, 120); }
      } catch (e) {}
    }
    function lpFeedTimeLabel(t) {
      const d = new Date(Number(t) || Date.now());
      const hm = d.toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" });
      const today = new Date(); today.setHours(0, 0, 0, 0);
      const day = new Date(d); day.setHours(0, 0, 0, 0);
      const diff = Math.round((today - day) / 86400000);
      if (diff === 0) return "Bugün " + hm;
      if (diff === 1) return "Dün " + hm;
      if (diff > 1 && diff < 7) return d.toLocaleDateString("tr-TR", { weekday: "long" }) + " " + hm;
      return d.toLocaleDateString("tr-TR", { day: "numeric", month: "long", year: day.getFullYear() === today.getFullYear() ? undefined : "numeric" }) + " " + hm;
    }''')

# 4) Liste: zamana göre sırala, okunaklı tarih
rep('''      if (_workerNotifFilter && _workerNotifFilter !== "all") {
        arr = arr.filter(it => String(it.kind || "").startsWith(_workerNotifFilter));
      }
      const blocks = [];''',
'''      if (!Array.isArray(arr)) arr = [];
      if (_workerNotifFilter && _workerNotifFilter !== "all") {
        arr = arr.filter(it => String(it.kind || "").startsWith(_workerNotifFilter));
      }
      arr = arr.filter(Boolean).sort((a, b) => (Number(b.t) || 0) - (Number(a.t) || 0));
      const blocks = [];''')
rep('''${new Date(it.t || Date.now()).toLocaleString("tr-TR")} · dokunarak ilgili sayfaya git''',
    '''<span title="${escHtml(new Date(Number(it.t) || Date.now()).toLocaleString("tr-TR"))}">${escHtml(lpFeedTimeLabel(it.t))}</span> · dokunarak ilgili sayfaya git''')

# 5) Okunmamış sayısı: geliş zamanına göre (geç gelen eski bildirim de "yeni" sayılsın)
rep('''        return arr.filter(it => Number(it.t || 0) > seen).length;''',
    '''        return arr.filter(it => Number((it && (it.rt || it.t)) || 0) > seen).length;''')

# 6) FCM: her vardiya bildirimi aynı "ct-fcm-shift_plan" etiketini alıyordu (ikincisi listeye düşmüyordu)
rep('''            let tag = "ct-fcm-" + (data.requestId || data.workerId || ct || "x");
            if (ct === "clock_in")''',
'''            let tag = lpFcmFallbackTag(data, title, body);
            if (ct === "clock_in")''')
rep('''            pushWorkerFeed({ title, body, kind: pushKindFromFcmData(data), tag });
            void notifyDeviceNow(title, body, tag, { fromPush: true });''',
'''            pushWorkerFeed({ title, body, kind: pushKindFromFcmData(data), tag, nid: data.notifId || "" });
            void notifyDeviceNow(title, body, tag, { fromPush: true });''')
rep('''              const tag = String(data.tag || note.tag || ("ct-fcm-" + (data.requestId || data.ct || "x")));
              if (t || b) pushWorkerFeed({ title: t, body: b, kind: pushKindFromFcmData(data), tag });''',
'''              let tag = String(data.tag || note.tag || "");
              if (!tag) {
                const ct2 = String(data.ct || "");
                const ck = (String(b).match(/(\\d{1,2}:\\d{2})\\s*$/) || [])[1] || "";
                if (ct2 === "clock_in") tag = "ct-patron-in-" + (data.workerId || "") + "-" + (data.dateKey || "") + "-" + ck;
                else if (ct2 === "clock_out") tag = "ct-patron-out-" + (data.workerId || "") + "-" + (data.dateKey || "") + "-" + ck;
                else if (ct2 === "request_new") tag = "ct-req-" + (data.requestId || "");
                else if (ct2 === "request_resolved") tag = "ct-myreq-" + (data.requestId || "") + "-" + (data.status === "approved" ? "ok" : "no");
                else tag = lpFcmFallbackTag(data, t, b);
              }
              if (t || b) pushWorkerFeed({ title: t, body: b, kind: pushKindFromFcmData(data), tag, nid: data.notifId || "" });''')
rep('''    function pushKindFromFcmData(data) {''',
'''    function lpFcmFallbackTag(data, title, body) {
      if (data && data.notifId) return "ct-tray-" + data.notifId;
      if (data && data.requestId) return "ct-fcm-" + data.requestId;
      const str = String(data?.ct || "") + "|" + String(title || "") + "|" + String(body || "");
      let h = 0;
      for (let i = 0; i < str.length; i++) h = (h * 31 + str.charCodeAt(i)) | 0;
      return "ct-fcm-" + String(data?.ct || "x") + "-" + (h >>> 0).toString(36);
    }
    function pushKindFromFcmData(data) {''')

# 7) Talep bildirimleri: FCM ile aynı etiket + talebin kendi zamanı (çift kart olmasın)
rep('''      pushWorkerFeed({ title: n.title, body: n.body, kind });
    }''',
'''      pushWorkerFeed({ title: n.title, body: n.body, kind, tag: "ct-req-" + r.id, t: Date.parse(r.createdAt || "") || undefined });
    }''')
rep('''            void notifyDeviceNow(title, body, "ct-req-peerok-" + r.id);
            try { showToast(title + " — " + body); } catch (e) {}
            pushWorkerFeed({ title, body, kind: "request_shift_swap" });''',
'''            void notifyDeviceNow(title, body, "ct-req-peerok-" + r.id);
            try { showToast(title + " — " + body); } catch (e) {}
            pushWorkerFeed({ title, body, kind: "request_shift_swap", tag: "ct-req-peerok-" + r.id });''')
rep('''            void notifyDeviceNow(title, body, "ct-swap-peer-" + r.id);
            try { showToast(title + " — " + body); } catch (e) {}
            pushWorkerFeed({ title, body, kind: "request_shift_swap" });''',
'''            void notifyDeviceNow(title, body, "ct-swap-peer-" + r.id);
            try { showToast(title + " — " + body); } catch (e) {}
            pushWorkerFeed({ title, body, kind: "request_shift_swap", tag: "ct-swap-peer-" + r.id });''')
rep('''      void notifyDeviceNow(title, body, "ct-myreq-" + r.id + "-" + (approved ? "ok" : "no"));
      try { showToast(body, approved ? "success" : "warn"); } catch (e) {}
      pushWorkerFeed({ title, body, kind: "request_" + (typ || "") });''',
'''      void notifyDeviceNow(title, body, "ct-myreq-" + r.id + "-" + (approved ? "ok" : "no"));
      try { showToast(body, approved ? "success" : "warn"); } catch (e) {}
      pushWorkerFeed({ title, body, kind: "request_" + (typ || ""), tag: "ct-myreq-" + r.id + "-" + (approved ? "ok" : "no"), t: Date.parse(r.resolvedAt || "") || undefined });''')

open(p, "w", encoding="utf-8", newline="").write(s)
print("tamam")
