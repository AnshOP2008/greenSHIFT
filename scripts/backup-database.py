"""Create a consistent SQLite backup without stopping the local app.

Backups contain private reports/images/session records. Never publish them.
"""
import argparse
from contextlib import closing
import hashlib
from pathlib import Path
import sqlite3


def backup(source, destination):
    source=Path(source).resolve(strict=True)
    destination=Path(destination).resolve()
    if source==destination:
        raise ValueError('Backup destination must differ from source')
    destination.parent.mkdir(parents=True,exist_ok=True)
    # Exclusive creation prevents accidentally overwriting a previous backup.
    with destination.open('xb'):
        pass
    destination.chmod(0o600)
    with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)) as current:
        with closing(sqlite3.connect(destination)) as target:
            current.backup(target)
            if target.execute('PRAGMA integrity_check').fetchone()[0]!='ok':
                raise RuntimeError('Backup integrity verification failed')
    digest=hashlib.sha256()
    with destination.open('rb') as file:
        for block in iter(lambda:file.read(1024*1024),b''):digest.update(block)
    return digest.hexdigest()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',required=True)
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    print('Verified private backup SHA256:',backup(args.source,args.output))
