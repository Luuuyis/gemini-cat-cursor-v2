param(
    [string]$InstallRoot = "",
    [switch]$NoRefresh
)

# Gemini 紫猫指针 v2 · 48px 小号版 — per-user installer
# Copies the 18 original v2 cursor files (64x64 animated frames + 32/64 static .cur) to %LOCALAPPDATA%\GeminiCatCursorV2_48,
# backs up the current cursor scheme + pointer size once, registers the
# scheme under HKCU, and asks Windows to set the pointer size to 48px.

$ErrorActionPreference = 'Stop'
$script:CursorSize = 48
$script:AccStep = 2
$script:SchemeName = 'Gemini紫猫指针 v2 · 48px 小号版'
$script:ToolDirName = 'GeminiCatCursorV2_48'
$script:Slots = @(
    'Arrow','Help','AppStarting','Wait','Crosshair','IBeam','NWPen','No',
    'SizeNS','SizeWE','SizeNWSE','SizeNESW','SizeAll','UpArrow','Hand','Pin','Person'
)

$script:ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$script:PackageRoot = Split-Path -Parent $script:ScriptDir
$script:CursorSrc = Join-Path $script:PackageRoot 'cursors'
$script:ManifestPath = Join-Path $script:ScriptDir 'manifest.json'

if ([string]::IsNullOrWhiteSpace($InstallRoot)) {
    if ([string]::IsNullOrWhiteSpace($env:LOCALAPPDATA)) {
        throw 'LOCALAPPDATA 不存在，无法确定安装目录。'
    }
    $InstallRoot = Join-Path $env:LOCALAPPDATA $script:ToolDirName
}
$script:InstallRoot = [System.IO.Path]::GetFullPath($InstallRoot)
$script:CursorDst = Join-Path $script:InstallRoot 'cursors'
$script:BackupDir = Join-Path $script:InstallRoot 'backup'
$script:LogDir = Join-Path $script:InstallRoot 'logs'
$script:BackupFile = Join-Path $script:BackupDir 'previous.json'
$script:LogFile = Join-Path $script:LogDir ('install-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff') + '.log')
$script:RegPath = 'HKCU:\Control Panel\Cursors'
$script:AccRegPath = 'HKCU:\Software\Microsoft\Accessibility'
$script:Mapped = [ordered]@{}

foreach ($d in @($script:InstallRoot, $script:CursorDst, $script:BackupDir, $script:LogDir)) {
    if (-not (Test-Path -LiteralPath $d)) { New-Item -ItemType Directory -Force -Path $d | Out-Null }
}

function Write-Log {
    param([string]$Message, [ValidateSet('INFO','OK','WARN','STEP')][string]$Level = 'INFO')
    $stamp = Get-Date -Format 'HH:mm:ss'
    $line = "[$stamp][$Level] $Message"
    $color = switch ($Level) {
        'OK'   { 'Green' }
        'WARN' { 'Yellow' }
        'STEP' { 'Cyan' }
        default { 'Gray' }
    }
    Write-Host $line -ForegroundColor $color
    try { Add-Content -LiteralPath $script:LogFile -Value $line -Encoding UTF8 } catch { }
}

