# LP_LEAVE_LIMIT_V1: izin talebi saat sınırı.
# Kullanım: python patch-leave-limit-v1.py public/index.html scripts/leave-limit-v1-block.html
import sys, io
p, bp = sys.argv[1], sys.argv[2]
s = io.open(p, encoding="utf-8").read()
if "LP_LEAVE_LIMIT_V1" in s:
    print("zaten var"); sys.exit(0)
# 1) Ayarlar kartı: İzin Türleri kartından hemen sonra
a = '<button class="btn btn-secondary btn-sm" onclick="openAddLeaveTypeModal()">+ Yeni İzin Türü</button>\n            </div>'
assert s.count(a) == 1, "leave types card"
card = '''
            <div class="card" id="lp-leave-rule-card" style="display:none;">
              <div class="card-title">⏰ İzin Talebi Saat Sınırı</div>
              <div id="lp-leave-rule-body"></div>
            </div>'''
s = s.replace(a, a + card)
# 2) Günlük izin talebi kaydet kontrolü
a2 = '''        if (endDate < startDate) { showToast("Bitiş tarihi başlangıçtan önce olamaz", "warn"); return false; }
        if (!DB.requests) DB.requests = [];
        const req = {
          id: "r" + genId(),
          userId: currentUser.id,
          companyId: currentUser.companyId,
          type: "leave",'''
assert s.count(a2) == 1, "daily leave"
s = s.replace(a2, a2.replace('return false; }\n        if (!DB.requests)', 'return false; }\n        if (window.lpLeaveReqCheck && !window.lpLeaveReqCheck(startDate, false)) return false;\n        if (!DB.requests)', 1))
# 3) Saatlik izin talebi kaydet kontrolü
a3 = '        if (endTime <= startTime) { showToast("Bitiş saati başlangıçtan sonra olmalı", "warn"); return false; }\n        if (!DB.requests) DB.requests = [];'
assert s.count(a3) == 1, "hourly leave"
s = s.replace(a3, a3.replace('\n        if (!DB.requests)', '\n        if (window.lpLeaveReqCheck && !window.lpLeaveReqCheck(startDate, true)) return false;\n        if (!DB.requests)', 1))
# 4) Blok
blk = io.open(bp, encoding="utf-8").read()
i = s.rfind("</body>")
s = s[:i] + blk + "\n" + s[i:]
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
