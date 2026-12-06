# Creates a local signing identity once, then reuses it for every release.
# Never upload .signing/: it contains the private key and its password.
[CmdletBinding()]
param([string]$JavaHome = $env:JAVA_HOME)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$signingDir = Join-Path $projectRoot '.signing'
$propertiesFile = Join-Path $signingDir 'release.properties'
$keystoreFile = Join-Path $signingDir 'dongyang-campus-release.jks'
$oldJavaHome = $env:JAVA_HOME
$oldJavaOptions = $env:JAVA_TOOL_OPTIONS
$oldSigningPassword = $env:CAMPUS_RELEASE_PASSWORD

if (-not $JavaHome) { $JavaHome = 'C:/Program Files/Java/jdk-17' }
$keytool = Join-Path $JavaHome 'bin/keytool.exe'
if (-not (Test-Path -LiteralPath $keytool)) { throw 'Set JAVA_HOME to a JDK 17 installation.' }
$sdk = $env:ANDROID_HOME
if (-not $sdk) { $sdk = $env:ANDROID_SDK_ROOT }
if (-not $sdk) { $sdk = Join-Path $env:LOCALAPPDATA 'Android/Sdk' }
$aapt = Join-Path $sdk 'build-tools/35.0.0/aapt.exe'
$apksigner = Join-Path $sdk 'build-tools/35.0.0/apksigner.bat'
$jarsigner = Join-Path $JavaHome 'bin/jarsigner.exe'
if (-not (Test-Path -LiteralPath $apksigner)) { throw 'Install Android SDK 36 and Build Tools 35.0.0 first.' }

