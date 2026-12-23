param([switch]$Installer, [switch]$SkipChecks, [string]$Python = 'python')
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Push-Location $projectRoot
try {
    if (-not $SkipChecks) {
        & npm.cmd ci
        if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
        & npm.cmd run build
        if ($LASTEXITCODE -ne 0) { throw 'Interface build failed.' }
        & $Python -m unittest discover -s tests -v
        if ($LASTEXITCODE -ne 0) { throw 'Tests failed.' }
    }
    & $Python 'scripts/prepare_icon.py'
    if ($LASTEXITCODE -ne 0) { throw 'Windows icon preparation failed.' }
    $buildArguments = @('--noconfirm', '--clean', '--windowed', '--onedir', '--name', 'TMS User Interface', '--icon', 'build/tms.ico', '--add-data', 'web;web')
    if (Test-Path -LiteralPath 'release-feed.json') { $buildArguments += @('--add-data', 'release-feed.json;.') }
    & $Python -m PyInstaller @buildArguments launch.pyw
    if ($LASTEXITCODE -ne 0) { throw 'Windows packaging failed.' }
    # Ship operator guidance only; source history and development records stay in GitHub.
    Copy-Item -LiteralPath 'docs/OPERATOR_GUIDE.md' -Destination 'dist/TMS User Interface/README.md' -Force
    Copy-Item -LiteralPath 'build/tms.ico' -Destination 'dist/TMS User Interface/tms-automation.ico' -Force
    $appVersion = (& $Python -c 'from tms import __version__; print(__version__)').Trim()
    & $Python 'scripts/package_zip.py' $appVersion
    if ($LASTEXITCODE -ne 0) { throw 'Portable ZIP creation failed.' }
    if ($Installer) {
        $compiler = Get-Command ISCC.exe -ErrorAction SilentlyContinue
        $compilerPath = if ($compiler) { $compiler.Source } else { Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6/ISCC.exe' }
        if (-not (Test-Path -LiteralPath $compilerPath)) { throw 'Install Inno Setup 6 to build the optional installer.' }
        & $compilerPath "/DAppVersion=$appVersion" 'packaging/windows.iss'
        if ($LASTEXITCODE -ne 0) { throw 'Installer build failed.' }
    }
} finally { Pop-Location }
