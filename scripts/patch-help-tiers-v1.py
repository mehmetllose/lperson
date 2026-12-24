# LP_HELP_TIERS_V1: "Yardıma gelme" puanı sabit ya da süreye göre (settings.helpPtsMode / helpPtsTiers).
# Kullanım: python patch-help-tiers-v1.py public/index.html
import sys, io
p = sys.argv[1]
s = io.open(p, encoding="utf-8", newline="").read()
if "LP_HELP_TIERS_V1" in s:
    print("zaten var"); sys.exit(0)
crlf = "\r\n" in s
if crlf:
    s = s.replace("\r\n", "\n")

def rep(old, new, name):
    global s
    assert s.count(old) == 1, "%s: %d eşleşme" % (name, s.count(old))
    s = s.replace(old, new)

# 1) Kural okuma ve hesaplama
rep('''    function getHelpVisitPoints(uid) {
''', '''    /* LP_HELP_TIERS_V1: helpPtsMode "time" ise puan yardım bitince süreye göre hesaplanır.
       helpPtsTiers = [{ min: dakika, pts: puan }] küçükten büyüğe; süreye uyan en yüksek satır geçerli, ilk satırdan kısası 0 puan. */
    const HELP_TIERS_DEFAULT = [{ min: 30, pts: 1 }, { min: 60, pts: 2 }, { min: 120, pts: 3 }];
    const HELP_TIERS_MAX = 8;
    function normHelpTiers(list) {
      const seen = new Set();
      return (Array.isArray(list) ? list : [])
        .map(t => ({ min: Math.round(Number(t && t.min)), pts: Math.round(Number(t && t.pts)) }))
        .filter(t => Number.isFinite(t.min) && t.min >= 0 && t.min < 1440 && Number.isFinite(t.pts) && t.pts >= 1)
        .map(t => ({ min: t.min, pts: Math.min(20, t.pts) }))
        .sort((a, b) => a.min - b.min)
        .filter(t => !seen.has(t.min) && seen.add(t.min))
        .slice(0, HELP_TIERS_MAX);
    }
    function getHelpRule(uid) {
      const s = getSettings() || {};
      const ov = (uid ? perfUserRuleOverride(uid) : null) || {};
      const own = normHelpTiers(ov.helpPtsTiers);
      const tiers = own.length ? own : normHelpTiers(s.helpPtsTiers);
      const byTime = (ov.helpPtsMode || s.helpPtsMode) === "time" && tiers.length > 0;
      return { byTime, pts: getHelpVisitPoints(uid), tiers: tiers.length ? tiers : HELP_TIERS_DEFAULT };
    }
    function helpTierPts(tiers, minutes) {
      return tiers.reduce((p, t) => (minutes >= t.min ? t.pts : p), 0);
    }
    /** Kaydın kurala göre puanı; süreye göre hesaplanıyor ve çıkış yoksa null. */
    function helpVisitRulePts(r) {
      const rule = getHelpRule(r.userId);
      if (!r.ptsByTime || !rule.byTime) return rule.pts;
      const m = helpVisitMinutes(r);
      return m == null ? null : helpTierPts(rule.tiers, m);
    }
    /** Puanı çıkışta hesaplanacak, hâlâ süren yardım */
    function helpPtsWaiting(r) {
      return !!r.ptsByTime && r.pts == null && !r.endTime;
    }
    function helpTiersText(tiers) {
      return tiers.map((t, i) => {
        const next = tiers[i + 1];
        const range = next ? (t.min ? perfFmtMin(t.min) : "0") + " – " + perfFmtMin(next.min) : (t.min ? perfFmtMin(t.min) + " ve üzeri" : "her süre");
        return range + ": +" + t.pts;
      }).join(" · ");
    }
    function helpRuleText(uid) {
      const rule = getHelpRule(uid);
      return rule.byTime ? "Süreye göre · " + helpTiersText(rule.tiers) : `Vardiya dışı her yardım +${rule.pts} puan`;
    }
    function helpTierRowHtml(t) {
      const inp = (cls, v, min, max, label) => `<input type="number" inputmode="numeric" class="${cls}" min="${min}" max="${max}" value="${v}" aria-label="${label}" oninput="helpTiersPreview()"/>`;
      return `<div class="hpt-row">${inp("hpt-h", Math.floor(t.min / 60), 0, 23, "Saat")}<em>sa</em>${inp("hpt-m", t.min % 60, 0, 59, "Dakika")}<em>dk</em><span class="hpt-arrow">→</span>${inp("hpt-p", t.pts, 1, 20, "Puan")}<em>puan</em><button type="button" class="pf-del" title="Sil" aria-label="Satırı sil" onclick="this.parentElement.remove();helpTiersPreview()">×</button></div>`;
    }
    function helpRuleFieldsHtml(uid) {
      const rule = getHelpRule(uid);
      const opt = (v, label, on) => `<label><input type="radio" name="hpt-mode" value="${v}"${on ? " checked" : ""} onchange="helpModeChanged()"/><span>${label}</span></label>`;
      return `<div class="hpt${rule.byTime ? " by-time" : ""}" id="hpt-box">
          <div class="hpt-mode" role="radiogroup" aria-label="Yardım puanı türü">${opt("fixed", "Sabit puan", !rule.byTime)}${opt("time", "Süreye göre", rule.byTime)}</div>
          <div class="hpt-fixed">${perfField("perf-help-pts", "Puan", rule.pts, 1, 20, "puan", 1, "Süresi ne olursa olsun her yardıma aynı puan.")}</div>
          <div class="hpt-time">
            <div class="pr-hint">En az bu kadar süren yardıma verilecek puan. Personel yardımı bitirince yazılır.</div>
            <div id="hpt-rows">${rule.tiers.map(helpTierRowHtml).join("")}</div>
            <button type="button" class="btn btn-secondary btn-sm" onclick="helpTierAddRow()">+ Süre ekle</button>
            <div class="hpt-sum" id="hpt-sum">${escHtml(helpTiersSummary(rule.tiers))}</div>
          </div>
        </div>`;
    }
    function helpTiersSummary(tiers) {
      if (!tiers.length) return "En az bir süre ekleyin.";
      return (tiers[0].min ? perfFmtMin(tiers[0].min) + " altı: puan yok · " : "") + helpTiersText(tiers);
    }
    function readHelpTierInputs() {
      const num = (row, sel) => Math.max(0, Math.round(Number(row.querySelector(sel)?.value)) || 0);
      return normHelpTiers([...document.querySelectorAll("#hpt-rows .hpt-row")].map(row => ({ min: num(row, ".hpt-h") * 60 + num(row, ".hpt-m"), pts: num(row, ".hpt-p") })));
    }
    /** Formdaki seçim; geçersizse uyarır ve null döner. */
    function readHelpRuleInputs() {
      const mode = document.querySelector('input[name="hpt-mode"]:checked')?.value === "time" ? "time" : "fixed";
      const tiers = readHelpTierInputs();
      if (mode === "time" && (!tiers.length || tiers.length !== document.querySelectorAll("#hpt-rows .hpt-row").length)) {
        showToast(tiers.length ? "Yardım süreleri farklı, puanlar en az 1 olmalı" : "Yardım puanı için en az bir süre girin", "warn");
        return null;
      }
      return { mode, tiers };
    }
    function helpModeChanged() {
      document.getElementById("hpt-box")?.classList.toggle("by-time", document.querySelector('input[name="hpt-mode"]:checked')?.value === "time");
    }
    function helpTiersPreview() {
      const el = document.getElementById("hpt-sum");
      if (el) el.textContent = helpTiersSummary(readHelpTierInputs());
    }
    function helpTierAddRow() {
      const box = document.getElementById("hpt-rows");
      if (!box) return;
      if (box.children.length >= HELP_TIERS_MAX) { showToast("En fazla " + HELP_TIERS_MAX + " süre", "warn"); return; }
      const last = readHelpTierInputs().pop();
      box.insertAdjacentHTML("beforeend", helpTierRowHtml(last ? { min: Math.min(1439, last.min + 60), pts: Math.min(20, last.pts + 1) } : HELP_TIERS_DEFAULT[0]));
      helpTiersPreview();
    }
    function getHelpVisitPoints(uid) {
''', "yardımcılar")

