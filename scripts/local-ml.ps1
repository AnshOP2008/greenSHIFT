# Conservative optional CPU inference session. No weights are downloaded here.
$availableGB = & node -e "console.log(require('node:os').freemem()/1073741824)"
if ($LASTEXITCODE -ne 0 -or [double]$availableGB -lt 8) {
    Write-Error 'CPU model startup paused: leave at least 8 GB free before loading optional ML. Core app still runs with python server.py.'
    exit 1
}
$env:OMP_NUM_THREADS = '2'
$env:MKL_NUM_THREADS = '2'
$env:OPENBLAS_NUM_THREADS = '2'
$env:GREENSHIFT_ENABLE_ML = '1'
$env:CUDA_VISIBLE_DEVICES = '-1'
$modelPython = Join-Path $PSScriptRoot '..\.venv-ml\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $modelPython)) {
    Write-Error 'Optional model environment is missing. Follow docs/model-card.md first.'
    exit 1
}
& $modelPython (Join-Path $PSScriptRoot '..\server.py')
