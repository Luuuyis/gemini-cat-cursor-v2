param(
    [string]$InstallRoot = "",
    [switch]$NoRefresh,
    [switch]$KeepFiles
)

# Gemini 紫猫指针 v2 · 48px 小号版 — per-user uninstaller
# Restores the pre-install scheme / roles / pointer size from
# <install-root>\backup\previous.json, but only overwrites roles that still
# point at this edition's installed copies. Then removes the install copy.

$ErrorActionPreference = 'Stop'
$script:ToolDirName = 'GeminiCatCursorV2_48'
$script:SchemeName = 'Gemini紫猫指针 v2 · 48px 小号版'
$script:Slots = @(
    'Arrow','Help','AppStarting','Wait','Crosshair','IBeam','NWPen','No',
    'SizeNS','SizeWE','SizeNWSE','SizeNESW','SizeAll','UpArrow','Hand','Pin','Person'
)
$script:ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$script:PackageRoot = Split-Path -Parent $script:ScriptDir

if ([string]::IsNullOrWhiteSpace($InstallRoot)) {
    if ([string]::IsNullOrWhiteSpace($env:LOCALAPPDATA)) { throw 'LOCALAPPDATA 不存在，无法确定安装目录。' }
    $InstallRoot = Join-Path $env:LOCALAPPDATA $script:ToolDirName
}
$script:InstallRoot = [System.IO.Path]::GetFullPath($InstallRoot)
$script:CursorDst = Join-Path $script:InstallRoot 'cursors'
$script:BackupFile = Join-Path $script:InstallRoot 'backup\previous.json'
$script:LogDir = Join-Path $script:InstallRoot 'logs'
$script:LogFile = Join-Path $script:LogDir ('uninstall-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff') + '.log')

if (-not (Test-Path -LiteralPath $script:LogDir)) { New-Item -ItemType Directory -Force -Path $script:LogDir | Out-Null }

function Write-Log {
    param([string]$Message, [ValidateSet('INFO','OK','WARN','STEP')][string]$Level = 'INFO')
    $line = "[{0}][{1}] {2}" -f (Get-Date -Format 'HH:mm:ss'), $Level, $Message
    $color = switch ($Level) { 'OK' { 'Green' } 'WARN' { 'Yellow' } 'STEP' { 'Cyan' } default { 'Gray' } }
    Write-Host $line -ForegroundColor $color
    try { Add-Content -LiteralPath $script:LogFile -Value $line -Encoding UTF8 } catch { }
}

function Get-Kind {
    param($Key, [string]$Name, [string]$Default = 'String')
    try { return $Key.GetValueKind($Name).ToString() } catch { return $Default }
}

function Convert-Kind {
    param([string]$Name)
    switch ($Name) {
        'ExpandString' { return [Microsoft.Win32.RegistryValueKind]::ExpandString }
        'DWord'        { return [Microsoft.Win32.RegistryValueKind]::DWord }
        'QWord'        { return [Microsoft.Win32.RegistryValueKind]::QWord }
        'Binary'       { return [Microsoft.Win32.RegistryValueKind]::Binary }
        'MultiString'  { return [Microsoft.Win32.RegistryValueKind]::MultiString }
        default        { return [Microsoft.Win32.RegistryValueKind]::String }
    }
}

function Test-PointsIntoInstall {
    param([string]$Value)
    if ([string]::IsNullOrWhiteSpace($Value)) { return $false }
    $v = $Value.Trim().Trim('"')
    try { $v = [System.IO.Path]::GetFullPath($v) } catch { return $false }
    $root = $script:InstallRoot.TrimEnd('\') + '\'
    return ($v.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase))
}

