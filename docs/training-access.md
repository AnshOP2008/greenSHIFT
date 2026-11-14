# Reproducing scheduled GPU training

Updated 14 November 2026. The current environment can authenticate over SSH and a real scheduled job is executing. Earlier network-denial notes are historical. Never place credentials in source, notebook cells, shell commands, exported logs or documentation; use SSH's interactive password prompt.

Use an isolated random-named project folder on the account's writable separate data filesystem. Copy `ml/`, `scripts/`, and `requirements-training.txt`. Verify filesystem/free space first. Put environment, caches, TMPDIR and TORCH_HOME there. The current host's system Python lacked ensurepip; an isolated environment was bootstrapped with the official https://bootstrap.pypa.io/get-pip.py script inside the project folder, without installing system packages.

For the verified CUDA 12.8 driver environment, the job uses PyTorch2.7.1+cu128 and Torchvision0.22.1+cu128 from the official PyTorch index; exact completed-run versions must be archived with results. Do not blindly install a latest CUDA build on an older driver. Install NumPy, Pillow and scikit-learn inside the isolated environment.

`train-scheduled.sh` requires a Slurm allocation and an explicit scheduler-authorized CUDA assignment. Example resource request:

```bash
sbatch --partition=gpu --gres=mig:10gb:1 --cpus-per-task=2 --mem=8G --time=02:00:00 scripts/train-scheduled.sh
```

Some clusters configure MIG as a custom Slurm GRES and do not populate CUDA_VISIBLE_DEVICES. In that case resolve the assigned capability-device mapping from the cluster configuration/allocation before setting a UUID; never choose an idle-looking device, override a different assignment, or bypass scheduler policy. A resource name alone is insufficient evidence on an arbitrary cluster. Current host allocation/mapping was checked directly.

The script prepares original pinned TrashNet, compares ResNet18 and EfficientNet-B0 using validation only and `--skip-test`, then freezes the validation winner before one final test evaluation. It writes model config/checkpoint, selected validation, epoch histories, training provenance, dependency versions and final metrics. Keep the final test independent of model/threshold choices. Source-distinct stress evaluation runs afterward using the separately licensed manifest; it must not inform selection.

Download only reviewed project artifacts. Public copies must exclude account paths, credentials, databases, caches and source photographs without their license/attribution. Do not claim model or environmental accuracy from prepared scripts or upstream model cards.
