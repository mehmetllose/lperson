# lperson Firestore okuma optimizasyonu (1.1.47-perf). Kullanım: python3 opt.py <in.html> <out.html>
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
if 'LP_PERF_V1' in s:
    print('zaten uygulanmis'); open(dst, 'w', encoding='utf-8').write(s); sys.exit(0)
def rep(old, new, cnt=1):
    global s
    n = s.count(old)
    assert n == cnt, (old[:90], n)
    s = s.replace(old, new)

# 1) Patron ana sayfası 30 sn'de bir TÜM talepler koleksiyonunu sunucudan okuyordu (asıl maliyet).
#    Talepler zaten canlı dinleyiciyle (requests where companyId) güncel; sadece yeniden çiz.
rep('''        // Sadece requests koleksiyonunu yenile (hızlı)
        if (_fbReady && _firestore) {
          const snap = await _firestore.collection("requests").get();
          DB.requests = snap.docs.map(d => ({ id: d.id, ...d.data() }));
          localCacheSave();
        }''', '''        // LP_PERF_V1: talepler canlı dinleyiciyle zaten güncel → sunucudan tekrar okuma yok.
        // Dinleyici yoksa yalnız bu şirketin talepleri okunur (eskiden tüm koleksiyon, 30 sn'de bir).
        if (_fbReady && _firestore && !lpLiveSyncActive() && currentUser?.companyId) {
          const snap = await _firestore.collection("requests").where("companyId", "==", String(currentUser.companyId)).get();
          DB.requests = snap.docs.map(d => ({ id: d.id, ...d.data() }));
          localCacheSave();
        }''')

# 2) Yardımcılar + uygulamaya dönüş / internet geri gelince gereksiz tam okuma yok
rep('''    // ── Taze veri: soğuk açılış / uzun arka plan dönüşü / geç Firebase hazırlığı ──
    let _freshSyncPromise = null;''', '''    // ── LP_PERF_V1: canlı dinleyiciler açıkken tekrar tekrar tam okuma yapma ──
    // Firestore SDK bağlantı koparsa kendisi yeniden bağlanır ve yalnız değişen belgeleri getirir.
    const LP_RELISTEN_AFTER_MS = 20 * 60 * 1000;   // bundan uzun arka planda kalınırsa dinleyiciler yeniden kurulur
    const LP_NONLIVE_REC_TTL_MS = 5 * 60 * 1000;   // canlı dinlenmeyen personel kayıtları en fazla 5 dk'da bir
    let _lpNonLiveRecAt = 0;
    let _lpOfflineAt = 0;
    function lpLiveSyncActive() {
      try { return !!(_fbReady && currentUser && currentUser.companyId && _firestoreUsersUnsub && _firestoreLiveUnsubs.length); } catch (e) { return false; }
    }
    /** Canlı dinlenmeyen personellerin kayıt/avans/görev belgelerini getir (personel ekranları için). */
    async function lpRefreshNonLiveRecords(force) {
      if (!_fbReady || !_firestore || !currentUser || currentUser.role === "platformAdmin") return;
      if (!force && Date.now() - _lpNonLiveRecAt < LP_NONLIVE_REC_TTL_MS) return;
      _lpNonLiveRecAt = Date.now();
      const cid = String(currentUser.companyId || "");
      const ids = (DB.users || []).filter(u => u.role === "calisan" && (!cid || u.companyId === cid) && !_firestoreRecUnsubs[u.id]).map(u => u.id);
      if (!ids.length) return;
      if (!DB.records) DB.records = {};
      if (!DB.advances) DB.advances = {};
      if (!DB.tasklists) DB.tasklists = {};
      await Promise.all(ids.map(async id => {
        const [rSnap, aSnap, tSnap] = await Promise.all([
          fsGetDoc("records", id).catch(() => undefined), fsGetDoc("advances", id).catch(() => undefined), fsGetDoc("tasklists", id).catch(() => undefined),
        ]);
        if (_firestoreRecUnsubs[id]) return; // bu arada canlı dinleyici açıldıysa onun verisi geçerli
        if (rSnap !== undefined) DB.records[id] = rSnap?.data_ || {};
        if (aSnap !== undefined) DB.advances[id] = aSnap?.data_ || {};
        if (tSnap !== undefined) DB.tasklists[id] = tSnap?.data_ || {};
      }));
      try { localCacheSave(); } catch (e) {}
    }
    window.addEventListener("offline", () => { if (!_lpOfflineAt) _lpOfflineAt = Date.now(); });

    // ── Taze veri: soğuk açılış / uzun arka plan dönüşü / geç Firebase hazırlığı ──
    let _freshSyncPromise = null;''')

