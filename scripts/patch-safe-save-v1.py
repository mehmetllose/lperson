# LP_SAFE_SAVE_V1: python patch-safe-save-v1.py <index.html> <safe-save-v1-block.js>
import sys
f, b = sys.argv[1:3]
raw = open(f, encoding="utf-8", newline="").read()
if "LP_SAFE_SAVE_V1" in raw: sys.exit("zaten uygulanmis")
crlf = "\r\n" in raw
s = raw.replace("\r\n", "\n")
block = open(b, encoding="utf-8").read()
def rep(old, new):
    global s
    if s.count(old) != 1: sys.exit("eslesme %d: %s" % (s.count(old), old[:80]))
    s = s.replace(old, new)
rep('    // ── Firestore helpers ──\n', block + '    // ── Firestore helpers ──\n')
rep('''      const merge = !opts || opts.merge !== false;
''', '''      const merge = !opts || opts.merge !== false;
      if (path === "companies" && merge && _lpCoShadow[id]) return lpCoSave(id, data); // LP_SAFE_SAVE_V1
''')
rep('''              try { applyPublishedTariffs(DB.platformConfig?.tariffs, { render: false }); } catch (e) {}
              return true;''', '''              try { applyPublishedTariffs(DB.platformConfig?.tariffs, { render: false }); } catch (e) {}
              lpCoRemoteAll(); // LP_SAFE_SAVE_V1
              return true;''')
rep('''weeklyOff: [0], leaveTypes: JSON.parse(JSON.stringify(DEFAULT_LEAVE_TYPES)) };
      });
    }
''', '''weeklyOff: [0], leaveTypes: JSON.parse(JSON.stringify(DEFAULT_LEAVE_TYPES)) };
      });
      lpCoRemoteAll(); // LP_SAFE_SAVE_V1
    }
''')
rep('''          if (!c.cvSubmissions) c.cvSubmissions = [];
        });
''', '''          if (!c.cvSubmissions) c.cvSubmissions = [];
        });
        lpCoRemoteAll(); // LP_SAFE_SAVE_V1
''')
rep('''      if (!merged.cvSubmissions) merged.cvSubmissions = [];
''', '''      if (!merged.cvSubmissions) merged.cvSubmissions = [];
      lpCoRemote(cid, merged); // LP_SAFE_SAVE_V1
''')
rep('''          const comp = { id: c.id, ...c.data() };
          const ix = DB.companies.findIndex(x => x.id === comp.id);
''', '''          const comp = lpCoRemote(c.id, { id: c.id, ...c.data() }); // LP_SAFE_SAVE_V1
          const ix = DB.companies.findIndex(x => x.id === comp.id);
''')
open(f, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if crlf else s)
print("ok")
