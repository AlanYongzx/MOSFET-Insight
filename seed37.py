"""Import the SHA-256 matched regression corpus into a separate library."""
import csv
import hashlib
import os
from pathlib import Path


def main():
    directory = Path(os.environ['MOS_PDFS']).resolve(strict=True)
    target = Path(os.environ['MOS_DATA']).resolve()
    if target == Path('data37').resolve() or (target.exists() and any(target.iterdir())):
        raise ValueError('Choose an empty regression library, separate from data37.')
    with open('audit/validation37.csv', encoding='utf-8-sig', newline='') as stream:
        wanted = {r['SHA256'] for r in csv.DictReader(stream)}
    if len(wanted) != 232:
        raise ValueError('Expected 232 distinct SHA-256 hashes')
    matched = {}
    for p in directory.rglob('*'):
        if p.is_file() and p.suffix.lower() == '.pdf':
            key = hashlib.sha256(p.read_bytes()).hexdigest()
            if key in wanted:
                matched[key] = p
    if missing := wanted - matched.keys():
        raise ValueError(f'{len(missing)} PDFs missing, including {sorted(missing)[:3]}')
    from app import ingest
    for key, path in matched.items():
        doc, _ = ingest(path.read_bytes(), path.name)
        if doc['id'] != key:
            raise RuntimeError(f'File changed during import: {path.name}')
    print(f'Imported {len(matched)} matched PDFs')


if __name__ == '__main__':
    main()