rep('''      _freshSyncPromise = (async () => {
        if (!_fbReady) { try { await withTimeout(loadFirebaseSdks(), 15000, "fresh-firebase"); } catch (e) {} }
        if (!_fbReady || !currentUser) return;
        try { await withTimeout(syncFromFirestore(), 20000, "fresh-sync"); } catch (e) { console.warn("Taze veri (" + reason + "):", e.message); }''', '''      _freshSyncPromise = (async () => {
        if (!_fbReady) { try { await withTimeout(loadFirebaseSdks(), 15000, "fresh-firebase"); } catch (e) {} }
        if (!_fbReady || !currentUser) return;
        // LP_PERF_V1: kullanıcılar, şirket, talepler, ayarlar ve izlenen kayıtlar canlı dinleyicilerle zaten taze.
        // Yalnız canlı dinlenmeyen kayıtları getir; çok uzun arka plandan dönüşte dinleyicileri yeniden kur.
        if (lpLiveSyncActive()) {
          try { await withTimeout(lpRefreshNonLiveRecords(reason === "cold-start"), 20000, "fresh-rec"); } catch (e) { console.warn("Taze kayıt (" + reason + "):", e.message); }
          _lastResumeSyncAt = Date.now();
          if (!currentUser) return;
          try { _refreshUIFromRemoteData(); } catch (e) {}
          try { if (currentPage === "dashboard") renderDashboardPage(); } catch (e) {}
          if (reason === "resume-long") { try { startFirestoreLiveSync(); startPlatformConfigLiveSync(); } catch (e) {} }
          return;
        }
        try { await withTimeout(syncFromFirestore(), 20000, "fresh-sync"); } catch (e) { console.warn("Taze veri (" + reason + "):", e.message); }
        _lpNonLiveRecAt = Date.now();''')

rep('''      if (away > 30000 || !_fbReady || !_firestoreLiveUnsubs.length) void refreshAllDataFresh("resume");''',
    '''      if (!_fbReady || !_firestoreLiveUnsubs.length || !lpLiveSyncActive()) { void refreshAllDataFresh("resume"); return; }
      if (away > LP_RELISTEN_AFTER_MS) void refreshAllDataFresh("resume-long");
      else if (away > 30000) void refreshAllDataFresh("resume");''')

rep('''    window.addEventListener("online", () => { if (currentUser) void refreshAllDataFresh("online"); });''',
    '''    window.addEventListener("online", () => {
      const off = _lpOfflineAt ? Date.now() - _lpOfflineAt : 0;
      _lpOfflineAt = 0;
      if (!currentUser) return;
      if (lpLiveSyncActive() && off > LP_RELISTEN_AFTER_MS) { void refreshAllDataFresh("resume-long"); return; }
      void refreshAllDataFresh("online");
    });''')

# syncAppDataOnResume: canlı dinleyiciler açıksa (zorlanmadıkça) users/şirket/talepler tekrar okunmaz
rep('''      if (!currentUser || window.__inlineWidgetHost || _resumeSyncPromise || (!force && Date.now() - _lastResumeSyncAt < 12000)) return;''',
    '''      if (!currentUser || window.__inlineWidgetHost || _resumeSyncPromise || (!force && Date.now() - _lastResumeSyncAt < 12000)) return;
      if (!force && lpLiveSyncActive()) { _lastResumeSyncAt = Date.now(); return; } // LP_PERF_V1''')

# internet geri gelince: dinleyiciler açık ve kısa kopukluksa SDK kendisi devam eder
rep('''    window.addEventListener("online", () => scheduleFirestoreLiveRecovery({ code: "unavailable", message: "İnternet bağlantısı geri geldi" }));''',
    '''    window.addEventListener("online", () => { if (lpLiveSyncActive()) return; scheduleFirestoreLiveRecovery({ code: "unavailable", message: "İnternet bağlantısı geri geldi" }); }); // LP_PERF_V1''')

# users dinleyicisi: silinen kullanıcıyı yerelden de düşür (eskiden bunu her dönüşteki tam okuma yapıyordu)
rep('''          const fromSnap = snap.docs.map(d => ({ id: d.id, ...d.data() }));
          const shiftBoot = _shiftNotifBoot;''', '''          const fromSnap = snap.docs.map(d => ({ id: d.id, ...d.data() }));
          try { snap.docChanges().forEach(ch => { if (ch.type === "removed") { const rx = DB.users.findIndex(x => x.id === ch.doc.id); if (rx >= 0) DB.users.splice(rx, 1); } }); } catch (e) {} // LP_PERF_V1
          const shiftBoot = _shiftNotifBoot;''')

open(dst, 'w', encoding='utf-8').write(s)
print('ok')
