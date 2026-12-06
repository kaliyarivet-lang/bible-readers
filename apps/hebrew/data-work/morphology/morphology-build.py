"""Normalize OSHB morphology and its HebrewLexicon without guessing roots.

Inputs are untouched upstream XML alongside this script. Output books preserve
the written word order and attach qere alternatives; an explicit readWords array
provides OSHB's qere reading order for verse alignment. Lexicon roots come only
from explicit LexicalIndex etym/@root entries reached through its own sub links.
"""
from pathlib import Path
import collections
import hashlib
import json
import re
import xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parent
OUT = BASE / 'books'
OUT.mkdir(exist_ok=True)
BOOKS = json.loads((BASE / 'books.json').read_text())
OSIS = '{http://www.bibletechnologies.net/2003/OSIS/namespace}'
LEX = '{http://openscriptures.github.com/morphhb/namespace}'
XML_LANG = '{http://www.w3.org/XML/1998/namespace}lang'

def clean_text(el):
    return re.sub(r'\s+', ' ', ''.join(el.itertext())).strip() if el is not None else ''

def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')))

def get_word(w, reading=None):
    segmented = clean_text(w)
    lemma = w.get('lemma', '')
    m = re.search(r'(\d+)(?:\s+([a-z]))?', lemma)
    strong = ('H' + str(int(m[1])) + (' ' + m[2] if m[2] else '')) if m else ''
    result = {
        'text': segmented.replace('/', ''),
        'segmented': segmented,
        'lemma': lemma,
        'strong': strong,
        'morph': w.get('morph', ''),
        'id': w.get('id', '')
    }
    if reading or w.get('type'):
        result['reading'] = reading or w.get('type').replace('x-', '')
    return result

coverage = collections.Counter()
notes = {}
for code, name in BOOKS.items():
    tree = ET.parse(BASE / (code + '.xml'))
    chapters = []
    # readChapters permits multi-word and multi-ketiv qere alignment without
    # counting an unpronounced written variant as an extra spoken word.
    read_chapters = []
    chapter_counts = []
    for chapter in tree.iter(OSIS + 'chapter'):
        verses = []
        read_verses = []
        for verse in chapter.findall(OSIS + 'verse'):
            primary = []
            read_words = []
            for child in verse:
                tag = child.tag.removeprefix(OSIS)
                if tag == 'w':
                    word = get_word(child)
                    primary.append(word)
                    read_words.append(dict(word))
                    coverage['primaryWords'] += 1
                    if not word['morph']:
                        coverage['missingMorph'] += 1
                    if not word['strong']:
                        coverage['prefixOnlyWords'] += 1
                elif tag == 'note':
                    note_text = clean_text(child)
                    if note_text.startswith('KJV:'):
                        _, ch, ve = verse.get('osisID').split('.')
                        notes[f'{name} {ch}:{ve}'] = note_text
                    reading = child.find(OSIS + 'rdg[@type="x-qere"]')
                    if reading is None:
                        continue
                    variants = [get_word(w, 'qere') for w in reading.findall(OSIS + 'w')]
                    coverage['qereWords'] += len(variants)
                    if primary and primary[-1].get('reading') == 'ketiv':
                        primary[-1]['alternatives'] = variants
                        # Replace the contiguous written group immediately
                        # preceding this qere note, including 2 -> 1 readings.
                        while read_words and read_words[-1].get('reading') == 'ketiv':
                            read_words.pop()
                        read_words.extend(dict(w) for w in variants)
                    else:
                        # Qere wela ketiv: text read although no written word.
                        primary.extend(variants)
                        read_words.extend(dict(w) for w in variants)
            verses.append(primary)
            read_verses.append(read_words)
            coverage['verses'] += 1
        chapters.append(verses)
        read_chapters.append(read_verses)
        chapter_counts.append(len(verses))
        coverage['chapters'] += 1
    data = {'book': name, 'osis': code, 'source': 'Open Scriptures Hebrew Bible',
            'license': 'CC BY 4.0', 'chapters': chapters, 'readChapters': read_chapters}
    write_json(OUT / (name + '.json'), data)
    coverage['books'] += 1

