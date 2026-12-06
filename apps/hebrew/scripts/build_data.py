"""Build the reader's complete static corpus from attributed, pinned inputs.

Hebrew display is Sefaria's MAM without vowel substitutions. Analysis is OSHB,
matched by exact consonants in sequence across each whole chapter (so different
verse boundaries never shift all following words). Unmatched variants remain
unmatched, rather than receiving a neighboring word's analysis.
"""
from pathlib import Path
import collections
import difflib
import hashlib
import json
import re
import shutil
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'data-work'
OUT = ROOT / 'dist' / 'data'
OUT.mkdir(parents=True, exist_ok=True)
BOOKS = list(json.loads((WORK / 'morphology' / 'books.json').read_text()).values())
COUNTS = collections.Counter()
UNMATCHED = []
VOCALIZATION = []

def read(path):
    return json.loads(path.read_text())

def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')))

def consonants(text):
    # Presentation forms are decomposed; CGJ and all pointing are ignored only
    # for matching, never in the displayed Hebrew.
    return re.sub(r'[^\u05d0-\u05ea]', '', unicodedata.normalize('NFKD', text))

def pointing(text):
    text = unicodedata.normalize('NFD', text).replace('\u05c7', '\u05b8')
    # Qamatz qatan is not separately encoded in WLC; cantillation, meteg and
    # layout controls do not alter the grammatical pointing used for this check.
    return ''.join(c for c in text if '\u05d0' <= c <= '\u05ea' or '\u05b0' <= c <= '\u05bc' or c in '\u05c1\u05c2')

def match_chapter(name, chapter_no, verses, morph_verses, primary_verses):
    targets = [(v_idx, t_idx, t) for v_idx, v in enumerate(verses) for t_idx, t in enumerate(v['tokens']) if t['kind'] == 'word']
    source = [w for v in morph_verses for w in v]
    target_forms = [consonants(t[2]['t']) for t in targets]
    source_forms = [consonants(w['text']) for w in source]
    for _, _, token in targets:
        token['a'] = []
    matcher = difflib.SequenceMatcher(a=target_forms, b=source_forms, autojunk=False)
    for op, i, ie, j, je in matcher.get_opcodes():
        if op == 'equal':
            for ti, si in zip(range(i, ie), range(j, je)):
                token = targets[ti][2]
                token['a'] = [source[si]]
                if pointing(token['t']) != pointing(source[si]['text']):
                    token['alignmentNote'] = 'The pointing differs between editions; this grammatical analysis follows OSHB (the Westminster Leningrad Codex).'
                    VOCALIZATION.append({'book': name, 'chapter': chapter_no, 'verse': targets[ti][0]+1, 'word': token['t'], 'oshb': source[si]['text']})
        elif op == 'replace' and 1 <= ie-i <= 3 and 1 <= je-j <= 3 and ''.join(target_forms[i:ie]) == ''.join(source_forms[j:je]):
            # The letters agree exactly, but the editions divide the word
            # differently. Keep the full documented analysis with that caveat.
            for ti in range(i, ie):
                token = targets[ti][2]
                token['a'] = source[j:je]
                token['alignmentNote'] = 'The editions divide this expression differently; the analysis shown covers the matching combined expression.'
                COUNTS['differentWordDivision'] += 1
    # Sefaria sometimes follows a written spelling where WLC also supplies a
    # distinct qere. Match the explicitly annotated written form, never guess
    # that two differing spellings must be equivalent.
    written = [w for v in primary_verses for w in v]
    written_matcher = difflib.SequenceMatcher(a=target_forms, b=[consonants(w['text']) for w in written], autojunk=False)
    for op, i, ie, j, je in written_matcher.get_opcodes():
        if op != 'equal':
            continue
        for ti, si in zip(range(i, ie), range(j, je)):
            token = targets[ti][2]
            if not token['a'] and written[si].get('reading') == 'ketiv':
                analysis = {k:v for k,v in written[si].items() if k != 'alternatives'}
                token['a'] = [analysis]
                token['alignmentNote'] = 'This spelling matches the OSHB written (ketiv) form; OSHB also records a different qere reading.'
                COUNTS['explicitKetivMatches'] += 1
    for vi, ti, token in targets:
        COUNTS['words'] += 1
        if token['a']:
            COUNTS['analyzedWords'] += 1
            if token.get('alignmentNote'):
                COUNTS['analysisCaveats'] += 1
        else:
            COUNTS['unmatchedWords'] += 1
            UNMATCHED.append({'book': name, 'chapter': chapter_no, 'verse': vi+1, 'word': token['t'], 'written': token.get('written'), 'nearby': ' '.join(x['t'] for x in verses[vi]['tokens'] if x['kind']=='word')})

