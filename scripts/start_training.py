"""User-run training launcher. Does not expose a remote command/control service."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', help='Existing SSH login, user@server')
    parser.add_argument('--mig', help='Assigned MIG UUID from nvidia-smi -L')
    args = parser.parse_args()
    target = args.target or input('SSH login (user@server): ').strip()
    mig = args.mig or input('Assigned MIG UUID: ').strip()
    if not re.fullmatch(r'[A-Za-z0-9_.-]+@[A-Za-z0-9.-]+', target):
        parser.error('Use an SSH login in user@server format.')
    if not re.fullmatch(r'MIG-[A-Za-z0-9/-]+', mig):
        parser.error('Supply an actual MIG UUID.')
    if sys.platform != 'win32':
        parser.error('Run this launcher from your local Windows terminal.')
    shell = shutil.which('powershell.exe') or shutil.which('pwsh.exe')
    if not shell:
        parser.error('PowerShell was not found.')
    script = Path(__file__).resolve().with_name('start-remote-training.ps1')
    print('Starting the prepared training job. Enter passwords only in SSH prompts.', flush=True)
    print('No password is captured or stored; no remote control service is opened.', flush=True)
    # Inherit the user's terminal for ordinary SSH authentication and job output.
    result = subprocess.run([shell, '-NoProfile', '-File', str(script), '-Target', target, '-MigUuid', mig], cwd=script.parent.parent)
    return result.returncode


if __name__ == '__main__':
    raise SystemExit(main())