write_json(BASE / 'versification-notes.json', notes)

# Preserve all lexical senses, including the augmented Strong IDs used in OSHB.
BDB_ENTRIES = {e.get('id'): e for e in ET.parse(BASE / 'BrownDriverBriggs.xml').getroot().iter(LEX + 'entry')}

def bdb_header_gloss(bdb_id):
    """All adjacent head-definition elements, excluding nested sense trees."""
    entry = BDB_ENTRIES.get(bdb_id)
    if entry is None:
        return ''
    definitions = []
    for child in entry:
        if child.tag in (LEX + 'sense', LEX + 'entry', LEX + 'status'):
            break
        if definitions and child.tag != LEX + 'def':
            break
        if child.tag == LEX + 'def':
            text = clean_text(child)
            if text and text not in definitions:
                definitions.append(text)
    return '; '.join(definitions)

index = {}
by_strong = collections.defaultdict(list)
for part in ET.parse(BASE / 'LexicalIndex.xml').getroot():
    language = {'heb': 'Hebrew', 'arc': 'Aramaic'}.get(part.get(XML_LANG), '')
    for e in part.findall(LEX + 'entry'):
        w, xref, etym = e.find(LEX + 'w'), e.find(LEX + 'xref'), e.find(LEX + 'etym')
        d = {'id': e.get('id'), 'lemma': clean_text(w),
             'transliteration': w.get('xlit', '') if w is not None else '',
             'gloss': clean_text(e.find(LEX + 'def')),
             'pos': clean_text(e.find(LEX + 'pos')), 'language': language,
             'bdbId': xref.get('bdb', '') if xref is not None else '',
             'root': etym.get('root', '') if etym is not None else '',
             'etymType': etym.get('type', '') if etym is not None else '',
             'parent': clean_text(etym) if etym is not None and etym.get('type') == 'sub' else ''}
        index[d['id']] = d
        if xref is not None and xref.get('strong'):
            raw = xref.get('strong')
            key = 'H' + str(int(raw)) if raw.isdigit() else raw
            key += ' ' + xref.get('aug') if xref.get('aug') else ''
            by_strong[key].append(d['id'])

# AugIndex is the official mapping; it also covers entries absent in xrefs.
if (BASE / 'AugIndex.xml').exists():
    aug = ET.parse(BASE / 'AugIndex.xml').getroot()
    for e in aug.iter():
        if e.tag.rsplit('}', 1)[-1] == 'w':
            raw = e.get('aug', '')
            match = re.fullmatch(r'(\d+)([a-z]?)', raw)
            key = ('H' + str(int(match[1])) + (' ' + match[2] if match[2] else '')) if match else raw
            lexical_id = clean_text(e)
            if lexical_id in index:
                by_strong[key] = [lexical_id]

def resolve_root(lex_id, trail=()):
    if lex_id in trail or lex_id not in index:
        return None
    d = index[lex_id]
    if d['root']:
        result = {'root': d['root'], 'rootLexicalId': lex_id,
                'rootSource': 'Open Scriptures Hebrew Lexicon / BDB lexical index',
                'rootStatus': 'explicit' if not trail else 'linked etymology',
                'rootPath': list(trail) + [lex_id]}
        if not d['pos']:
            result['rootStatus'] = 'proposed lexical etymology'
            result['rootNote'] = 'This is an etymological family in the lexicon. Its historical root may be uncertain.'
        if lex_id in ('aao', 'arm'):
            result['rootStatus'] = 'proposed lexical etymology'
            result['rootNote'] = 'BDB treats this etymology as doubtful; the three-letter form is a proposal, not a secure root assignment.'
        return result
    if d['etymType'] == 'sub' and d['parent']:
        return resolve_root(d['parent'], trail + (lex_id,))
    return None

