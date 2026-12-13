$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$log = Join-Path $PSScriptRoot 'result.txt'
try {
    $who = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
    if ($who.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Expected a standard user' }
    $env:GITHUB_ACTIONS = 'true'
    $env:RUNNER_TEMP = $PSScriptRoot
    $env:LOCALAPPDATA = Join-Path $PSScriptRoot '中文 资料'
    $env:YILITE_EXISTING_APP = Join-Path $PSScriptRoot 'app\Obsidian.exe'
    $env:TMP = $env:TEMP = Join-Path $PSScriptRoot 'temp'
    New-Item -ItemType Directory -Path $env:LOCALAPPDATA,$env:TEMP | Out-Null
    $root = Join-Path $env:LOCALAPPDATA 'YiLite13'
    $pkg = Join-Path $PSScriptRoot '解压 体验包'
    Rename-Item -LiteralPath "$PSScriptRoot\YiLite" -NewName '解压 体验包'
    [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
    'WINDOWS_STANDARD_USER=passed' | Set-Content $log -Encoding utf8
    & "$pkg\install-windows.cmd" 2>&1 | Out-File -FilePath $log -Append -Encoding utf8
    if ($LASTEXITCODE -ne 0) { throw "installer exit $LASTEXITCODE" }
    if (Select-String -Path $log -SimpleMatch -Pattern @($PSScriptRoot,$env:LOCALAPPDATA,$env:USERPROFILE) -Quiet) {
        throw 'Unexpected path in setup result'
    }
    if (-not (Select-String $log -Pattern '^CASE_REOPEN=passed' -Quiet) -or -not (Select-String $log -Pattern '^APP_VERIFIED=passed$' -Quiet)) { throw 'Missing signed application or reopen receipt' }
    & "$root\env\Scripts\python.exe" -I -B -X utf8 "$PSScriptRoot\windows_smoke.py" "$root" 2>&1 | Out-File -FilePath $log -Append -Encoding utf8
    if ($LASTEXITCODE -ne 0) { throw "MCP check exit $LASTEXITCODE" }
    exit 0
} catch {
    'WINDOWS_FIXTURE=failed' | Add-Content $log -Encoding utf8
    exit 1
}
