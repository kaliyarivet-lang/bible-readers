#!/usr/bin/env python3
"""Fetch pinned public-domain Greek and open morphological source inputs.

The eBible mirror has a rolling URL. Its recorded SHA-256 must match; a future
edition change fails clearly instead of silently changing the reader's text.
"""
import hashlib
import json
import subprocess
import urllib.request
import zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'data-work/greek'
SOURCES=json.loads((ROOT/'scripts/greek_sources.json').read_text())

def archive(spec):
    path=WORK/spec['filename']
    if not path.exists():
        request=urllib.request.Request(spec['url'],headers={'User-Agent':'SeptuagintReader-source-builder/1.0'})
        with urllib.request.urlopen(request,timeout=60) as response:path.write_bytes(response.read())
    actual=hashlib.sha256(path.read_bytes()).hexdigest()
    if actual!=spec['sha256']:
        raise RuntimeError(f'{path.name}: source archive hash changed; expected {spec["sha256"]}, got {actual}. Restore the recorded source snapshot before rebuilding.')
    return path

def main():
    WORK.mkdir(parents=True,exist_ok=True)
    greek=archive(SOURCES['greek']);out=WORK/'brenton-usfm';out.mkdir(exist_ok=True)
    with zipfile.ZipFile(greek) as z:
        for name in z.namelist():
            if name.endswith('.usfm') or Path(name).name=='copr.htm':
                (out/Path(name).name).write_bytes(z.read(name))
    nt=archive(SOURCES['morphgnt']);out=WORK/'morphgnt';out.mkdir(exist_ok=True)
    with zipfile.ZipFile(nt) as z:
        for name in z.namelist():
            if name.endswith('-morphgnt.txt') or Path(name).name=='README.md':
                (out/Path(name).name).write_bytes(z.read(name))
    spec=SOURCES['morpheusArchive'];repo=WORK/'lxx-morph'
    if not repo.exists():subprocess.run(['git','clone','--no-checkout',spec['url'],str(repo)],check=True)
    subprocess.run(['git','-C',str(repo),'checkout','--detach',spec['commit']],check=True)
    assert subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()==spec['commit']
    licensefile=WORK/'morpheus-readme.txt'
    if not licensefile.exists():
        with urllib.request.urlopen('https://raw.githubusercontent.com/PerseusDL/morpheus/master/README.md',timeout=30) as r:
            licensefile.write_bytes(r.read())
    print('Pinned Brenton Greek, MorphGNT and raw Morpheus inputs are ready.')

if __name__=='__main__':main()
