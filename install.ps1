# Installs ebook-processor from this copy of the repository, on Windows. It can be run again at any time: it then
# brings the installation up to date with this copy.
#
#   powershell -ExecutionPolicy Bypass -File install.ps1
#
# It finds a Python of 3.10 or later, makes its own environment in %LOCALAPPDATA%\ebook-processor\venv, installs the
# tool there, and puts the command ebook-processor in %LOCALAPPDATA%\ebook-processor\bin, a folder it adds to your
# own PATH. Removing %LOCALAPPDATA%\ebook-processor removes the installation, not your library.
# Errors of the programs it starts are judged by their exit status: a warning on their error output is no failure.

$repo = Split-Path -Parent $MyInvocation.MyCommand.Path
$root = Join-Path $env:LOCALAPPDATA "ebook-processor"
$venv = Join-Path $root "venv"
$bin = Join-Path $root "bin"

function Test-Python([string[]] $command) {
    try {
        & $command[0] @($command | Select-Object -Skip 1) -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" 2>$null
        return $LASTEXITCODE -eq 0
    } catch {
        return $false
    }
}

$python = $null
foreach ($candidate in @(@("py", "-3.13"), @("py", "-3.12"), @("py", "-3.11"), @("py", "-3.10"), @("python"))) {
    if (Test-Python $candidate) { $python = [string[]] $candidate; break }
}
if ($null -eq $python) {
    Write-Host "ebook-processor needs Python 3.10 or later, and none was found."
    Write-Host "Install it from python.org (tick 'Add python.exe to PATH'), then run this script again."
    exit 1
}

$venvPython = Join-Path $venv "Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    Write-Host "Making the environment $venv ..."
    New-Item -ItemType Directory -Force -Path $root | Out-Null
    & $python[0] @($python | Select-Object -Skip 1) -m venv $venv
    if ($LASTEXITCODE -ne 0) { Write-Host "The environment could not be made."; exit 1 }
}

Write-Host "Installing ebook-processor from $repo ..."
& $venvPython -m pip install --quiet --disable-pip-version-check -e $repo
if ($LASTEXITCODE -ne 0) { Write-Host "The installation failed."; exit 1 }

New-Item -ItemType Directory -Force -Path $bin | Out-Null
$command = Join-Path $bin "ebook-processor.cmd"
Set-Content -Path $command -Encoding ascii -Value "@`"$(Join-Path $venv 'Scripts\ebook-processor.exe')`" %*"

$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
if (-not (($userPath -split ";") -contains $bin)) {
    [Environment]::SetEnvironmentVariable("Path", (($userPath, $bin) | Where-Object { $_ }) -join ";", "User")
    Write-Host ""
    Write-Host "The folder $bin was added to your PATH. Open a new terminal to use the command ebook-processor."
    Write-Host ""
}

& $command --version
