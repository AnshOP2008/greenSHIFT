#!/usr/bin/env bash
# Run inside the extracted source tree on an already-authorized GPU machine.
set -euo pipefail
umask 077
export OMP_NUM_THREADS=2
export MKL_NUM_THREADS=2
export OPENBLAS_NUM_THREADS=2
export PYTHONUNBUFFERED=1
python3 - <<'PY'
import os, pathlib, shutil
path = pathlib.Path.cwd().resolve()
if not path.is_relative_to('/data') or os.stat(path).st_dev == os.stat('/').st_dev:
    raise SystemExit('Training must run on the separate /data filesystem, not the full root partition.')
free = shutil.disk_usage(path).free
if free < 20 * 1024**3:
    raise SystemExit('At least 20 GiB free storage is required before installation.')
print('Verified separate data volume, free GiB:', round(free / 1024**3, 1))
PY
requested_mig="${1:-}"
if [[ -n "${CUDA_VISIBLE_DEVICES:-}" && "$CUDA_VISIBLE_DEVICES" != "-1" && -n "$requested_mig" && "$CUDA_VISIBLE_DEVICES" != "$requested_mig" ]]; then
  echo 'Existing CUDA assignment differs from requested MIG device. Refusing to override it.'
  exit 2
fi
if [[ "${CUDA_VISIBLE_DEVICES:-}" == "-1" ]]; then
  if [[ -n "${SLURM_JOB_ID:-}${PBS_JOBID:-}${LSB_JOBID:-}" ]]; then
    echo 'CUDA is disabled inside a scheduler job. Obtain the correct GPU allocation first.'
    exit 2
  fi
  export CUDA_VISIBLE_DEVICES="$requested_mig"
else
  export CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES:-$requested_mig}"
fi
if [[ ! "$CUDA_VISIBLE_DEVICES" =~ ^MIG-[A-Za-z0-9/-]+$ ]]; then
  echo 'Pass one assigned MIG UUID from nvidia-smi -L. No device is chosen implicitly.'
  exit 2
fi
mkdir -p .runtime/tmp .runtime/pip-cache .runtime/xdg-cache
export TMPDIR="$PWD/.runtime/tmp"
export PIP_CACHE_DIR="$PWD/.runtime/pip-cache"
export XDG_CACHE_HOME="$PWD/.runtime/xdg-cache"
export TORCH_HOME="$PWD/models/imagenet-cache"
command -v nvidia-smi >/dev/null || { echo 'No NVIDIA runtime detected; GPU training has not started.'; exit 2; }
nvidia-smi -L
python3 - <<'PY'
import os, subprocess
uuid = os.environ['CUDA_VISIBLE_DEVICES']
devices = subprocess.check_output(['nvidia-smi', '-L'], text=True)
if f'UUID: {uuid})' not in devices:
    raise SystemExit('Requested MIG UUID was not found. No training started.')
print('Selected explicit MIG device:', uuid)
PY
python3 -m venv .venv-training
.venv-training/bin/python -m pip install -r requirements-training.txt
.venv-training/bin/python -c "import torch; assert torch.cuda.is_available(), 'CUDA unavailable: refusing an unexpected CPU training job'"
.venv-training/bin/python ml/prepare_trashnet.py --output data/trashnet --seed 42
.venv-training/bin/python ml/train_transfer.py data/trashnet/manifest.csv --output models/resnet18-transfer --device cuda --epochs 15 --head-epochs 2 --patience 4 --seed 42
.venv-training/bin/python -m pip freeze > models/resnet18-transfer/dependencies.txt
echo 'Training process exited successfully. Review measured results in models/resnet18-transfer before making performance claims.'
