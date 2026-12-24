"""Tahsilatlar (debts) düzeltmesi. Kullanım: python apply_patch.py <index.html> <debts-block.js>"""
import sys
p, blockp = sys.argv[1], sys.argv[2]
h = open(p, encoding="utf-8").read()
block = open(blockp, encoding="utf-8").read()
start = h.index("    // BORÇ/EKSİK PARA KAYIT FONKSİYONLARI\n")
end = h.index("    function renderEmployeeEditPage() {", start)
assert h.count("    // BORÇ/EKSİK PARA KAYIT FONKSİYONLARI\n") == 1
h = h[:start] + block + h[end:]

def rep(old, new):
    global h
    assert h.count(old) == 1, ("not unique/missing", old[:80], h.count(old))
    h = h.replace(old, new)

rep('      else if (page === "collections") { closePanel(); renderCollectionsPage(); }\n',
    '      else if (page === "collections") { closePanel(); renderCollectionsPage(); }\n'
    '      else if (page === "debt-record") { closePanel(); renderDebtRecords(); }\n')
rep('    window.saveEditedDebt = saveEditedDebt;\n',
    '    window.saveEditedDebt = saveEditedDebt;\n'
    '    window.saveDebtRecord = saveDebtRecord;\n'
    '    window.renderCollectionsPage = renderCollectionsPage;\n'
    '    window.renderDebtRecords = renderDebtRecords;\n'
    '    window.toggleDebtsPublic = toggleDebtsPublic;\n')
rep('<div style="font-size:14px;font-weight:700;color:var(--text);margin-bottom:12px;">Son Kayıtlar</div>',
    '<div id="debt-records-title" style="font-size:14px;font-weight:700;color:var(--text);margin-bottom:12px;">Kayıtlarım</div>')
rep('              <div id="collections-summary" style="margin-bottom:16px;"></div>',
    '              <div id="collections-public-toggle"></div>\n'
    '              <div id="collections-summary" style="margin-bottom:16px;"></div>')
open(p, "w", encoding="utf-8", newline="").write(h)
print("ok")
