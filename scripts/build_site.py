#!/usr/bin/env python3
"""Assemble the three static readers without a package manager or text rebuild."""
import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
READERS = ('hebrew', 'new-testament', 'lxx')
IGNORED = shutil.ignore_patterns('.git', '.openai', '.DS_Store', '.env', '.env.*',
    'node_modules', '__pycache__', '*.pyc', '*.log', 'mobile-qa.html', 'qa-*.html', '*-qa.html')

def output_path(value):
    requested = Path(value)
    if not requested.is_absolute():
        requested = ROOT / requested
    allowed = ROOT / 'dist'
    if allowed.is_symlink():
        raise ValueError('The generated dist directory must not be a symbolic link.')
    output = requested.resolve()
    if output != allowed and allowed not in output.parents:
        raise ValueError('--output must be dist or a subdirectory of dist; source directories are protected.')
    current = requested
    while current != ROOT and current != current.parent:
        if current.is_symlink():
            raise ValueError('The output path must not contain symbolic links.')
        current = current.parent
    return output

def reject_symlinks(source):
    for path in source.rglob('*'):
        if path.is_symlink():
            raise ValueError(f'Runtime source contains an unsupported symbolic link: {path}')

def build(value):
    output = output_path(value)
    landing = ROOT / 'landing'
    shared = ROOT / 'shared/bookmark-transfer.mjs'
    if not (landing / 'index.html').is_file():
        raise FileNotFoundError('landing/index.html is required before building.')
    if not shared.is_file():
        raise FileNotFoundError('shared/bookmark-transfer.mjs is required before building.')
    sources = {name: ROOT / 'apps' / name / 'dist' for name in READERS}
    for name, source in sources.items():
        for required in ('index.html', 'app.js', 'styles.css', 'morphology.mjs',
                         'manifest.webmanifest', 'data/catalog.json'):
            if not (source / required).is_file():
                raise FileNotFoundError(f'{name}: missing {required}')
        reject_symlinks(source)
    reject_symlinks(landing)
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    shutil.copytree(landing, output, dirs_exist_ok=True, ignore=IGNORED)
    for name, source in sources.items():
        shutil.copytree(source, output / name, ignore=IGNORED)
        shutil.copy2(shared, output / name / 'bookmark-transfer.mjs')
    (output / '.nojekyll').touch()
    files = [p for p in output.rglob('*') if p.is_file()]
    result = {'output': str(output.relative_to(ROOT)), 'readers': list(READERS),
              'files': len(files), 'bytes': sum(p.stat().st_size for p in files)}
    print(json.dumps(result, indent=2))
    return result

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', default='dist', help='Generated directory inside dist (default: dist).')
    args = parser.parse_args()
    try:
        build(args.output)
    except (ValueError, OSError) as error:
        parser.exit(1, f'Build failed: {error}\n')
