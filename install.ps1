<#
  OpenCode Tools by NETMEDIA — installer Windows native
  Padanan install.sh untuk PowerShell 5.1+ / PowerShell 7 (x64 & arm64).

  Pakai:
    irm https://raw.githubusercontent.com/mrhan55/OpenCode-Tools/main/install.ps1 | iex

  Atau simpan lalu jalankan:
    powershell -ExecutionPolicy Bypass -File .\install.ps1

  Env yang dihormati:
    OPENCODE_TOOLS_REPO_RAW   ganti sumber raw (mirror/repo lokal)
    OPENCODE_TOOLS_DIR        ganti folder target (default %LOCALAPPDATA%\OpenCodeTools)
#>

$ErrorActionPreference = 'Stop'

$RepoRaw = if ($env:OPENCODE_TOOLS_REPO_RAW) { $env:OPENCODE_TOOLS_REPO_RAW.TrimEnd('/') }
           else { 'https://raw.githubusercontent.com/mrhan55/OpenCode-Tools/main' }

# TLS 1.2 wajib di Windows lama (Win10 1709 ke bawah default-nya masih TLS 1.0)
try {
    [Net.ServicePointManager]::SecurityProtocol =
        [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
} catch { }

function Write-Step($msg) { Write-Host $msg }
function Fail($msg) {
    Write-Host ""
    Write-Host "[ERR] $msg" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "=== Installer OpenCode Tools by NETMEDIA (Windows) ==="

# ---------------------------------------------------------------------------
# [1/4] Deteksi sistem
# ---------------------------------------------------------------------------
$Arch = if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64' -or $env:PROCESSOR_ARCHITEW6432 -eq 'ARM64') { 'arm64' }
        elseif ([Environment]::Is64BitOperatingSystem) { 'x86_64' }
        else { 'x86' }
$OSVer = [Environment]::OSVersion.Version

Write-Step "[1/4] Mendeteksi sistem: Windows $($OSVer.Major).$($OSVer.Minor) ($Arch)"

if ($Arch -eq 'x86') {
    Fail "Windows 32-bit tidak didukung. Pasang Windows 64-bit atau gunakan WSL."
}

# ---------------------------------------------------------------------------
# [2/4] Dependensi: Python 3
# ---------------------------------------------------------------------------
Write-Step "[2/4] Mengecek dependensi (python3)..."

function Resolve-Python {
    # 1) `python` / `py` di PATH
    foreach ($cand in @('python', 'python3')) {
        $c = Get-Command $cand -ErrorAction SilentlyContinue
        if (-not $c) { continue }
        # Microsoft Store memasang "App Execution Alias" palsu yang membuka Store.
        if ($c.Source -like '*WindowsApps*') { continue }
        try {
            $v = & $c.Source -c "import sys; print('%d.%d.%d' % sys.version_info[:3])" 2>$null
            if ($LASTEXITCODE -eq 0 -and $v -and [version]$v -ge [version]'3.8.0') {
                return @{ Exe = $c.Source; Prefix = @(); Ver = $v }
            }
        } catch { }
    }

    # 2) launcher `py -3`
    $py = Get-Command 'py' -ErrorAction SilentlyContinue
    if ($py) {
        try {
            $v = & $py.Source -3 -c "import sys; print('%d.%d.%d' % sys.version_info[:3])" 2>$null
            if ($LASTEXITCODE -eq 0 -and $v -and [version]$v -ge [version]'3.8.0') {
                return @{ Exe = $py.Source; Prefix = @('-3'); Ver = $v }
            }
        } catch { }
    }

    # 3) umum: install bawaan per-user
    # Catatan: JANGAN pakai `return` di dalam ForEach-Object — itu hanya keluar
    # dari scriptblock, bukan dari fungsi, sehingga hasilnya bisa jadi array.
    $cands = @(
        (Join-Path $env:LOCALAPPDATA 'Programs\Python')
        "$env:ProgramFiles\Python*"
        "${env:ProgramFiles(x86)}\Python*"
        "$env:LOCALAPPDATA\Programs\Python\Python*"
    )
    $found = $null
    foreach ($pat in $cands) {
        if ($found) { break }
        $dirs = @(Get-ChildItem -Path $pat -Directory -ErrorAction SilentlyContinue)
        foreach ($d in $dirs) {
            $exe = Join-Path $d.FullName 'python.exe'
            if (-not (Test-Path $exe)) { continue }
            try {
                $v = & $exe -c "import sys; print('%d.%d.%d' % sys.version_info[:3])" 2>$null
                if ($LASTEXITCODE -eq 0 -and $v -and [version]$v -ge [version]'3.8.0') {
                    $found = @{ Exe = $exe; Prefix = @(); Ver = $v }
                    break
                }
            } catch { }
        }
    }
    return $found
}

$Py = Resolve-Python | Select-Object -First 1
if ($Py -isnot [hashtable]) { $Py = $null }

if ($Py) {
    Write-Step "      -> Semua siap (Python $($Py.Ver))"
} else {
    Write-Step "      -> Python 3 belum ada, mencoba memasang otomatis (winget)..."
    $wg = Get-Command winget -ErrorAction SilentlyContinue
    if ($wg) {
        & winget install --id Python.Python.3.12 -e --source winget `
            --accept-package-agreements --accept-source-agreements --silent 2>&1 | Out-Host
        # Segarkan PATH proses ini tanpa perlu buka jendela baru
        $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' +
                    [Environment]::GetEnvironmentVariable('Path', 'User')
        $Py = Resolve-Python | Select-Object -First 1
        if ($Py -isnot [hashtable]) { $Py = $null }
    }

    if (-not $Py) {
        Write-Host ""
        Write-Host "[ERR] Python 3 tidak ditemukan dan tidak bisa dipasang otomatis." -ForegroundColor Red
        Write-Host "      Pasang manual, lalu jalankan installer ini lagi:"
        Write-Host "        winget install --id Python.Python.3.12 -e"
        Write-Host "      atau unduh: https://www.python.org/downloads/windows/"
        Write-Host "      (centang 'Add python.exe to PATH' saat memasang)"
        exit 1
    }
    Write-Step "      -> Python $($Py.Ver) terpasang"
}

# ---------------------------------------------------------------------------
# [3/4] Unduh opencode-tools.py
# ---------------------------------------------------------------------------
$Dest = if ($env:OPENCODE_TOOLS_DIR) { $env:OPENCODE_TOOLS_DIR }
        else { Join-Path $env:LOCALAPPDATA 'OpenCodeTools' }
New-Item -ItemType Directory -Force -Path $Dest | Out-Null
$Target = Join-Path $Dest 'opencode-tools.py'

Write-Step "[3/4] Mengunduh opencode-tools.py ke $Target..."
$Url = "$RepoRaw/opencode-tools.py"
$Tmp = "$Target.download"
try {
    Invoke-WebRequest -Uri $Url -OutFile $Tmp -UseBasicParsing
} catch {
    Fail "Gagal mengunduh dari $Url : $($_.Exception.Message)"
}
if (-not (Test-Path $Tmp) -or (Get-Item $Tmp).Length -lt 2000) {
    Remove-Item $Tmp -Force -ErrorAction SilentlyContinue
    Fail "Unduhan tidak valid (file kosong/terlalu kecil). Dibatalkan."
}
Move-Item -Force $Tmp $Target

# ---------------------------------------------------------------------------
# [4/4] Launcher .cmd + PATH pengguna
# ---------------------------------------------------------------------------
Write-Step "[4/4] Membuat launcher & mendaftarkan ke PATH..."

$Launcher = Join-Path $Dest 'opencode-tools.cmd'

# cmd.exe membaca berkas .cmd memakai code page OEM, bukan UTF-8. Path Python
# yang mengandung karakter di luar code page itu (mis. profil bernama aksen
# atau aksara non-Latin) akan rusak bila ditulis apa adanya. Karena itu:
#   1) utamakan pemanggil pendek (`py -3` / `python`) yang selalu ASCII;
#   2) tulis launcher memakai code page OEM sistem;
#   3) verifikasi hasilnya bisa dibaca balik persis sebelum dipakai.
function Get-OemEncoding {
    $cp = 0
    try { $cp = [int](Get-Culture).TextInfo.OEMCodePage } catch { $cp = 0 }
    if ($cp -le 0) { $cp = 437 }
    try { return [Text.Encoding]::GetEncoding($cp) }
    catch { return [Text.Encoding]::GetEncoding(437) }
}

$invokers = New-Object System.Collections.ArrayList
$pyLaunch = Get-Command 'py' -ErrorAction SilentlyContinue
if ($pyLaunch) {
    [void]$invokers.Add(('"{0}" -3 "%~dp0opencode-tools.py" %*' -f $pyLaunch.Source))
}
if (Get-Command 'python' -ErrorAction SilentlyContinue) {
    [void]$invokers.Add('python "%~dp0opencode-tools.py" %*')
}
if ($Py.Prefix.Count -gt 0) {
    [void]$invokers.Add(('"{0}" {1} "%~dp0opencode-tools.py" %*' -f $Py.Exe, ($Py.Prefix -join ' ')))
} else {
    [void]$invokers.Add(('"{0}" "%~dp0opencode-tools.py" %*' -f $Py.Exe))
}

$oem = Get-OemEncoding
$PyLine = $null
foreach ($cand in $invokers) {
    if ($oem.GetString($oem.GetBytes($cand)) -eq $cand) { $PyLine = $cand; break }
}
if (-not $PyLine) {
    Fail ("Tidak ada pemanggil Python yang bisa ditulis utuh ke launcher .cmd " +
          "pada code page $($oem.CodePage). Tambahkan Python ke PATH, lalu " +
          "jalankan installer ini lagi.")
}

$CmdBody = @"
@echo off
setlocal
rem Launcher OpenCode Tools by NETMEDIA (dibuat otomatis oleh install.ps1)
$PyLine
exit /b %ERRORLEVEL%
"@
# .cmd butuh CRLF agar cmd.exe tidak salah parse
$CmdBody = $CmdBody -replace "(?<!\r)\n", "`r`n"
[IO.File]::WriteAllBytes($Launcher, $oem.GetBytes($CmdBody))

# Verifikasi benar-benar bisa dijalankan
$verOut = & $Launcher --version 2>&1
if ($LASTEXITCODE -ne 0 -or -not ($verOut -match 'opencode-tools')) {
    Write-Host ""
    Write-Host "[ERR] Verifikasi gagal: launcher tidak bisa menjalankan tool." -ForegroundColor Red
    Write-Host "      Output: $verOut"
    Write-Host "      Coba jalankan manual untuk melihat error:"
    Write-Host "        `"$($Py.Exe)`" `"$Target`""
    exit 1
}

# Daftarkan ke PATH user (tanpa admin). Jangan duplikasi kalau sudah ada.
try {
    $UserPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    if (-not $UserPath) { $UserPath = '' }
    # Catatan: bungkus dengan @() supaya hasil pipeline SELALU array. Tanpa itu,
    # PATH yang hanya punya satu entri menghasilkan string tunggal dan
    # penambahan di bawahnya menggabung tanpa ';' (dua folder jadi satu path).
    $parts = @($UserPath -split ';' | Where-Object { $_ -ne '' })
    if ($parts -notcontains $Dest) {
        $newPath = (($parts + $Dest) -join ';')
        [Environment]::SetEnvironmentVariable('Path', $newPath, 'User')
        Write-Step "      -> PATH user diperbarui (+$Dest)"
    } else {
        Write-Step "      -> PATH user sudah memuat $Dest"
    }
} catch {
    Write-Host "      [!] Gagal menulis PATH user: $($_.Exception.Message)" -ForegroundColor Yellow
    Write-Host "          Tambahkan manual ke PATH: $Dest" -ForegroundColor DarkGray
}
# Berlaku juga di sesi ini
if (($env:Path -split ';') -notcontains $Dest) { $env:Path = "$env:Path;$Dest" }

# Backup config OpenCode pengguna sebelum pemakaian pertama
try {
    $CfgDir = if ($env:XDG_CONFIG_HOME) { Join-Path $env:XDG_CONFIG_HOME 'opencode' }
              else { Join-Path $env:USERPROFILE '.config\opencode' }
    $CfgFile = Join-Path $CfgDir 'opencode.json'
    $BakFile = Join-Path $CfgDir 'opencode.json.pre-opencode-tools'
    if ((Test-Path $CfgFile) -and -not (Test-Path $BakFile)) {
        Copy-Item $CfgFile $BakFile -ErrorAction Stop
        Write-Step "      -> Backup awal: $BakFile"
    }
} catch { }

Write-Host ""
Write-Host "[OK] opencode-tools berhasil terpasang di $Dest!" -ForegroundColor Green
Write-Host "     Versi  : $(($verOut | Out-String).Trim())"
Write-Host "     Jalankan dengan perintah: opencode-tools"
Write-Host ""
Write-Host "     Catatan: buka jendela terminal BARU agar PATH terbaca," -ForegroundColor DarkGray
Write-Host "     atau jalankan langsung di sesi ini: & `"$Launcher`"" -ForegroundColor DarkGray