# 2) Personele özel kural
rep('''      if (Array.isArray(o.perfGrades) && o.perfGrades.length) out.perfGrades = o.perfGrades;
      return Object''', '''      if (o.helpPtsMode === "time" || o.helpPtsMode === "fixed") out.helpPtsMode = o.helpPtsMode;
      if (Array.isArray(o.helpPtsTiers) && o.helpPtsTiers.length) out.helpPtsTiers = o.helpPtsTiers;
      if (Array.isArray(o.perfGrades) && o.perfGrades.length) out.perfGrades = o.perfGrades;
      return Object''', "override")

# 3) Kaydetme: şirket
rep('''      const s = getSettings();
      s.perfLateLimitMin = read(''', '''      const helpRule = readHelpRuleInputs();
      if (!helpRule) return;
      const s = getSettings();
      s.helpPtsMode = helpRule.mode;
      if (helpRule.tiers.length) s.helpPtsTiers = helpRule.tiers;
      s.perfLateLimitMin = read(''', "şirket kaydet")
# 4) Kaydetme: personel
rep('''      if (!canEditPerformance() || !uid) return;
      const vals = perfReadRuleInputs();
''', '''      if (!canEditPerformance() || !uid) return;
      const helpRule = readHelpRuleInputs();
      if (!helpRule) return;
      const vals = perfReadRuleInputs();
''', "personel kaydet 1")
rep('''diff.helpVisitPoints = helpPts;
''', '''diff.helpVisitPoints = helpPts;
      const baseHelp = getHelpRule();
      if (helpRule.mode !== (baseHelp.byTime ? "time" : "fixed")) diff.helpPtsMode = helpRule.mode;
      if (helpRule.mode === "time" && (!baseHelp.byTime || JSON.stringify(helpRule.tiers) !== JSON.stringify(baseHelp.tiers))) diff.helpPtsTiers = helpRule.tiers;
''', "personel kaydet 2")
rep('''      // merge yazımı silinen kişiyi sunucuda bırakmasın
      try { if (!map[uid] && _fbReady && getCompany()?.id) await _firestore.collection("companies").doc(getCompany().id).update({ ["settings.perfUserRules." + uid]: firebase.firestore.FieldValue.delete() }); } catch (e) {}
''', '''      // merge yazımı silinen kişiyi ya da şirket kuralına dönen alanları sunucuda bırakmasın
      try { if (_fbReady && getCompany()?.id) await _firestore.collection("companies").doc(getCompany().id).update({ ["settings.perfUserRules." + uid]: map[uid] || firebase.firestore.FieldValue.delete() }); } catch (e) {}
''', "personel kaydet 3")

