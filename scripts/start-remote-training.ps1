param(
    [Parameter(Mandatory=$true)]
    [ValidatePattern('^[A-Za-z0-9_.-]+@[A-Za-z0-9.-]+$')]
    [string]$Target,
    [Parameter(Mandatory=$true)]
    [ValidatePattern('^MIG-[A-Za-z0-9/-]+$')]
    [string]$MigUuid
)
$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$archivePath = Join-Path $projectRoot 'artifacts\greenshift-source.zip'
& python (Join-Path $PSScriptRoot 'package.py') $archivePath
if ($LASTEXITCODE -ne 0) { throw 'Source packaging failed.' }
$runName = 'run-' + [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss')
$remoteUser = $Target.Split('@')[0]
$remoteDirectory = '/data/' + $remoteUser + '/greenshift-training/' + $runName
Write-Host 'Connecting normally with SSH. Enter credentials only in the SSH password prompt.'
Write-Host 'No password is stored. Inspect and verify any first-connection host-key prompt.'
& ssh $Target "umask 077; test -d /data/$remoteUser && test -w /data/$remoteUser && mkdir -p $remoteDirectory"
if ($LASTEXITCODE -ne 0) { throw 'SSH connection failed. No training started.' }
& scp $archivePath "${Target}:$remoteDirectory/greenshift-source.zip"
if ($LASTEXITCODE -ne 0) { throw 'Source transfer failed. No training started.' }
& ssh -t $Target "cd $remoteDirectory && python3 -m zipfile -e greenshift-source.zip source && cd source/greenshift && bash -n scripts/train-remote.sh && bash scripts/train-remote.sh $MigUuid"
if ($LASTEXITCODE -ne 0) { throw 'Remote job stopped. Inspect its output; no success is assumed.' }
Write-Host "Remote working directory: $remoteDirectory/source/greenshift"
Write-Host 'Download only models/resnet18-transfer and measured evaluation artifacts after reviewing the results.'
