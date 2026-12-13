# Only run on a fresh GitHub-hosted runner. No user vault, existing API keys or desktop logins.
$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted' -or $env:RUNNER_OS -ne 'Windows') {
    throw 'Requires a disposable GitHub-hosted Windows runner.'
}
$trial = Join-Path $env:RUNNER_TEMP ('lite-' + [guid]::NewGuid().ToString('N').Substring(0,8))
New-Item -Path $trial -ItemType Directory | Out-Null
$source = Join-Path $trial 'YiLite'
Copy-Item (Join-Path $PSScriptRoot '..\YiLite') $source -Recurse
Copy-Item "$PSScriptRoot\windows_smoke.py" $trial
Copy-Item "$PSScriptRoot\windows_trial.ps1" $trial
# The signed application is extracted solely to exercise reuse of an existing install, without GUI interaction.
$setup = Join-Path $trial 'Obsidian-1.15.1.exe'
curl.exe -q --fail --silent --show-error --location --proto '=https' --proto-redir '=https' --retry 2 --max-time 360 --output $setup https://github.com/obsidianmd/obsidian-releases/releases/download/v1.15.1/Obsidian-1.15.1.exe
if ($LASTEXITCODE -ne 0 -or (Get-FileHash -LiteralPath $setup).Hash -ne '218c7d30acc065355ce94719dd996d5e2a2347cde3811ea5dc29380583f02b58') { throw 'Obsidian installer hash mismatch' }
$signature = Get-AuthenticodeSignature -LiteralPath $setup
if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.GetNameInfo('SimpleName',$false) -notmatch '^Dynalist Inc\.?$') {
    throw 'Check the Obsidian publisher and certificate chain'
}
Write-Host 'OBS_INSTALLER_SHA_AND_PUBLISHER=passed'
$sevenZip = "$env:ProgramFiles\7-Zip\7z.exe"
& $sevenZip x $setup "-o$trial\unpack" -y | Out-Null
if ($LASTEXITCODE -gt 1) { throw 'Unable to unpack the verified application' }
$archive = Get-ChildItem -LiteralPath "$trial\unpack" -Recurse -File -Filter 'app-64.7z' | Select-Object -First 1
if (-not $archive) { Get-ChildItem "$trial\unpack" -Recurse -Filter '*.7z' | Select-Object Name; throw 'Missing Obsidian x64 payload' }
& $sevenZip x $archive.FullName "-o$trial\app" -y | Out-Null
if ($LASTEXITCODE -gt 1 -or -not (Test-Path "$trial\app\Obsidian.exe")) { throw 'Missing signed Obsidian executable' }

# Windows hosted runners normally start elevated. Test the unmodified user installer as a standard account.
$name = 'Lite' + [guid]::NewGuid().ToString('N').Substring(0,8)
$secret = ConvertTo-SecureString ('Aa1!' + [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(24))) -AsPlainText -Force
$worker = New-LocalUser -Name $name -Password $secret -Description 'Temporary YiLite test on a disposable runner'
try {
    $group = Get-LocalGroup -SID 'S-1-5-32-545'
    if (-not (Get-LocalGroupMember -Group $group | Where-Object { $_.SID -eq $worker.SID })) {
        Add-LocalGroupMember -Group $group -Member $worker
    }
    & icacls.exe $trial /grant ("*{0}:(OI)(CI)M" -f $worker.SID.Value) | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Temporary directory permission check failed' }
    $cred = [pscredential]::new("$env:COMPUTERNAME\$name",$secret)
    $runner = Join-Path $PSHOME 'pwsh.exe'
    $p = Start-Process -FilePath $runner -WorkingDirectory $trial -Credential $cred -LoadUserProfile -Wait -PassThru -ArgumentList '-NoProfile','-NonInteractive','-File','.\windows_trial.ps1'
    if (Test-Path "$trial\result.txt") {
        Get-Content "$trial\result.txt" -Encoding utf8 | Select-Object -Last 65 | ForEach-Object { Write-Host $_ }
    }
    if ($p.ExitCode -ne 0 -or -not (Select-String -Path "$trial\result.txt" -SimpleMatch 'WINDOWS_SMOKE=passed' -Quiet)) {
        throw "Standard-user Windows integration failed, exit $($p.ExitCode)"
    }
} finally {
    Remove-LocalUser -SID $worker.SID
}
