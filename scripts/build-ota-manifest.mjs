// Web OTA manifest: public/ota/manifest.json
// Kullanım: node scripts/build-ota-manifest.mjs <webVersion>
// Uygulama (WebOta.java) değişmeyen dosyaları APK'dan kopyalar, yalnızca değişenleri indirir.
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const pub = path.join(root, "public");
const version = process.argv[2] || (fs.readFileSync(path.join(pub, "index.html"), "utf8").match(/const APP_VERSION_FALLBACK = "([^"]+)"/) || [])[1];
if (!version) throw new Error("sürüm yok");
const minNativeCode = Number(fs.readFileSync(path.join(root, "scripts", "ota-min-native.txt"), "utf8").trim()) || 0;

const SKIP = [/\.apk$/i, /\.bak-/i, /^version\.json$/, /^404\.html$/, /^ota\//, /(^|\/)\./];
const LOCAL = [/^ct-owner-build(\.owner)?\.js$/]; // APK'ya özel: her zaman APK içinden
const files = [];
(function walk(dir) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const abs = path.join(dir, e.name);
    const rel = path.relative(pub, abs).split(path.sep).join("/");
    if (SKIP.some((r) => r.test(rel))) continue;
    if (e.isDirectory()) { walk(abs); continue; }
    if (LOCAL.some((r) => r.test(rel))) { files.push({ p: rel, local: true }); continue; }
    const buf = fs.readFileSync(abs);
    files.push({ p: rel, md5: crypto.createHash("md5").update(buf).digest("hex"), size: buf.length });
  }
})(pub);
fs.mkdirSync(path.join(pub, "ota"), { recursive: true });
const man = { version, minNativeCode, base: "https://lperson.web.app/", builtAt: new Date().toISOString(), files };
fs.writeFileSync(path.join(pub, "ota", "manifest.json"), JSON.stringify(man, null, 1));
console.log("ota manifest", version, files.length, "dosya, minNativeCode", minNativeCode);
