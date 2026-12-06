"""Fetch the exact upstream morphology/lexicon snapshot used by this reader."""
from pathlib import Path
import concurrent.futures
import hashlib
import json
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data-work' / 'morphology'
OUT.mkdir(parents=True, exist_ok=True)
MANIFEST = json.loads((ROOT / 'scripts' / 'morphology_sources.json').read_text())
(OUT / 'books.json').write_text(json.dumps(MANIFEST['books'], ensure_ascii=False))

def fetch(item):
    name, metadata = item
    target = OUT / name
    if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == metadata['sha256']:
        return name + ': verified existing'
    data = urllib.request.urlopen(metadata['url'], timeout=90).read()
    if hashlib.sha256(data).hexdigest() != metadata['sha256']:
        raise ValueError('Source snapshot checksum mismatch: ' + name)
    target.write_bytes(data)
    return name + ': downloaded and verified'

with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
    for message in executor.map(fetch, MANIFEST['files'].items()):
        print(message, flush=True)
