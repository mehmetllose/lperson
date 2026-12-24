# LP_REQ_TIME_V1: show request creation time (local) on request cards
import sys, io
p = sys.argv[1]
s = io.open(p, encoding="utf-8").read()
if "LP_REQ_TIME_V1" in s:
    print("already applied"); sys.exit(0)
helper = r'''    /* LP_REQ_TIME_V1: talep geliş zamanı (yerel saat) */
    function lpReqWhen(r) {
      const raw = r && r.createdAt;
      let d = null;
      try {
        if (raw && typeof raw.toDate === "function") d = raw.toDate();
        else if (raw && typeof raw === "object" && raw.seconds != null) d = new Date(raw.seconds * 1000);
        else if (typeof raw === "number") d = new Date(raw);
        else if (typeof raw === "string" && raw.length > 10) d = new Date(raw);
      } catch (e) { d = null; }
      if (!d || isNaN(d.getTime())) {
        const k = (typeof raw === "string" && raw) ? raw.slice(0, 10) : (r && (r.date || r.dateKey || r.startDate || r.myDateKey)) || "";
        if (!k) return "";
        try { return fmtDateTR(k) || k; } catch (e) { return k; }
      }
      const AY = ["Oca","Şub","Mar","Nis","May","Haz","Tem","Ağu","Eyl","Eki","Kas","Ara"];
      const pad = n => String(n).padStart(2, "0");
      const hm = pad(d.getHours()) + ":" + pad(d.getMinutes());
      const now = new Date();
      const day0 = x => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime();
      const diff = Math.round((day0(now) - day0(d)) / 86400000);
      if (diff === 0) return "Bugün " + hm;
      if (diff === 1) return "Dün " + hm;
      return d.getDate() + " " + AY[d.getMonth()] + (d.getFullYear() !== now.getFullYear() ? " " + d.getFullYear() : "") + " " + hm;
    }

'''
anchor = "    function renderRequestCard(r, showActions, mine) {"
assert s.count(anchor) == 1
s = s.replace(anchor, helper + anchor)
old1 = 'const dateStr = r.createdAt ? r.createdAt.slice(0, 10) : "";'
assert s.count(old1) == 1
s = s.replace(old1, 'const dateStr = escHtml(lpReqWhen(r));')
old2 = 'const dTxt = (() => { try { return r.createdAt ? fmtDateTR(String(r.createdAt).slice(0, 10)) || dateStr : dateStr; } catch (e) { return dateStr; } })();'
assert s.count(old2) == 1
s = s.replace(old2, 'const dTxt = lpReqWhen(r);')
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