catalog = []
for book_idx, name in enumerate(BOOKS):
    basename = name.replace(' ', '_') + '.json'
    hebrew = read(WORK / 'sefaria' / 'tokenized' / basename)
    morphology = read(WORK / 'morphology' / 'books' / (name + '.json'))
    english = read(WORK / 'kjv' / 'aligned' / basename)
    book_id = name.lower().replace(' ', '-')
    hch, mch, ech = hebrew['chapters'], morphology['readChapters'], english['chapters']
    assert len(hch) == len(mch) == len(ech), (name, len(hch), len(mch), len(ech))
    section = 'Torah' if book_idx < 5 else ('Prophets' if book_idx < 26 else 'Writings')
    catalog.append({'id': book_id, 'name': name, 'he': hebrew.get('heTitle', ''), 'section': section, 'chapters': len(hch), 'verseCounts': [len(ch) for ch in hch]})
    for ci, (hv, mv, ev) in enumerate(zip(hch, mch, ech), 1):
        assert len(hv) == len(ev), (name, ci, len(hv), len(ev))
        pv = morphology['chapters'][ci-1]
        if len(hv) == len(mv):
            # MAM has literal em-dash placeholders at Joshua21:36–37. Their
            # omitted source words must not capture a repeated word in38.
            mv, pv = list(mv), list(pv)
            for placeholder_idx, source_verse in enumerate(hv):
                if not any(t['kind'] == 'word' for t in source_verse['tokens']):
                    mv[placeholder_idx], pv[placeholder_idx] = [], []
                    source_verse.setdefault('notes', []).append({'kind': 'source-note', 'text': 'Sefaria’s Miqra according to the Masorah edition omits the Hebrew text of this verse. The KJV translation is retained.'})
        if name == 'Numbers' and ci == 26:
            # Sefaria includes the three-word introductory clause in 26:1;
            # OSHB numbers that same clause as 25:19.
            mv = [morphology['readChapters'][24][-1]] + mv
            pv = [morphology['chapters'][24][-1]] + pv
        match_chapter(name, ci, hv, mv, pv)
        result = []
        for vi, (verse, eng) in enumerate(zip(hv, ev), 1):
            assert eng.get('text') or eng.get('heading'), (name, ci, vi, 'missing English')
            row = {'n': vi, 'tokens': verse['tokens'], 'english': eng}
            if verse.get('notes'):
                row['notes'] = verse['notes']
            result.append(row)
            COUNTS['verses'] += 1
        write(OUT / 'chapters' / book_id / (str(ci) + '.json'), {'book': book_id, 'chapter': ci, 'verses': result})
        COUNTS['chapters'] += 1
    COUNTS['books'] += 1

lexicon = read(WORK / 'morphology' / 'lexicon.json')
shards = collections.defaultdict(dict)
for key, entry in lexicon.items():
    match = re.search(r'\d+', key)
    bucket = int(match[0]) // 200 if match else 0
    shards[bucket][key] = entry
for bucket, entries in shards.items():
    write(OUT / 'lexicon' / (str(bucket) + '.json'), entries)
COUNTS['dictionaryEntries'] = len(lexicon)
COUNTS['entriesWithRoot'] = sum(bool(e.get('root')) for e in lexicon.values())
COUNTS['qamatzQatan'] = sum((WORK/'sefaria'/'tokenized'/(n.replace(' ','_')+'.json')).read_text().count('\u05c7') for n in BOOKS)
# Count actual displayed characters once, not duplicate plainText.
for char, key in [('\u05c7','qamatzQatan'), ('\u05b3','hatafQamatz')]:
    COUNTS[key] = sum(t['t'].count(char) for n in BOOKS for ch in read(WORK/'sefaria'/'tokenized'/(n.replace(' ','_')+'.json'))['chapters'] for v in ch for t in v['tokens'])
COUNTS['pointingDifferences'] = len(VOCALIZATION)
write(OUT / 'catalog.json', {'books': catalog, 'totals': COUNTS})
shutil.copyfile(WORK / 'morphology' / 'morphology.mjs', ROOT / 'dist' / 'morphology.mjs')

