"""Fetch pinned, freely licensed Greek dictionary sources and verify SHA-256.

Download caches are large and are not application assets. The checked-in source
manifest pins repository commits, exact URLs, and expected hashes.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib,json,urllib.request

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'data-work/lexicon'

def fetch(record):
    path=WORK/record['file'];path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()==record['sha256']:
        return record['file']+' cached'
    request=urllib.request.Request(record['url'],headers={'User-Agent':'SeptuagintReader-source-builder'})
    with urllib.request.urlopen(request,timeout=120) as response:data=response.read()
    digest=hashlib.sha256(data).hexdigest()
    if digest!=record['sha256']:raise RuntimeError('Source checksum mismatch: '+record['file'])
    path.write_bytes(data)
    return record['file']+' fetched'

if __name__=='__main__':
    records=json.loads((ROOT/'scripts/lexicon_sources.json').read_text())
    with ThreadPoolExecutor(max_workers=4) as pool:
        for message in pool.map(fetch,records):print(message,flush=True)
