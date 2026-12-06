#!/usr/bin/env python3
"""Fetch and extract only the pinned current official Brenton English archive.

An already retained archive is reused after checking its SHA-256. If the official
download changes, stop rather than silently building a different edition.
"""
from __future__ import annotations
import hashlib
import json
import urllib.request
import zipfile
from pathlib import PurePosixPath

from english_build import ROOT, RAW, SOURCE_URL, SOURCE_SHA256


def main():
    ROOT.mkdir(parents=True,exist_ok=True)
    archive=ROOT/'eng-Brenton-current_usfm.zip'
    downloaded=False
    if archive.exists():
        payload=archive.read_bytes()
    else:
        request=urllib.request.Request(SOURCE_URL,headers={'User-Agent':'Septuaginta source reproduction/1.0'})
        with urllib.request.urlopen(request,timeout=45) as response:
            payload=response.read()
        downloaded=True
    actual=hashlib.sha256(payload).hexdigest()
    if actual!=SOURCE_SHA256:
        raise SystemExit(f'Brenton archive hash mismatch: expected {SOURCE_SHA256}, received {actual}. No source files were extracted or replaced. Restore the retained pinned archive; this script does not accept a newer edition automatically.')
    if downloaded:
        temporary=archive.with_suffix('.zip.download')
        temporary.write_bytes(payload)
        temporary.replace(archive)
    with zipfile.ZipFile(archive) as pinned:
        names=pinned.namelist()
        if any(PurePosixPath(name).name!=name or name in {'.','..'} for name in names):
            raise SystemExit('Unexpected archive paths; no source files were extracted.')
        expected={name for name in names if name.endswith('.usfm')}
        assert len(expected)==59, 'Expected 52 scripture files and 7 ancillary USFM files.'
        assert not any('-NEH' in name for name in expected), 'The current source has no standalone Nehemiah.'
        RAW.mkdir(parents=True,exist_ok=True)
        extras={path.name for path in RAW.glob('*.usfm')}-expected
        if extras:
            raise SystemExit('Raw directory contains USFM outside the pinned current edition: '+', '.join(sorted(extras))+'. Move those alternate files outside raw/ and run again.')
        for name in names:
            (RAW/name).write_bytes(pinned.read(name))
    manifest={'sourceUrl':SOURCE_URL,'archive':archive.name,'sha256':actual,
              'scriptureBooks':52,'ancillaryUsfmFiles':7,'usfmFiles':len(expected),
              'otherFiles':sorted(set(names)-expected),'historicalAlternateRequired':False}
    (ROOT/'fetch-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({**manifest,'downloaded':downloaded},indent=2))


if __name__=='__main__':main()
