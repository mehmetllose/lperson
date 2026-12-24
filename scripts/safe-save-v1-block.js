    // ═══ LP_SAFE_SAVE_V1: şirket belgesine yalnız gerçekten değişen kısmı yaz ═══
    // Eskiden her ayar kaydı şirket belgesinin yerel kopyasını olduğu gibi yazıyordu. Kopyası eski kalmış
    // bir cihaz alakasız bir şey kaydedince vardiya planı (settings.shiftTemplates) eski haline dönüyordu.
    // Artık sunucudan son görülen hal ile yerel hal karşılaştırılır; fark, sunucudaki güncel belgeye işlenir.
    const _lpCoShadow = Object.create(null);  // cid → sunucudan son görülen hal + kayıt sırasındaki değişiklikler
    const _lpCoPending = Object.create(null); // cid → henüz sunucuya ulaşmamış değişiklikler
    const _lpCoBusy = Object.create(null);
    const _lpCoRetry = Object.create(null);
    const LP_CO_TRANSIENT = /^(unavailable|deadline-exceeded|aborted|cancelled|failed-precondition|resource-exhausted|internal|unknown|lp-timeout)$/;

    function lpCoPlain(v) {
      if (!v || typeof v !== "object") return false;
      const p = Object.getPrototypeOf(v);
      return p === Object.prototype || p === null;
    }
    function lpCoClone(v) {
      if (Array.isArray(v)) return v.map(x => { const c = lpCoClone(x); return c === undefined ? null : c; });
      if (!lpCoPlain(v)) return v; // Timestamp, FieldValue vb. olduğu gibi kalır
      const o = {};
      Object.keys(v).forEach(k => { const c = lpCoClone(v[k]); if (c !== undefined && typeof c !== "function") o[k] = c; });
      return o;
    }
    function lpCoStr(v) {
      if (Array.isArray(v)) return "[" + v.map(lpCoStr).join(",") + "]";
      if (lpCoPlain(v)) return "{" + Object.keys(v).filter(k => v[k] !== undefined).sort().map(k => JSON.stringify(k) + ":" + lpCoStr(v[k])).join(",") + "}";
      return v === undefined ? "null" : JSON.stringify(v);
    }
    function lpCoIsDelete(v) {
      try { return !!(v && typeof v === "object" && typeof v.isEqual === "function" && v.isEqual(firebase.firestore.FieldValue.delete())); } catch (e) { return false; }
    }
    /** Liste öğesinin kimliği. Aynı kişi + aynı günün vardiyası, id'si yenilense de aynı hücredir. */
    function lpCoItemKey(x) {
      if (x.type === "daily" && x.date && x.userId) return "d|" + x.date + "|" + x.userId;
      if (x.id) return "i|" + x.id;
      if (x.date && x.userId) return "u|" + x.date + "|" + x.userId;
      return "j|" + lpCoStr(x);
    }
    function lpCoGroup(arr) {
      const m = new Map();
      arr.forEach(x => { const k = lpCoItemKey(x); if (m.has(k)) m.get(k).push(x); else m.set(k, [x]); });
      return m;
    }
    /** base → next farkını işlem listesine çevirir. Harita anahtarı silinmez (merge yazımıyla aynı davranış). */
    function lpCoDiff(base, next, path, out, force) {
      Object.keys(next).forEach(k => {
        const b = base ? base[k] : undefined, n = next[k], p = path.concat(k);
        if (n === undefined || typeof n === "function") return;
        if (lpCoPlain(n)) {
          if (!lpCoPlain(b)) out.push({ t: "map", p });
          lpCoDiff(lpCoPlain(b) ? b : null, n, p, out, false);
          return;
        }
        if (Array.isArray(n)) {
          if (Array.isArray(b) && lpCoStr(b) === lpCoStr(n)) return;
          if (n.every(lpCoPlain) && (b === undefined || (Array.isArray(b) && b.every(lpCoPlain)))) {
            const gb = lpCoGroup(b || []), gn = lpCoGroup(n), ch = new Map();
            gn.forEach((items, key) => { if (!gb.has(key) || lpCoStr(gb.get(key)) !== lpCoStr(items)) ch.set(key, lpCoClone(items)); });
            gb.forEach((_, key) => { if (!gn.has(key)) ch.set(key, []); });
            out.push({ t: "list", p, ch, order: Array.from(gn.keys()), all: lpCoClone(n) });
          } else out.push({ t: "set", p, v: lpCoClone(n) });
          return;
        }
        if (!force && b !== undefined && (typeof n !== "object" || n === null) && b === n) return;
        out.push({ t: "set", p, v: n });
      });
      return out;
    }
    function lpCoMergeList(cur, op) {
      if (!Array.isArray(cur)) return lpCoClone(op.all);
      if (!cur.every(lpCoPlain)) return lpCoClone(op.all);
      const g = lpCoGroup(cur);
      const serverOrder = Array.from(g.keys());
      op.ch.forEach((items, k) => { if (items.length) g.set(k, lpCoClone(items)); else g.delete(k); });
      const order = op.order.filter(k => g.has(k));
      const placed = new Set(order);
      // Sunucuda olup bu cihazın henüz bilmediği öğeler: sunucudaki komşusunun yanına
      serverOrder.forEach((k, i) => {
        if (placed.has(k) || !g.has(k)) return;
        let at = 0;
        for (let j = i - 1; j >= 0; j--) { const q = order.indexOf(serverOrder[j]); if (q >= 0) { at = q + 1; break; } }
        order.splice(at, 0, k);
        placed.add(k);
      });
      return order.reduce((a, k) => a.concat(g.get(k)), []);
    }
    /** İşlemleri obj üzerine uygular. deletes verilirse silinen alan yolları oraya yazılır. */
    function lpCoApply(obj, ops, deletes) {
      ops.forEach(op => {
        let o = obj;
        for (let i = 0; i < op.p.length - 1; i++) { const k = op.p[i]; if (!lpCoPlain(o[k])) o[k] = {}; o = o[k]; }
        const last = op.p[op.p.length - 1];
        if (op.t === "map") { if (!lpCoPlain(o[last])) o[last] = {}; }
        else if (op.t === "list") o[last] = lpCoMergeList(o[last], op);
        else if (lpCoIsDelete(op.v)) { delete o[last]; if (deletes) deletes.set(op.p.join("\u0000"), op.p); }
        else { o[last] = lpCoClone(op.v); if (deletes) deletes.delete(op.p.join("\u0000")); }
      });
      return obj;
    }
    /** Sunucudan şirket geldi: bekleyen yerel değişiklikleri üstüne işle ve karşılaştırma tabanını yenile. */
    function lpCoRemote(cid, comp) {
      if (!cid || !comp) return comp;
      (_lpCoPending[cid] || []).forEach(ops => lpCoApply(comp, ops));
      _lpCoShadow[cid] = lpCoClone(comp);
      return comp;
    }
    function lpCoRemoteAll() {
      try { (DB.companies || []).forEach(c => { if (c && c.id) lpCoRemote(c.id, c); }); } catch (e) { console.warn("lpCoRemoteAll", e); }
    }
    async function lpCoWrite(cid, batches) {
      const ref = _firestore.collection("companies").doc(cid);
      const run = { dead: false };
      let timer = null;
      const timeout = new Promise((_, rej) => { timer = setTimeout(() => { run.dead = true; const e = new Error("Kayıt zaman aşımı"); e.code = "lp-timeout"; rej(e); }, 20000); });
      const tx = _firestore.runTransaction(async t => {
        const snap = await t.get(ref);
        if (run.dead) throw new Error("lp-superseded");
        const server = snap.exists ? snap.data() : {};
        const next = lpCoClone(server), deletes = new Map();
        batches.forEach(ops => lpCoApply(next, ops, deletes));
        const args = [];
        const walk = (a, b, path) => Object.keys(b).forEach(k => {
          const p = path.concat(k);
          if (lpCoPlain(b[k]) && lpCoPlain(a[k])) return walk(a[k], b[k], p);
          if (a[k] !== undefined && a[k] === b[k]) return;
          if ((Array.isArray(b[k]) || !b[k] || typeof b[k] !== "object") && a[k] !== undefined && lpCoStr(a[k]) === lpCoStr(b[k])) return;
          args.push(new firebase.firestore.FieldPath(...p), b[k]);
        });
        walk(server, next, []);
        deletes.forEach(p => args.push(new firebase.firestore.FieldPath(...p), firebase.firestore.FieldValue.delete()));
        if (!args.length) return;
        if (snap.exists) t.update(ref, ...args); else t.set(ref, next, { merge: true });
      });
      tx.catch(() => {});
      try { await Promise.race([tx, timeout]); } finally { clearTimeout(timer); }
    }
    function lpCoScheduleRetry(cid) {
      if (_lpCoRetry[cid]) return;
      _lpCoRetry[cid] = setTimeout(() => { _lpCoRetry[cid] = null; lpCoFlush(cid).catch(() => {}); }, 15000);
    }
    /** Bekleyenleri sırayla yazar. Bağlantı yoksa değişiklik ekranda kalır ve bağlantı gelince yalnız o fark yazılır. */
    function lpCoFlush(cid) {
      if (_lpCoBusy[cid]) return _lpCoBusy[cid];
      _lpCoBusy[cid] = (async () => {
        while ((_lpCoPending[cid] || []).length) {
          const batches = _lpCoPending[cid].slice();
          try {
            if (navigator.onLine === false) { const e = new Error("Çevrimdışı"); e.code = "unavailable"; throw e; }
            await lpCoWrite(cid, batches);
            _lpCoPending[cid] = _lpCoPending[cid].slice(batches.length);
          } catch (e) {
            if (LP_CO_TRANSIENT.test(String(e && e.code || ""))) {
              console.warn("Şirket kaydı bekliyor:", e.code);
              if (currentUser?.role === "patron" && !window.__lpCoWaitToast) {
                window.__lpCoWaitToast = true;
                try { showToast("Bağlantı yok: değişiklik internet gelince kaydedilecek, uygulamayı kapatmayın", "warn"); } catch (e2) {}
              }
              lpCoScheduleRetry(cid);
              return;
            }
            _lpCoPending[cid] = _lpCoPending[cid].slice(batches.length);
            console.warn("Şirket kaydı yazılamadı:", e);
            if (currentUser?.role === "patron") { try { showToast("Değişiklik kaydedilemedi, tekrar deneyin", "err"); } catch (e2) {} }
            throw e;
          }
        }
        window.__lpCoWaitToast = false;
      })().finally(() => { _lpCoBusy[cid] = null; });
      return _lpCoBusy[cid];
    }
    function lpCoSave(cid, data) {
      const shadow = _lpCoShadow[cid];
      const ops = lpCoDiff(shadow, data, [], [], data.id !== cid);
      if (ops.length) {
        lpCoApply(shadow, ops);
        (_lpCoPending[cid] = _lpCoPending[cid] || []).push(ops);
      }
      return lpCoFlush(cid);
    }
    window.addEventListener("online", () => { Object.keys(_lpCoPending).forEach(cid => { if (_lpCoPending[cid].length) lpCoFlush(cid).catch(() => {}); }); });

