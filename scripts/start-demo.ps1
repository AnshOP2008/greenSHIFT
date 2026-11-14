$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
Set-Location -LiteralPath $root
$env:OMP_NUM_THREADS = '2'
$env:MKL_NUM_THREADS = '2'
$env:OPENBLAS_NUM_THREADS = '2'
$env:CUDA_VISIBLE_DEVICES = '-1'
if (-not $env:GREENSHIFT_ADMIN_TOKEN) {
    $tokenBytes = New-Object byte[] 24
    $tokenGenerator = [Security.Cryptography.RandomNumberGenerator]::Create()
    $tokenGenerator.GetBytes($tokenBytes)
    $tokenGenerator.Dispose()
    $env:GREENSHIFT_ADMIN_TOKEN = [BitConverter]::ToString($tokenBytes).Replace('-', '')
}
Write-Host 'Local moderator desk: /moderate.html. Use this session-only credential:'
Write-Host $env:GREENSHIFT_ADMIN_TOKEN
$python = Join-Path $root '.venv-ml/Scripts/python.exe'
$bundle = Join-Path $root 'models/greenshift-selected'
if ((Test-Path -LiteralPath $python) -and (Test-Path -LiteralPath (Join-Path $bundle 'best_model.pt'))) {
    $env:GREENSHIFT_MODEL_PATH = $bundle
    $env:GREENSHIFT_ENABLE_ML = '1'
    & $python (Join-Path $root 'server.py')
} else {
    $env:GREENSHIFT_ENABLE_ML = '0'
    Write-Host 'No trained inference bundle/environment found; manual guidance is available.'
    & python (Join-Path $root 'server.py')
}
