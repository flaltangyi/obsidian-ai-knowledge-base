@echo off
setlocal EnableExtensions DisableDelayedExpansion
if not "%~1"=="" goto :args
if /I not "%PROCESSOR_ARCHITECTURE%"=="AMD64" goto :arch
if defined PROCESSOR_ARCHITEW6432 goto :arch
if not defined LOCALAPPDATA exit /b 2
set "BASE=%~dp0"
set "ROOT=%LOCALAPPDATA%\YiLite13"
set "PS=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
rem Do not inherit the module search path from a PowerShell 7 host.
set "PSModulePath=%SystemRoot%\System32\WindowsPowerShell\v1.0\Modules"
set "CURL=%SystemRoot%\System32\curl.exe"
set "UV_URL=https://files.pythonhosted.org/packages/c6/3b/0c1e2fe29bb0d87f6ba80b278c70f1d6b773646b548c56e8c99c5e48ac4c/uv-0.13.15-py3-none-win_amd64.whl"
set "UV_SHA=6183584b554ee33119f58fde4fb7b30bbabc31515a8b4f6bcc7933dc9810c97b"
if not exist "%PS%" goto :components
if not exist "%CURL%" goto :components
set "STAGE=preflight"
echo [1/4] Checking Windows, package hashes and install location.
"%PS%" -NoLogo -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; Import-Module Microsoft.PowerShell.Utility -ErrorAction Stop; if([int](Get-ItemPropertyValue -LiteralPath 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' -Name 'CurrentBuildNumber') -lt 19041){throw 'Use Windows 10 2004 or newer, x64.'}; if([Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'Please use a normal window. Do not run as administrator.'}; $base=$env:BASE; $sum=Join-Path $base 'SHA256SUMS.txt'; $lines=[IO.File]::ReadAllLines($sum,[Text.UTF8Encoding]::new($false,$true)); $seen=@{}; foreach($line in $lines){if($line -notmatch '^([0-9a-f]{64})  (.+)$'){throw 'Invalid checksum list'}; $expected=$Matches[1]; $name=$Matches[2]; if($name.Contains('..') -or $name.Contains(':') -or $name.StartsWith('/') -or $name.Contains('\') -or $seen.ContainsKey($name)){throw 'Invalid checksum path'}; $f=Join-Path $base $name; if((Get-FileHash -LiteralPath $f -Algorithm SHA256).Hash -ne $expected){throw ('Package hash mismatch: '+$name)}; $seen[$name]=$true}; foreach($f in @('kit/install.py','kit/workspace.py','kit/server.py','kit/shared.py','kit/lite.py','kit/approve.py','kit/privacy.py','kit/win.lock','install-windows.cmd')){if(!$seen.ContainsKey($f)){throw 'Incomplete manifest'}}; Write-Output 'PACKAGE_HASHES=passed'" >nul 2>&1
if errorlevel 1 goto :stop
"%PS%" -NoLogo -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $r=$env:ROOT; $o=Join-Path $r '.owner'; $id=Join-Path $r '.windows-build'; $rev=(Get-FileHash -LiteralPath (Join-Path $env:BASE 'SHA256SUMS.txt')).Hash; if(!(Test-Path -LiteralPath $r)){New-Item -ItemType Directory -Path $r -ErrorAction Stop | Out-Null; [IO.File]::WriteAllText($o,'yi-lite-free-1.3'); [IO.File]::WriteAllText($id,$rev)}; foreach($name in @('','.owner','.windows-build','uv.whl','uv.exe','py','bin','cache','env','downloads','lite.py','server.py','shared.py','approve.py','privacy.py','config.json','Vault','data','Workspace')){$p=if($name){Join-Path $r $name}else{$r}; if((Test-Path -LiteralPath $p) -and ((Get-Item -LiteralPath $p -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'Unsafe link in YiLite13'}}; if(!(Test-Path -LiteralPath $o -PathType Leaf) -or [IO.File]::ReadAllText($o).Trim() -ne 'yi-lite-free-1.3' -or !(Test-Path -LiteralPath $id -PathType Leaf) -or [IO.File]::ReadAllText($id).Trim() -ne $rev){throw 'Other or older YiLite13 folder found. Stopped before changing your files.'}; foreach($f in @('lite.py','server.py','shared.py','approve.py','privacy.py')){$to=Join-Path $r $f; if((Test-Path -LiteralPath $to) -and (Get-FileHash -LiteralPath $to).Hash -ne (Get-FileHash -LiteralPath (Join-Path $env:BASE ('kit\'+$f))).Hash){throw 'Installed scripts differ. No updates made.'}}" >nul 2>&1
if errorlevel 1 goto :stop
cd /d "%ROOT%" || goto :stop
set "STAGE=runtime"
if exist "uv.whl" goto :check
set "TEMP_WHEEL=%ROOT%\download-%RANDOM%-%RANDOM%.tmp"
if exist "%TEMP_WHEEL%" goto :stop
"%CURL%" -q --proto "=https" --proto-redir "=https" -fsSL --connect-timeout 20 --max-time 420 --retry 1 -o "%TEMP_WHEEL%" "%UV_URL%" >nul 2>&1
if errorlevel 1 goto :stop
"%PS%" -NoLogo -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; if((Get-FileHash -LiteralPath $env:TEMP_WHEEL -Algorithm SHA256).Hash -ne $env:UV_SHA){throw 'Download hash mismatch'}; [IO.File]::Move($env:TEMP_WHEEL,(Join-Path $env:ROOT 'uv.whl'))" >nul 2>&1
if errorlevel 1 goto :stop
:check
"%PS%" -NoLogo -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $p=Join-Path $env:ROOT 'uv.whl'; if((Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash -ne $env:UV_SHA){throw 'uv hash mismatch'}; Add-Type -AssemblyName System.IO.Compression.FileSystem; $z=[IO.Compression.ZipFile]::OpenRead($p); try{$e=$z.GetEntry('uv-0.13.15.data/scripts/uv.exe'); if(!$e){throw 'Missing uv.exe'}; $out=Join-Path $env:ROOT 'uv.exe'; if(Test-Path -LiteralPath $out){$stream=$e.Open(); try{if((Get-FileHash -InputStream $stream -Algorithm SHA256).Hash -ne (Get-FileHash -LiteralPath $out -Algorithm SHA256).Hash){throw 'uv.exe mismatch'}} finally{$stream.Dispose()}}else{[IO.Compression.ZipFileExtensions]::ExtractToFile($e,$out,$false)}} finally{$z.Dispose()}" >nul 2>&1
if errorlevel 1 goto :stop
for %%V in (UV_INDEX UV_INDEX_URL UV_EXTRA_INDEX_URL UV_FIND_LINKS UV_INSECURE_HOST UV_DEFAULT_INDEX UV_NATIVE_TLS UV_PYTHON_INSTALL_MIRROR UV_PYTHON_DOWNLOADS_JSON_URL PYTHONPATH PYTHONHOME VIRTUAL_ENV) do set "%%V="
set "UV_NO_CONFIG=1"
set "UV_NO_PROGRESS=1"
set "UV_NO_PROJECT=1"
set "UV_PYTHON_INSTALL_DIR=%ROOT%\py"
set "UV_PYTHON_BIN_DIR=%ROOT%\bin"
set "UV_CACHE_DIR=%ROOT%\cache"
set "UV_CONCURRENT_DOWNLOADS=6"
set "UV_HTTP_TIMEOUT=240"
set "UV_HTTP_RETRIES=2"
set "UV_LINK_MODE=copy"
"%ROOT%\uv.exe" python install 3.12.16 --no-bin --no-registry >nul 2>&1
if errorlevel 1 goto :stop
if not exist "env" goto :createenv
if not exist "env\Scripts\python.exe" goto :partial
if exist "env\pyvenv.cfg" goto :createenv
:partial
if exist "env.interrupted" goto :stop
ren "env" "env.interrupted" >nul 2>&1
if errorlevel 1 goto :stop
:createenv
if not exist "env" "%ROOT%\uv.exe" venv --python 3.12.16 --managed-python env >nul 2>&1
if errorlevel 1 goto :stop
set "STAGE=dependencies"
echo [2/4] Installing OpenViking with pinned packages.
"%ROOT%\uv.exe" pip install --python "%ROOT%\env\Scripts\python.exe" --only-binary :all: --require-hashes --default-index https://pypi.org/simple -r "%BASE%kit\win.lock" >nul 2>&1
if errorlevel 1 goto :stop
"%ROOT%\env\Scripts\python.exe" -I -B -X utf8 "%BASE%kit\install.py" 2>nul
exit /b %errorlevel%
:components
echo This installer needs Windows PowerShell and curl.exe from Windows 10 2004 or later.
exit /b 2
:arch
echo Windows x64 with a 64-bit command shell is required.
exit /b 2
:args
echo Run the installer without arguments.
exit /b 2
:stop
echo SETUP=failed stage=%STAGE%. Keep the files and check this step locally.
exit /b 1
