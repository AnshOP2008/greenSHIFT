# Compute and access record

Updated 14 November 2026. Earlier executor network blocks were historical and are no longer current: this session authenticated with normal SSH, verified the separate data volume, prepared the original dataset and obtained a Slurm GPU allocation.

All newly created server folders use a random neutral identifier under the existing account's data directory. Environments, pip/model caches, temporary files, dataset and checkpoints are on that volume, not the essentially full root filesystem. No unrelated files, running research jobs, MIG configuration or system software are changed. Credentials and account paths must remain outside shared source and public artifacts. The temporary project public key was removed after key authentication proved unavailable; interactive SSH authentication is used.

The 20 GiB queue had a long scheduled delay. The unique 10 GiB MIG resource was allocated through Slurm; its configuration maps the scheduler's 10 GiB resource to the corresponding NVIDIA capability device. CUDA was verified inside that allocation: PyTorch 2.7.1+cu128 and H100 PCIe MIG 1g.10gb. It is not selected merely because it appears idle. The trainer reserves 1 GiB free memory, uses at most half the device memory, and reduces batch size to eight for allocation budgets below 5 GiB. CPU threads are limited to two. These controls limit impact but do not prove zero interference on shared hardware.

Local inference uses a separate CPU-only PyTorch/Torchvision environment with two compute threads. Heavy CPU training is not performed; user apps are not closed. Browser QA uses an isolated temporary SQLite database. Source archives exclude environments, databases, caches, private access settings and bytecode (which can embed account paths).

A queued/running job is not a completed result. Verify actual checkpoint, history, final evaluation and reproducible provenance before claiming success. Deployment and submission remain unauthorized.
