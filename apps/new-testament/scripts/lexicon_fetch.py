"""Fetch hash-pinned lexical source snapshots for lexicon_build.py."""
from pathlib import Path
import urllib.request,json,hashlib,concurrent.futures
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'data-work/lexicon';WORK.mkdir(parents=True,exist_ok=True)
manifest=json.loads((ROOT/'scripts/lexicon_sources.json').read_text())
def fetch(item):
 path=WORK/item['file']
 if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256']:return item['file']+' (cached)'
 raw=urllib.request.urlopen(item['url'],timeout=45).read()
 if hashlib.sha256(raw).hexdigest()!=item['sha256']:raise RuntimeError('Source hash mismatch: '+item['file'])
 path.write_bytes(raw);return item['file']
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for status in pool.map(fetch,manifest):print(status)
