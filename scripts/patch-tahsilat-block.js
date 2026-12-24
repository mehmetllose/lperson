    // ═══ TAHSİLATLAR (debts) — yeniden yazıldı ═══
    // - Kayıtlar yalnız bu şirketin personeline göre okunur (eski kayıtlarda companyId yok, workerId ile).
    // - Alındı / Geri Al / Düzenle sonrası liste anında güncellenir (eski 1 saatlik önbellek bunları gizliyordu).
    // - Patron «Herkese açık» açarsa tüm personel bütün kayıtları görür, düzenler, «Alındı» yapar.
    // - Firebase hazır değilken kayıt artık sessizce cihazda kalmaz; kalmış eski kayıtlar sunucuya gönderilir.
    const DEBT_TYPE_LABELS = { eksik_para: "Eksik Para", borç: "Borç", hasar: "Hasar/Kayıp", diger: "Diğer" };
    const DEBT_TYPE_COLORS = { eksik_para: "#f59e0b", borç: "#ef4444", hasar: "#8b5cf6", diger: "#6b7280" };
    const DEBT_REFRESH_MS = 60000; // aynı dakika içinde tekrar açılışta sunucudan yeniden okuma
    let _debtsLast = [];
    let _debtsFlushBusy = false;

    function debtIsDemo() { return !!window.LP_DEMO_MODE || !(_fbReady && _firestore); }
    function debtsArePublic() { const comp = getCompany(); return comp?.settings?.debtsPublic === true; }
    function debtCanSeeAll() {
      if (!currentUser) return false;
      if (currentUser.role === "patron") return true;
      return currentUser.role === "calisan" && debtsArePublic();
    }
    function debtCanEdit(d) {
      if (!currentUser || !d) return false;
      if (currentUser.role === "patron") return true;
      if (currentUser.role !== "calisan") return false;
      return debtsArePublic() || String(d.workerId) === String(currentUser.id);
    }
    function debtStr(v) { return escHtml(v == null ? "" : String(v)); }
    function debtNum(v) { const n = Number(v); return Number.isFinite(n) ? n : 0; }
    function debtMoney(v) { return "₺" + debtNum(v).toLocaleString("tr-TR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
    function debtTime(d) { const t = Date.parse(d?.createdAt || ""); return Number.isFinite(t) ? t : 0; }
    function debtScopeKey() {
      const cid = String(currentUser?.companyId || "x");
      return "lp_debts_v2_" + cid + "_" + (debtCanSeeAll() ? "all" : "own_" + currentUser?.id);
    }
    function debtReadCache() {
      try {
        const p = JSON.parse(localStorage.getItem(debtScopeKey()) || "null");
        return p && Array.isArray(p.data) ? p : null;
      } catch (e) { return null; }
    }
    function debtWriteCache(data, ts) {
      try { localStorage.setItem(debtScopeKey(), JSON.stringify({ ts: ts || Date.now(), data })); } catch (e) {}
    }
    /** Yazma sonrası: ekrandaki liste ve cihazdaki tüm tahsilat önbellekleri aynı anda güncellenir (sunucudan tekrar okumadan). */
    function debtPatchLocal(debtId, updates, removed) {
      const apply = arr => {
        if (!Array.isArray(arr)) return arr;
        if (removed) return arr.filter(x => x.id !== debtId);
        return arr.map(x => (x.id === debtId ? { ...x, ...updates } : x));
      };
      _debtsLast = apply(_debtsLast);
      try {
        const prefix = "lp_debts_v2_" + String(currentUser?.companyId || "x") + "_";
        for (let i = 0; i < localStorage.length; i++) {
          const k = localStorage.key(i);
          if (!k || !k.startsWith(prefix)) continue;
          const p = JSON.parse(localStorage.getItem(k) || "null");
          if (p && Array.isArray(p.data)) localStorage.setItem(k, JSON.stringify({ ts: p.ts, data: apply(p.data) }));
        }
      } catch (e) {}
    }
    function debtAddLocal(rec) {
      _debtsLast = [rec, ..._debtsLast.filter(x => x.id !== rec.id)];
      try {
        const prefix = "lp_debts_v2_" + String(currentUser?.companyId || "x") + "_";
        for (let i = 0; i < localStorage.length; i++) {
          const k = localStorage.key(i);
          if (!k || !k.startsWith(prefix)) continue;
          const p = JSON.parse(localStorage.getItem(k) || "null");
          if (p && Array.isArray(p.data)) localStorage.setItem(k, JSON.stringify({ ts: p.ts, data: [rec, ...p.data.filter(x => x.id !== rec.id)] }));
        }
      } catch (e) {}
    }
    function debtCompanyUserIds() {
      const cid = currentUser?.companyId;
      const ids = [];
      const seen = new Set();
      const add = id => { if (id == null || id === "") return; const k = String(id); if (seen.has(k)) return; seen.add(k); ids.push(id); };
      (DB.users || []).forEach(u => { if (u && u.companyId === cid) add(u.id); });
      add(currentUser?.id);
      return ids;
    }
    async function fetchDebtsFromServer(scopeAll) {
      if (debtIsDemo()) {
        const all = JSON.parse(localStorage.getItem("lp_demo_debts") || "[]");
        return all.filter(d => scopeAll || String(d.workerId) === String(currentUser?.id)).sort((a, b) => debtTime(b) - debtTime(a));
      }
      const ids = scopeAll ? debtCompanyUserIds() : [currentUser.id];
      const out = new Map();
      // "in" sorgusu: composite index gerektirmez; her kayıt bir kez okunur.
      for (let i = 0; i < ids.length; i += 10) {
        const snap = await _firestore.collection("debts").where("workerId", "in", ids.slice(i, i + 10)).get();
        snap.docs.forEach(doc => out.set(doc.id, { ...doc.data(), id: doc.id }));
      }
      return [...out.values()].sort((a, b) => debtTime(b) - debtTime(a));
    }
    /** Önce önbellekten anında çizer, sonra (1 dk'dan eskiyse veya force) sunucudan tazeler. */
    async function loadDebts(render, force) {
      const cached = debtReadCache();
      if (cached) { _debtsLast = cached.data; render(cached.data, true); }
      if (!force && cached && Date.now() - cached.ts < DEBT_REFRESH_MS && !debtIsDemo()) return;
      try {
        await flushLocalDebts();
        const data = await fetchDebtsFromServer(debtCanSeeAll());
        _debtsLast = data;
        if (!debtIsDemo()) debtWriteCache(data);
        render(data, false);
      } catch (e) {
        console.warn("tahsilatlar okunamadı", e);
        if (!cached) render(null, false, e);
        else showToast("Tahsilatlar yenilenemedi: " + (e?.message || e), "warn");
      }
    }
    /** Firebase hazır değilken eski sürümün cihazda bıraktığı kayıtları sunucuya gönderir (yalnız bu kullanıcınınkiler). */
    async function flushLocalDebts() {
      if (debtIsDemo() || _debtsFlushBusy || !currentUser?.id) return;
      let local;
      try { local = JSON.parse(localStorage.getItem("lp_demo_debts") || "[]"); } catch (e) { return; }
      if (!Array.isArray(local) || !local.length) return;
      const mine = local.filter(d => String(d.workerId) === String(currentUser.id));
      if (!mine.length) return;
      _debtsFlushBusy = true;
      try {
        const left = local.filter(d => String(d.workerId) !== String(currentUser.id));
        for (const d of mine) {
          const { id, ...rest } = d;
          const docId = String(id || ("debt_" + Date.now() + "_" + Math.random().toString(36).slice(2, 7)));
          try {
            await _firestore.collection("debts").doc(docId).set({ ...rest, companyId: currentUser.companyId || null, syncedFromDevice: true }, { merge: true });
          } catch (e) { left.push(d); }
        }
        localStorage.setItem("lp_demo_debts", JSON.stringify(left));
      } finally { _debtsFlushBusy = false; }
    }
    function notifyPatronsNewDebt(rec) {
      try {
        if (currentUser?.role !== "calisan") return;
        const body = `${currentUser.name || "Personel"}: ${rec.customerName} — ${debtMoney(rec.amount)}`;
        enqueuePatronsNotif("Yeni tahsilat kaydı", body, "ct-debt-" + rec.id, "collection");
      } catch (e) {}
    }

    // BORÇ/EKSİK PARA KAYIT FONKSİYONLARI
    async function saveDebtRecord() {
      const customerName = document.getElementById("debt-customer-name").value.trim();
      const amount = parseFloat(document.getElementById("debt-amount").value);
      const type = document.getElementById("debt-type").value;
      const description = document.getElementById("debt-description").value.trim();

      if (!customerName) { showToast("Müşteri adı gerekli", "warn"); return; }
      if (!amount || amount <= 0) { showToast("Geçerli bir tutar girin", "warn"); return; }

      const record = {
        workerId: currentUser.id,
        workerName: currentUser.name,
        companyId: currentUser.companyId || null,
        customerName,
        amount,
        type,
        description,
        createdAt: new Date().toISOString(),
        status: "pending",
        resolved: false
      };
      const clearForm = () => {
        document.getElementById("debt-customer-name").value = "";
        document.getElementById("debt-amount").value = "";
        document.getElementById("debt-description").value = "";
      };

      if (window.LP_DEMO_MODE) {
        const debts = JSON.parse(localStorage.getItem("lp_demo_debts") || "[]");
        const rec = { ...record, id: "debt_" + Date.now() };
        debts.push(rec);
        localStorage.setItem("lp_demo_debts", JSON.stringify(debts));
        showToast("Demo: Kayıt eklendi ✓", "ok");
        clearForm();
        renderDebtRecords();
        return;
      }
      if (!(_fbReady && _firestore)) {
        showToast("Sunucuya bağlanılamadı, kayıt kaydedilmedi. İnterneti kontrol edip tekrar deneyin.", "err");
        return;
      }
      try {
        const ref = await _firestore.collection("debts").add(record);
        const rec = { ...record, id: ref.id };
        debtAddLocal(rec);
        showToast("Kayıt eklendi ✓", "ok");
        clearForm();
        notifyPatronsNewDebt(rec);
        displayDebtRecords(_debtsLast);
      } catch (e) {
        showToast("Kayıt eklenemedi: " + e.message, "err");
      }
    }

    function debtCardHtml(d) {
      const isResolved = !!d.resolved;
      const canEdit = debtCanEdit(d);
      const created = debtTime(d) ? new Date(debtTime(d)).toLocaleDateString("tr-TR") : "";
      const resolvedInfo = isResolved && d.resolvedByName ? ` · ${debtStr(d.resolvedByName)}` : "";
      return `
        <div class="card" style="padding:14px;margin-bottom:10px;${isResolved ? "opacity:0.6;" : ""}">
          <div style="display:flex;justify-content:space-between;align-items:start;gap:12px;">
            <div style="flex:1;min-width:0;">
              <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                <span style="font-size:14px;font-weight:700;color:var(--text);">${debtStr(d.customerName)}</span>
                ${isResolved ? `<span style="font-size:10px;background:#22c55e22;color:#22c55e;padding:2px 8px;border-radius:99px;font-weight:700;">✓ Alındı${resolvedInfo}</span>` : ""}
              </div>
              <div style="font-size:11px;color:var(--text3);margin-top:3px;">
                ${created} · <span style="color:var(--accent);">${debtStr(d.workerName)}</span>
              </div>
              ${d.description ? `<div style="font-size:12px;color:var(--text2);margin-top:8px;padding:8px;background:var(--bg3);border-radius:8px;">${debtStr(d.description)}</div>` : ""}
            </div>
            <div style="text-align:right;flex-shrink:0;">
              <div style="font-size:18px;font-weight:800;color:${DEBT_TYPE_COLORS[d.type] || "#6b7280"};">${debtMoney(d.amount)}</div>
              <div style="font-size:10px;color:var(--text3);margin-top:3px;">${debtStr(DEBT_TYPE_LABELS[d.type] || d.type)}</div>
            </div>
          </div>
          ${canEdit ? `<div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap;">
            ${!isResolved
              ? `<button type="button" class="btn btn-sm" style="background:#22c55e22;color:#22c55e;border:1px solid #22c55e44;font-size:11px;" onclick="markDebtResolved('${debtStr(d.id)}')">✓ Alındı</button>`
              : `<button type="button" class="btn btn-sm" style="background:#f59e0b22;color:#f59e0b;border:1px solid #f59e0b44;font-size:11px;" onclick="markDebtUnresolved('${debtStr(d.id)}')">↩ Geri Al</button>`}
            <button type="button" class="btn btn-secondary btn-sm" style="font-size:11px;" onclick="editDebtRecord('${debtStr(d.id)}')">Düzenle</button>
          </div>` : ""}
        </div>`;
    }

    // Personel / patron: Eksik Tahsilat Kaydı sayfasındaki liste
    function renderDebtRecords(force) {
      const listEl = document.getElementById("debt-records-list");
      if (!listEl || !currentUser) return;
      const titleEl = document.getElementById("debt-records-title");
      if (titleEl) titleEl.textContent = debtCanSeeAll() ? "Tüm Tahsilatlar" : "Kayıtlarım";
      if (!debtReadCache()) listEl.innerHTML = '<div style="font-size:12px;color:var(--text3);">Kayıtlar yükleniyor...</div>';
      loadDebts((data, fromCache, err) => {
        if (err) { listEl.innerHTML = '<div style="font-size:12px;color:var(--text3);">Kayıtlar yüklenemedi</div>'; return; }
        displayDebtRecords(data);
      }, !!force);
    }

    function displayDebtRecords(debts) {
      const listEl = document.getElementById("debt-records-list");
      if (!listEl) return;
      const rows = (debts || []).slice(0, 100);
      if (!rows.length) {
        listEl.innerHTML = '<div style="font-size:12px;color:var(--text3);text-align:center;padding:20px;">Henüz kayıt yok</div>';
        return;
      }
      listEl.innerHTML = rows.map(debtCardHtml).join("");
    }

    // PATRON İÇİN TAHSİLATLARI GÖRÜNTÜLE
    function renderCollectionsPage(force) {
      const isPatron = currentUser?.role === "patron";
      const isWorker = currentUser?.role === "calisan";
      if (!isPatron && !isWorker) return;
      const summaryEl = document.getElementById("collections-summary");
      const listEl = document.getElementById("collections-list");
      if (!summaryEl || !listEl) return;
      renderDebtsPublicToggle();
      if (!debtReadCache()) {
        summaryEl.innerHTML = '<div style="font-size:12px;color:var(--text3);">Yükleniyor...</div>';
        listEl.innerHTML = "";
      }
      loadDebts((data, fromCache, err) => {
        if (err) { summaryEl.innerHTML = '<div style="font-size:12px;color:var(--text3);">Yüklenemedi: ' + debtStr(err?.message || err) + '</div>'; return; }
        displayCollections(data);
      }, !!force);
    }

    function renderDebtsPublicToggle() {
      const el = document.getElementById("collections-public-toggle");
      if (!el) return;
      if (currentUser?.role !== "patron") { el.innerHTML = ""; return; }
      const on = debtsArePublic();
      el.innerHTML = `
        <div class="card" style="padding:12px 14px;display:flex;align-items:center;gap:12px;margin-bottom:12px;">
          <div style="flex:1;min-width:0;">
            <div style="font-size:13px;font-weight:700;color:var(--text);">Herkese açık</div>
            <div style="font-size:11px;color:var(--text3);margin-top:2px;line-height:1.4;">${on
              ? "Tüm personel bütün tahsilatları görür, düzenleyebilir ve «Alındı» yapabilir."
              : "Personel yalnız kendi kayıtlarını görür ve düzenler."}</div>
          </div>
          <button type="button" class="btn btn-sm ${on ? "btn-primary" : "btn-secondary"}" onclick="toggleDebtsPublic()">${on ? "Açık" : "Kapalı"}</button>
          <button type="button" class="btn btn-secondary btn-sm" title="Yenile" onclick="renderCollectionsPage(true)">↻</button>
        </div>`;
    }

    async function toggleDebtsPublic() {
      const comp = getCompany();
      if (!comp || currentUser?.role !== "patron") return;
      if (!comp.settings) comp.settings = {};
      const prev = comp.settings.debtsPublic;
      const next = !debtsArePublic();
      comp.settings.debtsPublic = next;
      renderDebtsPublicToggle();
      if (!debtIsDemo()) {
        try {
          await _firestore.collection("companies").doc(comp.id).update({ "settings.debtsPublic": next });
        } catch (e) {
          comp.settings.debtsPublic = prev;
          renderDebtsPublicToggle();
          showToast("Kaydedilemedi: " + e.message, "warn");
          return;
        }
      }
      try { localCacheSave(); } catch (e) {}
      showToast(next ? "Tahsilatlar herkese açık ✓" : "Tahsilatlar yalnız patrona açık ✓");
    }

    function displayCollections(debts) {
      const summaryEl = document.getElementById("collections-summary");
      const listEl = document.getElementById("collections-list");
      if (!summaryEl || !listEl) return;
      debts = debts || [];
      const pending = debts.filter(d => !d.resolved);
      const pendingTotal = pending.reduce((sum, d) => sum + debtNum(d.amount), 0);
      const now = new Date();
      const thisMonth = debts.filter(d => {
        const dt = new Date(debtTime(d));
        return dt.getMonth() === now.getMonth() && dt.getFullYear() === now.getFullYear();
      });
      const monthTotal = thisMonth.reduce((sum, d) => sum + debtNum(d.amount), 0);

      summaryEl.innerHTML = `
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">
          <div class="card" style="padding:14px;text-align:center;">
            <div style="font-size:11px;color:var(--text3);margin-bottom:4px;">Bekleyen</div>
            <div style="font-size:20px;font-weight:800;color:#ef4444;">${debtMoney(pendingTotal)}</div>
            <div style="font-size:11px;color:var(--text3);margin-top:2px;">${pending.length} kayıt</div>
          </div>
          <div class="card" style="padding:14px;text-align:center;">
            <div style="font-size:11px;color:var(--text3);margin-bottom:4px;">Bu Ay</div>
            <div style="font-size:20px;font-weight:800;color:#f59e0b;">${debtMoney(monthTotal)}</div>
            <div style="font-size:11px;color:var(--text3);margin-top:2px;">${thisMonth.length} kayıt</div>
          </div>
        </div>
      `;

      if (!debts.length) {
        listEl.innerHTML = '<div style="font-size:12px;color:var(--text3);text-align:center;padding:40px;">Henüz eksik tahsilat kaydı yok</div>';
        return;
      }
      // Bekleyenler üstte, alınanlar altta
      const sorted = [...pending, ...debts.filter(d => d.resolved)];
      listEl.innerHTML = sorted.map(debtCardHtml).join("");
    }

    function rerenderDebtViews() {
      // Gizli sayfayı da güncellemek zararsız; görünür olan zaten güncel kalır.
      displayCollections(_debtsLast);
      displayDebtRecords(_debtsLast);
    }

    async function updateDebt(debtId, updates, okMsg) {
      const d = _debtsLast.find(x => x.id === debtId);
      if (d && !debtCanEdit(d)) { showToast("Bu kaydı düzenleme yetkiniz yok", "warn"); return false; }
      if (window.LP_DEMO_MODE) {
        const debts = JSON.parse(localStorage.getItem("lp_demo_debts") || "[]");
        const x = debts.find(y => y.id === debtId);
        if (x) Object.assign(x, updates);
        localStorage.setItem("lp_demo_debts", JSON.stringify(debts));
      } else if (!(_fbReady && _firestore)) {
        showToast("Sunucuya bağlanılamadı, değişiklik kaydedilmedi.", "err");
        return false;
      } else {
        try {
          await _firestore.collection("debts").doc(debtId).update(updates);
        } catch (e) {
          showToast("Kaydedilemedi: " + e.message, "warn");
          return false;
        }
      }
      debtPatchLocal(debtId, updates);
      showToast(okMsg);
      rerenderDebtViews();
      return true;
    }

    function markDebtResolved(debtId) {
      return updateDebt(debtId, {
        resolved: true,
        status: "resolved",
        resolvedAt: new Date().toISOString(),
        resolvedBy: currentUser?.id || null,
        resolvedByName: currentUser?.name || null
      }, "Tahsilat alındı olarak işaretlendi ✓");
    }

    function markDebtUnresolved(debtId) {
      return updateDebt(debtId, {
        resolved: false,
        status: "pending",
        resolvedAt: null,
        resolvedBy: null,
        resolvedByName: null
      }, "Tahsilat geri alındı");
    }

    function editDebtRecord(debtId) {
      const local = _debtsLast.find(x => x.id === debtId);
      if (local) return openEditDebtModal(local);
      if (debtIsDemo()) {
        const debts = JSON.parse(localStorage.getItem("lp_demo_debts") || "[]");
        const debt = debts.find(x => x.id === debtId);
        if (!debt) return showToast("Kayıt bulunamadı", "warn");
        return openEditDebtModal(debt);
      }
      _firestore.collection("debts").doc(debtId).get().then(doc => {
        if (!doc.exists) return showToast("Kayıt bulunamadı", "warn");
        openEditDebtModal({ ...doc.data(), id: doc.id });
      }).catch(e => showToast("Yüklenemedi: " + e.message, "warn"));
    }

    function openEditDebtModal(debt) {
      if (!debtCanEdit(debt)) { showToast("Bu kaydı düzenleme yetkiniz yok", "warn"); return; }
      const idAttr = debtStr(debt.id);
      document.getElementById("modal-container").innerHTML = `
        <div class="modal-overlay" onclick="if(event.target===this)closeModal()">
          <div class="modal">
            <div class="modal-header">
              <span class="modal-title">Tahsilat Düzenle</span>
              <button class="modal-close" onclick="closeModal()">×</button>
            </div>
            <div class="modal-body">
              <label style="font-size:11px;font-weight:700;color:var(--text2);">Müşteri Adı</label>
              <input id="edit-debt-customer" class="input" value="${debtStr(debt.customerName)}" style="margin-bottom:10px;">
              <label style="font-size:11px;font-weight:700;color:var(--text2);">Tutar (₺)</label>
              <input id="edit-debt-amount" class="input" type="number" step="0.01" value="${debtNum(debt.amount)}" style="margin-bottom:10px;">
              <label style="font-size:11px;font-weight:700;color:var(--text2);">Tür</label>
              <select id="edit-debt-type" class="input" style="margin-bottom:10px;">
                ${Object.entries(DEBT_TYPE_LABELS).map(([k, v]) => `<option value="${k}" ${debt.type === k ? "selected" : ""}>${v}</option>`).join("")}
              </select>
              <label style="font-size:11px;font-weight:700;color:var(--text2);">Açıklama</label>
              <textarea id="edit-debt-desc" class="input" rows="2" style="margin-bottom:10px;">${debtStr(debt.description)}</textarea>
            </div>
            <div class="modal-footer">
              <button class="btn btn-secondary" onclick="closeModal()">İptal</button>
              <button class="btn btn-primary" onclick="saveEditedDebt('${idAttr}')">Kaydet</button>
            </div>
          </div>
        </div>`;
      window._modalSaveFn = () => saveEditedDebt(debt.id);
    }

    async function saveEditedDebt(debtId) {
      const customerName = document.getElementById("edit-debt-customer").value.trim();
      const amount = parseFloat(document.getElementById("edit-debt-amount").value) || 0;
      const type = document.getElementById("edit-debt-type").value;
      const description = document.getElementById("edit-debt-desc").value.trim();
      if (!customerName) return showToast("Müşteri adı gerekli", "warn");
      if (amount <= 0) return showToast("Tutar 0'dan büyük olmalı", "warn");
      const updates = {
        customerName, amount, type, description,
        updatedAt: new Date().toISOString(),
        updatedBy: currentUser?.id || null,
        updatedByName: currentUser?.name || null
      };
      const ok = await updateDebt(debtId, updates, "Güncellendi ✓");
      if (ok) closeModal();
    }