# 5) Kural paneli
rep('''        ["help", "🤝", "Yardıma gelme", `Vardiya dışı her yardım +${helpPts} puan`,
          perfField("perf-help-pts", "Puan", helpPts, 1, 20, "puan", 1, "")],
''', '''        ["help", "🤝", "Yardıma gelme", helpRuleText(perfRulesUid || undefined), helpRuleFieldsHtml(perfRulesUid || undefined)],
''', "panel")
rep('''      const helpPts = getHelpVisitPoints(perfRulesUid || undefined);
      const fm = L.''', '''      const fm = L.''', "panel helpPts")
rep('''  .pr2-note { font-size: 11px;''', '''  .hpt { padding-top: 10px; }
  .hpt-mode { display: flex; gap: 4px; padding: 4px; border-radius: 12px; background: var(--bg2); border: 1px solid var(--border); }
  .hpt-mode label { flex: 1; position: relative; cursor: pointer; }
  .hpt-mode input { position: absolute; opacity: 0; width: 0; height: 0; }
  .hpt-mode span { display: block; text-align: center; padding: 9px 6px; border-radius: 9px; font-size: 12.5px; font-weight: 700; color: var(--text3); }
  .hpt-mode input:checked + span { background: color-mix(in srgb, var(--accent) 22%, transparent); color: var(--text); box-shadow: inset 0 0 0 1px var(--accent); }
  .hpt-mode input:focus-visible + span { outline: 2px solid var(--accent); outline-offset: 2px; }
  .hpt-time, .hpt.by-time .hpt-fixed { display: none; }
  .hpt.by-time .hpt-time { display: block; padding-top: 8px; }
  .hpt-row { display: flex; align-items: center; gap: 6px; margin-bottom: 8px; font-size: 12.5px; color: var(--text2); white-space: nowrap; }
  .hpt-row em { font-style: normal; color: var(--text3); font-size: 12px; }
  #app-screen#app-screen .hpt-row input { width: 46px !important; flex: 0 1 46px; min-width: 34px; height: 40px; padding: 0 4px !important; margin: 0 !important; text-align: center; box-sizing: border-box; border-radius: 10px; background: var(--bg2); border: 1px solid var(--border); color: var(--text); font: inherit; font-size: 14px; -moz-appearance: textfield; appearance: textfield; }
  .hpt-row input::-webkit-inner-spin-button, .hpt-row input::-webkit-outer-spin-button { -webkit-appearance: none; margin: 0; }
  .hpt-row .hpt-arrow { color: var(--text3); }
  .hpt-row .pf-del { margin-left: auto; min-width: 28px; min-height: 40px; }
  @media (max-width: 380px) { .hpt-row { gap: 4px; } .hpt-row .hpt-arrow { display: none; } }
  .hpt-sum { margin-top: 10px; padding: 9px 11px; border-radius: 10px; background: var(--bg2); color: var(--text2); font-size: 12px; line-height: 1.5; }
  .pr2-note { font-size: 11px;''', "css")

