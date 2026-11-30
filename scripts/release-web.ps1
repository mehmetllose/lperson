# lperson web (OTA) yayını: APK gerekmeden telefonlara yeni arayüz.
# Kullanım: powershell -ExecutionPolicy Bypass -File scripts\release-web.ps1 -NotesFile scripts\release-notes-XXXX.md
# Yalnızca public/ (index.html vb.) değişikliklerinde kullanın. Java/Android, eklenti veya izin değişikliği varsa release.ps1 (APK) gerekir.
# Akış: web sürümünü artır (1.1.32 -> 1.1.32.1) -> ota manifest -> version.json (webVersion) -> GitHub ön sürüm (notlar) -> hosting deploy.
param([string]$NotesFile = "", [switch]$NoDeploy)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$Repo = "mehmetllose/lperson"
$idx = Join-Path $root "public\index.html"
$h = [IO.File]::ReadAllText($idx)
$cur = [regex]::Match($h, 'const APP_VERSION_FALLBACK = "([^"]+)"').Groups[1].Value
$gradleName = [regex]::Match([IO.File]::ReadAllText((Join-Path $root "android\app\build.gradle")), 'versionName\s+"([^"]+)"').Groups[1].Value
$p = @($cur.Split('.'))
if ($cur.StartsWith($gradleName + ".") -and $p.Count -ge 4) { $new = "$gradleName." + ([int]$p[3] + 1) } else { $new = "$gradleName.1" }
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
Write-Host "Web yayinlandi: v$new"