credits = {
    'hebrew': {'name': 'Sefaria — Miqra according to the Masorah', 'url': 'https://www.sefaria.org/Genesis?ven=Miqra_according_to_the_Masorah', 'editionUrl': 'https://en.wikisource.org/wiki/User:Dovi/Miqra_according_to_the_Masorah', 'license': 'CC BY-SA 4.0', 'licenseUrl': 'https://creativecommons.org/licenses/by-sa/4.0/', 'licenseSource': 'https://he.wikisource.org/wiki/ויקיטקסט:מבוא_למקרא_על_פי_המסורה/פרק_א', 'note': 'Hebrew words, vowel points and accents are preserved from Sefaria. Qere is displayed where supplied, with ketiv retained in the word panel. Qamatz qatan is Unicode U+05C7; hataf qamatz is U+05B3. No ordinary qamatz has been automatically relabeled.'},
    'translation': {'name': 'King James Version (1769) — CrossWire / eBible.org', 'url': 'https://ebible.org/eng-kjv/', 'license': 'Public domain in the United States; UK Crown rights may apply', 'note': 'English verses are mapped to Hebrew verse divisions, with their KJV references retained. Unnumbered Psalm superscriptions are included and identified.'},
    'morphology': {'name': 'Open Scriptures Hebrew Bible', 'url': 'https://github.com/openscriptures/morphhb', 'license': 'CC BY 4.0', 'licenseUrl': 'https://creativecommons.org/licenses/by/4.0/', 'attribution': 'Original work of the Open Scriptures Hebrew Bible available at https://github.com/openscriptures/morphhb', 'note': 'Word records are matched to Sefaria by exact consonants in chapter context. Known differences in pointing or word division are labeled. Unmatched words are not assigned guessed parsing.'},
    'lexicon': {'name': "Open Scriptures Hebrew Lexicon — Strong’s and Brown–Driver–Briggs", 'url': 'https://github.com/openscriptures/HebrewLexicon', 'license': 'CC BY 4.0; underlying dictionary text public domain', 'note': 'Root values are explicit roots in the BDB lexical index or follow its documented etymology links. A historical lexical etymology is not always a secure modern linguistic reconstruction. A missing root is shown as unavailable, never guessed.'},
    'numbering': {'name': 'Copenhagen Alliance, UBS/SIL and OSHB verse notes', 'url': 'https://github.com/Copenhagen-Alliance/versification-specification', 'license': 'CC BY-SA 4.0 for derived alignment', 'note': 'Hebrew and KJV chapter and verse numbering can differ. Merged and split translation ranges carry a note.'},
    'coverage': dict(COUNTS)
}
write(OUT / 'credits.json', credits)
write(WORK / 'integration-coverage.json', {'totals': COUNTS, 'unmatched': UNMATCHED, 'pointingDifferences': VOCALIZATION})
licenses = ROOT / 'dist' / 'licenses'
licenses.mkdir(exist_ok=True)
shutil.copyfile(WORK / 'morphology' / 'morph-license.md', licenses / 'openscriptures-morphology.md')
for filename in ['kjv-license.txt', 'ubs-versification-license.txt', 'versification-license.txt']:
    if (WORK / 'kjv' / filename).exists():
        shutil.copyfile(WORK / 'kjv' / filename, licenses / filename)
shutil.copyfile(WORK / 'kjv' / 'README.md', licenses / 'kjv-source-and-alignment.md')
(licenses / 'openscriptures-lexicon.md').write_text('# Open Scriptures Hebrew Lexicon\n\nCredit: Open Scriptures Hebrew Bible Project.\n\nSource: https://github.com/openscriptures/HebrewLexicon\n\nFiles are released under Creative Commons Attribution 4.0 International: https://creativecommons.org/licenses/by/4.0/\n\nThe actual text of Brown, Driver, Briggs and Strong’s Hebrew dictionary remain in the public domain.\n\nAdaptation: XML was normalized to JSON; explicit roots and documented etymology links were extracted; entries were sharded for the reader.\n')
(licenses / 'sefaria-mam.md').write_text('# Miqra according to the Masorah\n\nText supplied by Sefaria: https://www.sefaria.org/\n\nEdition by the Hebrew Wikisource MAM community, maintained by User:Dovi and contributors: https://en.wikisource.org/wiki/User:Dovi/Miqra_according_to_the_Masorah\n\nLicense: Creative Commons Attribution-ShareAlike 4.0 International, https://creativecommons.org/licenses/by-sa/4.0/\n\nCurrent authoritative Hebrew edition license statement: https://he.wikisource.org/wiki/ויקיטקסט:מבוא_למקרא_על_פי_המסורה/פרק_א\n\nThis redistribution and its adaptations retain CC BY-SA 4.0 for the Hebrew text.\n\nAdaptation: source HTML was parsed into word tokens; qere is displayed with ketiv retained in metadata, and editorial notes are retained. The source Hebrew vowels and accents have not been changed.\n')
print(json.dumps(COUNTS, indent=2))
print('Unmatched examples:', json.dumps(UNMATCHED[:12], ensure_ascii=False))
