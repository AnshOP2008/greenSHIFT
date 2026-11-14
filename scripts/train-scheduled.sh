#!/usr/bin/env bash
# Submit with sbatch --gres=mig:20gb:1 --cpus-per-task=2 --mem=8G --time=02:00:00 scripts/train-scheduled.sh
set -euo pipefail
umask 077
test -n "${SLURM_JOB_ID:-}" || { echo 'Requires a scheduler allocation'; exit 2; }
test -n "${CUDA_VISIBLE_DEVICES:-}" && test "$CUDA_VISIBLE_DEVICES" != -1 || { echo 'Scheduler did not assign CUDA'; exit 2; }
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONUNBUFFERED=1
export TMPDIR="$PWD/.runtime/tmp" PIP_CACHE_DIR="$PWD/.runtime/cache" XDG_CACHE_HOME="$PWD/.runtime/cache" TORCH_HOME="$PWD/.runtime/torch"
mkdir -p "$TMPDIR" "$TORCH_HOME"
PY=.venv-training/bin/python
"$PY" - <<'PY'
import os, pathlib, shutil, torch
p = pathlib.Path.cwd().resolve()
assert p.is_relative_to('/data') and os.stat(p).st_dev != os.stat('/').st_dev
assert shutil.disk_usage(p).free > 20 * 1024**3
assert torch.cuda.is_available(), 'No CUDA allocation; refusing CPU fallback'
print('Scheduler CUDA:', torch.cuda.get_device_name(), flush=True)
PY
"$PY" ml/prepare_trashnet.py --output data/trashnet --seed 42
for architecture in resnet18 efficientnet_b0; do
  "$PY" ml/train_transfer.py data/trashnet/manifest.csv --output "models/$architecture" --architecture "$architecture" --skip-test --device cuda --epochs 15 --head-epochs 2 --patience 4 --seed 42
done
"$PY" ml/evaluate_transfer.py data/trashnet/manifest.csv --candidates models/resnet18 models/efficientnet_b0 --output models/final-evaluation --device cuda
"$PY" -m pip freeze > models/dependencies.txt
echo 'Completed validation comparison and frozen test evaluation; review artifacts.'
