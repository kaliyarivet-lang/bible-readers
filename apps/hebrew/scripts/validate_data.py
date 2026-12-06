"""Concrete corpus checks: completeness, preservation, lexical links and shifts."""
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'dist' / 'data'

def read(path):
    return json.loads(path.read_text())

catalog = read(DATA / 'catalog.json')
assert len(catalog['books']) == 39
assert sum(b['chapters'] for b in catalog['books']) == 929
assert sum(sum(b['verseCounts']) for b in catalog['books']) == 23206
lexicon = {}
for file in (DATA / 'lexicon').glob('*.json'):
    lexicon.update(read(file))
counts = {'verses': 0, 'words': 0, 'analyzed': 0, 'qatan': 0, 'hataf': 0}
for book in catalog['books']:
    source = read(ROOT / 'data-work' / 'sefaria' / 'tokenized' / (book['name'].replace(' ', '_') + '.json'))
    for ci, expected_verses in enumerate(source['chapters'], 1):
        chapter = read(DATA / 'chapters' / book['id'] / (str(ci) + '.json'))
        assert len(chapter['verses']) == len(expected_verses) == book['verseCounts'][ci-1]
        for verse, expected in zip(chapter['verses'], expected_verses):
            assert [(t['t'], t['kind']) for t in verse['tokens']] == [(t['t'], t['kind']) for t in expected['tokens']], (book['name'], ci, verse['n'], 'Hebrew changed')
            assert verse['english']['text'].strip()
            assert verse['english']['refs']
            counts['verses'] += 1
            for token in verse['tokens']:
                counts['qatan'] += token['t'].count('\u05c7')
                counts['hataf'] += token['t'].count('\u05b3')
                if token['kind'] != 'word':
                    continue
                counts['words'] += 1
                if token['a']:
                    counts['analyzed'] += 1
                for analysis in token['a']:
                    assert analysis.get('morph')
                    key = analysis['strong'] or analysis['lemma'].split('/')[0]
                    assert key in lexicon, (book['name'], ci, verse['n'], key)

def verse(book, chapter, number):
    return read(DATA / 'chapters' / book / (str(chapter) + '.json'))['verses'][number-1]

assert verse('genesis', 1, 1)['english']['text'] == 'In the beginning God created the heaven and the earth.'
assert [r['verse'] for r in verse('exodus', 20, 13)['english']['refs']] == [13, 14, 15, 16]
assert [r['verse'] for r in verse('deuteronomy', 5, 17)['english']['refs']] == [17, 18, 19, 20]
assert verse('psalms', 51, 1)['english']['heading']
assert verse('psalms', 51, 2)['english']['refs'][0]['verse'] == 0
assert verse('joel', 3, 1)['english']['refs'][0] == {'book': 'Joel', 'chapter': 2, 'verse': 28}
assert verse('malachi', 3, 24)['english']['refs'][0] == {'book': 'Malachi', 'chapter': 4, 'verse': 6}
assert all(t['a'] for t in verse('numbers', 26, 1)['tokens'] if t['kind'] == 'word')
assert lexicon['H1254 a']['root'] == 'ברא'
assert lexicon['H1254 a']['bdbGloss'] == 'shape; create'
assert lexicon['H7225']['root'] == 'ראשׁ'
assert lexicon['H430']['rootStatus'] == 'proposed lexical etymology'
assert any(n.get('kind') == 'source-note' for n in verse('joshua', 21, 36)['notes'])
assert any(n.get('kind') == 'source-note' for n in verse('joshua', 21, 37)['notes'])
assert next(t for t in verse('joshua', 21, 38)['tokens'] if t['kind'] == 'word')['a'][0]['id'] == '06Xd5'
assert counts['verses'] == 23206
assert counts['words'] == 305452
assert counts['qatan'] == 7433
assert counts['hataf'] == 620
assert counts['analyzed'] == catalog['totals']['analyzedWords']
print('Corpus validation passed:', json.dumps(counts))
