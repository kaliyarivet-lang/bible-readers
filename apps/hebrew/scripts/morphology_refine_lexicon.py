"""Refresh BDB head glosses and qualify etymological roots, without corpus edits."""
from pathlib import Path
import collections
import json
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'data-work' / 'morphology'
NS = '{http://openscriptures.github.com/morphhb/namespace}'
def text(el):
    return re.sub(r'\s+', ' ', ''.join(el.itertext())).strip() if el is not None else ''
def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')))

bdb = {e.get('id'): e for e in ET.parse(BASE/'BrownDriverBriggs.xml').getroot().iter(NS+'entry')}
index = {e.get('id'): e for e in ET.parse(BASE/'LexicalIndex.xml').getroot().iter(NS+'entry')}
lexicon = json.loads((BASE/'lexicon.json').read_text())
changed = qualified = 0
for entry in lexicon.values():
    head = bdb.get(entry.get('bdbId'))
    definitions = []
    if head is not None:
        for child in head:
            if child.tag in (NS+'sense', NS+'entry', NS+'status'):
                break
            if definitions and child.tag != NS+'def':
                break
            if child.tag == NS+'def' and text(child) and text(child) not in definitions:
                definitions.append(text(child))
    if definitions:
        gloss = '; '.join(definitions)
        if gloss != entry.get('bdbGloss'):
            entry['bdbGloss'] = gloss
            changed += 1
    root_id = entry.get('rootLexicalId')
    root = index.get(root_id)
    if root is not None and not text(root.find(NS+'pos')):
        entry['rootStatus'] = 'proposed lexical etymology'
        entry['rootNote'] = 'This is an etymological family in the lexicon. Its historical root may be uncertain.'
        qualified += 1
    if root_id in ('aao', 'arm'):
        entry['rootStatus'] = 'proposed lexical etymology'
        entry['rootNote'] = 'BDB treats this etymology as doubtful; the three-letter form is a proposal, not a secure root assignment.'
dump(BASE/'lexicon.json', lexicon)
shards = collections.defaultdict(dict)
for key, entry in lexicon.items():
    match = re.search(r'\d+',key)
    shards[int(match[0])//200 if match else 0][key] = entry
for bucket, entries in shards.items():
    dump(ROOT/'dist/data/lexicon'/(str(bucket)+'.json'), entries)
print(json.dumps({'headGlossesExpanded':changed,'etymologicalRootsQualified':qualified,'bara':lexicon['H1254 a']['bdbGloss']},ensure_ascii=False))
