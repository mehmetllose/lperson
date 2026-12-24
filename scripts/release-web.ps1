# lperson web (OTA) yayını: APK gerekmeden telefonlara yeni arayüz.
# Kullanım: powershell -ExecutionPolicy Bypass -File scripts\release-web.ps1 -NotesFile scripts\release-notes-XXXX.md
# Yalnızca public/ (index.html vb.) değişikliklerinde kullanın. Java/Android, eklenti veya izin değişikliği varsa release.ps1 (APK) gerekir.
# Akış: web sürümünü artır (1.1.34 -> 1.1.35; -Version 1.2.0 ile elle) -> ota manifest -> version.json (webVersion) -> GitHub ön sürüm (notlar) -> hosting deploy.
param([string]$NotesFile = "", [switch]$NoDeploy, [string]$Version = "")
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$Repo = "mehmetllose/lperson"
$idx = Join-Path $root "public\index.html"
$h = [IO.File]::ReadAllText($idx)
$cur = [regex]::Match($h, 'const APP_VERSION_FALLBACK = "([^"]+)"').Groups[1].Value
$gradleName = [regex]::Match([IO.File]::ReadAllText((Join-Path $root "android\app\build.gradle")), 'versionName\s+"([^"]+)"').Groups[1].Value
# Surum: -Version verilirse o; yoksa (web, APK) surumlerinin buyugunun son hanesi +1 (1.1.34 -> 1.1.35).
# Eski yontem (APK surumu + .N, orn. 1.1.32.1) yayindaki web surumunden DUSUK cikabiliyordu; telefonlar guncellemeyi gormuyordu.
function VerKey([string]$v) { $a = @($v.Split('.') | ForEach-Object { [int]($_ -replace '[^0-9]', '0') }); while ($a.Count -lt 4) { $a += 0 }; return $a }
function VerCmp([string]$a, [string]$b) { $x = VerKey $a; $y = VerKey $b; for ($i = 0; $i -lt 4; $i++) { if ($x[$i] -ne $y[$i]) { return [Math]::Sign($x[$i] - $y[$i]) } }; return 0 }
$baseV = $cur; if ((VerCmp $gradleName $cur) -gt 0) { $baseV = $gradleName }
if ($Version) { $new = $Version.TrimStart('v') } else { $k = VerKey $baseV; $new = "$($k[0]).$($k[1]).$($k[2] + 1)" }
if ((VerCmp $new $cur) -le 0 -or (VerCmp $new $gradleName) -le 0) { throw "Yeni surum ($new) mevcut web ($cur) ve APK ($gradleName) surumlerinden buyuk olmali" }
$h = [regex]::Replace($h, 'const APP_VERSION_FALLBACK = "[^"]+"', "const APP_VERSION_FALLBACK = `"$new`"")
[IO.File]::WriteAllText($idx, $h, (New-Object Text.UTF8Encoding($false)))
Write-Host "Web surumu: $cur -> $new"
node scripts\build-ota-manifest.mjs $new
if ($LASTEXITCODE -ne 0) { throw "ota manifest basarisiz" }
$body = ""
if ($NotesFile) { $body = [IO.File]::ReadAllText((Resolve-Path $NotesFile), [Text.Encoding]::UTF8) }
$vj = Join-Path $root "public\version.json"
$o = Get-Content $vj -Raw -Encoding UTF8 | ConvertFrom-Json
$o | Add-Member -NotePropertyName webVersion -NotePropertyValue $new -Force
$o | Add-Member -NotePropertyName webNotes -NotePropertyValue $body -Force
$o | Add-Member -NotePropertyName webManifest -NotePropertyValue "https://lperson.web.app/ota/manifest.json" -Force
$o | Add-Member -NotePropertyName webPublishedAt -NotePropertyValue ((Get-Date).ToUniversalTime().ToString("o")) -Force
[IO.File]::WriteAllText($vj, ($o | ConvertTo-Json), (New-Object Text.UTF8Encoding $false))
if ($body) {
  $tmp = Join-Path $env:TEMP "lperson-web-notes-$new.md"
  [IO.File]::WriteAllText($tmp, $body, (New-Object Text.UTF8Encoding $false))
  gh release create "v$new" --repo $Repo --title "lPerson v$new (web)" --notes-file $tmp --prerelease
  if ($LASTEXITCODE -ne 0) { Write-Warning "gh release create basarisiz (notlar Yeniliklerde gorunmez); elle tekrar deneyin" }
}
if ($NoDeploy) { Write-Host "Deploy atlandi (-NoDeploy)."; exit 0 }
for ($i = 1; $i -le 8; $i++) {
  npx firebase deploy --only hosting --project lperson
  if ($LASTEXITCODE -eq 0) { break }
  Write-Warning "hosting deploy denemesi $i basarisiz"; Start-Sleep -Seconds 10
}
if ($LASTEXITCODE -ne 0) { throw "Hosting deploy basarisiz (v$new yayinlanmadi)" }
Write-Host "Web yayinlandi: v$new"