# 6) "Puan nasıl hesaplanır?" metni
rep('''Yardıma gelme onaylanınca ${getHelpVisitPoints()} puan (onayda değiştirilebilir) eklenir.</p>''',
    '''Yardıma gelme: ${escHtml(helpRuleText(currentUser?.role === "calisan" ? currentUser.id : undefined))}.</p>''', "bilgi")

# 7) Yardım listesi
rep('''        const st = r.status === "approved" ? `<span style="color:var(--green)">''', '''        const st = r.status === "approved" && helpPtsWaiting(r) ? `<span style="color:var(--text3)">çıkışta</span>` : r.status === "approved" ? `<span style="color:var(--green)">''', "liste")

# 8) Puan yazma
rep('''      const hp = Math.max(1, Math.min(20, Math.round(Number(r.pts != null ? r.pts : getHelpVisitPoints(r.userId))) || PERF_HELP_PTS));
      r.pts = hp;
      const entry = {
        id: "pa" + genId(), sign: 1, crit: "yardim", pts: hp,
        note: helpPerfNote(r),
        by: bySelf''', '''      const raw = r.pts != null ? r.pts : helpVisitRulePts(r);
      if (raw == null) return false; // süre belli değil, puan çıkışta yazılır
      const hp = clampHelpPts(r, raw);
      r.pts = hp;
      if (!hp) return true;
      const entry = {
        id: "pa" + genId(), sign: 1, crit: "yardim", pts: hp,
        note: helpPerfNote(r),
        by: bySelf''', "yaz 1")
rep('''      await perfAdjWrite(r.userId, hk, list => (list.some(e => e && e.reqId === r.id) ? list : [...list, entry]));
    }
''', '''      return await perfAdjWrite(r.userId, hk, list => (list.some(e => e && e.reqId === r.id) ? list : [...list, entry]));
    }
''', "yaz 2")
rep('''    /** Yardım puanını performansa yazar (onay beklemeden). */
''', '''    /** 0 puan yalnız süreye göre hesaplanan kayıtlarda olabilir. */
    function clampHelpPts(r, v) {
      const n = Math.round(Number(v));
      if (r.ptsByTime && n === 0) return 0;
      return Math.max(1, Math.min(20, n || PERF_HELP_PTS));
    }
    /** Yardım puanını performansa yazar (onay beklemeden). */
''', "clamp")

# 9) Patronun sessiz işlemesi: süren yardımı atla
rep('''(r.status === "approved" && r.autoApproved && !r.perfOk)) &&''', '''(r.status === "approved" && r.autoApproved && !r.perfOk && !helpPtsWaiting(r))) &&''', "sessiz 1")
rep('''          if (r.pts == null) r.pts = getHelpVisitPoints(r.userId);
          try { await writeHelpVisitPerf(r, true); r.perfOk = true; await''', '''          try { if (!helpPtsWaiting(r)) { await writeHelpVisitPerf(r, true); r.perfOk = true; } await''', "sessiz 2")

# 10) Yeni kayıt
rep('''      const req = {
        id: "r" + genId(),
        type: "help_visit",''', '''      const byTime = getHelpRule(user.id).byTime;
      const req = {
        id: "r" + genId(),
        type: "help_visit",''', "yeni 1")
rep('''        pts: getHelpVisitPoints(user.id),
        resolvedAt''', '''        ...(byTime ? { ptsByTime: true } : { pts: getHelpVisitPoints(user.id) }),
        resolvedAt''', "yeni 2")
rep('''      if (req.status === "approved") {
        try {
          await writeHelpVisitPerf(req, true);''', '''      if (req.status === "approved" && !byTime) {
        try {
          await writeHelpVisitPerf(req, true);''', "yeni 3")