Push-Location $projectRoot
try {
    & git check-ignore --quiet -- .signing/release.properties
    if ($LASTEXITCODE -ne 0) { throw '.signing/ must be ignored by Git before generating a signing key.' }
    $trackedKeys = @(& git ls-files -- .signing)
    if ($trackedKeys.Count -gt 0) { throw 'Signing material must not be tracked by Git.' }
    $hasProperties = Test-Path -LiteralPath $propertiesFile
    $hasKeystore = Test-Path -LiteralPath $keystoreFile
    if ($hasProperties -ne $hasKeystore) {
        throw 'Signing files are incomplete. Restore the matching .signing backup. Do not generate a replacement identity.'
    }
    $env:JAVA_HOME = $JavaHome
    if (-not $hasProperties) {
        New-Item -ItemType Directory -Path $signingDir -Force | Out-Null
        # Restrict the directory before writing any secret. Use the current SID,
        # so the command also works with Windows usernames containing spaces.
        $ownerSid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
        & icacls $signingDir /inheritance:r /grant:r "*${ownerSid}:(OI)(CI)F" | Out-Null
        if ($LASTEXITCODE -ne 0) { throw 'Could not protect the signing directory permissions.' }
        $randomBytes = New-Object byte[] 32
        $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
        try { $rng.GetBytes($randomBytes) } finally { $rng.Dispose() }
        $password = [Convert]::ToBase64String($randomBytes)
        $env:CAMPUS_RELEASE_PASSWORD = $password
        # Password is passed by environment variable, never as a command-line value.
        & $keytool -genkeypair -noprompt -keystore $keystoreFile -storetype JKS `
            -storepass:env CAMPUS_RELEASE_PASSWORD -keypass:env CAMPUS_RELEASE_PASSWORD `
            -alias campus-release -keyalg RSA -keysize 3072 -validity 10000 `
            -dname 'CN=senakim7, OU=Student Project, O=Independent Developer, C=KR'
        if ($LASTEXITCODE -ne 0) { throw 'Key generation failed. Preserve any files in .signing/ and inspect the error.' }
        $content = "storeFile=.signing/dongyang-campus-release.jks`nstorePassword=$password`nkeyAlias=campus-release`nkeyPassword=$password`n"
        [IO.File]::WriteAllText($propertiesFile, $content, [Text.UTF8Encoding]::new($false))
        $content = $null; $password = $null
        $env:CAMPUS_RELEASE_PASSWORD = $null
        Write-Host 'Created a local release signing key. Back up the entire .signing folder securely.'
    }
    $socketTemp = Join-Path $projectRoot 'build/temporary-directory-for-jvm-unix-domain-socket-compatibility'
    New-Item -ItemType Directory -Path $socketTemp -Force | Out-Null
    $env:JAVA_TOOL_OPTIONS = ($oldJavaOptions + ' -Djdk.net.unixdomain.tmpdir="' + $socketTemp + '"').Trim()
    & python scripts/generate-privacy.py --check
    if ($LASTEXITCODE -ne 0) { throw 'Privacy HTML must be regenerated and reviewed.' }
    & .\gradlew.bat :app:exportReleaseDependencies :app:assembleRelease :app:bundleRelease :app:testReleaseUnitTest :app:lintRelease --no-daemon --no-configuration-cache
    if ($LASTEXITCODE -ne 0) { throw 'Release build or validation failed.' }
    & python scripts/generate-oss-notices.py --check
    if ($LASTEXITCODE -ne 0) { throw 'OSS notices must match the release dependencies.' }
    $apk = Join-Path $projectRoot 'app/build/outputs/apk/release/app-release.apk'
    if (-not (Test-Path -LiteralPath $apk)) { throw 'A signed release APK was not generated.' }
    $verification = & $apksigner verify --verbose --print-certs $apk
    if ($LASTEXITCODE -ne 0) { throw 'APK signature verification failed.' }
    if (($verification -join "`n") -match 'CN=Android Debug') { throw 'Refusing to publish a debug-signed APK.' }
    $badging = & $aapt dump badging $apk
    if ($LASTEXITCODE -ne 0) { throw 'Could not inspect the generated APK.' }
    if (($badging -join "`n") -match 'application-debuggable') { throw 'Refusing to publish a debuggable APK.' }
    if (($badging -join "`n") -notmatch "targetSdkVersion:'36'") { throw 'Expected target SDK 36.' }
    $bundle = Join-Path $projectRoot 'app/build/outputs/bundle/release/app-release.aab'
    if (-not (Test-Path -LiteralPath $bundle)) { throw 'An Android App Bundle was not generated.' }
    $bundleVerification = & $jarsigner '-J-Duser.language=en' '-J-Duser.country=US' -verify $bundle
    if ($LASTEXITCODE -ne 0 -or ($bundleVerification -join "`n") -notmatch 'jar verified') { throw 'AAB signature verification failed.' }
    $bundleCertificate = & $keytool '-J-Duser.language=en' '-J-Duser.country=US' -printcert -jarfile $bundle
    if ($LASTEXITCODE -ne 0) { throw 'Could not inspect the AAB certificate.' }
    $bundleFingerprint = [regex]::Match(($bundleCertificate -join "`n"), 'SHA256:\s*([0-9A-Fa-f:]+)').Groups[1].Value.Replace(':','').ToLowerInvariant()
    $apkFingerprint = [regex]::Match(($verification -join "`n"), 'certificate SHA-256 digest: ([0-9A-Fa-f]{64})').Groups[1].Value.ToLowerInvariant()
    if (-not $apkFingerprint -or $bundleFingerprint -ne $apkFingerprint) { throw 'APK and AAB must use the same local signing identity.' }
    & python scripts/check-play-artifacts.py --apk $apk --aab $bundle
    if ($LASTEXITCODE -ne 0) { throw 'The bundled legal assets do not match the reviewed documents.' }
    $packageLine = $badging | Where-Object { $_ -like 'package:*' } | Select-Object -First 1
    $version = [regex]::Match($packageLine, "versionName='([^']+)'").Groups[1].Value
    if (-not $version) { throw 'Could not read the APK version.' }
    $outputDir = Join-Path $projectRoot 'release'
    New-Item -ItemType Directory -Path $outputDir -Force | Out-Null
    $versionedApk = Join-Path $outputDir "DongyangCampus-$version.apk"
    Copy-Item -LiteralPath $apk -Destination $versionedApk -Force
    Copy-Item -LiteralPath $apk -Destination (Join-Path $outputDir 'DongyangCampus.apk') -Force
    $versionedBundle = Join-Path $outputDir "DongyangCampus-$version.aab"
    Copy-Item -LiteralPath $bundle -Destination $versionedBundle -Force
    $hash = (Get-FileHash -LiteralPath $versionedApk -Algorithm SHA256).Hash.ToLowerInvariant()
    $bundleHash = (Get-FileHash -LiteralPath $versionedBundle -Algorithm SHA256).Hash.ToLowerInvariant()
    @("$hash  DongyangCampus-$version.apk", "$bundleHash  DongyangCampus-$version.aab") | Set-Content -LiteralPath (Join-Path $outputDir 'SHA256SUMS.txt') -Encoding ascii
    @($packageLine, '', $verification, '', "SHA-256: $hash") | Set-Content -LiteralPath (Join-Path $outputDir 'RELEASE_INFO.txt') -Encoding utf8
    @($bundleCertificate, '', "AAB SHA-256: $bundleHash") | Set-Content -LiteralPath (Join-Path $outputDir 'BUNDLE_INFO.txt') -Encoding utf8
    Write-Host "Share this APK: $versionedApk"
    Write-Host "SHA-256: $hash"
    Write-Host "Play Console bundle candidate: $versionedBundle"
    Write-Host "AAB SHA-256: $bundleHash"
    $readiness = & python scripts/check-play-readiness.py
    $readiness | Set-Content -LiteralPath (Join-Path $outputDir 'PLAY_RELEASE_CHECKLIST.txt') -Encoding utf8
    $readiness | ForEach-Object { Write-Host $_ }
    Write-Host 'Review the remaining release requirements before submitting to Google Play.'
    Write-Host 'Keep .signing/ private and reuse it for future updates. Do not share the keystore or properties file.'
} finally {
    $env:JAVA_HOME = $oldJavaHome
    $env:JAVA_TOOL_OPTIONS = $oldJavaOptions
    $env:CAMPUS_RELEASE_PASSWORD = $oldSigningPassword
    Pop-Location
}
