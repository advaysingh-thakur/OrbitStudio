@echo off
setlocal EnableExtensions DisableDelayedExpansion
title Orbit Studio - Local Compiler
pushd "%~dp0" || goto :badpath
if not exist "runner.py" goto :incomplete
if not exist "game.html" goto :incomplete

rem Keep setup in this file so a source checkout only needs Play.cmd.
set "ORBIT_LAUNCHER=%~f0"
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $body=[IO.File]::ReadAllText($env:ORBIT_LAUNCHER); & ([scriptblock]::Create(($body -split '(?m)^:setup-script\r?$',2)[1]))"
if errorlevel 1 goto :failed

"tools\py\python.exe" -B "runner.py"
if errorlevel 1 goto :runnererror
popd
exit /b 0

:badpath
echo Cannot open the game folder. Extract the entire ZIP to a local folder first.
pause
exit /b 1
:incomplete
echo Missing runner.py or game.html. Extract the entire source ZIP before opening Play.cmd.
goto :failed
:runnererror
echo The runner stopped. Check the message above and close any other Orbit Studio window.
:failed
echo For manual setup, extract the full Windows package into a fresh folder:
echo https://github.com/advaysingh-thakur/OrbitStudio/releases/download/v1.0.0/OrbitStudio.zip
popd
pause
exit /b 1

:setup-script
$ErrorActionPreference = 'Stop'
$root = (Get-Location).ProviderPath
$tools = Join-Path $root 'tools'
$url = 'https://github.com/advaysingh-thakur/OrbitStudio/releases/download/v1.0.0/OrbitStudio.zip'
$expected = 'ac4e217d4c8fa741748f36e47d98aec3f1a26d68648896b565ef0cd40e32d736'
$required = @(
    'py\python.exe','py\python312.dll','py\python312.zip',
    'py\numpy\__init__.py','py\pandas\__init__.py',
    'jdk\bin\java.exe','jdk\bin\javac.exe','jdk\bin\server\jvm.dll','jdk\lib\modules',
    'iv\mingw64\bin\iverilog.exe','iv\mingw64\bin\vvp.exe',
    'iv\mingw64\lib\ivl\ivl.exe','iv\mingw64\lib\ivl\ivlpp.exe','iv\mingw64\lib\ivl\system.vpi'
)
function Test-OrbitTools([string]$folder) {
    foreach ($file in $required) {
        $path = Join-Path $folder $file
        if (![IO.File]::Exists($path) -or (Get-Item -LiteralPath $path).Length -eq 0) {
            Write-Host "Missing or empty: tools\$file"
            return $false
        }
    }
    return $true
}
if (Test-OrbitTools $tools) { exit 0 }

$id = [guid]::NewGuid().ToString('N')
$stage = Join-Path $root ".orbit-setup-$id"
$backup = Join-Path $root "tools.backup-$id"
$local = Join-Path $root 'OrbitStudio.zip'
$tar = Join-Path $env:SystemRoot 'System32\tar.exe'
$curl = Join-Path $env:SystemRoot 'System32\curl.exe'
$created = $false
try {
    if (![Environment]::Is64BitOperatingSystem) { throw 'The portable tools require 64-bit Windows.' }
    if (![IO.File]::Exists($tar)) { throw 'Windows tar.exe is unavailable. Use the full Windows package.' }
    Write-Host 'Setting up portable Python, Java and Icarus Verilog. Keep this window open.'
    [void][IO.Directory]::CreateDirectory($stage)
    $created = $true
    if ([IO.File]::Exists($local)) {
        Write-Host 'Using OrbitStudio.zip from the game folder.'
        $zip = $local
    } else {
        $zip = Join-Path $stage 'OrbitStudio.zip'
        Write-Host "Downloading the Windows package from GitHub (248 MB) ... "
        $ok = $false
        if ([IO.File]::Exists($curl)) {
            & $curl -q --fail --location --proto '=https' --proto-redir '=https' --retry 2 --connect-timeout 20 --progress-bar --output $zip $url
            $ok = ($LASTEXITCODE -eq 0)
        }
        if (!$ok) {
            Write-Host 'Retrying with an alternative HTTPS client ...'
            $node = Get-Command node.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($node -and $node.Version.Major -ge 18) {
                & $node.Source -e "fetch(process.argv[1]).then(r=>{if(!r.ok)throw Error(r.status);return require('stream/promises').pipeline(r.body,require('fs').createWriteStream(process.argv[2]))}).catch(e=>{console.error(e.message);process.exitCode=1})" $url $zip
                if ($LASTEXITCODE -ne 0) { throw 'Download failed. Check your internet connection and try again.' }
            } else {
                [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
                $client = New-Object Net.WebClient
                try { $client.DownloadFile($url,$zip) } finally { $client.Dispose() }
            }
        }
    }
    Write-Host 'Checking SHA-256 ...'
    $sha = [Security.Cryptography.SHA256]::Create()
    $stream = [IO.File]::OpenRead($zip)
    try { $digest = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','') }
    finally { $stream.Dispose(); $sha.Dispose() }
    if ($digest -ne $expected) {
        throw 'Checksum mismatch. No tools installed. If you supplied OrbitStudio.zip, move it out of this folder and retry.'
    }
    Write-Host 'Extracting the tools folder ...'
    & $tar -xf $zip -C $stage 'OrbitStudio/tools'
    if ($LASTEXITCODE -ne 0) { throw 'Extraction failed. Check free space and use a short, writable folder path.' }
    $fresh = Join-Path $stage 'OrbitStudio\tools'
    if (!(Test-OrbitTools $fresh)) { throw 'The extracted tools are incomplete.' }
    if ([IO.Directory]::Exists($tools)) {
        [IO.Directory]::Move($tools,$backup)
        Write-Host "Previous tools retained in $backup"
    }
    try { [IO.Directory]::Move($fresh,$tools) }
    catch {
        if ([IO.Directory]::Exists($backup) -and ![IO.Directory]::Exists($tools)) {
            [IO.Directory]::Move($backup,$tools)
        }
        throw
    }
    Write-Host 'Setup complete. Future launches can run offline.'
} catch {
    Write-Host "Orbit Studio setup failed: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
} finally {
    if ($created -and [IO.Directory]::Exists($stage) -and
        [IO.Path]::GetDirectoryName($stage) -eq $root -and
        [IO.Path]::GetFileName($stage) -eq ".orbit-setup-$id") {
        try { [IO.Directory]::Delete($stage,$true) }
        catch { Write-Warning "Temporary setup files remain in $stage" }
    }
}
exit 0