lexicon = {}
for entry in ET.parse(BASE / 'HebrewStrong.xml').getroot().findall(LEX + 'entry'):
    w = entry.find(LEX + 'w')
    source = entry.find(LEX + 'source')
    meaning = entry.find(LEX + 'meaning')
    usage = entry.find(LEX + 'usage')
    key = entry.get('id')
    d = {'strong': key, 'lemma': clean_text(w),
         'transliteration': w.get('xlit', '') if w is not None else '',
         'pronunciation': w.get('pron', '') if w is not None else '',
         'pos': w.get('pos', '') if w is not None else '',
         'language': {'heb': 'Hebrew', 'arc': 'Aramaic', 'x-pn': 'Proper name'}.get(w.get(XML_LANG), '') if w is not None else '',
         'gloss': '; '.join(clean_text(x) for x in meaning.iter(LEX + 'def')) if meaning is not None else '',
         'definition': clean_text(meaning) or clean_text(usage),
         'usage': clean_text(usage), 'derivation': clean_text(source),
         'derivationRefs': [x.get('src') for x in source.iter(LEX + 'w') if x.get('src')] if source is not None else [],
         'root': None, 'rootStatus': 'not supplied by lexical index'}
    lexicon[key] = d

for key, ids in by_strong.items():
    base_key = key.split()[0]
    original = lexicon.get(base_key, {})
    d = dict(original)
    d['strong'] = key
    d['lexicalIds'] = ids
    senses = [index[i] for i in ids]
    if len(senses) == 1:
        s = senses[0]
        d['bdbId'] = s['bdbId']
        d['bdbGloss'] = bdb_header_gloss(s['bdbId']) or s['gloss']
        d['bdbLemma'] = s['lemma']
        d['bdbTransliteration'] = s['transliteration']
        if not d.get('lemma'):
            d.update({k: s[k] for k in ('lemma', 'transliteration', 'pos', 'language')})
        if not d.get('gloss'):
            d['gloss'] = s['gloss']
        root = resolve_root(ids[0])
        if root:
            d.update(root)
    else:
        # Do not arbitrarily choose among lexical senses not disambiguated by
        # OSHB. A shared explicit root may still be shown honestly.
        roots = [resolve_root(i) for i in ids]
        present = [r for r in roots if r]
        if present and len(present) == len(roots) and len({r['root'] for r in present}) == 1:
            d.update(present[0])
        d['bdbSenses'] = [{'lemma': s['lemma'], 'gloss': s['gloss'], 'bdbId': s['bdbId']} for s in senses]
    d.setdefault('definition', d.get('bdbGloss', d.get('gloss', '')))
    d.setdefault('root', None)
    d.setdefault('rootStatus', 'not supplied by lexical index')
    lexicon[key] = d

# A non-augmented ID may have only augmented index senses. Retain Strong's
# meanings and accept the root only if all indexed senses resolve identically.
families = collections.defaultdict(list)
for key in by_strong:
    if ' ' in key:
        families[key.split()[0]].append(key)
for base_key, keys in families.items():
    if base_key in lexicon and not lexicon[base_key].get('root'):
        values = [lexicon[k].get('root') for k in keys]
        if values and all(values) and len(set(values)) == 1:
            sample = lexicon[keys[0]]
            lexicon[base_key].update({k: sample[k] for k in ('root', 'rootSource', 'rootStatus', 'rootLexicalId', 'rootPath', 'rootNote') if k in sample})

write_json(BASE / 'lexicon.json', lexicon)
coverage['dictionaryEntries'] = len(lexicon)
coverage['entriesWithExplicitOrLinkedRoot'] = sum(bool(d.get('root')) for d in lexicon.values())
coverage['versificationNotes'] = len(notes)
write_json(BASE / 'coverage.json', coverage)
print(json.dumps(coverage, indent=2))
for key in ['H7225', 'H1254 a', 'H430', 'H559', 'H1']:
    print(key, json.dumps(lexicon[key], ensure_ascii=False))
