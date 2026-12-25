# One-time setup: the image-model environment and the trained checkpoint. The core app needs only Python.
# Run from the repository root:  powershell -ExecutionPolicy Bypass -File scripts/setup.ps1
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
Set-Location -LiteralPath $root

# Python 3.12 or 3.13, whichever the launcher has.
$version = @('3.12', '3.13') | Where-Object { (py -0) -match [regex]::Escape($_) } | Select-Object -First 1
if (-not $version) { throw 'Install Python 3.12 or 3.13 from python.org first.' }

$python = Join-Path $root '.venv-ml/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    Write-Host 'Creating the model environment (.venv-ml)...'
    py "-$version" -m venv .venv-ml
}
& $python -m pip install -r requirements-inference.txt --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple
if ($LASTEXITCODE -ne 0) { throw 'Installing the model packages failed.' }

if (-not (Test-Path -LiteralPath 'models/greenshift-selected/best_model.pt')) {
    Write-Host 'Downloading the trained models (143 MB)...'
    $tmp = Join-Path $root '.runtime/setup'
    New-Item -ItemType Directory -Force $tmp | Out-Null
    try {
        $zip = Join-Path $tmp 'bundle.zip'
        Invoke-WebRequest -UseBasicParsing -OutFile $zip 'https://github.com/AnshOP2008/greenSHIFT/releases/download/review-v1/greenshift-submission-bundle.zip'
        $expected = '0fbb73223ed93db2d12ca92cc51725b8caff9e79eaf49332d60e035776a0d307'
        if ((Get-FileHash $zip -Algorithm SHA256).Hash -ne $expected) { throw 'The download is damaged; run setup again.' }
        Expand-Archive $zip $tmp -Force
        New-Item -ItemType Directory -Force 'models' | Out-Null
        Copy-Item (Join-Path $tmp 'greenshift/models/*') 'models' -Recurse -Force
    } finally { Remove-Item $tmp -Recurse -Force }
}
Write-Host 'Done. Start the app with: powershell -ExecutionPolicy Bypass -File scripts/start-demo.ps1'