function Invoke-Refresh {
    param([int]$OldBase = 0, [int]$OldAcc = -1)
    if ($NoRefresh) { Write-Log '已指定 -NoRefresh：仅恢复注册表，不请求 Windows 刷新。' 'WARN'; return }
    $sig = @'
using System;
using System.Runtime.InteropServices;
public static class GeminiCatV2SmallUndoNative {
    [DllImport("user32.dll", SetLastError = true, EntryPoint = "SystemParametersInfoW")]
    public static extern bool SystemParametersInfoW(uint uiAction, uint uiParam, IntPtr pvParam, uint fWinIni);
    [DllImport("user32.dll")]
    public static extern int GetSystemMetrics(int nIndex);
}
'@
    try {
        if (-not ('GeminiCatV2SmallUndoNative' -as [type])) { Add-Type -TypeDefinition $sig -ErrorAction Stop }
    } catch {
        Write-Log ("无法加载 user32：{0}。设置已恢复，注销/重登后生效。" -f $_.Exception.Message) 'WARN'
        return
    }
    if ($OldBase -gt 0) {
        try { [void][GeminiCatV2SmallUndoNative]::SystemParametersInfoW(0x2029, 0, [IntPtr]$OldBase, 0x0001) } catch { }
    }
    foreach ($flag in @(0x0003, 0x0002, 0x0000)) {
        try {
            if ([GeminiCatV2SmallUndoNative]::SystemParametersInfoW(0x0057, 0, [IntPtr]::Zero, [uint32]$flag)) { break }
        } catch { }
    }
    Start-Sleep -Milliseconds 300
    $now = 0
    try { $now = [int][GeminiCatV2SmallUndoNative]::GetSystemMetrics(13) } catch { }
    Write-Log ("已请求还原光标与尺寸；当前会话 SM_CXCURSOR={0}。若仍沿用旧尺寸，注销/重新登录一次即可。" -f $now) 'INFO'
}

function Remove-InstallCopy {
    if ($KeepFiles) { Write-Log '已指定 -KeepFiles：保留安装副本。' 'WARN'; return }
    $full = [System.IO.Path]::GetFullPath($script:InstallRoot)
    $leaf = Split-Path -Leaf $full
    $driveRoot = [System.IO.Path]::GetPathRoot($full)
    if ([string]::IsNullOrWhiteSpace($full) -or $full -eq $driveRoot -or $leaf -ne $script:ToolDirName) {
        throw "拒绝清理非本工具安装目录：$full"
    }
    if (Test-Path -LiteralPath $full) {
        Remove-Item -LiteralPath $full -Recurse -Force
        Write-Log "已清理安装副本与本次备份目录：$full" 'OK'
    }
}

