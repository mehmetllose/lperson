# LP_WN_FIX_V1: lpadmin sürüm notu görünürlüğü + "Gizli" iken boş pencere
# Kullanım: python patch-wn-fix-v1.py public/index.html
import sys, re
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
if "LP_WN_FIX_V1" in s:
    print("zaten uygulanmis"); sys.exit(0)

def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        raise SystemExit("eslesme sayisi %d (beklenen %d): %r" % (n, count, old[:80]))
    s = s.replace(old, new)

# 0) "## Sadece patron" / "## Sadece personel" başlıkları kitle olarak tanınmıyordu (Herkes'e düşüyordu)
rep('''    function parseWhatsNewAudienceToken(tok) {
      const k = String(tok || "").trim().toLowerCase();''',
'''    function parseWhatsNewAudienceToken(tok) {
      const k = String(tok || "").trim().toLowerCase().replace(/^(sadece|yaln[ıi]zca|yaln[ıi]z|only)\\s+/i, "").replace(/\\s+i[çc]in$/i, "").trim(); // LP_WN_FIX_V1''')

# 1) loadAll: config alınamazsa eski lpadmin ayarını koru; taze config işareti
rep('releaseNotes: platformCfg?.releaseNotes || null,',
    'releaseNotes: platformCfg ? (platformCfg.releaseNotes || null) : (DB?.platformConfig?.releaseNotes || null),')
rep('DB = { users, companies, records, advances, requests, tasklists, platformNotif, platformConfig, accountRequests };',
    'DB = { users, companies, records, advances, requests, tasklists, platformNotif, platformConfig, accountRequests };\n'
    '        if (platformCfg) window.__lpCfgFreshAt = Date.now(); // LP_WN_FIX_V1')
# 2) canlı config dinleyicisi
rep('releaseNotes: data.releaseNotes || null,\n        };',
    'releaseNotes: data.releaseNotes || null,\n        };\n        window.__lpCfgFreshAt = Date.now(); // LP_WN_FIX_V1')

# 3) Görünür notlar: kullanıcı yoksa veya pencere kapalıysa hiç not yok
rep('''    function whatsNewVisibleItems(body, ver) {
      return filterWhatsNewItems(parseWhatsNewItems(body), ver);''',
'''    function whatsNewVisibleItems(body, ver) {
      // LP_WN_FIX_V1: oturum yokken (rol bilinmiyor) veya lpadmin pencereyi kapattıysa not gösterme
      if (!currentUser) return [];
      if (!releaseNotesCfg().enabled && currentUser.role !== "platformAdmin") return [];
      return filterWhatsNewItems(parseWhatsNewItems(body), ver);''')

# 4) Yenilikler penceresi: lpadmin ayarı sunucudan gelmeden açma (eski önbellek "Sadece patron"u bilmiyor olabilir)
rep('''        const seen = localStorage.getItem("ct_whatsnew_seen") || "";
        if (seen && appUpdateCmp(cur, seen) <= 0) return;''',
'''        const seen = localStorage.getItem("ct_whatsnew_seen") || "";
        if (seen && appUpdateCmp(cur, seen) <= 0) return;
        if (!window.__lpCfgFreshAt) { window.__lpWnWait = (window.__lpWnWait || 0) + 1; if (window.__lpWnWait < 30) setTimeout(maybeShowWhatsNew, 2000); return; } // LP_WN_FIX_V1''')

# 5) OTA sonrası "Güncelleme Tamamlandı": oturum + taze ayar bekle; görünür not yoksa pencere yerine kısa bildirim
i = s.find('''    setTimeout(() => {
      try {
        const raw = localStorage.getItem("ct_ota_done");''')
j = s.find('}, 2500);', i)
if i < 0 or j < 0 or j - i > 4000:
    raise SystemExit("ota blok bulunamadi")
j += len('}, 2500);')
new_ota = r'''    // LP_WN_FIX_V1: OTA sonrası pencere
    function lpOtaDoneShow(ver, notes, tries) {
      tries = tries || 0;
      const ready = !!currentUser && !!window.__lpCfgFreshAt;
      if (!ready && tries < 25) { setTimeout(() => lpOtaDoneShow(ver, notes, tries + 1), 1000); return; }
      const notesHtml = (ready && notes) ? whatsNewNotesHtml(notes, ver) : "";
      if (!notesHtml) { try { showToast("Uygulama v" + ver + " sürümüne güncellendi ✓"); } catch (e) {} return; }
      if (document.querySelector("#modal-container .modal-overlay") && tries < 60) { setTimeout(() => lpOtaDoneShow(ver, notes, tries + 1), 3000); return; }
      document.getElementById("modal-container").innerHTML = `
            <div class="modal-overlay" onclick="if(event.target===this)closeModal()">
              <div class="modal">
                <div class="modal-header">
                  <span class="modal-title">✓ Güncelleme Tamamlandı</span>
                  <button class="modal-close" onclick="closeModal()">×</button>
                </div>
                <div class="modal-body">
                  <div style="font-size:13px;color:var(--text);margin-bottom:8px;">Uygulama <b style="color:var(--accent);">v${escHtml(ver)}</b> sürümüne güncellendi.</div>
                  <div style="font-size:12px;font-weight:700;color:var(--text2);margin:12px 0 6px;">Yenilikler</div>
                  <div style="font-size:12px;color:var(--text);line-height:1.55;background:var(--bg2);border:1px solid var(--border);border-radius:12px;padding:10px 12px;max-height:240px;overflow:auto;">${notesHtml}</div>
                </div>
                <div class="modal-footer">
                  <button class="btn btn-primary" onclick="closeModal()">Tamam</button>
                </div>
              </div>
            </div>`;
      window._modalSaveFn = null;
      try { applyButtonTitleCase(document.getElementById("modal-container")); } catch (e) {}
      try { localStorage.setItem("ct_whatsnew_seen", APP_VERSION); } catch (e) {}
    }
    setTimeout(() => {
      try {
        const raw = localStorage.getItem("ct_ota_done");
        if (raw) {
          localStorage.removeItem("ct_ota_done");
          let ver = raw, notes = "";
          try { const parsed = JSON.parse(raw); ver = parsed.v || raw; notes = parsed.notes || ""; } catch (e) { ver = raw; }
          lpOtaDoneShow(String(ver), notes, 0);
        }
      } catch (e) {}
    }, 2500);'''
old_ota = s[i:j]
s = s[:i] + new_ota + s[j:]
open(p, "w", encoding="utf-8", newline="").write(s)
print("ok; eski ota blogu %d karakter" % len(old_ota))