function Get-RegistryValueText {
    param($Key, [string]$Name)
    if ($null -eq $Key) { return '' }
    try {
        $v = $Key.GetValue($Name, $null, [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
        if ($null -eq $v) { return '' }
        return [string]$v
    } catch { return '' }
}

function Write-BackupOnce {
    if (Test-Path -LiteralPath $script:BackupFile) {
        Write-Log "已有首次备份，保留不覆盖：$script:BackupFile" 'INFO'
        return
    }
    $rk = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Control Panel\Cursors', $false)
    if ($null -eq $rk) { throw '无法读取 HKCU\Control Panel\Cursors' }
    $roles = [ordered]@{}
    foreach ($slot in $script:Slots) {
        $kindName = 'String'
        try {
            $kindName = $rk.GetValueKind($slot).ToString()
        } catch { $kindName = 'String' }
        $roles[$slot] = [ordered]@{
            value = (Get-RegistryValueText $rk $slot)
            kind  = $kindName
        }
    }
    $schemeName = ''
    try { $schemeName = [string]$rk.GetValue('', $null, [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames) } catch { }
    $schemeSource = 1
    try { $schemeSource = [int]$rk.GetValue('Scheme Source', 1) } catch { }
    $baseSize = 32
    try { $baseSize = [int]$rk.GetValue('CursorBaseSize', 32) } catch { }
    $rk.Close()
    $accSize = $null
    $ak = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Software\Microsoft\Accessibility', $false)
    if ($null -ne $ak) {
        try {
            if ($ak.GetValueNames() -contains 'CursorSize') { $accSize = [int]$ak.GetValue('CursorSize') }
        } catch { }
        $ak.Close()
    }
    $snap = [ordered]@{
        created                    = (Get-Date).ToString('o')
        edition                    = 'Gemini紫猫指针 v2 · 48px 小号版'
        install_root               = $script:InstallRoot
        scheme_name                = $schemeName
        scheme_source              = $schemeSource
        cursor_base_size           = $baseSize
        accessibility_cursor_size  = $accSize
        roles                      = $roles
    }
    $json = $snap | ConvertTo-Json -Depth 8
    [System.IO.File]::WriteAllText($script:BackupFile, $json, (New-Object System.Text.UTF8Encoding($false)))
    Write-Log "已备份安装前的方案、17 个角色与指针大小（$baseSize px / 档位 $accSize）：$script:BackupFile" 'OK'
}

function Read-Manifest {
    if (-not (Test-Path -LiteralPath $script:ManifestPath)) { throw "缺少 manifest：$script:ManifestPath" }
    $manifest = Get-Content -LiteralPath $script:ManifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($null -eq $manifest.cursors) { throw 'manifest 缺少 cursors 列表。' }
    return $manifest
}

function Test-CursorHeader {
    param([string]$Path, [string]$Kind)
    $bytes = [System.IO.File]::ReadAllBytes($Path)
    if ($bytes.Length -lt 32) { return $false }
    if ($Kind -eq 'cur') {
        return ($bytes[0] -eq 0 -and $bytes[1] -eq 0 -and $bytes[2] -eq 2 -and $bytes[3] -eq 0)
    }
    $riff = [System.Text.Encoding]::ASCII.GetString($bytes, 0, 4)
    $acon = [System.Text.Encoding]::ASCII.GetString($bytes, 8, 4)
    return ($riff -eq 'RIFF' -and $acon -eq 'ACON')
}

function Copy-and-VerifyCursors {
    param($Manifest)
    $files = @($Manifest.cursors)
    if ($files.Count -ne 18) { throw "manifest 应有 18 个指针文件，实际 $($files.Count) 个。" }
    $expectedNames = @{}
    foreach ($it in $files) {
        if ([string]::IsNullOrWhiteSpace($it.filename)) { throw 'manifest 中存在空文件名。' }
        $src = Join-Path $script:CursorSrc $it.filename
        if (-not (Test-Path -LiteralPath $src -PathType Leaf)) { throw "缺少指针文件：$src" }
        if (-not (Test-CursorHeader -Path $src -Kind ([string]$it.kind))) { throw "指针文件头不符：$($it.filename)" }
        $expectedNames[$it.filename] = $true
    }
    # Only clean stale numbered cursor files in the dedicated install folder.
    Get-ChildItem -LiteralPath $script:CursorDst -File -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match '^\d\d_.*\.(cur|ani)$' -and -not $expectedNames.ContainsKey($_.Name) } |
        ForEach-Object { Remove-Item -LiteralPath $_.FullName -Force }

    $copied = 0
    foreach ($it in $files) {
        $src = Join-Path $script:CursorSrc $it.filename
        $dst = Join-Path $script:CursorDst $it.filename
        Copy-Item -LiteralPath $src -Destination $dst -Force
        $h1 = (Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash
        $h2 = (Get-FileHash -LiteralPath $dst -Algorithm SHA256).Hash
        if ($h1 -ne $h2) { throw "复制后哈希不一致：$($it.filename)" }
        $copied += 1
    }
    Write-Log "已复制并逐个 SHA-256 校验 $copied / 18 个游标到安装目录（64px 动效帧 / 32+64 双档静态，按 48px 档显示）。" 'OK'
}

function Set-CursorRegistry {
    param($Manifest)
    $rk = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Control Panel\Cursors', $true)
    if ($null -eq $rk) { throw '无法写入 HKCU\Control Panel\Cursors' }
    $map = [ordered]@{}
    foreach ($it in @($Manifest.cursors)) {
        $dst = Join-Path $script:CursorDst ([string]$it.filename)
        foreach ($role in @($it.roles)) {
            if ([string]::IsNullOrWhiteSpace([string]$role)) { continue }
            if ($map.Contains([string]$role)) { throw "角色重复映射：$role" }
            $rk.SetValue([string]$role, $dst, [Microsoft.Win32.RegistryValueKind]::ExpandString)
            $script:Mapped[[string]$role] = [string]$it.filename
            $map[[string]$role] = $dst
        }
    }
    $rk.SetValue('', $script:SchemeName, [Microsoft.Win32.RegistryValueKind]::String)
    $rk.SetValue('Scheme Source', 1, [Microsoft.Win32.RegistryValueKind]::DWord)
    $rk.SetValue('CursorBaseSize', [int]$script:CursorSize, [Microsoft.Win32.RegistryValueKind]::DWord)
    $rk.Close()

    $ak = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey('Software\Microsoft\Accessibility')
    if ($null -eq $ak) { throw '无法写入 HKCU\Software\Microsoft\Accessibility' }
    $ak.SetValue('CursorSize', [int]$script:AccStep, [Microsoft.Win32.RegistryValueKind]::DWord)
    $ak.Close()

    if ($map.Count -ne $script:Slots.Count) {
        throw "角色映射应为 $($script:Slots.Count) 个，实际 $($map.Count) 个。"
    }
    foreach ($slot in $script:Slots) {
        if (-not $map.Contains($slot)) { throw "缺少 Windows 角色映射：$slot" }
    }
    Write-Log "已登记 $($map.Count) 个 Windows 角色，方案名「$script:SchemeName」。CursorBaseSize=$script:CursorSize，Accessibility.CursorSize=$script:AccStep。" 'OK'
}

function Invoke-CursorRefresh {
    if ($NoRefresh) {
        Write-Log '已指定 -NoRefresh：注册表已写入，未请求 Windows 刷新。' 'WARN'
        return
    }
    $sig = @'
using System;
using System.Runtime.InteropServices;
public static class GeminiCatV2SmallNative {
    [DllImport("user32.dll", SetLastError = true, EntryPoint = "SystemParametersInfoW")]
    public static extern bool SystemParametersInfoW(uint uiAction, uint uiParam, IntPtr pvParam, uint fWinIni);
    [DllImport("user32.dll")]
    public static extern int GetSystemMetrics(int nIndex);
}
'@
    try {
        if (-not ('GeminiCatV2SmallNative' -as [type])) {
            Add-Type -TypeDefinition $sig -ErrorAction Stop
        }
    } catch {
        Write-Log ("无法加载 user32 刷新函数：{0}。注册表已写入，注销/重登后生效。" -f $_.Exception.Message) 'WARN'
        return
    }
    # Undocumented SPI_SETCURSORSIZE: uiParam=0, pvParam=size, fWinIni=SPIF_UPDATEINIFILE.
    $sizeOk = $false
    try { $sizeOk = [GeminiCatV2SmallNative]::SystemParametersInfoW(0x2029, 0, [IntPtr]$script:CursorSize, 0x0001) } catch { }
    $reloadOk = $false
    foreach ($flag in @(0x0003, 0x0002, 0x0000)) {
        try {
            if ([GeminiCatV2SmallNative]::SystemParametersInfoW(0x0057, 0, [IntPtr]::Zero, [uint32]$flag)) { $reloadOk = $true; break }
        } catch { }
    }
    Start-Sleep -Milliseconds 350
    $now = 0
    try { $now = [int][GeminiCatV2SmallNative]::GetSystemMetrics(13) } catch { }
    if ($now -eq $script:CursorSize) {
    Write-Log "已请求 Windows 刷新；当前会话 SM_CXCURSOR=$now，48px 档指针即时生效。" 'OK'
    } else {
    Write-Log ("已请求 Windows 刷新并写入 48px 设置（SETCURSORSIZE={0} / SETCURSORS={1}），但当前登录会话仍缓存 SM_CXCURSOR={2}。文件、角色与大小设置均已就位；请注销并重新登录一次，Windows 会按 48px 档显示这套指针。" -f $sizeOk, $reloadOk, $now) 'WARN'
    }
}

function Show-Summary {
    param($Manifest)
    $rk = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Control Panel\Cursors', $false)
    $base = $null; $scheme = ''
    if ($null -ne $rk) {
        $base = $rk.GetValue('CursorBaseSize')
        $scheme = [string]$rk.GetValue('')
        $rk.Close()
    }
    Write-Host ''
    Write-Host '============================================================' -ForegroundColor DarkGray
    Write-Host '  Gemini 紫猫指针 v2 · 48px 小号版 — 安装完成' -ForegroundColor Magenta
    Write-Host '============================================================' -ForegroundColor DarkGray
    Write-Host ("  方案        : {0}" -f $scheme) -ForegroundColor Green
    Write-Host ("  指针文件    : {0} 个游标（12 枚 .ani / 144 帧，64×64 帧；6 枚 .cur，32/64 双档）" -f @($Manifest.cursors).Count) -ForegroundColor Green
    Write-Host ("  系统角色    : {0} 个已指向本版安装副本" -f $script:Mapped.Count) -ForegroundColor Green
    Write-Host ("  指针大小    : CursorBaseSize={0} / Accessibility.CursorSize={1}（目标 48px）" -f $base, $script:AccStep) -ForegroundColor Green
    Write-Host ("  安装目录    : {0}" -f $script:CursorDst) -ForegroundColor Green
    Write-Host ("  安装前备份  : {0}" -f $script:BackupFile) -ForegroundColor Green
    Write-Host ("  本次日志    : {0}" -f $script:LogFile) -ForegroundColor DarkGray
    Write-Host ''
    Write-Host '  主指针：经典像素箭头在左上 + 原比例紫猫在右下（20 帧动态，48 档由 Windows 缩放显示）。' -ForegroundColor White
    Write-Host '  提示：Windows 会缓存当前登录会话的指针尺寸。若系统设置已显示' -ForegroundColor Yellow
    Write-Host '        48px 但鼠标仍显得小，请注销 / 重新登录一次再验收。' -ForegroundColor Yellow
    Write-Host '  想还原：双击「uninstall.cmd」（会恢复安装前的角色与指针大小）。' -ForegroundColor DarkGray
    Write-Host ''
}

try {
    Write-Log '============================================================' 'STEP'
    Write-Log 'Gemini 紫猫指针 v2 · 48px 小号版 / 安装开始' 'STEP'
    Write-Log ("包目录：{0}" -f $script:PackageRoot) 'INFO'
    Write-Log ("安装目录：{0}" -f $script:InstallRoot) 'INFO'
    Write-Log ("日志：{0}" -f $script:LogFile) 'INFO'

    $manifest = Read-Manifest
    if ([int]$manifest.display_size -ne 48) { throw 'manifest.display_size 不是 48。' }
    Write-Log ("manifest：{0} / {1} 个文件 / {2} 个角色 / {3} 枚动画 / {4} 枚静态 / {5} 帧" -f $manifest.version, $manifest.counts.files, $manifest.counts.roles, $manifest.counts.animated, $manifest.counts.static, $manifest.counts.frames) 'INFO'

    Write-Log '步骤 1/5 · 备份当前方案与指针大小（仅首次）' 'STEP'
    Write-BackupOnce

    Write-Log '步骤 2/5 · 复制 18 个游标文件并逐个校验 SHA-256' 'STEP'
    Copy-and-VerifyCursors -Manifest $manifest

    Write-Log '步骤 3/5 · 登记命名方案、17 个角色与 48px 指针大小（仅当前用户）' 'STEP'
    Set-CursorRegistry -Manifest $manifest

    Write-Log '步骤 4/5 · 请求 Windows 刷新光标与尺寸' 'STEP'
    Invoke-CursorRefresh

    Write-Log '步骤 5/5 · 读回注册表核对' 'STEP'
    $rk = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Control Panel\Cursors', $false)
    $bad = @()
    foreach ($slot in $script:Slots) {
        $v = [string]$rk.GetValue($slot)
        $want = Join-Path $script:CursorDst $script:Mapped[$slot]
        if ($v -ne $want) { $bad += $slot }
    }
    $baseNow = [int]$rk.GetValue('CursorBaseSize', 0)
    $schemeNow = [string]$rk.GetValue('')
    $rk.Close()
    if ($bad.Count -gt 0) { throw ("注册表核验失败，仍不一致的角色：{0}" -f ($bad -join ', ')) }
    if ($baseNow -ne 48) { throw "CursorBaseSize 应为 48，实际 $baseNow" }
    if ($schemeNow -ne $script:SchemeName) { throw "方案名核验失败：$schemeNow" }
    Write-Log "读回核验通过：17 / 17 角色指向安装副本；CursorBaseSize=$baseNow；方案名=$schemeNow。" 'OK'

    Show-Summary -Manifest $manifest
    exit 0
}
catch {
    Write-Host ''
    Write-Log ("安装失败：{0}" -f $_.Exception.Message) 'WARN'
    Write-Log '未完成时不会删除首次备份；可修正后重试，或双击「uninstall.cmd」还原。' 'WARN'
    exit 1
}