try {
    Write-Log '============================================================' 'STEP'
    Write-Log 'Gemini 紫猫指针 v2 · 48px 小号版 / 卸载开始' 'STEP'
    Write-Log ("安装目录：{0}" -f $script:InstallRoot) 'INFO'

    if (-not (Test-Path -LiteralPath $script:InstallRoot)) {
        Write-Log '安装目录不存在：看起来本版已卸载，或从未在此目录安装。无需操作。' 'WARN'
        exit 0
    }

    $hasBackup = Test-Path -LiteralPath $script:BackupFile
    $restoredRoles = 0
    $keptRoles = 0
    $oldBase = 0
    $oldAcc = -1
    $rk = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Control Panel\Cursors', $true)
    if ($null -eq $rk) { throw '无法打开 HKCU\Control Panel\Cursors' }

    if ($hasBackup) {
        $snap = Get-Content -LiteralPath $script:BackupFile -Raw -Encoding UTF8 | ConvertFrom-Json
        $oldBase = [int]$snap.cursor_base_size
        if ($null -ne $snap.accessibility_cursor_size) { $oldAcc = [int]$snap.accessibility_cursor_size }
        Write-Log ("读取首次备份：方案「{0}」/ 原大小 {1}px / 辅助功能档位 {2}" -f $snap.scheme_name, $oldBase, $oldAcc) 'INFO'

        $curScheme = ''
        try { $curScheme = [string]$rk.GetValue('') } catch { }
        $schemeIsOurs = ($curScheme -eq $script:SchemeName)

        foreach ($prop in $snap.roles.PSObject.Properties) {
            $slot = [string]$prop.Name
            $entry = $prop.Value
            $curVal = ''
            try { $curVal = [string]$rk.GetValue($slot, '', [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames) } catch { }
            if (Test-PointsIntoInstall $curVal) {
                $oldVal = [string]$entry.value
                if ([string]::IsNullOrWhiteSpace($oldVal)) {
                    try { $rk.DeleteValue($slot, $false) } catch { }
                } else {
                    $rk.SetValue($slot, $oldVal, (Convert-Kind ([string]$entry.kind)))
                }
                $restoredRoles += 1
            } else {
                $keptRoles += 1
                Write-Log "保留用户后来改过的角色 $slot（不再指向本版）：$curVal" 'INFO'
            }
        }

        if ($schemeIsOurs) {
            if (-not [string]::IsNullOrWhiteSpace([string]$snap.scheme_name)) {
                $rk.SetValue('', [string]$snap.scheme_name, [Microsoft.Win32.RegistryValueKind]::String)
            } else {
                try { $rk.DeleteValue('', $false) } catch { }
            }
            try { $rk.SetValue('Scheme Source', [int]$snap.scheme_source, [Microsoft.Win32.RegistryValueKind]::DWord) } catch { }
        } else {
            Write-Log '当前方案名已不是本版，保留现有方案名与 Scheme Source。' 'INFO'
        }

        $curBase = 0
        try { $curBase = [int]$rk.GetValue('CursorBaseSize', 0) } catch { }
        if ($curBase -eq 48 -and $oldBase -gt 0) {
            $rk.SetValue('CursorBaseSize', $oldBase, [Microsoft.Win32.RegistryValueKind]::DWord)
            Write-Log "已把 CursorBaseSize 从 48 还回 $oldBase。" 'INFO'
        } else {
            Write-Log "当前 CursorBaseSize=$curBase 已被用户改为其他值，保留。" 'INFO'
            if ($curBase -ne 48) { $oldBase = 0 }
        }
        $rk.Close()

        if ($oldAcc -ge 0) {
            $ak = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Software\Microsoft\Accessibility', $true)
            if ($null -ne $ak) {
                $curAcc = $null
                try {
                    if ($ak.GetValueNames() -contains 'CursorSize') { $curAcc = [int]$ak.GetValue('CursorSize') }
                } catch { }
                if ($curAcc -eq 2) {
                    $ak.SetValue('CursorSize', $oldAcc, [Microsoft.Win32.RegistryValueKind]::DWord)
                    Write-Log "已把 Accessibility.CursorSize 从 2 还回 $oldAcc。" 'INFO'
                } else {
                    Write-Log "当前 Accessibility.CursorSize=$curAcc 已被用户改为其他值，保留。" 'INFO'
                }
                $ak.Close()
            }
        }
        Write-Log ("已还原 {0} / {1} 个角色；{2} 个角色保留用户后来的修改。" -f $restoredRoles, $script:Slots.Count, $keptRoles) 'OK'
    } else {
        Write-Log '没有找到首次备份（backup\previous.json）。将只清空仍指向本版安装副本的角色，不猜测原方案。' 'WARN'
        foreach ($slot in $script:Slots) {
            $curVal = ''
            try { $curVal = [string]$rk.GetValue($slot, '', [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames) } catch { }
            if (Test-PointsIntoInstall $curVal) {
                try { $rk.DeleteValue($slot, $false) } catch { }
                $restoredRoles += 1
            } else { $keptRoles += 1 }
        }
        $curScheme = ''
        try { $curScheme = [string]$rk.GetValue('') } catch { }
        if ($curScheme -eq $script:SchemeName) {
            try { $rk.SetValue('', 'Windows Aero', [Microsoft.Win32.RegistryValueKind]::String) } catch { }
            try { $rk.SetValue('Scheme Source', 2, [Microsoft.Win32.RegistryValueKind]::DWord) } catch { }
            Write-Log '未找到备份：方案名已回退为「Windows Aero」；可按需在设置里重新选择其他方案。' 'WARN'
        }
        $rk.Close()
        Write-Log ("无备份清理完成：清空 {0} 个仍指向本版的角色，保留 {1} 个其他角色。" -f $restoredRoles, $keptRoles) 'WARN'
    }

    Write-Log '请求 Windows 刷新光标' 'STEP'
    Invoke-Refresh -OldBase $oldBase -OldAcc $oldAcc

    Write-Host ''
    Write-Host '============================================================' -ForegroundColor DarkGray
    Write-Host '  Gemini 紫猫指针 v2 · 48px 小号版 — 卸载完成' -ForegroundColor Magenta
    Write-Host '============================================================' -ForegroundColor DarkGray
    if ($hasBackup) {
        Write-Host ("  已恢复角色  : {0} / {1}" -f $restoredRoles, $script:Slots.Count) -ForegroundColor Green
        Write-Host ("  保留的用户修改: {0} 个角色" -f $keptRoles) -ForegroundColor Green
        Write-Host ("  原指针大小  : {0} px（若仍显示旧尺寸，注销/重登一次）" -f $snap.cursor_base_size) -ForegroundColor Green
    } else {
        Write-Host '  未找到首次备份：已移除仍属于本版的角色并回退方案名。' -ForegroundColor Yellow
    }
    Write-Host ''

    Remove-InstallCopy
    exit 0
}
catch {
    Write-Host ''
    Write-Log ("卸载失败：{0}" -f $_.Exception.Message) 'WARN'
    Write-Log '未删除安装副本；可修正后重试。' 'WARN'
    exit 1
}