rep('''puanın işlendi. Bitirince çıkış kodunu okut ya da "Yardımı bitir"e bas.`''', '''${byTime ? "puanın süreye göre çıkışta yazılacak" : "puanın işlendi"}. Bitirince çıkış kodunu okut ya da "Yardımı bitir"e bas.`''', "yeni 4")
rep('''Bitirince çıkış kodunu okut. Puanın otomatik eklendi.`''', '''Bitirince çıkış kodunu okut. ${hr.req.ptsByTime ? "Puanın süreye göre çıkışta eklenecek." : "Puanın otomatik eklendi."}`''', "qr giriş")

# 11) Yardım bitişi
rep('''      const prev = { endTime: r.endTime, minutes: r.minutes };
      r.endTime = getNow();
      r.minutes = helpVisitMinutes(r);
''', '''      const prev = { endTime: r.endTime, minutes: r.minutes };
      const calcPts = helpPtsWaiting(r);
      r.endTime = getNow();
      r.minutes = helpVisitMinutes(r);
      if (calcPts) r.pts = helpVisitRulePts(r);
''', "bitiş 1")
rep('''r.minutes = prev.minutes; delete r.endedAt;
''', '''r.minutes = prev.minutes; delete r.endedAt;
        if (calcPts) delete r.pts;
''', "bitiş 2")
rep('''      if (r.status === "approved") {
        try {
          const hk = String(r.dateKey || "").slice(0, 10);
          await perfAdjWrite(''', '''      if (r.status === "approved" && calcPts) {
        // Yazılamazsa perfOk boş kalır, patron uygulaması sonradan işler
        try {
          if (await writeHelpVisitPerf(r, true)) {
            r.perfOk = true;
            localCacheSave();
            await fsSetDoc("requests", r.id, { perfOk: true }, { merge: true });
          }
        } catch (e) { console.warn("help perf", e); }
      } else if (r.status === "approved") {
        try {
          const hk = String(r.dateKey || "").slice(0, 10);
          await perfAdjWrite(''', "bitiş 3")
rep('''showToast("Yardım bitti · " + (helpVisitHoursText(r) || r.endTime));''', '''showToast("Yardım bitti · " + (helpVisitHoursText(r) || r.endTime) + helpEndPtsText(r));''', "bitiş 4")
rep('''    async function endHelpVisit(rid, silentUi) {
''', '''    function helpEndPtsText(r) {
      if (!r.ptsByTime || r.pts == null) return "";
      return r.pts ? " · +" + r.pts + " puan" : " · puan için süre yetmedi";
    }
    async function endHelpVisit(rid, silentUi) {
''', "bitiş 5")
rep('''`✅ Yardım bitti: ${hv.endTime}${hrs ? " · " + hrs : ""}`''', '''`✅ Yardım bitti: ${hv.endTime}${hrs ? " · " + hrs : ""}${helpEndPtsText(hv)}`''', "qr çıkış")

# 12) Düzenleme penceresi
rep('''      const pts = r.pts != null ? r.pts : getHelpVisitPoints(r.userId);
      openModal("Yardım kaydını düzenle"''', '''      const pts = r.pts != null ? r.pts : (helpVisitRulePts(r) ?? "");
      const minPts = r.ptsByTime ? 0 : 1;
      openModal("Yardım kaydını düzenle"''', "düzenle 1")
rep('''id="hv-start" value="${escHtml(st)}"/>''', '''id="hv-start" value="${escHtml(st)}" onchange="helpPtsRefill('${escHtml(r.id)}','hv-start','hv-end','hv-pts')"/>''', "düzenle 2")
rep('''id="hv-end" value="${escHtml(r.endTime || "")}"/>''', '''id="hv-end" value="${escHtml(r.endTime || "")}" onchange="helpPtsRefill('${escHtml(r.id)}','hv-start','hv-end','hv-pts')"/>''', "düzenle 3")
rep('''<label>Puan (1–20)</label><input type="number" id="hv-pts" min="1"''', '''<label>Puan (${minPts}–20)</label><input type="number" id="hv-pts" min="${minPts}"''', "düzenle 4")
rep('''Çıkış boş bırakılırsa yardım devam ediyor sayılır. Kaydı''', '''Çıkış boş bırakılırsa yardım devam ediyor sayılır.${r.ptsByTime ? " Saat değişince puan süreye göre yenilenir; isterseniz elle değiştirin." : ""} Kaydı''', "düzenle 5")
rep('''        const np = Math.round(Number(document.getElementById("hv-pts")?.value));
''', '''        const rawPts = String(document.getElementById("hv-pts")?.value || "").trim();
        const waiting = !!r.ptsByTime && !ne && !rawPts;
        const np = waiting ? null : rawPts === "" ? NaN : Math.round(Number(rawPts));
''', "düzenle 6")
rep('''if (!Number.isFinite(np) || np < 1 || np > 20) { showToast("Puan 1–20 arası olmalı", "warn"); return false; }
        const before''', '''if (!waiting && (!Number.isFinite(np) || np < minPts || np > 20)) { showToast(`Puan ${minPts}–20 arası olmalı`, "warn"); return false; }
        const before''', "düzenle 7")
