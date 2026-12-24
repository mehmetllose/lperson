import sys
p=sys.argv[1]
s=open(p,encoding='utf-8').read()
def rep(old,new,count=1):
    global s
    n=s.count(old)
    assert n==count, (n, old[:80])
    s=s.replace(old,new)

# 1) Native Watch: FCM varken 3 sn'lik Firestore yoklamasını durdur
rep('''        if (native && currentUser && currentUser.id && !window.__inlineWidgetHost && currentUser.role !== "platformAdmin") {
          AndroidNotifyWatch.start();''','''        // LP_READS_V2: FCM etkinse yoklayıcı zaten bildirim basmıyor; yalnız Firestore okuması yapıyordu
        // (3 sn'de bir onlarca belge → günde yüz binlerce okuma). FCM varken yoklamayı kapat.
        let fcmOn = false;
        try { fcmOn = window.__ctFcmActive === true || localStorage.getItem("ct_fcm_on") === "1"; } catch (e2) {}
        if (native && currentUser && currentUser.id && !window.__inlineWidgetHost && currentUser.role !== "platformAdmin" && !fcmOn) {
          AndroidNotifyWatch.start();''')
rep('''      try { if (window.AndroidNotifyWatch && AndroidNotifyWatch.setFcmActive) AndroidNotifyWatch.setFcmActive(!!on); } catch (e) {}
    }''','''      try { if (window.AndroidNotifyWatch && AndroidNotifyWatch.setFcmActive) AndroidNotifyWatch.setFcmActive(!!on); } catch (e) {}
      // LP_READS_V2: FCM geldi → arka plan Firestore yoklamasını durdur
      try { if (on && window.AndroidNotifyWatch && AndroidNotifyWatch.stop) AndroidNotifyWatch.stop(); } catch (e) {}
    }''')

# 2) Giriş: tüm users + companies koleksiyonu yerine hedefli sorgu
rep('''      // Try Firestore sync if available, otherwise fall back to cache
      if (_fbReady) {
        try {
          await syncFromFirestore({ skipRecords: true, skipRequests: true });''','''      // Try Firestore sync if available, otherwise fall back to cache
      // LP_READS_V2: önce yalnız eşleşen kullanıcıyı ve şirketini oku; bulunamazsa eski tam okumaya düş.
      let _lpTargetedOk = false;
      if (_fbReady) {
        try { _lpTargetedOk = await lpLoginTargetedFetch(rawLogin); } catch (e) { console.warn("Hedefli giriş okuması:", e.message); }
      }
      if (_fbReady && !_lpTargetedOk) {
        try {
          await syncFromFirestore({ skipRecords: true, skipRequests: true });''')
rep('''    async function doLogin() {''','''    /** LP_READS_V2: girişte yalnız kullanıcı adı / telefonu eşleşen belgeleri ve şirketlerini oku. */
    async function lpLoginTargetedFetch(rawLogin) {
      const raw = String(rawLogin || "").trim();
      if (!raw || !_firestore) return false;
      const names = Array.from(new Set([raw, raw.toLowerCase(), raw.toUpperCase(), raw.charAt(0).toUpperCase() + raw.slice(1).toLowerCase()])).slice(0, 10);
      const ten = phoneDigitsTr(raw);
      const phones = ten.length === 10
        ? Array.from(new Set([formatTrPhoneDisplay("0" + ten), "0" + ten, ten, "90" + ten, "+90" + ten, "+90 " + ten, "+90" + formatTrPhoneDisplay("0" + ten).slice(1), raw])).slice(0, 10)
        : [];
      const qs = [_firestore.collection("users").where("username", "in", names).get()];
      if (phones.length) qs.push(_firestore.collection("users").where("phone", "in", phones).get());
      const snaps = await withTimeout(Promise.all(qs), 9000, "login-users");
      const found = new Map();
      snaps.forEach(sn => sn.docs.forEach(d => found.set(d.id, { id: d.id, ...d.data() })));
      const hits = Array.from(found.values()).filter(u => loginIdentityMatches(u, raw));
      if (!hits.length) return false;
      // Platform yöneticisi panelde tüm şirketleri görür: eski tam okuma yolunu kullan.
      if (hits.some(u => u.role === "platformAdmin")) return false;
      if (!DB) DB = { users: [], companies: [], records: {}, advances: {}, requests: [], tasklists: {}, platformNotif: { templates: mergePlatformNotifTemplates({}) } };
      if (!Array.isArray(DB.users)) DB.users = [];
      if (!Array.isArray(DB.companies)) DB.companies = [];
      hits.forEach(u => {
        const ix = DB.users.findIndex(x => x.id === u.id);
        if (ix >= 0) DB.users[ix] = u; else DB.users.push(u);
      });
      const cids = Array.from(new Set(hits.map(u => u.role !== "platformAdmin" ? String(u.companyId || "") : "").filter(Boolean)));
      await Promise.all(cids.map(async cid => {
        try {
          const c = await withTimeout(_firestore.collection("companies").doc(cid).get(), 9000, "login-company");
          if (!c.exists) return;
          const comp = { id: c.id, ...c.data() };
          const ix = DB.companies.findIndex(x => x.id === comp.id);
          if (ix >= 0) DB.companies[ix] = comp; else DB.companies.push(comp);
        } catch (e) {}
      }));
      return true;
    }

    async function doLogin() {''')

# 3) Platform yöneticisi: canlı dinleyici yok → her sekme/odak dönüşünde tüm koleksiyonları okumasın
rep('''      if (!currentUser || window.__inlineWidgetHost) return;
      if (_freshSyncPromise) return _freshSyncPromise;''','''      if (!currentUser || window.__inlineWidgetHost) return;
      if (_freshSyncPromise) return _freshSyncPromise;
      // LP_READS_V2: platform yöneticisi tüm şirketleri tek seferlik okur; en fazla 10 dk'da bir tazele (Yenile düğmesi anında).
      if (currentUser.role === "platformAdmin" && reason !== "cold-start" && _lastResumeSyncAt && Date.now() - _lastResumeSyncAt < 10 * 60 * 1000) return;''')
rep('''      if (!currentUser || window.__inlineWidgetHost || _resumeSyncPromise || (!force && Date.now() - _lastResumeSyncAt < 12000)) return;''','''      if (!currentUser || window.__inlineWidgetHost || _resumeSyncPromise || (!force && Date.now() - _lastResumeSyncAt < (currentUser.role === "platformAdmin" ? 10 * 60 * 1000 : 12000))) return;''')
open(p,'w',encoding='utf-8').write(s)
print('ok')
