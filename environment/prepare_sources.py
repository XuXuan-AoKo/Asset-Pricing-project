"""Verify the three downloaded archives and restore missing published input files."""
import argparse
import csv
import hashlib
from pathlib import Path
from zipfile import ZipFile

PROJECT = Path(__file__).resolve().parents[1]


def sha256(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def prepare(root):
    records = list(csv.DictReader((PROJECT/'environment/original_sha256.csv').read_text().splitlines()))
    for row in records:
        path = root/row['path']
        if path.suffix == '.zip' and sha256(path) != row['sha256']:
            raise ValueError(f'Unexpected archive SHA-256: {path}')
    with ZipFile(root/'original/code/Code.zip') as code, ZipFile(root/'original/panels/AP_Tree_Portfolios.zip') as panels:
        for row in records:
            path = root/row['path']
            if path.suffix == '.zip':
                continue
            if path.exists():
                if sha256(path) != row['sha256']:
                    raise ValueError(f'Existing file differs from the published version: {path}')
                continue
            if row['path'].startswith('original/code/'):
                data = code.read(row['path'].removeprefix('original/code/'))
            else:
                data = panels.read('AP-Tree 3 characteristics/'+path.name)
            if hashlib.sha256(data).hexdigest() != row['sha256']:
                raise ValueError(f'Unexpected member SHA-256: {path}')
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as f:
                f.write(data)
    print(f'{len(records)} author inputs verified.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=PROJECT)
    prepare(parser.parse_args().root)
