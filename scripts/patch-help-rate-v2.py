# LP_HELP_RATE_V2: yardım puanı kademeleri yerine tek ayar, "her X süre için Y puan" (settings.helpPtsPerMin / helpPtsPer).
# patch-help-tiers-v1.py uygulanmış dosyaya uygulanır. Kullanım: python patch-help-rate-v2.py public/index.html
import sys, io
p = sys.argv[1]
s = io.open(p, encoding="utf-8", newline="").read()
if "LP_HELP_RATE_V2" in s:
    print("zaten var"); sys.exit(0)

def rep(old, new, name):
    global s
    assert s.count(old) == 1, "%s: %d eşleşme" % (name, s.count(old))
    s = s.replace(old, new)

def cut(start, end, new, name):
    global s
    assert s.count(start) == 1, "%s: %d eşleşme" % (name, s.count(start))
    a = s.index(start)
    b = s.index(end, a)
    assert b - a < 4000, name
    s = s[:a] + new + s[b:]

# 1) Kural okuma ve hesaplama
cut("    /* LP_HELP_TIERS_V1:", "    /** Kaydın kurala göre puanı;", '''    /* LP_HELP_RATE_V2 (LP_HELP_TIERS_V1 yerine): helpPtsMode "time" ise puan yardım bitince süreye orantılı hesaplanır:
       her helpPtsPerMin dakika için helpPtsPer puan, aşağı yuvarlanır, kayıt başına en çok 20. */
    const HELP_PTS_MAX = 20;
    function getHelpRule(uid) {
      const s = getSettings() || {};
      const ov = (uid ? perfUserRuleOverride(uid) : null) || {};
      const pick = (k, def, max) => {
        const n = Math.round(Number(ov[k] ?? s[k]));
        return n >= 1 ? Math.min(max, n) : def;
      };
      return {
        byTime: (ov.helpPtsMode || s.helpPtsMode) === "time",
        pts: getHelpVisitPoints(uid),
        perMin: pick("helpPtsPerMin", 60, 1439),
        perPts: pick("helpPtsPer", 1, HELP_PTS_MAX),
      };
    }
    function helpRatePts(rule, minutes) {
      return Math.min(HELP_PTS_MAX, Math.floor(minutes * rule.perPts / rule.perMin));
    }
''', "hesap")
rep("helpTierPts(rule.tiers, m)", "helpRatePts(rule, m)", "kayıt puanı")
cut("    function helpTiersText(tiers) {", "    function helpRuleText(uid) {", "", "kademe metni")
rep('''"Süreye göre · " + helpTiersText(rule.tiers)''', '''`Yardımda geçen her ${perfFmtMin(rule.perMin)} için +${rule.perPts} puan`''', "özet")
cut("    function helpTierRowHtml(t) {", "    function helpRuleFieldsHtml(uid) {", "", "satır")
cut('''            <div class="pr-hint">En az bu kadar''', '''          </div>
        </div>`;''', '''            <div class="hpt-row"><span>Her</span>${inp("hpt-h", Math.floor(rule.perMin / 60), 0, 23, "Saat")}<em>sa</em>${inp("hpt-m", rule.perMin % 60, 0, 59, "Dakika")}<em>dk için</em>${inp("hpt-p", rule.perPts, 1, HELP_PTS_MAX, "Puan")}<em>puan</em></div>
            <div class="hpt-sum" id="hpt-sum">${escHtml(helpRateSummary(rule))}</div>
''', "alanlar")
rep('''      return `<div class="hpt${rule.byTime''', '''      const inp = (id, v, min, max, label) => `<input type="number" inputmode="numeric" id="${id}" min="${min}" max="${max}" value="${v}" aria-label="${label}" oninput="helpRatePreview()"/>`;
      return `<div class="hpt${rule.byTime''', "giriş alanı")
cut("    function helpTiersSummary(tiers) {", "    /** Formdaki seçim;", '''    function helpRateSummary(rule) {
      if (!rule) return "Süre ve puan girin.";
      const ex = [0.5, 1, 2, 3].map(k => Math.round(rule.perMin * k)).filter(m => m >= 1 && m < 1440)
        .map(m => perfFmtMin(m) + ": " + (helpRatePts(rule, m) ? "+" + helpRatePts(rule, m) : "puan yok"));
      return "Örnek: " + ex.join(" · ") + ". Puan, yardım bitince yazılır; bir yardıma en çok " + HELP_PTS_MAX + " puan.";
    }
    /** Süre başına puan alanları; geçersizse null. */
    function readHelpRateInputs() {
      const num = id => Math.max(0, Math.round(Number(document.getElementById(id)?.value)) || 0);
      const perMin = num("hpt-h") * 60 + num("hpt-m"), perPts = num("hpt-p");
      return perMin >= 1 && perMin < 1440 && perPts >= 1 && perPts <= HELP_PTS_MAX ? { perMin, perPts } : null;
    }
''', "okuma")
cut("      const tiers = readHelpTierInputs();\n      if (mode", "    function helpModeChanged() {", '''      const rate = readHelpRateInputs();
      if (mode === "time" && !rate) {
        showToast("Yardım için süre (24 saatten az) ve 1–" + HELP_PTS_MAX + " arası puan girin", "warn");
        return null;
      }
      return { mode, rate };
    }
''', "doğrulama")
cut("    function helpTiersPreview() {", "    function getHelpVisitPoints(uid) {", '''    function helpRatePreview() {
      const el = document.getElementById("hpt-sum");
      if (el) el.textContent = helpRateSummary(readHelpRateInputs());
    }
''', "önizleme")

# 2) Personele özel kural ve kaydetme
rep('''      if (Array.isArray(o.helpPtsTiers) && o.helpPtsTiers.length) out.helpPtsTiers = o.helpPtsTiers;
''', '''      ["helpPtsPerMin", "helpPtsPer"].forEach(k => { if (Number(o[k]) >= 1) out[k] = Number(o[k]); });
''', "override")
rep('''      if (helpRule.tiers.length) s.helpPtsTiers = helpRule.tiers;
''', '''      if (helpRule.rate) { s.helpPtsPerMin = helpRule.rate.perMin; s.helpPtsPer = helpRule.rate.perPts; }
''', "şirket kaydet")
rep('''      if (helpRule.mode === "time" && (!baseHelp.byTime || JSON.stringify(helpRule.tiers) !== JSON.stringify(baseHelp.tiers))) diff.helpPtsTiers = helpRule.tiers;
''', '''      if (helpRule.mode === "time" && helpRule.rate.perMin !== baseHelp.perMin) diff.helpPtsPerMin = helpRule.rate.perMin;
      if (helpRule.mode === "time" && helpRule.rate.perPts !== baseHelp.perPts) diff.helpPtsPer = helpRule.rate.perPts;
''', "personel kaydet")

# 3) Artık kullanılmayan stiller
rep('''  .hpt-row .hpt-arrow { color: var(--text3); }
  .hpt-row .pf-del { margin-left: auto; min-width: 28px; min-height: 40px; }
  @media (max-width: 380px) { .hpt-row { gap: 4px; } .hpt-row .hpt-arrow { display: none; } }
''', '', "css")
rep('.hpt-row { display: flex; align-items: center; gap: 6px;', '.hpt-row { display: flex; flex-wrap: wrap; align-items: center; gap: 5px;', "css satır")
rep('.hpt-row input { width: 46px !important; flex: 0 1 46px; min-width: 34px;', '.hpt-row input { width: 40px !important; flex: 0 0 40px;', "css giriş")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