rep('''        const ok = await syncHelpVisitPerf(r, false);
        if (ok) {''', '''        const ok = await syncHelpVisitPerf(r, !r.pts);
        if (ok && !waiting) {''', "düzenle 8")
rep('''    function openEditHelpVisitModal(rid) {
''', '''    /** Pencerede saat değişince süreye göre puanı yeniler. */
    function helpPtsRefill(rid, startId, endId, ptsId) {
      const r = getRequests().find(x => x && x.id === rid);
      const el = document.getElementById(ptsId);
      if (!r || !r.ptsByTime || !el) return;
      const start = startId ? document.getElementById(startId)?.value : (r.startTime || r.time);
      el.value = helpVisitRulePts({ userId: r.userId, ptsByTime: true, startTime: start, endTime: document.getElementById(endId)?.value || "" }) ?? "";
    }
    function openEditHelpVisitModal(rid) {
''', "düzenle 9")

# 13) Onay penceresi (elle onay)
rep('''      const pts = r.pts != null ? r.pts : getHelpVisitPoints(r.userId);
      openModal("Yardım kaydını onayla"''', '''      const pts = r.pts != null ? r.pts : (helpVisitRulePts(r) ?? "");
      const minPts = r.ptsByTime ? 0 : 1;
      openModal("Yardım kaydını onayla"''', "onay 1")
rep('''id="help-appr-end" value=""/>''', '''id="help-appr-end" value="" onchange="helpPtsRefill('${escHtml(r.id)}','','help-appr-end','help-appr-pts')"/>''', "onay 2")
rep('''id="help-appr-pts" min="1"''', '''id="help-appr-pts" min="${minPts}"''', "onay 3")
rep('''Varsayılan ${getHelpVisitPoints(r.userId)} puan (Performans › kurallardan değişir). Ücrete''', '''${r.ptsByTime ? "Süreye göre hesaplanır; bitiş yoksa boş bırakın, çıkışta yazılır." : "Varsayılan " + getHelpVisitPoints(r.userId) + " puan (Performans › kurallardan değişir)."} Ücrete''', "onay 4")
rep('''        const p = Math.round(Number(document.getElementById("help-appr-pts")?.value));
        if (!Number.isFinite(p) || p < 1 || p > 20) { showToast("Puan 1–20 arası olmalı", "warn"); return false; }
        const endV = String(document.getElementById("help-appr-end")?.value || "").trim();
        r.pts = p;
''', '''        const rawPts = String(document.getElementById("help-appr-pts")?.value || "").trim();
        const endV = String(document.getElementById("help-appr-end")?.value || "").trim();
        const waiting = !!r.ptsByTime && !r.endTime && !endV && !rawPts;
        const p = rawPts === "" ? NaN : Math.round(Number(rawPts));
        if (!waiting && (!Number.isFinite(p) || p < minPts || p > 20)) { showToast(`Puan ${minPts}–20 arası olmalı`, "warn"); return false; }
        if (!waiting) r.pts = p;
''', "onay 5")
a = s.index('''        const hk = String(r.dateKey || "").slice(0, 10) || todayKey();
        const hp = Math.max(1, Math.min(20, Math.round(Number(r.pts != null''')
end = '''        void perfAdjWrite(r.userId, hk, list => (list.some(e => e && e.reqId === r.id) ? list : [...list, entry]));
'''
b = s.index(end, a) + len(end)
assert b - a < 900, "onay 6"
s = s[:a] + "        void writeHelpVisitPerf(r, false);\n" + s[b:]

# 14) Talep kartı
rep('''r.status === "approved" ? "Verilen puan: +" + (r.pts != null''', '''r.status === "approved" && helpPtsWaiting(r) ? "Puan, yardım bitince süreye göre hesaplanır." : r.status === "approved" ? "Verilen puan: +" + (r.pts != null''', "kart")

if crlf:
    s = s.replace("\n", "\r\n")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
