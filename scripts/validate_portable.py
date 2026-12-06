#!/usr/bin/env python3
"""Check portable URLs, source preservation, navigation data, and bookmark logic."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from build_site import ROOT, READERS, output_path

ORIGINALS = {
    'hebrew': Path('/workspace/sites/hebrew-bible-reader'),
    'new-testament': Path('/workspace/sites/koine-new-testament/.sites-checkout'),
    'lxx': Path('/workspace/sites/septuagint-reader/.sites-checkout'),
}
PREFIX = '/bible-readers/'
ORIGIN = 'https://portable-reader.invalid'

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.references = []
    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if value and name in ('href', 'src', 'poster'):
                self.references.append(value)

def require(condition, message):
    if not condition:
        raise ValueError(message)

def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()

def references(path):
    content = path.read_text(encoding='utf-8')
    if path.suffix == '.html':
        parser = Links()
        parser.feed(content)
        return parser.references
    if path.suffix == '.css':
        return [m[1].strip() for m in re.findall(r"url\(\s*([\"']?)(.*?)\1\s*\)", content)]
    if path.suffix in ('.js', '.mjs'):
        imports = [m[1] for m in re.findall(r"\bfrom\s+([\"'])([^\"']+)\1", content)]
        loads = [m[1] for m in re.findall(r"\b(?:getJSON|fetch)\(\s*([\"'`])(.*?)\1", content)]
        return imports + loads
    return []

def check_reference(output, source, reference):
    if reference.startswith(('#', 'data:', 'blob:', 'mailto:', 'tel:')):
        return False
    if '${' in reference:
        require(not reference.startswith('/'), f'Root-relative dynamic URL in {source}: {reference}')
        return False
    parts = urlsplit(reference)
    if parts.scheme or parts.netloc:
        require(parts.scheme in ('', 'http', 'https'), f'Unexpected URL scheme in {source}: {reference}')
        return False
    require(not reference.startswith('/'), f'Root-relative URL in {source}: {reference}')
    base = ORIGIN + PREFIX + source.relative_to(output).as_posix()
    resolved = urlsplit(urljoin(base, reference))
    decoded = unquote(resolved.path)
    require(decoded.startswith(PREFIX), f'Link escapes the collection: {source}: {reference}')
    target = (output / decoded[len(PREFIX):]).resolve()
    require(target == output or output in target.parents, f'Link escapes output: {source}: {reference}')
    if target.is_dir():
        target = target / 'index.html'
    require(target.is_file(), f'Missing local reference in {source.relative_to(output)}: {reference}')
    return True

def compare_snapshot(name, published, expected_commit):
    original = ORIGINALS[name]
    if not (original / '.git').exists() or not shutil.which('git'):
        return {'status': 'not available in this environment'}
    result = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=original,
                            text=True, capture_output=True, check=True)
    if result.stdout.strip() != expected_commit:
        return {'status': 'skipped: original checkout is at a different revision'}
    checked = 0
    for folder in ('data', 'assets', 'licenses'):
        source = original / 'dist' / folder
        original_files = {p.relative_to(source).as_posix(): p for p in source.rglob('*') if p.is_file()}
        runtime_files = {p.relative_to(published / folder).as_posix(): p
                         for p in (published / folder).rglob('*') if p.is_file()}
        require(original_files.keys() == runtime_files.keys(), f'{name}: {folder} file inventory changed')
        for relative, path in original_files.items():
            require(digest(path) == digest(runtime_files[relative]), f'{name}: source data changed: {folder}/{relative}')
            checked += 1
    return {'status': 'passed', 'unchanged_files': checked, 'commit': expected_commit}

def validate(value, report_path=None):
    output = output_path(value)
    require((output / 'index.html').is_file(), 'Build the site before validating it.')
    shared = ROOT / 'shared/bookmark-transfer.mjs'
    require(shared.is_file(), 'The shared bookmark-transfer module is missing.')
    require(shutil.which('node'), 'Node.js is required for JavaScript checks and bookmark tests.')
    snapshots = json.loads((ROOT / 'docs/source-versions.json').read_text())
    result = {'result': 'passed', 'output': str(output.relative_to(ROOT)),
              'readers': {}, 'local_references_checked': 0, 'json_files_checked': 0}
    identities = set()
    for path in output.rglob('*'):
        require(not path.is_symlink(), f'Published output contains symbolic link: {path}')
        if not path.is_file():
            continue
        if path.suffix in ('.html', '.css', '.js', '.mjs'):
            for reference in references(path):
                result['local_references_checked'] += int(check_reference(output, path, reference))
        if path.suffix == '.json':
            json.loads(path.read_text(encoding='utf-8'))
            result['json_files_checked'] += 1
    for name in READERS:
        reader = output / name
        manifest_path = reader / 'manifest.webmanifest'
        manifest = json.loads(manifest_path.read_text())
        manifest_url = ORIGIN + PREFIX + name + '/manifest.webmanifest'
        start = urljoin(manifest_url, manifest.get('start_url', ''))
        scope = urljoin(manifest_url, manifest.get('scope', ''))
        expected = ORIGIN + PREFIX + name + '/'
        require(start == expected and scope == expected, f'{name}: manifest start URL/scope must resolve to its folder')
        # Manifest id is resolved against start_url's ORIGIN, not its folder.
        identity = urljoin(ORIGIN + '/', manifest['id']) if manifest.get('id') else start
        require(identity not in identities, f'{name}: duplicate installed-app identity')
        require(urlsplit(identity).netloc == urlsplit(ORIGIN).netloc, f'{name}: cross-origin app identity')
        identities.add(identity)
        for icon in manifest.get('icons', []):
            result['local_references_checked'] += int(check_reference(output, manifest_path, icon['src']))
        require(digest(reader / 'bookmark-transfer.mjs') == digest(shared), f'{name}: shared bookmark module differs')
        for script in reader.glob('*.js'):
            subprocess.run(['node', '--check', str(script)], check=True, capture_output=True, text=True)
        for script in reader.glob('*.mjs'):
            subprocess.run(['node', '--check', str(script)], check=True, capture_output=True, text=True)
        catalog = json.loads((reader / 'data/catalog.json').read_text())
        chapters = 0
        rows = 0
        expected_files = set()
        for book in catalog['books']:
            require(book['chapters'] == len(book['verseCounts']), f'{name}: chapter metadata differs for {book["id"]}')
            for number in range(1, book['chapters'] + 1):
                relative = f'{book["id"]}/{number}.json'
                expected_files.add(relative)
                chapter = json.loads((reader / 'data/chapters' / relative).read_text())
                require(chapter['book'] == book['id'] and chapter['chapter'] == number,
                        f'{name}: chapter coordinates differ: {relative}')
                verses = chapter['verses']
                require(len(verses) == book['verseCounts'][number - 1], f'{name}: verse count differs: {relative}')
                actual = [str(v['n']) for v in verses]
                declared = [str(n) for n in book.get('verseNumbers', [])[number - 1]] if book.get('verseNumbers') else [str(n) for n in range(1, len(verses) + 1)]
                require(actual == declared, f'{name}: verse labels differ: {relative}')
                require(len(set(actual)) == len(actual), f'{name}: duplicate verse label: {relative}')
                chapters += 1
                rows += len(verses)
        actual_files = {p.relative_to(reader / 'data/chapters').as_posix() for p in (reader / 'data/chapters').rglob('*.json')}
        require(actual_files == expected_files, f'{name}: chapter inventory differs from catalog')
        require(chapters == catalog['totals']['chapters'], f'{name}: total chapter count differs')
        result['readers'][name] = {'books': len(catalog['books']), 'chapters': chapters,
            'reading_rows': rows, 'manifest_identity': identity,
            'original_data_comparison': compare_snapshot(name, reader, snapshots[name]['source_commit'])}
    tests = ROOT / 'scripts/test_bookmarks.mjs'
    require(tests.is_file(), 'scripts/test_bookmarks.mjs is required for bookmark import/export validation.')
    test = subprocess.run(['node', str(tests)], cwd=ROOT, check=True, capture_output=True, text=True)
    result['bookmark_tests'] = test.stdout.strip() or 'passed'
    files = [p for p in output.rglob('*') if p.is_file()]
    result['files'] = len(files)
    result['bytes'] = sum(p.stat().st_size for p in files)
    require(result['bytes'] < 1_000_000_000, 'Published files exceed the conservative 1 GB GitHub Pages budget.')
    if report_path:
        path = Path(report_path)
        if not path.is_absolute():
            path = ROOT / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', default='dist')
    parser.add_argument('--report', help='Optional JSON verification report path.')
    args = parser.parse_args()
    try:
        validate(args.output, args.report)
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as error:
        detail = error.stderr if isinstance(error, subprocess.CalledProcessError) else ''
        parser.exit(1, f'Validation failed: {error}\n{detail or ""}')
